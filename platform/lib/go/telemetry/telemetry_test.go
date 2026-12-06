package telemetry

// Tests of the telemetry helper against the fake OTLP receiver
// (receiver_test.go). Each test name starts with the requirement it proves
// (root CLAUDE.md, rule 4); the contract rules (C002-N) a test exercises are
// named in its comment. They mirror platform/lib/python/tests/test_telemetry.py.
// Criteria that need the real store ("readable within 5 minutes") are not here:
// they belong to the weekly live tests.
//
// Everything runs against localhost, and every input is built here.

import (
	"bytes"
	"context"
	"errors"
	"fmt"
	"io"
	"log/slog"
	"net"
	"net/http"
	"net/http/httptest"
	"os"
	"reflect"
	"runtime"
	"strings"
	"syscall"
	"testing"
	"time"

	"go.opentelemetry.io/otel/attribute"
	"go.opentelemetry.io/otel/metric"
	"go.opentelemetry.io/otel/trace"
)

const (
	slack = 150 * time.Millisecond // scheduling noise allowed on top of the 1 second budget
)

// --- helpers -----------------------------------------------------------------

var otelAndPlatformVars = []string{
	"OTEL_EXPORTER_OTLP_ENDPOINT", "OTEL_EXPORTER_OTLP_HEADERS", "OTEL_EXPORTER_OTLP_PROTOCOL",
	"OTEL_EXPORTER_OTLP_TRACES_ENDPOINT", "OTEL_EXPORTER_OTLP_METRICS_ENDPOINT",
	"OTEL_EXPORTER_OTLP_LOGS_ENDPOINT", "OTEL_EXPORTER_OTLP_TIMEOUT", "OTEL_RESOURCE_ATTRIBUTES",
	"OTEL_SERVICE_NAME", "OTEL_TRACES_EXPORTER", "OTEL_METRICS_EXPORTER", "OTEL_LOGS_EXPORTER",
	"OTEL_TRACES_SAMPLER", "PLATFORM_ENVIRONMENT",
}

// clean removes every variable the helper might read, for the length of the test.
func clean(t *testing.T) {
	t.Helper()
	settle()
	for _, name := range otelAndPlatformVars {
		t.Setenv(name, "") // registers the restore
		os.Unsetenv(name)
	}
	t.Cleanup(func() {
		settle()
		_ = Shutdown(context.Background())
	})
}

// settle waits for the flushes Middleware runs in the background after its
// responses. Such a flush reads the helper's configuration when it runs, not
// when its request ended, so one left running by a test could otherwise
// flush the next test's helper and send that test's held data to that
// test's store (seen once on GitHub's runners as "something was sent after
// Shutdown"; OQ-076).
func settle() {
	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()
	Wait(ctx)
}

func unset(t *testing.T, name string) {
	t.Helper()
	t.Setenv(name, "")
	os.Unsetenv(name)
}

func pointAt(t *testing.T, url, token string) {
	t.Helper()
	t.Setenv("OTEL_EXPORTER_OTLP_ENDPOINT", url)
	t.Setenv("OTEL_EXPORTER_OTLP_HEADERS", "Authorization="+token)
	t.Setenv("PLATFORM_ENVIRONMENT", "development")
}

// begin: a clean environment, a fake store, and the helper pointed at it (not yet set up).
func begin(t *testing.T) *receiver {
	t.Helper()
	clean(t)
	store := newReceiver(t)
	pointAt(t, store.URL(), "Bearer test-token-0001")
	return store
}

func mustSetup(t *testing.T, project, service string, opts ...Option) {
	t.Helper()
	if err := Setup(project, service, opts...); err != nil {
		t.Fatalf("Setup(%q, %q): %v", project, service, err)
	}
}

// oneRequest runs one empty request and returns once it is flushed.
func oneRequest(name string) {
	_ = Do(context.Background(), name, func(context.Context) error { return nil })
}

func handleRequest() string {
	var answer string
	_ = Do(context.Background(), "GET /ask", func(ctx context.Context) error {
		Logger("x").InfoContext(ctx, "work")
		answer = "the normal answer"
		return nil
	})
	return answer
}

func timed(fn func() string) (string, time.Duration) {
	start := time.Now()
	out := fn()
	return out, time.Since(start)
}

func closedAddr(t *testing.T) string {
	t.Helper()
	l, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatal(err)
	}
	addr := l.Addr().String()
	l.Close()
	return addr
}

func traceID(sc trace.SpanContext) string { return sc.TraceID().String() }

func metricNamed(ms []metricRec, name string) []metricRec {
	var out []metricRec
	for _, m := range ms {
		if m.Name == name {
			out = append(out, m)
		}
	}
	return out
}

func logBodies(ls []logRec) []string {
	var out []string
	for _, l := range ls {
		out = append(out, fmt.Sprint(l.Body))
	}
	return out
}

func spanNames(ss []spanRec) []string {
	var out []string
	for _, s := range ss {
		out = append(out, s.Name)
	}
	return out
}

func count(list []string, s string) int {
	n := 0
	for _, x := range list {
		if x == s {
			n++
		}
	}
	return n
}

func waitFor(timeout time.Duration, pred func() bool) bool {
	deadline := time.Now().Add(timeout)
	for time.Now().Before(deadline) {
		if pred() {
			return true
		}
		time.Sleep(20 * time.Millisecond)
	}
	return pred()
}

