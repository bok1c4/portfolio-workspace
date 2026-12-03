package telemetry

// Tests added after the independent review of the Go helper. Each names the
// requirement it proves and the contract rule it exercises.

import (
	"bufio"
	"bytes"
	"context"
	"fmt"
	"io"
	"net"
	"net/http"
	"net/http/httptest"
	"runtime/debug"
	"strings"
	"sync/atomic"
	"testing"
	"time"

	"go.opentelemetry.io/otel/attribute"
	"go.opentelemetry.io/otel/sdk/metric/metricdata"
	"go.opentelemetry.io/otel/trace"
)

var noKeepAlive = func() *http.Client {
	return &http.Client{Transport: &http.Transport{DisableKeepAlives: true}}
}

// --- R-013: the response does not wait for the flush ---------------------------

// C002-9: the flush starts after the response has been sent, so a client has the
// complete response without waiting for it, whatever the store does.
func TestR013ResponseDoesNotWaitForTheFlush(t *testing.T) {
	modes := []struct {
		name string
		set  func(t *testing.T, store *receiver)
	}{
		{"healthy store 300 ms away", func(t *testing.T, s *receiver) { s.SetDelay(300 * time.Millisecond) }},
		{"slow store", func(t *testing.T, s *receiver) { s.SetDelay(5 * time.Second) }},
		{"dead store", func(t *testing.T, s *receiver) { t.Setenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://"+closedAddr(t)) }},
	}
	for _, mode := range modes {
		for _, streaming := range []bool{false, true} {
			t.Run(fmt.Sprintf("%s streaming=%v", mode.name, streaming), func(t *testing.T) {
				store := begin(t)
				mode.set(t, store)
				mustSetup(t, "ask-boris", "api")
				srv := httptest.NewServer(Middleware(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
					Logger("x").InfoContext(r.Context(), "work")
					_, _ = io.WriteString(w, "part one,")
					if streaming {
						w.(http.Flusher).Flush()
					}
					_, _ = io.WriteString(w, "part two")
				})))
				t.Cleanup(srv.Close)
				start := time.Now()
				resp, err := noKeepAlive().Get(srv.URL)
				if err != nil {
					t.Fatal(err)
				}
				body, err := io.ReadAll(resp.Body)
				resp.Body.Close()
				elapsed := time.Since(start)
				if err != nil || string(body) != "part one,part two" {
					t.Fatalf("body %q err %v", body, err)
				}
				if elapsed > 150*time.Millisecond {
					t.Fatalf("the client waited %v: the response waited for the flush", elapsed)
				}
				flushStart := time.Now()
				Wait(context.Background())
				if time.Since(flushStart) > budget+slack {
					t.Fatalf("the flush ran %v", time.Since(flushStart))
				}
				if strings.HasPrefix(mode.name, "healthy") && store.CountOf("traces") != 1 {
					t.Fatal("the telemetry did not arrive after the response")
				}
			})
		}
	}
}

// One transport per Setup, no keep-alive, HTTP/1.1, and no proxy.
func TestR014OneTransportPerSetupWithoutProxyOrKeepAlive(t *testing.T) {
	begin(t)
	mustSetup(t, "ask-boris", "api")
	st := current.Load()
	first := st.transport
	oneRequest("a")
	oneRequest("b")
	tr := current.Load().transport
	if tr != first || tr == nil {
		t.Fatal("the transport changed between flushes")
	}
	if tr.Proxy != nil || !tr.DisableKeepAlives || tr.ForceAttemptHTTP2 || tr.TLSNextProto == nil || len(tr.TLSNextProto) != 0 {
		t.Fatalf("transport %+v", tr)
	}
}

// --- C002-1, C002-3: HTTP_PROXY is not a second destination ----------------------

