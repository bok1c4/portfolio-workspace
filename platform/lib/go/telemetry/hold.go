package telemetry

// Holding instead of exporting on a timer (C002-9): ended spans and log records
// wait here until the flush. No goroutine, no timer.

import (
	"context"
	"sync"

	sdklog "go.opentelemetry.io/otel/sdk/log"
	sdktrace "go.opentelemetry.io/otel/sdk/trace"
)

type heldSpans struct {
	mu    sync.Mutex
	spans []sdktrace.ReadOnlySpan
}

func (h *heldSpans) OnStart(context.Context, sdktrace.ReadWriteSpan) {}

func (h *heldSpans) OnEnd(s sdktrace.ReadOnlySpan) {
	h.mu.Lock()
	defer h.mu.Unlock()
	h.spans = append(h.spans, s)
	if len(h.spans) > maxHeld {
		h.spans = append([]sdktrace.ReadOnlySpan(nil), h.spans[len(h.spans)-maxHeld:]...)
	}
}

// take clears the held data: C002-10, dropped data is never sent by a later flush.
func (h *heldSpans) take() []sdktrace.ReadOnlySpan {
	h.mu.Lock()
	defer h.mu.Unlock()
	out := h.spans
	h.spans = nil
	return out
}

func (h *heldSpans) Shutdown(context.Context) error   { return nil } // C002-9: nothing is sent
func (h *heldSpans) ForceFlush(context.Context) error { return nil }

type heldLogs struct {
	mu      sync.Mutex
	records []sdklog.Record
}

func (h *heldLogs) Enabled(context.Context, sdklog.EnabledParameters) bool { return true }

func (h *heldLogs) OnEmit(_ context.Context, r *sdklog.Record) error {
	c := r.Clone()
	h.mu.Lock()
	defer h.mu.Unlock()
	h.records = append(h.records, c)
	if len(h.records) > maxHeld {
		h.records = append([]sdklog.Record(nil), h.records[len(h.records)-maxHeld:]...)
	}
	return nil
}

func (h *heldLogs) take() []sdklog.Record {
	h.mu.Lock()
	defer h.mu.Unlock()
	out := h.records
	h.records = nil
	return out
}

func (h *heldLogs) Shutdown(context.Context) error   { return nil }
func (h *heldLogs) ForceFlush(context.Context) error { return nil }
