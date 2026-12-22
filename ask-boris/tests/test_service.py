"""The HTTP layer (design task T-10).

docs/design.md, "Components", "A question" ("The 60 seconds") and
"Deployment and operations"; contract C-006. SPEC.md R-011, R-012, R-015,
R-024, R-026, R-027, R-028, R-031, R-038, R-040, R-042, R-044, R-047, as
amended by S-29 to S-31.

The application is called as a server would call it, in this process: no
port is opened. Most tests give it a scripted handling of a question; the
last ones run the real pipeline and retriever through platform's library
against platform's fakes (contract C-009). The index is the in-memory
store. Every text is made up for the test.
"""

import asyncio
import dataclasses
import gc
import json
import logging
import threading
import time
from datetime import UTC, date, datetime, timedelta

import pytest
import uvicorn
from model_answers import as_json, wants_json
from portfolio_platform import models
from portfolio_platform_fakes.gateway import Step
from portfolio_platform_fakes.model_access import ModelAccessFakes

from ask_boris import chunker, question_log, request, results, service
from ask_boris.chunker import Source
from ask_boris.pipeline import Outcome
from ask_boris.store import InMemoryStore, StoreUnreachable

NOW = datetime(2026, 12, 6, 12, 0, tzinfo=UTC)
MODEL = models.EMBEDDING_MODEL
VERSION = "v1"
SITE = "https://site.example"
ADDRESS = "203.0.113.7"  # an address reserved for documentation
QUESTIONS = "/v1/questions"
READY = "/v1/ready"
BIG_SHARE = {"share.workers-ai": 10_000}
SETTINGS = service.Settings(
    origins=(SITE,), index_version=VERSION, cutoff=3.0, suggestion="What is ask-boris?"
)


def _passage(n: int, body: str):
    source = Source(
        kind="repository",
        repository="bok1c4/portfolio-workspace",
        commit="a" * 40,
        path=f"docs/doc{n}.md",
        text=f"# Document {n}\n\n## Part\n\n{body}\n",
    )
    return chunker.chunk(source)[0]


P1 = _passage(1, "The service runs on Railway.")


def _store(complete: bool = True, vector=(1.0, 0.0)) -> InMemoryStore:
    store = InMemoryStore(now=lambda: NOW)
    store.add_embeddings(MODEL, {P1.text_hash: vector})
    store.write_version(VERSION, MODEL, [P1])
    if complete:
        store.complete_version(VERSION, units=1.0, at=NOW)
    return store


class Handling:
    """Stands in for the pipeline: records what it was asked, returns one result."""

    def __init__(self, result=None, error: Exception | None = None, wait=None, calls=(), **outcome):
        self.result = result or results.does_not_know()
        self.error = error
        self.wait = wait
        # The calls it answers with, listed as the pipeline lists them (T-11).
        self.calls = list(calls)
        self.outcome = outcome
        self.asked: list[tuple[request.Question, str, float]] = []
        self.ended = threading.Event()

    def __call__(self, asked, address, started):
        self.asked.append((asked, address, started))
        listed = service.ANSWERED_CALLS.get()
        try:
            listed.extend(self.calls)
            if self.wait is not None:
                self.wait.wait(10)
            if self.error:
                raise self.error
            return Outcome(self.result, listed, **self.outcome)
        finally:
            self.ended.set()


class Answer:
    def __init__(self, messages, received: int, sent_at=()):
        (start,) = [m for m in messages if m["type"] == "http.response.start"]
        self.bodies = [m for m in messages if m["type"] == "http.response.body"]
        self.status = start["status"]
        self.headers = {k.decode().lower(): v.decode() for k, v in start["headers"]}
        self.body = b"".join(m.get("body", b"") for m in self.bodies)
        self.received = received  # how many parts of the request body were read
        # When the response's last part was sent, by the monotonic clock.
        self.sent_at = sent_at[-1] if sent_at else None

    @property
    def json(self):
        return json.loads(self.body)


