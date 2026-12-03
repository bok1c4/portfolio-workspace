package telemetry

// Conversion of the SDK's data to OTLP protobuf messages. The official
// exporters keep their encoders in internal packages, so they cannot be used
// for encoding; the OTLP proto types (go.opentelemetry.io/proto/otlp) are.

import (
	"time"

	"go.opentelemetry.io/otel/attribute"
	"go.opentelemetry.io/otel/codes"
	"go.opentelemetry.io/otel/sdk/instrumentation"
	sdklog "go.opentelemetry.io/otel/sdk/log"
	"go.opentelemetry.io/otel/sdk/metric/metricdata"
	"go.opentelemetry.io/otel/sdk/resource"
	sdktrace "go.opentelemetry.io/otel/sdk/trace"
	"go.opentelemetry.io/otel/trace"
	collogs "go.opentelemetry.io/proto/otlp/collector/logs/v1"
	colmetrics "go.opentelemetry.io/proto/otlp/collector/metrics/v1"
	coltrace "go.opentelemetry.io/proto/otlp/collector/trace/v1"
	commonpb "go.opentelemetry.io/proto/otlp/common/v1"
	logspb "go.opentelemetry.io/proto/otlp/logs/v1"
	metricspb "go.opentelemetry.io/proto/otlp/metrics/v1"
	resourcepb "go.opentelemetry.io/proto/otlp/resource/v1"
	tracepb "go.opentelemetry.io/proto/otlp/trace/v1"
)

func nanos(t time.Time) uint64 {
	if t.IsZero() || t.UnixNano() < 0 {
		return 0
	}
	return uint64(t.UnixNano())
}

func anyValue(v attribute.Value) *commonpb.AnyValue {
	switch v.Type() {
	case attribute.BOOL:
		return &commonpb.AnyValue{Value: &commonpb.AnyValue_BoolValue{BoolValue: v.AsBool()}}
	case attribute.INT64:
		return &commonpb.AnyValue{Value: &commonpb.AnyValue_IntValue{IntValue: v.AsInt64()}}
	case attribute.FLOAT64:
		return &commonpb.AnyValue{Value: &commonpb.AnyValue_DoubleValue{DoubleValue: v.AsFloat64()}}
	case attribute.STRING:
		return &commonpb.AnyValue{Value: &commonpb.AnyValue_StringValue{StringValue: v.AsString()}}
	case attribute.BOOLSLICE:
		var out []*commonpb.AnyValue
		for _, x := range v.AsBoolSlice() {
			out = append(out, anyValue(attribute.BoolValue(x)))
		}
		return array(out)
	case attribute.INT64SLICE:
		var out []*commonpb.AnyValue
		for _, x := range v.AsInt64Slice() {
			out = append(out, anyValue(attribute.Int64Value(x)))
		}
		return array(out)
	case attribute.FLOAT64SLICE:
		var out []*commonpb.AnyValue
		for _, x := range v.AsFloat64Slice() {
			out = append(out, anyValue(attribute.Float64Value(x)))
		}
		return array(out)
	case attribute.STRINGSLICE:
		var out []*commonpb.AnyValue
		for _, x := range v.AsStringSlice() {
			out = append(out, anyValue(attribute.StringValue(x)))
		}
		return array(out)
	case attribute.BYTESLICE:
		return &commonpb.AnyValue{Value: &commonpb.AnyValue_BytesValue{BytesValue: v.AsByteSlice()}}
	case attribute.SLICE:
		var out []*commonpb.AnyValue
		for _, x := range v.AsSlice() {
			out = append(out, anyValue(x))
		}
		return array(out)
	case attribute.MAP:
		return &commonpb.AnyValue{Value: &commonpb.AnyValue_KvlistValue{KvlistValue: &commonpb.KeyValueList{Values: keyValues(v.AsMap())}}}
	}
	return &commonpb.AnyValue{}
}

func array(values []*commonpb.AnyValue) *commonpb.AnyValue {
	return &commonpb.AnyValue{Value: &commonpb.AnyValue_ArrayValue{ArrayValue: &commonpb.ArrayValue{Values: values}}}
}