// timerGoroutines lists goroutines of an SDK batch processor, periodic reader, or of a send.
func timerGoroutines() []string {
	buf := make([]byte, 1<<20)
	buf = buf[:runtime.Stack(buf, true)]
	var found []string
	for _, g := range strings.Split(string(buf), "\n\n") {
		low := strings.ToLower(g)
		if strings.Contains(low, "go.opentelemetry.io/otel/sdk") && (strings.Contains(low, "batch") || strings.Contains(low, "periodic")) {
			found = append(found, g)
		}
		for _, mark := range []string{"telemetry.sendOnce", "telemetry.(*state).", "net/http.(*persistConn)"} {
			if strings.Contains(g, mark) {
				found = append(found, g)
				break
			}
		}
	}
	return found
}

// --- R-007, R-008, R-009: the three signals reach the store -------------------

// C002-1: a metric recorded during a request arrives at /v1/metrics.
func TestR007MetricReachesTheStore(t *testing.T) {
	store := begin(t)
	mustSetup(t, "ask-boris", "api")
	counter, err := Meter().Int64Counter("portfolio.test.requests", metric.WithUnit("1"))
	if err != nil {
		t.Fatal(err)
	}
	_ = Do(context.Background(), "GET /ask", func(ctx context.Context) error {
		counter.Add(ctx, 3, metric.WithAttributes(attribute.String("route", "/ask")))
		return nil
	})
	mine := metricNamed(store.Metrics(), "portfolio.test.requests")
	if len(mine) != 1 {
		t.Fatalf("want one metric, got %d", len(mine))
	}
	if p := mine[0].Points[0]; p.Value != 3 || !reflect.DeepEqual(p.Attributes, attrs{"route": "/ask"}) {
		t.Fatalf("unexpected point %+v", p)
	}
}

// C002-8: a log line written during a request arrives with that request's ids.
func TestR008LogLineReachesTheStore(t *testing.T) {
	store := begin(t)
	mustSetup(t, "ask-boris", "api")
	var sc trace.SpanContext
	_ = Do(context.Background(), "GET /ask", func(ctx context.Context) error {
		Logger("ask_boris.api").InfoContext(ctx, "answered the question", "route", "/ask")
		sc = trace.SpanContextFromContext(ctx)
		return nil
	})
	logs := store.Logs()
	if got := logBodies(logs); !reflect.DeepEqual(got, []string{"answered the question"}) {
		t.Fatalf("log bodies %v", got)
	}
	if logs[0].Attributes["route"] != "/ask" {
		t.Fatalf("attributes %v", logs[0].Attributes)
	}
	if logs[0].TraceID != traceID(sc) || logs[0].SpanID != sc.SpanID().String() {
		t.Fatalf("log ids %s/%s, span %s/%s", logs[0].TraceID, logs[0].SpanID, sc.TraceID(), sc.SpanID())
	}
	if spans := store.Spans(); spans[0].TraceID != logs[0].TraceID {
		t.Fatal("log and span are in different traces")
	}
}

// C002-7: one server span per request, always sampled.
func TestR009RequestProducesOneTrace(t *testing.T) {
	store := begin(t)
	mustSetup(t, "ask-boris", "api")
	oneRequest("GET /ask")
	spans := store.Spans()
	if !reflect.DeepEqual(spanNames(spans), []string{"GET /ask"}) {
		t.Fatalf("spans %v", spanNames(spans))
	}
	if spans[0].Kind != 2 { // SPAN_KIND_SERVER
		t.Fatalf("kind %d", spans[0].Kind)
	}
	if spans[0].ParentSpanID != "" {
		t.Fatalf("root span has parent %q", spans[0].ParentSpanID)
	}
}

// C002-7: a request is not sampled away, even if the caller's flag says not sampled.
func TestR009UnsampledIncomingContextIsStillTraced(t *testing.T) {
	store := begin(t)
	mustSetup(t, "ask-boris", "api")
	h := http.Header{}
	h.Set("Traceparent", "00-"+strings.Repeat("ab", 16)+"-"+strings.Repeat("cd", 8)+"-00")
	_ = Do(context.Background(), "GET /ask", func(context.Context) error { return nil }, FromHeaders(h))
	spans := store.Spans()
	if len(spans) != 1 || spans[0].TraceID != strings.Repeat("ab", 16) {
		t.Fatalf("spans %+v", spans)
	}
}

// The explicit start/end form and Do are the same request wrapper.
func TestR009StartRequestAndEndMakeOneRequestSpan(t *testing.T) {
	store := begin(t)
	mustSetup(t, "ask-boris", "api")
	ctx, req := StartRequest(context.Background(), "job nightly", WithKind(trace.SpanKindInternal), WithAttributes(attribute.String("job", "n")))
	_, child := Tracer().Start(ctx, "child")
	child.End()
	req.End()
	spans := store.Spans()
	if got := spanNames(spans); count(got, "job nightly") != 1 || count(got, "child") != 1 {
		t.Fatalf("spans %v", got)
	}
	for _, s := range spans {
		if s.Name == "job nightly" && (s.Kind != 1 || s.Attributes["job"] != "n") {
			t.Fatalf("job span %+v", s)
		}
	}
}

