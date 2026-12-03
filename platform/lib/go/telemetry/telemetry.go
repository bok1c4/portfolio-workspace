// Package telemetry implements contract C-002 (platform/contracts/c-002-telemetry.md).
//
// Typical use:
//
//	telemetry.Setup("ask-boris", "api")      // once, at start-up; no network call
//	http.ListenAndServe(addr, telemetry.Middleware(mux))
//
//	// inside a handler: use the request's context so logs carry the span
//	telemetry.Logger("api").InfoContext(r.Context(), "answering")
//	telemetry.Inject(r.Context(), outgoing.Header) // headers for another service
//
// The request wrapper (StartRequest and End, Do, Middleware) starts the
// request's span and, when the request ends, flushes all three signals once
// (C002-9). Nothing is exported on a timer: there is no periodic metric reader
// and no batch processor, so no goroutine of this package runs between
// requests (C002-9, R-013).
//
// The buffers that hold spans, log records and metrics until the flush are
// process-wide, not per request: a flush sends whatever is held at that moment,
// including what concurrent requests have produced. Everything is safe for
// concurrent use. At most maxConcurrentFlushes flushes run at once; a flush
// that finds them all busy drops its data (C002-10).
//
// Environment (C002-2): OTEL_EXPORTER_OTLP_ENDPOINT, OTEL_EXPORTER_OTLP_HEADERS
// and PLATFORM_ENVIRONMENT. The per-signal variables, OTEL_RESOURCE_ATTRIBUTES,
// OTEL_SERVICE_NAME, the OTEL_*_EXPORTER selectors, the sampler and the timeout
// variables are not read, so they cannot add a destination or break a rule.
//
// Go has no ambient "current span": log with the *Context methods of the
// logger and pass the request's context on, or the log record carries no
// trace id (C002-8).
//
// Nothing here returns an error or panics into the caller's request, except
// Setup, which refuses to start without a project and a service (C002-5).
// Before Setup and after Shutdown every function is a harmless no-op.
package telemetry

import (
	"context"
	"crypto/rand"
	"crypto/tls"
	"encoding/binary"
	"encoding/hex"
	"errors"
	"fmt"
	"log/slog"
	"net"
	"net/http"
	"net/url"
	"os"
	"strings"
	"sync"
	"sync/atomic"
	"time"

	"go.opentelemetry.io/otel/attribute"
	"go.opentelemetry.io/otel/metric"
	metricnoop "go.opentelemetry.io/otel/metric/noop"
	sdklog "go.opentelemetry.io/otel/sdk/log"
	sdkmetric "go.opentelemetry.io/otel/sdk/metric"
	"go.opentelemetry.io/otel/sdk/metric/metricdata"
	"go.opentelemetry.io/otel/sdk/resource"
	sdktrace "go.opentelemetry.io/otel/sdk/trace"
	"go.opentelemetry.io/otel/trace"
	tracenoop "go.opentelemetry.io/otel/trace/noop"
)

const (
	budget               = time.Second // C002-10: one budget for the three exports together
	peakMemoryMetric     = "portfolio.process.memory.peak"
	maxHeld              = 4096 // held, unsent items per signal; the oldest are dropped beyond this
	maxConcurrentFlushes = 16
	scopeName            = "portfolio_platform"
	unattributed         = "unattributed"
)

// ErrConfig is wrapped by the error Setup returns when it cannot start (C002-5).
var ErrConfig = errors.New("telemetry: cannot start")

type options struct {
	secrets []string
	headers []string
}

// Option configures Setup.
type Option func(*options)

// WithSecrets registers key values to mask everywhere, besides the store's
// token and the values of environment variables whose names contain the
// word KEY, TOKEN, SECRET, PASSWORD or CREDENTIAL (C002-14).
func WithSecrets(values ...string) Option {
	return func(o *options) { o.secrets = append(o.secrets, values...) }
}

// WithClientAddressHeaders names request headers the host sets with the
// visitor's address. They are dropped like the forwarding headers and their
// values are masked while the request is handled (C002-15).
func WithClientAddressHeaders(names ...string) Option {
	return func(o *options) { o.headers = append(o.headers, names...) }
}

type state struct {
	resource  *resource.Resource
	endpoint  string
	headers   map[string]string
	filter    *filter
	spans     *heldSpans
	logs      *heldLogs
	reader    *sdkmetric.ManualReader
	tp        *sdktrace.TracerProvider
	lp        *sdklog.LoggerProvider
	mp        *sdkmetric.MeterProvider
	peak      metric.Int64Gauge
	sem       chan struct{}
	transport *http.Transport // one per Setup: no keep-alive, no proxy, HTTP/1.1 only
	client    *http.Client
	failed    atomic.Int64 // failed exports, counted in memory (C002-11)
}

