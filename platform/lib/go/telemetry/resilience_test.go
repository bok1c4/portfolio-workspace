package telemetry

// Tests added after review of the Python helper: delta metrics, the 1 second
// budget in every failure mode, no error or panic into the caller, masking of
// encoded forms, per-request visitor addresses, whole-segment name filters, and
// concurrent requests. They run under -race.

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"log/slog"
	"net"
	"net/http"
	"net/http/httptest"
	"net/url"
	"reflect"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"

	"go.opentelemetry.io/otel/attribute"
	"go.opentelemetry.io/otel/metric"
	"go.opentelemetry.io/otel/trace"
)

// stall is a TCP server that accepts connections and never answers, and
// notices when the client closes them.
type stall struct {
	addr     string
	accepted atomic.Int32
	open     atomic.Int32
}

func newStall(t *testing.T) *stall {
	t.Helper()
	ln, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatal(err)
	}
	s := &stall{addr: ln.Addr().String()}
	go func() {
		for {
			c, err := ln.Accept()
			if err != nil {
				return
			}
			s.accepted.Add(1)
			s.open.Add(1)
			go func() {
				_, _ = io.Copy(io.Discard, c) // reads until the client closes
				c.Close()
				s.open.Add(-1)
			}()
		}
	}()
	t.Cleanup(func() { ln.Close() })
	return s
}

// noHelperGoroutines: within 300 ms of the deadline no goroutine of the helper or of its HTTP transport is left.
func noHelperGoroutines(t *testing.T) {
	t.Helper()
	var g []string
	if !waitFor(300*time.Millisecond, func() bool { g = timerGoroutines(); return len(g) == 0 }) {
		t.Fatalf("goroutines of the helper survive: %v", g)
	}
}

// assertWithinBudget: the request gets its normal answer, at most the budget later.
func assertWithinBudget(t *testing.T) time.Duration {
	t.Helper()
	answer, elapsed := timed(handleRequest)
	if answer != "the normal answer" {
		t.Fatalf("answer %q", answer)
	}
	if elapsed > budget+slack {
		t.Fatalf("the request took %v", elapsed)
	}
	return elapsed
}

func quiet(t *testing.T, s *stall) {
	t.Helper()
	if !waitFor(300*time.Millisecond, func() bool { return s.open.Load() == 0 }) {
		t.Fatalf("%d connections still open after the deadline", s.open.Load())
	}
	noHelperGoroutines(t)
}

// --- R-014: delta metrics -------------------------------------------------------

// C002-10: points of a flush that was dropped are never sent again, and a
// series that did not change is not re-sent.
func TestR014DroppedMetricPointsAreNeverSentAgain(t *testing.T) {
	store := begin(t)
	mustSetup(t, "ask-boris", "api")
	counter, _ := Meter().Int64Counter("portfolio.test.n")
	store.SetDelay(3 * time.Second)
	_ = Do(context.Background(), "first", func(ctx context.Context) error {
		counter.Add(ctx, 5, metric.WithAttributes(attribute.String("series", "old")))
		return nil
	})
	store.SetDelay(0)
	_ = Do(context.Background(), "second", func(ctx context.Context) error {
		counter.Add(ctx, 7, metric.WithAttributes(attribute.String("series", "new")))
		return nil
	})
	reqs := store.Requests()
	var points []pointRec
	for _, r := range reqs {
		if r.At.Before(reqs[0].At.Add(500 * time.Millisecond)) {
			continue
		}
		for _, m := range metricNamed(r.Metrics, "portfolio.test.n") {
			points = append(points, m.Points...)
		}
	}
	if len(points) != 1 || points[0].Value != 7 || points[0].Attributes["series"] != "new" {
		t.Fatalf("the healthy flush carried %+v", points)
	}
}