// C002-6: traceparent is injected into an outgoing call and extracted by the next service.
func TestR009TwoServicesMakeOneTrace(t *testing.T) {
	store := begin(t)
	mustSetup(t, "ask-boris", "frontend")
	out := http.Header{"Accept": {"application/json"}}
	_ = Do(context.Background(), "GET /ask", func(ctx context.Context) error {
		Inject(ctx, out)
		return nil
	})
	if out.Get("Traceparent") == "" || out.Get("Accept") != "application/json" {
		t.Fatalf("headers %v", out)
	}
	// The second service is set up afresh, as if in another process.
	if err := Shutdown(context.Background()); err != nil {
		t.Fatal(err)
	}
	mustSetup(t, "ask-boris", "backend")
	incoming := http.Header{}
	incoming.Set("traceparent", out.Get("Traceparent")) // names in any case
	_ = Do(context.Background(), "POST /retrieve", func(context.Context) error { return nil }, FromHeaders(incoming))

	byName := map[string]spanRec{}
	for _, s := range store.Spans() {
		byName[s.Name] = s
	}
	front, back := byName["GET /ask"], byName["POST /retrieve"]
	if front.TraceID == "" || front.TraceID != back.TraceID {
		t.Fatalf("not one trace: %s vs %s", front.TraceID, back.TraceID)
	}
	if back.ParentSpanID != front.SpanID {
		t.Fatalf("backend parent %s, frontend span %s", back.ParentSpanID, front.SpanID)
	}
	if front.Resource["service.name"] != "frontend" || back.Resource["service.name"] != "backend" {
		t.Fatalf("services %v / %v", front.Resource, back.Resource)
	}
}

func TestR009InjectOutsideARequestAddsNothing(t *testing.T) {
	begin(t)
	mustSetup(t, "ask-boris", "api")
	h := http.Header{}
	Inject(context.Background(), h)
	if len(h) != 0 {
		t.Fatalf("headers %v", h)
	}
}

// C002-6, C002-7, C002-8: the net/http middleware is the request wrapper around a handler.
func TestR009MiddlewareMakesTheRequestSpanAndContinuesTheTrace(t *testing.T) {
	store := begin(t)
	mustSetup(t, "ask-boris", "api")
	mux := http.NewServeMux()
	mux.HandleFunc("GET /ask", func(w http.ResponseWriter, r *http.Request) {
		Logger("api").InfoContext(r.Context(), "served")
		w.WriteHeader(http.StatusCreated)
		_, _ = io.WriteString(w, "the body")
	})
	h := Middleware(mux)
	req := httptest.NewRequest("GET", "/ask?q=1", nil)
	req.Header.Set("Traceparent", "00-"+strings.Repeat("ab", 16)+"-"+strings.Repeat("cd", 8)+"-01")
	rec := httptest.NewRecorder()
	h.ServeHTTP(rec, req)
	Wait(context.Background())
	if rec.Code != http.StatusCreated || rec.Body.String() != "the body" {
		t.Fatalf("answer changed: %d %q", rec.Code, rec.Body.String())
	}
	spans := store.Spans()
	if len(spans) != 1 {
		t.Fatalf("spans %+v", spans)
	}
	s := spans[0]
	if s.Name != "GET /ask" || s.Kind != 2 || s.TraceID != strings.Repeat("ab", 16) || s.ParentSpanID != strings.Repeat("cd", 8) {
		t.Fatalf("span %+v", s)
	}
	if s.Attributes["http.response.status_code"] != int64(201) || s.Attributes["http.request.method"] != "GET" {
		t.Fatalf("attributes %v", s.Attributes)
	}
	logs := store.Logs()
	if len(logs) != 1 || logs[0].TraceID != s.TraceID || logs[0].SpanID != s.SpanID {
		t.Fatalf("logs %+v", logs)
	}
	if store.CountOf("traces") != 1 || store.CountOf("logs") != 1 || store.CountOf("metrics") != 1 {
		t.Fatal("the middleware did not flush all three signals once")
	}
}

// R-014 for the middleware: a panic in the handler still ends and flushes, and goes on to the server.
func TestR014MiddlewareLetsAPanicPropagateAndStillFlushes(t *testing.T) {
	store := begin(t)
	mustSetup(t, "ask-boris", "api")
	h := Middleware(http.HandlerFunc(func(http.ResponseWriter, *http.Request) { panic("kaboom") }))
	func() {
		defer func() {
			if r := recover(); r != "kaboom" {
				t.Fatalf("recovered %v", r)
			}
		}()
		h.ServeHTTP(httptest.NewRecorder(), httptest.NewRequest("GET", "/boom", nil))
	}()
	Wait(context.Background())
	spans := store.Spans()
	if len(spans) != 1 || spans[0].StatusCode != 2 {
		t.Fatalf("spans %+v", spans)
	}
}

// --- R-011: one pipeline, one store --------------------------------------------

// C002-1, C002-2: per-signal variables and other exporters are not honoured.
func TestR011OnlyOneDestination(t *testing.T) {
	store := begin(t)
	second := newReceiver(t)
	for _, kind := range []string{"TRACES", "METRICS", "LOGS"} {
		t.Setenv("OTEL_EXPORTER_OTLP_"+kind+"_ENDPOINT", second.URL())
	}
	t.Setenv("OTEL_TRACES_EXPORTER", "console")
	mustSetup(t, "ask-boris", "api")
	_ = Do(context.Background(), "GET /ask", func(ctx context.Context) error {
		Logger("x").InfoContext(ctx, "hello")
		return nil
	})
	signals, paths := map[string]bool{}, map[string]bool{}
	for _, r := range store.Requests() {
		signals[r.Signal], paths[r.Path] = true, true
		if !r.Authorization {
			t.Fatalf("no Authorization on %s", r.Path)
		}
	}
	if len(signals) != 3 || !paths["/v1/traces"] || !paths["/v1/metrics"] || !paths["/v1/logs"] || len(paths) != 3 {
		t.Fatalf("signals %v paths %v", signals, paths)
	}
	if second.Count() != 0 {
		t.Fatal("a second destination received telemetry")
	}
}

