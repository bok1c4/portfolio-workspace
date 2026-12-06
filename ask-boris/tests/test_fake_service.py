"""The fake of the service, for the site's tests (design task T-16).

SPEC.md R-046: "a fake of the service, as a program of its own, that
returns each of the seven results and the answer of the ready check in
the form C-006 gives them." The form is still to be agreed with `site`
(OQ-045).

The fake listens on the loopback address only. These tests start it in
this process and talk to it there; nothing leaves the machine.
"""

import ast
import inspect
import json
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from ask_boris import fake_service, results

PACKAGE = Path(fake_service.__file__).resolve().parent


@pytest.fixture
def fake():
    server = fake_service.make_server(port=0)
    thread = threading.Thread(
        target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True
    )
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def _call(
    url: str,
    body: dict | None = None,
    method: str | None = None,
    *,
    content_type: str | None = "application/json",
    origin: str | None = None,
):
    data = None if body is None else json.dumps(body).encode("utf-8")
    request = urllib.request.Request(url, data=data, method=method)
    if data is not None and content_type is not None:
        request.add_header("Content-Type", content_type)
    if origin is not None:
        request.add_header("Origin", origin)
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            return response.status, json.loads(response.read()), response.headers
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read()), error.headers


def _ask(base: str, question: str):
    return _call(f"{base}/v1/questions", {"question": question})


# --- R-046, first criterion: each listed question brings its result ---------


def test_r046_the_written_list_names_every_one_of_the_seven_results():
    kinds = {kind for kind, _ in fake_service.QUESTIONS.values()}
    assert kinds == set(results.KINDS)
    # All three limits are on the list, since the page words each differently.
    limits = {limit for kind, limit in fake_service.QUESTIONS.values() if kind == "limit_reached"}
    assert limits == {"per_visitor", "per_question", "daily"}


@pytest.mark.parametrize("question", sorted(fake_service.QUESTIONS))
def test_r046_each_listed_question_brings_its_result_in_the_form_of_c006(fake, question):
    kind, limit = fake_service.QUESTIONS[question]
    status, body, _ = _ask(fake, question)
    expected_status = {
        "answered": 200,
        "does_not_know": 200,
        "declined": 200,
        "limit_reached": 429,
        "no_capacity": 503,
        "unavailable": 503,
        "invalid_request": 400,
    }[kind]
    assert status == expected_status
    assert body["result"] == kind
    assert set(body) == {
        "result",
        "text",
        "citations",
        "suggestion",
        "point_to_contact",
        "limit",
        "resets_at",
    }
    assert body["limit"] == limit
    assert bool(body["citations"]) == (kind == "answered")
    assert (body["suggestion"] is not None) == (kind == "declined")
    assert body["point_to_contact"] == (kind == "does_not_know")
    assert (body["resets_at"] is not None) == (limit in ("per_visitor", "daily"))


def test_r046_the_answered_result_has_a_mark_and_a_citation_with_every_field(fake):
    _, body, _ = _ask(fake, "fake: answered")
    assert "[1]" in body["text"]
    (citation,) = body["citations"]
    assert set(citation) == {"number", "title", "section", "kind", "url"}
    assert citation["number"] == 1
    assert citation["url"].startswith("https://")


def test_r046_any_other_question_is_answered(fake):
    status, body, _ = _ask(fake, "What is ask-boris?")
    assert status == 200 and body["result"] == "answered"


def test_r046_a_request_that_is_not_a_question_is_an_invalid_request(fake):
    status, body, _ = _call(f"{fake}/v1/questions", {"not_a_question": 1})
    assert status == 400 and body["result"] == "invalid_request"


# --- the fake refuses what the real service will refuse (R-011, R-038) ------
#
# "In the form C-006 gives them" (R-046): a page that sends a request the
# real service refuses must not pass its tests against the fake.