func TestC002ProxyEnvironmentIsNotUsed(t *testing.T) {
	store := begin(t)
	proxy, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { proxy.Close() })
	var reached atomic.Int32
	go func() {
		for {
			c, err := proxy.Accept()
			if err != nil {
				return
			}
			reached.Add(1)
			c.Close()
		}
	}()
	for _, name := range []string{"HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy", "ALL_PROXY"} {
		t.Setenv(name, "http://"+proxy.Addr().String())
	}
	t.Setenv("NO_PROXY", "")
	var dialed atomic.Value
	old := dialHook
	dialHook = func(ctx context.Context, network, addr string) (net.Conn, error) {
		dialed.Store(addr)
		var d net.Dialer
		return d.DialContext(ctx, network, store.srv.Listener.Addr().String()) // the store, whatever was asked for
	}
	t.Cleanup(func() { dialHook = old })
	pointAt(t, "http://telemetry.example.test:4318", "Bearer test-token-0001")
	mustSetup(t, "ask-boris", "api")
	oneRequest("GET /ask")
	if reached.Load() != 0 {
		t.Fatal("telemetry, with its Authorization header, was sent to the proxy")
	}
	if got, _ := dialed.Load().(string); got != "telemetry.example.test:4318" {
		t.Fatalf("dialed %q", got)
	}
	if store.CountOf("traces") != 1 {
		t.Fatal("nothing arrived at the store's address")
	}
}

// --- R-053: overlapping flushes and the forms of an address ---------------------

// C002-15: B's flush takes A's records while A runs; A then ends and releases its
// address; B must still filter A's records with A's address.
func TestR053AddressStaysMaskedWhenFlushesOverlap(t *testing.T) {
	store := begin(t)
	mustSetup(t, "ask-boris", "api")
	h := http.Header{"X-Forwarded-For": {"203.0.113.77"}}
	ctxA, a := StartRequest(context.Background(), "A", FromHeaders(h))
	Logger("x").InfoContext(ctxA, "visitor 203.0.113.77")
	afterTake = func() { a.release() } // A ends between B's take and B's filtering
	t.Cleanup(func() { afterTake = nil })
	Flush(context.Background()) // B
	afterTake = nil
	if store.CountOf("logs") != 1 {
		t.Fatalf("B did not send A's record: %d", store.CountOf("logs"))
	}
	if bytes.Contains(store.Raw(), []byte("203.0.113.77")) {
		t.Fatal("A's visitor address escaped")
	}
	a.End()
}

// C002-15: every form of an address is masked.
func TestR053AddressFormsAreMasked(t *testing.T) {
	cases := []struct {
		header string
		texts  []string // each must be masked when the request carries header
		cores  []string
	}{
		{"2001:DB8:0:0::1", []string{"2001:db8::1", "2001:0db8:0000:0000:0000:0000:0000:0001", "[2001:db8::1]:443", "2001:DB8::1", "2001:DB8:0:0::1"}, []string{"2001:db8::1", "2001:0db8", "2001:DB8"}},
		{"2001:db8::1", []string{"2001:DB8:0:0::1", "2001:db8:0:0:0:0:0:1"}, []string{"2001:DB8", "2001:db8:0"}},
		{"[fe80::1%eth0]:443", []string{"fe80::1", "fe80::1%eth0", "FE80::1%en0", "[fe80::1]:80"}, []string{"fe80::1", "FE80::1"}},
		{"fe80::1", []string{"[fe80::1%eth0]:443"}, []string{"fe80::1"}},
		{"::ffff:192.0.2.9", []string{"192.0.2.9", "192.0.2.9:80", "::ffff:c000:209", "::FFFF:192.0.2.9"}, []string{"192.0.2.9", "c000:209"}},
		{"192.0.2.9", []string{"::ffff:192.0.2.9", "::FFFF:192.0.2.9", "::ffff:c000:209"}, []string{"192.0.2.9", "c000:209"}},
	}
	for _, c := range cases {
		t.Run(c.header, func(t *testing.T) {
			store := begin(t)
			mustSetup(t, "ask-boris", "api")
			h := http.Header{"X-Forwarded-For": {c.header}}
			_ = Do(context.Background(), "GET /x", func(ctx context.Context) error {
				for _, text := range c.texts {
					Logger("x").InfoContext(ctx, "client "+text+" end")
				}
				return nil
			}, FromHeaders(h))
			logs := store.Logs()
			if len(logs) != len(c.texts) {
				t.Fatalf("%d logs", len(logs))
			}
			for _, l := range logs {
				body := fmt.Sprint(l.Body)
				if body != "client [redacted] end" {
					t.Errorf("not masked: %q", body)
				}
			}
			for _, core := range c.cores {
				if bytes.Contains(store.Raw(), []byte(core)) {
					t.Errorf("%q arrived", core)
				}
			}
		})
	}
}

