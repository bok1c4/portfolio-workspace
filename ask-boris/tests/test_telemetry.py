"""Telemetry of the service: the telemetry half of design task T-11.

docs/design.md, "How each requirement is met" (R-033) and "The 60
seconds"; contract C-002. SPEC.md R-024, R-026, R-033 and R-044.

Platform's telemetry helper is set up as the service sets it up, and
pointed at platform's fake receiver, which records what arrives. The
application is called in the test process as a server would call it. Every
text is made up for the test.
"""

import asyncio
import threading
import time

import pytest
from portfolio_platform import models, telemetry
from portfolio_platform_fakes.model_access import ModelAccessFakes
from portfolio_platform_fakes.otlp_receiver import OtlpReceiver
from test_service import (
    ADDRESS,
    BIG_SHARE,
    NOW,
    QUESTIONS,
    READY,
    SETTINGS,
    Handling,
    _app,
    _ask,
    _body,
    _call,
    _headers,
    _scripted_gateway,
    _store,
)

from ask_boris import results, service

_VARIABLES = (
    "OTEL_EXPORTER_OTLP_ENDPOINT",
    "OTEL_EXPORTER_OTLP_HEADERS",
    "PLATFORM_ENVIRONMENT",
)


@pytest.fixture
def receiver(tmp_path, monkeypatch):
    """Platform's fake receiver, with the service's telemetry pointed at it."""
    store = OtlpReceiver(tmp_path / "received.jsonl").start()
    monkeypatch.setenv("OTEL_EXPORTER_OTLP_ENDPOINT", store.url)
    monkeypatch.setenv("OTEL_EXPORTER_OTLP_HEADERS", "Authorization=Bearer test-token-0001")
    monkeypatch.setenv("PLATFORM_ENVIRONMENT", "production")
    yield store
    telemetry.shutdown()
    store.stop()


def _spans(store) -> list[dict]:
    return [span for record in store.records() for span in record["spans"]]


def _wait_for(predicate, timeout: float = 5.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.02)
    return predicate()


def _server_span(store, name: str) -> dict:
    assert _wait_for(lambda: any(s["name"] == name for s in _spans(store)))
    (span,) = [s for s in _spans(store) if s["name"] == name]
    return span


# --- R-033: one trace of every request ----------------------------------------


def test_r033_setup_names_the_project_the_service_and_the_environment(receiver):
    service.setup_telemetry()
    _ask(_app())
    span = _server_span(receiver, "POST /v1/questions")
    assert span["resource"]["service.namespace"] == "ask-boris"
    assert span["resource"]["service.name"] == "api"
    assert span["resource"]["deployment.environment.name"] == "production"


def test_r033_a_question_carries_its_result_its_counted_calls_and_its_time(receiver):
    service.setup_telemetry()
    answer = _ask(_app(Handling(results.no_capacity())))
    assert answer.json["result"] == "no_capacity"
    attributes = _server_span(receiver, "POST /v1/questions")["attributes"]
    assert attributes["ask_boris.result"] == "no_capacity"
    assert attributes["ask_boris.counted_calls"] == 0
    assert 0 <= attributes["ask_boris.answer_seconds"] < 5


@pytest.mark.parametrize(
    ("headers", "body", "kind"),
    [
        (_headers(Origin="https://other.example"), None, "invalid_request"),
        (None, _body("q" * 501), "invalid_request"),
        (_headers(**{"X-Real-Ip": None}), None, "unavailable"),
    ],
    ids=["another origin", "over a limit", "no address"],
)
def test_r033_a_refused_request_is_traced_with_its_result_and_no_call(
    receiver, headers, body, kind
):
    service.setup_telemetry()
    handling = Handling()
    _ask(_app(handling), body, headers=headers)
    attributes = _server_span(receiver, "POST /v1/questions")["attributes"]
    assert attributes["ask_boris.result"] == kind
    assert attributes["ask_boris.counted_calls"] == 0
    assert handling.asked == []


def test_r033_an_unexpected_error_is_traced_as_unavailable_and_its_text_is_not_sent(receiver):
    service.setup_telemetry()
    _ask(_app(Handling(error=RuntimeError("marker-of-the-error"))))
    span = _server_span(receiver, "POST /v1/questions")
    assert span["attributes"]["ask_boris.result"] == "unavailable"
    assert "marker-of-the-error" not in receiver.out.read_text()


def test_r033_the_ready_check_is_traced(receiver):
    service.setup_telemetry()
    _call(_app(), "GET", READY)
    assert _server_span(receiver, "GET /v1/ready")["attributes"]["ask_boris.result"] == "ready"


