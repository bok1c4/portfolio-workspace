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

Buffers are process-wide, not per request. A flush ships whatever finished
spans, log records and metric points are held at that moment, including those of
other requests still running; if the flush is dropped (budget over, store down,
too many sends in flight), those are dropped with it. Metrics are the
exception in what a later flush carries (C002-10, S-7): sums and histograms are
sent with cumulative temporality, as running totals since the process started,
so the next flush includes the counts of an abandoned one, though the abandoned
export itself is never retried. Each process sends its own
``service.instance.id``. Nested
``request()`` blocks each make a span (the inner one a child) and each flush at
its end; the inner flush ships what has finished by then and the outer one the
rest. Spans of a request that is still open are not shipped by anyone else's
flush. After ``fork()`` the child starts with empty buffers.

No telemetry error reaches the caller: ``request()`` falls back to a
non-recording span, and ``flush()`` never raises.

Nothing is exported on a timer: no periodic metric reader and no batch
processors are created, so no SDK background thread exists (C002-9, R-013).
Each flush starts at most three short-lived threads, one per signal, that end
by the flush's deadline; no thread lives on between flushes.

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
import inspect
import ipaddress
import json
import logging
import os
import re
import socket
import ssl
import sys
import threading
import time
import traceback
import uuid
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any, NamedTuple
from urllib.parse import quote, quote_plus, unquote, urlsplit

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
from opentelemetry.sdk.metrics import (
    Counter,
    Histogram,
    MeterProvider,
    ObservableCounter,
    ObservableGauge,
    ObservableUpDownCounter,
    UpDownCounter,
)
from opentelemetry.sdk.metrics.export import AggregationTemporality, MetricReader
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import ReadableSpan, SpanProcessor, TracerProvider
from opentelemetry.sdk.trace.sampling import ALWAYS_ON
from opentelemetry.trace import SpanKind
from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator

__all__ = [
    "TelemetryConfigError",
    "add_secret",
    "aflush",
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
MAX_LIVE_SENDS = 24  # send threads alive at once; a flush that would exceed this is dropped
SEND_THREAD_NAME = "portfolio-telemetry-flush"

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

    def _reset(self) -> None:  # in a forked child
        self._lock = threading.Lock()
        self._spans = []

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

    def _reset(self) -> None:
        self._lock = threading.Lock()
        self._records = []

    def shutdown(self) -> None:
        pass

    def force_flush(self, timeout_millis: int = 30000) -> bool:
        return True


# C002-10 (S-7): cumulative temporality for every instrument kind, because the
# store refuses a monotonic sum sent as delta. Sums and histograms are running
# totals since the process started; the start time of a point stays the start of
# the instrument, not of the last flush. An abandoned export is not retried, but
# the next flush's totals include its counts. Every instrument is reported on
# every collection, including ones this request did not touch.
_CUMULATIVE = {
    kind: AggregationTemporality.CUMULATIVE
    for kind in (
        Counter,
        UpDownCounter,
        Histogram,
        ObservableCounter,
        ObservableUpDownCounter,
        ObservableGauge,
    )
}


class _CollectOnDemandReader(MetricReader):
    """A metric reader that collects only when the flush asks (C002-9). It has no timer."""

    def __init__(self) -> None:
        super().__init__(preferred_temporality=dict(_CUMULATIVE))
        self._data = None
        self._lock = threading.Lock()

    def _receive_metrics(self, metrics_data, timeout_millis: float = 10_000, **kwargs) -> None:
        self._data = metrics_data

    def take(self):
        with self._lock:  # collect and take as one step: two flushes cannot share a collection
            self._data = None
            self.collect()
            data, self._data = self._data, None
        return data

    def _reset(self) -> None:
        self._lock = threading.Lock()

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
        "http.client_ip",
        "net.peer.ip",
        "net.sock.peer.addr",
        "net.sock.peer.port",
        "net.peer.port",
        "net.peer.name",
    }
)
# Request headers that carry the visitor's address: always dropped as attributes,
# and their values are masked everywhere during the request that carried them.
_ADDRESS_HEADERS = (
    "forwarded",
    "x-forwarded-for",
    "x-real-ip",
    "cf-connecting-ip",
    "true-client-ip",
)
_HEADER_PREFIXES = ("http.request.header.", "http.response.header.")
# Attributes holding a URL: the query string can hold keys and addresses.
_URL_ATTRIBUTES = frozenset({"url.full", "http.url", "http.target", "url.original"})
_QUERY_ATTRIBUTES = frozenset({"url.query"})

