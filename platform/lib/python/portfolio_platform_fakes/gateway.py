"""Fake of the environment's AI Gateway (platform design, "A model call";
C-009, "Conformance"), for the tests of ``portfolio_platform.models`` (T-12 to
T-14) and of its consumers.

A small HTTP server on localhost that speaks the call form the ``confirm``
runs saw (OQ-045):

    POST <gateway base>/compat/chat/completions
        header  cf-aig-authorization: Bearer <gateway token>
        body    an OpenAI chat completions request; ``model`` is
                ``dynamic/<route>`` (the label route, design "Label to model"),
                or ``workers-ai/<model>`` or ``openrouter/<model>`` (a named
                model)
    answer  an OpenAI chat completion, with the headers ``cf-aig-log-id`` and
            ``cf-aig-step`` (``0`` on every answer, as seen) and, on a routed
            answer only, ``cf-aig-provider`` (``workers-ai`` or
            ``openrouter``) and ``cf-aig-model`` (the model that ran); a call
            naming a model directly carries neither

and, on the same port, Cloudflare's token-verify call, which returns a token's
identifier (OQ-027, first ``confirm`` run):

    GET /client/v4/user/tokens/verify
        header  Authorization: Bearer <token>

What the fake does for a route request stands in for the dynamic route that
T-16 generates: the label in the ``cf-aig-metadata`` header picks the
Workers AI model of :attr:`GatewayFake.model_map`; with ``tier`` ``primary``
that model is tried first, and when it fails and ``fallback_allowed`` is true
the OpenRouter fallback runs; with ``tier`` ``fallback`` only the fallback
runs. Seen on the live gateway (2026-12-04): the ``dynamic/<route>`` form, and
the headers a routed answer carries. Unconfirmed: that a route branches on the
metadata header, a condition on the fallback output, a quota refusal's shape,
and the headers of a routed OpenRouter answer (the fake sends the same two
headers, with ``openrouter``). The fake follows the design's reading of each;
the library keeps its own reading of them in one place
(``portfolio_platform.models``, "The gateway's call form").

Scripting, settable while it runs:

    workers_ai, openrouter  a :class:`Step` saying how that provider answers
                            its next requests (an answer by default)
    retired                 model names answered 410, as Cloudflare answers a
                            retired model (seen, OQ-045)
    unreachable             every connection is cut without an answer
    delay                   seconds to wait before any answer
    token_ids               token -> identifier, for the token-verify call
    verify_status           when set, the token-verify call answers this status
    on_request              a function called with each recorded request
                            before it is answered (to change another fake
                            mid-call, say)

Added with T-14 (unconfirmed against the live gateway, T-01, like the rest):

    POST <gateway base>/compat/embeddings
        body    ``{"model": "workers-ai/<model>", "input": [texts]}``
        answer  ``{"data": [{"embedding": [...], "index": n}], "model": ...,
                "usage": {"prompt_tokens": n, "total_tokens": n}}``; the
                vectors are made from the text, so equal texts give equal
                vectors; there is no fallback and no label. Scripted by
                ``workers_ai`` like a chat request.

    a request with an image (a message part of type ``image_url``) is answered
    only by a model of :attr:`GatewayFake.image_readers`; any other model
    answers it HTTP 404 "No endpoints found that support image input", as
    OpenRouter answered an image sent to the free fallback models (seen on
    2026-12-04, OQ-058). Through the route, ``image: true`` in the metadata is
    read first, before the tier and the label, as the generated route does
    (S-9, proposed): with ``tier`` ``primary`` it goes to
    :attr:`GatewayFake.image_model`, whatever the label, and when that model
    fails the route ends (:attr:`GatewayFake.route_end`) and no other model
    is asked; with any other tier the route ends with no model asked. The
    fallback model does not read images, so an image never reaches it
    through the route. :attr:`GatewayFake.asked` records every model the fake
    ran, with whether the request held an image, so tests can prove it.

Added with S-9 (proposed 2026-12-04):

    route_end               what the route answers when a model's fallback
                            output leads to the end with no answer:
                            ``"model_error"`` (default) passes the last
                            model's own error on; ``"terminated"`` answers
                            HTTP 500 with ``internalCode`` 2028, "Route
                            terminated without valid response", as the real
                            gateway answered such a route on 2026-12-04 (the
                            rest of that body's shape is not known; the fake
                            sends ``internalCode`` and ``message`` only).
                            Which of the two the real gateway answers when a
                            model refuses for quota is not known.

Every request is recorded in :attr:`GatewayFake.requests` (path, headers
without the token's value, parsed body). Nothing is logged.
"""