def _call(
    app, method, path, *, headers=None, chunks=(b"",), client=("198.51.100.9", 4000), late=None
):
    """One request, as a server hands it to the application (ASGI).

    `late` is a handling that is still running when the response is sent:
    it is let go once the response's body has been sent, and the
    application, which waits for it before it returns, is awaited, with the
    server's loop still alive, as it is in service.
    """
    parts = [
        {"type": "http.request", "body": chunk, "more_body": n < len(chunks) - 1}
        for n, chunk in enumerate(chunks)
    ]
    sent, received, sent_at = [], 0, []

    async def receive():
        nonlocal received
        if received < len(parts):
            received += 1
            return parts[received - 1]
        await asyncio.Event().wait()  # the visitor stays connected

    async def send(message):
        sent.append(message)
        sent_at.append(time.monotonic())
        if late is not None and message["type"] == "http.response.body":
            if not message.get("more_body"):
                late.wait.set()

    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": method,
        "scheme": "https",
        "path": path,
        "raw_path": path.encode(),
        "query_string": b"",
        "root_path": "",
        "headers": [(k.lower().encode(), v.encode()) for k, v in (headers or {}).items()],
        "client": client,
        "server": ("service.example", 443),
    }

    async def run():
        await app(scope, receive, send)
        if late is not None:
            assert late.ended.is_set(), "the application returned before the late call ended"
            await asyncio.sleep(0.05)

    asyncio.run(asyncio.wait_for(run(), timeout=20))
    return Answer(sent, received, sent_at)


def _app(handling=None, store=None, **changes):
    options = {"handle": handling or Handling(), "now": lambda: NOW}
    options.update(changes)
    return service.create_app(store if store is not None else _store(), SETTINGS, **options)


def _headers(**changes):
    headers = {"Origin": SITE, "Content-Type": "application/json", "X-Real-Ip": ADDRESS}
    headers.update(changes)
    return {k: v for k, v in headers.items() if v is not None}


def _body(question="How is it hosted?", **more) -> bytes:
    return json.dumps({"question": question, **more}).encode()


def _ask(app, body=None, *, headers=None, **more):
    chunks = more.pop("chunks", (body if body is not None else _body(),))
    return _call(app, "POST", QUESTIONS, headers=headers or _headers(), chunks=chunks, **more)


# --- R-038: a request from elsewhere is refused before anything else --------


@pytest.mark.parametrize(
    "headers",
    [
        _headers(Origin="https://other.example"),
        _headers(Origin=None),
        _headers(Origin=SITE + ":8443"),
        _headers(**{"Content-Type": "text/plain"}),
        _headers(**{"Content-Type": None}),
    ],
    ids=["another origin", "no origin", "another port", "not JSON", "no content type"],
)
def test_r038_a_question_from_elsewhere_or_not_declared_as_json_is_refused(headers):
    handling = Handling()
    answer = _ask(_app(handling), headers=headers)
    assert answer.status == 400
    assert answer.json["result"] == "invalid_request"
    assert handling.asked == []
    # Refused before anything else: the body was not even read.
    assert answer.received == 0


def test_r038_a_question_from_a_page_of_the_site_declared_as_json_is_handled():
    handling = Handling()
    answer = _ask(
        _app(handling), headers=_headers(**{"Content-Type": "application/json; charset=utf-8"})
    )
    assert answer.status == 200 and answer.json["result"] == "does_not_know"
    (asked,) = handling.asked
    assert asked[0] == request.Question(question="How is it hosted?")


# --- R-031: only a page of the site may read a result ------------------------


def test_r031_a_browser_may_read_a_result_sent_to_a_page_of_the_site():
    answer = _ask(_app())
    assert answer.headers["access-control-allow-origin"] == SITE
    ready = _call(_app(), "GET", READY, headers={"Origin": SITE})
    assert ready.headers["access-control-allow-origin"] == SITE


@pytest.mark.parametrize(
    ("handling", "body", "status"),
    [
        (Handling(), _body("q" * 501), 400),
        (Handling(results.limit_reached("daily", now=NOW)), None, 429),
        (Handling(results.unavailable()), None, 503),
        (Handling(results.no_capacity()), None, 503),
        (Handling(error=RuntimeError("fault")), None, 503),
    ],
    ids=["invalid request", "limit reached", "unavailable", "no capacity", "an error"],
)
def test_r031_a_page_of_the_site_may_read_every_response_whatever_its_status(
    handling, body, status
):
    # The site's point 1 on C-006 (site SPEC.md, "The site's agreement to
    # C-006"): without the permission a browser hides an error's body too,
    # and the page could not tell "limit reached" from "cannot be reached".
    answer = _ask(_app(handling), body)
    assert answer.status == status
    assert answer.headers["access-control-allow-origin"] == SITE
    assert answer.json["result"]