// C002-2: the signal paths are appended to the base address.
func TestR011EndpointWithTrailingSlashGetsTheStandardPaths(t *testing.T) {
	store := begin(t)
	t.Setenv("OTEL_EXPORTER_OTLP_ENDPOINT", store.URL()+"/")
	mustSetup(t, "ask-boris", "api")
	oneRequest("GET /ask")
	paths := map[string]bool{}
	for _, r := range store.Requests() {
		paths[r.Path] = true
	}
	if !reflect.DeepEqual(paths, map[string]bool{"/v1/traces": true, "/v1/metrics": true}) {
		t.Fatalf("paths %v", paths)
	}
}

// Design: Setup makes no network call.
func TestR011SetupMakesNoNetworkCall(t *testing.T) {
	store := begin(t)
	mustSetup(t, "ask-boris", "api")
	time.Sleep(300 * time.Millisecond)
	if store.Count() != 0 {
		t.Fatal("Setup sent something")
	}
}

// C002-3: the token is not printed at start-up or logged.
func TestR011TokenIsNotPrinted(t *testing.T) {
	store := begin(t)
	pointAt(t, store.URL(), "Bearer "+markerKey)
	oldOut, oldErr := os.Stdout, os.Stderr
	pr, pw, err := os.Pipe()
	if err != nil {
		t.Fatal(err)
	}
	os.Stdout, os.Stderr = pw, pw
	var logged bytes.Buffer
	oldDefault := slog.Default()
	slog.SetDefault(slog.New(slog.NewTextHandler(&logged, &slog.HandlerOptions{Level: slog.LevelDebug})))
	done := make(chan string)
	go func() { b, _ := io.ReadAll(pr); done <- string(b) }()
	mustSetup(t, "ask-boris", "api")
	oneRequest("GET /ask")
	os.Stdout, os.Stderr = oldOut, oldErr
	slog.SetDefault(oldDefault)
	pw.Close()
	printed := <-done
	if strings.Contains(printed+logged.String(), markerKey) {
		t.Fatal("the token was printed")
	}
}

// --- R-012: telemetry names its source -----------------------------------------

// C002-5.
func TestR012SetupRefusesWithoutProject(t *testing.T) {
	begin(t)
	for _, project := range []string{"", "   "} {
		err := Setup(project, "api")
		if !errors.Is(err, ErrConfig) {
			t.Errorf("project %q: err %v", project, err)
		}
	}
}

// C002-5: the SDK's unknown_service fallback counts as missing.
func TestR012SetupRefusesWithoutService(t *testing.T) {
	begin(t)
	for _, service := range []string{"", "  ", "unknown_service", "unknown_service:go"} {
		err := Setup("ask-boris", service)
		if !errors.Is(err, ErrConfig) {
			t.Errorf("service %q: err %v", service, err)
		}
	}
}

// C002-4: all three resource attributes on spans, logs and metrics.
func TestR012EverySignalNamesProjectServiceEnvironment(t *testing.T) {
	store := begin(t)
	t.Setenv("PLATFORM_ENVIRONMENT", "production")
	mustSetup(t, "odoo-copilot", "mcp-server")
	_ = Do(context.Background(), "tool call", func(ctx context.Context) error {
		Logger("x").WarnContext(ctx, "w")
		return nil
	})
	want := attrs{"service.namespace": "odoo-copilot", "service.name": "mcp-server", "deployment.environment.name": "production"}
	var resources []attrs
	for _, s := range store.Spans() {
		resources = append(resources, s.Resource)
	}
	for _, l := range store.Logs() {
		resources = append(resources, l.Resource)
	}
	for _, m := range store.Metrics() {
		resources = append(resources, m.Resource)
	}
	if len(resources) < 3 {
		t.Fatalf("only %d items arrived", len(resources))
	}
	for _, r := range resources {
		for k, v := range want {
			if r[k] != v {
				t.Fatalf("resource %v lacks %s=%v", r, k, v)
			}
		}
	}
}

// C002-5: missing, empty or unknown environment arrives as unattributed.
func TestR012MissingEnvironmentIsUnattributed(t *testing.T) {
	for _, value := range []string{"<unset>", "", "staging", "Production", "ask-boris"} {
		t.Run(value, func(t *testing.T) {
			store := begin(t)
			if value == "<unset>" {
				unset(t, "PLATFORM_ENVIRONMENT")
			} else {
				t.Setenv("PLATFORM_ENVIRONMENT", value)
			}
			mustSetup(t, "ask-boris", "api")
			oneRequest("GET /ask")
			n := 0
			for _, s := range store.Spans() {
				n++
				if s.Resource["deployment.environment.name"] != "unattributed" {
					t.Fatalf("span resource %v", s.Resource)
				}
			}
			for _, m := range store.Metrics() {
				n++
				if m.Resource["deployment.environment.name"] != "unattributed" {
					t.Fatalf("metric resource %v", m.Resource)
				}
			}
			if n == 0 {
				t.Fatal("nothing arrived")
			}
		})
	}
}