func keyValues(kvs []attribute.KeyValue) []*commonpb.KeyValue {
	out := make([]*commonpb.KeyValue, 0, len(kvs))
	for _, kv := range kvs {
		out = append(out, &commonpb.KeyValue{Key: string(kv.Key), Value: anyValue(kv.Value)})
	}
	return out
}

func resourceProto(r *resource.Resource) *resourcepb.Resource {
	if r == nil {
		return &resourcepb.Resource{}
	}
	return &resourcepb.Resource{Attributes: keyValues(r.Attributes())}
}

func scopeProto(s instrumentation.Scope) *commonpb.InstrumentationScope {
	return &commonpb.InstrumentationScope{Name: s.Name, Version: s.Version, Attributes: keyValues(s.Attributes.ToSlice())}
}

// --- traces ------------------------------------------------------------------

func encodeSpans(res *resource.Resource, spans []sdktrace.ReadOnlySpan) *coltrace.ExportTraceServiceRequest {
	var scopes []*tracepb.ScopeSpans
	index := map[instrumentation.Scope]*tracepb.ScopeSpans{}
	for _, s := range spans {
		scope := s.InstrumentationScope()
		ss, ok := index[scope]
		if !ok {
			ss = &tracepb.ScopeSpans{Scope: scopeProto(scope), SchemaUrl: scope.SchemaURL}
			index[scope] = ss
			scopes = append(scopes, ss)
		}
		ss.Spans = append(ss.Spans, spanProto(s))
	}
	return &coltrace.ExportTraceServiceRequest{ResourceSpans: []*tracepb.ResourceSpans{{Resource: resourceProto(res), ScopeSpans: scopes}}}
}

// spanFlags: the W3C trace flags, plus the two bits that say whether the span's
// parent (or a link's span) is remote. The SDK does not expose a dropped-attribute
// count for links, so none is sent.
func spanFlags(sc, parent trace.SpanContext) uint32 {
	flags := uint32(sc.TraceFlags()) | uint32(tracepb.SpanFlags_SPAN_FLAGS_CONTEXT_HAS_IS_REMOTE_MASK)
	if parent.IsRemote() || (!parent.IsValid() && sc.IsRemote()) {
		flags |= uint32(tracepb.SpanFlags_SPAN_FLAGS_CONTEXT_IS_REMOTE_MASK)
	}
	return flags
}

func spanProto(s sdktrace.ReadOnlySpan) *tracepb.Span {
	sc := s.SpanContext()
	tid, sid := sc.TraceID(), sc.SpanID()
	out := &tracepb.Span{
		TraceId:                tid[:],
		SpanId:                 sid[:],
		TraceState:             sc.TraceState().String(),
		Flags:                  spanFlags(sc, s.Parent()),
		Name:                   s.Name(),
		Kind:                   tracepb.Span_SpanKind(s.SpanKind()),
		StartTimeUnixNano:      nanos(s.StartTime()),
		EndTimeUnixNano:        nanos(s.EndTime()),
		Attributes:             keyValues(s.Attributes()),
		DroppedAttributesCount: uint32(s.DroppedAttributes()),
		DroppedEventsCount:     uint32(s.DroppedEvents()),
		DroppedLinksCount:      uint32(s.DroppedLinks()),
	}
	if p := s.Parent(); p.SpanID().IsValid() {
		id := p.SpanID()
		out.ParentSpanId = id[:]
	}
	for _, e := range s.Events() {
		out.Events = append(out.Events, &tracepb.Span_Event{TimeUnixNano: nanos(e.Time), Name: e.Name, Attributes: keyValues(e.Attributes), DroppedAttributesCount: uint32(e.DroppedAttributeCount)})
	}
	for _, l := range s.Links() {
		ltid, lsid := l.SpanContext.TraceID(), l.SpanContext.SpanID()
		out.Links = append(out.Links, &tracepb.Span_Link{TraceId: ltid[:], SpanId: lsid[:], TraceState: l.SpanContext.TraceState().String(), Attributes: keyValues(l.Attributes), Flags: spanFlags(l.SpanContext, trace.SpanContext{})})
	}
	switch st := s.Status(); st.Code {
	case codes.Ok:
		out.Status = &tracepb.Status{Code: tracepb.Status_STATUS_CODE_OK}
	case codes.Error:
		out.Status = &tracepb.Status{Code: tracepb.Status_STATUS_CODE_ERROR, Message: st.Description}
	}
	return out
}