def test_r046_a_mistyped_question_of_the_list_is_refused_not_answered(fake):
    # Otherwise a typing mistake in the site's tests would bring "answered"
    # and the test would check the wrong result without anyone noticing.
    status, body, _ = _ask(fake, "fake: limit_reached per_vistor")
    assert status == 400 and body["result"] == "invalid_request"
    assert "--list" in body["text"]


def test_r046_r011_the_fake_refuses_a_question_over_the_limit_naming_the_limit(fake):
    status, body, _ = _ask(fake, "x" * 501)
    assert status == 400 and body["result"] == "invalid_request"
    assert "500 characters" in body["text"]


def test_r046_r011_the_fake_refuses_too_many_earlier_turns_and_unknown_fields(fake):
    turns = [{"role": "visitor", "text": "t"}] * 7
    status, body, _ = _call(
        f"{fake}/v1/questions", {"question": "fake: answered", "earlier_turns": turns}
    )
    assert status == 400 and body["result"] == "invalid_request"
    assert "6 earlier turns" in body["text"]
    status, body, _ = _call(f"{fake}/v1/questions", {"question": "fake: answered", "extra": 1})
    assert status == 400 and body["result"] == "invalid_request"


def test_r046_r011_the_fake_takes_a_question_with_earlier_turns_within_the_limits(fake):
    turns = [
        {"role": "visitor", "text": "What is ask-boris?"},
        {"role": "assistant", "text": "It answers questions [1]."},
    ]
    status, body, _ = _call(
        f"{fake}/v1/questions", {"question": "fake: does_not_know", "earlier_turns": turns}
    )
    assert status == 200 and body["result"] == "does_not_know"


def test_r046_r011_the_fake_answers_a_body_nested_too_deeply_with_invalid_request(fake):
    data = b"[" * 200_000
    call = urllib.request.Request(f"{fake}/v1/questions", data=data)
    call.add_header("Content-Type", "application/json")
    with pytest.raises(urllib.error.HTTPError) as refused:
        urllib.request.urlopen(call, timeout=5)
    assert refused.value.code == 400
    assert json.loads(refused.value.read())["result"] == "invalid_request"
    # And the fake still answers afterwards.
    status, body, _ = _ask(fake, "fake: answered")
    assert status == 200 and body["result"] == "answered"


@pytest.mark.parametrize("content_type", ["text/plain", None])
def test_r046_r038_the_fake_refuses_a_body_not_declared_as_json(fake, content_type):
    status, body, _ = _call(
        f"{fake}/v1/questions", {"question": "fake: answered"}, content_type=content_type
    )
    assert status == 400 and body["result"] == "invalid_request"


def test_r046_r038_given_an_origin_the_fake_refuses_a_question_from_any_other():
    server = fake_service.make_server(port=0, origin="http://localhost:3000")
    thread = threading.Thread(
        target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True
    )
    thread.start()
    url = f"http://127.0.0.1:{server.server_address[1]}/v1/questions"
    question = {"question": "fake: answered"}
    try:
        status, body, _ = _call(url, question, origin="http://localhost:3000")
        assert status == 200 and body["result"] == "answered"
        for origin in ("http://localhost:4000", None):
            status, body, _ = _call(url, question, origin=origin)
            assert status == 400 and body["result"] == "invalid_request"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_r046_with_no_origin_given_the_fake_does_not_check_where_a_question_is_from(fake):
    # Started without --origin, the fake serves tests that are not a page.
    status, body, _ = _call(
        f"{fake}/v1/questions", {"question": "fake: answered"}, origin="http://anywhere.example"
    )
    assert status == 200 and body["result"] == "answered"


def test_r046_the_list_can_be_printed_for_whoever_writes_the_sites_tests(capsys):
    assert fake_service.main(["--list"]) == 0
    printed = capsys.readouterr().out
    for question in fake_service.QUESTIONS:
        assert question in printed


# --- R-046, second criterion: the answer of the ready check (S-29) -----------


