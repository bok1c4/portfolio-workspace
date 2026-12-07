"""The HTTP layer: the two requests of contract C-006.

Design task T-10 (docs/design.md, "Components", "The 60 seconds" and
"Deployment and operations"), and the telemetry half of T-11. SPEC.md
R-011, R-012, R-015, R-027, R-031, R-033, R-038, R-040, R-042, R-044.

    GET  /v1/ready
    POST /v1/questions

A question is checked before anything else is done with it, in this
order: where it is from and how it is declared (R-038); its size, before
it is read as JSON (R-011, S-26); its form and limits (R-011); the
visitor's address, from the one header the host sets (R-027). A request
refused by any of these has called no model and changed no count.

The pipeline runs in a worker thread, because platform's library is
synchronous and has no time limit. This layer has a result at second 55
at the latest (S-39), counted from the arrival of the request: the pipeline's,
or "unavailable". A call still in progress then cannot be stopped; it is
left to end and its result is discarded (R-042, S-19). An error the
pipeline does not turn into a result is "unavailable" too, and its text
is shown and logged nowhere (R-040; OPEN_QUESTIONS.md, OQ-056).

The ready check answers from the running process alone: no model, no
count, no database (R-015, S-29). A question reaches the database only
through the retriever, after its first model call was answered (S-30).

Every request is wrapped in platform's telemetry helper (contract C-002;
R-033): one span under a fixed name, carrying the kind of result, the
counted calls and the time to the response, and no text. Its signals are
sent once the response has been sent; after a response forced by the 60
seconds, once the call that outlived it has ended, so that the call's span
goes with its request (C-009, rule C009-27; S-19). The model calls made in
the worker thread are children of the request's span.

Building the application reads no store and calls nothing (R-024).
`setup_telemetry` is called once when the process starts; it contacts
nothing either.

Not here, because their tasks wait on the database (T-11, T-12, T-14):
the day's numbers, the start-up checks, and the program that reads the
settings and starts the server. `server_options` holds what that program
must start the server with.
"""

import asyncio
import contextlib
import contextvars
import functools
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime

from portfolio_platform import models, telemetry
from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from ask_boris import pipeline, request, results, retriever
from ask_boris.pipeline import Outcome
from ask_boris.results import Result
from ask_boris.store import IndexStore

# SPEC.md R-011 (S-26); contract C-006, rule C006-5.
MAX_BODY_BYTES = 65_536
# docs/design.md, "The 60 seconds": the result is in hand at second 55, so
# that the write of the day's counts has 5 seconds (S-39; C-011, C011-13).
ANSWER_WITHIN_SECONDS = 55.0
# The host whose header carries the visitor's address (C-009, rule C009-22),
# and that header, which the telemetry helper drops and masks (C002-15).
HOST = "railway"
ADDRESS_HEADER = "X-Real-Ip"
# Telemetry: the project and the service (C002-4), and a span's name for each
# route. A name is never built from what a visitor sent.
PROJECT, SERVICE = "ask-boris", "api"
_SPAN_NAMES = {
    ("GET", "/v1/ready"): "GET /v1/ready",
    ("POST", "/v1/questions"): "POST /v1/questions",
    ("OPTIONS", "/v1/ready"): "OPTIONS /v1/ready",
    ("OPTIONS", "/v1/questions"): "OPTIONS /v1/questions",
}
_UNKNOWN_ROUTE = "unknown route"


@dataclass(frozen=True)
class Settings:
    """What the service is told when it starts. None of it is a key.

    `origins` are the site's origins (OQ-032). `index_version` is the
    version this build serves. `cutoff` is the retriever's (OQ-058; no
    value is chosen yet). `suggestion` is the example question a declined
    result shows.
    """

    origins: tuple[str, ...]
    index_version: str
    cutoff: float
    suggestion: str


def setup_telemetry() -> None:
    """Set up platform's telemetry helper, once, when the process starts.
    It makes no network call (C-002, rule C002-9)."""
    telemetry.setup(PROJECT, SERVICE, client_address_headers=(ADDRESS_HEADER,))


def server_options() -> dict:
    """What the server is started with, whatever else it is given: no
    access log, so no address is written (R-044), and no trust in proxy
    headers, so no address is taken from a header a visitor can set (R-027)."""
    return {"access_log": False, "proxy_headers": False}