// C002-5: OTEL_RESOURCE_ATTRIBUTES must not override the environment or the project.
func TestR012ResourceAttributesVariableCannotOverrideSource(t *testing.T) {
	store := begin(t)
	t.Setenv("OTEL_RESOURCE_ATTRIBUTES", "deployment.environment.name=site,service.namespace=site,service.name=other")
	t.Setenv("OTEL_SERVICE_NAME", "other")
	mustSetup(t, "ask-boris", "api")
	oneRequest("GET /ask")
	spans := store.Spans()
	if len(spans) == 0 {
		t.Fatal("nothing arrived")
	}
	for _, s := range spans {
		if s.Resource["deployment.environment.name"] != "development" || s.Resource["service.namespace"] != "ask-boris" || s.Resource["service.name"] != "api" {
			t.Fatalf("resource %v", s.Resource)
		}
	}
}

// Filtering by project returns only that project's telemetry.
func TestR012TwoProjectsCanBeToldApart(t *testing.T) {
	store := begin(t)
	for _, project := range []string{"ask-boris", "doc-intake"} {
		mustSetup(t, project, "api")
		oneRequest("request of " + project)
	}
	for _, project := range []string{"ask-boris", "doc-intake"} {
		var mine []string
		for _, s := range store.Spans() {
			if s.Resource["service.namespace"] == project {
				mine = append(mine, s.Name)
			}
		}
		if !reflect.DeepEqual(mine, []string{"request of " + project}) {
			t.Fatalf("%s: %v", project, mine)
		}
	}
}

// --- R-013: sent at request time only ------------------------------------------

// C002-9: telemetry produced outside a request is held, never sent on its own.
func TestR013NothingIsSentWithoutARequest(t *testing.T) {
	store := begin(t)
	mustSetup(t, "ask-boris", "api")
	c, _ := Meter().Int64Counter("portfolio.test.startup")
	c.Add(context.Background(), 1)
	Logger("startup").Info("starting up")
	time.Sleep(3 * time.Second)
	if store.Count() != 0 {
		t.Fatalf("%d requests arrived with no request handled", store.Count())
	}
	if g := timerGoroutines(); len(g) != 0 {
		t.Fatalf("timer goroutines: %v", g)
	}
}

// C002-9: after the flush nothing more arrives, idle longer than the SDK timers.
func TestR013NothingIsSentAfterTheFlush(t *testing.T) {
	store := begin(t)
	mustSetup(t, "ask-boris", "api")
	_ = Do(context.Background(), "GET /ask", func(ctx context.Context) error {
		Logger("x").InfoContext(ctx, "hello")
		return nil
	})
	afterFlush := store.Count()
	if afterFlush < 3 {
		t.Fatalf("only %d requests arrived", afterFlush)
	}
	time.Sleep(6 * time.Second) // longer than the batch processors' 5 s default
	if store.Count() != afterFlush {
		t.Fatalf("%d more requests arrived while idle", store.Count()-afterFlush)
	}
	if g := timerGoroutines(); len(g) != 0 {
		t.Fatalf("timer goroutines: %v", g)
	}
}

// C002-9, C002-10: everything arrives within 1 second after the request ends.
func TestR013AllTelemetryOfARequestArrivesWithinTheBudget(t *testing.T) {
	store := begin(t)
	mustSetup(t, "ask-boris", "api")
	var ended time.Time
	_ = Do(context.Background(), "GET /ask", func(ctx context.Context) error {
		Logger("x").InfoContext(ctx, "hello")
		ended = time.Now()
		return nil
	})
	reqs := store.Requests()
	if len(reqs) < 3 {
		t.Fatalf("only %d requests arrived", len(reqs))
	}
	for _, r := range reqs {
		if r.At.Before(ended.Add(-100*time.Millisecond)) || r.At.After(ended.Add(budget+slack)) {
			t.Fatalf("%s arrived %v after the request ended", r.Path, r.At.Sub(ended))
		}
	}
}

// C002-9: no periodic reader and no batch processors are configured.
func TestR013NoTimerBasedReaderOrProcessor(t *testing.T) {
	begin(t)
	mustSetup(t, "ask-boris", "api")
	names := componentNames()
	if len(names) != 3 {
		t.Fatalf("components %v", names)
	}
	for _, n := range names {
		if l := strings.ToLower(n); strings.Contains(l, "periodic") || strings.Contains(l, "batch") {
			t.Fatalf("timer-based component %s", n)
		}
	}
}

// C002-9: held data is sent with the next flush.
func TestR013TelemetryHeldOutsideARequestGoesWithTheNextFlush(t *testing.T) {
	store := begin(t)
	mustSetup(t, "ask-boris", "api")
	Logger("startup").Info("starting up")
	oneRequest("GET /ask")
	if count(logBodies(store.Logs()), "starting up") != 1 {
		t.Fatalf("logs %v", logBodies(store.Logs()))
	}
}

// --- R-014: a telemetry failure does not fail the request ----------------------

// C002-11: an unreachable store does not change the answer or raise.
func TestR014RequestCompletesWhenStoreIsDown(t *testing.T) {
	clean(t)
	pointAt(t, "http://"+closedAddr(t), "Bearer test-token-0001")
	mustSetup(t, "ask-boris", "api")
	if answer, _ := timed(handleRequest); answer != "the normal answer" {
		t.Fatalf("answer %q", answer)
	}
}

// C002-11: a refusal is swallowed.
func TestR014RequestCompletesWhenStoreRefuses(t *testing.T) {
	for _, status := range []int{400, 401, 429, 500, 503} {
		t.Run(fmt.Sprint(status), func(t *testing.T) {
			store := begin(t)
			store.SetStatus(status)
			mustSetup(t, "ask-boris", "api")
			if answer, _ := timed(handleRequest); answer != "the normal answer" {
				t.Fatalf("answer %q", answer)
			}
		})
	}
}