# C002-14: attribute names that carry credentials, matched on whole segments
# (split on . _ -). A name is dropped when its LAST segment is one of these ...
_CREDENTIAL_LAST = frozenset(
    {
        "authorization",
        "cookie",
        "password",
        "passwd",
        "secret",
        "credential",
        "credentials",
        "apikey",
        "token",
    }
)
# ... or when it ends in "key" after one of these ("api_key", "x-api-key"; but
# "sort_key", "cache.key" and "idempotency_key" are kept) ...
_KEY_QUALIFIERS = frozenset({"api", "access", "secret", "private", "signing", "auth"})
# ... or when "token" appears earlier unless it is a count or a type ("token_count",
# "token_type" are kept; "refresh_token_usage" is dropped).
_TOKEN_EXEMPT_NEXT = frozenset({"count", "type"})
_EXEMPT_PREFIXES = ("gen_ai.usage.", "portfolio.llm.")
_SECRET_ENV_WORDS = frozenset(
    {"KEY", "TOKEN", "SECRET", "PASSWORD", "PASSWD", "CREDENTIAL", "CREDENTIALS", "APIKEY"}
)


def _segments(name: str) -> list[str]:
    return [s for s in re.split(r"[^a-z0-9]+", name.lower()) if s]


def _normalise_name(name: str) -> str:
    name = name.lower()
    for prefix in _HEADER_PREFIXES:
        if name.startswith(prefix):
            return prefix + name[len(prefix) :].replace("_", "-")
    return name


def _is_credential_name(name: str) -> bool:
    lowered = name.lower()
    if lowered.startswith(_EXEMPT_PREFIXES):
        return False  # counts, labels and our own LLM attributes
    words = _segments(lowered)
    if not words:
        return False
    if words[-1] in _CREDENTIAL_LAST:
        return True
    if words[-1] == "key" and len(words) > 1 and words[-2] in _KEY_QUALIFIERS:
        return True
    return any(
        word == "token" and following not in _TOKEN_EXEMPT_NEXT
        for word, following in zip(words, words[1:], strict=False)
    )


def _is_secret_env_name(name: str) -> bool:
    return any(w in _SECRET_ENV_WORDS for w in re.split(r"[^A-Za-z0-9]+", name.upper()))


def _variants(value: str) -> set[str]:
    """The text of a value as it may appear raw, percent-encoded or JSON-escaped."""
    forms = {
        value,
        quote(value, safe=""),
        quote_plus(value),
        json.dumps(value)[1:-1],
        json.dumps(value, ensure_ascii=False)[1:-1],
    }
    return {f for f in forms if f}


def _strip_query(url: str) -> str:
    return url.split("?", 1)[0].split("#", 1)[0]


def _header_map(headers: Any) -> dict[str, str]:
    """Header names lower-cased, values as text. Accepts a mapping, a list of
    (name, value) pairs (ASGI style) and str or bytes. Never raises."""
    result: dict[str, str] = {}
    try:
        pairs = headers.items() if hasattr(headers, "items") else (headers or ())
        for name, value in pairs:
            if isinstance(name, bytes):
                name = name.decode("latin-1")
            if isinstance(value, bytes):
                value = value.decode("latin-1")
            key = str(name).lower()
            result[key] = f"{result[key]}, {value}" if key in result else str(value)
    except Exception:
        pass
    return result


WORD_BOUNDARY_BELOW = 12  # keys shorter than this are masked only as whole words