from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import socket
import struct
import threading
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import urlsplit

GATEWAY_PATH = "/v1/fake-account/fake-gateway"
VERIFY_PATH = "/client/v4/user/tokens/verify"

# Synthetic names, as in platform/store/examples/limits.json. Not a real map.
DEFAULT_MODEL_MAP = {
    "simple": "@cf/example/simple",
    "medium": "@cf/example/medium",
    "hard": "@cf/example/hard",
}
# The fallback of config/models.yaml (owner, 2026-12-04, OQ-058). It does not
# read images.
DEFAULT_FALLBACK = "recursive/flint-v1.1:free"
# What the fake's OpenRouter body names as its upstream (OQ-058: the model is
# served by Recursive); not our provider, never read as one.
FALLBACK_UPSTREAM = "Recursive"
ROUTE_TERMINATED_CODE = 2028
DEFAULT_IMAGE_MODEL = "@cf/example/vision"
EMBEDDING_DIMENSION = 4
DEFAULT_ROUTE = "portfolio"


@dataclass
class Step:
    """How one provider answers.

    kind:
        ``answer``      a chat completion (``text``, ``tool_calls``,
                        ``finish_reason``, ``tokens_in``, ``tokens_out``)
        ``quota``       HTTP 429, a quota refusal
        ``quota_code``  HTTP ``status`` with ``code`` in Cloudflare's error
                        shape (a provider's quota error code)
        ``error``       HTTP ``status`` with an error body (not a quota code)
        ``ai_error``    HTTP ``status`` (400 unless set) with the AI error body
                        seen for a model that does not exist: ``name``
                        ``AiError``, ``internalCode`` ``code`` (5007 there),
                        ``httpCode``, ``message``, ``description``,
                        ``requestId``
        ``hang``        no answer for ``delay`` seconds, then an answer
        ``malformed``   HTTP 200 with a body that is not a chat completion

    ``model`` replaces the model name the answer reports; ``log_id`` likewise
    for ``cf-aig-log-id``. On a routed answer ``routed_provider`` replaces the
    ``cf-aig-provider`` header and ``routed_model`` the ``cf-aig-model`` header
    (``""`` leaves either out). ``embed_usage`` says what an embedding answer's
    ``usage`` holds: ``zero`` (the real gateway: ``prompt_tokens`` 0),
    ``reported`` (``tokens_in``), ``null`` or ``missing``.
    """

    kind: str = "answer"
    text: str | None = "fake answer"
    tool_calls: list[dict] | None = None
    finish_reason: str = "stop"
    tokens_in: int = 50
    tokens_out: int = 20
    status: int = 500
    code: int | str = 3036
    delay: float = 0.0
    model: str | None = None
    routed_provider: str | None = None
    routed_model: str | None = None
    embed_usage: str = "zero"
    log_id: str | None = None

    @property
    def fails(self) -> bool:
        return self.kind in ("quota", "quota_code", "error", "ai_error")


@dataclass
class Recorded:
    path: str
    headers: dict[str, str]
    body: Any
    metadata: dict | None = None
    authorized: bool = False
    t_mono: float = field(default_factory=time.monotonic)


