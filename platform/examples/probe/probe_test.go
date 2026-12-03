package main

import (
	"context"
	"encoding/json"
	"io"
	"net"
	"net/http"
	"net/http/httptest"
	"os"
	"runtime"
	"strings"
	"sync/atomic"
	"testing"
	"time"

	"github.com/bok1c4/portfolio-workspace/platform/lib/go/telemetry"
)

func get(t *testing.T, h http.Handler, path string) *httptest.ResponseRecorder {
	t.Helper()
	rec := httptest.NewRecorder()
	h.ServeHTTP(rec, httptest.NewRequest(http.MethodGet, path, nil))
	return rec
}

// TestR013ProbeHealthzAnswersOK proves the probe's health route: 200 and "ok".
func TestR013ProbeHealthzAnswersOK(t *testing.T) {
	rec := get(t, newHandler(), "/healthz")
	if rec.Code != 200 || rec.Body.String() != "ok" {
		t.Fatalf("status %d, body %q", rec.Code, rec.Body.String())
	}
}

// TestR013ProbeRootReportsServiceAndAnIncreasingCount proves the probe's root
// route: JSON with the service name and a count that only goes up.
func TestR013ProbeRootReportsServiceAndAnIncreasingCount(t *testing.T) {
	h := newHandler()
	last := 0
	for i := 0; i < 3; i++ {
		rec := get(t, h, "/")
		if rec.Code != 200 || !strings.HasPrefix(rec.Header().Get("Content-Type"), "application/json") {
			t.Fatalf("status %d, content type %q", rec.Code, rec.Header().Get("Content-Type"))
		}
		var body struct {
			Service  string `json:"service"`
			Requests int    `json:"requests"`
		}
		if err := json.Unmarshal(rec.Body.Bytes(), &body); err != nil {
			t.Fatal(err)
		}
		if body.Service != "probe" || body.Requests <= last {
			t.Fatalf("body %+v after count %d", body, last)
		}
		last = body.Requests
	}
}

// TestR013ProbeOnlyKnownRoutesAnswer proves the routes are exactly the two
// asked for: any other path or method is refused.
func TestR013ProbeOnlyKnownRoutesAnswer(t *testing.T) {
	h := newHandler()
	if rec := get(t, h, "/nope"); rec.Code != http.StatusNotFound {
		t.Fatalf("/nope: status %d", rec.Code)
	}
	rec := httptest.NewRecorder()
	h.ServeHTTP(rec, httptest.NewRequest(http.MethodPost, "/", nil))
	if rec.Code != http.StatusMethodNotAllowed {
		t.Fatalf("POST /: status %d", rec.Code)
	}
}

// TestR013ProbePortDefaultsTo8080 proves PORT is read and defaults to 8080.
func TestR013ProbePortDefaultsTo8080(t *testing.T) {
	t.Setenv("PORT", "")
	if got := listenAddr(); got != ":8080" {
		t.Fatalf("default %q", got)
	}
	t.Setenv("PORT", "9191")
	if got := listenAddr(); got != ":9191" {
		t.Fatalf("PORT=9191 gave %q", got)
	}
}

// receiver counts the OTLP requests it gets, standing in for the store.
type receiver struct {
	*httptest.Server
	n atomic.Int64
}

func newReceiver(t *testing.T) *receiver {
	t.Helper()
	r := &receiver{}
	r.Server = httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, req *http.Request) {
		_, _ = io.Copy(io.Discard, req.Body)
		r.n.Add(1)
	}))
	t.Cleanup(r.Close)
	return r
}

// TestR013ProbeSendsNothingBetweenRequests proves R-013: with a store
// configured, a request is followed by its telemetry and then by silence.
func TestR013ProbeSendsNothingBetweenRequests(t *testing.T) {
	rcv := newReceiver(t)
	t.Setenv("OTEL_EXPORTER_OTLP_ENDPOINT", rcv.URL)
	if err := setupTelemetry(); err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { _ = telemetry.Shutdown(context.Background()) })
	if got := rcv.n.Load(); got != 0 {
		t.Fatalf("%d requests sent by Setup alone", got)
	}
	srv := httptest.NewServer(instrument(newHandler()))
	defer srv.Close()
	resp, err := http.Get(srv.URL + "/")
	if err != nil {
		t.Fatal(err)
	}
	_ = resp.Body.Close()
	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()
	telemetry.Wait(ctx)
	after := rcv.n.Load()
	if after == 0 {
		t.Fatal("the request's telemetry was never sent")
	}
	time.Sleep(600 * time.Millisecond) // longer than any retry or flush interval the helper could hide
	if got := rcv.n.Load(); got != after {
		t.Fatalf("telemetry was sent with no request: %d then %d", after, got)
	}
}