// C002-15, C002-14: a value is masked only where it is not part of a longer one.
func TestR053MaskingRespectsBoundaries(t *testing.T) {
	store := begin(t)
	mustSetup(t, "ask-boris", "api")
	AddSecret("tok1")
	_ = Do(context.Background(), "GET /x", func(ctx context.Context) error {
		Logger("x").InfoContext(ctx, "10.0.0.12 and 10.0.0.1 and 110.0.0.1 and ip:10.0.0.1, ip10.0.0.1")
		Logger("x").InfoContext(ctx, "xtok1 tok12 tok1.")
		return nil
	}, FromHeaders(http.Header{"X-Real-Ip": {"10.0.0.1"}}))
	got := logBodies(store.Logs())
	want := []string{"10.0.0.12 and [redacted] and 110.0.0.1 and ip:[redacted], ip10.0.0.1", "xtok1 tok12 [redacted]."}
	if fmt.Sprint(got) != fmt.Sprint(want) {
		t.Fatalf("got %q\nwant %q", got, want)
	}
}

// --- R-042: names -----------------------------------------------------------------

func TestR042NameRulesKeepLegitimateAndDropCredentials(t *testing.T) {
	kept := []string{
		"sort_key", "cache.key", "idempotency_key", "messaging.kafka.message.key", "db.redis.key", "routing_key", "partition.key",
		"portfolio.llm.token_count", "input_tokens", "output_tokens", "gen_ai.usage.input_tokens", "gen_ai.token.type", "token_count",
		"request.token_count", "keycloak_url", "KEYCLOAK_URL", "monkey_x", "turkey.size", "keyspace", "http.route", "password_length", "secret_count",
		"portfolio.llm.token_type", "max_tokens",
	}
	dropped := []string{
		"auth_token", "authToken", "refresh_token", "refresh_token_usage", "access_token", "token", "x-api-key", "http.request.header.x-api-key",
		"api_key", "apiKey", "provider_api_key", "access_key", "access-key", "secret_key", "private_key", "signing_key", "auth_key",
		"password", "db.password", "passwd", "client_secret", "secret", "set-cookie", "http.response.header.set-cookie", "cookie", "session.cookie",
		"authorization", "Authorization", "http.request.header.authorization", "credential", "credentials", "apikey", "token_bucket",
	}
	for _, n := range kept {
		if isCredentialName(n) {
			t.Errorf("%q is dropped but is legitimate", n)
		}
	}
	for _, n := range dropped {
		if !isCredentialName(n) {
			t.Errorf("%q is kept but is a credential", n)
		}
	}
}

// --- the response writer wrapper ----------------------------------------------------

// C002-9: the wrapper hides neither http.Hijacker, io.ReaderFrom nor http.Flusher.
func TestR014WrapperKeepsHijackerReaderFromAndFlusher(t *testing.T) {
	store := begin(t)
	mustSetup(t, "ask-boris", "api")
	mux := http.NewServeMux()
	mux.HandleFunc("GET /hijack", func(w http.ResponseWriter, r *http.Request) {
		hj, ok := w.(http.Hijacker)
		if !ok {
			t.Error("no http.Hijacker")
			return
		}
		conn, brw, err := hj.Hijack()
		if err != nil {
			t.Errorf("hijack: %v", err)
			return
		}
		_, _ = brw.WriteString("HTTP/1.1 200 OK\r\nContent-Length: 2\r\nConnection: close\r\n\r\nhi")
		_ = brw.Flush()
		conn.Close()
	})
	mux.HandleFunc("GET /copy", func(w http.ResponseWriter, r *http.Request) {
		if _, ok := w.(io.ReaderFrom); !ok {
			t.Error("no io.ReaderFrom")
		}
		_, _ = io.Copy(w, strings.NewReader(strings.Repeat("x", 100000)))
	})
	mux.HandleFunc("GET /flush", func(w http.ResponseWriter, r *http.Request) {
		if _, ok := w.(http.Flusher); !ok {
			t.Error("no http.Flusher")
		}
		_, _ = io.WriteString(w, "a")
		if err := http.NewResponseController(w).Flush(); err != nil {
			t.Errorf("flush: %v", err)
		}
	})
	srv := httptest.NewServer(Middleware(mux))
	t.Cleanup(srv.Close)
	for path, want := range map[string]int{"/hijack": 2, "/copy": 100000, "/flush": 1} {
		resp, err := noKeepAlive().Get(srv.URL + path)
		if err != nil {
			t.Fatalf("%s: %v", path, err)
		}
		body, _ := io.ReadAll(resp.Body)
		resp.Body.Close()
		if len(body) != want {
			t.Fatalf("%s: %d bytes, want %d", path, len(body), want)
		}
	}
	Wait(context.Background())
	byName := map[string]spanRec{}
	for _, s := range store.Spans() {
		byName[s.Name] = s
	}
	if len(byName) != 3 {
		t.Fatalf("spans %v", spanNames(store.Spans()))
	}
	if byName["GET /copy"].Attributes["http.response.status_code"] != int64(200) {
		t.Fatalf("the status behind ReadFrom was not recorded: %v", byName["GET /copy"].Attributes)
	}
}