class _MaskView(NamedTuple):
    whole: list[str]  # long keys: masked wherever they occur
    word_re: re.Pattern | None  # short keys and exact visitor text: whole words only
    ips: frozenset  # visitor addresses by value (normalised)


def _ip_key(text: str) -> str | None:
    """One key for every spelling of an address: IPv4-mapped IPv6 is the IPv4 address."""
    try:
        ip = ipaddress.ip_address(text.split("%", 1)[0])
    except ValueError:
        return None
    if ip.version == 6:
        return str(ip.ipv4_mapped) if ip.ipv4_mapped is not None else ip.exploded
    return str(ip)


def _address_tokens(raw: str) -> set[tuple[str, str]]:
    """The addresses in a forwarding header (a comma separated list, or ``Forwarded:`` syntax)."""
    tokens: set[tuple[str, str]] = set()
    for part in re.split(r"[,;\s]+", raw):
        if "=" in part:
            part = part.split("=", 1)[1]  # for=..., by=...
        part = part.strip("\"'")
        if part.startswith("["):
            part = part[1:].split("]", 1)[0]  # [v6]:port
        elif part.count(":") == 1 and "." in part:
            part = part.split(":", 1)[0]  # v4:port
        part = part.split("%", 1)[0]  # zone
        key = _ip_key(part)
        if key is not None:
            tokens.add(("ip", key))
            if ":" in key:  # percent-encoded forms, which a scan for addresses does not see
                ip = ipaddress.ip_address(key)
                for form in (ip.compressed, ip.exploded):
                    for text in (form, form.upper()):
                        tokens.add(("text", quote(text, safe="")))
        elif len(part) >= 3 and ("." in part or ":" in part):
            tokens |= {("text", v) for v in _variants(part)}
    return tokens


_RUN = re.compile(r"[0-9A-Fa-f:.]+")
_V4_PORT = re.compile(r"(\d{1,3}(?:\.\d{1,3}){3}):\d+")


def _held_prefix(run: str, keys: frozenset) -> int:
    """Length of the held address at the start of ``run``, 0 if there is none."""
    trimmed = run.rstrip(".")  # a full stop after the address
    for candidate in (run, trimmed, trimmed.rstrip(":")):
        if candidate and _ip_key(candidate) in keys:
            return len(candidate)
    match = _V4_PORT.match(run)
    if match and _ip_key(match.group(1)) in keys:
        return len(match.group(1))
    return 0


def _mask_addresses(text: str, keys: frozenset) -> str:
    """Mask every spelling of the held addresses (compressed, exploded, case, mapped, port).

    An address is matched only where nothing that could continue it comes before or
    after it: 10.0.0.1 is not found inside 10.0.0.12 or 010.0.0.1.
    """
    out: list[str] = []
    last = 0
    for match in _RUN.finditer(text):
        run, start, stop = match.group(), match.start(), match.end()
        if stop < len(text) and (text[stop].isalnum() or text[stop] == "_"):
            continue
        offsets = [0, 1] if run.startswith(":") and not run.startswith("::") else [0]
        for offset in offsets:
            if offset == 0 and start > 0 and (text[start - 1].isalnum() or text[start - 1] == "_"):
                continue
            length = _held_prefix(run[offset:], keys)
            if length:
                out.append(text[last : start + offset])
                out.append(REDACTED)
                last = start + offset + length
                break
    out.append(text[last:])
    return "".join(out)


