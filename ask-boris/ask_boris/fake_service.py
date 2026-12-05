"""A fake of the service, for the site's tests.

Design task T-16; SPEC.md R-046. It answers the two requests of contract
C-006 with results chosen by the text of the question, so that the site's
"Ask" page can be tested against each of the seven results and both
answers of the ready check without the real service.

It is a program of its own:

    python -m ask_boris.fake_service --port 8787
    python -m ask_boris.fake_service --list

It calls no model and reaches nothing outside its own process: it listens
on the loopback address and builds its answers from `ask_boris.results`,
the same code the real service uses for the shape of a result. Nothing
else in this package imports it, so the deployed service holds no way to
ask for a chosen result.

Its form is still to be agreed with `site` (OPEN_QUESTIONS.md, OQ-045).

Which question brings which result is the table `QUESTIONS` below. Any
other question is answered. While the fake is set to not ready, the ready
check answers 503 and every question is `unavailable` (C-006, rule
C006-4). `POST /fake/ready` with `{"ready": true}` or `{"ready": false}`
sets that; it is the fake's own request and no part of C-006.
"""

import argparse
import json
import sys
from datetime import UTC, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from ask_boris import results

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


def result_for(question: str) -> results.Result:
    """The result the written list gives this question; any other is answered."""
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
        ready = self.server.ready
        self._send(200 if ready else 503, {"ready": ready})

    def do_POST(self) -> None:  # noqa: N802
        body = self._body()
        if self.path == "/fake/ready":
            if not isinstance(body, dict) or not isinstance(body.get("ready"), bool):
                self._send(400, {"error": 'send {"ready": true} or {"ready": false}'})
                return
            self.server.ready = body["ready"]
            self._send(200, {"ready": self.server.ready})
            return
        if self.path != "/v1/questions":
            self._send(404, {"error": "not found"})
            return
        if not isinstance(body, dict) or not isinstance(body.get("question"), str):
            result = results.invalid_request("The request was not valid.")
        elif not self.server.ready:
            result = results.unavailable()
        else:
            result = result_for(body["question"])
        self._send(result.http_status, result.to_json())

    def _body(self):
        try:
            length = int(self.headers.get("Content-Length") or 0)
            return json.loads(self.rfile.read(length) or b"null")
        except (ValueError, UnicodeDecodeError):
            return None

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
    ready: bool
    origin: str | None


def make_server(*, port: int, ready: bool = True, origin: str | None = None) -> _FakeServer:
    """A fake service on the loopback address. `port` 0 takes any free port.

    `origin` is the one origin whose pages a browser lets read the answers;
    with none given, no page is let in.
    """
    server = _FakeServer(("127.0.0.1", port), _Handler)
    server.ready = ready
    server.origin = origin
    return server


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m ask_boris.fake_service",
        description="A fake of the ask-boris service for the site's tests (contract C-006).",
    )
    parser.add_argument("--port", type=int, default=8787)
    parser.add_argument("--origin", help="the origin of the pages that may read the answers")
    parser.add_argument("--not-ready", action="store_true", help="start set to not ready")
    parser.add_argument("--list", action="store_true", help="print the written list and stop")
    args = parser.parse_args(argv)

    if args.list:
        print("Question text, and the result it brings:")
        for question, (kind, limit) in QUESTIONS.items():
            print(f"  {question!r}: {kind}" + (f" ({limit})" if limit else ""))
        print("Any other question: answered.")
        return 0

    server = make_server(port=args.port, ready=not args.not_ready, origin=args.origin)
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