def test_r031_a_refusal_for_another_origin_is_not_readable_by_that_origin():
    answer = _ask(_app(), headers=_headers(Origin="https://other.example"))
    assert answer.status == 400
    assert "access-control-allow-origin" not in answer.headers


def test_r031_a_browser_may_not_read_a_result_sent_to_any_other_origin():
    other = "https://other.example"
    answer = _ask(_app(), headers=_headers(Origin=other))
    assert "access-control-allow-origin" not in answer.headers
    ready = _call(_app(), "GET", READY, headers={"Origin": other})
    assert "access-control-allow-origin" not in ready.headers


def _preflight(origin):
    headers = {
        "Origin": origin,
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "content-type",
    }
    return _call(_app(), "OPTIONS", QUESTIONS, headers=headers)


def test_r031_a_browsers_question_before_the_question_is_allowed_for_the_site_only():
    # A browser asks first whether a JSON question may be sent from its page.
    allowed = _preflight(SITE)
    assert allowed.status == 200
    assert allowed.headers["access-control-allow-origin"] == SITE
    assert "POST" in allowed.headers["access-control-allow-methods"]
    refused = _preflight("https://other.example")
    assert refused.status == 400
    assert "access-control-allow-origin" not in refused.headers


def test_r031_no_cookie_is_set_and_no_credentials_are_allowed():
    # C006-2: the service sets no cookie and the page sends no credentials.
    for answer in (_ask(_app()), _preflight(SITE), _call(_app(), "GET", READY)):
        assert "set-cookie" not in answer.headers
        assert "access-control-allow-credentials" not in answer.headers


# --- R-011: bounded input -----------------------------------------------------


def test_r011_a_body_declared_larger_than_64_kib_is_refused_without_being_read():
    handling = Handling()
    body = b" " * (service.MAX_BODY_BYTES + 1)
    answer = _ask(_app(handling), body, headers=_headers(**{"Content-Length": str(len(body))}))
    assert answer.status == 400 and answer.json["result"] == "invalid_request"
    assert "65,536" in answer.json["text"]
    assert answer.received == 0 and handling.asked == []


def test_r011_a_body_that_turns_out_larger_than_64_kib_is_not_read_as_json(monkeypatch):
    def never(body):
        raise AssertionError("the body was read as JSON")

    monkeypatch.setattr(request, "parse", never)
    handling = Handling()
    # Sent in parts with no length declared: it is refused once it is too
    # long, and the parts that follow are not read.
    chunks = tuple(b"x" * 30_000 for _ in range(5))
    answer = _ask(_app(handling), chunks=chunks)
    assert answer.status == 400 and answer.json["result"] == "invalid_request"
    assert answer.received == 3 and handling.asked == []


def test_r011_a_body_of_exactly_64_kib_is_within_the_limit():
    handling = Handling()
    body = _body()
    body += b" " * (service.MAX_BODY_BYTES - len(body))
    answer = _ask(_app(handling), body, headers=_headers(**{"Content-Length": str(len(body))}))
    assert answer.status == 200 and len(handling.asked) == 1


def test_r011_a_length_that_is_not_a_number_is_refused():
    handling = Handling()
    answer = _ask(_app(handling), headers=_headers(**{"Content-Length": "many"}))
    assert answer.status == 400 and handling.asked == []


@pytest.mark.parametrize(
    ("body", "names"),
    [
        (_body("q" * 501), "500"),
        (_body(earlier_turns=[{"role": "visitor", "text": "t"}] * 7), "6"),
        (_body(earlier_turns=[{"role": "visitor", "text": "t" * 4001}]), "4,000"),
        (_body("   "), "empty"),
        (b"{not json", "JSON"),
        (_body(visitor="me"), "field"),
    ],
    ids=["long question", "too many turns", "long turns", "empty", "not JSON", "unknown field"],
)
def test_r011_a_request_over_a_limit_is_refused_and_names_the_limit(body, names):
    handling = Handling()
    answer = _ask(_app(handling), body)
    assert answer.status == 400 and answer.json["result"] == "invalid_request"
    assert names in answer.json["text"]
    assert handling.asked == []


