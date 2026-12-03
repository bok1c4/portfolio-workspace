"""Telemetry helper implementing contract C-002 (platform/contracts/c-002-telemetry.md).

Typical use::

    from portfolio_platform import telemetry

    telemetry.setup("ask-boris", "api")          # once, at start-up; no network call

    with telemetry.request("GET /ask", headers=incoming_headers):
        telemetry.get_logger("ask_boris.api").info("answering")
        calls.add(1)                              # a metric from telemetry.get_meter()
        out = telemetry.inject_headers()          # headers for a call to another service

The request wrapper is framework neutral. It starts the request's span when the
block is entered and, when the block ends, flushes all three signals (C002-9).
To flush after the response has been sent, enter the wrapper around the whole
handling and leave it after the response is written. Where the host freezes the
process once it has answered, leave the block before answering.

Nothing is exported on a timer: no periodic metric reader and no batch
processors are created, so no SDK background thread exists (C002-9, R-013).

Environment (C002-2): ``OTEL_EXPORTER_OTLP_ENDPOINT``,
``OTEL_EXPORTER_OTLP_HEADERS`` and ``PLATFORM_ENVIRONMENT``. The per-signal
variables, ``OTEL_RESOURCE_ATTRIBUTES``, ``OTEL_SERVICE_NAME``, the
``OTEL_*_EXPORTER`` selectors, the sampler and the timeout variables are not
read, so they cannot add a destination or break a rule.
"""

from __future__ import annotations

import asyncio
import contextlib
import functools
import http.client
import inspect
import logging
import os
import re
import socket
import ssl
import sys
import threading
import time
import traceback
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import unquote, urlsplit

from opentelemetry import trace
from opentelemetry._logs import SeverityNumber
from opentelemetry.context import Context
from opentelemetry.exporter.otlp.proto.common._log_encoder import encode_logs
from opentelemetry.exporter.otlp.proto.common.metrics_encoder import encode_metrics
from opentelemetry.exporter.otlp.proto.common.trace_encoder import encode_spans
from opentelemetry.sdk._logs import (
    LoggerProvider,
    LogRecordProcessor,
    ReadableLogRecord,
    ReadWriteLogRecord,
)
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import MetricReader
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import ReadableSpan, SpanProcessor, TracerProvider
from opentelemetry.sdk.trace.sampling import ALWAYS_ON
from opentelemetry.trace import SpanKind
from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator

__all__ = [
    "TelemetryConfigError",
    "add_secret",
    "arequest",
    "extract_context",
    "flush",
    "get_logger",
    "get_meter",
    "get_tracer",
    "inject_headers",
    "request",
    "setup",
    "shutdown",
    "traced",
]

BUDGET_SECONDS = 1.0  # C002-10: one budget for the three exports together
PEAK_MEMORY_METRIC = "portfolio.process.memory.peak"  # C002-17
ENVIRONMENTS = ("development", "production")
UNATTRIBUTED = "unattributed"
MAX_HELD = 4096  # held, unsent items per signal; the oldest are dropped beyond this

_log = logging.getLogger(__name__)
_propagator = TraceContextTextMapPropagator()


class TelemetryConfigError(ValueError):
    """Telemetry cannot start: the project or the service is missing (C002-5)."""


# --- holding instead of exporting on a timer (C002-9) ------------------------


class _HeldSpans(SpanProcessor):
    """Holds ended spans until the flush. No thread, no timer."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._spans: list[ReadableSpan] = []

    def on_end(self, span: ReadableSpan) -> None:
        with self._lock:
            self._spans.append(span)
            del self._spans[:-MAX_HELD]

    def take(self) -> list[ReadableSpan]:
        with self._lock:  # C002-10: the held data is cleared when the flush starts
            spans, self._spans = self._spans, []
        return spans

    def shutdown(self) -> None:  # C002-9: at shutdown nothing is sent
        pass

    def force_flush(self, timeout_millis: int = 30000) -> bool:
        return True


class _HeldLogs(LogRecordProcessor):
    """Holds log records until the flush. No thread, no timer."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._records: list[ReadableLogRecord] = []

    def on_emit(self, log_record: ReadWriteLogRecord) -> None:
        readable = ReadableLogRecord(
            log_record=log_record.log_record,
            resource=log_record.resource,
            instrumentation_scope=log_record.instrumentation_scope,
        )
        with self._lock:
            self._records.append(readable)
            del self._records[:-MAX_HELD]

    def take(self) -> list[ReadableLogRecord]:
        with self._lock:
            records, self._records = self._records, []
        return records

    def shutdown(self) -> None:
        pass

    def force_flush(self, timeout_millis: int = 30000) -> bool:
        return True


