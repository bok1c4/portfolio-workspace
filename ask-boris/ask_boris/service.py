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

The day's numbers (T-11; R-034, S-32, S-39): once a question's result is
in hand, and before the response, a question for which at least one
model call was answered is added to its day's row, on a short connection
of its own, within 5 seconds. A write that fails or takes longer is
given up and noted in telemetry; the response is not held back. A
question whose database could not be reached at retrieval is not
written. After a response forced at second 55 the question is written as
"unavailable" with the calls answered by then, which the pipeline lists
as they are answered. The service times its own start, from the process
start it is told to its first ready check, and adds that time to the
first row it writes.

The question log (T-22; R-048, S-71, S-72): when `Settings.question_log`
is on, a question written to the day's row is also logged, in the same
connection, after the day's counts: one transaction that adds the entry
and purges old ones. It shares the same 5 seconds. A log write that fails
or takes longer is given up and noted in telemetry, with no text; the
day's row stands and the response is not changed. A question that is not
written to the day's row is not logged either.

The program that reads the settings, runs the start-up checks of
`ask_boris.startup` (T-12) and starts the server is `ask_boris.serve`
(T-14). `server_options` holds what it must start the server with.
"""

import asyncio
import contextlib
import contextvars
import dataclasses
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

from ask_boris import day_numbers, pipeline, question_log, request, results, retriever
from ask_boris.pipeline import Outcome
from ask_boris.results import Result
from ask_boris.store import IndexStore

# SPEC.md R-011 (S-26); contract C-006, rule C006-5.
MAX_BODY_BYTES = 65_536
# docs/design.md, "The 60 seconds": the result is in hand at second 55, so
# that the write of the day's counts has 5 seconds (S-39; C-011, C011-13).
ANSWER_WITHIN_SECONDS = 55.0
# S-39; C-011, rule C011-13: the write of the day's counts, its connection
# included.
WRITE_WITHIN_SECONDS = 5.0
# The calls of the question being handled, added to as each is answered
# (T-11). Set by the HTTP layer for each question; the worker thread runs
# in a copy of its context, so both see the same list.
ANSWERED_CALLS: contextvars.ContextVar[list[dict]] = contextvars.ContextVar("answered_calls")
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
    result shows. `question_log` says whether questions are logged (R-048):
    off unless the service is told otherwise (`question_log.is_on`).
    """

    origins: tuple[str, ...]
    index_version: str
    cutoff: float
    suggestion: str
    question_log: bool = False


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
    write_within: float = WRITE_WITHIN_SECONDS,
    clock: Callable[[], float] = time.monotonic,
    now: Callable[[], datetime] = lambda: datetime.now(UTC),
    process_started: float | None = None,
) -> Starlette:
    """The application a server runs.

    `handle` takes a checked question, the visitor's address and the
    clock's reading when the request arrived, and returns the pipeline's
    outcome. Left out, it is the pipeline with the retriever, on `store`.
    `process_started` is the clock's reading when the process started, for
    the start time of the day's numbers; left out, none is kept.
    """
    start = {"seconds": None, "timed": process_started is None}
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
                calls=ANSWERED_CALLS.get(),
            )

    async def ready(incoming: Request) -> JSONResponse:
        # Awake is all it says. Anyone can send it in any number, so it
        # opens no database connection (S-29).
        if not start["timed"]:
            # The first ready check answered: the process's start time,
            # kept until a question writes a row (T-11; R-043).
            start["timed"] = True
            start["seconds"] = clock() - process_started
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
        answered: list[dict] = []
        ANSWERED_CALLS.set(answered)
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
            # Counted with the calls answered by now (S-23).
            await add_to_day(incoming, results.unavailable(), list(answered), started, asked)
            return _answer(incoming, results.unavailable(), calls=None, seconds=clock() - started)
        try:
            outcome = handling.result()
        except Exception:  # noqa: BLE001 - shown as "unavailable", its text nowhere (R-040)
            await add_to_day(incoming, results.unavailable(), list(answered), started, asked)
            return _answer(incoming, results.unavailable(), calls=None, seconds=clock() - started)
        if not outcome.database_failed:
            await add_to_day(
                incoming, outcome.result, outcome.calls, started, asked, outcome.rewritten
            )
        return _answer(incoming, outcome.result, calls=_counted(outcome), seconds=clock() - started)

    async def add_to_day(
        incoming: Request,
        result: Result,
        calls,
        started: float,
        asked: request.Question,
        rewritten: str | None = None,
    ) -> None:
        """Add the question to its day's row within `write_within` seconds,
        and to the question log when it is on; or give the write up. Never
        fail the response (R-034, R-048, S-39, S-71)."""
        added = day_numbers.question(now().date(), result.kind, calls, seconds=clock() - started)
        if added is None:
            return
        if start["seconds"] is not None:
            added = dataclasses.replace(added, start_range=day_numbers.time_range(start["seconds"]))
            start["seconds"] = None
        entry = None
        if settings.question_log:
            entry = question_log.entry(
                at=now(),
                question=asked.question,
                rewritten=rewritten,
                result_kind=result.kind,
                result_text=result.text,
                cited_links=[citation.url for citation in result.citations],
                earlier_turns=len(asked.earlier_turns),
                index_version=settings.index_version,
            )

        def write() -> str | None:
            with store.opened() as opened:
                opened.add_question(added)
                if entry is None:
                    return None
                # The day's counts are written; a failed entry leaves them.
                try:
                    opened.log_question(entry)
                except Exception:  # noqa: BLE001 - its text may hold an address
                    return "failed"
                return "written"

        writing = asyncio.get_running_loop().run_in_executor(None, write)
        await asyncio.wait({writing}, timeout=write_within)
        if not writing.done():
            # The thread cannot be stopped: it may still write the day's row
            # and the entry after this, so "given_up" can count a write that
            # later succeeded. Telemetry under-counts such writes; the
            # response is never held for them.
            writing.add_done_callback(_discard)
            _note(incoming, day_numbers="given_up")
            if entry is not None:
                _note(incoming, question_log="given_up")
        elif writing.exception() is not None:
            _note(incoming, day_numbers="failed")
        else:
            _note(incoming, day_numbers="written")
            if entry is not None:
                _note(incoming, question_log=writing.result())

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
