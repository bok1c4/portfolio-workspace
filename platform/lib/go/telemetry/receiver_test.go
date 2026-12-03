package telemetry

// A fake OTLP/HTTP receiver for the tests, the Go counterpart of
// platform/lib/python/portfolio_platform_fakes/otlp_receiver.py. It lives in a
// _test file so it adds nothing to the shipped package.
//
// It accepts protobuf bodies on /v1/traces, /v1/metrics and /v1/logs, decodes
// them, and records what arrived and when. Delay and Status are switches that
// make it slow or refusing. The request is recorded when it arrives, before the
// delay, so a request the client gave up on is still seen.

import (
	"bytes"
	"compress/gzip"
	"fmt"
	"io"
	"net"
	"net/http"
	"net/http/httptest"
	"sync"
	"sync/atomic"
	"testing"
	"time"

	collogs "go.opentelemetry.io/proto/otlp/collector/logs/v1"
	colmetrics "go.opentelemetry.io/proto/otlp/collector/metrics/v1"
	coltrace "go.opentelemetry.io/proto/otlp/collector/trace/v1"
	commonpb "go.opentelemetry.io/proto/otlp/common/v1"
	metricspb "go.opentelemetry.io/proto/otlp/metrics/v1"
	"google.golang.org/protobuf/proto"
)

// Marker values: none is a real key or address. The address is in the
// documentation range TEST-NET-3 (RFC 5737).
const (
	markerKey     = "sk-test-MARKER-5f2c9a41d8e7"
	markerAddress = "203.0.113.77"
)

type attrs map[string]any

type spanRec struct {
	Name                                      string
	TraceID                                   string
	SpanID                                    string
	ParentSpanID                              string
	Kind                                      int32
	Attributes                                attrs
	Events                                    []eventRec
	StatusCode                                int32
	Resource                                  attrs
	Flags                                     uint32
	DroppedEvents, DroppedLinks, DroppedAttrs uint32
	Links                                     []linkRec
}

type linkRec struct {
	TraceID, SpanID string
	Flags           uint32
}

type eventRec struct {
	Name       string
	Attributes attrs
}

type logRec struct {
	Body         any
	Attributes   attrs
	Severity     string
	TraceID      string
	SpanID       string
	Resource     attrs
	DroppedAttrs uint32
}

type exemplarRec struct {
	TraceID, SpanID string
	Value           float64
}

type pointRec struct {
	Attributes attrs
	Value      float64
	Exemplars  []exemplarRec
	StartNanos uint64
}

type metricRec struct {
	Name        string
	Unit        string
	Type        string // "gauge", "sum", "histogram"
	Temporality string // "cumulative", "delta" or "" (a gauge)
	Points      []pointRec
	Resource    attrs
}

// request is one HTTP request the receiver got.
type request struct {
	At            time.Time
	Path          string
	Signal        string // "traces", "metrics", "logs" or "unknown"
	Authorization bool
	Body          []byte
	Spans         []spanRec
	Logs          []logRec
	Metrics       []metricRec
}

type receiver struct {
	srv    *httptest.Server
	delay  atomic.Int64 // nanoseconds
	status atomic.Int64
	mu     sync.Mutex
	reqs   []request
}

func newReceiver(t testing.TB) *receiver { return newReceiverOn(t, nil) }

// newReceiverOn serves on the given listener, or on a free port when it is nil.
func newReceiverOn(t testing.TB, l net.Listener) *receiver {
	t.Helper()
	r := &receiver{}
	r.status.Store(http.StatusOK)
	r.srv = httptest.NewUnstartedServer(http.HandlerFunc(r.handle))
	if l != nil {
		r.srv.Listener.Close()
		r.srv.Listener = l
	}
	r.srv.Start()
	t.Cleanup(func() {
		r.srv.CloseClientConnections()
		r.srv.Close()
	})
	return r
}

func (r *receiver) URL() string              { return r.srv.URL }
func (r *receiver) SetDelay(d time.Duration) { r.delay.Store(int64(d)) }
func (r *receiver) SetStatus(code int)       { r.status.Store(int64(code)) }
func (r *receiver) Requests() []request {
	r.mu.Lock()
	defer r.mu.Unlock()
	return append([]request(nil), r.reqs...)
}
func (r *receiver) Count() int                { return len(r.Requests()) }
func (r *receiver) Raw() []byte               { return joinBodies(r.Requests()) }
func (r *receiver) CountOf(signal string) int { return len(r.of(signal)) }