func TestR014UnchangedSeriesAreNotResent(t *testing.T) {
	store := begin(t)
	mustSetup(t, "ask-boris", "api")
	counter, _ := Meter().Int64Counter("portfolio.test.n")
	_ = Do(context.Background(), "first", func(ctx context.Context) error { counter.Add(ctx, 5); return nil })
	oneRequest("second")
	oneRequest("third")
	if got := metricNamed(store.Metrics(), "portfolio.test.n"); len(got) != 1 {
		t.Fatalf("the counter arrived %d times", len(got))
	}
	for _, m := range metricNamed(store.Metrics(), "portfolio.test.n") {
		if m.Type != "sum" {
			t.Fatalf("type %s", m.Type)
		}
	}
}

// --- R-014: the budget holds in every failure mode ----------------------------

// C002-10: a name server that never answers.
func TestR014BudgetHoldsWhenDNSIsSlow(t *testing.T) {
	clean(t)
	dns, err := net.ListenPacket("udp", "127.0.0.1:0")
	if err != nil {
		t.Fatal(err)
	}
	defer dns.Close()
	old := resolver
	resolver = &net.Resolver{PreferGo: true, Dial: func(ctx context.Context, _, _ string) (net.Conn, error) {
		var d net.Dialer
		return d.DialContext(ctx, "udp", dns.LocalAddr().String())
	}}
	t.Cleanup(func() { resolver = old })
	pointAt(t, "http://slow-dns.example.test:4318", "Bearer test-token-0001")
	mustSetup(t, "ask-boris", "api")
	assertWithinBudget(t)
	noHelperGoroutines(t)
}

// C002-10: a connect that hangs.
func TestR014BudgetHoldsWhenConnectHangs(t *testing.T) {
	clean(t)
	old := dialHook
	dialHook = func(ctx context.Context, _, _ string) (net.Conn, error) { <-ctx.Done(); return nil, ctx.Err() }
	t.Cleanup(func() { dialHook = old })
	pointAt(t, "http://192.0.2.1:4318", "Bearer test-token-0001")
	mustSetup(t, "ask-boris", "api")
	if e := assertWithinBudget(t); e < budget-100*time.Millisecond {
		t.Fatalf("returned after %v, before the budget ended", e)
	}
	noHelperGoroutines(t)
}

// C002-10: a TLS handshake that stalls.
func TestR014BudgetHoldsWhenTLSHandshakeStalls(t *testing.T) {
	clean(t)
	s := newStall(t)
	pointAt(t, "https://"+s.addr, "Bearer test-token-0001")
	mustSetup(t, "ask-boris", "api")
	assertWithinBudget(t)
	if s.accepted.Load() == 0 {
		t.Fatal("no connection was made")
	}
	quiet(t, s)
}

// C002-10: a receiver that accepts the request and never answers.
func TestR014BudgetHoldsWhenReceiverNeverAnswers(t *testing.T) {
	clean(t)
	s := newStall(t)
	pointAt(t, "http://"+s.addr, "Bearer test-token-0001")
	mustSetup(t, "ask-boris", "api")
	assertWithinBudget(t)
	if s.accepted.Load() == 0 {
		t.Fatal("no connection was made")
	}
	quiet(t, s)
}

// C002-10: a response whose headers arrive and whose body does not.
func TestR014BudgetHoldsWhenTheResponseBodyIsSlow(t *testing.T) {
	clean(t)
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		_, _ = io.Copy(io.Discard, r.Body)
		w.Header().Set("Content-Length", "1000")
		w.WriteHeader(http.StatusOK)
		w.(http.Flusher).Flush()
		select {
		case <-r.Context().Done():
		case <-time.After(5 * time.Second):
		}
	}))
	t.Cleanup(func() { srv.CloseClientConnections(); srv.Close() })
	pointAt(t, srv.URL, "Bearer test-token-0001")
	mustSetup(t, "ask-boris", "api")
	assertWithinBudget(t)
	noHelperGoroutines(t)
}

// C002-9, C002-10: after the deadline no goroutine of the helper and no connection survives.
func TestR014NoGoroutineOrConnectionSurvivesTheDeadline(t *testing.T) {
	clean(t)
	s := newStall(t)
	pointAt(t, "http://"+s.addr, "Bearer test-token-0001")
	mustSetup(t, "ask-boris", "api")
	for i := 0; i < 3; i++ {
		assertWithinBudget(t)
		quiet(t, s)
	}
	if s.accepted.Load() < 3 {
		t.Fatalf("only %d connections were made", s.accepted.Load())
	}
}

