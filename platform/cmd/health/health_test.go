package main

import (
	"context"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"reflect"
	"strings"
	"sync/atomic"
	"testing"
	"time"
)

// demo starts a fake demo whose readiness address answers with code, after
// delay. It counts the requests it gets.
func demo(t *testing.T, code int, delay time.Duration) (*httptest.Server, *atomic.Int64) {
	t.Helper()
	var n atomic.Int64
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		n.Add(1)
		select {
		case <-time.After(delay):
		case <-r.Context().Done():
			return
		}
		w.WriteHeader(code)
	}))
	t.Cleanup(srv.Close)
	return srv, &n
}

func newTestChecker(demos map[string]string) *checker {
	return &checker{
		demos:   demos,
		client:  &http.Client{Timeout: demoTimeout},
		maxAge:  cacheFor,
		now:     time.Now,
		origins: map[string]bool{"https://bok1c4.com": true},
	}
}

func get(t *testing.T, h http.Handler, path, origin string) *httptest.ResponseRecorder {
	t.Helper()
	req := httptest.NewRequest(http.MethodGet, path, nil)
	if origin != "" {
		req.Header.Set("Origin", origin)
	}
	rec := httptest.NewRecorder()
	h.ServeHTTP(rec, req)
	return rec
}

func decode(t *testing.T, rec *httptest.ResponseRecorder) map[string]any {
	t.Helper()
	var body map[string]any
	if err := json.Unmarshal(rec.Body.Bytes(), &body); err != nil {
		t.Fatalf("answer is not JSON: %v: %q", err, rec.Body.String())
	}
	return body
}

func TestR074ReadyDemoIsReported(t *testing.T) {
	ok, _ := demo(t, http.StatusOK, 0)
	rec := get(t, newTestChecker(map[string]string{"probe": ok.URL}).handler(), "/", "")
	if rec.Code != http.StatusOK {
		t.Fatalf("status %d", rec.Code)
	}
	body := decode(t, rec)
	if got := body["demos"].(map[string]any)["probe"]; got != "ready" {
		t.Fatalf("probe = %v, want ready", got)
	}
}

func TestR074DemoThatFailsOrIsSlowIsNotReady(t *testing.T) {
	failing, _ := demo(t, http.StatusServiceUnavailable, 0)
	slow, _ := demo(t, http.StatusOK, 3*demoTimeout)
	c := newTestChecker(map[string]string{"failing": failing.URL, "slow": slow.URL, "absent": "http://127.0.0.1:1/healthz"})
	start := time.Now()
	body := decode(t, get(t, c.handler(), "/", ""))
	if took := time.Since(start); took > 2*time.Second {
		t.Fatalf("answer took %v; R-074 allows 2 seconds", took)
	}
	for _, name := range []string{"failing", "slow", "absent"} {
		if got := body["demos"].(map[string]any)[name]; got != "not_ready" {
			t.Errorf("%s = %v, want not_ready", name, got)
		}
	}
}

func TestR074AnswerHoldsOnlyTheFieldsOfC013(t *testing.T) {
	ok, _ := demo(t, http.StatusOK, 0)
	body := decode(t, get(t, newTestChecker(map[string]string{"probe": ok.URL}).handler(), "/", ""))
	var keys []string
	for k := range body {
		keys = append(keys, k)
	}
	want := map[string]bool{"version": true, "checked_at": true, "demos": true}
	if len(keys) != len(want) {
		t.Fatalf("fields %v, want exactly version, checked_at, demos", keys)
	}
	for _, k := range keys {
		if !want[k] {
			t.Fatalf("unexpected field %q", k)
		}
	}
	if body["version"] != float64(1) {
		t.Fatalf("version = %v", body["version"])
	}
	if _, err := time.Parse(time.RFC3339, body["checked_at"].(string)); err != nil {
		t.Fatalf("checked_at: %v", err)
	}
}

func TestR082AnswerNamesNoAddress(t *testing.T) {
	ok, _ := demo(t, http.StatusOK, 0)
	rec := get(t, newTestChecker(map[string]string{"probe": ok.URL}).handler(), "/", "")
	if strings.Contains(rec.Body.String(), "127.0.0.1") || strings.Contains(rec.Body.String(), "http") {
		t.Fatalf("answer names an address: %s", rec.Body.String())
	}
	for name := range rec.Header() {
		if strings.EqualFold(name, "Server") {
			t.Fatalf("answer has a Server header")
		}
	}
}

func TestR074SiteMayReadItFromAVisitorsBrowser(t *testing.T) {
	ok, _ := demo(t, http.StatusOK, 0)
	h := newTestChecker(map[string]string{"probe": ok.URL}).handler()
	for _, origin := range []string{"https://bok1c4.com"} {
		rec := get(t, h, "/", origin)
		if got := rec.Header().Get("Access-Control-Allow-Origin"); got != origin {
			t.Errorf("origin %s: Access-Control-Allow-Origin = %q", origin, got)
		}
		if rec.Header().Get("Vary") != "Origin" {
			t.Errorf("origin %s: no Vary: Origin", origin)
		}
	}
	// C-006: the site's one origin; `www` is not the site.
	for _, other := range []string{"https://www.bok1c4.com", "https://elsewhere.example"} {
		rec := get(t, h, "/", other)
		if got := rec.Header().Get("Access-Control-Allow-Origin"); got != "" {
			t.Errorf("origin %s was allowed: %q", other, got)
		}
	}
}