def test_r011_earlier_turns_within_the_limits_reach_the_handling():
    handling = Handling()
    turns = [
        {"role": "visitor", "text": "What is it?"},
        {"role": "assistant", "text": "A service."},
    ]
    _ask(_app(handling), _body("And where?", earlier_turns=turns))
    asked = handling.asked[0][0]
    assert [(t.role, t.text) for t in asked.earlier_turns] == [
        ("visitor", "What is it?"),
        ("assistant", "A service."),
    ]


# --- R-027: the visitor's address ---------------------------------------------


def test_r027_the_address_is_the_one_in_the_header_the_host_sets():
    handling = Handling()
    headers = _headers(
        **{
            "X-Forwarded-For": "192.0.2.1",
            "Forwarded": "for=192.0.2.2",
            "True-Client-Ip": "192.0.2.3",
            "Cf-Connecting-Ip": "192.0.2.4",
        }
    )
    _ask(_app(handling), headers=headers, client=("192.0.2.5", 4000))
    assert handling.asked[0][1] == ADDRESS


def test_r027_with_no_readable_address_the_result_is_unavailable_and_nothing_is_asked():
    handling = Handling()
    headers = _headers(**{"X-Real-Ip": None, "X-Forwarded-For": "192.0.2.1"})
    answer = _ask(_app(handling), headers=headers, client=("192.0.2.5", 4000))
    assert answer.status == 503 and answer.json["result"] == "unavailable"
    assert handling.asked == []


def test_r027_the_server_trusts_no_forwarding_header_and_r044_writes_no_access_log():
    config = uvicorn.Config(_app(), **service.server_options())
    assert config.proxy_headers is False
    assert config.access_log is False


# --- R-012 and C006-8: a whole result, with its status ------------------------

_CITATION = results.Citation(
    number=1, title="Document 1", section="Part", kind="repository", url=P1.url
)


@pytest.mark.parametrize(
    ("result", "status"),
    [
        (results.answered("It runs on Railway [1].", [_CITATION]), 200),
        (results.does_not_know(), 200),
        (results.declined("out_of_scope", suggestion="What is ask-boris?"), 200),
        (results.limit_reached("per_visitor", now=NOW), 429),
        (results.limit_reached("per_question", now=NOW), 429),
        (results.limit_reached("daily", now=NOW), 429),
        (results.no_capacity(), 503),
        (results.unavailable(), 503),
    ],
    ids=lambda value: getattr(value, "kind", None),
)
def test_r012_each_result_is_sent_whole_with_its_status_and_every_field(result, status):
    answer = _ask(_app(Handling(result)))
    assert answer.status == status
    assert answer.json == result.to_json()
    assert set(answer.json) == {
        "result",
        "text",
        "citations",
        "suggestion",
        "point_to_contact",
        "limit",
        "resets_at",
    }
    assert answer.headers["content-type"] == "application/json"
    # One body, complete, and nothing after it.
    (body,) = answer.bodies
    assert not body.get("more_body", False)


# --- R-042: a question ends within 60 seconds ---------------------------------


def test_r042_s39_the_http_layer_has_its_result_at_second_55_at_the_latest():
    # Five seconds are left for the write of the day's counts, its
    # connection included (C-011, rule C011-13).
    assert service.ANSWER_WITHIN_SECONDS == 55.0


def test_r042_a_question_not_answered_in_time_is_unavailable_and_nothing_follows():
    handling = Handling(results.answered("Late [1].", [_CITATION]), wait=threading.Event())
    answer = _ask(_app(handling, answer_within=0.05), late=handling)
    assert answer.status == 503 and answer.json["result"] == "unavailable"
    # The late answer came after the response and was discarded.
    (body,) = answer.bodies
    assert b"Late" not in answer.body and not body.get("more_body", False)


def test_r042_the_time_runs_from_the_arrival_of_the_request():
    # The clock reads 0 when the request arrives and 55 once its body is
    # read: nothing is left to wait, though the full time was allowed.
    readings = iter([0.0, 55.0])
    handling = Handling(wait=threading.Event())
    answer = _ask(_app(handling, clock=lambda: next(readings, 55.0)), late=handling)
    assert answer.json["result"] == "unavailable"
    # The handling was told when the request arrived, for its own deadline.
    assert handling.asked[0][2] == 0.0


def test_r042_a_question_answered_in_time_is_not_held_back():
    answer = _ask(_app(Handling(results.no_capacity())))
    assert answer.json["result"] == "no_capacity"