// C002-10: no keep-alive, so no connection stays open between requests.
func TestR014NoConnectionStaysOpenBetweenRequests(t *testing.T) {
	clean(t)
	var mu sync.Mutex
	states := map[net.Conn]http.ConnState{}
	srv := httptest.NewUnstartedServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { _, _ = io.Copy(io.Discard, r.Body) }))
	srv.Config.ConnState = func(c net.Conn, s http.ConnState) {
		mu.Lock()
		defer mu.Unlock()
		states[c] = s
	}
	srv.Start()
	t.Cleanup(srv.Close)
	pointAt(t, srv.URL, "Bearer test-token-0001")
	mustSetup(t, "ask-boris", "api")
	oneRequest("GET /ask")
	oneRequest("GET /ask")
	live := func() int {
		mu.Lock()
		defer mu.Unlock()
		n := 0
		for _, s := range states {
			if s != http.StateClosed {
				n++
			}
		}
		return n
	}
	mu.Lock()
	made := len(states)
	mu.Unlock()
	if made < 4 {
		t.Fatalf("only %d connections were made", made)
	}
	if !waitFor(300*time.Millisecond, func() bool { return live() == 0 }) {
		t.Fatalf("%d connections are still open", live())
	}
}

// C002-10: when the cap on concurrent flushes is reached, the flush drops its data.
func TestR014FlushConcurrencyIsCapped(t *testing.T) {
	store := begin(t)
	mustSetup(t, "ask-boris", "api")
	st := current.Load()
	for i := 0; i < maxConcurrentFlushes; i++ {
		st.sem <- struct{}{}
	}
	store.SetDelay(5 * time.Second)
	answer, elapsed := timed(handleRequest)
	if answer != "the normal answer" || elapsed > 200*time.Millisecond {
		t.Fatalf("answer %q after %v", answer, elapsed)
	}
	if store.Count() != 0 {
		t.Fatal("a flush went out while the cap was reached")
	}
	for i := 0; i < maxConcurrentFlushes; i++ {
		<-st.sem
	}
	store.SetDelay(0)
	handleRequest()
	if n := count(spanNames(store.Spans()), "GET /ask"); n != 1 {
		t.Fatalf("the dropped request's span arrived later: %d spans", n)
	}
}

// --- R-014: concurrent requests -------------------------------------------------

// C002-10: overlapping requests against a slow store are each at most about 1 s slower.
func TestR014OverlappingRequestsAreEachAtMostASecondSlower(t *testing.T) {
	store := begin(t)
	mustSetup(t, "ask-boris", "api")
	handleRequest()
	_, normal := timed(handleRequest)
	store.SetDelay(5 * time.Second)
	const n = 8
	var wg sync.WaitGroup
	took := make([]time.Duration, n)
	for i := 0; i < n; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			answer, d := timed(handleRequest)
			if answer != "the normal answer" {
				t.Errorf("answer %q", answer)
			}
			took[i] = d
		}()
	}
	wg.Wait()
	for i, d := range took {
		if d-normal > budget+600*time.Millisecond {
			t.Errorf("request %d was %v slower", i, d-normal)
		}
	}
}

// Everything is safe under concurrent requests, and nothing is lost or sent twice.
func TestR009ConcurrentRequestsAllArriveExactlyOnce(t *testing.T) {
	store := begin(t)
	mustSetup(t, "ask-boris", "api")
	counter, _ := Meter().Int64Counter("portfolio.test.n")
	const n = 12
	var wg sync.WaitGroup
	for i := 0; i < n; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			_ = Do(context.Background(), fmt.Sprintf("request %d", i), func(ctx context.Context) error {
				Logger("x").InfoContext(ctx, fmt.Sprintf("log %d", i))
				counter.Add(ctx, 1)
				return nil
			})
		}()
	}
	wg.Wait()
	spans, logs := spanNames(store.Spans()), logBodies(store.Logs())
	for i := 0; i < n; i++ {
		if count(spans, fmt.Sprintf("request %d", i)) != 1 || count(logs, fmt.Sprintf("log %d", i)) != 1 {
			t.Fatalf("request %d: spans %v logs %v", i, spans, logs)
		}
	}
	var total float64
	for _, m := range metricNamed(store.Metrics(), "portfolio.test.n") {
		total += m.Points[0].Value
	}
	if total != n {
		t.Fatalf("the counter arrived as %v, want %d", total, n)
	}
}