func TestR074AnswerIsNotCachedByTheBrowser(t *testing.T) {
	ok, _ := demo(t, http.StatusOK, 0)
	rec := get(t, newTestChecker(map[string]string{"probe": ok.URL}).handler(), "/", "")
	if rec.Header().Get("Cache-Control") != "no-store" {
		t.Fatalf("Cache-Control = %q", rec.Header().Get("Cache-Control"))
	}
	if rec.Header().Get("Content-Type") != "application/json" {
		t.Fatalf("Content-Type = %q", rec.Header().Get("Content-Type"))
	}
}

func TestR074DemosAreAskedAtMostOnceInTheCachePeriod(t *testing.T) {
	ok, n := demo(t, http.StatusOK, 0)
	c := newTestChecker(map[string]string{"probe": ok.URL})
	now := time.Date(2026, 12, 9, 10, 0, 0, 0, time.UTC)
	c.now = func() time.Time { return now }
	h := c.handler()
	for i := 0; i < 5; i++ {
		get(t, h, "/", "")
	}
	if n.Load() != 1 {
		t.Fatalf("demo asked %d times in one period, want 1", n.Load())
	}
	now = now.Add(cacheFor + time.Second)
	get(t, h, "/", "")
	if n.Load() != 2 {
		t.Fatalf("demo asked %d times after the period, want 2", n.Load())
	}
}

func TestR074OnlyKnownRoutesAnswer(t *testing.T) {
	h := newTestChecker(nil).handler()
	if rec := get(t, h, "/healthz", ""); rec.Code != http.StatusOK || rec.Body.String() != "ok" {
		t.Fatalf("/healthz: %d %q", rec.Code, rec.Body.String())
	}
	if rec := get(t, h, "/other", ""); rec.Code != http.StatusNotFound {
		t.Fatalf("/other: %d", rec.Code)
	}
	req := httptest.NewRequest(http.MethodPost, "/", nil)
	rec := httptest.NewRecorder()
	h.ServeHTTP(rec, req)
	if rec.Code != http.StatusMethodNotAllowed {
		t.Fatalf("POST /: %d", rec.Code)
	}
}

func TestR074DemosAreReadFromTheirFile(t *testing.T) {
	path := filepath.Join(t.TempDir(), "demos.json")
	if err := os.WriteFile(path, []byte(`{"probe": "http://probe.demos.svc.cluster.local:8080/healthz"}`), 0o600); err != nil {
		t.Fatal(err)
	}
	got, err := readDemos(path)
	if err != nil {
		t.Fatal(err)
	}
	want := map[string]string{"probe": "http://probe.demos.svc.cluster.local:8080/healthz"}
	if !reflect.DeepEqual(got, want) {
		t.Fatalf("got %v", got)
	}
	if _, err := readDemos(filepath.Join(t.TempDir(), "absent.json")); err == nil {
		t.Fatal("a missing file was accepted")
	}
	bad := filepath.Join(t.TempDir(), "bad.json")
	_ = os.WriteFile(bad, []byte(`{"Probe Demo": "x"}`), 0o600)
	if _, err := readDemos(bad); err == nil {
		t.Fatal("a demo name outside [a-z0-9-] was accepted")
	}
}

func TestR074ShutsDownWhenAsked(t *testing.T) {
	c := newTestChecker(nil)
	ctx, cancel := context.WithCancel(context.Background())
	srv := httptest.NewUnstartedServer(nil)
	ln := srv.Listener
	done := make(chan error, 1)
	go func() { done <- serve(ctx, ln, c, time.Second) }()
	cancel()
	select {
	case err := <-done:
		if err != nil {
			t.Fatal(err)
		}
	case <-time.After(5 * time.Second):
		t.Fatal("serve did not return")
	}
}

func TestR074ACancelledRequestDoesNotMarkDemosOffline(t *testing.T) {
	ok, _ := demo(t, http.StatusOK, 200*time.Millisecond)
	h := newTestChecker(map[string]string{"probe": ok.URL}).handler()
	ctx, cancel := context.WithTimeout(context.Background(), 20*time.Millisecond)
	defer cancel()
	req := httptest.NewRequest(http.MethodGet, "/", nil).WithContext(ctx)
	h.ServeHTTP(httptest.NewRecorder(), req) // the client is gone before the demo answers
	body := decode(t, get(t, h, "/", ""))    // within the cache period
	if got := body["demos"].(map[string]any)["probe"]; got != "ready" {
		t.Fatalf("probe = %v after a cancelled request, want ready", got)
	}
}