var _ = bufio.NewReader

// Only the final status is recorded, not an informational one.
func TestR014OnlyTheFinalStatusIsRecorded(t *testing.T) {
	store := begin(t)
	mustSetup(t, "ask-boris", "api")
	srv := httptest.NewServer(Middleware(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Link", "</style.css>; rel=preload")
		w.WriteHeader(http.StatusEarlyHints)
		w.WriteHeader(http.StatusCreated)
	})))
	t.Cleanup(srv.Close)
	resp, err := noKeepAlive().Get(srv.URL)
	if err != nil {
		t.Fatal(err)
	}
	resp.Body.Close()
	Wait(context.Background())
	if got := store.Spans()[0].Attributes["http.response.status_code"]; got != int64(201) {
		t.Fatalf("status %v", got)
	}
}

// Span names carry the route pattern, or only the method, never the raw path.
func TestR009SpanNameNeverHoldsTheRawPath(t *testing.T) {
	store := begin(t)
	mustSetup(t, "ask-boris", "api")
	mux := http.NewServeMux()
	mux.HandleFunc("GET /items/{id}", func(http.ResponseWriter, *http.Request) {})
	h := Middleware(mux)
	for _, target := range []struct{ method, path string }{{"GET", "/items/12345"}, {"GET", "/secret/api-key-1234"}, {"BREW", "/pot"}} {
		h.ServeHTTP(httptest.NewRecorder(), httptest.NewRequest(target.method, target.path, nil))
	}
	Wait(context.Background())
	got := map[string]bool{}
	for _, n := range spanNames(store.Spans()) {
		got[n] = true
	}
	for _, n := range []string{"GET /items/{id}", "GET", "_OTHER"} {
		if !got[n] {
			t.Errorf("no span named %q in %v", n, got)
		}
	}
	if bytes.Contains(store.Raw(), []byte("12345")) && len(got) != 3 {
		t.Error("the raw path leaked into a span name")
	}
	for n := range got {
		if strings.Contains(n, "12345") || strings.Contains(n, "secret") || strings.Contains(n, "BREW") {
			t.Errorf("span name %q", n)
		}
	}
}

//go:noinline
func explodeHere() { panic("kaboom") }

// The handler's panic goes on with its original stack (nothing is recovered and re-raised).
func TestR014HandlerPanicKeepsItsOriginalStack(t *testing.T) {
	store := begin(t)
	mustSetup(t, "ask-boris", "api")
	h := Middleware(http.HandlerFunc(func(http.ResponseWriter, *http.Request) { explodeHere() }))
	var recovered any
	var stack string
	func() {
		defer func() {
			recovered = recover()
			stack = string(debug.Stack())
		}()
		h.ServeHTTP(httptest.NewRecorder(), httptest.NewRequest("GET", "/boom", nil))
	}()
	Wait(context.Background())
	if recovered != "kaboom" || !strings.Contains(stack, "explodeHere") {
		t.Fatalf("recovered %v, stack lacks the panicking function:\n%s", recovered, stack)
	}
	if s := store.Spans(); len(s) != 1 || s[0].StatusCode != 2 {
		t.Fatalf("spans %+v", s)
	}
}

// A failed export is counted and the count can be read.
func TestR014FailedExportsAreCounted(t *testing.T) {
	clean(t)
	pointAt(t, "http://"+closedAddr(t), "Bearer test-token-0001")
	mustSetup(t, "ask-boris", "api")
	before := FailedExports()
	handleRequest()
	if FailedExports() <= before {
		t.Fatalf("failed exports %d -> %d", before, FailedExports())
	}
}

// --- conversion: nothing the SDK knows is dropped silently -----------------------------