// C002-11: a name that does not resolve is swallowed too.
func TestR014RequestCompletesWhenTheAddressDoesNotResolve(t *testing.T) {
	clean(t)
	pointAt(t, "http://store.invalid:4318", "Bearer test-token-0001")
	mustSetup(t, "ask-boris", "api")
	answer, elapsed := timed(handleRequest)
	if answer != "the normal answer" || elapsed > budget+slack {
		t.Fatalf("answer %q after %v", answer, elapsed)
	}
}

// The wrapper reports the caller's own failure and does not swallow it.
func TestR014AnErrorAndAPanicInTheRequestStillPropagate(t *testing.T) {
	store := begin(t)
	mustSetup(t, "ask-boris", "api")
	boom := errors.New("boom")
	if err := Do(context.Background(), "GET /boom", func(context.Context) error { return boom }); !errors.Is(err, boom) {
		t.Fatalf("err %v", err)
	}
	func() {
		defer func() {
			if r := recover(); r != "kaboom" {
				t.Fatalf("recovered %v", r)
			}
		}()
		_ = Do(context.Background(), "GET /panic", func(context.Context) error { panic("kaboom") })
	}()
	spans := store.Spans()
	if len(spans) != 2 {
		t.Fatalf("spans %v", spanNames(spans))
	}
	for _, s := range spans {
		if s.StatusCode != 2 { // STATUS_CODE_ERROR
			t.Fatalf("span %s status %d", s.Name, s.StatusCode)
		}
	}
}

// C002-10: with a store that answers after 5 s, the request is at most 1 s slower.
func TestR014RequestAtMostOneSecondSlower(t *testing.T) {
	store := begin(t)
	mustSetup(t, "ask-boris", "api")
	handleRequest() // warm up
	_, normal := timed(handleRequest)
	store.SetDelay(5 * time.Second)
	answer, slow := timed(handleRequest)
	if answer != "the normal answer" {
		t.Fatalf("answer %q", answer)
	}
	if slow-normal > budget+slack {
		t.Fatalf("slower by %v", slow-normal)
	}
	if slow < budget-100*time.Millisecond {
		t.Fatalf("only %v: the budget is used when the store is slow", slow)
	}
}

// C002-10: concurrent, one budget of 1 s in total, not 1 s each.
func TestR014TheThreeExportsShareOneBudget(t *testing.T) {
	store := begin(t)
	store.SetDelay(5 * time.Second)
	mustSetup(t, "ask-boris", "api")
	_, elapsed := timed(handleRequest)
	if elapsed > budget+slack {
		t.Fatalf("took %v", elapsed)
	}
	reqs := store.Requests()
	signals := map[string]bool{}
	first, last := reqs[0].At, reqs[0].At
	for _, r := range reqs {
		signals[r.Signal] = true
		if r.At.Before(first) {
			first = r.At
		}
		if r.At.After(last) {
			last = r.At
		}
	}
	if len(signals) != 3 {
		t.Fatalf("signals %v", signals)
	}
	if last.Sub(first) >= 500*time.Millisecond {
		t.Fatalf("the three were started %v apart", last.Sub(first))
	}
}

// C002-10: one attempt per signal, even when the store says try again.
func TestR014ExportsAreNotRetried(t *testing.T) {
	store := begin(t)
	store.SetStatus(503)
	mustSetup(t, "ask-boris", "api")
	handleRequest()
	time.Sleep(2500 * time.Millisecond) // an SDK exporter would have retried within this time
	got := [3]int{store.CountOf("traces"), store.CountOf("metrics"), store.CountOf("logs")}
	if got != [3]int{1, 1, 1} {
		t.Fatalf("attempts %v", got)
	}
}

// C002-10: what the store has not accepted is dropped; a later flush does not carry it.
func TestR014UnacceptedTelemetryIsDroppedNotResent(t *testing.T) {
	store := begin(t)
	mustSetup(t, "ask-boris", "api")
	store.SetDelay(3 * time.Second)
	_ = Do(context.Background(), "first request", func(ctx context.Context) error {
		Logger("x").InfoContext(ctx, "first log")
		return nil
	})
	store.SetDelay(0)
	_ = Do(context.Background(), "second request", func(ctx context.Context) error {
		Logger("x").InfoContext(ctx, "second log")
		return nil
	})
	time.Sleep(3200 * time.Millisecond) // until the slow answers to the first flush would have come back
	reqs := store.Requests()
	if count(spanNames(store.Spans()), "first request") != 1 || count(logBodies(store.Logs()), "first log") != 1 {
		t.Fatal("the first request's telemetry was not sent exactly once")
	}
	later := 0
	for _, r := range reqs {
		if r.At.Before(reqs[0].At.Add(500 * time.Millisecond)) {
			continue
		}
		later++
		if count(spanNames(r.Spans), "first request") != 0 || count(logBodies(r.Logs), "first log") != 0 {
			t.Fatalf("a later flush carried dropped data: %s", r.Path)
		}
	}
	if later == 0 {
		t.Fatal("the second flush did not arrive")
	}
}

// C002-10: telemetry dropped while the store was down never arrives later.
func TestR014DataForADownStoreIsNotSentWhenItReturns(t *testing.T) {
	clean(t)
	addr := closedAddr(t)
	pointAt(t, "http://"+addr, "Bearer test-token-0001")
	mustSetup(t, "ask-boris", "api")
	oneRequest("while the store is down")
	l, err := net.Listen("tcp", addr)
	if err != nil {
		t.Skipf("could not take the port back: %v", err)
	}
	store := newReceiverOn(t, l)
	oneRequest("after the store is back")
	if got := spanNames(store.Spans()); !reflect.DeepEqual(got, []string{"after the store is back"}) {
		t.Fatalf("spans %v", got)
	}
}