// --- R-014: no error or panic into the caller ----------------------------------

// C002-11: odd input and use after Shutdown.
func TestR014NoErrorOrPanicReachesTheCaller(t *testing.T) {
	clean(t)
	t.Setenv("OTEL_EXPORTER_OTLP_HEADERS", "=,a,%zz=%zz,,k=v=w, =x,Authorization=Bearer a%2")
	t.Setenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://[::1")
	mustSetup(t, "ask-boris", "api", nil, WithSecrets("", "x"), WithClientAddressHeaders("", "X-Y"))
	var nilCtx context.Context
	odd := http.Header{"Traceparent": {"garbage"}, "": {""}, "X-Forwarded-For": nil, "Tracestate": {strings.Repeat("x", 10000)}, "forwarded": {"for=;;,,=="}}
	for _, opts := range [][]RequestOption{nil, {nil}, {FromHeaders(nil)}, {FromHeaders(odd)}, {WithAttributes(attribute.String("", "x"))}, {WithRemoteAddr("::::")}} {
		want := errors.New("the caller's own error")
		if err := Do(nilCtx, "odd", func(context.Context) error { return want }, opts...); err != want {
			t.Fatalf("err %v", err)
		}
	}
	Extract(nilCtx, odd)
	Extract(context.Background(), nil)
	Inject(context.Background(), nil)
	Inject(nilCtx, http.Header{})
	log := Logger("x")
	log.LogAttrs(context.Background(), slog.LevelInfo, "odd", slog.Any("e", nil), slog.Group("", slog.Int("a", 1)), slog.Attr{}, slog.Uint64("u", 1<<63+5))
	log.With("a", 1).WithGroup("g").Info("grouped", "k", "v")
	AddSecret("")
	Flush(nilCtx)

	// in flight across Shutdown
	_, req := StartRequest(context.Background(), "in flight")
	if err := Shutdown(context.Background()); err != nil {
		t.Fatal(err)
	}
	req.End()
	req.End()
	_ = Shutdown(context.Background())
	Flush(context.Background())
	AddSecret("abcdefgh")
	if err := Do(context.Background(), "after", func(context.Context) error { return nil }); err != nil {
		t.Fatal(err)
	}
	h := Middleware(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { Logger("x").InfoContext(r.Context(), "x") }))
	rec := httptest.NewRecorder()
	h.ServeHTTP(rec, httptest.NewRequest("GET", "/", nil))
	if rec.Code != 200 {
		t.Fatalf("status %d", rec.Code)
	}
	_, s := Tracer().Start(context.Background(), "x")
	s.End()
	_, _ = Meter().Int64Counter("x")
}

// Nothing is sent for a request that was in flight when Shutdown ran.
func TestR014ShutdownSendsNothing(t *testing.T) {
	store := begin(t)
	mustSetup(t, "ask-boris", "api")
	Logger("x").Info("held")
	_, req := StartRequest(context.Background(), "in flight")
	_ = Shutdown(context.Background())
	req.End()
	Flush(context.Background())
	time.Sleep(200 * time.Millisecond)
	if store.Count() != 0 {
		t.Fatal("something was sent after Shutdown")
	}
}

// --- R-042: masking and names ------------------------------------------------

