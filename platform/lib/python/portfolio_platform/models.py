"""Model access for the portfolio's services: contract C-009
(platform/contracts/c-009-model-access.md), design "A model call".

Typical use::

    from portfolio_platform import models

    try:
        answer = models.generate([{"role": "user", "content": "..."}])
    except models.LimitReached:      # our own limit; nothing was counted
        ...
    except models.NoCapacity:        # every provider refused, or no count store
        ...
    except models.ModelFault:        # anything else (InvalidCall is one)
        ...
    answer.text, answer.provider, answer.model, answer.label, answer.usage

What one call does (task T-12): check the arguments and the configuration
(``InvalidCall``, nothing sent); label the request by fixed rules, with no
model; on the first call of a process, check that the gateway token is this
environment's (C009-4); ``reserve`` the call's usage at the count store
Worker; send one request to the environment's gateway; ``settle`` the usage
and return the :class:`Answer`. A call refused by a provider or failed by a
fault is given back to the store after the exception is raised, on a
background thread, so giving back never delays the caller (C009-18). When the
store cannot be reached the gateway is not called: ``NoCapacity`` (R-056,
R-048).

Visitors (task T-13, C009-21 to C009-24, C009-31). A call a visitor caused is
made inside ``with models.question(address) as q:`` as ``q.generate(...)``;
the library makes the question's identifier, and in production sends it with
the address (an IPv6 address cut to its first 64 bits) in ``reserve``. A call
no visitor caused passes ``visitor_address=NOT_A_VISITOR``. In production a
call with neither is ``InvalidCall``; a visitor's address passed to
``generate()`` is ``InvalidCall`` in both environments. In development
neither the address nor the question is sent: the count store ignores them.
The address is never put in an exception message or a log line and is kept
only, cut, in the ``Question`` until it is dropped. ``address_from_headers``
reads it from the header the host sets (see ``_ADDRESS_HEADERS``): on Railway
``X-Real-Ip``, seen on 2026-12-04 (T-03); Vercel's is not known, so there it
finds none.

Embeddings, images and a named model (task T-14). ``embed(texts)`` always
asks ``bge-m3`` on Workers AI (``EMBEDDING_MODEL``, D-028) with no fallback,
no label and no visitor, and returns :class:`Embeddings`; its units are
reserved against the Workers AI share like any call (C009-8, C009-12). An
image is an ``image_url`` part of a message; the library marks the request
``image: true`` in ``reserve`` and in the gateway's metadata, the label route
sends it to a model that reads images (C009-6), and nothing is sent to a
model that cannot (an image the route cannot place is a fault). A request
with an image has no fallback (S-9, approved 2026-12-04): the fallback model
does not read images, so with the Workers AI share spent the store refuses it
(``LimitReached("daily")``), when the image model refuses for quota the call
is ``NoCapacity`` (only if the gateway passes that refusal on; see "The
gateway's call form"), and a store answer of tier ``fallback`` for it is a
fault with no gateway call (``_image_reservation``). An image
counts ``IMAGE_TOKEN_ESTIMATE`` tokens toward the request's estimate and its
address is not counted as characters. ``generate(model=...)`` goes straight to
the named model, with no label and no fallback, in development only and only
for a name on ``ALLOWED_MODELS`` (C009-7, R-054). A named model together with
an image is refused (the owner's answer to OQ-052 (a), C009-7).

LLM spans (task T-15, C009-27, C002-12, C002-13; R-010, R-051). Every call
opens one ``CLIENT`` span when the library is entered and ends it when the
call returns or raises, whatever the outcome, an ``InvalidCall`` included, as
a child of the current request's span through ``telemetry.get_tracer()``. The
span carries the attributes of C002-13 and no other. It never carries the text
of a message, a tool definition, an answer or an embedded input, in either
environment, never a visitor's address or its hash, never a key, and no
exception message or stack trace (an exception is recorded by its class name
only). Spans observe: they change no result, and when telemetry is not set up,
or fails, the call goes on as if no span existed.

Configuration (C009-2), read on every call from these variables and nothing
else: ``PLATFORM_ENVIRONMENT``, ``PLATFORM_GATEWAY_URL``,
``CLOUDFLARE_GATEWAY_TOKEN``, ``PLATFORM_COUNT_STORE_URL``,
``COUNT_STORE_SECRET``. Neither key is ever put in an exception message or a
log line, nor is any text of the request.
"""

from __future__ import annotations

import copy
import hashlib
import http.client
import ipaddress
import json
import math
import os
import ssl
import threading
import time
import uuid
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal
from urllib.parse import urlsplit

from opentelemetry import trace

from portfolio_platform import telemetry

__all__ = [
    "NOT_A_VISITOR",
    "Answer",
    "Embeddings",
    "InvalidCall",
    "LimitReached",
    "ModelAccessError",
    "ModelFault",
    "NoCapacity",
    "Question",
    "Usage",
    "address_from_headers",
    "embed",
    "generate",
    "question",
]

# The explicit value for a call no visitor caused (C009-21).
NOT_A_VISITOR = "NOT_A_VISITOR"

# ---------------------------------------------------------------------------
# Platform's configuration held by the library.
#
# C009-2 lets the library read only the five variables above, so what the
# design keeps in `config/models.yaml` and the library needs at run time is
# held here. T-16 introduces `config/models.yaml`; when it does, these values
# must be generated from it or checked against it. Changing any of them is a
# change of platform's configuration, not of C-009 (C009-10, "Versioning").

# Labels (design, "Labels"; C009-10). First match wins; tokens are estimated
# as characters divided by 4.
HARD_MIN_TOKENS = 6_000
HARD_MIN_TOOLS = 4
MEDIUM_MIN_TOKENS = 1_500
LABELS = ("simple", "medium", "hard")

# max_output_tokens (owner, OQ-049; C009-5).
DEFAULT_MAX_OUTPUT_TOKENS = 1_024
MAX_OUTPUT_TOKENS_CEILING = 4_096

# A named model (R-054, C009-7): the allowed list of platform's model
# configuration. `config/models.yaml` does not exist yet (T-16), which must
# generate this or check it; `platformctl validate` will check that every
# entry is served by a provider in use that does not train on prompts (R-045)
# and is on no blocked list. Empty until then, so that in development nothing
# can be named (fail closed); the fakes' helper sets synthetic names for its
# tests. An entry is written `workers-ai/<model>` or `openrouter/<model>`.
ALLOWED_MODELS: frozenset[str] = frozenset({"workers-ai/@cf/openai/gpt-oss-120b"})

# What an image adds to a request's token estimate. The design says tokens are
# characters divided by 4 and gives no rule for an image, whose address (often
# base64) would be counted as text and swamp the estimate; so an image part
# counts this many tokens and its address no characters. Not in the design or
# C-009: a starting value kept here until `config/models.yaml` (T-16), tuned
# like the label thresholds. The provider's own count settles the real use.
IMAGE_TOKEN_ESTIMATE = 1_000

# The one embedding model (D-028, R-024): Workers AI's id for bge-m3, written
# with its provider as it is sent. Never configurable, never replaced.
EMBEDDING_MODEL = "@cf/baai/bge-m3"

# Time budgets in seconds (owner, OQ-050; C009-26). The token check has no
# budget in C009-26 ("Not set"); 2 seconds is chosen here so that a first
# call that finds the store unreachable still raises NoCapacity within the 5
# seconds of R-020 (2 for the check, 2 for `reserve`).
RESERVE_SECONDS = 2.0
SETTLE_SECONDS = 2.0
GIVE_BACK_SECONDS = 2.0
GATEWAY_SECONDS = 60.0
KEY_CHECK_SECONDS = 2.0