# --- R-040: a failure shows as unavailable, without its text ------------------


def test_r040_an_unexpected_error_in_the_handling_is_unavailable_and_shows_nothing(caplog):
    # OPEN_QUESTIONS.md, OQ-056: an error that is not one of platform's
    # library's leaves the pipeline uncaught.
    handling = Handling(error=RuntimeError("marker-of-the-error"))
    with caplog.at_level(logging.DEBUG):
        answer = _ask(_app(handling), _body("marker-of-the-question"))
    assert answer.status == 503 and answer.json == results.unavailable().to_json()
    assert "marker-of-the-error" not in answer.body.decode()
    assert "marker-of-the-error" not in caplog.text
    assert "marker-of-the-question" not in caplog.text


def test_r040_an_error_after_a_forced_response_is_not_logged_either(caplog):
    handling = Handling(error=RuntimeError("marker-of-the-late-error"), wait=threading.Event())
    with caplog.at_level(logging.DEBUG):
        answer = _ask(_app(handling, answer_within=0.05), late=handling)
        gc.collect()
    assert answer.json["result"] == "unavailable"
    assert "marker-of-the-late-error" not in caplog.text


# --- R-015: the ready check ---------------------------------------------------


class Untouchable:
    """A store that fails the test if anything is asked of it."""

    def __getattr__(self, name):
        raise AssertionError(f"the store was used: {name}")


def test_r015_the_ready_check_answers_that_the_service_is_ready():
    handling = Handling()
    answer = _call(_app(handling), "GET", READY)
    assert answer.status == 200 and answer.json == {"ready": True}
    assert handling.asked == []


def test_r015_s29_the_ready_check_opens_no_database_connection():
    # Whatever the state of the index: the ready check does not look (S-29).
    answer = _call(_app(store=Untouchable()), "GET", READY)
    assert answer.status == 200 and answer.json == {"ready": True}


def test_r015_the_ready_check_calls_no_model_and_counts_nothing():
    with ModelAccessFakes("production", limits=BIG_SHARE) as fakes:
        app = service.create_app(Untouchable(), SETTINGS, now=lambda: NOW)
        assert _call(app, "GET", READY).status == 200
        assert fakes.gateway.requests == []
        assert fakes.store.store.dump()["questions"] == []


# --- R-024: nothing happens except while handling a request -------------------


def test_r024_building_the_application_reads_no_store_and_calls_nothing():
    with ModelAccessFakes("production", limits=BIG_SHARE) as fakes:
        service.create_app(Untouchable(), SETTINGS)
        assert fakes.gateway.requests == []


# --- through platform's library: the real pipeline and retriever --------------


def _scripted_gateway(fakes, *texts):
    """Makes the fake gateway answer the text calls with these texts, in order."""
    left = list(texts)

    def before(recorded):
        if recorded.path.endswith("/chat/completions") and left:
            text = left.pop(0)
            # A call that asks for JSON is answered in JSON (S-49).
            fakes.gateway.workers_ai = Step(
                text=as_json(text) if wants_json(recorded.body) else text
            )

    fakes.gateway.on_request = before


def _real_app(fakes):
    """The application as it is in service, on a store the fake's embeddings fit."""
    (vector,) = models.embed(["anything"]).vectors
    fakes.gateway.clear()
    return service.create_app(_store(vector=vector), SETTINGS, now=lambda: NOW)


def test_r028_one_request_counts_one_question_and_two_count_two():
    with ModelAccessFakes("production", limits=BIG_SHARE) as fakes:
        app = _real_app(fakes)
        _scripted_gateway(fakes, "QUERY Where does it run?", "It runs on Railway [1].")
        first = _ask(app)
        assert first.status == 200 and first.json["result"] == "answered"
        assert first.json["citations"][0]["url"] == P1.url
        assert len(fakes.gateway.chat_requests()) == 2
        assert len(fakes.store.store.dump()["questions"]) == 1
        _scripted_gateway(fakes, "QUERY Where does it run?", "It runs on Railway [1].")
        _ask(app)
        assert len(fakes.store.store.dump()["questions"]) == 2


def test_r011_an_invalid_request_calls_no_model_and_changes_no_count():
    with ModelAccessFakes("production", limits=BIG_SHARE) as fakes:
        app = _real_app(fakes)
        assert _ask(app, _body("q" * 501)).status == 400
        assert _ask(app, headers=_headers(Origin="https://other.example")).status == 400
        assert fakes.gateway.requests == []
        assert fakes.store.store.dump()["questions"] == []


