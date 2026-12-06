"""The HTTP layer: the two requests of contract C-006.

Design task T-10 (docs/design.md, "Components", "The 60 seconds" and
"Deployment and operations"). SPEC.md R-011, R-012, R-015, R-027, R-031,
R-038, R-040, R-042, R-044 and the ready check's part of R-047.

    GET  /v1/ready
    POST /v1/questions

A question is checked before anything else is done with it, in this
order: where it is from and how it is declared (R-038); its size, before
it is read as JSON (R-011, S-26); its form and limits (R-011); the
visitor's address, from the one header the host sets (R-027). A request
refused by any of these has called no model and changed no count.

The pipeline runs in a worker thread, because platform's library is
synchronous and has no time limit. This layer has a result at second 58
at the latest, counted from the arrival of the request: the pipeline's,
or "unavailable". A call still in progress then cannot be stopped; it is
left to end and its result is discarded (R-042, S-19). An error the
pipeline does not turn into a result is "unavailable" too, and its text
is shown and logged nowhere (R-040; OPEN_QUESTIONS.md, OQ-056).

Building the application reads no store and calls nothing (R-024).

Not here, because their tasks wait on the database (T-11, T-12, T-14):
the day's numbers, the telemetry wrapper, the start-up checks, and the
program that reads the settings and starts the server. `server_options`
holds what that program must start the server with.
"""

import asyncio
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime

from portfolio_platform import models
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
# docs/design.md, "The 60 seconds": the result is in hand at second 58.
ANSWER_WITHIN_SECONDS = 58.0
# The host whose header carries the visitor's address (C-009, rule C009-22).
HOST = "railway"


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
        retrieve = retriever.retriever(store, settings.index_version, cutoff=settings.cutoff)

        def handle(asked: request.Question, address: str, started: float) -> Outcome:
            return pipeline.handle(
                asked.question,
                asked.earlier_turns,
                visitor_address=address,
                store=store,
                index_version=settings.index_version,
                retrieve=retrieve,
                suggestion=settings.suggestion,
                now=now(),
                started=started,
                clock=clock,
            )

    def ready(_: Request) -> JSONResponse:
        # Runs in a worker thread: the store is synchronous.
        try:
            is_ready = store.version_is_complete(settings.index_version)
            if is_ready:
                # At most once a day; the store leaves a day already noted (R-047).
                store.record_use(settings.index_version, now().date())
        except Exception:  # noqa: BLE001 - the database cannot be reached: not ready (S-20)
            is_ready = False
        return JSONResponse({"ready": is_ready}, status_code=200 if is_ready else 503)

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
            return _respond(refused.result())

        address = models.address_from_headers(incoming.headers, HOST)
        if address is None:
            return _respond(results.unavailable())

        loop = asyncio.get_running_loop()
        handling = loop.run_in_executor(None, handle, asked, address, started)
        left = max(0.0, answer_within - (clock() - started))
        await asyncio.wait({handling}, timeout=left)
        if not handling.done():
            # It cannot be stopped. Whatever it ends in is discarded, an
            # error included, and nothing more is done for this request.
            handling.add_done_callback(_discard)
            return _respond(results.unavailable())
        try:
            return _respond(handling.result().result)
        except Exception:  # noqa: BLE001 - shown as "unavailable", its text nowhere (R-040)
            return _respond(results.unavailable())

    return Starlette(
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
