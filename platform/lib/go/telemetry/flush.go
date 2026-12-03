package telemetry

import (
	"bytes"
	"context"
	"io"
	"net"
	"net/http"
	"net/url"
	"strings"
	"time"

	"go.opentelemetry.io/otel/sdk/metric/metricdata"
	"google.golang.org/protobuf/proto"
)

// Seams for tests of C002-10: a resolver and a dial function that can be made slow.
var (
	resolver = &net.Resolver{PreferGo: true} // the pure Go resolver honours the context, so nothing outlives the budget
	dialHook func(ctx context.Context, network, addr string) (net.Conn, error)
)

// grace is how long past the deadline a flush waits for its senders, which all
// give up with the deadline; it only guards against something ignoring it.
const grace = 100 * time.Millisecond

// Flush sends everything held, once: the three signals at the same time, under
// one budget of 1 second counted from the start of sending (C002-10). What the
// store has not accepted by then is dropped, never sent later. It never panics
// and returns nothing: a failed export is only counted (C002-11).
//
// ctx supplies values and may shorten the budget by its deadline; the budget
// is never longer, and cancelling ctx does not stop a flush that has started.
func Flush(ctx context.Context) {
	defer func() { _ = recover() }() // C002-11
	if ctx == nil {
		ctx = context.Background()
	}
	if st := current.Load(); st != nil {
		st.flush(ctx)
	}
}

type payload struct {
	path string
	body []byte
}

func (st *state) flush(parent context.Context) {
	// C002-17: record the peak memory at each flush, then collect.
	if peak, ok := peakMemoryBytes(); ok && st.peak != nil {
		st.peak.Record(context.Background(), peak)
	}
	// C002-10: the held data is cleared here, so dropped data is never sent by a later flush.
	spans := st.spans.take()
	logs := st.logs.take()
	rm := collect(st)

	// C002-10: at most maxConcurrentFlushes at once; beyond that, drop.
	select {
	case st.sem <- struct{}{}:
		defer func() { <-st.sem }()
	default:
		st.failed.Add(1)
		return
	}
	if st.endpoint == "" {
		return // no endpoint: nothing is sent
	}

	snap := st.filter.snapshot()
	var payloads []payload
	add := func(path string, m proto.Message) {
		snap.scrub(m.ProtoReflect()) // C002-14, C002-15: before anything leaves the process
		if body, err := proto.Marshal(m); err == nil {
			payloads = append(payloads, payload{path, body})
		}
	}
	if len(spans) > 0 {
		add("v1/traces", encodeSpans(st.resource, spans))
	}
	if rm != nil {
		add("v1/metrics", rm)
	}
	if len(logs) > 0 {
		add("v1/logs", encodeLogs(st.resource, logs))
	}
	if len(payloads) == 0 {
		return
	}
	st.send(parent, payloads)
}

func collect(st *state) proto.Message {
	rm := &metricdata.ResourceMetrics{}
	if err := st.reader.Collect(context.Background(), rm); err != nil {
		return nil
	}
	if m := encodeMetrics(rm); m != nil {
		return m
	}
	return nil
}

func (st *state) send(parent context.Context, payloads []payload) {
	base := strings.TrimRight(st.endpoint, "/")
	// C002-10: one deadline for the whole flush, covering resolution, dialing,
	// the handshake, the request and the response body.
	ctx, cancel := context.WithTimeout(context.WithoutCancel(parent), budget)
	if d, ok := parent.Deadline(); ok && time.Until(d) < budget {
		cancel()
		ctx, cancel = context.WithDeadline(context.WithoutCancel(parent), d)
	}
	defer cancel()

	dialer := &net.Dialer{Resolver: resolver}
	transport := &http.Transport{
		Proxy:               http.ProxyFromEnvironment,
		DisableKeepAlives:   true, // nothing is kept open, so nothing is sent between requests (C002-9)
		ForceAttemptHTTP2:   true,
		TLSHandshakeTimeout: budget,
		DialContext: func(ctx context.Context, network, addr string) (net.Conn, error) {
			if err := ctx.Err(); err != nil {
				return nil, err // never start a phase after the deadline
			}
			if dialHook != nil {
				return dialHook(ctx, network, addr)
			}
			return dialer.DialContext(ctx, network, addr)
		},
	}
	defer transport.CloseIdleConnections()
	client := &http.Client{Transport: transport, CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }}

	results := make(chan bool, len(payloads))
	for _, p := range payloads { // C002-10: concurrently, a single attempt each, never retried
		go func(p payload) {
			ok := false
			defer func() { _ = recover(); results <- ok }() // C002-11
			ok = sendOnce(ctx, client, base+"/"+p.path, st.headers, p.body)
		}(p)
	}
	timer := time.NewTimer(budget + grace)
	defer timer.Stop()
	for range payloads {
		select {
		case ok := <-results:
			if !ok {
				st.failed.Add(1)
			}
		case <-timer.C:
			st.failed.Add(1)
			return
		}
	}
}

// sendOnce makes exactly one HTTP attempt (C002-10). It reports whether the store accepted it.
func sendOnce(ctx context.Context, client *http.Client, target string, headers map[string]string, body []byte) bool {
	if ctx.Err() != nil {
		return false
	}
	if u, err := url.Parse(target); err != nil || (u.Scheme != "http" && u.Scheme != "https") || u.Host == "" {
		return false
	}
	req, err := http.NewRequestWithContext(ctx, http.MethodPost, target, bytes.NewReader(body))
	if err != nil {
		return false
	}
	for k, v := range headers {
		req.Header.Set(k, v)
	}
	req.Header.Set("Content-Type", "application/x-protobuf")
	resp, err := client.Do(req)
	if err != nil {
		return false
	}
	defer resp.Body.Close()
	// The body is read under the same deadline, so a stalled body cannot hold the flush.
	_, _ = io.Copy(io.Discard, io.LimitReader(resp.Body, 1<<16))
	return resp.StatusCode >= 200 && resp.StatusCode < 300
}
