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

Not built yet, and refused with ``InvalidCall`` until it is, so that nothing
half-built can be sent:

- ``visitor_address`` (T-13). With it ``None`` a development call is answered;
  in production every ``generate()`` call is refused, as C009-21 refuses a
  call with neither an address nor ``NOT_A_VISITOR``. ``question()``,
  ``NOT_A_VISITOR`` and ``address_from_headers`` come with T-13.
- ``model=`` (T-14; always refused in production, C009-7), ``embed()`` and
  images in ``messages`` (T-14; an image sent through the label route could
  reach a model that cannot read it, which C009-6 forbids).
- The LLM span of every call (T-15).

Configuration (C009-2), read on every call from these variables and nothing
else: ``PLATFORM_ENVIRONMENT``, ``PLATFORM_GATEWAY_URL``,
``CLOUDFLARE_GATEWAY_TOKEN``, ``PLATFORM_COUNT_STORE_URL``,
``COUNT_STORE_SECRET``. Neither key is ever put in an exception message or a
log line, nor is any text of the request.
"""

from __future__ import annotations

import hashlib
import http.client
import json
import math
import os
import ssl
import threading
import time
import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal
from urllib.parse import urlsplit

__all__ = [
    "Answer",
    "InvalidCall",
    "LimitReached",
    "ModelAccessError",
    "ModelFault",
    "NoCapacity",
    "Usage",
    "generate",
]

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

# Time budgets in seconds (owner, OQ-050; C009-26). The token check has no
# budget in C009-26 ("Not set"); 2 seconds is chosen here so that a first
# call that finds the store unreachable still raises NoCapacity within the 5
# seconds of R-020 (2 for the check, 2 for `reserve`).
RESERVE_SECONDS = 2.0
SETTLE_SECONDS = 2.0
GIVE_BACK_SECONDS = 2.0
GATEWAY_SECONDS = 60.0
KEY_CHECK_SECONDS = 2.0

# The gateway token's identifier per environment, as the key record
# (platform/keys/record.yaml, entries CLOUDFLARE_GATEWAY_TOKEN) holds it. A
# test compares the two, so they cannot drift apart. Unconfirmed (T-01, T-04):
# that the identifier the record holds is the one Cloudflare's token-verify
# call returns. If it is not, every call fails with ModelFault (fail closed)
# until the record holds the identifier Cloudflare returns.
GATEWAY_TOKEN_IDENTIFIERS = {
    "development": "portfolio-dev-gateway",
    "production": "portfolio-prod-gateway",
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


def _read_config() -> _Config:
    environment = os.environ.get("PLATFORM_ENVIRONMENT")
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
        if environment == "production" and parts.scheme != "https":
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
# The request and its label (C009-5, C009-10; R-016).


@dataclass(frozen=True)
class _Request:
    messages: list
    tools: list | None
    response_format: dict | None
    max_output_tokens: int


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
                    raise InvalidCall("images are not accepted yet (task T-14)")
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
    )


def _estimate_input_tokens(request: _Request) -> int:
    """Characters divided by 4, rounded up. The characters are those of the
    request's input as JSON: the messages, and the tools and the requested
    answer format when given."""
    chars = 0
    for part in (request.messages, request.tools, request.response_format):
        if part is not None:
            chars += len(
                json.dumps(part, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
            )
    return max(1, math.ceil(chars / 4))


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
    if identifier != GATEWAY_TOKEN_IDENTIFIERS[config.environment]:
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


def _give_back(config: _Config, call_id: str, outcome: str) -> None:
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


def _reserve(config: _Config, call_id: str, label: str, tokens_in: int, tokens_out: int):
    body = {
        "id": call_id,
        "kind": "generate",
        "label": label,
        "image": False,
        "tokens_in_estimate": tokens_in,
        "tokens_out_max": tokens_out,
    }
    try:
        response = _store(config, "reserve", body, RESERVE_SECONDS)
    except _Unreachable:
        # The reservation may have been written before the time ran out.
        _give_back(config, call_id, "not_sent")
        raise NoCapacity("the count store could not be reached", call_id=call_id) from None
    if response.status >= 500:
        _give_back(config, call_id, "not_sent")
        raise NoCapacity(
            "the count store could not be reached (it answered an error)", call_id=call_id
        )
    answer = response.body if isinstance(response.body, dict) else {}
    if "env" in answer and answer["env"] != config.store_env:
        # Every answer of the Worker names its environment (C009-4).
        if response.status == 200:
            _give_back(config, call_id, "not_sent")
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
        _give_back(config, call_id, "not_sent")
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
        _give_back(config, call_id, "not_sent")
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
# Seen in the `confirm` runs (OQ-045): the compat address, the token in
# `cf-aig-authorization`, the answer headers `cf-aig-log-id` and
# `cf-aig-step`, HTTP 410 for a retired model. Unconfirmed until T-01, and
# kept to this section so that what T-01 finds changes only here:
#
# - ROUTE_MODEL: the label route's name, written where the model goes
#   (`dynamic/<route>`). T-16 generates the route and must give it this name.
# - METADATA_HEADER: the label, tier, fallback flag and image flag travel in
#   Cloudflare's metadata header, which the route's conditions read.
# - _who_answered: what `cf-aig-step` holds for an answer through the route.
# - _error_codes: where a provider's quota error code sits in an error body.

COMPAT_PATH = "/compat/chat/completions"
ROUTE_MODEL = "dynamic/portfolio"
METADATA_HEADER = "cf-aig-metadata"


def _gateway_request(
    config: _Config, request: _Request, label: str, reservation: _Reservation
) -> _Response:
    body: dict[str, Any] = {
        "model": ROUTE_MODEL,
        "messages": request.messages,
        "max_tokens": request.max_output_tokens,
    }
    if request.tools:
        body["tools"] = request.tools
    if request.response_format is not None:
        body["response_format"] = request.response_format
    metadata = {
        "label": label,
        "tier": reservation.tier,
        "fallback_allowed": reservation.fallback_allowed,
        "image": False,
    }
    headers = {
        "cf-aig-authorization": f"Bearer {config.gateway_token}",
        METADATA_HEADER: json.dumps(metadata, separators=(",", ":")),
    }
    return _http("POST", config.gateway_url + COMPAT_PATH, headers, body, GATEWAY_SECONDS)


def _who_answered(reported_model: str, step: str | None, tier: str) -> str | None:
    """The provider that answered, or None when it cannot be told.

    A model name the answer reports with a provider prefix says it outright.
    Otherwise: with tier ``fallback`` the route runs only the OpenRouter
    fallback; with tier ``primary`` step ``0`` is the Workers AI model of the
    label and step ``1`` the fallback (design, "A model call")."""
    for provider in _PROVIDERS:
        if reported_model.startswith(provider + "/"):
            return provider
    if tier == "fallback":
        return "openrouter"
    return {"0": "workers-ai", "1": "openrouter"}.get((step or "").strip())


def _error_codes(body: Any) -> set[str]:
    """The error codes in a gateway error body, in either shape seen from
    Cloudflare: ``{"errors": [{"code": ...}]}`` and ``{"error": {"code":
    ...}}`` (also a list there)."""
    found: set[str] = set()
    if not isinstance(body, dict):
        return found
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
    :class:`InvalidCall` is one)."""
    config = _read_config()
    request = _check_request(messages, tools, response_format, max_output_tokens)
    if model is not None:
        if config.environment == "production":
            raise InvalidCall("a named model is refused in production")
        raise InvalidCall("a named model is not accepted yet (task T-14)")
    if visitor_address is not None:
        raise InvalidCall("visitor_address is not accepted yet (task T-13)")
    if config.environment == "production":
        # C009-21: in production a text call needs a question or NOT_A_VISITOR,
        # neither of which exists before T-13.
        raise InvalidCall("a production call needs a visitor or NOT_A_VISITOR (task T-13)")
    call_id = str(uuid.uuid4())
    label, tokens_in = _label(request)
    if label not in LABELS:  # the rules can give nothing else; refuse before any call
        raise ModelFault("the request has no known label", call_id=call_id)
    try:
        return _call(config, request, label, tokens_in, call_id)
    except ModelAccessError:
        raise
    except Exception:  # noqa: BLE001 - C009-14: no other exception leaves the library
        raise ModelFault("the call failed unexpectedly", call_id=call_id) from None