@dataclass
class _Filter:
    """Drops credential and address attributes and masks configured key values.

    Applied to the encoded protobuf of all three signals just before sending, so
    spans, span events, links, log records, metric points and resources are all
    covered, whatever put the value there.
    """

    secrets: set[str] = field(default_factory=set)
    address_headers: set[str] = field(default_factory=lambda: set(_ADDRESS_HEADERS))
    dropped_names: set[str] = field(default_factory=lambda: set(_ADDRESS_NAMES))
    # Visitor addresses held for the length of one request, with how many requests hold each:
    # ``visitor_ips`` by normalised address, ``visitor_text`` as exact text (encoded forms).
    visitor_ips: dict[str, int] = field(default_factory=dict)
    visitor_text: dict[str, int] = field(default_factory=dict)
    # Released while a flush was in progress: still masked until no flush is, because that
    # flush may have taken records of the request that has just ended (C002-15).
    retired_ips: set[str] = field(default_factory=set)
    retired_text: set[str] = field(default_factory=set)
    active_flushes: int = 0
    _lock: threading.Lock = field(default_factory=threading.Lock)

    @property
    def visitor(self) -> list[str]:  # for tests
        with self._lock:
            return [*self.visitor_ips, *self.visitor_text]

    def flush_started(self) -> None:
        with self._lock:
            self.active_flushes += 1

    def flush_finished(self) -> None:
        with self._lock:
            self.active_flushes -= 1
            if self.active_flushes <= 0:
                self.active_flushes = 0
                self.retired_ips.clear()
                self.retired_text.clear()

    def reset_after_fork(self) -> None:
        self._lock = threading.Lock()
        self.visitor_ips, self.visitor_text = {}, {}
        self.retired_ips, self.retired_text = set(), set()
        self.active_flushes = 0

    def __post_init__(self) -> None:
        for header in self.address_headers:
            self.dropped_names.add("http.request.header." + header)

    def add_secret(self, value: str, minimum: int = 4) -> None:
        if isinstance(value, str) and len(value.strip()) >= minimum:
            self.secrets |= _variants(value.strip())

    def add_address_header(self, header: str) -> None:
        header = header.strip().lower()
        self.address_headers.add(header)
        self.dropped_names.add(_normalise_name("http.request.header." + header))

    def hold_visitor(self, headers: Any) -> list[tuple[str, str]]:
        """C002-15: remember the addresses in the visitor-address headers of one request.

        Addresses are parsed (``ipaddress``) and held by value, so that every spelling
        is masked later; anything that does not parse is held as exact text.
        """
        tokens: set[tuple[str, str]] = set()
        mapped = _header_map(headers)
        with self._lock:
            names = tuple(self.address_headers)
        for name in names:
            raw = mapped.get(name)
            if raw:
                tokens |= _address_tokens(raw)
        with self._lock:
            for kind, value in tokens:
                held = self.visitor_ips if kind == "ip" else self.visitor_text
                held[value] = held.get(value, 0) + 1
        return list(tokens)

    def release_visitor(self, tokens: list[tuple[str, str]]) -> None:
        with self._lock:
            for kind, value in tokens:
                held = self.visitor_ips if kind == "ip" else self.visitor_text
                retired = self.retired_ips if kind == "ip" else self.retired_text
                if held.get(value, 0) <= 1:
                    held.pop(value, None)
                    if self.active_flushes > 0:
                        retired.add(value)
                else:
                    held[value] -= 1

    def drops(self, key: str) -> bool:
        # C002-14 and C002-15
        return _normalise_name(key) in self.dropped_names or _is_credential_name(key)

    def view(self) -> _MaskView:
        """What to mask, captured once for a whole message."""
        with self._lock:
            whole = sorted((s for s in self.secrets if len(s) >= WORD_BOUNDARY_BELOW), key=len)
            words = {s for s in self.secrets if len(s) < WORD_BOUNDARY_BELOW}
            words |= set(self.visitor_text) | self.retired_text
            ips = frozenset(self.visitor_ips) | frozenset(self.retired_ips)
        word_forms = sorted(words, key=len, reverse=True)
        word_re = None
        if word_forms:
            alternatives = "|".join(re.escape(w) for w in word_forms)
            word_re = re.compile(
                rf"(?<![0-9A-Za-z_-])(?:{alternatives})(?![0-9A-Za-z_-]|[.:][0-9A-Za-z])"
            )
        return _MaskView(sorted(whole, key=len, reverse=True), word_re, ips)

    def mask(self, text: str, view: _MaskView | None = None) -> str:
        # C002-14, C002-15: longest first so that a key containing another key is fully masked
        view = view or self.view()
        for secret in view.whole:
            if secret in text:
                text = text.replace(secret, REDACTED)
        if view.word_re is not None:
            text = view.word_re.sub(REDACTED, text)
        if view.ips:
            text = _mask_addresses(text, view.ips)
        return text

    def _clean_key_values(self, key_values) -> None:
        for index in reversed(range(len(key_values))):
            kv = key_values[index]
            if self.drops(kv.key) or kv.key in _QUERY_ATTRIBUTES:
                del key_values[index]
            elif kv.key in _URL_ATTRIBUTES and kv.value.WhichOneof("value") == "string_value":
                kv.value.string_value = _strip_query(kv.value.string_value)

    def scrub(self, message, view: _MaskView | None = None) -> None:
        """Remove and mask, in place, throughout a protobuf message."""
        view = view or self.view()  # one view for the whole message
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
                        self._clean_key_values(value)
                    for child in value:
                        self.scrub(child, view)
                else:
                    self.scrub(value, view)
            elif descriptor.cpp_type == descriptor.CPPTYPE_STRING:
                if descriptor.type == descriptor.TYPE_BYTES:
                    if descriptor.name == "bytes_value":
                        text = value.decode("latin-1")
                        if self.mask(text, view) != text:
                            setattr(message, descriptor.name, REDACTED.encode())
                elif repeated:
                    for index, item in enumerate(value):
                        value[index] = self.mask(item, view)
                else:
                    masked = self.mask(value, view)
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
    ssl_context: ssl.SSLContext  # made once, here, not at each send
    failed_exports: int = 0
    _fail_lock: threading.Lock = field(default_factory=threading.Lock)

    def count_failure(self) -> None:
        with self._fail_lock:
            self.failed_exports += 1

    def __repr__(self) -> str:  # C002-3: never show the headers (they hold the token)
        return f"<telemetry state for {dict(self.resource.attributes)}>"


