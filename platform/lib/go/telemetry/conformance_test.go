package telemetry

// A cross-language check of C-002: the Go helper sends one request's telemetry
// to platform's Python fake receiver, and the JSON lines the receiver wrote are
// checked. Skipped unless PLATFORM_PY_RECEIVER holds the path of a Python
// interpreter that can run `-m portfolio_platform_fakes.otlp_receiver` (from
// platform/lib/python).

import (
	"bufio"
	"context"
	"encoding/json"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"testing"
	"time"

	"go.opentelemetry.io/otel/attribute"
	"go.opentelemetry.io/otel/metric"
	"go.opentelemetry.io/otel/trace"
)

// C002-1, C002-4, C002-8, C002-9, C002-14, C002-17 against the Python receiver.
func TestC002GoHelperAgainstPythonReceiver(t *testing.T) {
	python := os.Getenv("PLATFORM_PY_RECEIVER")
	if python == "" {
		t.Skip("PLATFORM_PY_RECEIVER is not set")
	}
	clean(t)
	out := filepath.Join(t.TempDir(), "received.jsonl")
	cmd := exec.Command(python, "-m", "portfolio_platform_fakes.otlp_receiver", "--port", "0", "--out", out)
	cmd.Dir = filepath.Join("..", "..", "python")
	stdout, err := cmd.StdoutPipe()
	if err != nil {
		t.Fatal(err)
	}
	if err := cmd.Start(); err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { _ = cmd.Process.Kill(); _ = cmd.Wait() })
	port := make(chan string, 1)
	go func() {
		sc := bufio.NewScanner(stdout)
		for sc.Scan() {
			if rest, ok := strings.CutPrefix(sc.Text(), "listening on "); ok {
				port <- strings.TrimSpace(rest)
				return
			}
		}
		port <- ""
	}()
	var p string
	select {
	case p = <-port:
	case <-time.After(30 * time.Second):
	}
	if p == "" {
		t.Fatal("the Python receiver did not report its port")
	}

	pointAt(t, "http://127.0.0.1:"+p, "Bearer test-token-0001")
	mustSetup(t, "ask-boris", "api")
	counter, _ := Meter().Int64Counter("portfolio.test.calls")
	var sc trace.SpanContext
	_ = Do(context.Background(), "GET /ask", func(ctx context.Context) error {
		sc = trace.SpanContextFromContext(ctx)
		counter.Add(ctx, 2, metric.WithAttributes(attribute.String("route", "/ask")))
		Logger("api").InfoContext(ctx, "answered", "route", "/ask")
		return nil
	})

	type line struct {
		Signal        string `json:"signal"`
		Path          string `json:"path"`
		Authorization string `json:"authorization"`
		Spans         []struct {
			Name     string         `json:"name"`
			TraceID  string         `json:"trace_id"`
			Kind     int            `json:"kind"`
			Resource map[string]any `json:"resource"`
		} `json:"spans"`
		Logs []struct {
			Body    string `json:"body"`
			TraceID string `json:"trace_id"`
			SpanID  string `json:"span_id"`
		} `json:"logs"`
		Metrics []struct {
			Name   string `json:"name"`
			Unit   string `json:"unit"`
			Type   string `json:"type"`
			Points []struct {
				Value float64 `json:"value"`
			} `json:"points"`
			Resource map[string]any `json:"resource"`
		} `json:"metrics"`
		DecodeError string `json:"decode_error"`
	}
	var lines []line
	deadline := time.Now().Add(5 * time.Second)
	for time.Now().Before(deadline) && len(lines) < 3 {
		lines = nil
		data, _ := os.ReadFile(out)
		for _, l := range strings.Split(string(data), "\n") {
			var x line
			if strings.TrimSpace(l) != "" && json.Unmarshal([]byte(l), &x) == nil {
				lines = append(lines, x)
			}
		}
		time.Sleep(50 * time.Millisecond)
	}
	got := map[string]line{}
	for _, l := range lines {
		if l.DecodeError != "" || l.Authorization != "PRESENT" || l.Path != "/v1/"+l.Signal {
			t.Fatalf("bad request: %+v", l)
		}
		got[l.Signal] = l
	}
	if len(got) != 3 || len(lines) != 3 {
		t.Fatalf("signals %v from %d requests", got, len(lines))
	}
	span := got["traces"].Spans[0]
	if span.Name != "GET /ask" || span.TraceID != sc.TraceID().String() || span.Kind != 2 {
		t.Fatalf("span %+v", span)
	}
	for k, v := range map[string]string{"service.namespace": "ask-boris", "service.name": "api", "deployment.environment.name": "development"} {
		if span.Resource[k] != v {
			t.Fatalf("resource %v", span.Resource)
		}
	}
	if l := got["logs"].Logs[0]; l.Body != "answered" || l.TraceID != span.TraceID || l.SpanID != sc.SpanID().String() {
		t.Fatalf("log %+v", l)
	}
	var calls, peak bool
	for _, m := range got["metrics"].Metrics {
		switch m.Name {
		case "portfolio.test.calls":
			calls = m.Points[0].Value == 2
		case "portfolio.process.memory.peak":
			peak = m.Unit == "By" && m.Type == "gauge" && m.Points[0].Value > 1_000_000
		}
		if m.Resource["service.namespace"] != "ask-boris" {
			t.Fatalf("metric resource %v", m.Resource)
		}
	}
	if !calls || !peak {
		t.Fatalf("metrics %+v", got["metrics"].Metrics)
	}
}
