package telemetry

import (
	"context"
	"fmt"
	"net/http"
	"strings"
	"sync"

	"go.opentelemetry.io/otel/attribute"
	"go.opentelemetry.io/otel/codes"
	"go.opentelemetry.io/otel/propagation"
	"go.opentelemetry.io/otel/trace"
)

var propagator = propagation.TraceContext{} // C002-6: traceparent and tracestate only

// Extract continues a trace from incoming headers (traceparent, tracestate);
// header names in any case. It never panics (C002-11).
func Extract(ctx context.Context, h http.Header) (out context.Context) {
	out = ctx
	defer func() { _ = recover() }()
	if ctx == nil {
		ctx = context.Background()
		out = ctx
	}
	carrier := propagation.MapCarrier{}
	for k, v := range h {
		if len(v) > 0 {
			lk := strings.ToLower(k)
			if lk == "traceparent" || lk == "tracestate" {
				carrier[lk] = v[0]
			}
		}
	}
	return propagator.Extract(ctx, carrier)
}

// Inject adds the trace context of ctx to the headers of a call to another of our services.
// Outside a request it adds nothing.
func Inject(ctx context.Context, h http.Header) {
	defer func() { _ = recover() }()
	if h == nil || ctx == nil {
		return
	}
	propagator.Inject(ctx, propagation.HeaderCarrier(h))
}

type requestConfig struct {
	headers http.Header
	remote  string
	kind    trace.SpanKind
	attrs   []attribute.KeyValue
}

// RequestOption configures one request.
type RequestOption func(*requestConfig)

// FromHeaders gives the incoming request's headers. Trace context is continued
// from them and the visitor's address in the forwarding headers is masked
// while the request is handled; the headers are never recorded (C002-15).
func FromHeaders(h http.Header) RequestOption { return func(c *requestConfig) { c.headers = h } }

// WithRemoteAddr gives the peer address (http.Request.RemoteAddr), which is masked
// while the request is handled (C002-15).
func WithRemoteAddr(addr string) RequestOption { return func(c *requestConfig) { c.remote = addr } }

// WithKind sets the span kind; the default is Server.
func WithKind(k trace.SpanKind) RequestOption { return func(c *requestConfig) { c.kind = k } }

// WithAttributes adds attributes to the request's span.
func WithAttributes(kv ...attribute.KeyValue) RequestOption {
	return func(c *requestConfig) { c.attrs = append(c.attrs, kv...) }
}

// Request is one request in progress. Its methods are safe on a nil Request.
type Request struct {
	span    trace.Span
	ctx     context.Context
	release func()
	once    sync.Once
}

// StartRequest starts the request's span (a root span for a job or eval case)
// and returns the context to hand to the work. Call End when the request is
// over; it flushes all three signals (C002-9). Without Setup it does nothing.
func StartRequest(ctx context.Context, name string, opts ...RequestOption) (rctx context.Context, req *Request) {
	if ctx == nil {
		ctx = context.Background()
	}
	rctx, req = ctx, &Request{span: trace.SpanFromContext(ctx), ctx: ctx, release: func() {}}
	defer func() { _ = recover() }() // C002-11
	st := current.Load()
	if st == nil {
		return
	}
	cfg := requestConfig{kind: trace.SpanKindServer}
	for _, o := range opts {
		if o != nil {
			o(&cfg)
		}
	}
	// C002-15: the visitor's address, as this request carries it, is masked everywhere
	// until the request's own flush is done.
	release := st.filter.holdAddresses(addressValues(cfg.headers, st.filter.extra, cfg.remote))
	c := ctx
	if cfg.headers != nil {
		c = Extract(c, cfg.headers) // only the trace context is read from the headers
	}
	c, span := st.tp.Tracer(scopeName).Start(c, name, trace.WithSpanKind(cfg.kind), trace.WithAttributes(cfg.attrs...))
	return c, &Request{span: span, ctx: c, release: release}
}

// Span is the request's span.
func (r *Request) Span() trace.Span {
	if r == nil || r.span == nil {
		return trace.SpanFromContext(context.Background())
	}
	return r.span
}

// Fail records err on the span and marks the request as failed.
func (r *Request) Fail(err error) {
	if r == nil || err == nil {
		return
	}
	defer func() { _ = recover() }()
	r.span.RecordError(err)
	r.span.SetStatus(codes.Error, err.Error())
}

// End ends the span and flushes all three signals. It is safe to call more than once.
// It returns when the flush is done, at most 1 second after it started sending.
func (r *Request) End() {
	if r == nil {
		return
	}
	r.once.Do(func() {
		defer func() { _ = recover() }() // C002-11: nothing from telemetry reaches the request
		defer r.release()
		r.span.End()
		if st := current.Load(); st != nil {
			st.flush(r.ctx)
		}
	})
}

// Do runs fn as one request: a span around it, and a flush when it returns. The
// error fn returns is recorded on the span and passed on unchanged; a panic is
// recorded, the request is flushed, and the panic goes on.
func Do(ctx context.Context, name string, fn func(context.Context) error, opts ...RequestOption) (err error) {
	ctx, req := StartRequest(ctx, name, opts...)
	defer func() {
		r := recover()
		if r != nil {
			req.Fail(fmt.Errorf("panic: %v", r))
		} else {
			req.Fail(err)
		}
		req.End()
		if r != nil {
			panic(r)
		}
	}()
	return fn(ctx)
}

type statusWriter struct {
	http.ResponseWriter
	status int
}

func (w *statusWriter) WriteHeader(code int) {
	if w.status == 0 {
		w.status = code
	}
	w.ResponseWriter.WriteHeader(code)
}

func (w *statusWriter) Write(b []byte) (int, error) {
	if w.status == 0 {
		w.status = http.StatusOK
	}
	return w.ResponseWriter.Write(b)
}

func (w *statusWriter) Flush() {
	if f, ok := w.ResponseWriter.(http.Flusher); ok {
		f.Flush()
	}
}

// Unwrap lets http.ResponseController reach the real writer.
func (w *statusWriter) Unwrap() http.ResponseWriter { return w.ResponseWriter }

// Middleware makes each request to next one request in the sense of Do: one
// server span, continued from an incoming traceparent, named after the route
// pattern when the mux sets one, else "METHOD path". It records the method, the
// path (never the query), the route and the status, and nothing about the
// client (C002-15). The flush runs when next returns, so with an unreachable
// store the response completes at most 1 second later (C002-10).
func Middleware(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		_, req := StartRequest(r.Context(), r.Method, FromHeaders(r.Header), WithRemoteAddr(r.RemoteAddr),
			WithAttributes(attribute.String("http.request.method", r.Method), attribute.String("url.path", r.URL.Path)))
		r2 := r.WithContext(req.ctx)
		sw := &statusWriter{ResponseWriter: w}
		defer func() {
			rec := recover()
			func() {
				defer func() { _ = recover() }()
				span := req.Span()
				if r2.Pattern != "" {
					span.SetName(r2.Pattern)
					span.SetAttributes(attribute.String("http.route", r2.Pattern))
				} else {
					span.SetName(r.Method + " " + r.URL.Path)
				}
				if sw.status != 0 {
					span.SetAttributes(attribute.Int("http.response.status_code", sw.status))
				}
				if rec != nil {
					req.Fail(fmt.Errorf("panic: %v", rec))
				} else if sw.status >= 500 {
					span.SetStatus(codes.Error, "")
				}
			}()
			req.End()
			if rec != nil {
				panic(rec) // includes http.ErrAbortHandler, which the server handles
			}
		}()
		next.ServeHTTP(sw, r2)
	})
}