_state: _State | None = None
_state_lock = threading.Lock()
_live_sends = 0
_live_lock = threading.Lock()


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
    values of environment variables whose names contain the word KEY, TOKEN,
    SECRET, PASSWORD or CREDENTIAL (C002-14). ``client_address_headers``: names of
    request headers the host sets with the visitor's address, dropped like the
    forwarding headers and masked by value (C002-15).

    Raises TelemetryConfigError when the project or the service is missing (C002-5).
    """
    global _state
    # C002-5: refuse to start without project or service; "unknown_service" counts as missing.
    project = project.strip() if isinstance(project, str) else ""
    service = service.strip() if isinstance(service, str) else ""
    if not project:
        raise TelemetryConfigError("telemetry needs a project (service.namespace)")
    if not service or service.startswith("unknown_service"):
        raise TelemetryConfigError("telemetry needs a service name (service.name)")

    # C002-5: only these values; never another project's name, never OTEL_RESOURCE_ATTRIBUTES.
    environment = os.environ.get("PLATFORM_ENVIRONMENT", "")
    if environment not in ENVIRONMENTS:
        environment = UNATTRIBUTED
    # C002-4: the three resource attributes, set once, on every signal.
    # C002-10 (S-7): service.instance.id, unique per process, so the running totals of
    # two processes of one service are separate series. Made once, here.
    resource = Resource(
        {
            "service.namespace": project,
            "service.name": service,
            "deployment.environment.name": environment,
            "service.instance.id": str(uuid.uuid4()),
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
    own_values = {str(v) for v in dict(resource.attributes).values()}
    for name, value in os.environ.items():
        if _is_secret_env_name(name) and name != "OTEL_EXPORTER_OTLP_HEADERS":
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
            ssl.create_default_context(),
        )  # fmt: skip


def shutdown() -> None:
    """Forget the configuration. Nothing is sent: held data is dropped (C002-9)."""
    global _state
    with _state_lock:
        _state = None


def add_secret(value: str) -> None:
    """Mask a key's value in every signal from now on (C002-14)."""
    _require().filter.add_secret(value)