# The gateway token's provider id per environment: the `provider_id` of the
# entries CLOUDFLARE_GATEWAY_TOKEN in the key record (platform/keys/record.yaml),
# which is the id Cloudflare's own token check returns for the key (seen in the
# `confirm` run of 2026-12-04: 32 lowercase hexadecimal characters; OQ-054 (b)).
# It is an identifier, not the key, and not secret. A test compares this with
# the record, so the two cannot drift apart. An environment with no entry has
# no known id, and a call there fails closed with ModelFault before anything is
# sent. The production id was read with the `confirm` workflow's
# production-token-id job on 2026-12-08, after the token was made at go-live
# (platform/docs/key-rotation.md).
GATEWAY_TOKEN_IDENTIFIERS = {
    "development": "d64d636d84520dc1b6ce36d646114a22",
    "production": "da4f800d3d64081fdaf700495784cfd3",
}

# Cloudflare's token-verify call, which returns a token's identifier (seen in
# the first `confirm` run, OQ-027). It is Cloudflare's account API, not a
# model address; the library calls nothing else on that host. Tests point it
# at the fake gateway.
TOKEN_VERIFY_URL = "https://api.cloudflare.com/client/v4/user/tokens/verify"

_ENVIRONMENTS = {"development": "dev", "production": "prod"}
_ROLES = ("system", "user", "assistant", "tool")
_PROVIDERS = ("workers-ai", "openrouter")
_MEASURES = {"workers-ai": "workers_ai.unit", "openrouter": "openrouter.request"}

# The LLM span's names and values (C002-12, C002-13). The route's name is what
# C002-13 shows for `gen_ai.request.model` of a labelled call; the library
# sends the gateway `ROUTE_MODEL`, which is another form of it (OQ-057).
SPAN_ROUTE_NAME = "portfolio-route"
SPAN_EMBEDDING_MODEL = "bge-m3"
_SPAN_PROVIDERS = {"workers-ai": "cloudflare.workers_ai", "openrouter": "openrouter"}


# ---------------------------------------------------------------------------
# What a caller gets back (C009-11) and the closed set of outcomes (C009-14).


@dataclass(frozen=True)
class Usage:
    input_tokens: int
    output_tokens: int
    allowance_amount: float | None
    allowance_measure: Literal["workers_ai.unit", "openrouter.request"]


@dataclass(frozen=True)
class Answer:
    text: str | None
    tool_calls: tuple[Mapping[str, Any], ...]
    finish_reason: str | None
    provider: Literal["workers-ai", "openrouter"]
    model: str
    label: Literal["simple", "medium", "hard"] | None
    fell_back: bool
    usage: Usage
    call_id: str
    gateway_log_id: str | None


@dataclass(frozen=True)
class Embeddings:
    """The answer to :func:`embed` (C009-12): one vector per text, in the
    order given, always from ``bge-m3`` on Workers AI.

    ``usage.input_tokens`` is the number the gateway reports when it reports
    one; the gateway reports 0 for an embedding, and then it holds the
    library's own estimate of the texts (their compact JSON, in characters,
    divided by 4, rounded up), which is also what the count store settles with.
    It is an estimate, not a measure."""

    vectors: tuple[tuple[float, ...], ...]
    provider: Literal["workers-ai"]
    model: str
    usage: Usage
    call_id: str
    gateway_log_id: str | None


class ModelAccessError(Exception):
    """Every failure of a call. ``call_id`` is ``None`` only for an
    ``InvalidCall`` raised before the call had an id. The message is for logs:
    it holds no text of the request, no address and no key value."""

    def __init__(self, message: str, *, call_id: str | None = None):
        super().__init__(message)
        self.call_id = call_id


class LimitReached(ModelAccessError):
    """One of our own limits refused the call before any model was called."""

    def __init__(
        self,
        message: str,
        *,
        limit: Literal["daily", "per_visitor", "per_question"],
        call_id: str | None = None,
    ):
        super().__init__(message, call_id=call_id)
        self.limit = limit


class NoCapacity(ModelAccessError):
    """Our limits allowed the call but every provider refused it for quota or
    capacity, or the count store could not be reached."""


class ModelFault(ModelAccessError):
    """Any other failure. ``status`` is the HTTP status of the failing step,
    when there was one."""

    def __init__(self, message: str, *, status: int | None = None, call_id: str | None = None):
        super().__init__(message, call_id=call_id)
        self.status = status


class InvalidCall(ModelFault):
    """A fault the caller caused, raised before anything is sent."""


# ---------------------------------------------------------------------------
# Configuration (C009-2).


@dataclass(frozen=True)
class _Config:
    environment: str
    gateway_url: str
    gateway_token: str = field(repr=False)
    store_url: str
    store_secret: str = field(repr=False)

    @property
    def store_env(self) -> str:
        return _ENVIRONMENTS[self.environment]


# Set only by the fakes' helper (portfolio_platform_fakes.model_access), which
# serves plain http on localhost: it lets a production configuration point at
# a loopback address over http, and at nothing else.
_PLAIN_HTTP_TO_LOOPBACK_FOR_FAKES = False


def _plain_http_ok(parts: Any) -> bool:
    return _PLAIN_HTTP_TO_LOOPBACK_FOR_FAKES and parts.hostname in ("127.0.0.1", "localhost", "::1")


def _environment_name() -> str | None:
    return os.environ.get("PLATFORM_ENVIRONMENT")


def _read_config() -> _Config:
    environment = _environment_name()
    if environment not in _ENVIRONMENTS:
        raise InvalidCall("PLATFORM_ENVIRONMENT must be development or production")
    values = {}
    for name in (
        "PLATFORM_GATEWAY_URL",
        "CLOUDFLARE_GATEWAY_TOKEN",
        "PLATFORM_COUNT_STORE_URL",
        "COUNT_STORE_SECRET",
    ):
        value = os.environ.get(name, "")
        if not value.strip():
            raise InvalidCall(f"{name} is not set")
        values[name] = value.strip()
    for name in ("PLATFORM_GATEWAY_URL", "PLATFORM_COUNT_STORE_URL"):
        parts = urlsplit(values[name])
        if parts.scheme not in ("http", "https") or not parts.hostname:
            raise InvalidCall(f"{name} must be an http or https address")
        if environment == "production" and parts.scheme != "https" and not _plain_http_ok(parts):
            raise InvalidCall(f"{name} must be an https address in production")
        if parts.query or parts.fragment:
            raise InvalidCall(f"{name} must hold no query or fragment")
    return _Config(
        environment,
        values["PLATFORM_GATEWAY_URL"].rstrip("/"),
        values["CLOUDFLARE_GATEWAY_TOKEN"],
        values["PLATFORM_COUNT_STORE_URL"].rstrip("/"),
        values["COUNT_STORE_SECRET"],
    )


# ---------------------------------------------------------------------------
# The LLM span (C009-27; C002-12, C002-13; R-010, R-051).


