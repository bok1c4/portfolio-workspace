package telemetry

import (
	"context"
	"fmt"
	"log/slog"
	"math"
	"time"

	"go.opentelemetry.io/otel/attribute"
	otellog "go.opentelemetry.io/otel/log"
)

// handler turns slog records into OTLP log records carrying the trace id and
// span id of the context they were logged with (C002-8). It resolves the
// helper's state at each call, so a logger obtained before Setup or kept past
// Shutdown is harmless.
type handler struct {
	name  string
	attrs []attribute.KeyValue
	group string // dotted prefix for attribute keys
}

func (h *handler) Enabled(_ context.Context, level slog.Level) bool { return level >= slog.LevelInfo }

func (h *handler) WithAttrs(as []slog.Attr) slog.Handler {
	c := *h
	c.attrs = append([]attribute.KeyValue(nil), h.attrs...)
	for _, a := range as {
		c.attrs = append(c.attrs, convert(h.group, a)...)
	}
	return &c
}

func (h *handler) WithGroup(name string) slog.Handler {
	if name == "" {
		return h
	}
	c := *h
	c.group = h.group + name + "."
	return &c
}

func severity(l slog.Level) (otellog.Severity, string) {
	switch {
	case l >= slog.LevelError+4:
		return otellog.SeverityFatal, "FATAL"
	case l >= slog.LevelError:
		return otellog.SeverityError, "ERROR"
	case l >= slog.LevelWarn:
		return otellog.SeverityWarn, "WARN"
	case l >= slog.LevelInfo:
		return otellog.SeverityInfo, "INFO"
	case l >= slog.LevelDebug:
		return otellog.SeverityDebug, "DEBUG"
	}
	return otellog.SeverityTrace, "TRACE"
}

func (h *handler) Handle(ctx context.Context, r slog.Record) (err error) {
	defer func() { _ = recover() }() // a log line must never break the request
	st := current.Load()
	if st == nil {
		return nil
	}
	if ctx == nil {
		ctx = context.Background()
	}
	var rec otellog.Record
	rec.SetTimestamp(r.Time)
	rec.SetObservedTimestamp(time.Now())
	sev, text := severity(r.Level)
	rec.SetSeverity(sev)
	rec.SetSeverityText(text)
	rec.SetBody(attribute.StringValue(r.Message))
	rec.AddAttributes(h.attrs...)
	r.Attrs(func(a slog.Attr) bool {
		rec.AddAttributes(convert(h.group, a)...)
		return true
	})
	// The SDK takes trace id and span id from ctx.
	st.lp.Logger(h.name).Emit(ctx, rec)
	return nil
}

// convert maps a slog attribute to OpenTelemetry attributes; groups are flattened with dots.
func convert(prefix string, a slog.Attr) []attribute.KeyValue {
	v := a.Value.Resolve()
	if v.Kind() == slog.KindGroup {
		p := prefix
		if a.Key != "" {
			p += a.Key + "."
		}
		var out []attribute.KeyValue
		for _, g := range v.Group() {
			out = append(out, convert(p, g)...)
		}
		return out
	}
	if a.Key == "" {
		return nil
	}
	key := prefix + a.Key
	switch v.Kind() {
	case slog.KindString:
		return []attribute.KeyValue{attribute.String(key, v.String())}
	case slog.KindInt64:
		return []attribute.KeyValue{attribute.Int64(key, v.Int64())}
	case slog.KindUint64:
		if u := v.Uint64(); u <= math.MaxInt64 {
			return []attribute.KeyValue{attribute.Int64(key, int64(u))}
		}
		return []attribute.KeyValue{attribute.String(key, fmt.Sprint(v.Uint64()))}
	case slog.KindFloat64:
		return []attribute.KeyValue{attribute.Float64(key, v.Float64())}
	case slog.KindBool:
		return []attribute.KeyValue{attribute.Bool(key, v.Bool())}
	case slog.KindDuration:
		return []attribute.KeyValue{attribute.String(key, v.Duration().String())}
	case slog.KindTime:
		return []attribute.KeyValue{attribute.String(key, v.Time().Format(time.RFC3339Nano))}
	}
	return []attribute.KeyValue{attribute.String(key, fmt.Sprint(v.Any()))}
}