def _after_fork_in_child() -> None:
    """The child starts with empty buffers and fresh locks; nothing of the parent's is sent."""
    global _state_lock, _live_lock, _live_sends
    _state_lock = threading.Lock()
    _live_lock = threading.Lock()
    _live_sends = 0
    state = _state
    if state is not None:
        state.spans._reset()
        state.logs._reset()
        state.reader._reset()
        state.filter.reset_after_fork()
        state._fail_lock = threading.Lock()


if hasattr(os, "register_at_fork"):
    os.register_at_fork(after_in_child=_after_fork_in_child)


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


def extract_context(headers: Any) -> Context:
    """Continue a trace from incoming headers (traceparent, tracestate).

    Accepts a mapping, a list of (name, value) pairs as ASGI servers give, with
    str or bytes; names are case-insensitive. Never raises.
    """
    try:
        return _propagator.extract(_header_map(headers))
    except Exception:
        return Context()


def inject_headers(headers: Mapping[str, str] | None = None) -> dict[str, str]:
    """A copy of ``headers`` plus trace context headers, for a call to another service."""
    carrier = dict(headers or {})
    try:
        _propagator.inject(carrier)
    except Exception:
        pass
    return carrier


# --- the request wrapper -----------------------------------------------------


@contextlib.contextmanager
def _request_span(name, headers, kind, attributes):
    """The request's span. If telemetry cannot make one, a non-recording span is used instead."""
    scope = None
    try:
        state = _require()
        context = extract_context(headers) if headers else None
        # Only the trace context is read from the headers; they are never recorded (C002-15).
        scope = state.tracer_provider.get_tracer("portfolio_platform").start_as_current_span(
            name, context=context, kind=kind, attributes=attributes
        )
        span = scope.__enter__()
    except Exception:
        scope = None
        span = trace.NonRecordingSpan(trace.INVALID_SPAN_CONTEXT)
    if scope is None:
        yield span
        return
    try:
        yield span
    except BaseException:
        with contextlib.suppress(Exception):
            scope.__exit__(*sys.exc_info())
        raise
    else:
        with contextlib.suppress(Exception):
            scope.__exit__(None, None, None)


def _hold_visitor(headers) -> tuple[_Filter | None, list[str]]:
    # C002-15: mask this request's visitor-address header values everywhere until it is flushed.
    try:
        state = _state
        if state is not None and headers:
            return state.filter, state.filter.hold_visitor(headers)
    except Exception:
        pass
    return None, []


def _release_visitor(flt: _Filter | None, values: list[str]) -> None:
    if flt is not None:
        with contextlib.suppress(Exception):
            flt.release_visitor(values)


@contextlib.contextmanager
def request(
    name: str,
    *,
    headers: Any = None,
    kind: SpanKind = SpanKind.SERVER,
    attributes: Mapping[str, Any] | None = None,
):
    """One request: its span starts here and all three signals are flushed when the block ends.

    ``name`` must be a fixed route name ("GET /ask", "POST /documents/{id}"), never a raw
    request path, query string or anything else a visitor controls: it is not filtered for
    paths, and the helper never builds a name from one.

    ``headers`` are the incoming request's (a mapping or a list of pairs); trace
    context is continued from them. The caller's own exceptions pass through,
    recorded on the span.
    """
    flt, held = _hold_visitor(headers)
    try:
        with _request_span(name, headers, kind, attributes) as span:
            yield span
    finally:
        try:
            flush()
        finally:
            _release_visitor(flt, held)


@contextlib.asynccontextmanager
async def arequest(name, *, headers=None, kind=SpanKind.SERVER, attributes=None):
    """``request`` for async code: waits for the flush without blocking the event loop.

    ``name`` must be a fixed route name, as for ``request``.
    """
    flt, held = _hold_visitor(headers)
    try:
        with _request_span(name, headers, kind, attributes) as span:
            yield span
    finally:
        try:
            await aflush()
        finally:
            _release_visitor(flt, held)