class _LlmSpan:
    """One LLM span for one call, used as a ``with`` block around everything
    the public function does. It records only the values C002-13 names, taken
    from the :class:`Answer` or :class:`Embeddings` returned, or from the class
    of the exception raised (and ``LimitReached.limit``): never the text of the
    request or answer, never an exception message, never a visitor's address.
    Nothing here raises into the call and nothing waits: the span is held in
    memory and sent with the request's flush (C002-9)."""

    def __init__(self, operation: Literal["chat", "embeddings"]):
        self._operation = operation
        self._label = "none"
        self._model = SPAN_ROUTE_NAME if operation == "chat" else SPAN_EMBEDDING_MODEL
        self._result: Answer | Embeddings | None = None
        self._span: Any = None
        try:
            self._span = telemetry.get_tracer().start_span(
                f"{operation} {self._model}", kind=trace.SpanKind.CLIENT
            )
        except Exception:  # noqa: BLE001 - not set up, or failing: no span, the call goes on
            self._span = None

    def __enter__(self) -> _LlmSpan:
        return self

    def label(self, label: str | None) -> None:
        self._label = label or "none"

    def requested_model(self, model: str) -> None:
        """A named model, only once it is on the allowed list."""
        self._model = model
        try:
            if self._span is not None:
                self._span.update_name(f"{self._operation} {model}")
        except Exception:  # noqa: BLE001
            pass

    def answered(self, result: Answer | Embeddings) -> None:
        self._result = result

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        span, self._span = self._span, None
        if span is None:
            return None
        try:
            attributes: dict[str, Any] = {
                "gen_ai.operation.name": self._operation,
                "portfolio.llm.label": self._label,
                "gen_ai.request.model": self._model,
            }
            failed_with: str | None = None
            if self._result is not None and exc is None:
                result = self._result
                fell_back = isinstance(result, Answer) and result.fell_back
                attributes.update(
                    {
                        "gen_ai.provider.name": _SPAN_PROVIDERS[result.provider],
                        "gen_ai.response.model": result.model,
                        "gen_ai.usage.input_tokens": result.usage.input_tokens,
                        "gen_ai.usage.output_tokens": result.usage.output_tokens,
                        "portfolio.llm.allowance.amount": float(result.usage.allowance_amount or 0),
                        "portfolio.llm.allowance.measure": result.usage.allowance_measure,
                        "portfolio.llm.outcome": "fell_back" if fell_back else "succeeded",
                    }
                )
            else:
                # Refused or failed: no provider answered (C002-13).
                attributes.update(
                    {
                        "gen_ai.provider.name": "none",
                        "gen_ai.usage.input_tokens": 0,
                        "gen_ai.usage.output_tokens": 0,
                        "portfolio.llm.allowance.amount": 0.0,
                        "portfolio.llm.allowance.measure": "none",
                    }
                )
                if isinstance(exc, LimitReached):
                    attributes["portfolio.llm.outcome"] = "refused"
                    attributes["portfolio.llm.refusal"] = f"limit_reached.{exc.limit}"
                elif isinstance(exc, NoCapacity):
                    attributes["portfolio.llm.outcome"] = "refused"
                    attributes["portfolio.llm.refusal"] = "no_capacity"
                else:
                    attributes["portfolio.llm.outcome"] = "failed"
                failed_with = type(exc).__name__ if exc is not None else "ModelFault"
                attributes["error.type"] = failed_with
            span.set_attributes(attributes)
            if failed_with is not None:
                # No description and no recorded exception: a message or a
                # stack trace could carry text (C002-16).
                span.set_status(trace.Status(trace.StatusCode.ERROR))
            span.end()
        except Exception:  # noqa: BLE001 - telemetry never fails a call
            pass
        return None


# ---------------------------------------------------------------------------
# The request and its label (C009-5, C009-10; R-016).


@dataclass(frozen=True)
class _Request:
    messages: list
    tools: list | None
    response_format: dict | None
    max_output_tokens: int
    images: int = 0  # how many image parts the messages hold (C009-6)


def _plain(value: Any, what: str) -> Any:
    """A JSON copy of the caller's value, so what is labelled is what is sent."""
    try:
        return json.loads(json.dumps(value, ensure_ascii=False, allow_nan=False))
    except (TypeError, ValueError):
        raise InvalidCall(f"{what} must be made of JSON values only") from None


def _is_sequence(value: Any) -> bool:
    return isinstance(value, Sequence) and not isinstance(value, str | bytes | bytearray)


def _check_request(
    messages: Any, tools: Any, response_format: Any, max_output_tokens: Any
) -> _Request:
    if not _is_sequence(messages) or not messages:
        raise InvalidCall("messages must be a non-empty sequence of messages")
    images = 0
    for i, message in enumerate(messages):
        if not isinstance(message, Mapping):
            raise InvalidCall(f"messages[{i}] must be a mapping")
        if message.get("role") not in _ROLES:
            raise InvalidCall(f"messages[{i}].role must be one of: {', '.join(_ROLES)}")
        content = message.get("content")
        if content is None:
            if message.get("role") != "assistant":
                raise InvalidCall(f"messages[{i}].content is missing")
        elif _is_sequence(content):
            for j, part in enumerate(content):
                kind = part.get("type") if isinstance(part, Mapping) else None
                if kind == "image_url":
                    image = part.get("image_url")
                    url = image.get("url") if isinstance(image, Mapping) else None
                    if not _image_address_ok(url):
                        raise InvalidCall(
                            f"messages[{i}].content[{j}] must hold an image_url with a "
                            "data:image base64 address or an https address"
                        )
                    images += 1
                    continue
                if kind != "text" or not isinstance(part.get("text"), str):
                    raise InvalidCall(f"messages[{i}].content[{j}] must be a text part")
        elif not isinstance(content, str):
            raise InvalidCall(f"messages[{i}].content must be a text or a list of parts")
    if tools is not None:
        if not _is_sequence(tools) or not all(isinstance(t, Mapping) for t in tools):
            raise InvalidCall("tools must be a sequence of mappings, or None")
    if response_format is not None and not isinstance(response_format, Mapping):
        raise InvalidCall("response_format must be a mapping, or None")
    if max_output_tokens is None:
        max_output_tokens = DEFAULT_MAX_OUTPUT_TOKENS
    elif isinstance(max_output_tokens, bool) or not isinstance(max_output_tokens, int):
        raise InvalidCall("max_output_tokens must be a whole number, or None")
    elif not 1 <= max_output_tokens <= MAX_OUTPUT_TOKENS_CEILING:
        raise InvalidCall(f"max_output_tokens must be from 1 to {MAX_OUTPUT_TOKENS_CEILING}")
    return _Request(
        _plain(list(messages), "messages"),
        _plain(list(tools), "tools") if tools else None,
        _plain(dict(response_format), "response_format") if response_format is not None else None,
        max_output_tokens,
        images,
    )


# Which forms of an image address are accepted is unconfirmed (OQ-027b, T-01;
# C009-6). Only the two that C009-6 names are let through, so that nothing
# else (a file path, plain http) is handed to a provider to fetch.
def _image_address_ok(url: Any) -> bool:
    if not isinstance(url, str) or not url:
        return False
    if url.startswith("data:image/"):
        head, comma, data = url.partition(",")
        return head.endswith(";base64") and bool(comma) and bool(data)
    if url.startswith("https://"):
        return bool(urlsplit(url).hostname)
    return False


def _without_images(messages: list) -> list:
    """The messages with each image part's address left out, so that what is
    counted as characters is the text of the request (see
    ``IMAGE_TOKEN_ESTIMATE``)."""
    out = []
    for message in messages:
        content = message.get("content")
        if isinstance(content, list):
            content = [
                {"type": "image_url"} if p.get("type") == "image_url" else p for p in content
            ]
            message = {**message, "content": content}
        out.append(message)
    return out


