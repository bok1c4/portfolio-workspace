"""A fake of the service, for the site's tests.

Design task T-16; SPEC.md R-046. It answers the two requests of contract
C-006 with results chosen by the text of the question, so that the site's
"Ask" page can be tested against each of the seven results and the
answer of the ready check without the real service.

It is a program of its own:

    python -m ask_boris.fake_service --port 8787
    python -m ask_boris.fake_service --port 8787 --ready-delay 5 --question-delay 20
    python -m ask_boris.fake_service --list

It needs nothing beyond Python's standard library (S-34). It calls no
model and reaches nothing outside its own process: it listens on the
loopback address and builds its answers from `ask_boris.results`,
the same code the real service uses for the shape of a result. Nothing
else in this package imports it, so the deployed service holds no way to
ask for a chosen result.

Its form is still to be agreed with `site` (OPEN_QUESTIONS.md, OQ-045).

Which question brings which result is the table `QUESTIONS` below. Any
other question is answered, except one that begins with "fake:" and is not
on the list: that is refused, so a typing mistake in a test cannot pass as
an answer. The ready check always answers 200 with `{"ready": true}`, as
the real service's does (C-006, rule C006-4; S-29).

Started with `--ready-delay N` or `--question-delay N`, it answers the
ready check, or every question, no sooner than N seconds after it arrived
(S-34), so that a page can be tested while the service wakes or works.
The browser's preliminary request is never delayed.

It refuses what the real service will refuse, with the same checks
(`ask_boris.request`; SPEC.md R-011 and R-038): a request that is not in
the form of C006-5 or is over its limits, a body not declared as JSON and,
when started with `--origin`, a question whose `Origin` is not that one.
Started without `--origin` it does not look at where a question is from.
"""

import argparse
import json
import math
import sys
import time
from datetime import UTC, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from ask_boris import request, results

# The written list (R-046): the exact question text, and the result it
# brings as its kind and, for a limit, which limit.
QUESTIONS: dict[str, tuple[str, str | None]] = {
    "fake: answered": ("answered", None),
    "fake: does_not_know": ("does_not_know", None),
    "fake: declined": ("declined", None),
    "fake: limit_reached per_visitor": ("limit_reached", "per_visitor"),
    "fake: limit_reached per_question": ("limit_reached", "per_question"),
    "fake: limit_reached daily": ("limit_reached", "daily"),
    "fake: no_capacity": ("no_capacity", None),
    "fake: unavailable": ("unavailable", None),
    "fake: invalid_request": ("invalid_request", None),
}

_SAMPLE_CITATION = results.Citation(
    number=1,
    title="Brief: ask-boris",
    section="Purpose",
    kind="repository",
    # A made-up version: the link has the form of a real one and opens nothing.
    url="https://github.com/bok1c4/portfolio-workspace/blob/"
    + "0" * 40
    + "/ask-boris/BRIEF.md#purpose",
)
_SAMPLE_ANSWER = (
    "This is a sample answer from the fake service: ask-boris answers questions "
    "about Boris's work, with citations [1]."
)
_SAMPLE_SUGGESTION = "What is ask-boris?"
_LIST_PREFIX = "fake:"


def result_for(question: str) -> results.Result:
    """The result the written list gives this question; any other is answered.

    A question that begins like one of the list and is not on it is refused.
    """
    if question not in QUESTIONS and question.startswith(_LIST_PREFIX):
        return results.invalid_request(
            "This question begins like one of the fake's list and is not on it; "
            "run the fake with --list to see the list."
        )
    kind, limit = QUESTIONS.get(question, ("answered", None))
    if kind == "answered":
        return results.answered(_SAMPLE_ANSWER, [_SAMPLE_CITATION])
    if kind == "does_not_know":
        return results.does_not_know()
    if kind == "declined":
        return results.declined("out_of_scope", suggestion=_SAMPLE_SUGGESTION)
    if kind == "limit_reached":
        return results.limit_reached(limit, now=datetime.now(UTC))
    if kind == "no_capacity":
        return results.no_capacity()
    if kind == "unavailable":
        return results.unavailable()
    return results.invalid_request("The request was not valid.")