def traced(name: str | None = None, *, kind: SpanKind = SpanKind.SERVER):
    """Decorator form of the request wrapper, for jobs and eval cases (sync or async).

    The span name is ``name``, else the function's qualified name: a fixed route name, never built
    from a request path or anything a visitor controls.
    """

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
    """One export: a single attempt, never retried (C002-10).

    The deadline is checked before every phase (resolve, connect, TLS, write,
    read) and no phase starts after it, so a thread that was slow in one phase
    ends without sending anything. Sockets are made here and closed by
    ``abort()`` when the budget ends.
    """

    def __init__(self, state: _State, url: str, body: bytes, deadline: float, on_done):
        super().__init__(name=SEND_THREAD_NAME, daemon=True)
        self.state, self.url, self.body, self.deadline = state, url, body, deadline
        self.on_done = on_done
        self.accepted = False
        self.cancelled = False
        self._socks: list[socket.socket] = []
        self._socks_lock = threading.Lock()

    def _left(self) -> float:
        return self.deadline - time.monotonic()

    def _live(self) -> bool:
        return not self.cancelled and self._left() > 0

    def _track(self, sock: socket.socket) -> socket.socket:
        with self._socks_lock:
            self._socks.append(sock)
            if self.cancelled:  # abort() ran while this socket was being made
                sock.close()
        return sock

    def _request_bytes(self, host: str, path: str) -> bytes:
        lines = [
            f"POST {path} HTTP/1.1",
            f"Host: {host}",
            "Content-Type: application/x-protobuf",
            f"Content-Length: {len(self.body)}",
            "Connection: close",
            "User-Agent: portfolio-platform-telemetry",
        ]
        for name, value in self.state.headers.items():
            if not any(c in name + value for c in "\r\n") and ":" not in name:
                lines.append(f"{name}: {value}")
        return ("\r\n".join(lines) + "\r\n\r\n").encode("latin-1", "replace") + self.body

    def run(self) -> None:
        try:
            self._send()
        except Exception:  # C002-11: swallowed
            pass
        finally:
            self._close()
            global _live_sends
            with _live_lock:
                _live_sends -= 1
            with contextlib.suppress(Exception):
                self.on_done()

    def _send(self) -> None:
        parts = urlsplit(self.url)
        host = parts.hostname
        if not host or parts.scheme not in ("http", "https"):
            return
        tls = parts.scheme == "https"
        port = parts.port or (443 if tls else 80)
        path = (parts.path or "/") + (f"?{parts.query}" if parts.query else "")
        if not self._live():
            return
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)  # may be slow
        sock = None
        for family, kind, proto, _, address in infos:
            if not self._live():  # resolving ended after the budget: do not connect
                return
            candidate = self._track(socket.socket(family, kind, proto))
            try:
                candidate.settimeout(self._left())
                candidate.connect(address)
                sock = candidate
                break
            except OSError:
                candidate.close()
        if sock is None or not self._live():
            return
        if tls:
            sock.settimeout(self._left())
            sock = self._track(
                self.state.ssl_context.wrap_socket(sock, server_hostname=host)  # the handshake
            )
            if not self._live():
                return
        sock.settimeout(self._left())
        sock.sendall(self._request_bytes(host if not parts.port else f"{host}:{port}", path))
        buffer = b""
        while b"\r\n" not in buffer:
            if not self._live():
                return
            sock.settimeout(self._left())
            chunk = sock.recv(1024)
            if not chunk:
                return
            buffer += chunk
        status = buffer.split(b"\r\n", 1)[0].split()
        self.accepted = len(status) >= 2 and status[1][:1] == b"2"

    def _close(self) -> None:
        with self._socks_lock:
            socks, self._socks = self._socks, []
        for s in socks:
            with contextlib.suppress(Exception):
                s.close()

    def abort(self) -> None:
        """The budget ended: close the sockets so nothing more is sent or waited for."""
        self.cancelled = True
        with self._socks_lock:
            socks = list(self._socks)
        for s in socks:
            with contextlib.suppress(OSError):
                s.shutdown(socket.SHUT_RDWR)
            with contextlib.suppress(Exception):
                s.close()