func (r *receiver) of(signal string) []request {
	var out []request
	for _, q := range r.Requests() {
		if q.Signal == signal {
			out = append(out, q)
		}
	}
	return out
}

func joinBodies(reqs []request) []byte {
	var b bytes.Buffer
	for _, q := range reqs {
		b.WriteString(q.Path)
		b.WriteByte('\n')
		b.Write(q.Body)
		b.WriteByte('\n')
	}
	return b.Bytes()
}

func (r *receiver) Spans() []spanRec {
	var out []spanRec
	for _, q := range r.Requests() {
		out = append(out, q.Spans...)
	}
	return out
}

func (r *receiver) Logs() []logRec {
	var out []logRec
	for _, q := range r.Requests() {
		out = append(out, q.Logs...)
	}
	return out
}

func (r *receiver) Metrics() []metricRec {
	var out []metricRec
	for _, q := range r.Requests() {
		out = append(out, q.Metrics...)
	}
	return out
}

func (r *receiver) handle(w http.ResponseWriter, req *http.Request) {
	at := time.Now()
	body, _ := io.ReadAll(req.Body)
	if req.Header.Get("Content-Encoding") == "gzip" {
		if zr, err := gzip.NewReader(bytes.NewReader(body)); err == nil {
			body, _ = io.ReadAll(zr)
		}
	}
	rec := request{At: at, Path: req.URL.Path, Signal: "unknown", Authorization: req.Header.Get("Authorization") != "", Body: body}
	var resp proto.Message
	switch req.URL.Path {
	case "/v1/traces":
		rec.Signal, resp = "traces", &coltrace.ExportTraceServiceResponse{}
		var m coltrace.ExportTraceServiceRequest
		if proto.Unmarshal(body, &m) == nil {
			decodeTraces(&m, &rec)
		}
	case "/v1/metrics":
		rec.Signal, resp = "metrics", &colmetrics.ExportMetricsServiceResponse{}
		var m colmetrics.ExportMetricsServiceRequest
		if proto.Unmarshal(body, &m) == nil {
			decodeMetrics(&m, &rec)
		}
	case "/v1/logs":
		rec.Signal, resp = "logs", &collogs.ExportLogsServiceResponse{}
		var m collogs.ExportLogsServiceRequest
		if proto.Unmarshal(body, &m) == nil {
			decodeLogs(&m, &rec)
		}
	}
	r.mu.Lock()
	r.reqs = append(r.reqs, rec)
	r.mu.Unlock()

	if d := time.Duration(r.delay.Load()); d > 0 {
		select {
		case <-time.After(d):
		case <-req.Context().Done():
			return
		}
	}
	if resp == nil {
		http.NotFound(w, req)
		return
	}
	status := int(r.status.Load())
	w.Header().Set("Content-Type", "application/x-protobuf")
	w.WriteHeader(status)
	if status == http.StatusOK {
		out, _ := proto.Marshal(resp)
		_, _ = w.Write(out)
	}
}

func decodeAny(v *commonpb.AnyValue) any {
	switch x := v.GetValue().(type) {
	case *commonpb.AnyValue_StringValue:
		return x.StringValue
	case *commonpb.AnyValue_BoolValue:
		return x.BoolValue
	case *commonpb.AnyValue_IntValue:
		return x.IntValue
	case *commonpb.AnyValue_DoubleValue:
		return x.DoubleValue
	case *commonpb.AnyValue_ArrayValue:
		var out []any
		for _, e := range x.ArrayValue.GetValues() {
			out = append(out, decodeAny(e))
		}
		return out
	case *commonpb.AnyValue_KvlistValue:
		return kvs(x.KvlistValue.GetValues())
	case *commonpb.AnyValue_BytesValue:
		return fmt.Sprintf("%x", x.BytesValue)
	}
	return nil
}

func kvs(in []*commonpb.KeyValue) attrs {
	out := attrs{}
	for _, kv := range in {
		out[kv.GetKey()] = decodeAny(kv.GetValue())
	}
	return out
}