class _CollectOnDemandReader(MetricReader):
    """A metric reader that collects only when the flush asks (C002-9). It has no timer."""

    def __init__(self) -> None:
        super().__init__()
        self._data = None

    def _receive_metrics(self, metrics_data, timeout_millis: float = 10_000, **kwargs) -> None:
        self._data = metrics_data

    def take(self):
        self._data = None
        self.collect()
        data, self._data = self._data, None
        return data

    def force_flush(self, timeout_millis: float = 10_000) -> bool:
        return True  # the SDK would collect here; nothing may be exported outside the flush

    def shutdown(self, timeout_millis: float = 30_000, **kwargs) -> None:
        pass


# --- filters: keys (C002-14, R-042) and client address (C002-15, R-053) -------

REDACTED = "[redacted]"

# C002-15: attributes that identify the client's network address.
_ADDRESS_NAMES = frozenset(
    {
        "client.address",
        "client.port",
        "network.peer.address",
        "network.peer.port",
        "http.request.header.forwarded",
        "http.request.header.x-forwarded-for",
        "http.request.header.x-real-ip",
        "http.client_ip",
        "net.peer.ip",
        "net.sock.peer.addr",
        "net.sock.peer.port",
        "net.peer.port",
        "net.peer.name",
    }
)
_HEADER_PREFIXES = ("http.request.header.", "http.response.header.")

# C002-14: attribute names that carry credentials, matched on whole words so that
# "gen_ai.usage.input_tokens" is kept and "http.request.header.authorization" is not.
_CREDENTIAL_WORDS = frozenset(
    {
        "authorization",
        "cookie",
        "password",
        "passwd",
        "secret",
        "secrets",
        "token",
        "credential",
        "credentials",
        "apikey",
        "bearer",
    }
)
_CREDENTIAL_RUNS = ("apikey", "accesskey", "secretkey", "privatekey", "authtoken")
_SECRET_ENV_NAME = re.compile(r"(KEY|TOKEN|SECRET|PASSWORD|PASSWD|CREDENTIAL)", re.IGNORECASE)


def _normalise_name(name: str) -> str:
    name = name.lower()
    for prefix in _HEADER_PREFIXES:
        if name.startswith(prefix):
            return prefix + name[len(prefix) :].replace("_", "-")
    return name


def _is_credential_name(name: str) -> bool:
    lowered = name.lower()
    words = [w for w in re.split(r"[^a-z0-9]+", lowered) if w]
    if lowered.startswith("gen_ai."):
        # OpenTelemetry's token-count attributes (input_tokens) and "gen_ai.token.type"
        # are counts and labels, not credentials.
        words = [w for w in words if w != "token"]
    if any(w in _CREDENTIAL_WORDS for w in words):
        return True
    squashed = "".join(words)
    return any(run in squashed for run in _CREDENTIAL_RUNS)