// C002-14: percent-encoded and JSON-escaped forms of a key are masked too.
func TestR042EncodedFormsOfAKeyNeverAppear(t *testing.T) {
	store := begin(t)
	mustSetup(t, "ask-boris", "api")
	key := markerKey + `-s3cr&t "k"/e y+\x<>`
	AddSecret(key)
	jsonText, _ := json.Marshal(map[string]string{"k": key})
	lower := hexTriplet.ReplaceAllStringFunc(url.QueryEscape(key), strings.ToLower)
	_ = Do(context.Background(), "GET /ask?k="+url.QueryEscape(key), func(ctx context.Context) error {
		span := trace.SpanFromContext(ctx)
		span.SetAttributes(attribute.String("u", "https://x/a?k="+url.PathEscape(key)), attribute.String("lower", lower))
		span.AddEvent("e", trace.WithAttributes(attribute.String("body", string(jsonText))))
		Logger("x").InfoContext(ctx, string(jsonText), "q", url.QueryEscape(key))
		return fmt.Errorf("refused: %s", jsonText)
	})
	raw := store.Raw()
	for _, form := range append(forms(key), lower, string(jsonText[6:len(jsonText)-2])) {
		if bytes.Contains(raw, []byte(form)) {
			t.Fatalf("form %q arrived", form)
		}
	}
	if bytes.Contains(raw, []byte(markerKey)) || store.Count() < 3 {
		t.Fatal("the key's marker arrived, or nothing did")
	}
}

// C002-14: the query string of a URL can carry a key and is cut.
func TestR042QueryStringIsDroppedFromURLAttributes(t *testing.T) {
	store := begin(t)
	mustSetup(t, "ask-boris", "api")
	_ = Do(context.Background(), "GET /ask", func(ctx context.Context) error {
		span := trace.SpanFromContext(ctx)
		span.SetAttributes(
			attribute.String("url.full", "https://example.test/ask?apikey=abc123&x=1#frag"),
			attribute.String("http.url", "https://example.test/b?token=abc123"),
			attribute.String("http.target", "/c?x=abc123"),
			attribute.String("url.query", "apikey=abc123"),
			attribute.String("url.path", "/ask"),
		)
		span.AddEvent("e", trace.WithAttributes(attribute.String("url.full", "https://example.test/e?k=abc123")))
		return nil
	})
	span := store.Spans()[0]
	want := attrs{"url.full": "https://example.test/ask", "http.url": "https://example.test/b", "http.target": "/c", "url.path": "/ask"}
	if !reflect.DeepEqual(span.Attributes, want) {
		t.Fatalf("attributes %v", span.Attributes)
	}
	if bytes.Contains(store.Raw(), []byte("abc123")) {
		t.Fatal("the query string arrived")
	}
}

// C002-14: names are matched by whole segments, so legitimate data is kept.
func TestR042NameFiltersMatchWholeSegments(t *testing.T) {
	store := begin(t)
	t.Setenv("KEYCLOAK_URL", "https://keycloak.example.test/realm")
	t.Setenv("MONKEY_X", "monkey-value-12345")
	t.Setenv("PORTFOLIO_PROVIDER_KEY", "provider-key-value-99")
	mustSetup(t, "ask-boris", "api")
	kept := []string{"portfolio.llm.token_count", "input_tokens", "output_tokens", "gen_ai.usage.input_tokens", "gen_ai.usage.output_tokens",
		"gen_ai.token.type", "keycloak_url", "KEYCLOAK_URL", "monkey_x", "request_count", "http.route", "turkey.size", "keyspace"}
	dropped := []string{"auth_token", "authToken", "apiKey", "provider_api_key", "http.request.header.x-api-key", "http.request.header.authorization",
		"http.request.header.cookie", "client_secret", "db.password", "session.cookie", "access-key", "Authorization"}
	_ = Do(context.Background(), "GET /ask", func(ctx context.Context) error {
		span := trace.SpanFromContext(ctx)
		for _, n := range kept {
			span.SetAttributes(attribute.Int64(n, 7))
		}
		for _, n := range dropped {
			span.SetAttributes(attribute.String(n, "v"))
		}
		span.SetAttributes(attribute.String("where", "https://keycloak.example.test/realm monkey-value-12345"), attribute.String("note", "provider-key-value-99"))
		return nil
	})
	got := store.Spans()[0].Attributes
	for _, n := range kept {
		if got[n] != int64(7) {
			t.Errorf("%s was damaged: %v", n, got[n])
		}
	}
	for _, n := range dropped {
		if _, ok := got[n]; ok {
			t.Errorf("%s was not dropped", n)
		}
	}
	if got["where"] != "https://keycloak.example.test/realm monkey-value-12345" {
		t.Errorf("a value of a non-key variable was masked: %v", got["where"])
	}
	if got["note"] != redacted {
		t.Errorf("the key variable's value was not masked: %v", got["note"])
	}
}