// String never shows the headers, which hold the token (C002-3).
func (*state) String() string { return "<telemetry state>" }

var (
	current atomic.Pointer[state]
	setupMu sync.Mutex
)

func parseHeaders(raw string) map[string]string {
	headers := map[string]string{}
	for _, pair := range strings.Split(raw, ",") {
		name, value, ok := strings.Cut(pair, "=")
		name = strings.TrimSpace(name)
		if !ok || name == "" {
			continue
		}
		value = strings.TrimSpace(value)
		if dec, err := url.PathUnescape(value); err == nil {
			value = dec
		}
		headers[name] = value
	}
	return headers
}

// failedExports counts exports that were not accepted, or were dropped, since
// the process started (C002-11). Read it with FailedExports.
var failedExports atomic.Int64

// FailedExports is the number of exports that failed, timed out, were refused or
// were dropped since the process started (C002-11). A service may report it as a metric.
func FailedExports() int64 { return failedExports.Load() }

// newTransport: one HTTP/1.1 transport for all flushes of a state. No proxy (a
// proxy named in the environment would be a second destination and would see
// the token: C002-1, C002-3), no keep-alive and no idle connection (nothing is
// sent or held open between requests: C002-9), and a dial that honours the
// flush's deadline from resolution on (C002-10).
func newTransport() *http.Transport {
	return &http.Transport{
		Proxy:               nil,
		DisableKeepAlives:   true,
		MaxIdleConns:        -1,
		ForceAttemptHTTP2:   false,
		TLSNextProto:        map[string]func(string, *tls.Conn) http.RoundTripper{}, // HTTP/1.1 only
		TLSHandshakeTimeout: budget,
		DialContext: func(ctx context.Context, network, addr string) (net.Conn, error) {
			if err := ctx.Err(); err != nil {
				return nil, err // never start a phase after the deadline
			}
			if dialHook != nil {
				return dialHook(ctx, network, addr)
			}
			return (&net.Dialer{Resolver: resolver}).DialContext(ctx, network, addr)
		},
	}
}

// Setup configures telemetry once, at start-up. It makes no network call.
//
// Calling Setup while requests are in progress replaces the buffers: the spans,
// logs and metrics held at that moment, and the spans of those requests, are lost.
// It returns an error wrapping ErrConfig when the project or the service is
// missing (C002-5).
func Setup(project, service string, opts ...Option) error {
	// C002-5: refuse to start without project or service; "unknown_service" counts as missing.
	project, service = strings.TrimSpace(project), strings.TrimSpace(service)
	if project == "" {
		return fmt.Errorf("%w: a project (service.namespace) is needed", ErrConfig)
	}
	if service == "" || strings.HasPrefix(service, "unknown_service") {
		return fmt.Errorf("%w: a service name (service.name) is needed", ErrConfig)
	}
	var o options
	for _, opt := range opts {
		if opt != nil {
			opt(&o)
		}
	}

	// C002-5: only these values; never another project's name, never OTEL_RESOURCE_ATTRIBUTES.
	environment := os.Getenv("PLATFORM_ENVIRONMENT")
	if environment != "development" && environment != "production" {
		environment = unattributed
	}
	// C002-4: the three resource attributes, set once, on every signal.
	res := resource.NewSchemaless(
		attribute.String("service.namespace", project),
		attribute.String("service.name", service),
		attribute.String("deployment.environment.name", environment),
		// C002-10 (S-7): unique per process, so the running totals of two
		// processes of one service are separate series. Made once, here.
		attribute.String("service.instance.id", newInstanceID()),
	)

	// C002-2: one base address and one header set, from the standard variables.
	endpoint := strings.TrimSpace(os.Getenv("OTEL_EXPORTER_OTLP_ENDPOINT"))
	headers := parseHeaders(os.Getenv("OTEL_EXPORTER_OTLP_HEADERS"))

	flt := newFilter()
	// C002-3, C002-14: the store's token is a key; so are the configured ones.
	for _, v := range headers {
		flt.addSecret(v, 4)
		if _, after, ok := strings.Cut(v, " "); ok {
			flt.addSecret(after, 8) // the token without its scheme
		}
	}
	for _, v := range o.secrets {
		flt.addSecret(v, 4)
	}
	own := map[string]bool{project: true, service: true, environment: true}
	for _, kv := range os.Environ() {
		name, value, _ := strings.Cut(kv, "=")
		if name != "OTEL_EXPORTER_OTLP_HEADERS" && isSecretEnvName(name) && !own[strings.TrimSpace(value)] {
			flt.addSecret(value, 8)
		}
	}
	for _, h := range o.headers {
		flt.addAddressHeader(h)
	}

	spans, logs := &heldSpans{}, &heldLogs{}
	// C002-9: a reader that collects only when the flush asks. C002-10 (S-7):
	// cumulative temporality for every instrument, because the store refuses
	// delta sums. Sums and histograms are running totals since the process
	// started and keep the SDK's start time; an abandoned export is not
	// retried, but the next flush's totals include its counts. Every instrument
	// is reported on every collection, touched by this request or not.
	reader := sdkmetric.NewManualReader(sdkmetric.WithTemporalitySelector(func(sdkmetric.InstrumentKind) metricdata.Temporality {
		return metricdata.CumulativeTemporality
	}))
	// C002-7: every request is traced, not sampled away.
	tp := sdktrace.NewTracerProvider(sdktrace.WithSampler(sdktrace.AlwaysSample()), sdktrace.WithResource(res), sdktrace.WithSpanProcessor(spans))
	lp := sdklog.NewLoggerProvider(sdklog.WithResource(res), sdklog.WithProcessor(logs))
	mp := sdkmetric.NewMeterProvider(sdkmetric.WithReader(reader), sdkmetric.WithResource(res))
	st := &state{resource: res, endpoint: endpoint, headers: headers, filter: flt, spans: spans, logs: logs, reader: reader, tp: tp, lp: lp, mp: mp, sem: make(chan struct{}, maxConcurrentFlushes)}
	st.transport = newTransport()
	st.client = &http.Client{Transport: st.transport, CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }}
	// C002-17: the gauge is registered once; its point is recorded at each flush.
	st.peak, _ = mp.Meter(scopeName).Int64Gauge(peakMemoryMetric, metric.WithUnit("By"),
		metric.WithDescription("Highest resident memory use of the process since it started"))

	setupMu.Lock()
	old := current.Swap(st)
	setupMu.Unlock()
	if old != nil {
		old.close()
	}
	return nil
}