@dataclass
class _Filter:
    """Drops credential and address attributes and masks configured key values.

    Applied to the encoded protobuf of all three signals just before sending, so
    spans, span events, links, log records, metric points and resources are all
    covered, whatever put the value there.
    """

    secrets: set[str] = field(default_factory=set)
    dropped_names: set[str] = field(default_factory=lambda: set(_ADDRESS_NAMES))

    def add_secret(self, value: str, minimum: int = 4) -> None:
        if isinstance(value, str) and len(value.strip()) >= minimum:
            self.secrets.add(value.strip())

    def add_address_header(self, header: str) -> None:
        self.dropped_names.add(_normalise_name("http.request.header." + header))

    def drops(self, key: str) -> bool:
        # C002-14 and C002-15
        return _normalise_name(key) in self.dropped_names or _is_credential_name(key)

    def mask(self, text: str) -> str:
        # C002-14: longest first so that a key containing another key is fully masked
        for secret in sorted(self.secrets, key=len, reverse=True):
            if secret in text:
                text = text.replace(secret, REDACTED)
        return text

    def scrub(self, message) -> None:
        """Remove and mask, in place, throughout a protobuf message."""
        for descriptor, value in message.ListFields():
            repeated = getattr(descriptor, "is_repeated", None)
            if repeated is None:
                repeated = descriptor.label == descriptor.LABEL_REPEATED
            if descriptor.message_type is not None:
                if repeated:
                    if (
                        descriptor.message_type.full_name
                        == "opentelemetry.proto.common.v1.KeyValue"
                    ):
                        for index in reversed(range(len(value))):
                            if self.drops(value[index].key):
                                del value[index]
                    for child in value:
                        self.scrub(child)
                else:
                    self.scrub(value)
            elif descriptor.cpp_type == descriptor.CPPTYPE_STRING:
                if descriptor.type == descriptor.TYPE_BYTES:
                    if descriptor.name == "bytes_value" and any(
                        s.encode() in value for s in self.secrets
                    ):
                        setattr(message, descriptor.name, REDACTED.encode())
                elif repeated:
                    for index, item in enumerate(value):
                        value[index] = self.mask(item)
                else:
                    masked = self.mask(value)
                    if masked != value:
                        setattr(message, descriptor.name, masked)


def _parse_headers(raw: str) -> dict[str, str]:
    """OTEL_EXPORTER_OTLP_HEADERS: ``k1=v1,k2=v2``, values percent-encoded."""
    headers: dict[str, str] = {}
    for pair in raw.split(","):
        name, sep, value = pair.partition("=")
        if sep and name.strip():
            headers[name.strip()] = unquote(value.strip())
    return headers


# --- state -------------------------------------------------------------------


@dataclass
class _State:
    resource: Resource
    endpoint: str | None
    headers: dict[str, str]
    filter: _Filter
    spans: _HeldSpans
    logs: _HeldLogs
    reader: _CollectOnDemandReader
    tracer_provider: TracerProvider
    logger_provider: LoggerProvider
    meter_provider: MeterProvider
    memory_gauge: Any
    failed_exports: int = 0

    def __repr__(self) -> str:  # C002-3: never show the headers (they hold the token)
        return f"<telemetry state for {dict(self.resource.attributes)}>"


_state: _State | None = None
_state_lock = threading.Lock()


def _require() -> _State:
    if _state is None:
        raise TelemetryConfigError("telemetry.setup(project, service) has not been called")
    return _state