// C002-11: even a malformed address does not raise into the caller.
func TestR014FlushNeverRaises(t *testing.T) {
	clean(t)
	pointAt(t, "not a url at all", "Bearer test-token-0001")
	mustSetup(t, "ask-boris", "api")
	if handleRequest() != "the normal answer" {
		t.Fatal("answer changed")
	}
	Flush(context.Background())
}

// Using the helper before Setup, or after Shutdown, is harmless.
func TestR014HelperBeforeSetupIsHarmless(t *testing.T) {
	clean(t)
	if handleRequest() != "the normal answer" {
		t.Fatal("answer changed")
	}
	Flush(context.Background())
	Logger("x").Info("nobody listens")
	_, _ = Meter().Int64Counter("x")
	_, s := Tracer().Start(context.Background(), "x")
	s.End()
	AddSecret("abcdefgh12345")
}

// --- R-029: peak memory ----------------------------------------------------------

func rusagePeakBytes(t *testing.T) float64 {
	var ru syscall.Rusage
	if err := syscall.Getrusage(syscall.RUSAGE_SELF, &ru); err != nil {
		t.Skipf("no getrusage: %v", err)
	}
	if runtime.GOOS == "darwin" {
		return float64(ru.Maxrss) // bytes
	}
	return float64(ru.Maxrss) * 1024 // Linux reports KiB
}

// C002-17: a gauge in bytes, named portfolio.process.memory.peak, at each flush.
func TestR029PeakMemoryIsRecorded(t *testing.T) {
	store := begin(t)
	mustSetup(t, "ask-boris", "api")
	oneRequest("GET /ask")
	oneRequest("GET /ask")
	peaks := metricNamed(store.Metrics(), "portfolio.process.memory.peak")
	if len(peaks) != 2 { // one per flush
		t.Fatalf("%d peak points", len(peaks))
	}
	for _, m := range peaks {
		if m.Unit != "By" || m.Type != "gauge" || len(m.Points) != 1 {
			t.Fatalf("metric %+v", m)
		}
	}
	value := peaks[1].Points[0].Value
	if value <= 1_000_000 {
		t.Fatalf("value %v", value)
	}
	if expected := rusagePeakBytes(t); value > expected*1.05+1_000_000 {
		t.Fatalf("value %v above what the OS reports (%v)", value, expected)
	}
}

// C002-17: a larger peak after the process really used more memory.
func TestR029PeakMemoryFollowsARealAllocation(t *testing.T) {
	store := begin(t)
	mustSetup(t, "ask-boris", "api")
	last := func() float64 {
		ms := metricNamed(store.Metrics(), "portfolio.process.memory.peak")
		return ms[len(ms)-1].Points[0].Value
	}
	oneRequest("GET /ask")
	before := last()
	ballast := make([]byte, 150<<20)
	for i := 0; i < len(ballast); i += 4096 {
		ballast[i] = 1 // touch the pages so they are resident
	}
	oneRequest("GET /ask")
	after := last()
	runtime.KeepAlive(ballast)
	if after < before+100<<20 {
		t.Fatalf("peak before %v, after %v", before, after)
	}
}

// --- R-042: no key in telemetry --------------------------------------------------

// C002-3, C002-14: key values are found nowhere in what arrived.
func TestR042KeyValueNeverAppears(t *testing.T) {
	store := begin(t)
	storeToken, envKey, addedKey := markerKey+"-store", markerKey+"-env", markerKey+"-added"
	pointAt(t, store.URL(), "Bearer "+storeToken)
	t.Setenv("PORTFOLIO_PROVIDER_API_KEY", envKey)
	mustSetup(t, "ask-boris", "api")
	AddSecret(addedKey)
	counter, _ := Meter().Int64Counter("portfolio.test.calls")
	log := Logger("ask_boris.api")
	err := Do(context.Background(), "GET /ask?key="+envKey, func(ctx context.Context) error {
		span := trace.SpanFromContext(ctx)
		span.SetAttributes(
			attribute.String("note", "called with "+storeToken),
			attribute.String("http.request.header.authorization", "Bearer "+addedKey),
			attribute.String("http.request.header.cookie", "session=abc"),
			attribute.String("provider_api_key", "anything"),
			attribute.Int("gen_ai.usage.input_tokens", 812),
		)
		span.AddEvent("retrying", trace.WithAttributes(attribute.String("detail", "key "+addedKey)))
		counter.Add(ctx, 1, metric.WithAttributes(attribute.String("who", envKey)))
		log.InfoContext(ctx, "calling with "+addedKey, "auth_token", "x", "ok", envKey)
		log.ErrorContext(ctx, "failed using "+storeToken)
		return fmt.Errorf("upstream refused %s", envKey)
	})
	if err == nil {
		t.Fatal("the request's own error was swallowed")
	}
	raw := string(store.Raw())
	for _, key := range []string{storeToken, envKey, addedKey} {
		if strings.Contains(raw, key) {
			t.Fatalf("key %q found in what arrived", key)
		}
	}
	if strings.Contains(raw, markerKey) {
		t.Fatal("part of a key found in what arrived")
	}
	// The filter is not over-eager: ordinary names and values survive, and the
	// store still got its write token in the header.
	span := store.Spans()[0]
	if span.Attributes["gen_ai.usage.input_tokens"] != int64(812) {
		t.Fatalf("attributes %v", span.Attributes)
	}
	for _, name := range []string{"http.request.header.authorization", "http.request.header.cookie", "provider_api_key"} {
		if _, ok := span.Attributes[name]; ok {
			t.Fatalf("%s was not dropped", name)
		}
	}
	for _, r := range store.Requests() {
		if !r.Authorization {
			t.Fatalf("no Authorization on %s", r.Path)
		}
	}
}