func (st *state) close() {
	st.transport.CloseIdleConnections()
	// Nothing is sent at shutdown (C002-9): the holders' Shutdown does not export.
	ctx, cancel := context.WithTimeout(context.Background(), budget)
	defer cancel()
	_ = st.tp.Shutdown(ctx)
	_ = st.lp.Shutdown(ctx)
	_ = st.mp.Shutdown(ctx)
}

// Shutdown forgets the configuration. Nothing is sent: held data is dropped (C002-9).
// It always returns nil.
func Shutdown(context.Context) error {
	defer func() { _ = recover() }()
	setupMu.Lock()
	old := current.Swap(nil)
	setupMu.Unlock()
	if old != nil {
		old.close()
	}
	return nil
}

// AddSecret masks a key's value, in all its URL and JSON forms, in every signal from now on (C002-14).
func AddSecret(value string) {
	defer func() { _ = recover() }()
	if st := current.Load(); st != nil {
		st.filter.addSecret(value, 4)
	}
}

// Tracer returns the tracer of the helper; a no-op tracer before Setup.
func Tracer() trace.Tracer {
	if st := current.Load(); st != nil {
		return st.tp.Tracer(scopeName)
	}
	return tracenoop.NewTracerProvider().Tracer(scopeName)
}

// Meter returns the meter of the helper. Its points are sent with the next
// flush, and only then. A no-op meter before Setup.
func Meter() metric.Meter {
	if st := current.Load(); st != nil {
		return st.mp.Meter(scopeName)
	}
	return metricnoop.NewMeterProvider().Meter(scopeName)
}

// Logger returns a logger whose records are sent with the next flush and carry
// the trace and span id of the context passed to its *Context methods (C002-8).
// Its level is Info. Never log a visitor's address (C002-15) or, in
// production, prompt or answer text (C002-16).
func Logger(name string) *slog.Logger {
	return slog.New(&handler{name: name})
}

// componentNames: the types of the reader and the processors in use (for tests of C002-9).
func componentNames() []string {
	st := current.Load()
	if st == nil {
		return nil
	}
	return []string{fmt.Sprintf("%T", st.reader), fmt.Sprintf("%T", st.spans), fmt.Sprintf("%T", st.logs)}
}

// newInstanceID returns a random version 4 UUID, the value of service.instance.id
// (C002-10, S-7). It is made once per Setup.
func newInstanceID() string {
	var b [16]byte
	if _, err := rand.Read(b[:]); err != nil {
		// rand.Read does not fail on supported platforms; fall back to the clock.
		binary.BigEndian.PutUint64(b[8:], uint64(time.Now().UnixNano()))
	}
	b[6] = b[6]&0x0f | 0x40
	b[8] = b[8]&0x3f | 0x80
	h := hex.EncodeToString(b[:])
	return h[0:8] + "-" + h[8:12] + "-" + h[12:16] + "-" + h[16:20] + "-" + h[20:]
}