class GatewayFake:
    """The fake gateway on a local port. Use as a context manager or call
    :meth:`start` and :meth:`stop`."""

    def __init__(
        self,
        token: str = "fake-gateway-token-dev",
        *,
        token_ids: dict[str, str] | None = None,
        route: str = DEFAULT_ROUTE,
        model_map: dict[str, str] | None = None,
        fallback_model: str = DEFAULT_FALLBACK,
        image_model: str = DEFAULT_IMAGE_MODEL,
        port: int = 0,
    ):
        self.token = token
        self.token_ids = dict(token_ids or {})
        self.route = route
        self.model_map = dict(model_map or DEFAULT_MODEL_MAP)
        self.fallback_model = fallback_model
        self.image_model = image_model
        # The models that read images, as "<provider>/<model>". The fallback
        # is not one (S-9, proposed; OQ-058).
        self.image_readers: set[str] = {f"workers-ai/{image_model}"}
        # Every model run, as ("<provider>/<model>", the request held an image).
        self.asked: list[tuple[str, bool]] = []
        self.route_end = "model_error"
        self.workers_ai = Step()
        self.openrouter = Step()
        self.retired: set[str] = set()
        self.unreachable = False
        self.delay = 0.0
        self.verify_status: int | None = None
        self.on_request: Callable[[Recorded], None] | None = None
        self.requests: list[Recorded] = []
        self._lock = threading.Lock()
        self._server = ThreadingHTTPServer(("127.0.0.1", port), _handler(self))
        self._server.daemon_threads = True
        self._thread: threading.Thread | None = None

    # -- addresses

    @property
    def port(self) -> int:
        return self._server.server_address[1]

    @property
    def url(self) -> str:
        """The gateway's base address, as ``PLATFORM_GATEWAY_URL`` holds it."""
        return f"http://127.0.0.1:{self.port}{GATEWAY_PATH}"

    @property
    def verify_url(self) -> str:
        return f"http://127.0.0.1:{self.port}{VERIFY_PATH}"

    # -- what arrived

    def chat_requests(self) -> list[Recorded]:
        with self._lock:
            return [r for r in self.requests if r.path.endswith("/chat/completions")]

    def embed_requests(self) -> list[Recorded]:
        with self._lock:
            return [r for r in self.requests if r.path.endswith("/embeddings")]

    def verify_requests(self) -> list[Recorded]:
        with self._lock:
            return [r for r in self.requests if r.path == VERIFY_PATH]

    def clear(self) -> None:
        with self._lock:
            self.requests.clear()
            self.asked.clear()

    def asked_with_image(self) -> list[str]:
        """The models the fake ran for a request that held an image."""
        with self._lock:
            return [m for m, image in self.asked if image]

    # -- life

    def start(self) -> GatewayFake:
        self._thread = threading.Thread(
            target=self._server.serve_forever,
            kwargs={"poll_interval": 0.05},
            name="gateway-fake",
            daemon=True,
        )
        self._thread.start()
        return self

    def stop(self) -> None:
        self._server.shutdown()
        self._server.server_close()

    def __enter__(self) -> GatewayFake:
        return self.start()

    def __exit__(self, *exc) -> None:
        self.stop()

    # -- answers

    def _record(self, path: str, headers: dict[str, str], raw: bytes) -> Recorded:
        try:
            body = json.loads(raw) if raw else None
        except ValueError:
            body = None
        metadata = None
        if "cf-aig-metadata" in headers:
            try:
                metadata = json.loads(headers["cf-aig-metadata"])
            except ValueError:
                metadata = None
        shown = {
            k: v for k, v in headers.items() if k not in ("cf-aig-authorization", "authorization")
        }
        authorized = _same(headers.get("cf-aig-authorization", ""), f"Bearer {self.token}")
        rec = Recorded(path, shown, body, metadata, authorized)
        with self._lock:
            self.requests.append(rec)
        return rec

    def verify(self, headers: dict[str, str]) -> tuple[int, dict, dict]:
        if self.verify_status is not None:
            return self.verify_status, {}, {"success": False, "errors": [{"code": 10000}]}
        given = headers.get("authorization", "")
        for token, identifier in self.token_ids.items():
            if _same(given, f"Bearer {token}"):
                return (
                    200,
                    {},
                    {
                        "success": True,
                        "errors": [],
                        "messages": [{"code": 10000, "message": "This API Token is valid"}],
                        "result": {"id": identifier, "status": "active"},
                    },
                )
        return (
            401,
            {},
            {"success": False, "errors": [{"code": 1000, "message": "Invalid API Token"}]},
        )

    def chat(self, rec: Recorded) -> tuple[int, dict, Any]:
        if not rec.authorized:
            return 401, {}, {"success": False, "error": [{"code": 2009, "message": "Unauthorized"}]}
        body = rec.body if isinstance(rec.body, dict) else {}
        model = body.get("model")
        if not isinstance(model, str) or not isinstance(body.get("messages"), list):
            return 400, {}, _error(400, "bad request")
        if model.startswith("dynamic/"):
            return self._route(model[len("dynamic/") :], rec.metadata or {}, body)
        if model.startswith("workers-ai/"):
            return self._run("workers-ai", model[len("workers-ai/") :], self.workers_ai, "0", body)
        if model.startswith("openrouter/"):
            return self._run("openrouter", model[len("openrouter/") :], self.openrouter, "0", body)
        return 400, {}, _error(400, "model must name a provider")

    def embed(self, rec: Recorded) -> tuple[int, dict, Any]:
        if not rec.authorized:
            return 401, {}, {"success": False, "error": [{"code": 2009, "message": "Unauthorized"}]}
        body = rec.body if isinstance(rec.body, dict) else {}
        model = body.get("model")
        texts = body.get("input")
        if (
            not isinstance(model, str)
            or not isinstance(texts, list)
            or not texts
            or not all(isinstance(t, str) for t in texts)
        ):
            return 400, {}, _error(400, "bad request")
        if not model.startswith("workers-ai/"):
            return 400, {}, _error(400, "embeddings are answered by Workers AI only")
        return self._run(
            "workers-ai", model[len("workers-ai/") :], self.workers_ai, "0", body, embed=True
        )

    def _route(self, route: str, metadata: dict, body: dict) -> tuple[int, dict, Any]:
        if route != self.route:
            return 404, {}, _error(404, "no such route")
        label = metadata.get("label")
        tier = metadata.get("tier")
        if metadata.get("image") is True:
            # The image branch comes first (S-9, proposed): only tier primary
            # reaches a model, the image model, whatever the label, and its
            # fallback output leads to the end. The fallback model is never
            # asked.
            if tier != "primary":
                return 400, {}, _error(400, "the route ended with no model")
            status, headers, out = self._run(
                "workers-ai", self.image_model, self.workers_ai, "0", body, routed=True
            )
            if status >= 400:
                return self._ended(status, headers, out)
            return status, headers, out
        if label not in self.model_map or tier not in ("primary", "fallback"):
            return 400, {}, _error(400, "the route needs a known label and tier")
        if tier == "fallback":
            return self._run(
                "openrouter", self.fallback_model, self.openrouter, "0", body, routed=True
            )
        status, headers, out = self._run(
            "workers-ai", self.model_map[label], self.workers_ai, "0", body, routed=True
        )
        if status >= 400 and metadata.get("fallback_allowed") is True:
            return self._run(
                "openrouter", self.fallback_model, self.openrouter, "1", body, routed=True
            )
        if status >= 400:
            return self._ended(status, headers, out)
        return status, headers, out

    def _ended(self, status: int, headers: dict, out: Any) -> tuple[int, dict, Any]:
        """A model's fallback output led to the end with no answer."""
        if self.route_end == "terminated":
            return (
                500,
                headers,
                {
                    "internalCode": ROUTE_TERMINATED_CODE,
                    "message": "Route terminated without valid response",
                },
            )
        return status, headers, out

    def _run(
        self,
        provider: str,
        model: str,
        step: Step,
        index: str,
        body: dict,
        embed: bool = False,
        routed: bool = False,
    ) -> tuple[int, dict, Any]:
        log_id = step.log_id if step.log_id is not None else uuid.uuid4().hex
        headers = {"cf-aig-log-id": log_id} if log_id else {}
        # As seen on the real gateway: `cf-aig-step` is "0" on every answer,
        # whoever answered (``index`` says which attempt of the route this was,
        # and is not sent); a routed answer names its provider and model in
        # two more headers, a call naming a model directly carries neither.
        headers["cf-aig-step"] = "0"
        if routed:
            shown_provider = step.routed_provider if step.routed_provider is not None else provider
            shown_model = step.routed_model if step.routed_model is not None else model
            if shown_provider:
                headers["cf-aig-provider"] = shown_provider
            if shown_model:
                headers["cf-aig-model"] = shown_model
        with self._lock:
            self.asked.append((f"{provider}/{model}", _has_image(body)))
        if f"{provider}/{model}" in self.retired:
            return 410, headers, _error(410, "this model has been retired")
        if _has_image(body) and f"{provider}/{model}" not in self.image_readers:
            # As OpenRouter answered an image sent to a free model that does
            # not read images (seen on 2026-12-04, OQ-058).
            return 404, headers, _error(404, "No endpoints found that support image input")
        if step.kind == "quota":
            return 429, headers, _error(429, "rate limited: daily allowance used up")
        if step.kind == "quota_code":
            return (
                step.status,
                headers,
                {"success": False, "errors": [{"code": step.code, "message": "quota used up"}]},
            )
        if step.kind == "error":
            return step.status, headers, _error(step.status, "provider error")
        if step.kind == "ai_error":
            status = step.status if step.status != 500 else 400
            return status, headers, _ai_error(status, step.code)
        if step.kind == "malformed":
            return 200, headers, {"not": "a chat completion"}
        if step.kind == "hang":
            time.sleep(step.delay)
        if embed:
            reported = step.model if step.model is not None else model
            usage: dict[str, Any] | None = {"prompt_tokens": 0, "total_tokens": 0}
            if step.embed_usage == "reported":
                usage = {"prompt_tokens": step.tokens_in, "total_tokens": step.tokens_in}
            body_out: dict[str, Any] = {
                "object": "list",
                "data": [
                    {"object": "embedding", "index": i, "embedding": _vector(t)}
                    for i, t in enumerate(body["input"])
                ],
                "model": reported,
            }
            if step.embed_usage != "missing":
                body_out["usage"] = None if step.embed_usage == "null" else usage
            return 200, headers, body_out
        message: dict[str, Any] = {"role": "assistant", "content": step.text}
        if step.tool_calls:
            message["tool_calls"] = step.tool_calls
        answer: dict[str, Any] = {
            "id": f"chatcmpl-{uuid.uuid4().hex[:12]}",
            "object": "chat.completion",
            "created": int(time.time()),
            "model": step.model if step.model is not None else model,
            "choices": [{"index": 0, "message": message, "finish_reason": step.finish_reason}],
            "usage": {
                "prompt_tokens": step.tokens_in,
                "completion_tokens": step.tokens_out,
                "total_tokens": step.tokens_in + step.tokens_out,
            },
        }
        if provider == "openrouter":
            # OpenRouter's body names its own upstream (seen: "Particle AI" for
            # the earlier fallback), which is not our provider and must not be
            # read as one.
            answer["provider"] = FALLBACK_UPSTREAM
        return 200, headers, answer