// --- logs --------------------------------------------------------------------

func encodeLogs(res *resource.Resource, records []sdklog.Record) *collogs.ExportLogsServiceRequest {
	var scopes []*logspb.ScopeLogs
	index := map[instrumentation.Scope]*logspb.ScopeLogs{}
	for i := range records {
		r := &records[i]
		scope := r.InstrumentationScope()
		sl, ok := index[scope]
		if !ok {
			sl = &logspb.ScopeLogs{Scope: scopeProto(scope), SchemaUrl: scope.SchemaURL}
			index[scope] = sl
			scopes = append(scopes, sl)
		}
		lr := &logspb.LogRecord{
			TimeUnixNano:           nanos(r.Timestamp()),
			ObservedTimeUnixNano:   nanos(r.ObservedTimestamp()),
			SeverityNumber:         logspb.SeverityNumber(r.Severity()),
			SeverityText:           r.SeverityText(),
			Body:                   anyValue(r.Body()),
			Flags:                  uint32(r.TraceFlags()),
			EventName:              r.EventName(),
			DroppedAttributesCount: uint32(r.DroppedAttributes()),
		}
		if tid := r.TraceID(); tid.IsValid() {
			lr.TraceId = tid[:]
		}
		if sid := r.SpanID(); sid.IsValid() {
			lr.SpanId = sid[:]
		}
		r.WalkAttributes(func(kv attribute.KeyValue) bool {
			lr.Attributes = append(lr.Attributes, &commonpb.KeyValue{Key: string(kv.Key), Value: anyValue(kv.Value)})
			return true
		})
		sl.LogRecords = append(sl.LogRecords, lr)
	}
	return &collogs.ExportLogsServiceRequest{ResourceLogs: []*logspb.ResourceLogs{{Resource: resourceProto(res), ScopeLogs: scopes}}}
}

// --- metrics -----------------------------------------------------------------

func temporality(t metricdata.Temporality) metricspb.AggregationTemporality {
	switch t {
	case metricdata.DeltaTemporality:
		return metricspb.AggregationTemporality_AGGREGATION_TEMPORALITY_DELTA
	case metricdata.CumulativeTemporality:
		return metricspb.AggregationTemporality_AGGREGATION_TEMPORALITY_CUMULATIVE
	}
	return metricspb.AggregationTemporality_AGGREGATION_TEMPORALITY_UNSPECIFIED
}

func exemplars[N int64 | float64](in []metricdata.Exemplar[N]) []*metricspb.Exemplar {
	var out []*metricspb.Exemplar
	for _, e := range in {
		x := &metricspb.Exemplar{FilteredAttributes: keyValues(e.FilteredAttributes), TimeUnixNano: nanos(e.Time), SpanId: e.SpanID, TraceId: e.TraceID}
		switch v := any(e.Value).(type) {
		case int64:
			x.Value = &metricspb.Exemplar_AsInt{AsInt: v}
		case float64:
			x.Value = &metricspb.Exemplar_AsDouble{AsDouble: v}
		}
		out = append(out, x)
	}
	return out
}

func numberPoints[N int64 | float64](dps []metricdata.DataPoint[N]) []*metricspb.NumberDataPoint {
	out := make([]*metricspb.NumberDataPoint, 0, len(dps))
	for _, dp := range dps {
		p := &metricspb.NumberDataPoint{Attributes: keyValues(dp.Attributes.ToSlice()), StartTimeUnixNano: nanos(dp.StartTime), TimeUnixNano: nanos(dp.Time), Exemplars: exemplars(dp.Exemplars)}
		switch v := any(dp.Value).(type) {
		case int64:
			p.Value = &metricspb.NumberDataPoint_AsInt{AsInt: v}
		case float64:
			p.Value = &metricspb.NumberDataPoint_AsDouble{AsDouble: v}
		}
		out = append(out, p)
	}
	return out
}