def test_r046_the_ready_check_answers_200_ready_true(fake):
    status, body, _ = _call(f"{fake}/v1/ready")
    assert (status, body) == (200, {"ready": True})


def test_r046_s29_the_fake_cannot_be_set_to_not_ready(fake, capsys):
    # C-006 version 0.5 has one answer of the ready check.
    status, _, _ = _call(f"{fake}/fake/ready", {"ready": False})
    assert status == 404
    assert _call(f"{fake}/v1/ready")[:2] == (200, {"ready": True})
    assert "ready" not in inspect.signature(fake_service.make_server).parameters
    with pytest.raises(SystemExit):
        fake_service.main(["--not-ready", "--list"])
    capsys.readouterr()


# --- what a page in a browser needs to reach the fake -----------------------


def test_r046_a_page_of_the_given_origin_may_read_the_fakes_answers():
    server = fake_service.make_server(port=0, origin="http://localhost:3000")
    thread = threading.Thread(
        target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True
    )
    thread.start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        _, _, headers = _call(
            f"{base}/v1/questions", {"question": "fake: answered"}, origin="http://localhost:3000"
        )
        assert headers["Access-Control-Allow-Origin"] == "http://localhost:3000"
        # A question sent as JSON makes a browser ask first.
        request = urllib.request.Request(f"{base}/v1/questions", method="OPTIONS")
        with urllib.request.urlopen(request, timeout=5) as response:
            assert response.status == 204
            assert response.headers["Access-Control-Allow-Origin"] == "http://localhost:3000"
            assert "Content-Type" in response.headers["Access-Control-Allow-Headers"]
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_r046_with_no_origin_given_no_page_is_let_in(fake):
    _, _, headers = _ask(fake, "fake: answered")
    assert headers["Access-Control-Allow-Origin"] is None


# --- R-046, third criterion: no model, nothing outside its own process ------


def _imports(path: Path) -> set[str]:
    found = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            found.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            found.add(node.module or "")
    return found


def test_r046_the_fake_imports_nothing_that_could_call_a_model_or_reach_out():
    allowed = {
        "argparse",
        "json",
        "math",
        "sys",
        "time",
        "datetime",
        "http.server",
        "ask_boris",
        "ask_boris.request",
        "ask_boris.results",
    }
    assert _imports(PACKAGE / "fake_service.py") <= allowed