def test_r027_without_an_address_no_model_is_called_and_no_count_changes():
    with ModelAccessFakes("production", limits=BIG_SHARE) as fakes:
        app = _real_app(fakes)
        assert _ask(app, headers=_headers(**{"X-Real-Ip": None})).status == 503
        assert fakes.gateway.requests == []
        assert fakes.store.store.dump()["questions"] == []


def test_r040_s30_a_question_while_the_index_lacks_the_version_is_unavailable_after_one_call():
    with ModelAccessFakes("production", limits=BIG_SHARE) as fakes:
        app = service.create_app(_store(complete=False), SETTINGS, now=lambda: NOW)
        _scripted_gateway(fakes, "QUERY Where does it run?", "never asked")
        answer = _ask(app)
        assert answer.status == 503 and answer.json["result"] == "unavailable"
        # The first call was made and is counted; the answering call is not made.
        assert len(fakes.gateway.chat_requests()) == 1
        assert len(fakes.store.store.dump()["questions"]) == 1


def test_r040_s30_a_question_a_limit_refuses_opens_no_database_connection():
    limits = {**BIG_SHARE, "visitor.limit": 0}
    with ModelAccessFakes("production", limits=limits):
        app = service.create_app(Untouchable(), SETTINGS, now=lambda: NOW)
        answer = _ask(app)
    assert answer.status == 429 and answer.json["result"] == "limit_reached"


def test_r040_s30_a_declined_question_opens_no_database_connection():
    with ModelAccessFakes("production", limits=BIG_SHARE) as fakes:
        app = service.create_app(Untouchable(), SETTINGS, now=lambda: NOW)
        _scripted_gateway(fakes, "DECLINE out_of_scope")
        answer = _ask(app)
    assert answer.status == 200 and answer.json["result"] == "declined"


def test_r047_s31_an_answered_question_records_the_day_its_version_was_used():
    with ModelAccessFakes("production", limits=BIG_SHARE) as fakes:
        (vector,) = models.embed(["anything"]).vectors
        store = _store(vector=vector)
        app = service.create_app(store, SETTINGS, now=lambda: NOW)
        _scripted_gateway(fakes, "QUERY Where does it run?", "It runs on Railway [1].")
        assert _ask(app).json["result"] == "answered"
    assert [record.last_used for record in store.versions()] == [date(2026, 12, 6)]


def test_r026_a_follow_up_sent_with_no_earlier_turns_holds_nothing_of_the_first():
    with ModelAccessFakes("production", limits=BIG_SHARE) as fakes:
        app = _real_app(fakes)
        _scripted_gateway(fakes, "QUERY first", "It runs on Railway [1].")
        _ask(app, _body("A question with marker-of-the-first-visit in it."))
        fakes.gateway.clear()
        _scripted_gateway(fakes, "QUERY second", "It runs on Railway [1].")
        second = _ask(app, _body("And what about it?"))
        sent = json.dumps([recorded.body for recorded in fakes.gateway.requests])
    assert "marker-of-the-first-visit" not in sent
    assert "marker-of-the-first-visit" not in second.body.decode()


def test_r026_r044_neither_the_text_nor_the_address_is_logged(caplog, capfd):
    with caplog.at_level(logging.DEBUG), ModelAccessFakes("production", limits=BIG_SHARE) as fakes:
        app = _real_app(fakes)
        _scripted_gateway(fakes, "QUERY Where does it run?", "It runs on Railway [1].")
        turns = [{"role": "visitor", "text": "marker-of-a-turn"}]
        answer = _ask(app, _body("marker-of-the-question", earlier_turns=turns))
        assert answer.json["result"] == "answered"
    printed = "".join(capfd.readouterr())
    for marker in ("marker-of-the-question", "marker-of-a-turn", ADDRESS):
        assert marker not in caplog.text
        assert marker not in printed


# --- T-11: the day's numbers (R-034; S-32, S-39, S-23) ---------------------------------

TEXT_CALL = {
    "kind": "text",
    "provider": "workers-ai",
    "fell_back": False,
    "allowance_amount": 6.0,
    "allowance_measure": "workers_ai.unit",
}