func histogramPoints[N int64 | float64](dps []metricdata.HistogramDataPoint[N]) []*metricspb.HistogramDataPoint {
	out := make([]*metricspb.HistogramDataPoint, 0, len(dps))
	for _, dp := range dps {
		sum := float64(dp.Sum)
		p := &metricspb.HistogramDataPoint{
			Attributes: keyValues(dp.Attributes.ToSlice()), StartTimeUnixNano: nanos(dp.StartTime), TimeUnixNano: nanos(dp.Time),
			Count: dp.Count, Sum: &sum, BucketCounts: dp.BucketCounts, ExplicitBounds: dp.Bounds, Exemplars: exemplars(dp.Exemplars),
		}
		if v, ok := dp.Min.Value(); ok {
			f := float64(v)
			p.Min = &f
		}
		if v, ok := dp.Max.Value(); ok {
			f := float64(v)
			p.Max = &f
		}
		out = append(out, p)
	}
	return out
}

func metricProto(m metricdata.Metrics) *metricspb.Metric {
	out := &metricspb.Metric{Name: m.Name, Description: m.Description, Unit: m.Unit}
	switch d := m.Data.(type) {
	case metricdata.Gauge[int64]:
		out.Data = &metricspb.Metric_Gauge{Gauge: &metricspb.Gauge{DataPoints: numberPoints(d.DataPoints)}}
	case metricdata.Gauge[float64]:
		out.Data = &metricspb.Metric_Gauge{Gauge: &metricspb.Gauge{DataPoints: numberPoints(d.DataPoints)}}
	case metricdata.Sum[int64]:
		out.Data = &metricspb.Metric_Sum{Sum: &metricspb.Sum{DataPoints: numberPoints(d.DataPoints), AggregationTemporality: temporality(d.Temporality), IsMonotonic: d.IsMonotonic}}
	case metricdata.Sum[float64]:
		out.Data = &metricspb.Metric_Sum{Sum: &metricspb.Sum{DataPoints: numberPoints(d.DataPoints), AggregationTemporality: temporality(d.Temporality), IsMonotonic: d.IsMonotonic}}
	case metricdata.Histogram[int64]:
		out.Data = &metricspb.Metric_Histogram{Histogram: &metricspb.Histogram{DataPoints: histogramPoints(d.DataPoints), AggregationTemporality: temporality(d.Temporality)}}
	case metricdata.Histogram[float64]:
		out.Data = &metricspb.Metric_Histogram{Histogram: &metricspb.Histogram{DataPoints: histogramPoints(d.DataPoints), AggregationTemporality: temporality(d.Temporality)}}
	default:
		return nil // exponential histograms are not produced by the default views
	}
	return out
}

// encodeMetrics returns nil when there is no point to send, and the number of
// metrics it could not encode (exponential histograms, which the default views
// never produce): these are counted as dropped exports, not lost silently.
func encodeMetrics(rm *metricdata.ResourceMetrics) (*colmetrics.ExportMetricsServiceRequest, int) {
	var scopes []*metricspb.ScopeMetrics
	dropped := 0
	for _, sm := range rm.ScopeMetrics {
		var metrics []*metricspb.Metric
		for _, m := range sm.Metrics {
			p := metricProto(m)
			if p == nil {
				dropped++
			} else if hasPoints(p) {
				metrics = append(metrics, p)
			}
		}
		if len(metrics) > 0 {
			scopes = append(scopes, &metricspb.ScopeMetrics{Scope: scopeProto(sm.Scope), SchemaUrl: sm.Scope.SchemaURL, Metrics: metrics})
		}
	}
	if len(scopes) == 0 {
		return nil, dropped
	}
	return &colmetrics.ExportMetricsServiceRequest{ResourceMetrics: []*metricspb.ResourceMetrics{{Resource: resourceProto(rm.Resource), ScopeMetrics: scopes}}}, dropped
}

func hasPoints(m *metricspb.Metric) bool {
	switch d := m.Data.(type) {
	case *metricspb.Metric_Gauge:
		return len(d.Gauge.DataPoints) > 0
	case *metricspb.Metric_Sum:
		return len(d.Sum.DataPoints) > 0
	case *metricspb.Metric_Histogram:
		return len(d.Histogram.DataPoints) > 0
	}
	return false
}