def setup(
    project: str,
    service: str,
    *,
    secrets: Iterable[str] = (),
    client_address_headers: Iterable[str] = (),
) -> None:
    """Configure telemetry once, at start-up. Makes no network call.

    ``secrets``: key values to mask everywhere, besides the store's token and the
    values of environment variables whose names contain KEY, TOKEN, SECRET,
    PASSWORD or CREDENTIAL (C002-14). ``client_address_headers``: names of
    request headers the host sets with the visitor's address, dropped like the
    forwarding headers (C002-15).

    Raises TelemetryConfigError when the project or the service is missing (C002-5).
    """
    global _state
    # C002-5: refuse to start without project or service; "unknown_service" counts as missing.
    project = (project or "").strip() if isinstance(project, str) or project is None else ""
    service = (service or "").strip() if isinstance(service, str) or service is None else ""
    if not project:
        raise TelemetryConfigError("telemetry needs a project (service.namespace)")
    if not service or service.startswith("unknown_service"):
        raise TelemetryConfigError("telemetry needs a service name (service.name)")

    # C002-5: only these values; never another project's name, never OTEL_RESOURCE_ATTRIBUTES.
    environment = os.environ.get("PLATFORM_ENVIRONMENT", "")
    if environment not in ENVIRONMENTS:
        environment = UNATTRIBUTED
    # C002-4: the three resource attributes, set once, on every signal.
    resource = Resource(
        {
            "service.namespace": project,
            "service.name": service,
            "deployment.environment.name": environment,
        }
    )

    # C002-2: one base address and one header set, from the standard variables.
    endpoint = (os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT") or "").strip() or None
    headers = _parse_headers(os.environ.get("OTEL_EXPORTER_OTLP_HEADERS", ""))

    flt = _Filter()
    # C002-3, C002-14: the store's token is a key; so are the configured ones.
    for value in headers.values():
        flt.add_secret(value)
        flt.add_secret(value.split(" ", 1)[-1], minimum=8)  # the token without its scheme
    for value in secrets:
        flt.add_secret(value)
    own_values = set(dict(resource.attributes).values())
    for name, value in os.environ.items():
        if _SECRET_ENV_NAME.search(name) and name != "OTEL_EXPORTER_OTLP_HEADERS":
            if len(value.strip()) >= 8 and value.strip() not in own_values:
                flt.add_secret(value)
    for header in client_address_headers:
        flt.add_address_header(header)

    spans, logs, reader = _HeldSpans(), _HeldLogs(), _CollectOnDemandReader()
    # C002-7: every request is traced, not sampled away.
    tracer_provider = TracerProvider(sampler=ALWAYS_ON, resource=resource, shutdown_on_exit=False)
    tracer_provider.add_span_processor(spans)
    logger_provider = LoggerProvider(resource=resource, shutdown_on_exit=False)
    logger_provider.add_log_record_processor(logs)
    meter_provider = MeterProvider(
        metric_readers=[reader], resource=resource, shutdown_on_exit=False
    )
    gauge = meter_provider.get_meter("portfolio_platform").create_gauge(
        PEAK_MEMORY_METRIC,
        unit="By",
        description="Highest resident memory use of the process since it started",
    )
    with _state_lock:
        _state = _State(
            resource, endpoint, headers, flt, spans, logs, reader,
            tracer_provider, logger_provider, meter_provider, gauge,
        )  # fmt: skip


def shutdown() -> None:
    """Forget the configuration. Nothing is sent: held data is dropped (C002-9)."""
    global _state
    with _state_lock:
        _state = None


def add_secret(value: str) -> None:
    """Mask a key's value in every signal from now on (C002-14)."""
    _require().filter.add_secret(value)


# --- tracer, meter, logger ---------------------------------------------------


def get_tracer(name: str = "portfolio_platform") -> trace.Tracer:
    return _require().tracer_provider.get_tracer(name)


def get_meter(name: str = "portfolio_platform"):
    """A meter whose points are sent with the next flush, and only then."""
    return _require().meter_provider.get_meter(name)


_RESERVED_LOG_ATTRS = frozenset(logging.LogRecord("", 0, "", 0, "", (), None).__dict__) | {
    "message",
    "asctime",
    "taskName",
}
_SEVERITY = (
    (logging.CRITICAL, SeverityNumber.FATAL, "FATAL"),
    (logging.ERROR, SeverityNumber.ERROR, "ERROR"),
    (logging.WARNING, SeverityNumber.WARN, "WARN"),
    (logging.INFO, SeverityNumber.INFO, "INFO"),
    (logging.DEBUG, SeverityNumber.DEBUG, "DEBUG"),
)


def _attribute_value(value: Any) -> Any:
    if isinstance(value, str | bool | int | float):
        return value
    if isinstance(value, list | tuple) and all(
        isinstance(v, str | bool | int | float) for v in value
    ):
        return list(value)
    return str(value)


class _LogHandler(logging.Handler):
    """Turns standard log records into OTLP log records carrying the request's ids (C002-8)."""

    def emit(self, record: logging.LogRecord) -> None:
        state = _state
        if state is None:
            return
        try:
            attributes = {
                key: _attribute_value(value)
                for key, value in vars(record).items()
                if key not in _RESERVED_LOG_ATTRS
            }
            if record.exc_info and record.exc_info[0] is not None:
                exc_type, exc, _ = record.exc_info
                attributes["exception.type"] = exc_type.__qualname__
                attributes["exception.message"] = str(exc)
                attributes["exception.stacktrace"] = "".join(
                    traceback.format_exception(*record.exc_info)
                )
            number, text = next(
                ((n, t) for level, n, t in _SEVERITY if record.levelno >= level),
                (SeverityNumber.TRACE, "TRACE"),
            )
            # The current context is the request's: the SDK takes trace_id and span_id from it.
            state.logger_provider.get_logger("portfolio_platform.telemetry").emit(
                timestamp=int(record.created * 1e9),
                severity_number=number,
                severity_text=text,
                body=record.getMessage(),
                attributes=attributes,
            )
        except Exception:  # a log line must never break the request
            self.handleError(record)

    def handleError(self, record: logging.LogRecord) -> None:  # noqa: N802
        pass


_handler = _LogHandler()


def get_logger(name: str) -> logging.Logger:
    """A standard logger whose records are sent with the next flush (C002-8).

    Its level is INFO unless it already has one. Never log a visitor's address
    (C002-15) or, in production, prompt or answer text (C002-16).
    """
    logger = logging.getLogger(name)
    if logger.level == logging.NOTSET:
        logger.setLevel(logging.INFO)
    if _handler not in logger.handlers:
        logger.addHandler(_handler)
    return logger


# --- trace context (C002-6) --------------------------------------------------


def extract_context(headers: Mapping[str, str] | None) -> Context:
    """Continue a trace from incoming headers (traceparent, tracestate); names any case."""
    carrier = {str(k).lower(): v for k, v in (headers or {}).items()}
    return _propagator.extract(carrier)


def inject_headers(headers: Mapping[str, str] | None = None) -> dict[str, str]:
    """A copy of ``headers`` plus trace context headers, for a call to another service."""
    carrier = dict(headers or {})
    _propagator.inject(carrier)
    return carrier


# --- the request wrapper -----------------------------------------------------


@contextlib.contextmanager
def _request_span(name, headers, kind, attributes):
    state = _require()
    context = extract_context(headers) if headers else None
    # Only the trace context is read from the headers; they are never recorded (C002-15).
    with state.tracer_provider.get_tracer("portfolio_platform").start_as_current_span(
        name, context=context, kind=kind, attributes=attributes
    ) as span:
        yield span


@contextlib.contextmanager
def request(
    name: str,
    *,
    headers: Mapping[str, str] | None = None,
    kind: SpanKind = SpanKind.SERVER,
    attributes: Mapping[str, Any] | None = None,
):
    """One request: its span starts here and all three signals are flushed when the block ends.

    ``headers`` are the incoming request's; trace context is continued from them.
    The caller's own exceptions pass through, recorded on the span.
    """
    try:
        with _request_span(name, headers, kind, attributes) as span:
            yield span
    finally:
        flush()


@contextlib.asynccontextmanager
async def arequest(name, *, headers=None, kind=SpanKind.SERVER, attributes=None):
    """``request`` for async code: the flush runs in a worker thread, not in the event loop."""
    try:
        with _request_span(name, headers, kind, attributes) as span:
            yield span
    finally:
        await asyncio.to_thread(flush)


def traced(name: str | None = None, *, kind: SpanKind = SpanKind.SERVER):
    """Decorator form of the request wrapper, for jobs and eval cases (sync or async)."""

    def decorate(fn):
        span_name = name or fn.__qualname__
        if inspect.iscoroutinefunction(fn):

            @functools.wraps(fn)
            async def async_wrapper(*args, **kwargs):
                async with arequest(span_name, kind=kind):
                    return await fn(*args, **kwargs)

            return async_wrapper

        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            with request(span_name, kind=kind):
                return fn(*args, **kwargs)

        return wrapper

    return decorate


# --- the flush (C002-9, C002-10, C002-11) --------------------------------------


def _peak_memory_bytes() -> int | None:
    """Highest resident memory since the process started, from the operating system (C002-17)."""
    try:
        import resource
    except ImportError:  # Windows: no getrusage
        return None
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return peak if sys.platform == "darwin" else peak * 1024  # Linux reports KiB


class _Send(threading.Thread):
    """One export: a single attempt, never retried (C002-10)."""

    def __init__(self, url: str, headers: dict[str, str], body: bytes, deadline: float):
        super().__init__(name="portfolio-telemetry-flush", daemon=True)
        parts = urlsplit(url)
        remaining = max(deadline - time.monotonic(), 0.01)
        if parts.scheme == "https":
            self.conn: http.client.HTTPConnection = http.client.HTTPSConnection(
                parts.hostname, parts.port, timeout=remaining, context=ssl.create_default_context()
            )
        else:
            self.conn = http.client.HTTPConnection(parts.hostname, parts.port, timeout=remaining)
        self.path = (parts.path or "/") + (f"?{parts.query}" if parts.query else "")
        self.headers = {**headers, "Content-Type": "application/x-protobuf"}
        self.body, self.deadline = body, deadline
        self.accepted = False

    def run(self) -> None:
        try:
            self.conn.connect()
            if time.monotonic() >= self.deadline:  # the budget ended while connecting
                return
            self.conn.request("POST", self.path, body=self.body, headers=self.headers)
            response = self.conn.getresponse()
            response.read()
            self.accepted = 200 <= response.status < 300
        except Exception:  # C002-11: swallowed
            pass
        finally:
            self.conn.close()

    def abort(self) -> None:
        """The budget ended: close the socket so nothing more is sent or waited for."""
        sock = self.conn.sock
        if sock is not None:
            with contextlib.suppress(OSError):
                sock.shutdown(socket.SHUT_RDWR)
        with contextlib.suppress(Exception):
            self.conn.close()


def flush() -> None:
    """Send everything held, once: the three signals at the same time, one budget of 1 second.

    What the store has not accepted by then is dropped, never sent later. Never raises.
    """
    state = _state
    if state is None:
        return
    try:
        _flush(state)
    except Exception:  # C002-11: no exception from exporting reaches the caller
        state.failed_exports += 1


def _flush(state: _State) -> None:
    # C002-17: record the peak memory at each flush, then collect.
    peak = _peak_memory_bytes()
    if peak is not None:
        state.memory_gauge.set(peak)
    # C002-10: the held data is cleared here, so dropped data is never sent by a later flush.
    spans = state.spans.take()
    logs = state.logs.take()
    try:
        metrics = state.reader.take()
    except Exception:
        metrics = None

    payloads: list[tuple[str, bytes]] = []
    if spans:
        payloads.append(("v1/traces", _encode(state, encode_spans(spans))))
    if metrics is not None and metrics.resource_metrics:
        payloads.append(("v1/metrics", _encode(state, encode_metrics(metrics))))
    if logs:
        payloads.append(("v1/logs", _encode(state, encode_logs(logs))))
    if not payloads or state.endpoint is None:
        return

    base = state.endpoint.rstrip("/")
    deadline = time.monotonic() + BUDGET_SECONDS  # C002-10: measured from when sending starts
    sends = [_Send(f"{base}/{path}", state.headers, body, deadline) for path, body in payloads]
    for send in sends:  # concurrently
        send.start()
    for send in sends:
        send.join(max(deadline - time.monotonic(), 0.0))
    for send in sends:
        if send.is_alive():
            send.abort()  # not accepted within the budget: dropped
        if not send.accepted:
            state.failed_exports += 1


def _encode(state: _State, message) -> bytes:
    state.filter.scrub(message)  # C002-14, C002-15: before anything leaves the process
    return message.SerializeToString()


def _debug_component_names() -> list[str]:
    """Class names of the readers and processors in use (for tests of C002-9)."""
    state = _require()
    return [type(state.reader).__name__, type(state.spans).__name__, type(state.logs).__name__]