func decodeTraces(m *coltrace.ExportTraceServiceRequest, rec *request) {
	for _, rs := range m.GetResourceSpans() {
		res := kvs(rs.GetResource().GetAttributes())
		for _, ss := range rs.GetScopeSpans() {
			for _, s := range ss.GetSpans() {
				sr := spanRec{
					Name: s.GetName(), TraceID: fmt.Sprintf("%x", s.GetTraceId()), SpanID: fmt.Sprintf("%x", s.GetSpanId()),
					ParentSpanID: fmt.Sprintf("%x", s.GetParentSpanId()), Kind: int32(s.GetKind()),
					Attributes: kvs(s.GetAttributes()), StatusCode: int32(s.GetStatus().GetCode()), Resource: res,
					Flags: s.GetFlags(), DroppedEvents: s.GetDroppedEventsCount(), DroppedLinks: s.GetDroppedLinksCount(), DroppedAttrs: s.GetDroppedAttributesCount(),
				}
				for _, l := range s.GetLinks() {
					sr.Links = append(sr.Links, linkRec{fmt.Sprintf("%x", l.GetTraceId()), fmt.Sprintf("%x", l.GetSpanId()), l.GetFlags()})
				}
				for _, e := range s.GetEvents() {
					sr.Events = append(sr.Events, eventRec{Name: e.GetName(), Attributes: kvs(e.GetAttributes())})
				}
				rec.Spans = append(rec.Spans, sr)
			}
		}
	}
}

func decodeLogs(m *collogs.ExportLogsServiceRequest, rec *request) {
	for _, rl := range m.GetResourceLogs() {
		res := kvs(rl.GetResource().GetAttributes())
		for _, sl := range rl.GetScopeLogs() {
			for _, l := range sl.GetLogRecords() {
				rec.Logs = append(rec.Logs, logRec{
					Body: decodeAny(l.GetBody()), Attributes: kvs(l.GetAttributes()), Severity: l.GetSeverityText(),
					TraceID: fmt.Sprintf("%x", l.GetTraceId()), SpanID: fmt.Sprintf("%x", l.GetSpanId()), Resource: res,
					DroppedAttrs: l.GetDroppedAttributesCount(),
				})
			}
		}
	}
}

func decodeMetrics(m *colmetrics.ExportMetricsServiceRequest, rec *request) {
	for _, rm := range m.GetResourceMetrics() {
		res := kvs(rm.GetResource().GetAttributes())
		for _, sm := range rm.GetScopeMetrics() {
			for _, mt := range sm.GetMetrics() {
				mr := metricRec{Name: mt.GetName(), Unit: mt.GetUnit(), Resource: res}
				if g := mt.GetGauge(); g != nil {
					mr.Type = "gauge"
					for _, p := range g.GetDataPoints() {
						mr.Points = append(mr.Points, pointRec{Attributes: kvs(p.GetAttributes()), Value: number(p), Exemplars: decodeExemplars(p.GetExemplars())})
					}
				} else if s := mt.GetSum(); s != nil {
					mr.Type = "sum"
					mr.Temporality = temporalityName(s.GetAggregationTemporality())
					for _, p := range s.GetDataPoints() {
						mr.Points = append(mr.Points, pointRec{Attributes: kvs(p.GetAttributes()), Value: number(p), Exemplars: decodeExemplars(p.GetExemplars()), StartNanos: p.GetStartTimeUnixNano()})
					}
				} else if h := mt.GetHistogram(); h != nil {
					mr.Type = "histogram"
					mr.Temporality = temporalityName(h.GetAggregationTemporality())
					for _, p := range h.GetDataPoints() {
						mr.Points = append(mr.Points, pointRec{Attributes: kvs(p.GetAttributes()), Value: float64(p.GetCount()), StartNanos: p.GetStartTimeUnixNano()})
					}
				}
				rec.Metrics = append(rec.Metrics, mr)
			}
		}
	}
}

func temporalityName(t metricspb.AggregationTemporality) string {
	switch t {
	case metricspb.AggregationTemporality_AGGREGATION_TEMPORALITY_CUMULATIVE:
		return "cumulative"
	case metricspb.AggregationTemporality_AGGREGATION_TEMPORALITY_DELTA:
		return "delta"
	}
	return "unspecified"
}

func number(p *metricspb.NumberDataPoint) float64 {
	switch v := p.GetValue().(type) {
	case *metricspb.NumberDataPoint_AsDouble:
		return v.AsDouble
	case *metricspb.NumberDataPoint_AsInt:
		return float64(v.AsInt)
	}
	return 0
}

func decodeExemplars(in []*metricspb.Exemplar) []exemplarRec {
	var out []exemplarRec
	for _, e := range in {
		v := e.GetAsDouble()
		if i, ok := e.GetValue().(*metricspb.Exemplar_AsInt); ok {
			v = float64(i.AsInt)
		}
		out = append(out, exemplarRec{fmt.Sprintf("%x", e.GetTraceId()), fmt.Sprintf("%x", e.GetSpanId()), v})
	}
	return out
}
