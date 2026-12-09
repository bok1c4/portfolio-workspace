// Command health is the health address the site checks to learn whether a
// demo on the stage 2 cluster can be used (R-074, C-013, D-036;
// platform/docs/design-stage-2.md, "The health address").
//
// GET / answers, as JSON, {"version": 1, "checked_at": ..., "demos": {name:
// "ready" | "not_ready"}} and nothing else (R-082). Each demo is asked at
// its own readiness address inside the cluster, with a 1-second limit, at
// most once every 15 seconds: a request finds the last answers if they are
// fresh enough, and asks again otherwise. Nothing runs between requests.
// The site's pages may read the answer from a visitor's browser
// (Access-Control-Allow-Origin for the site's one origin, as C-006 names it,
// and any other origin HEALTH_ALLOWED_ORIGINS adds). GET
// /healthz answers "ok" for the cluster's own probes.
//
// Configuration: PORT (default 8080); HEALTH_DEMOS, the path of a JSON file
// mapping each demo's name to its readiness address (default
// /etc/health/demos.json); HEALTH_ALLOWED_ORIGINS, comma-separated
// (default https://bok1c4.com). Telemetry is
// configured by the helper's own variables, as for every service.
package main

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"log"
	"net"
	"net/http"
	"os"
	"os/signal"
	"regexp"
	"strings"
	"sync"
	"syscall"
	"time"

	"github.com/bok1c4/portfolio-workspace/platform/lib/go/telemetry"
)

const (
	projectName = "platform"
	serviceName = "health"
	// demoTimeout bounds one demo's answer; all demos are asked at once, so
	// a request waits at most this long (R-074 allows 2 seconds).
	demoTimeout = time.Second
	// cacheFor is how long the last answers are given before the demos are
	// asked again.
	cacheFor = 15 * time.Second
	grace    = 8 * time.Second
)

var demoName = regexp.MustCompile(`^[a-z0-9][a-z0-9-]{0,62}$`)

// checker asks the demos and keeps their last answers.
type checker struct {
	demos   map[string]string
	client  *http.Client
	maxAge  time.Duration
	now     func() time.Time
	origins map[string]bool

	mu      sync.Mutex
	checked time.Time
	states  map[string]string
}

type answer struct {
	Version   int               `json:"version"`
	CheckedAt string            `json:"checked_at"`
	Demos     map[string]string `json:"demos"`
}

// current returns the demos' states, asking them again when the last answers
// are older than maxAge. Concurrent requests share one round of asking.
func (c *checker) current(ctx context.Context) (time.Time, map[string]string) {
	c.mu.Lock()
	defer c.mu.Unlock()
	now := c.now()
	if c.states != nil && now.Sub(c.checked) < c.maxAge {
		return c.checked, c.states
	}
	// The demos are asked with a context that does not end with this
	// request: a client that disconnects must not store every demo as
	// not_ready for the whole cache period. Each ask is still bounded by
	// demoTimeout.
	ctx = context.WithoutCancel(ctx)
	states := make(map[string]string, len(c.demos))
	var wg sync.WaitGroup
	var smu sync.Mutex
	for name, url := range c.demos {
		wg.Add(1)
		go func() {
			defer wg.Done()
			state := "not_ready"
			if c.ready(ctx, url) {
				state = "ready"
			}
			smu.Lock()
			states[name] = state
			smu.Unlock()
		}()
	}
	wg.Wait()
	c.checked, c.states = now, states
	return c.checked, c.states
}

// ready reports whether the demo's readiness address answers 2xx in time.
func (c *checker) ready(ctx context.Context, url string) bool {
	ctx, cancel := context.WithTimeout(ctx, demoTimeout)
	defer cancel()
	req, err := http.NewRequestWithContext(ctx, http.MethodGet, url, nil)
	if err != nil {
		return false
	}
	resp, err := c.client.Do(req)
	if err != nil {
		return false
	}
	_ = resp.Body.Close()
	return resp.StatusCode >= 200 && resp.StatusCode < 300
}

func (c *checker) handler() http.Handler {
	mux := http.NewServeMux()
	mux.HandleFunc("GET /healthz", func(w http.ResponseWriter, _ *http.Request) {
		w.Header().Set("Content-Type", "text/plain; charset=utf-8")
		_, _ = w.Write([]byte("ok"))
	})
	mux.HandleFunc("GET /{$}", func(w http.ResponseWriter, r *http.Request) {
		if origin := r.Header.Get("Origin"); c.origins[origin] {
			w.Header().Set("Access-Control-Allow-Origin", origin)
		}
		w.Header().Set("Vary", "Origin")
		w.Header().Set("Cache-Control", "no-store")
		w.Header().Set("Content-Type", "application/json")
		checked, states := c.current(r.Context())
		_ = json.NewEncoder(w).Encode(answer{Version: 1, CheckedAt: checked.UTC().Format(time.RFC3339), Demos: states})
	})
	return mux
}

// readDemos reads the demos' file: a JSON object of name to address.
func readDemos(path string) (map[string]string, error) {
	data, err := os.ReadFile(path)
	if err != nil {
		return nil, err
	}
	var demos map[string]string
	if err := json.Unmarshal(data, &demos); err != nil {
		return nil, fmt.Errorf("%s: %w", path, err)
	}
	for name, url := range demos {
		if !demoName.MatchString(name) {
			return nil, fmt.Errorf("%s: demo name %q is not lower-case letters, digits and hyphens", path, name)
		}
		if !strings.HasPrefix(url, "http://") && !strings.HasPrefix(url, "https://") {
			return nil, fmt.Errorf("%s: demo %q: address is not http(s)", path, name)
		}
	}
	return demos, nil
}

func envOr(name, fallback string) string {
	if v := os.Getenv(name); v != "" {
		return v
	}
	return fallback
}

func serve(ctx context.Context, ln net.Listener, c *checker, wait time.Duration) error {
	srv := &http.Server{Handler: telemetry.Middleware(c.handler()), ReadHeaderTimeout: 5 * time.Second}
	errc := make(chan error, 1)
	go func() { errc <- srv.Serve(ln) }()
	var serveErr error
	select {
	case serveErr = <-errc:
	case <-ctx.Done():
		stopCtx, cancel := context.WithTimeout(context.Background(), wait)
		serveErr = srv.Shutdown(stopCtx)
		cancel()
		<-errc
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
	if err := telemetry.Setup(projectName, serviceName); err != nil {
		log.Fatalf("health: %v", err)
	}
	demos, err := readDemos(envOr("HEALTH_DEMOS", "/etc/health/demos.json"))
	if err != nil {
		log.Fatalf("health: %v", err)
	}
	origins := map[string]bool{}
	for _, o := range strings.Split(envOr("HEALTH_ALLOWED_ORIGINS", "https://bok1c4.com"), ",") {
		if o = strings.TrimSpace(o); o != "" {
			origins[o] = true
		}
	}
	c := &checker{demos: demos, client: &http.Client{Timeout: demoTimeout}, maxAge: cacheFor, now: time.Now, origins: origins}
	ln, err := net.Listen("tcp", ":"+envOr("PORT", "8080"))
	if err != nil {
		log.Fatalf("health: %v", err)
	}
	ctx, stop := signal.NotifyContext(context.Background(), syscall.SIGINT, syscall.SIGTERM)
	defer stop()
	log.Printf("health: listening on %s, %d demos", ln.Addr(), len(demos))
	if err := serve(ctx, ln, c, grace); err != nil {
		log.Fatalf("health: %v", err)
	}
	log.Print("health: stopped")
}