def test_r033_a_path_the_service_does_not_have_is_traced_under_a_fixed_name(receiver):
    # A span's name must never be built from what a visitor sent.
    service.setup_telemetry()
    answer = _call(_app(), "GET", "/marker-of-a-path")
    assert answer.status == 404
    _server_span(receiver, "unknown route")
    assert "marker-of-a-path" not in receiver.out.read_text()


def test_r033_through_platforms_library_every_model_call_is_in_the_requests_trace(receiver):
    with ModelAccessFakes("production", limits=BIG_SHARE) as fakes:
        (vector,) = models.embed(["anything"]).vectors
        service.setup_telemetry()
        app = service.create_app(_store(vector=vector), SETTINGS, now=lambda: NOW)
        _scripted_gateway(fakes, "QUERY Where does it run?", "It runs on Railway [1].")
        assert _ask(app).json["result"] == "answered"
    request = _server_span(receiver, "POST /v1/questions")
    assert request["attributes"]["ask_boris.counted_calls"] == 2
    calls = [s for s in _spans(receiver) if s["trace_id"] == request["trace_id"]]
    # Two text calls and the embedding, each a child of the request's span.
    children = [s for s in calls if s["parent_span_id"] == request["span_id"]]
    assert len(children) == 3


# --- R-026, R-044: no text and no address is sent ------------------------------


def test_r026_r044_no_question_turn_answer_or_address_is_sent(receiver):
    with ModelAccessFakes("production", limits=BIG_SHARE) as fakes:
        (vector,) = models.embed(["anything"]).vectors
        service.setup_telemetry()
        app = service.create_app(_store(vector=vector), SETTINGS, now=lambda: NOW)
        _scripted_gateway(
            fakes, "QUERY marker-of-the-rewrite", "marker-of-the-answer runs on Railway [1]."
        )
        turns = [{"role": "visitor", "text": "marker-of-a-turn"}]
        answer = _ask(app, _body("marker-of-the-question", earlier_turns=turns))
        assert answer.json["result"] == "answered"
    _server_span(receiver, "POST /v1/questions")
    sent = receiver.out.read_text()
    for marker in (
        "marker-of-the-question",
        "marker-of-a-turn",
        "marker-of-the-rewrite",
        "marker-of-the-answer",
        ADDRESS,
    ):
        assert marker not in sent


def test_r044_the_header_that_carries_the_address_is_the_one_given_to_the_helper():
    assert models.address_from_headers({service.ADDRESS_HEADER: ADDRESS}, service.HOST) == ADDRESS


# --- R-024, R-033: when telemetry is sent --------------------------------------


def test_r024_setting_up_and_building_the_application_send_nothing(receiver):
    service.setup_telemetry()
    _app()
    time.sleep(0.2)
    assert receiver.records() == []


def _drive(app, *, body: bytes, headers: dict, sent_at: dict) -> None:
    """One question, as a server hands it to the application, noting when
    the response's body was sent. Returns when the application returns."""
    parts = [{"type": "http.request", "body": body, "more_body": False}]

    async def receive():
        if parts:
            return parts.pop()
        await asyncio.Event().wait()

    async def send(message):
        if message["type"] == "http.response.body" and not message.get("more_body"):
            sent_at["response"] = time.monotonic()

    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "POST",
        "scheme": "https",
        "path": QUESTIONS,
        "raw_path": QUESTIONS.encode(),
        "query_string": b"",
        "root_path": "",
        "headers": [(k.lower().encode(), v.encode()) for k, v in headers.items()],
        "client": ("198.51.100.9", 4000),
        "server": ("service.example", 443),
    }
    asyncio.run(asyncio.wait_for(app(scope, receive, send), timeout=20))


def test_r033_after_a_forced_response_the_trace_is_sent_once_the_late_call_has_ended(
    receiver,
):
    # docs/design.md, "The 60 seconds": the request's telemetry stays open
    # until the call that outlived the response ends, so that its span is
    # sent with its request (C-009, rule C009-27; S-19).
    service.setup_telemetry()
    release = threading.Event()
    handling = Handling(wait=release)
    app = _app(handling, answer_within=0.05)
    sent_at: dict = {}
    driving = threading.Thread(
        target=_drive,
        kwargs={"app": app, "body": _body(), "headers": _headers(), "sent_at": sent_at},
    )
    driving.start()
    assert _wait_for(lambda: "response" in sent_at)
    time.sleep(0.3)
    # The response was sent and nothing has arrived: the late call is running.
    assert receiver.records() == []
    released_at = time.monotonic()
    release.set()
    driving.join(10)
    span = _server_span(receiver, "POST /v1/questions")
    assert span["attributes"]["ask_boris.result"] == "unavailable"
    assert span["attributes"]["ask_boris.answer_seconds"] < 1
    assert min(record["t_mono"] for record in receiver.records()) > released_at
