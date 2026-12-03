"""Tests of the fake OTLP receiver run as its own process (also used by task T-10).

These prove the tool the requirement tests rely on: R-007 to R-009 (it records
all three signals), R-014 (it can be slow or failing) and R-042 (it never
records the Authorization value).
"""

from __future__ import annotations

import http.client
import json
import subprocess
import sys
import time

from conftest import wait_for
from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import ExportTraceServiceRequest


def start_process(out, *extra):
    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "portfolio_platform_fakes.otlp_receiver",
            "--port",
            "0",
            "--out",
            str(out),
            *extra,
        ],
        stdout=subprocess.PIPE,
        text=True,
    )
    port = int(proc.stdout.readline().split()[-1])
    return proc, port


def post(port, path, body=b"", headers=None, timeout=10):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)
    try:
        conn.request("POST", path, body=body, headers=headers or {})
        response = conn.getresponse()
        response.read()
        return response.status
    finally:
        conn.close()


def a_trace_request() -> bytes:
    req = ExportTraceServiceRequest()
    rs = req.resource_spans.add()
    attr = rs.resource.attributes.add()
    attr.key = "service.name"
    attr.value.string_value = "probe"
    span = rs.scope_spans.add().spans.add()
    span.name = "hello"
    span.trace_id = bytes(range(16))
    span.span_id = bytes(range(8))
    return req.SerializeToString()


def test_r007_receiver_process_records_a_decoded_request(tmp_path):
    out = tmp_path / "out.jsonl"
    proc, port = start_process(out)
    try:
        status = post(
            port, "/v1/traces", a_trace_request(), {"Authorization": "Bearer secret-value-xyz"}
        )
        assert status == 200
        lines = out.read_text().splitlines()
        assert len(lines) == 1
        rec = json.loads(lines[0])
        assert rec["signal"] == "traces"
        assert rec["authorization"] == "PRESENT"
        assert "secret-value-xyz" not in lines[0]  # R-042: the value is never recorded
        assert rec["resource_attributes"] == [{"service.name": "probe"}]
        assert rec["spans"][0]["name"] == "hello"
        assert rec["spans"][0]["trace_id"] == bytes(range(16)).hex()
        assert isinstance(rec["t_mono"], float) and isinstance(rec["t_wall"], float)
        post(port, "/v1/logs")
        post(port, "/v1/metrics")
        post(port, "/elsewhere")
        recs = [json.loads(line) for line in out.read_text().splitlines()]
        assert [r["signal"] for r in recs] == ["traces", "logs", "metrics", "unknown"]
        assert recs[1]["authorization"] == "ABSENT"
    finally:
        proc.terminate()
        proc.wait(timeout=10)


def test_r014_receiver_process_can_be_slow_or_refuse(tmp_path):
    slow_out = tmp_path / "slow.jsonl"
    proc, port = start_process(slow_out, "--delay", "1.5")
    try:
        start = time.monotonic()
        assert post(port, "/v1/traces", a_trace_request()) == 200
        assert time.monotonic() - start >= 1.4
    finally:
        proc.terminate()
        proc.wait(timeout=10)
    fail_out = tmp_path / "fail.jsonl"
    proc, port = start_process(fail_out, "--status", "503")
    try:
        assert post(port, "/v1/traces", a_trace_request()) == 503
        assert wait_for(lambda: len(fail_out.read_text().splitlines()) == 1)
    finally:
        proc.terminate()
        proc.wait(timeout=10)