// --- R-053: the visitor's address, as the request carries it --------------------

// C002-15: the values of the forwarding headers and the peer address are masked everywhere,
// for that request, and only for it.
func TestR053ForwardingHeaderValuesAreMaskedEverywhere(t *testing.T) {
	store := begin(t)
	mustSetup(t, "ask-boris", "api", WithClientAddressHeaders("X-Visitor-Address"))
	values := []string{"203.0.113.77", "198.51.100.9", "2001:db8::7334", "203.0.113.50", "203.0.113.51", "203.0.113.52", "203.0.113.53", "192.0.2.55"}
	h := http.Header{}
	h.Set("X-Forwarded-For", "203.0.113.77, 198.51.100.9")
	h.Set("Forwarded", `for="[2001:db8::7334]:4711";proto=https`)
	h.Set("CF-Connecting-IP", "203.0.113.50")
	h.Set("True-Client-IP", "203.0.113.51")
	h.Set("X-Visitor-Address", "203.0.113.52")
	h.Set("X-Real-IP", "203.0.113.53")
	err := Do(context.Background(), "GET /u/203.0.113.77", func(ctx context.Context) error {
		trace.SpanFromContext(ctx).SetAttributes(attribute.String("note", "from 198.51.100.9 via 192.0.2.55"))
		Logger("x").InfoContext(ctx, "visitor 2001:db8::7334 and 203.0.113.50", "peer", "192.0.2.55:5555", "any_name", "203.0.113.51")
		return fmt.Errorf("bad request from 203.0.113.52 and 203.0.113.53")
	}, FromHeaders(h), WithRemoteAddr("192.0.2.55:5555"))
	if err == nil {
		t.Fatal("the request's error was swallowed")
	}
	raw := store.Raw()
	if store.Count() < 3 {
		t.Fatal("nothing arrived")
	}
	for _, v := range values {
		if bytes.Contains(raw, []byte(v)) {
			t.Fatalf("address %q arrived", v)
		}
	}
	// A later request that does not carry the address is not masked.
	_ = Do(context.Background(), "GET /plain", func(ctx context.Context) error {
		Logger("x").InfoContext(ctx, "mentions 203.0.113.77")
		return nil
	})
	if count(logBodies(store.Logs()), "mentions 203.0.113.77") != 1 {
		t.Fatalf("logs %v", logBodies(store.Logs()))
	}
}

// C002-15 through the middleware: RemoteAddr and the forwarding headers.
func TestR053MiddlewareMasksTheClientEverywhere(t *testing.T) {
	store := begin(t)
	mustSetup(t, "ask-boris", "api")
	h := Middleware(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		Logger("x").InfoContext(r.Context(), "client "+r.RemoteAddr+" "+r.Header.Get("X-Forwarded-For"))
		panic("failed for " + r.Header.Get("X-Real-IP"))
	}))
	req := httptest.NewRequest("GET", "/ask", nil)
	req.RemoteAddr = "192.0.2.55:41234"
	req.Header.Set("X-Forwarded-For", "203.0.113.77")
	req.Header.Set("X-Real-IP", "203.0.113.53")
	func() {
		defer func() { _ = recover() }()
		h.ServeHTTP(httptest.NewRecorder(), req)
	}()
	raw := store.Raw()
	if store.Count() < 3 {
		t.Fatal("nothing arrived")
	}
	for _, v := range []string{"192.0.2.55", "203.0.113.77", "203.0.113.53"} {
		if bytes.Contains(raw, []byte(v)) {
			t.Fatalf("address %q arrived", v)
		}
	}
}