func TestR009SpanLimitsLinksAndRemoteParentAreEncoded(t *testing.T) {
	store := begin(t)
	mustSetup(t, "ask-boris", "api")
	remote := http.Header{"Traceparent": {"00-" + strings.Repeat("ab", 16) + "-" + strings.Repeat("cd", 8) + "-01"}}
	_ = Do(context.Background(), "child", func(ctx context.Context) error {
		sp := trace.SpanFromContext(ctx)
		for i := 0; i < 130; i++ {
			sp.AddEvent("e")
			sp.SetAttributes(attribute.Int(fmt.Sprintf("a%d", i), i))
		}
		return nil
	}, FromHeaders(remote))
	_ = Do(context.Background(), "root", func(ctx context.Context) error {
		sc := trace.NewSpanContext(trace.SpanContextConfig{TraceID: trace.TraceID{1}, SpanID: trace.SpanID{2}, TraceFlags: trace.FlagsSampled, Remote: true})
		var links []trace.Link
		for i := 0; i < 131; i++ {
			links = append(links, trace.Link{SpanContext: sc})
		}
		_, s := Tracer().Start(ctx, "linked", trace.WithLinks(links...))
		s.End()
		return nil
	})
	by := map[string]spanRec{}
	for _, s := range store.Spans() {
		by[s.Name] = s
	}
	child, root, linked := by["child"], by["root"], by["linked"]
	if child.Flags&0xff != 1 || child.Flags&0x100 == 0 || child.Flags&0x200 == 0 {
		t.Errorf("remote-parent span flags %#x", child.Flags)
	}
	if root.Flags&0x100 == 0 || root.Flags&0x200 != 0 {
		t.Errorf("root span flags %#x", root.Flags)
	}
	if child.DroppedEvents != 2 || child.DroppedAttrs != 2 {
		t.Errorf("dropped events %d attributes %d", child.DroppedEvents, child.DroppedAttrs)
	}
	if linked.DroppedLinks != 3 || len(linked.Links) != 128 {
		t.Errorf("dropped links %d, links %d", linked.DroppedLinks, len(linked.Links))
	}
	if l := linked.Links[0]; l.Flags&0xff != 1 || l.Flags&0x100 == 0 || l.Flags&0x200 == 0 {
		t.Errorf("link flags %#x", l.Flags)
	}
}

func TestR008LogDroppedAttributesAreEncoded(t *testing.T) {
	store := begin(t)
	mustSetup(t, "ask-boris", "api")
	var as []any
	for i := 0; i < 130; i++ {
		as = append(as, fmt.Sprintf("k%d", i), i)
	}
	Logger("x").Info("many", as...)
	oneRequest("flush")
	for _, l := range store.Logs() {
		if l.Body == "many" {
			if l.DroppedAttrs != 2 {
				t.Fatalf("dropped %d", l.DroppedAttrs)
			}
			return
		}
	}
	t.Fatal("log not found")
}

func TestR007ExemplarsCarryTraceAndSpanIDs(t *testing.T) {
	store := begin(t)
	mustSetup(t, "ask-boris", "api")
	counter, _ := Meter().Int64Counter("portfolio.test.n")
	var sc trace.SpanContext
	_ = Do(context.Background(), "GET /x", func(ctx context.Context) error {
		sc = trace.SpanContextFromContext(ctx)
		counter.Add(ctx, 4)
		return nil
	})
	m := metricNamed(store.Metrics(), "portfolio.test.n")
	if len(m) != 1 || len(m[0].Points[0].Exemplars) == 0 {
		t.Fatalf("metric %+v", m)
	}
	if e := m[0].Points[0].Exemplars[0]; e.TraceID != sc.TraceID().String() || e.SpanID != sc.SpanID().String() || e.Value != 4 {
		t.Fatalf("exemplar %+v", e)
	}
}

// Exponential histograms are not encoded; they are counted, not silently dropped.
func TestR014ExponentialHistogramsAreCountedAsDropped(t *testing.T) {
	rm := &metricdata.ResourceMetrics{ScopeMetrics: []metricdata.ScopeMetrics{{Metrics: []metricdata.Metrics{
		{Name: "e", Data: metricdata.ExponentialHistogram[float64]{DataPoints: []metricdata.ExponentialHistogramDataPoint[float64]{{}}}},
		{Name: "g", Data: metricdata.Gauge[int64]{DataPoints: []metricdata.DataPoint[int64]{{Value: 1}}}},
	}}}}
	req, dropped := encodeMetrics(rm)
	if dropped != 1 || req == nil || len(req.ResourceMetrics[0].ScopeMetrics[0].Metrics) != 1 {
		t.Fatalf("dropped %d, request %+v", dropped, req)
	}
}
