"""Fake OTLP/HTTP receiver for testing telemetry helpers (C-002, "Conformance").

Run as a process::

    python -m portfolio_platform_fakes.otlp_receiver --port 4318 --out received.jsonl \
        [--delay SECONDS] [--status CODE] [--blackhole]

or in a test with :class:`OtlpReceiver`.

It accepts OTLP over HTTP with protobuf bodies on /v1/traces, /v1/metrics and
/v1/logs, decodes each request and appends one JSON line per request to the
output file:

    t_mono, t_wall   arrival time (time.monotonic, time.time)
    path, signal     request path; "traces", "metrics", "logs" or "unknown"
    authorization    "PRESENT" or "ABSENT". The value is never recorded.
    resource_attributes  list of the resource attribute maps in the request
    spans / logs / metrics  the decoded payload; each item has "resource"

The line is written when the request arrives, before any delay, so a request
that the client gave up on is still seen. ``--delay`` holds the answer back and
``--status`` answers with that HTTP status instead of 200, to simulate a slow
or failing store. Requests for other paths are recorded with signal "unknown"
and answered 404. With ``--port 0`` a free port is chosen; the process prints
``listening on PORT`` once it is ready.
"""

from __future__ import annotations

import argparse
import gzip
import json
import threading
import time
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from opentelemetry.proto.collector.logs.v1.logs_service_pb2 import (
    ExportLogsServiceRequest,
    ExportLogsServiceResponse,
)
from opentelemetry.proto.collector.metrics.v1.metrics_service_pb2 import (
    ExportMetricsServiceRequest,
    ExportMetricsServiceResponse,
)
from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import (
    ExportTraceServiceRequest,
    ExportTraceServiceResponse,
)

_SIGNALS = {
    "/v1/traces": ("traces", ExportTraceServiceRequest, ExportTraceServiceResponse),
    "/v1/metrics": ("metrics", ExportMetricsServiceRequest, ExportMetricsServiceResponse),
    "/v1/logs": ("logs", ExportLogsServiceRequest, ExportLogsServiceResponse),
}


def _value(any_value) -> Any:
    kind = any_value.WhichOneof("value")
    if kind is None:
        return None
    if kind == "array_value":
        return [_value(v) for v in any_value.array_value.values]
    if kind == "kvlist_value":
        return _attrs(any_value.kvlist_value.values)
    if kind == "bytes_value":
        return any_value.bytes_value.hex()
    return getattr(any_value, kind)


def _attrs(key_values) -> dict[str, Any]:
    return {kv.key: _value(kv.value) for kv in key_values}


def _decode_traces(req, out: dict) -> None:
    for rs in req.resource_spans:
        resource = _attrs(rs.resource.attributes)
        out["resource_attributes"].append(resource)
        for ss in rs.scope_spans:
            for span in ss.spans:
                out["spans"].append(
                    {
                        "name": span.name,
                        "trace_id": span.trace_id.hex(),
                        "span_id": span.span_id.hex(),
                        "parent_span_id": span.parent_span_id.hex(),
                        "kind": span.kind,
                        "start_unix_nano": span.start_time_unix_nano,
                        "end_unix_nano": span.end_time_unix_nano,
                        "attributes": _attrs(span.attributes),
                        "events": [
                            {"name": e.name, "attributes": _attrs(e.attributes)}
                            for e in span.events
                        ],
                        "status": {"code": span.status.code, "message": span.status.message},
                        "resource": resource,
                    }
                )


def _decode_logs(req, out: dict) -> None:
    for rl in req.resource_logs:
        resource = _attrs(rl.resource.attributes)
        out["resource_attributes"].append(resource)
        for sl in rl.scope_logs:
            for rec in sl.log_records:
                out["logs"].append(
                    {
                        "body": _value(rec.body),
                        "attributes": _attrs(rec.attributes),
                        "severity_text": rec.severity_text,
                        "severity_number": rec.severity_number,
                        "trace_id": rec.trace_id.hex(),
                        "span_id": rec.span_id.hex(),
                        "resource": resource,
                    }
                )


def _number(point) -> Any:
    return point.as_double if point.WhichOneof("value") == "as_double" else point.as_int


def _temporality(metric, kind) -> str | None:
    """'cumulative', 'delta' or 'unspecified' for sums and histograms; None for a gauge."""
    if kind not in ("sum", "histogram", "exponential_histogram"):
        return None
    value = getattr(metric, kind).aggregation_temporality
    return {1: "delta", 2: "cumulative"}.get(value, "unspecified")


def _decode_metrics(req, out: dict) -> None:
    for rm in req.resource_metrics:
        resource = _attrs(rm.resource.attributes)
        out["resource_attributes"].append(resource)
        for sm in rm.scope_metrics:
            for metric in sm.metrics:
                kind = metric.WhichOneof("data")
                points = []
                if kind in ("gauge", "sum"):
                    for p in getattr(metric, kind).data_points:
                        points.append(
                            {
                                "attributes": _attrs(p.attributes),
                                "value": _number(p),
                                "start_time_unix_nano": p.start_time_unix_nano,
                                "time_unix_nano": p.time_unix_nano,
                            }
                        )
                elif kind in ("histogram", "exponential_histogram", "summary"):
                    for p in getattr(metric, kind).data_points:
                        points.append(
                            {
                                "attributes": _attrs(p.attributes),
                                "count": p.count,
                                "sum": p.sum,
                                "start_time_unix_nano": p.start_time_unix_nano,
                                "time_unix_nano": p.time_unix_nano,
                            }
                        )
                out["metrics"].append(
                    {
                        "name": metric.name,
                        "unit": metric.unit,
                        "type": kind,
                        "temporality": _temporality(metric, kind),
                        "points": points,
                        "resource": resource,
                    }
                )