def _written(store):
    with store.opened() as opened:
        return {(r.day, r.kind): r for r in opened.day_rows() if r.count}


def test_r034_a_question_with_an_answered_call_is_added_to_its_day():
    store = _store()
    _ask(_app(Handling(results.does_not_know(), calls=[TEXT_CALL]), store=store))
    rows = _written(store)
    row = rows[(NOW.date(), "does_not_know")]
    assert row.count == 1 and row.counted_calls == 1 and row.units == 6.0
    assert sum(row.time_ranges) == 1


def test_r034_s32_a_question_with_no_answered_call_adds_nothing():
    store = _store()
    _ask(_app(Handling(results.unavailable()), store=store))
    assert _written(store) == {}


def test_r034_s23_a_refused_request_adds_nothing():
    store = _store()
    handling = Handling(calls=[TEXT_CALL])
    _ask(_app(handling, store=store), headers=_headers(Origin="https://other.example"))
    assert _written(store) == {}


def test_r034_a_question_the_database_failed_is_not_written():
    store = _store()
    handling = Handling(results.unavailable(), calls=[TEXT_CALL], database_failed=True)
    _ask(_app(handling, store=store))
    assert _written(store) == {}


def test_r034_s39_a_forced_response_counts_unavailable_with_the_calls_known_then():
    store = _store()
    handling = Handling(results.does_not_know(), wait=threading.Event(), calls=[TEXT_CALL])
    answer = _ask(_app(handling, store=store, answer_within=0.05), late=handling)
    assert answer.json["result"] == "unavailable"
    row = _written(store)[(NOW.date(), "unavailable")]
    assert row.count == 1 and row.counted_calls == 1


class _SlowStore:
    """A store whose write of the day's counts takes longer than allowed."""

    def __init__(self, inner, seconds):
        self.inner, self.seconds = inner, seconds

    def __getattr__(self, name):
        return getattr(self.inner, name)

    def opened(self):
        return self

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def add_question(self, question):
        time.sleep(self.seconds)
        raise AssertionError("not reached in the test's time")


def test_r034_s39_a_slow_write_is_given_up_and_the_response_is_not_held_back():
    slow = _SlowStore(_store(), seconds=2.0)
    handling = Handling(results.does_not_know(), calls=[TEXT_CALL])
    app = _app(handling, store=slow, write_within=0.1)
    started = time.monotonic()
    answer = _ask(app)
    assert answer.status == 200
    # Sent while the write was still running (it takes 2 seconds).
    assert answer.sent_at - started < 1.5


class _FailingStore(_SlowStore):
    def add_question(self, question):
        raise StoreUnreachable("the database cannot be reached")


def test_r034_a_failed_write_is_given_up_and_the_result_still_sent():
    handling = Handling(results.does_not_know(), calls=[TEXT_CALL])
    app = _app(handling, store=_FailingStore(_store(), 0))
    answer = _ask(app)
    assert answer.status == 200 and answer.json["result"] == "does_not_know"


def test_r043_the_start_time_is_added_with_the_first_question_written_after_a_ready_check():
    store = _store()
    clock = iter([100.0 + n for n in range(100)]).__next__
    app = _app(
        Handling(results.does_not_know(), calls=[TEXT_CALL]),
        store=store,
        clock=clock,
        process_started=95.0,
    )
    _call(app, "GET", READY, headers=_headers())
    _ask(app)
    _ask(app)
    row = _written(store)[(NOW.date(), "does_not_know")]
    assert row.count == 2
    assert sum(row.start_ranges) == 1


# --- T-22: the question log (R-026, R-044, R-048; S-70, S-71, S-72) --------------------

LOG_ON = dataclasses.replace(SETTINGS, question_log=True)
CITED = results.Citation(number=1, title="Spec", section="R-024", kind="repository", url=P1.url)
ANSWERED = results.Result("answered", "It runs on Railway [1].", citations=(CITED,))


def _logged(store):
    with store.opened() as opened:
        return opened.logged_questions(since=NOW - timedelta(days=30))


def _log_app(handling, store, settings=LOG_ON, **changes):
    options = {"handle": handling, "now": lambda: NOW}
    options.update(changes)
    return service.create_app(store, settings, **options)


def test_r048_with_the_log_off_nothing_is_logged():
    store = _store()
    _ask(_app(Handling(ANSWERED, calls=[TEXT_CALL], rewritten="Where does it run?"), store=store))
    assert _logged(store) == []