// TestR026ProbeHasNoBackgroundWork proves R-026: starting the probe's
// telemetry and serving a request leaves no goroutine behind, so nothing can
// keep the service awake.
func TestR026ProbeHasNoBackgroundWork(t *testing.T) {
	t.Setenv("OTEL_EXPORTER_OTLP_ENDPOINT", "")
	runtime.GC()
	before := runtime.NumGoroutine()
	if err := setupTelemetry(); err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { _ = telemetry.Shutdown(context.Background()) })
	h := instrument(newHandler())
	for i := 0; i < 3; i++ {
		if rec := get(t, h, "/healthz"); rec.Code != 200 {
			t.Fatalf("status %d", rec.Code)
		}
	}
	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()
	telemetry.Wait(ctx)
	time.Sleep(100 * time.Millisecond)
	if after := runtime.NumGoroutine(); after > before {
		buf := make([]byte, 1<<16)
		t.Fatalf("goroutines went from %d to %d:\n%s", before, after, buf[:runtime.Stack(buf, true)])
	}
}

// TestR026ProbeSourceStartsNoTimer proves R-026 at the source: the probe
// creates no ticker or timer-driven function of its own.
func TestR026ProbeSourceStartsNoTimer(t *testing.T) {
	src, err := os.ReadFile("main.go")
	if err != nil {
		t.Fatal(err)
	}
	for _, banned := range []string{"time.NewTicker", "time.Tick(", "time.AfterFunc", "time.NewTimer"} {
		if strings.Contains(string(src), banned) {
			t.Errorf("main.go uses %s", banned)
		}
	}
}

// TestR013ProbeWorksWithNoTelemetryEndpoint proves the probe answers when no
// endpoint is set: Setup makes no call and the request is served.
func TestR013ProbeWorksWithNoTelemetryEndpoint(t *testing.T) {
	t.Setenv("OTEL_EXPORTER_OTLP_ENDPOINT", "")
	if err := setupTelemetry(); err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { _ = telemetry.Shutdown(context.Background()) })
	if rec := get(t, instrument(newHandler()), "/"); rec.Code != 200 {
		t.Fatalf("status %d", rec.Code)
	}
}

// TestR013ProbeShutsDownGracefullyAndKeepsTheLastRequestsTelemetry proves that
// when the context ends (SIGTERM in main) the server stops cleanly and the
// telemetry of the last request has been sent before serve returns.
func TestR013ProbeShutsDownGracefullyAndKeepsTheLastRequestsTelemetry(t *testing.T) {
	rcv := newReceiver(t)
	t.Setenv("OTEL_EXPORTER_OTLP_ENDPOINT", rcv.URL)
	if err := setupTelemetry(); err != nil {
		t.Fatal(err)
	}
	ln, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatal(err)
	}
	ctx, stop := context.WithCancel(context.Background())
	done := make(chan error, 1)
	go func() { done <- serve(ctx, ln, 5*time.Second) }()

	resp, err := http.Get("http://" + ln.Addr().String() + "/healthz")
	if err != nil {
		t.Fatal(err)
	}
	_ = resp.Body.Close()
	stop()
	select {
	case err := <-done:
		if err != nil {
			t.Fatalf("serve returned %v", err)
		}
	case <-time.After(10 * time.Second):
		t.Fatal("serve did not return after the context ended")
	}
	if rcv.n.Load() == 0 {
		t.Fatal("the last request's telemetry was lost at shutdown")
	}
	// Shutdown has run: the helper is a no-op now and a new request sends nothing.
	n := rcv.n.Load()
	get(t, instrument(newHandler()), "/")
	time.Sleep(200 * time.Millisecond)
	if rcv.n.Load() != n {
		t.Fatal("telemetry still active after serve returned")
	}
}