@dataclass
class _Flush:
    state: _State
    sends: list[_Send]
    deadline: float


def _begin_flush(state: _State, on_done=lambda: None) -> _Flush | None:
    """Take what is held, encode and filter it, start the sends; None if nothing is sent."""
    global _live_sends
    # C002-17: record the peak memory at each flush, then collect.
    peak = _peak_memory_bytes()
    if peak is not None:
        state.memory_gauge.set(peak)
    # C002-15: from before anything is taken until everything taken is filtered, the
    # addresses of requests that end meanwhile stay masked (see _Filter.release_visitor).
    state.filter.flush_started()
    try:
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
    finally:
        state.filter.flush_finished()
    if not payloads or state.endpoint is None:
        return None

    with _live_lock:
        if _live_sends + len(payloads) > MAX_LIVE_SENDS:
            state.count_failure()  # too many sends still in flight: this flush is dropped
            return None
        _live_sends += len(payloads)
    base = state.endpoint.rstrip("/")
    deadline = time.monotonic() + BUDGET_SECONDS  # C002-10: measured from when sending starts
    sends = [_Send(state, f"{base}/{path}", body, deadline, on_done) for path, body in payloads]
    started = []
    for send in sends:  # concurrently
        try:
            send.start()
            started.append(send)
        except Exception:
            with _live_lock:
                _live_sends -= 1
    return _Flush(state, started, deadline)


def _end_flush(flush_: _Flush) -> None:
    for send in flush_.sends:
        if send.is_alive():
            send.abort()  # not accepted within the budget: dropped
        if not send.accepted:
            flush_.state.count_failure()


def flush() -> None:
    """Send everything held, once: the three signals at the same time, one budget of 1 second.

    What the store has not accepted by then is dropped, never sent later. Never raises.
    """
    state = _state
    if state is None:
        return
    try:
        pending = _begin_flush(state)
        if pending is None:
            return
        for send in pending.sends:
            send.join(max(pending.deadline - time.monotonic(), 0.0))
        _end_flush(pending)
    except Exception:  # C002-11: no exception from exporting reaches the caller
        with contextlib.suppress(Exception):
            state.count_failure()


async def aflush() -> None:
    """``flush`` for async code. Waits on an event with the same deadline; uses no thread pool."""
    state = _state
    if state is None:
        return
    pending = None
    try:
        loop = asyncio.get_running_loop()
        done = asyncio.Event()
        outstanding = [0]

        def one_done() -> None:
            outstanding[0] -= 1
            if outstanding[0] <= 0:
                done.set()

        def on_done() -> None:  # called from a send thread
            with contextlib.suppress(RuntimeError):  # the loop is closed
                loop.call_soon_threadsafe(one_done)

        pending = _begin_flush(state, on_done)
        if pending is None:
            return
        outstanding[0] = len(pending.sends)
        with contextlib.suppress(TimeoutError):
            await asyncio.wait_for(done.wait(), max(pending.deadline - time.monotonic(), 0.0))
    except asyncio.CancelledError:
        raise
    except Exception:
        with contextlib.suppress(Exception):
            state.count_failure()
    finally:
        if pending is not None:
            with contextlib.suppress(Exception):
                _end_flush(pending)


def _encode(state: _State, message) -> bytes:
    state.filter.scrub(message)  # C002-14, C002-15: before anything leaves the process
    return message.SerializeToString()


def _debug_component_names() -> list[str]:
    """Class names of the readers and processors in use (for tests of C002-9)."""
    state = _require()
    return [type(state.reader).__name__, type(state.spans).__name__, type(state.logs).__name__]


def _debug_visitor_values() -> list[str]:
    return list(_require().filter.visitor)