def _estimate_input_tokens(request: _Request) -> int:
    """Characters divided by 4, rounded up, plus ``IMAGE_TOKEN_ESTIMATE`` for
    each image. The characters are those of the request's input as JSON: the
    messages (an image's address left out), and the tools and the requested
    answer format when given."""
    chars = 0
    messages = _without_images(request.messages) if request.images else request.messages
    for part in (messages, request.tools, request.response_format):
        if part is not None:
            chars += len(
                json.dumps(part, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
            )
    return max(1, math.ceil(chars / 4)) + request.images * IMAGE_TOKEN_ESTIMATE


def _label(request: _Request) -> tuple[str, int]:
    """The request's label by the fixed rules, first match wins, and the
    token estimate it was made from. Calls nothing."""
    tokens = _estimate_input_tokens(request)
    tools = len(request.tools or ())
    if tokens >= HARD_MIN_TOKENS or tools >= HARD_MIN_TOOLS:
        return "hard", tokens
    if tools > 0 or request.response_format is not None or tokens >= MEDIUM_MIN_TOKENS:
        return "medium", tokens
    return "simple", tokens


# ---------------------------------------------------------------------------
# HTTP, with one total budget per request.


class _Unreachable(Exception):
    """No answer: a network error, or none within the budget."""


@dataclass
class _Response:
    status: int
    headers: dict[str, str]
    body: Any  # parsed JSON, or None when the body is not JSON


_ssl_context: ssl.SSLContext | None = None


def _context() -> ssl.SSLContext:
    global _ssl_context
    if _ssl_context is None:
        _ssl_context = ssl.create_default_context()
    return _ssl_context


def _http(method: str, url: str, headers: dict[str, str], body: Any, seconds: float) -> _Response:
    parts = urlsplit(url)
    started = time.monotonic()
    if parts.scheme == "https":
        conn: http.client.HTTPConnection = http.client.HTTPSConnection(
            parts.hostname, parts.port, timeout=seconds, context=_context()
        )
    else:
        conn = http.client.HTTPConnection(parts.hostname, parts.port, timeout=seconds)
    data = None
    if body is not None:
        data = json.dumps(body, ensure_ascii=False, separators=(",", ":")).encode()
        headers = {**headers, "Content-Type": "application/json"}
    try:
        conn.request(method, parts.path or "/", body=data, headers=headers)
        response = conn.getresponse()
        raw = response.read()
        status = response.status
        got = {k.lower(): v for k, v in response.getheaders()}
    except (OSError, http.client.HTTPException):
        raise _Unreachable() from None
    finally:
        conn.close()
    if time.monotonic() - started > seconds:
        raise _Unreachable()
    try:
        parsed = json.loads(raw) if raw else None
    except ValueError:
        parsed = None
    return _Response(status, got, parsed)


# ---------------------------------------------------------------------------
# The gateway token's identifier (C009-4; R-039), once per process.

_key_lock = threading.Lock()
_key_checked: dict[tuple[str, str], bool] = {}


def _check_gateway_key(config: _Config, call_id: str) -> None:
    expected = GATEWAY_TOKEN_IDENTIFIERS.get(config.environment)
    if not expected:
        # Fail closed: nothing is sent, not even the token check, so the token
        # never leaves for an environment whose id is not known.
        raise ModelFault(
            "no gateway token identifier is known for this environment", call_id=call_id
        )
    key = (config.environment, hashlib.sha256(config.gateway_token.encode()).hexdigest())
    with _key_lock:
        known = _key_checked.get(key)
    if known is False:
        raise ModelFault("the gateway token is not this environment's", call_id=call_id)
    if known is True:
        return
    try:
        response = _http(
            "GET",
            TOKEN_VERIFY_URL,
            {"Authorization": f"Bearer {config.gateway_token}"},
            None,
            KEY_CHECK_SECONDS,
        )
    except _Unreachable:
        raise ModelFault("the gateway token could not be checked", call_id=call_id) from None
    if response.status != 200:
        raise ModelFault(
            "the gateway token was refused by the token check",
            status=response.status,
            call_id=call_id,
        )
    result = response.body.get("result") if isinstance(response.body, dict) else None
    identifier = result.get("id") if isinstance(result, dict) else None
    if not isinstance(identifier, str) or not identifier:
        raise ModelFault("the token check gave no identifier", call_id=call_id)
    if identifier != expected:
        # Remembered: a token of the other environment fails every call.
        with _key_lock:
            _key_checked[key] = False
        raise ModelFault("the gateway token is not this environment's", call_id=call_id)
    if result.get("status") != "active":
        raise ModelFault("the gateway token is not active", call_id=call_id)
    with _key_lock:
        _key_checked[key] = True


# ---------------------------------------------------------------------------
# The count store Worker (design, "The count store Worker").


def _store(config: _Config, call: str, body: dict, seconds: float) -> _Response:
    return _http(
        "POST",
        f"{config.store_url}/v1/{call}",
        {"Authorization": f"Bearer {config.store_secret}"},
        body,
        seconds,
    )


_give_backs: list[threading.Thread] = []
_give_backs_lock = threading.Lock()


class _Pending:
    """The give-backs of one question that may still be on their way. The
    question's next ``reserve`` waits for them (design, "Per-visitor limit":
    the one retry C009-19 allows is never refused because of the call it
    retries)."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._threads: list[threading.Thread] = []

    def add(self, thread: threading.Thread) -> None:
        with self._lock:
            self._threads[:] = [t for t in self._threads if t.is_alive()]
            self._threads.append(thread)

    def wait(self) -> None:
        deadline = time.monotonic() + GIVE_BACK_SECONDS + 1.0
        with self._lock:
            threads = list(self._threads)
        for thread in threads:
            thread.join(max(0.0, deadline - time.monotonic()))


@dataclass(frozen=True)
class _Who:
    """What a call sends about the visitor, decided before anything is sent.
    ``visitor`` is the cut address or NOT_A_VISITOR, and ``question`` the
    question's identifier; both are None in development, where the store
    ignores them. ``pending`` belongs to the question the call is made in."""

    visitor: str | None = field(default=None, repr=False)
    question: str | None = field(default=None, repr=False)
    pending: _Pending | None = None


_NO_ONE = _Who()


def _give_back(
    config: _Config, call_id: str, outcome: str, pending: _Pending | None = None
) -> None:
    """``settle`` for a call not answered, on a thread of its own, so the
    caller is not kept waiting. If it fails the counts stand (over-counted,
    never lost)."""

    def run() -> None:
        try:
            _store(config, "settle", {"id": call_id, "outcome": outcome}, GIVE_BACK_SECONDS)
        except Exception:  # noqa: BLE001 - nothing may escape a give-back
            pass

    thread = threading.Thread(target=run, name="portfolio-models-give-back", daemon=True)
    with _give_backs_lock:
        _give_backs[:] = [t for t in _give_backs if t.is_alive()]
        _give_backs.append(thread)
    if pending is not None:
        pending.add(thread)
    thread.start()


def _wait_for_give_backs(timeout: float = 5.0) -> None:
    """For tests: wait until every give-back started so far has ended."""
    deadline = time.monotonic() + timeout
    with _give_backs_lock:
        threads = list(_give_backs)
    for thread in threads:
        thread.join(max(0.0, deadline - time.monotonic()))


@dataclass(frozen=True)
class _Reservation:
    tier: Literal["primary", "fallback"]
    fallback_allowed: bool
    quota_codes: frozenset[str]


_REFUSALS = {"daily": "daily", "visitor": "per_visitor", "question": "per_question"}


def _reserve(
    config: _Config,
    call_id: str,
    target: dict[str, Any],
    tokens_in: int,
    tokens_out: int,
    who: _Who = _NO_ONE,
):
    """``target`` holds what says what is reserved: ``kind``, ``image`` and
    ``label`` (a labelled call), ``model`` (a named model) or nothing more
    (an embedding)."""
    body = {
        "id": call_id,
        **target,
        "tokens_in_estimate": tokens_in,
        "tokens_out_max": tokens_out,
    }
    if who.visitor is not None:
        body["visitor"] = who.visitor
    if who.question is not None:
        body["question"] = who.question
    if who.pending is not None:
        who.pending.wait()
    pending = who.pending
    try:
        response = _store(config, "reserve", body, RESERVE_SECONDS)
    except _Unreachable:
        # The reservation may have been written before the time ran out.
        _give_back(config, call_id, "not_sent", pending)
        raise NoCapacity("the count store could not be reached", call_id=call_id) from None
    if response.status >= 500:
        _give_back(config, call_id, "not_sent", pending)
        raise NoCapacity(
            "the count store could not be reached (it answered an error)", call_id=call_id
        )
    answer = response.body if isinstance(response.body, dict) else {}
    if "env" in answer and answer["env"] != config.store_env:
        # Every answer of the Worker names its environment (C009-4).
        if response.status == 200:
            _give_back(config, call_id, "not_sent", pending)
        raise ModelFault(
            "the count store did not answer for this environment",
            status=response.status,
            call_id=call_id,
        )
    if response.status != 200:
        # 400 and 401 write nothing (design, "The count store Worker").
        raise ModelFault(
            "the count store refused the reserve call", status=response.status, call_id=call_id
        )
    if answer.get("env") != config.store_env:
        _give_back(config, call_id, "not_sent", pending)
        raise ModelFault(
            "the count store's answer named no environment", status=200, call_id=call_id
        )
    refused = answer.get("refused")
    if refused in _REFUSALS:
        limit = _REFUSALS[refused]
        raise LimitReached(f"limit reached: {limit}", limit=limit, call_id=call_id)
    tier = answer.get("tier")
    fallback_allowed = answer.get("fallback_allowed")
    codes = answer.get("quota_codes")
    if (
        refused is not None
        or tier not in ("primary", "fallback")
        or not isinstance(fallback_allowed, bool)
        or (tier == "fallback" and fallback_allowed)
        or not isinstance(codes, list)
        or not all(isinstance(c, str | int) and not isinstance(c, bool) for c in codes)
    ):
        _give_back(config, call_id, "not_sent", pending)
        raise ModelFault(
            "the count store's answer was not understood", status=response.status, call_id=call_id
        )
    return _Reservation(tier, fallback_allowed, frozenset(str(c) for c in codes))


def _settle_answered(
    config: _Config, call_id: str, provider: str, model: str, tokens_in: int, tokens_out: int
) -> float | None:
    """Turns the reservation into what was used. Returns the allowance used,
    or None when it could not be learnt; the reservation then stands
    (over-counted, never lost; C009-26)."""
    body = {
        "id": call_id,
        "outcome": "answered",
        "provider": provider,
        "model": model,
        "tokens_in": tokens_in,
        "tokens_out": tokens_out,
    }
    try:
        response = _store(config, "settle", body, SETTLE_SECONDS)
    except _Unreachable:
        return None
    answer = response.body if isinstance(response.body, dict) else {}
    if response.status == 200 and answer.get("env") != config.store_env:
        raise ModelFault(
            "the count store did not answer for this environment",
            status=response.status,
            call_id=call_id,
        )
    units = answer.get("units_used")
    if (
        response.status != 200
        or answer.get("known") is not True
        or isinstance(units, bool)
        or not isinstance(units, int | float)
    ):
        return None
    return 1.0 if provider == "openrouter" else float(units)


# ---------------------------------------------------------------------------
# The gateway's call form.
#
#
# SEEN on the real gateway `portfolio-dev` (the `confirm` runs of 2026-12-03
# and 2026-12-04; OQ-027 and OQ-045):
#
# - the compat address, with the gateway token in `cf-aig-authorization`
#   (COMPAT_PATH), and HTTP 410 for a retired model;
# - a dynamic route written where the model goes, `dynamic/<route>`
#   (ROUTE_MODEL), and answered on the free plan;
# - the metadata header `cf-aig-metadata` accepted on a request
#   (METADATA_HEADER); that a route branches on it is NOT seen, see below;
# - embeddings at `/compat/embeddings` (EMBEDDINGS_PATH), the model written
#   `workers-ai/@cf/baai/bge-m3`, `input` a list; the answer holds one vector
#   per text, `model` `@cf/baai/bge-m3` and `usage.prompt_tokens` 0 (the REST
#   form has `usage` null), so the gateway does not say what an embedding
#   used (_read_embeddings, _call_embed);
# - a routed answer carries `cf-aig-provider` (`workers-ai`) and
#   `cf-aig-model` (`@cf/ibm-granite/granite-4.0-h-micro`); a call that names
#   a model directly carries neither; `cf-aig-step` was `0` on every answer and
#   says nothing (_who_answered). Workers AI answers a model name `@cf/...`
#   with no provider prefix; OpenRouter answers `particle-ai/particle-1`, with
#   a body field `provider` naming OpenRouter's upstream, which is not read;
# - the model ids of the map (D-043) and the fallback, each returning tool
#   calls (`finish_reason` `tool_calls`, arguments a JSON string) and a
#   JSON-schema answer;
# - `max_tokens` is honoured, and the reasoning models count their reasoning
#   against it (an answer can stop with `finish_reason` `length` and no text);
# - an error for a model that does not exist is HTTP 400 with `internalCode`
#   5007 in a body of the shape `name`, `internalCode`, `httpCode`, `message`,
#   `description`, `requestId` (_error_codes).
# - (2026-12-04) a route that ends without an answer returns HTTP 500 with
#   `internalCode` 2028, "Route terminated without valid response". That end
#   is reached when a model node fails for ANY reason (refused, failed, timed
#   out) and its fallback output leads to the end: for a request with an
#   image whenever the image model fails (it has no fallback, S-9),
#   and for a text request whose fallback was not allowed. 2028 alone does not
#   say whether the model refused for quota or failed, so it is read as a
#   fault, never as NoCapacity (design, "The two refusals and faults": every
#   error that is not a 429 or a quota code is a fault). The model's own
#   error, for example 429 or code 3036, may come back instead; then it is
#   NoCapacity. Which of the two the gateway answers when the image model
#   refuses for quota is NOT known: until a real refusal is seen, an image
#   request refused for quota may be reported as a fault (OQ-058 (g)).
# - (2026-12-04) the free fallback `recursive/flint-v1.1:free` answers an
#   image with HTTP 404, "No endpoints found that support image input": it
#   does not read images, so the route never sends it one.
#
# STILL UNCONFIRMED, kept to this section so that what is found changes only
# here (T-16 applies the generated route and settles most of them):
#
# - that the route branches on OUR metadata (label, tier, fallback flag, image
#   flag): the hand-made route sent every label to one model;
# - a condition on a model node's fallback output;
# - a quota refusal's shape and how fast it comes back (_error_codes reads the
#   codes of the shapes seen, so a quota refusal in a new shape may be
#   reported as a fault);
# - an image answer from the image model (Workers AI refused the 1x1 test
#   image; only the earlier fallback, `particle-ai/particle-1`, which is no
#   longer configured, has answered one), and that an
#   `image_url` part passes through at all as a `data:` or `https` address
#   (_image_address_ok);
# - a named OpenRouter model addressed as `openrouter/<model>` with the stored
#   key (seen for Workers AI, OQ-045).
#
# ROUTE_MODEL is the label route's name; T-16 generates the route and must
# give it this name (the route that exists by hand is `by-label`).

COMPAT_PATH = "/compat/chat/completions"
# R-017 as amended by S-12 (owner, 2026-12-07; OQ-078; C009-5): a labelled
# call asks the model not to reason, so that `max_output_tokens` holds the
# answer. Workers AI's switch for gemma-4-26b-a4b-it, whose default is to
# reason; seen harmless on granite, gpt-oss-120b and the OpenRouter fallback,
# directly and through the route (`confirm` runs 47769283061, 47770844088).
# Never OpenRouter's `reasoning` object: the fallback refuses any attempt to
# turn its reasoning off with HTTP 400, and the route sends it this same body.
# A named-model call (R-054) is sent as the caller asked.
REASONING_OFF = {"chat_template_kwargs": {"enable_thinking": False}}
# R-017 as amended by S-13 (owner, 2026-12-07; OQ-079; C009-5): a labelled
# call is sent at temperature 0, so the same question gets the same answer as
# far as the model allows. Seen in `confirm` run 47786293268: granite, gemma
# (directly and through the route) and the fallback gave the same answer three
# times in three; gpt-oss-120b, the hard model, still varied. No seed: it
# added nothing beyond 0. A named-model call is sent as the caller asked.
LABELLED_TEMPERATURE = 0
EMBEDDINGS_PATH = "/compat/embeddings"
ROUTE_MODEL = "dynamic/portfolio"
METADATA_HEADER = "cf-aig-metadata"


def _gateway_request(
    config: _Config,
    request: _Request,
    label: str | None,
    reservation: _Reservation,
    named: str | None = None,
) -> _Response:
    body: dict[str, Any] = {
        "model": named or ROUTE_MODEL,
        "messages": request.messages,
        "max_tokens": request.max_output_tokens,
    }
    if request.tools:
        body["tools"] = request.tools
    if request.response_format is not None:
        body["response_format"] = request.response_format
    if named is None:
        body.update(copy.deepcopy(REASONING_OFF))
        body["temperature"] = LABELLED_TEMPERATURE
    headers = {"cf-aig-authorization": f"Bearer {config.gateway_token}"}
    if named is None:
        metadata = {
            "label": label,
            "tier": reservation.tier,
            "fallback_allowed": reservation.fallback_allowed,
            "image": request.images > 0,
        }
        headers[METADATA_HEADER] = json.dumps(metadata, separators=(",", ":"))
    return _http("POST", config.gateway_url + COMPAT_PATH, headers, body, GATEWAY_SECONDS)


def _embed_request(config: _Config, texts: list[str]) -> _Response:
    body = {"model": f"workers-ai/{EMBEDDING_MODEL}", "input": texts}
    headers = {"cf-aig-authorization": f"Bearer {config.gateway_token}"}
    return _http("POST", config.gateway_url + EMBEDDINGS_PATH, headers, body, GATEWAY_SECONDS)


def _who_answered(reported_model: str, provider_header: str | None) -> str | None:
    """The provider that answered, or None when it cannot be told.

    First source: the header ``cf-aig-provider`` of a routed answer, when it
    holds one of the two known providers (seen: ``workers-ai``). Second: a
    provider prefix in the model name the body reports. Nothing else says it:
    ``cf-aig-step`` was ``0`` on every answer and is not read, and the body's
    own ``provider`` field (OpenRouter's upstream, for example ``Particle AI``)
    is not ours and is not read."""
    named = (provider_header or "").strip().lower()
    if named in _PROVIDERS:
        return named
    for provider in _PROVIDERS:
        if reported_model.startswith(provider + "/"):
            return provider
    return None


def _error_codes(body: Any) -> set[str]:
    """The error codes in a gateway error body, in the shapes seen from
    Cloudflare: ``{"errors": [{"code": ...}]}``, ``{"error": {"code": ...}}``
    (also a list there) and the AI error ``{"name": "AiError", "internalCode":
    5007, "httpCode": 400, ...}``, whose code is ``internalCode`` (seen for a
    model that does not exist; a quota refusal in this shape is not yet seen)."""
    found: set[str] = set()
    if not isinstance(body, dict):
        return found
    internal = body.get("internalCode")
    if isinstance(internal, str | int) and not isinstance(internal, bool):
        found.add(str(internal))
    entries: list = []
    for key in ("errors", "error"):
        value = body.get(key)
        if isinstance(value, list):
            entries += value
        elif isinstance(value, dict):
            entries.append(value)
    for entry in entries:
        code = entry.get("code") if isinstance(entry, dict) else None
        if isinstance(code, str | int) and not isinstance(code, bool):
            found.add(str(code))
    return found


@dataclass(frozen=True)
class _Reply:
    text: str | None
    tool_calls: tuple[dict, ...]
    finish_reason: str | None
    model: str
    tokens_in: int
    tokens_out: int


def _read_reply(body: Any) -> _Reply | None:
    """The parts of a chat completion the answer needs, or None if the body
    is not one."""
    try:
        choice = body["choices"][0]
        message = choice["message"]
        text = message.get("content")
        calls = message.get("tool_calls") or []
        finish = choice.get("finish_reason")
        model = body["model"]
        usage = body["usage"]
        tokens_in = usage["prompt_tokens"]
        tokens_out = usage["completion_tokens"]
    except (KeyError, IndexError, TypeError, AttributeError):
        return None
    whole = (tokens_in, tokens_out)
    if (
        not (text is None or isinstance(text, str))
        or not isinstance(calls, list)
        or not all(isinstance(c, dict) for c in calls)
        or not (finish is None or isinstance(finish, str))
        or not isinstance(model, str)
        or not model
        or any(isinstance(n, bool) or not isinstance(n, int) or n < 0 for n in whole)
    ):
        return None
    return _Reply(text, tuple(calls), finish, model, tokens_in, tokens_out)


# ---------------------------------------------------------------------------
# One call.


def _cut_address(address: Any) -> str | None:
    """The address as the library sends it, or None when it is not an IPv4 or
    IPv6 address in text form (C009-22). An IPv6 address is cut to its first
    64 bits and written as that block's first address; an IPv4-mapped IPv6
    address is the IPv4 address it carries (cutting it would put every IPv4
    visitor of a dual-stack host in one block). Nothing about the value goes
    into an error."""
    if not isinstance(address, str) or not address:
        return None
    try:
        ip = ipaddress.ip_address(address)
    except ValueError:
        return None
    if isinstance(ip, ipaddress.IPv4Address):
        return str(ip)
    if ip.ipv4_mapped is not None:
        return str(ip.ipv4_mapped)
    return str(ipaddress.IPv6Address(int(ip) >> 64 << 64))


def generate(
    messages: Sequence[Mapping[str, Any]],
    tools: Sequence[Mapping[str, Any]] | None = None,
    response_format: Mapping[str, Any] | None = None,
    visitor_address: str | None = None,
    model: str | None = None,
    *,
    max_output_tokens: int | None = None,
) -> Answer:
    """One text call (C009-5). Returns an :class:`Answer` or raises one of
    :class:`LimitReached`, :class:`NoCapacity`, :class:`ModelFault` (of which
    :class:`InvalidCall` is one).

    ``visitor_address`` is ``NOT_A_VISITOR`` or ``None`` only (C009-21): a
    visitor's calls are made through :func:`question`."""
    with _LlmSpan("chat") as span:
        config = _read_config()
        request = _check_request(messages, tools, response_format, max_output_tokens)
        named = _check_named_model(config, model, request) if model is not None else None
        if named is not None:
            span.requested_model(named)
        if visitor_address is not None and visitor_address != NOT_A_VISITOR:
            # Also a value of the wrong type; the value is never quoted (R-053).
            raise InvalidCall(
                "generate() takes NOT_A_VISITOR or None; a visitor's calls are made "
                "in a question: models.question(address)"
            )
        if config.environment == "production":
            if visitor_address is None:
                # C009-21: a forgotten address must not skip the limit.
                raise InvalidCall("a production call needs a question or NOT_A_VISITOR")
            who = _Who(visitor=NOT_A_VISITOR)
        else:
            who = _NO_ONE  # development: nothing about a visitor is sent
        answer = _generate(config, request, who, named, span)
        span.answered(answer)
        return answer


def _check_named_model(config: _Config, model: Any, request: _Request) -> str:
    """The named model, or ``InvalidCall`` with nothing sent (C009-7, R-054):
    never in production, only a name on ``ALLOWED_MODELS``, and never
    together with an image (the owner, OQ-052 (a), 2026-12-07)."""
    if config.environment == "production":
        raise InvalidCall("a named model is refused in production")
    if not isinstance(model, str) or model not in ALLOWED_MODELS:
        raise InvalidCall("the named model is not on the allowed list")
    if request.images:
        raise InvalidCall("a named model with an image is refused (C009-7)")
    return model


def _generate(
    config: _Config,
    request: _Request,
    who: _Who,
    named: str | None = None,
    span: _LlmSpan | None = None,
) -> Answer:
    call_id = str(uuid.uuid4())
    if named is None:
        label: str | None
        label, tokens_in = _label(request)
        if label not in LABELS:  # the rules can give nothing else; refuse before any call
            raise ModelFault("the request has no known label", call_id=call_id)
    else:
        label, tokens_in = None, _estimate_input_tokens(request)  # no label (R-054)
    if span is not None:
        span.label(label)
    try:
        return _call(config, request, label, tokens_in, call_id, who, named)
    except ModelAccessError:
        raise
    except Exception:  # noqa: BLE001 - C009-14: no other exception leaves the library
        raise ModelFault("the call failed unexpectedly", call_id=call_id) from None


# ---------------------------------------------------------------------------
# A question (C009-31; S-8).


class Question:
    """One incoming request of a visitor, with every text call made while
    handling it. Use it as ``with models.question(address) as q:`` and call
    ``q.generate(...)`` inside the block. Opening it sends nothing and counts
    nothing. It holds the question's random identifier, which nothing sets or
    reads, and the visitor's address cut as it is sent, which nothing reads;
    neither is in its ``repr``."""

    __slots__ = ("_id", "_visitor", "_state", "_pending")

    def __init__(self, visitor_address: str):
        if visitor_address == NOT_A_VISITOR:
            visitor: str | None = NOT_A_VISITOR
        else:
            visitor = _cut_address(visitor_address)
            if visitor is None and _environment_name() == "production":
                raise InvalidCall(
                    "question() needs the visitor's IPv4 or IPv6 address in production"
                )
        self._id = str(uuid.uuid4())
        self._visitor = visitor
        self._state = "new"  # new, open, closed: a question is used once
        self._pending = _Pending()

    def __repr__(self) -> str:
        return f"<Question {self._state}>"

    def __enter__(self) -> Question:
        if self._state != "new":
            raise InvalidCall("a question is opened once, for one incoming request")
        self._state = "open"
        return self

    def __exit__(self, *exc_info: object) -> None:
        self._state = "closed"

    def generate(
        self,
        messages: Sequence[Mapping[str, Any]],
        tools: Sequence[Mapping[str, Any]] | None = None,
        response_format: Mapping[str, Any] | None = None,
        *,
        max_output_tokens: int | None = None,
    ) -> Answer:
        """As :func:`generate` for a call the question's visitor caused
        (C009-31). Outside the ``with`` block it raises ``InvalidCall``."""
        with _LlmSpan("chat") as span:
            if self._state != "open":
                raise InvalidCall("q.generate() is called inside the question's with block")
            config = _read_config()
            request = _check_request(messages, tools, response_format, max_output_tokens)
            if config.environment != "production":
                who = _Who(pending=self._pending)
            elif self._visitor is None:
                # Opened while the environment was not production, with no address.
                raise InvalidCall("a production question needs the visitor's address")
            elif self._visitor == NOT_A_VISITOR:
                who = _Who(visitor=NOT_A_VISITOR, pending=self._pending)  # no cap of 6
            else:
                who = _Who(visitor=self._visitor, question=self._id, pending=self._pending)
            answer = _generate(config, request, who, None, span)
            span.answered(answer)
            return answer


def question(visitor_address: str) -> Question:
    """Opens a question for one incoming request of a visitor (C009-31).
    In production an address that is not IPv4 or IPv6 in text form (and is not
    ``NOT_A_VISITOR``) raises ``InvalidCall`` here and nothing is sent."""
    return Question(visitor_address)


# The one request header per host that the host itself sets with the visitor's
# address and a visitor cannot send (C009-22).
#
# Railway: X-Real-Ip. Seen on 2026-12-04 with a header-echoing service on
# Railway (T-03; platform/OPEN_QUESTIONS.md, OQ-063): Railway's edge sets it
# to the caller's address and replaces one the caller sends. Not seen: a
# caller on IPv6. Only true for a service reached through Railway's own
# public address; behind another proxy the header holds that proxy's address.
#
# Vercel: not known (no project deploys there yet), so the name is not set,
# the helper finds no address, and in production nothing can be asked on a
# visitor's behalf there (fail closed).
#
# Never X-Forwarded-For, Forwarded, True-Client-Ip, Cf-Connecting-Ip or any
# other header: Railway passes on the ones a caller sends unchanged.
_ADDRESS_HEADERS: dict[str, str | None] = {"railway": "X-Real-Ip", "vercel": None}


def address_from_headers(
    headers: Mapping[str, str], host: Literal["railway", "vercel"]
) -> str | None:
    """The visitor's address from the header the host sets, exactly as the host
    gave it, or ``None`` when the header is absent (C009-22). Header names are
    compared without regard to case."""
    if host not in _ADDRESS_HEADERS:
        raise InvalidCall("host must be railway or vercel")
    name = _ADDRESS_HEADERS[host]
    if name is None or not isinstance(headers, Mapping):
        return None
    for key, value in headers.items():
        if isinstance(key, str) and key.lower() == name.lower():
            return value if isinstance(value, str) and value else None
    return None


def _send(
    send: Callable[[], _Response],
    config: _Config,
    call_id: str,
    reservation: _Reservation,
    pending: _Pending | None,
) -> _Response:
    """One gateway request for a reserved call. A reply other than an answer
    ends the call here: a quota refusal is ``NoCapacity``, anything else a
    fault, and the reservation is given back for both."""
    try:
        response = send()
    except _Unreachable:
        _give_back(config, call_id, "failed", pending)
        raise ModelFault(
            "the gateway could not be reached or did not answer in time", call_id=call_id
        ) from None
    except Exception:
        _give_back(config, call_id, "failed", pending)
        raise

    if response.status != 200:
        codes = _error_codes(response.body)
        if response.status == 429 or codes & reservation.quota_codes:
            _give_back(config, call_id, "refused", pending)
            raise NoCapacity("every provider refused the call for quota", call_id=call_id)
        _give_back(config, call_id, "failed", pending)
        raise ModelFault("the gateway answered an error", status=response.status, call_id=call_id)
    return response


def _image_reservation(
    config: _Config, call_id: str, reservation: _Reservation, pending: _Pending | None
) -> _Reservation:
    """A request with an image has no fallback (R-055, R-019; S-9, approved
    2026-12-04): the fallback model does not read images. The count store
    never answers tier ``fallback`` for one; if it ever does (a store that
    predates S-9, say), the gateway is not called, the reservation is given
    back and the call is a fault, so an image never reaches a model that
    cannot read it. ``fallback_allowed`` is sent as false whatever the store
    said; the route never reads it on the image path, and the OpenRouter
    request a store may have held is given back by ``settle``."""
    if reservation.tier != "primary":
        _give_back(config, call_id, "not_sent", pending)
        raise ModelFault(
            "the count store answered the fallback tier for a request with an image, "
            "which has no fallback",
            call_id=call_id,
        )
    if reservation.fallback_allowed:
        return _Reservation("primary", False, reservation.quota_codes)
    return reservation


def _call(
    config: _Config,
    request: _Request,
    label: str | None,
    tokens_in: int,
    call_id: str,
    who: _Who,
    named: str | None = None,
) -> Answer:
    _check_gateway_key(config, call_id)
    image = request.images > 0
    target: dict[str, Any]
    if named is None:
        target = {"kind": "generate", "label": label, "image": image}
    else:
        target = {"kind": "generate", "model": named, "image": image}
    reservation = _reserve(config, call_id, target, tokens_in, request.max_output_tokens, who)
    if image and named is None:
        reservation = _image_reservation(config, call_id, reservation, who.pending)

    response = _send(
        lambda: _gateway_request(config, request, label, reservation, named),
        config,
        call_id,
        reservation,
        who.pending,
    )

    # From here a model has answered: the reservation is never given back.
    # If the answer cannot be used it stands, over-counted (C009-18).
    reply = _read_reply(response.body)
    if reply is None:
        raise ModelFault("the gateway's answer was not understood", status=200, call_id=call_id)
    if named is not None:
        # A named model has no fallback: the provider is the name's, and the
        # store's rate is the name's (it reserved at it), whatever name the
        # provider reports for itself.
        provider = named.split("/", 1)[0]
        counted_model = named
    else:
        found = _who_answered(reply.model, response.headers.get("cf-aig-provider"))
        if found is None:
            raise ModelFault(
                "the gateway's answer did not say which provider answered",
                status=200,
                call_id=call_id,
            )
        provider = found
        counted_model = (
            reply.model if reply.model.startswith(provider + "/") else f"{provider}/{reply.model}"
        )
    amount = _settle_answered(
        config, call_id, provider, counted_model, reply.tokens_in, reply.tokens_out
    )
    return Answer(
        text=reply.text,
        tool_calls=reply.tool_calls,
        finish_reason=reply.finish_reason,
        provider=provider,  # type: ignore[arg-type]
        model=reply.model,
        label=label,  # type: ignore[arg-type]
        fell_back=named is None and provider == "openrouter",
        usage=Usage(reply.tokens_in, reply.tokens_out, amount, _MEASURES[provider]),  # type: ignore[arg-type]
        call_id=call_id,
        gateway_log_id=response.headers.get("cf-aig-log-id") or None,
    )


# ---------------------------------------------------------------------------
# Embeddings (C009-8, C009-12; R-024).


def _check_texts(texts: Any) -> list[str]:
    if not _is_sequence(texts) or not texts:
        raise InvalidCall("texts must be a non-empty sequence of texts")
    for i, text in enumerate(texts):
        if not isinstance(text, str) or not text:
            raise InvalidCall(f"texts[{i}] must be a non-empty text")
    return list(texts)


def embed(texts: Sequence[str]) -> Embeddings:
    """The embeddings of one or more texts (C009-8): always ``bge-m3`` on
    Workers AI, with no fallback model, no label and no visitor, in either
    environment. Never counted for the per-visitor limit; its units count
    against the environment's Workers AI share. Returns :class:`Embeddings`
    or raises one of the exceptions of :func:`generate`."""
    with _LlmSpan("embeddings") as span:
        config = _read_config()
        inputs = _check_texts(texts)
        call_id = str(uuid.uuid4())
        try:
            result = _call_embed(config, inputs, call_id)
        except ModelAccessError:
            raise
        except Exception:  # noqa: BLE001 - C009-14: no other exception leaves the library
            raise ModelFault("the call failed unexpectedly", call_id=call_id) from None
        span.answered(result)
        return result


def _read_embeddings(body: Any, count: int) -> tuple[list[list[float]], str | None, int] | None:
    """The vectors (in the order of the texts), the model the answer names (or
    None) and the tokens in the answer reports (0 when it reports none), or
    None if the body is not an embeddings answer for ``count`` texts.

    The real gateway reports ``usage.prompt_tokens`` as 0 for an embedding
    and the REST form has ``usage`` null, so a missing or null ``usage`` (or
    ``prompt_tokens``) is read as 0; the caller then uses its own estimate."""
    try:
        data = body["data"]
        usage = body.get("usage")
        model = body.get("model")
    except (KeyError, TypeError, AttributeError):
        return None
    if usage is None:
        tokens_in: Any = 0
    elif isinstance(usage, dict):
        tokens_in = usage.get("prompt_tokens")
        if tokens_in is None:
            tokens_in = 0
    else:
        return None
    if (
        not isinstance(data, list)
        or len(data) != count
        or isinstance(tokens_in, bool)
        or not isinstance(tokens_in, int)
        or tokens_in < 0
        or not (model is None or (isinstance(model, str) and model))
    ):
        return None
    ordered: list[list[float] | None] = [None] * count
    for position, item in enumerate(data):
        vector = item.get("embedding") if isinstance(item, dict) else None
        index = item.get("index", position) if isinstance(item, dict) else None
        if (
            isinstance(index, bool)
            or not isinstance(index, int)
            or not 0 <= index < count
            or ordered[index] is not None
            or not isinstance(vector, list)
            or not vector
            or not all(
                isinstance(x, int | float) and not isinstance(x, bool) and math.isfinite(x)
                for x in vector
            )
        ):
            return None
        ordered[index] = [float(x) for x in vector]
    vectors = [v for v in ordered if v is not None]
    if len(vectors) != count or len({len(v) for v in vectors}) != 1:
        return None
    return vectors, model, tokens_in


def _call_embed(config: _Config, texts: list[str], call_id: str) -> Embeddings:
    _check_gateway_key(config, call_id)
    chars = len(json.dumps(texts, ensure_ascii=False, separators=(",", ":")))
    tokens_in = max(1, math.ceil(chars / 4))
    # No visitor and no question are sent for an embedding (design, "Per-visitor
    # limit"), and no output tokens are reserved.
    reservation = _reserve(config, call_id, {"kind": "embed", "image": False}, tokens_in, 0)
    response = _send(lambda: _embed_request(config, texts), config, call_id, reservation, None)

    # As for a text call: a model has answered, so an answer that cannot be
    # used leaves the reservation standing (over-counted, never lost).
    read = _read_embeddings(response.body, len(texts))
    if read is None:
        raise ModelFault("the gateway's answer was not understood", status=200, call_id=call_id)
    vectors, reported, tokens_reported = read
    # The gateway does not say how many tokens an embedding used (it reports
    # 0), and the store counts units from tokens, so an answer that reports
    # none is settled with the call's own input estimate (OQ-058 (d)).
    tokens_used = tokens_reported if tokens_reported > 0 else tokens_in
    model = reported or EMBEDDING_MODEL
    if "bge-m3" not in model.lower():
        # R-024: never answered by a different embedding model.
        raise ModelFault("the embedding was not answered by bge-m3", status=200, call_id=call_id)
    counted = model if model.startswith("workers-ai/") else f"workers-ai/{model}"
    amount = _settle_answered(config, call_id, "workers-ai", counted, tokens_used, 0)
    return Embeddings(
        vectors=tuple(tuple(v) for v in vectors),
        provider="workers-ai",
        model=model,
        usage=Usage(tokens_used, 0, amount, "workers_ai.unit"),
        call_id=call_id,
        gateway_log_id=response.headers.get("cf-aig-log-id") or None,
    )


def _reset_process_state() -> None:
    """For tests and the fakes' helper: forget the token check, as a new
    process would."""
    with _key_lock:
        _key_checked.clear()