_DECODERS = {"traces": _decode_traces, "logs": _decode_logs, "metrics": _decode_metrics}


class OtlpReceiver:
    """The receiver as an object, for use inside a test process.

    ``delay`` and ``status`` may be changed while it runs.
    """

    def __init__(
        self,
        out: str | Path,
        port: int = 0,
        host: str = "127.0.0.1",
        delay: float = 0.0,
        status: int = 200,
    ) -> None:
        self.out = Path(out)
        self.delay = delay
        self.status = status
        self._lock = threading.Lock()
        receiver = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *args) -> None:  # keep test output quiet
                pass

            def do_POST(self) -> None:  # noqa: N802
                receiver._handle(self)

        ThreadingHTTPServer.request_queue_size = 128  # many clients at once
        self._server = ThreadingHTTPServer((host, port), Handler)
        self._server.daemon_threads = True
        self._thread: threading.Thread | None = None

    @property
    def port(self) -> int:
        return self._server.server_address[1]

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    def start(self) -> OtlpReceiver:
        self.out.touch()
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()
        return self

    def serve_forever(self) -> None:
        self.out.touch()
        self._server.serve_forever()

    def stop(self) -> None:
        self._server.shutdown()
        self._server.server_close()

    def records(self) -> list[dict]:
        text = self.out.read_text() if self.out.exists() else ""
        return [json.loads(line) for line in text.splitlines() if line.strip()]

    def _handle(self, h: BaseHTTPRequestHandler) -> None:
        t_mono, t_wall = time.monotonic(), time.time()
        length = int(h.headers.get("Content-Length") or 0)
        body = h.rfile.read(length) if length else b""
        encoding = (h.headers.get("Content-Encoding") or "").lower()
        if encoding == "gzip":
            body = gzip.decompress(body)
        elif encoding == "deflate":
            body = zlib.decompress(body)
        path = h.path.split("?", 1)[0]
        spec = _SIGNALS.get(path)
        record: dict[str, Any] = {
            "t_mono": t_mono,
            "t_wall": t_wall,
            "path": path,
            "signal": spec[0] if spec else "unknown",
            "authorization": "PRESENT" if h.headers.get("Authorization") else "ABSENT",
            "resource_attributes": [],
            "spans": [],
            "logs": [],
            "metrics": [],
        }
        response = b""
        if spec:
            _, request_type, response_type = spec
            try:
                message = request_type()
                message.ParseFromString(body)
                _DECODERS[record["signal"]](message, record)
                response = response_type().SerializeToString()
            except Exception as error:  # a malformed body is recorded, not fatal
                record["decode_error"] = type(error).__name__
        with self._lock, self.out.open("a") as f:
            f.write(json.dumps(record) + "\n")
        if self.delay:
            time.sleep(self.delay)
        status = 404 if not spec else self.status
        try:
            h.send_response(status)
            h.send_header("Content-Type", "application/x-protobuf")
            h.send_header("Content-Length", str(len(response) if status == 200 else 0))
            h.end_headers()
            if status == 200:
                h.wfile.write(response)
        except (BrokenPipeError, ConnectionResetError):
            pass  # the client gave up (for example, its budget ended)


def serve_blackhole(port: int, out: str | Path) -> None:
    """Accept connections and never read or answer: a store that hangs, or a TLS
    handshake that never completes. One JSON line (signal "blackhole") per connection."""
    import socket

    server = socket.socket()
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(("127.0.0.1", port))
    server.listen(64)
    print(f"listening on {server.getsockname()[1]}", flush=True)
    held = []
    while True:
        conn, _ = server.accept()
        held.append(conn)  # kept open, never read
        line = {"t_mono": time.monotonic(), "t_wall": time.time(), "signal": "blackhole"}
        with Path(out).open("a") as f:
            f.write(json.dumps(line) + "\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Fake OTLP/HTTP receiver (platform, C-002)")
    parser.add_argument("--port", type=int, required=True, help="0 picks a free port")
    parser.add_argument("--out", required=True, help="file to append one JSON line per request to")
    parser.add_argument("--delay", type=float, default=0.0, help="seconds to wait before answering")
    parser.add_argument("--status", type=int, default=200, help="HTTP status to answer with")
    parser.add_argument(
        "--blackhole",
        action="store_true",
        help="accept connections and never read or answer (hung store, stalled TLS handshake)",
    )
    args = parser.parse_args(argv)
    if args.blackhole:
        Path(args.out).touch()
        try:
            serve_blackhole(args.port, args.out)
        except KeyboardInterrupt:
            pass
        return 0
    receiver = OtlpReceiver(args.out, port=args.port, delay=args.delay, status=args.status)
    print(f"listening on {receiver.port}", flush=True)
    try:
        receiver.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        receiver._server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