def test_r046_s34_the_fake_needs_nothing_beyond_pythons_standard_library():
    # R-046, fifth criterion (S-34). The site's tests start it in another
    # repository (site SPEC.md, "The site's agreement to C-006", point 7).
    # Imported in a fresh interpreter with only this folder on the path,
    # every module it loads is the standard library's or this package's. `-S` leaves out the
    # machine's own site set-up, which is not the fake's.
    script = (
        "import sys; import ask_boris.fake_service; "
        "print('\\n'.join(sorted({m.split('.')[0] for m in sys.modules})))"
    )
    loaded = subprocess.run(
        [
            sys.executable,
            "-I",
            "-S",
            "-c",
            f"import sys; sys.path.insert(0, {str(PACKAGE.parent)!r}); " + script,
        ],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split()
    outside = {
        name
        for name in loaded
        if name not in sys.stdlib_module_names
        and name not in ("ask_boris", "__main__")
        and not name.startswith("_")
    }
    assert outside == set()


def test_r046_every_response_of_the_fake_is_readable_by_its_origin():
    server = fake_service.make_server(port=0, origin="http://localhost:3000")
    thread = threading.Thread(
        target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True
    )
    thread.start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        for question, status in [
            ("fake: limit_reached daily", 429),
            ("fake: unavailable", 503),
            ("fake: no_capacity", 503),
            ("fake: invalid_request", 400),
        ]:
            got, _, headers = _call(
                f"{base}/v1/questions", {"question": question}, origin="http://localhost:3000"
            )
            assert got == status
            assert headers["Access-Control-Allow-Origin"] == "http://localhost:3000"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


# --- R-046, sixth criterion: a delay for the ready check or questions (S-34) --


def _serving(server):
    thread = threading.Thread(
        target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True
    )
    thread.start()
    return f"http://127.0.0.1:{server.server_address[1]}", thread


def _stop(server, thread) -> None:
    server.shutdown()
    server.server_close()
    thread.join(timeout=5)


def _timed(call):
    started = time.monotonic()
    answer = call()
    return answer, time.monotonic() - started


def test_r046_s34_started_with_a_ready_delay_the_ready_check_answers_no_sooner():
    server = fake_service.make_server(port=0, ready_delay=0.4)
    base, thread = _serving(server)
    try:
        (status, body, _), took = _timed(lambda: _call(f"{base}/v1/ready"))
        assert (status, body) == (200, {"ready": True})
        assert took >= 0.4
        # Only the ready check waits.
        (status, _, _), took = _timed(lambda: _ask(base, "fake: answered"))
        assert status == 200
        assert took < 0.4
    finally:
        _stop(server, thread)


def test_r046_s34_started_with_a_question_delay_every_question_answers_no_sooner():
    server = fake_service.make_server(port=0, question_delay=0.4)
    base, thread = _serving(server)
    try:
        for question, status in [("fake: answered", 200), ("fake: unavailable", 503)]:
            (got, _, _), took = _timed(lambda q=question: _ask(base, q))
            assert got == status
            assert took >= 0.4
        # A refused question waits too: the page sees what it would see.
        (got, _, _), took = _timed(lambda: _call(f"{base}/v1/questions", {"wrong": 1}))
        assert got == 400
        assert took >= 0.4
        # Only questions wait.
        (got, _, _), took = _timed(lambda: _call(f"{base}/v1/ready"))
        assert got == 200
        assert took < 0.4
    finally:
        _stop(server, thread)


def test_r046_s34_without_a_delay_nothing_waits(fake):
    for call in (lambda: _call(f"{fake}/v1/ready"), lambda: _ask(fake, "fake: answered")):
        _, took = _timed(call)
        assert took < 0.4


def test_r046_s34_the_delays_are_given_when_the_fake_is_started(monkeypatch, capsys):
    made = {}

    class _Stopped:
        server_address = ("127.0.0.1", 0)

        def serve_forever(self):
            raise KeyboardInterrupt

        def server_close(self):
            pass

    def make_server(**given):
        made.update(given)
        return _Stopped()

    monkeypatch.setattr(fake_service, "make_server", make_server)
    argv = ["--port", "0", "--ready-delay", "2.5", "--question-delay", "8"]
    assert fake_service.main(argv) == 0
    assert made["ready_delay"] == 2.5
    assert made["question_delay"] == 8.0
    capsys.readouterr()


@pytest.mark.parametrize("option", ["--ready-delay", "--question-delay"])
@pytest.mark.parametrize("value", ["-1", "soon", "inf", "nan"])
def test_r046_s34_a_delay_is_a_finite_number_of_seconds_not_below_zero(option, value, capsys):
    with pytest.raises(SystemExit):
        fake_service.main([option, value, "--list"])
    capsys.readouterr()


def test_r046_the_fake_listens_on_the_loopback_address_only():
    server = fake_service.make_server(port=0)
    try:
        assert server.server_address[0] == "127.0.0.1"
    finally:
        server.server_close()


# --- R-046, fourth criterion: the service holds no way to choose a result ---


def test_r046_nothing_else_in_the_package_imports_the_fake_or_knows_its_questions():
    for path in PACKAGE.glob("*.py"):
        if path.name == "fake_service.py":
            continue
        source = path.read_text(encoding="utf-8")
        assert "fake_service" not in source, path.name
        for question in fake_service.QUESTIONS:
            assert question not in source, path.name
