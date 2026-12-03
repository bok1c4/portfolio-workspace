// Command probe is platform's own sample service: a tiny HTTP server that
// uses the telemetry helper the way every project's service will, and that
// has nothing to do while no request arrives (R-013, R-026), so a Railway
// service built from it can sleep.
//
// Routes: GET /healthz answers "ok"; GET / answers a small JSON document with
// the service name and the number of requests handled so far.
//
// Configuration: PORT (default 8080). Telemetry is configured by the
// helper's own variables (OTEL_EXPORTER_OTLP_ENDPOINT, OTEL_EXPORTER_OTLP_HEADERS,
// PLATFORM_ENVIRONMENT); with none set, nothing is sent anywhere.
package main

import (
	"context"
	"encoding/json"
	"errors"
	"log"
	"net"
	"net/http"
	"os"
	"os/signal"
	"sync/atomic"
	"syscall"
	"time"

	"github.com/bok1c4/portfolio-workspace/platform/lib/go/telemetry"
)

const (
	projectName = "platform"
	serviceName = "probe"
	// grace bounds how long shutdown waits for requests and for the last
	// telemetry flush. Railway sends SIGKILL some seconds after SIGTERM.
	grace = 8 * time.Second
)

// setupTelemetry starts the helper. It makes no network call.
func setupTelemetry() error {
	return telemetry.Setup(projectName, serviceName)
}

// instrument wraps h so each request is traced and its telemetry is sent when
// the request ends, and at no other time.
func instrument(h http.Handler) http.Handler { return telemetry.Middleware(h) }

// newHandler returns the probe's routes. Each handler counts the request it
// serves; the count lives in memory and starts again from zero on a restart.
func newHandler() http.Handler {
	var requests atomic.Int64
	mux := http.NewServeMux()
	mux.HandleFunc("GET /healthz", func(w http.ResponseWriter, _ *http.Request) {
		requests.Add(1)
		w.Header().Set("Content-Type", "text/plain; charset=utf-8")
		_, _ = w.Write([]byte("ok"))
	})
	mux.HandleFunc("GET /{$}", func(w http.ResponseWriter, _ *http.Request) {
		n := requests.Add(1)
		w.Header().Set("Content-Type", "application/json")
		_ = json.NewEncoder(w).Encode(map[string]any{"service": serviceName, "requests": n})
	})
	return mux
}

// listenAddr is ":" and the PORT variable, or ":8080" when it is empty.
func listenAddr() string {
	if p := os.Getenv("PORT"); p != "" {
		return ":" + p
	}
	return ":8080"
}

// serve answers requests on ln until ctx ends. It then stops the server
// gracefully, waits for the telemetry of the requests just served to be sent,
// and shuts the helper down, so the last request's telemetry is not lost.
func serve(ctx context.Context, ln net.Listener, wait time.Duration) error {
	srv := &http.Server{Handler: instrument(newHandler()), ReadHeaderTimeout: 5 * time.Second}
	errc := make(chan error, 1)
	go func() { errc <- srv.Serve(ln) }()

	var serveErr error
	select {
	case serveErr = <-errc: // the listener failed before any signal
	case <-ctx.Done():
		stopCtx, cancel := context.WithTimeout(context.Background(), wait)
		serveErr = srv.Shutdown(stopCtx)
		cancel()
		<-errc // Serve returns http.ErrServerClosed once Shutdown has begun
	}
	flushCtx, cancel := context.WithTimeout(context.Background(), wait)
	defer cancel()
	telemetry.Wait(flushCtx)
	_ = telemetry.Shutdown(flushCtx)
	if errors.Is(serveErr, http.ErrServerClosed) {
		return nil
	}
	return serveErr
}

func main() {
	if err := setupTelemetry(); err != nil {
		log.Fatalf("probe: %v", err)
	}
	ln, err := net.Listen("tcp", listenAddr())
	if err != nil {
		log.Fatalf("probe: %v", err)
	}
	ctx, stop := signal.NotifyContext(context.Background(), syscall.SIGINT, syscall.SIGTERM)
	defer stop()
	log.Printf("probe: listening on %s", ln.Addr())
	if err := serve(ctx, ln, grace); err != nil {
		log.Fatalf("probe: %v", err)
	}
	log.Print("probe: stopped")
}