def test_r048_with_the_log_on_a_question_is_logged_with_exactly_its_fields():
    store = _store()
    turns = [{"role": "visitor", "text": "What is ask-boris?"}]
    handling = Handling(ANSWERED, calls=[TEXT_CALL], rewritten="Where does ask-boris run?")
    answer = _ask(_log_app(handling, store), _body("Where does it run?", earlier_turns=turns))
    assert answer.json["result"] == "answered"
    (logged,) = _logged(store)
    assert logged.entry == question_log.Entry(
        asked_hour=NOW.replace(minute=0, second=0, microsecond=0),
        question="Where does it run?",
        rewritten="Where does ask-boris run?",
        result_kind="answered",
        result_text="It runs on Railway [1].",
        cited_links=(P1.url,),
        earlier_turns=1,
        index_version=VERSION,
    )
    # The day's row is written as before.
    assert _written(store)[(NOW.date(), "answered")].count == 1


def test_r048_s71_a_question_with_no_answered_call_is_not_logged():
    store = _store()
    _ask(_log_app(Handling(results.unavailable()), store))
    assert _logged(store) == []


def test_r048_a_refused_request_is_not_logged():
    store = _store()
    handling = Handling(ANSWERED, calls=[TEXT_CALL])
    _ask(_log_app(handling, store), headers=_headers(Origin="https://other.example"))
    assert _logged(store) == []


def test_r048_a_question_the_database_failed_is_not_logged():
    store = _store()
    handling = Handling(results.unavailable(), calls=[TEXT_CALL], database_failed=True)
    _ask(_log_app(handling, store))
    assert _logged(store) == []


def test_r048_a_forced_response_is_logged_as_unavailable_with_no_rewrite():
    store = _store()
    handling = Handling(ANSWERED, wait=threading.Event(), calls=[TEXT_CALL], rewritten="x")
    answer = _ask(_log_app(handling, store, answer_within=0.05), late=handling)
    assert answer.json["result"] == "unavailable"
    (logged,) = _logged(store)
    assert logged.entry.result_kind == "unavailable" and logged.entry.rewritten is None


class _LogFailingStore(_SlowStore):
    """Writes the day's row, then fails to write the log's entry."""

    def add_question(self, question):
        self.inner.add_question(question)

    def log_question(self, entry):
        raise StoreUnreachable("the database cannot be reached")


def test_r048_a_failed_log_write_leaves_the_result_and_the_days_row():
    inner = _store()
    handling = Handling(ANSWERED, calls=[TEXT_CALL], rewritten="Where does it run?")
    answer = _ask(_log_app(handling, _LogFailingStore(inner, 0)))
    assert answer.status == 200 and answer.json["result"] == "answered"
    assert _written(inner)[(NOW.date(), "answered")].count == 1
    assert _logged(inner) == []


def test_r026_r048_with_the_log_on_the_question_is_only_in_the_log_and_the_turn_nowhere(
    caplog, capfd
):
    with caplog.at_level(logging.DEBUG), ModelAccessFakes("production", limits=BIG_SHARE) as fakes:
        (vector,) = models.embed(["anything"]).vectors
        fakes.gateway.clear()
        store = _store(vector=vector)
        app = service.create_app(store, LOG_ON, now=lambda: NOW)
        _scripted_gateway(fakes, "QUERY Where does it run?", "It runs on Railway [1].")
        turns = [{"role": "visitor", "text": "marker-of-a-turn"}]
        answer = _ask(app, _body("marker-of-the-question", earlier_turns=turns))
        assert answer.json["result"] == "answered"
    printed = "".join(capfd.readouterr())
    (logged,) = _logged(store)
    assert logged.entry.question == "marker-of-the-question"
    assert logged.entry.rewritten == "Where does it run?"
    assert "marker-of-a-turn" not in repr(logged)
    for marker in ("marker-of-the-question", "marker-of-a-turn"):
        assert marker not in caplog.text and marker not in printed


def test_r044_r048_the_address_is_in_no_entry():
    store = _store()
    handling = Handling(ANSWERED, calls=[TEXT_CALL], rewritten="Where does it run?")
    _ask(_log_app(handling, store))
    (logged,) = _logged(store)
    assert ADDRESS not in repr(logged)