def create_app(
    store: IndexStore,
    settings: Settings,
    *,
    handle: Callable[[request.Question, str, float], Outcome] | None = None,
    answer_within: float = ANSWER_WITHIN_SECONDS,
    clock: Callable[[], float] = time.monotonic,
    now: Callable[[], datetime] = lambda: datetime.now(UTC),
) -> Starlette:
    """The application a server runs.

    `handle` takes a checked question, the visitor's address and the
    clock's reading when the request arrived, and returns the pipeline's
    outcome. Left out, it is the pipeline with the retriever, on `store`.
    """
    if handle is None:
        retrieve = retriever.retriever(
            store, settings.index_version, cutoff=settings.cutoff, now=now
        )

        def handle(asked: request.Question, address: str, started: float) -> Outcome:
            return pipeline.handle(
                asked.question,
                asked.earlier_turns,
                visitor_address=address,
                retrieve=retrieve,
                suggestion=settings.suggestion,
                now=now(),
                started=started,
                clock=clock,
            )

    async def ready(incoming: Request) -> JSONResponse:
        # Awake is all it says. Anyone can send it in any number, so it
        # opens no database connection (S-29).
        _note(incoming, result="ready", counted_calls=0)
        return JSONResponse({"ready": True})

    async def ask(incoming: Request) -> JSONResponse:
        started = clock()
        try:
            request.check_where_from(
                incoming.headers.get("origin"),
                incoming.headers.get("content-type"),
                settings.origins,
            )
            asked = request.parse(await _body(incoming))
        except request.InvalidRequest as refused:
            return _answer(incoming, refused.result(), calls=0, seconds=clock() - started)

        address = models.address_from_headers(incoming.headers, HOST)
        if address is None:
            return _answer(incoming, results.unavailable(), calls=0, seconds=clock() - started)

        loop = asyncio.get_running_loop()
        # The worker thread runs in this request's context, so that the model
        # calls' spans are children of the request's span (C002-12).
        in_context = functools.partial(
            contextvars.copy_context().run, handle, asked, address, started
        )
        handling = loop.run_in_executor(None, in_context)
        left = max(0.0, answer_within - (clock() - started))
        await asyncio.wait({handling}, timeout=left)
        if not handling.done():
            # It cannot be stopped. Whatever it ends in is discarded, an
            # error included, and nothing more is done for this request
            # but its telemetry, which waits for it.
            handling.add_done_callback(_discard)
            _note(incoming, late=handling)
            return _answer(incoming, results.unavailable(), calls=None, seconds=clock() - started)
        try:
            outcome = handling.result()
        except Exception:  # noqa: BLE001 - shown as "unavailable", its text nowhere (R-040)
            return _answer(incoming, results.unavailable(), calls=None, seconds=clock() - started)
        return _answer(incoming, outcome.result, calls=_counted(outcome), seconds=clock() - started)

    application = Starlette(
        routes=[
            Route("/v1/ready", ready, methods=["GET"]),
            Route("/v1/questions", ask, methods=["POST"]),
        ],
        middleware=[
            # R-031: a browser may read an answer only from a page of the
            # site. No cookie is set and no credentials are allowed (C006-2).
            Middleware(
                CORSMiddleware,
                allow_origins=list(settings.origins),
                allow_methods=["GET", "POST"],
                allow_headers=["Content-Type"],
            )
        ],
    )
    return _Telemetry(application)


class _Telemetry:
    """Wraps every request in platform's telemetry helper (R-033; C-002)."""

    def __init__(self, application) -> None:
        self.application = application

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] != "http":
            await self.application(scope, receive, send)
            return
        name = _SPAN_NAMES.get((scope["method"], scope["path"]), _UNKNOWN_ROUTE)
        headers = [(k.decode("latin-1"), v.decode("latin-1")) for k, v in scope["headers"]]
        noted = scope.setdefault("state", {}).setdefault("telemetry", {})
        async with telemetry.arequest(name, headers=headers) as span:
            await self.application(scope, receive, send)
            late = noted.pop("late", None)
            if late is not None:
                # The response was sent; the call that outlived it is waited
                # for, so that its span is sent with this request (S-19).
                with contextlib.suppress(BaseException):
                    noted["counted_calls"] = _counted(await asyncio.shield(late))
            with contextlib.suppress(Exception):  # telemetry never fails a request
                for key, value in noted.items():
                    if value is not None:
                        span.set_attribute(f"ask_boris.{key}", value)


def _note(incoming: Request, **values) -> None:
    incoming.scope.setdefault("state", {}).setdefault("telemetry", {}).update(values)


def _answer(incoming: Request, result: Result, *, calls: int | None, seconds: float):
    """The response, with what telemetry carries of it: the kind of result,
    the counted calls where they are known, and the time to the response."""
    _note(incoming, result=result.kind, answer_seconds=seconds)
    if calls is not None:
        _note(incoming, counted_calls=calls)
    return _respond(result)


def _counted(outcome: Outcome) -> int:
    """The counted calls of a question: its text calls (SPEC.md R-020)."""
    return sum(1 for call in outcome.calls if call.get("kind") == "text")


async def _body(incoming: Request) -> bytes:
    """The request body, or `InvalidRequest` when it is larger than the limit.

    A body that declares a larger size is not read at all; one that
    declares none, or less than it sends, is read only up to the limit.
    """
    too_large = request.InvalidRequest(
        f"A request body may be at most {MAX_BODY_BYTES:,} bytes long."
    )
    declared = incoming.headers.get("content-length")
    if declared is not None:
        if not declared.isascii() or not declared.isdigit():
            raise request.InvalidRequest("The request's length is not a number.")
        if int(declared) > MAX_BODY_BYTES:
            raise too_large
    parts, size = [], 0
    async for part in incoming.stream():
        size += len(part)
        if size > MAX_BODY_BYTES:
            raise too_large
        parts.append(part)
    return b"".join(parts)


def _respond(result: Result) -> JSONResponse:
    return JSONResponse(result.to_json(), status_code=result.http_status)


def _discard(handling: asyncio.Future) -> None:
    if not handling.cancelled():
        handling.exception()
