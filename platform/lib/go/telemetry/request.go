package telemetry

import (
	"bufio"
	"context"
	"errors"
	"io"
	"net"
	"net/http"
	"strings"
	"sync"
	"sync/atomic"
	"time"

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

// pending counts the flushes that Middleware runs after its responses.
var pending atomic.Int64

// endAfterResponse ends the span now and flushes in the background, so the
// flush starts only once the handler has returned and net/http has finished the
// response (C002-9). Done this way and not with a Flush of the writer, because
// a chunked response is only complete when the handler returns.
func (r *Request) endAfterResponse() {
	if r == nil {
		return
	}
	r.once.Do(func() {
		func() {
			defer func() { _ = recover() }()
			r.span.End()
		}()
		pending.Add(1)
		go func() {
			defer pending.Add(-1)
			defer func() { _ = recover() }() // C002-11
			defer r.release()
			if st := current.Load(); st != nil {
				st.flush(r.ctx)
			}
		}()
	})
}

// Wait returns when the flushes that Middleware started after its responses are
// done (each at most about 1 second after it started sending), or when ctx ends.
// Call it before the process exits, after the server has stopped serving.
func Wait(ctx context.Context) {
	for pending.Load() > 0 {
		select {
		case <-ctx.Done():
			return
		case <-time.After(5 * time.Millisecond):
		}
	}
}

// Do runs fn as one request: a span around it, and a flush when it returns. The
// error fn returns is recorded on the span and passed on unchanged. A panic in
// fn is not recovered: the request is ended and flushed on the way out and the
// panic goes on with its original stack. What is lost is the panic's value,
// which is not recorded on the span (only that the request did not return).
func Do(ctx context.Context, name string, fn func(context.Context) error, opts ...RequestOption) (err error) {
	ctx, req := StartRequest(ctx, name, opts...)
	returned := false
	defer func() {
		if returned {
			req.Fail(err)
		} else {
			req.Fail(errors.New("the request did not return normally (panic)"))
		}
		req.End()
	}()
	err = fn(ctx)
	returned = true
	return err
}

type statusWriter struct {
	http.ResponseWriter
	status int // the final status, 0 until there is one
}

func (w *statusWriter) WriteHeader(code int) {
	// Only the final status is recorded: not 100 to 199, except 101, which is final.
	if w.status == 0 && (code >= 200 || code == http.StatusSwitchingProtocols) {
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

// ReadFrom keeps net/http's fast path (sendfile, splice) where the real writer has one.
func (w *statusWriter) ReadFrom(r io.Reader) (int64, error) {
	if w.status == 0 {
		w.status = http.StatusOK
	}
	if rf, ok := w.ResponseWriter.(io.ReaderFrom); ok {
		return rf.ReadFrom(r)
	}
	return io.Copy(struct{ io.Writer }{w.ResponseWriter}, r)
}

func (w *statusWriter) Flush() {
	if w.status == 0 {
		w.status = http.StatusOK
	}
	_ = http.NewResponseController(w.ResponseWriter).Flush()
}

func (w *statusWriter) Hijack() (net.Conn, *bufio.ReadWriter, error) {
	return http.NewResponseController(w.ResponseWriter).Hijack()
}

// Unwrap lets http.ResponseController reach the real writer.
func (w *statusWriter) Unwrap() http.ResponseWriter { return w.ResponseWriter }

func methodName(m string) string {
	switch m {
	case "GET", "HEAD", "POST", "PUT", "DELETE", "CONNECT", "OPTIONS", "TRACE", "PATCH":
		return m
	}
	return "_OTHER"
}

// Middleware makes each request to next one request in the sense of Do: one
// server span, continued from an incoming traceparent. The span is named after
// the route pattern when the mux sets one, else only the method ("_OTHER" for an
// unknown one): never the raw path. It records the method, the path (never the
// query), the route and the final status, and nothing about the client (C002-15).
//
// The flush runs in the background once next has returned, so the client has
// its whole response before the flush starts and an unreachable store costs the
// response nothing (C002-9). Use Wait before the process exits. A panic in next
// is not recovered: it goes on with its original stack, after the span is ended
// and the flush is started; the panic's value is not recorded.
func Middleware(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		method := methodName(r.Method)
		_, req := StartRequest(r.Context(), method, FromHeaders(r.Header), WithRemoteAddr(r.RemoteAddr),
			WithAttributes(attribute.String("http.request.method", method), attribute.String("url.path", r.URL.Path)))
		r2 := r.WithContext(req.ctx)
		sw := &statusWriter{ResponseWriter: w}
		returned := false
		defer func() {
			func() {
				defer func() { _ = recover() }()
				span := req.Span()
				if r2.Pattern != "" {
					name := r2.Pattern
					if !strings.Contains(name, " ") {
						name = method + " " + name
					}
					span.SetName(name)
					span.SetAttributes(attribute.String("http.route", r2.Pattern))
				}
				if sw.status != 0 {
					span.SetAttributes(attribute.Int("http.response.status_code", sw.status))
				}
				if !returned {
					req.Fail(errors.New("the handler did not return normally (panic)"))
				} else if sw.status >= 500 {
					span.SetStatus(codes.Error, "")
				}
			}()
			req.endAfterResponse()
		}()
		next.ServeHTTP(sw, r2)
		returned = true
	})
}