def _call(config: _Config, request: _Request, label: str, tokens_in: int, call_id: str) -> Answer:
    _check_gateway_key(config, call_id)
    reservation = _reserve(config, call_id, label, tokens_in, request.max_output_tokens)

    try:
        response = _gateway_request(config, request, label, reservation)
    except _Unreachable:
        _give_back(config, call_id, "failed")
        raise ModelFault(
            "the gateway could not be reached or did not answer in time", call_id=call_id
        ) from None
    except Exception:
        _give_back(config, call_id, "failed")
        raise

    if response.status != 200:
        codes = _error_codes(response.body)
        if response.status == 429 or codes & reservation.quota_codes:
            _give_back(config, call_id, "refused")
            raise NoCapacity("every provider refused the call for quota", call_id=call_id)
        _give_back(config, call_id, "failed")
        raise ModelFault("the gateway answered an error", status=response.status, call_id=call_id)

    # From here a model has answered: the reservation is never given back.
    # If the answer cannot be used it stands, over-counted (C009-18).
    reply = _read_reply(response.body)
    if reply is None:
        raise ModelFault("the gateway's answer was not understood", status=200, call_id=call_id)
    provider = _who_answered(reply.model, response.headers.get("cf-aig-step"), reservation.tier)
    if provider is None:
        raise ModelFault(
            "the gateway's answer did not say which provider answered", status=200, call_id=call_id
        )
    counted_model = (
        reply.model if reply.model.startswith(provider + "/") else (f"{provider}/{reply.model}")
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
        fell_back=provider == "openrouter",
        usage=Usage(reply.tokens_in, reply.tokens_out, amount, _MEASURES[provider]),  # type: ignore[arg-type]
        call_id=call_id,
        gateway_log_id=response.headers.get("cf-aig-log-id") or None,
    )


def _reset_process_state() -> None:
    """For tests and the fakes' helper: forget the token check, as a new
    process would."""
    with _key_lock:
        _key_checked.clear()