class _Handler(BaseHTTPRequestHandler):
    server: "_FakeServer"

    def log_message(self, format, *args) -> None:  # noqa: A002 - the base class's name
        """Nothing is logged: a question's text must not be written anywhere."""

    def do_OPTIONS(self) -> None:  # noqa: N802 - the base class's naming
        self.send_response(204)
        self._cors()
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self) -> None:  # noqa: N802
        if self.path != "/v1/ready":
            self._send(404, {"error": "not found"})
            return
        self._wait(self.server.ready_delay)
        self._send(200, {"ready": True})

    def do_POST(self) -> None:  # noqa: N802
        arrived = time.monotonic()
        raw = self._raw_body()
        if self.path != "/v1/questions":
            self._send(404, {"error": "not found"})
            return
        try:
            # With no origin given the fake checks only how the body is declared.
            origin = self.headers.get("Origin") if self.server.origin else ""
            request.check_where_from(
                origin, self.headers.get("Content-Type"), [self.server.origin or ""]
            )
            asked = request.parse(raw)
        except request.InvalidRequest as refused:
            result = refused.result()
        else:
            result = result_for(asked.question)
        self._wait(self.server.question_delay, since=arrived)
        self._send(result.http_status, result.to_json())

    def _wait(self, delay: float, *, since: float | None = None) -> None:
        """Wait until `delay` seconds have passed since the request arrived."""
        if delay > 0:
            start = time.monotonic() if since is None else since
            time.sleep(max(0.0, start + delay - time.monotonic()))

    def _raw_body(self) -> bytes:
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            return b""
        return self.rfile.read(length) if length > 0 else b""

    def _cors(self) -> None:
        if self.server.origin:
            self.send_header("Access-Control-Allow-Origin", self.server.origin)

    def _send(self, status: int, body: dict) -> None:
        data = json.dumps(body).encode("utf-8")
        self.send_response(status)
        self._cors()
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


class _FakeServer(ThreadingHTTPServer):
    origin: str | None
    ready_delay: float
    question_delay: float


def make_server(
    *,
    port: int,
    origin: str | None = None,
    ready_delay: float = 0.0,
    question_delay: float = 0.0,
) -> _FakeServer:
    """A fake service on the loopback address. `port` 0 takes any free port.

    `origin` is the one origin whose pages a browser lets read the answers,
    and the only one a question is taken from. With none given, no page is
    let in and the fake does not look at where a question is from.

    `ready_delay` and `question_delay` are the seconds the ready check and
    every question wait, counted from their arrival, before they are
    answered (S-34).
    """
    server = _FakeServer(("127.0.0.1", port), _Handler)
    server.origin = origin
    server.ready_delay = ready_delay
    server.question_delay = question_delay
    return server


def _seconds(text: str) -> float:
    try:
        seconds = float(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"not a number of seconds: {text!r}") from None
    if not math.isfinite(seconds) or seconds < 0:
        raise argparse.ArgumentTypeError(f"a delay is a finite number not below zero: {text!r}")
    return seconds


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m ask_boris.fake_service",
        description="A fake of the ask-boris service for the site's tests (contract C-006).",
    )
    parser.add_argument("--port", type=int, default=8787)
    parser.add_argument(
        "--origin", help="the one origin of the pages that may ask and read the answers"
    )
    parser.add_argument(
        "--ready-delay",
        type=_seconds,
        default=0.0,
        metavar="SECONDS",
        help="answer the ready check no sooner than this many seconds after it arrives",
    )
    parser.add_argument(
        "--question-delay",
        type=_seconds,
        default=0.0,
        metavar="SECONDS",
        help="answer every question no sooner than this many seconds after it arrives",
    )
    parser.add_argument("--list", action="store_true", help="print the written list and stop")
    args = parser.parse_args(argv)

    if args.list:
        print("Question text, and the result it brings:")
        for question, (kind, limit) in QUESTIONS.items():
            print(f"  {question!r}: {kind}" + (f" ({limit})" if limit else ""))
        print("Any other question: answered.")
        return 0

    server = make_server(
        port=args.port,
        origin=args.origin,
        ready_delay=args.ready_delay,
        question_delay=args.question_delay,
    )
    print(f"fake ask-boris service on http://127.0.0.1:{server.server_address[1]}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