// C002-14: resource attributes are covered too.
func TestR042KeyInResourceAttributeValueIsMasked(t *testing.T) {
	store := begin(t)
	t.Setenv("SOME_SECRET", markerKey)
	mustSetup(t, "ask-boris", markerKey+"-svc")
	oneRequest("GET /ask")
	if store.Count() == 0 || bytes.Contains(store.Raw(), []byte(markerKey)) {
		t.Fatal("the key is in the resource, or nothing arrived")
	}
}

// --- R-053: a visitor's address is not kept --------------------------------------

var addressAttributes = []string{
	"client.address", "client.port", "network.peer.address", "network.peer.port",
	"http.request.header.forwarded", "http.request.header.x-forwarded-for", "http.request.header.x-real-ip",
	"http.client_ip", "net.peer.ip", "net.sock.peer.addr", "net.sock.peer.port", "net.peer.port", "net.peer.name",
}

// C002-15: no address attribute, forwarding header or host-set header reaches the store.
func TestR053ClientAddressNeverAppears(t *testing.T) {
	store := begin(t)
	mustSetup(t, "ask-boris", "api", WithClientAddressHeaders("X-Visitor-Address"))
	counter, _ := Meter().Int64Counter("portfolio.test.calls")
	log := Logger("ask_boris.api")
	incoming := http.Header{}
	for _, name := range []string{"X-Forwarded-For", "X-Real-IP", "X-Visitor-Address"} {
		incoming.Set(name, markerAddress)
	}
	incoming.Set("Forwarded", "for="+markerAddress)
	_ = Do(context.Background(), "GET /ask", func(ctx context.Context) error {
		span := trace.SpanFromContext(ctx)
		for _, name := range addressAttributes {
			span.SetAttributes(attribute.String(name, markerAddress))
		}
		span.SetAttributes(attribute.String("http.request.header.x-visitor-address", markerAddress), attribute.String("http.route", "/ask"))
		counter.Add(ctx, 1, metric.WithAttributes(attribute.String("client.address", markerAddress), attribute.String("http.route", "/ask")))
		log.InfoContext(ctx, "served", "client.address", markerAddress, "network.peer.address", markerAddress)
		span.AddEvent("seen", trace.WithAttributes(attribute.String("client.address", markerAddress)))
		return nil
	}, FromHeaders(incoming))
	if bytes.Contains(store.Raw(), []byte(markerAddress)) {
		t.Fatal("the address arrived")
	}
	if spans := store.Spans(); len(spans) != 1 || !reflect.DeepEqual(spans[0].Attributes, attrs{"http.route": "/ask"}) {
		t.Fatalf("span attributes %v", store.Spans()[0].Attributes)
	}
	point := metricNamed(store.Metrics(), "portfolio.test.calls")[0]
	if !reflect.DeepEqual(point.Points[0].Attributes, attrs{"http.route": "/ask"}) {
		t.Fatalf("metric attributes %v", point.Points[0].Attributes)
	}
	if l := store.Logs()[0]; l.Attributes["client.address"] != nil || l.Attributes["network.peer.address"] != nil {
		t.Fatalf("log attributes %v", l.Attributes)
	}
}

// C002-15: the wrapper reads trace context from the headers and nothing else.
func TestR053IncomingHeadersAreNotRecorded(t *testing.T) {
	store := begin(t)
	mustSetup(t, "ask-boris", "api")
	h := http.Header{"X-Forwarded-For": {markerAddress}, "Cookie": {"a=b"}}
	_ = Do(context.Background(), "GET /ask", func(context.Context) error { return nil }, FromHeaders(h))
	raw := store.Raw()
	if bytes.Contains(raw, []byte(markerAddress)) || bytes.Contains(raw, []byte("a=b")) {
		t.Fatal("a header value arrived")
	}
}

// C002-15: the net/http middleware records neither the peer, the forwarding headers nor credentials.
func TestR053MiddlewareDoesNotRecordTheClient(t *testing.T) {
	store := begin(t)
	mustSetup(t, "ask-boris", "api", WithClientAddressHeaders("X-Visitor-Address"))
	h := Middleware(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		Logger("api").InfoContext(r.Context(), "served")
	}))
	req := httptest.NewRequest("GET", "/ask", nil)
	req.RemoteAddr = markerAddress + ":54321"
	req.Header.Set("X-Forwarded-For", markerAddress)
	req.Header.Set("Forwarded", "for="+markerAddress)
	req.Header.Set("X-Visitor-Address", markerAddress)
	req.Header.Set("Cookie", "session=cookie-value-1")
	req.Header.Set("Authorization", "Bearer bearer-value-1")
	h.ServeHTTP(httptest.NewRecorder(), req)
	Wait(context.Background())
	raw := store.Raw()
	if store.Count() < 3 {
		t.Fatal("nothing arrived")
	}
	for _, v := range []string{markerAddress, "cookie-value-1", "bearer-value-1"} {
		if bytes.Contains(raw, []byte(v)) {
			t.Fatalf("%q arrived", v)
		}
	}
}