def _same(a: str, b: str) -> bool:
    return hmac.compare_digest(
        hashlib.sha256(a.encode()).digest(), hashlib.sha256(b.encode()).digest()
    )


def _has_image(body: dict) -> bool:
    for message in body.get("messages") or ():
        content = message.get("content") if isinstance(message, dict) else None
        if isinstance(content, list) and any(
            isinstance(p, dict) and p.get("type") == "image_url" for p in content
        ):
            return True
    return False


def _vector(text: str) -> list[float]:
    """A made-up vector for a text: equal texts give equal vectors."""
    digest = hashlib.sha256(text.encode()).digest()
    return [round(digest[i] / 255.0, 6) for i in range(EMBEDDING_DIMENSION)]


def _ai_error(status: int, code: int | str) -> dict:
    """The body of an AI error as seen for a model that does not exist."""
    return {
        "name": "AiError",
        "internalCode": code,
        "httpCode": status,
        "message": "fake AI error",
        "description": "fake AI error description",
        "requestId": uuid.uuid4().hex,
    }


def _error(status: int, message: str) -> dict:
    return {"error": {"code": status, "message": message}}


def _handler(fake: GatewayFake):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, format, *args):  # noqa: A002 - nothing is logged
            pass

        def _serve(self, method: str) -> None:
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length) if length else b""
            if fake.unreachable:
                self.connection.setsockopt(
                    socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0)
                )
                self.close_connection = True
                return
            headers = {k.lower(): v for k, v in self.headers.items()}
            path = urlsplit(self.path).path
            rec = fake._record(path, headers, raw)
            if fake.on_request is not None:
                fake.on_request(rec)
            if fake.delay:
                time.sleep(fake.delay)
            if path == VERIFY_PATH and method == "GET":
                status, out_headers, out = fake.verify(headers)
            elif path == f"{GATEWAY_PATH}/compat/chat/completions" and method == "POST":
                status, out_headers, out = fake.chat(rec)
            elif path == f"{GATEWAY_PATH}/compat/embeddings" and method == "POST":
                status, out_headers, out = fake.embed(rec)
            else:
                status, out_headers, out = 404, {}, _error(404, "not found")
            data = json.dumps(out).encode()
            try:
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                for k, v in out_headers.items():
                    self.send_header(k, v)
                self.end_headers()
                self.wfile.write(data)
            except OSError:
                pass  # the client gave up (a timeout test)

        def do_GET(self):  # noqa: N802
            self._serve("GET")

        def do_POST(self):  # noqa: N802
            self._serve("POST")

    return Handler


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--token", required=True)
    parser.add_argument("--token-id", default="fake-gateway-token-id")
    args = parser.parse_args()
    fake = GatewayFake(args.token, token_ids={args.token: args.token_id}, port=args.port)
    print(f"listening on {fake.port}", flush=True)
    try:
        fake._server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
