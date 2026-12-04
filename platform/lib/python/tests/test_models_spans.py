"""The LLM span of every model call (task T-15; requirements R-010, R-046,
R-051, and the address-in-telemetry criterion of R-053 that T-13 could not
prove; contracts C-002, rules C002-12 to C002-16, and C-009, rules C009-27 and
C009-28) against the fake gateway, the fake count store Worker and the fake OTLP
receiver. Each test names the requirement it proves.

Every marker is made up: the addresses are in the documentation ranges
(RFC 5737, RFC 3849) and no key is real.
"""

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

import pytest
from conftest import MARKER_ADDRESS, items, point_at

from portfolio_platform import models, telemetry
from portfolio_platform_fakes.gateway import Step
from portfolio_platform_fakes.model_access import (
    DEV_GATEWAY_TOKEN,
    PROD_GATEWAY_TOKEN,
    STORE_SECRET,
    ModelAccessFakes,
)

MARKER_PROMPT = "marker prompt text 7d41c0e2"
MARKER_SYSTEM = "marker system instruction 3b9e51a6"
MARKER_TOOL = "marker_tool_definition_c4a2"
MARKER_FORMAT = "marker_answer_format_90de"
MARKER_ANSWER = "marker answer text 1e8f77b3"
MARKER_EMBED = "marker embedded input a52d09c4"
MARKER_NAME = "marker-model-name-6f03"
V6 = "2001:db8:1:2:aaaa:bbbb:cccc:dddd"  # documentation range (RFC 3849)
V6_CUT = "2001:db8:1:2::"
V4_MAPPED = "::ffff:203.0.113.78"
TELEMETRY_TOKEN = "Bearer test-token-0001"

CLIENT, SERVER = 3, 2  # OTLP span kinds
UNSET, ERROR = 0, 2  # OTLP status codes

# The attributes of C002-13 and nothing else (C009-27).
C002_13 = {
    "gen_ai.operation.name",
    "portfolio.llm.label",
    "gen_ai.provider.name",
    "gen_ai.request.model",
    "gen_ai.response.model",
    "gen_ai.usage.input_tokens",
    "gen_ai.usage.output_tokens",
    "portfolio.llm.allowance.amount",
    "portfolio.llm.allowance.measure",
    "portfolio.llm.outcome",
    "portfolio.llm.refusal",
    "error.type",
}

HELLO = [{"role": "user", "content": "hello"}]
SHARES = {"share.workers-ai": 100_000, "share.openrouter": 100_000}
SPENT = {"share.workers-ai": 0, "share.openrouter": 0}
NO_FALLBACK = {"share.workers-ai": 100_000, "share.openrouter": 0}  # a fault is not retried
TOOL = {"type": "function", "function": {"name": MARKER_TOOL, "parameters": {"type": "object"}}}
FORMAT = {"type": "json_schema", "json_schema": {"name": MARKER_FORMAT, "schema": {}}}


def make(environment: str, monkeypatch, store, **limits) -> ModelAccessFakes:
    fakes = ModelAccessFakes(environment, limits={**SHARES, **limits})
    fakes.start()
    point_at(monkeypatch, store.url)
    monkeypatch.setenv("PLATFORM_ENVIRONMENT", environment)  # point_at sets development
    telemetry.setup("ask-boris", "api")
    return fakes


@pytest.fixture
def dev(store, monkeypatch):
    fakes = make("development", monkeypatch, store)
    yield fakes
    fakes.stop()


@pytest.fixture
def prod(store, monkeypatch):
    fakes = make("production", monkeypatch, store)
    yield fakes
    fakes.stop()


def attempt(fn):
    """The call's result, or the exception it raised."""
    try:
        return fn()
    except models.ModelAccessError as error:
        return error


def request(fn, *, headers=None):
    """Runs ``fn`` inside a request, so the spans are flushed at its end."""
    with telemetry.request("POST /ask", headers=headers):
        return fn()


def llm(store) -> list[dict]:
    spans = [s for s in items(store.records(), "spans") if s["kind"] == CLIENT]
    return sorted(spans, key=lambda s: s["start_unix_nano"])


def only(store) -> dict:
    spans = llm(store)
    assert len(spans) == 1, [s["name"] for s in spans]
    return spans[0]


def one_call(fn):
    """Calls ``fn`` once in a request and returns what it gave or raised."""
    return request(lambda: attempt(fn))


def dump(store) -> str:
    return json.dumps(store.records(), sort_keys=True)


def ask(**kwargs):
    return lambda: models.generate(HELLO, visitor_address=models.NOT_A_VISITOR, **kwargs)


# -- R-010: every model call is a span of the request's trace (C002-12)


def test_r010_a_call_inside_a_request_is_a_client_span_in_that_requests_trace(dev, store):
    answer = request(lambda: models.generate(HELLO))
    assert answer.text == "fake answer"
    (span,) = llm(store)
    (parent,) = [s for s in items(store.records(), "spans") if s["kind"] == SERVER]
    assert span["trace_id"] == parent["trace_id"]
    assert span["parent_span_id"] == parent["span_id"]
    assert span["name"] == "chat portfolio-route"  # C002-12: operation and model asked for
    assert span["resource"]["service.namespace"] == "ask-boris"


def test_r010_an_embedding_is_a_client_span_in_the_requests_trace(dev, store):
    result = request(lambda: models.embed(["one", "two"]))
    assert len(result.vectors) == 2
    (span,) = llm(store)
    (parent,) = [s for s in items(store.records(), "spans") if s["kind"] == SERVER]
    assert (span["trace_id"], span["parent_span_id"]) == (parent["trace_id"], parent["span_id"])
    assert span["name"] == "embeddings bge-m3"


def test_r010_a_refused_call_still_has_a_span(dev, store):
    dev.set_limits(SPENT)
    error = one_call(lambda: models.generate(HELLO))
    assert isinstance(error, models.LimitReached)
    assert only(store)["attributes"]["portfolio.llm.outcome"] == "refused"


def test_r010_a_failed_call_still_has_a_span(dev, store):
    dev.set_limits(NO_FALLBACK)
    dev.gateway.workers_ai = Step(kind="error", status=500)
    error = one_call(lambda: models.generate(HELLO))
    assert isinstance(error, models.ModelFault)
    assert only(store)["attributes"]["portfolio.llm.outcome"] == "failed"


def test_r010_one_span_per_call_and_each_call_in_a_request_has_its_own(dev, store):
    def three() -> None:
        models.generate(HELLO)
        models.embed(["x"])
        attempt(lambda: models.generate([]))  # an InvalidCall: still a call

    request(three)
    spans = llm(store)
    assert [s["name"] for s in spans] == [
        "chat portfolio-route",
        "embeddings bge-m3",
        "chat portfolio-route",
    ]
    assert len({s["span_id"] for s in spans}) == 3


@pytest.mark.parametrize(
    "scenario",
    ["answered", "fell_back", "daily", "no_capacity", "fault", "invalid", "embed"],
)
def test_r010_each_exit_path_of_a_call_makes_exactly_one_span(dev, store, scenario):
    if scenario == "fell_back":
        dev.gateway.workers_ai = Step(kind="quota")
    elif scenario == "daily":
        dev.set_limits(SPENT)
    elif scenario == "no_capacity":
        dev.gateway.workers_ai = dev.gateway.openrouter = Step(kind="quota")
    elif scenario == "fault":
        dev.gateway.workers_ai = Step(kind="malformed")
    call = {
        "invalid": lambda: models.generate([]),
        "embed": lambda: models.embed(["x"]),
    }.get(scenario, lambda: models.generate(HELLO))
    one_call(call)
    assert len(llm(store)) == 1


def test_r010_every_way_to_call_the_library_makes_a_span(dev, store):
    """generate(), a question's generate(), a named model and embed()."""
    with models.question("203.0.113.9") as q:
        request(lambda: q.generate(HELLO))
    request(lambda: models.generate(HELLO, model="workers-ai/@cf/example/named"))
    request(lambda: models.embed(["x"]))
    assert len(llm(store)) == 3


def test_r010_invalid_calls_before_anything_is_sent_each_have_a_span(dev, store):
    """C009-9: "Each of these still produces an LLM span". Includes the ones
    raised before the call has an identifier (OQ-057 (a))."""
    q = models.question("203.0.113.9")

    def bad() -> None:
        attempt(lambda: q.generate(HELLO))  # outside its with block
        attempt(lambda: models.generate(HELLO, visitor_address="203.0.113.9"))
        attempt(lambda: models.generate(HELLO, model="not/on-the-list"))
        attempt(lambda: models.generate([{"role": "wizard", "content": "x"}]))
        attempt(lambda: models.embed([]))

    request(bad)
    spans = llm(store)
    assert len(spans) == 5
    for span in spans:
        assert span["attributes"]["portfolio.llm.outcome"] == "failed"
        assert span["attributes"]["error.type"] == "InvalidCall"
        assert span["status"]["code"] == ERROR
    assert dev.gateway.requests == []  # nothing was sent for any of them


def test_r010_a_missing_environment_is_an_invalid_call_with_a_span(dev, store, monkeypatch):
    monkeypatch.delenv("PLATFORM_ENVIRONMENT")
    telemetry.shutdown()
    monkeypatch.setenv("PLATFORM_ENVIRONMENT", "development")
    telemetry.setup("ask-boris", "api")
    monkeypatch.delenv("PLATFORM_ENVIRONMENT")
    error = one_call(lambda: models.generate(HELLO))
    assert isinstance(error, models.InvalidCall)
    assert only(store)["attributes"]["error.type"] == "InvalidCall"


def test_r010_a_call_outside_a_request_does_not_fail(dev, store):
    """A root span with no request around it: held, and sent with a later flush."""
    assert models.generate(HELLO).text == "fake answer"
    assert llm(store) == []  # nothing is exported on its own (C002-9)
    telemetry.flush()
    (span,) = llm(store)
    assert span["parent_span_id"] == ""


def test_r010_the_library_works_unchanged_when_telemetry_is_not_set_up(dev, store):
    telemetry.shutdown()  # the fixture had set it up
    assert models.generate(HELLO).text == "fake answer"
    assert models.embed(["x"]).provider == "workers-ai"
    dev.set_limits(SPENT)
    with pytest.raises(models.LimitReached):
        models.generate(HELLO)
    with pytest.raises(models.InvalidCall):
        models.generate([])
    assert store.records() == []


def test_r010_a_telemetry_failure_changes_no_outcome(dev, store, monkeypatch):
    def broken(*args, **kwargs):
        raise RuntimeError("telemetry is broken")

    monkeypatch.setattr(telemetry, "get_tracer", broken)
    assert models.generate(HELLO).text == "fake answer"
    dev.set_limits(NO_FALLBACK)
    dev.gateway.workers_ai = Step(kind="error", status=500)
    with pytest.raises(models.ModelFault) as caught:
        models.generate(HELLO)
    assert caught.value.status == 500 and not isinstance(caught.value, models.InvalidCall)
    dev.set_limits(SPENT)
    with pytest.raises(models.LimitReached):
        models.generate(HELLO)


def test_r010_a_span_that_cannot_be_written_changes_no_outcome(dev, store, monkeypatch):
    class Broken:
        def __getattr__(self, name):
            raise RuntimeError("the span is broken")

    class Tracer:
        def start_span(self, *args, **kwargs):
            return Broken()

    monkeypatch.setattr(telemetry, "get_tracer", lambda *a, **k: Tracer())
    assert models.generate(HELLO).text == "fake answer"
    dev.set_limits(SPENT)
    with pytest.raises(models.LimitReached):
        models.generate(HELLO)


def test_r010_an_unreachable_or_slow_store_does_not_change_the_call(dev, store):
    """The span is only held; the call does not wait for the export (C002-10, C002-11)."""
    store.delay = 3
    started = time.monotonic()
    with telemetry.request("POST /ask"):
        answer = models.generate(HELLO)
        in_call = time.monotonic() - started
    assert answer.text == "fake answer"
    assert in_call < 1.0  # the flush, with its own 1 second budget, comes after
    assert time.monotonic() - started < 2.5  # the request is at most the budget slower


# -- R-051: what a span states (C002-13)


def check_keys(span: dict, *, present: set[str], absent: set[str]) -> None:
    keys = set(span["attributes"])
    assert keys <= C002_13  # the library adds no attribute of its own (C009-27)
    assert present <= keys
    assert not absent & keys


ANSWERED = {
    "gen_ai.operation.name",
    "portfolio.llm.label",
    "gen_ai.provider.name",
    "gen_ai.request.model",
    "gen_ai.response.model",
    "gen_ai.usage.input_tokens",
    "gen_ai.usage.output_tokens",
    "portfolio.llm.allowance.amount",
    "portfolio.llm.allowance.measure",
    "portfolio.llm.outcome",
}
NO_ANSWER = (ANSWERED - {"gen_ai.response.model"}) | {"error.type"}


def test_r051_an_answered_call_states_label_provider_model_tokens_units_and_outcome(dev, store):
    answer = request(lambda: models.generate(HELLO))
    span = only(store)
    a = span["attributes"]
    check_keys(span, present=ANSWERED, absent={"portfolio.llm.refusal", "error.type"})
    assert a["gen_ai.operation.name"] == "chat"
    assert a["portfolio.llm.label"] == "simple" == answer.label
    assert a["gen_ai.provider.name"] == "cloudflare.workers_ai"
    assert a["gen_ai.request.model"] == "portfolio-route"
    assert a["gen_ai.response.model"] == answer.model
    assert (a["gen_ai.usage.input_tokens"], a["gen_ai.usage.output_tokens"]) == (50, 20)
    assert a["portfolio.llm.allowance.amount"] == answer.usage.allowance_amount > 0
    assert a["portfolio.llm.allowance.measure"] == "workers_ai.unit"
    assert a["portfolio.llm.outcome"] == "succeeded"
    assert span["status"]["code"] == UNSET


def test_r051_the_span_has_the_label_the_library_chose(dev, store):
    request(lambda: models.generate(HELLO, tools=[TOOL]))
    request(lambda: models.generate([{"role": "user", "content": "x" * 30_000}]))
    labels = [s["attributes"]["portfolio.llm.label"] for s in llm(store)]
    assert labels == ["medium", "hard"]


def test_r051_the_units_are_those_the_store_computed_not_the_tokens(dev, store):
    dev.gateway.workers_ai = Step(tokens_in=1000, tokens_out=1000)
    answer = request(lambda: models.generate(HELLO))
    a = only(store)["attributes"]
    assert answer.usage.allowance_amount == a["portfolio.llm.allowance.amount"] == 10.0
    assert a["gen_ai.usage.input_tokens"] == 1000 and a["gen_ai.usage.output_tokens"] == 1000


def test_r051_a_call_answered_by_the_fallback_has_outcome_fell_back(dev, store):
    dev.gateway.workers_ai = Step(kind="quota")
    answer = request(lambda: models.generate(HELLO))
    assert answer.fell_back
    span = only(store)
    a = span["attributes"]
    check_keys(span, present=ANSWERED, absent={"portfolio.llm.refusal", "error.type"})
    assert a["portfolio.llm.outcome"] == "fell_back"
    assert a["gen_ai.provider.name"] == "openrouter"
    assert a["gen_ai.response.model"] == answer.model
    assert a["portfolio.llm.allowance.amount"] == 1.0  # one request
    assert a["portfolio.llm.allowance.measure"] == "openrouter.request"
    assert span["status"]["code"] == UNSET


def test_r051_a_daily_limit_is_refused_with_limit_reached_daily(dev, store):
    dev.set_limits(SPENT)
    assert isinstance(one_call(lambda: models.generate(HELLO)), models.LimitReached)
    span = only(store)
    a = span["attributes"]
    check_keys(
        span, present=NO_ANSWER | {"portfolio.llm.refusal"}, absent={"gen_ai.response.model"}
    )
    assert a["portfolio.llm.outcome"] == "refused"
    assert a["portfolio.llm.refusal"] == "limit_reached.daily"
    assert a["error.type"] == "LimitReached"
    assert span["status"]["code"] == ERROR
    assert a["gen_ai.provider.name"] == "none"
    assert (a["gen_ai.usage.input_tokens"], a["gen_ai.usage.output_tokens"]) == (0, 0)
    assert a["portfolio.llm.allowance.amount"] == 0
    assert a["portfolio.llm.label"] == "simple"  # the call was labelled before it was refused


def test_r051_a_visitor_limit_is_refused_with_limit_reached_per_visitor(prod, store):
    for _ in range(10):
        with models.question(MARKER_ADDRESS) as q:
            q.generate(HELLO)
    with models.question(MARKER_ADDRESS) as q:
        error = one_call(lambda: q.generate(HELLO))
    assert isinstance(error, models.LimitReached) and error.limit == "per_visitor"
    a = llm(store)[-1]["attributes"]
    assert a["portfolio.llm.outcome"] == "refused"
    assert a["portfolio.llm.refusal"] == "limit_reached.per_visitor"
    assert a["error.type"] == "LimitReached"


def test_r051_the_seventh_call_of_a_question_is_limit_reached_per_question(prod, store):
    with models.question(MARKER_ADDRESS) as q:
        for _ in range(6):
            q.generate(HELLO)
        error = one_call(lambda: q.generate(HELLO))
    assert isinstance(error, models.LimitReached) and error.limit == "per_question"
    spans = llm(store)
    assert [s["attributes"]["portfolio.llm.outcome"] for s in spans] == ["succeeded"] * 6 + [
        "refused"
    ]
    a = spans[-1]["attributes"]
    assert a["portfolio.llm.refusal"] == "limit_reached.per_question"
    assert a["error.type"] == "LimitReached"
    assert spans[-1]["status"]["code"] == ERROR


def test_r051_no_capacity_is_refused_with_no_capacity(dev, store):
    dev.gateway.workers_ai = dev.gateway.openrouter = Step(kind="quota")
    assert isinstance(one_call(lambda: models.generate(HELLO)), models.NoCapacity)
    span = only(store)
    a = span["attributes"]
    check_keys(
        span, present=NO_ANSWER | {"portfolio.llm.refusal"}, absent={"gen_ai.response.model"}
    )
    assert a["portfolio.llm.outcome"] == "refused"
    assert a["portfolio.llm.refusal"] == "no_capacity"
    assert a["error.type"] == "NoCapacity"
    assert span["status"]["code"] == ERROR
    assert a["gen_ai.provider.name"] == "none"
    assert a["portfolio.llm.allowance.amount"] == 0


def test_r051_an_unreachable_count_store_is_no_capacity_with_a_span(dev, store):
    dev.store.unreachable = True
    assert isinstance(one_call(lambda: models.generate(HELLO)), models.NoCapacity)
    a = only(store)["attributes"]
    assert (a["portfolio.llm.outcome"], a["portfolio.llm.refusal"]) == ("refused", "no_capacity")


@pytest.mark.parametrize(
    "step", [Step(kind="error", status=500), Step(kind="malformed"), Step(kind="error", status=410)]
)
def test_r051_a_fault_has_outcome_failed_and_no_refusal(dev, store, step):
    dev.set_limits(NO_FALLBACK)
    dev.gateway.workers_ai = step
    assert type(one_call(lambda: models.generate(HELLO))) is models.ModelFault
    span = only(store)
    a = span["attributes"]
    check_keys(span, present=NO_ANSWER, absent={"portfolio.llm.refusal", "gen_ai.response.model"})
    assert a["portfolio.llm.outcome"] == "failed"
    assert a["error.type"] == "ModelFault"
    assert span["status"]["code"] == ERROR
    assert a["gen_ai.provider.name"] == "none"
    assert (a["gen_ai.usage.input_tokens"], a["gen_ai.usage.output_tokens"]) == (0, 0)


def test_r051_an_invalid_call_is_a_fault_named_by_its_class(dev, store):
    assert isinstance(one_call(lambda: models.generate([])), models.InvalidCall)
    span = only(store)
    a = span["attributes"]
    check_keys(span, present=NO_ANSWER, absent={"portfolio.llm.refusal"})
    assert (a["portfolio.llm.outcome"], a["error.type"]) == ("failed", "InvalidCall")
    assert a["portfolio.llm.label"] == "none"  # no label was made
    assert a["gen_ai.request.model"] == "portfolio-route"


def test_r051_an_embedding_has_no_label_no_output_tokens_and_the_embedding_model(dev, store):
    result = request(lambda: models.embed(["one", "two"]))
    span = only(store)
    a = span["attributes"]
    check_keys(span, present=ANSWERED, absent={"portfolio.llm.refusal", "error.type"})
    assert a["gen_ai.operation.name"] == "embeddings"
    assert a["portfolio.llm.label"] == "none"
    assert a["gen_ai.request.model"] == "bge-m3"
    assert a["gen_ai.response.model"] == result.model
    assert a["gen_ai.provider.name"] == "cloudflare.workers_ai"
    assert a["gen_ai.usage.input_tokens"] == result.usage.input_tokens
    assert a["gen_ai.usage.output_tokens"] == 0
    assert a["portfolio.llm.allowance.amount"] == result.usage.allowance_amount
    assert a["portfolio.llm.allowance.measure"] == "workers_ai.unit"
    assert a["portfolio.llm.outcome"] == "succeeded"


def test_r051_a_refused_embedding_states_its_refusal(dev, store):
    dev.set_limits(SPENT)
    assert isinstance(one_call(lambda: models.embed(["x"])), models.LimitReached)
    a = only(store)["attributes"]
    assert a["gen_ai.operation.name"] == "embeddings"
    assert a["portfolio.llm.refusal"] == "limit_reached.daily"
    assert a["portfolio.llm.label"] == "none"


def test_r051_a_named_model_has_no_label_and_names_the_model_asked_for(dev, store):
    name = "workers-ai/@cf/example/named"
    answer = request(lambda: models.generate(HELLO, model=name))
    span = only(store)
    a = span["attributes"]
    assert span["name"] == f"chat {name}"
    assert a["gen_ai.request.model"] == name
    assert a["portfolio.llm.label"] == "none"
    assert a["portfolio.llm.outcome"] == "succeeded"
    assert a["gen_ai.response.model"] == answer.model


def test_r051_the_duration_is_the_span_and_covers_the_whole_call(dev, store):
    dev.gateway.workers_ai = Step(kind="hang", delay=0.4)
    started = time.time_ns()
    request(lambda: models.generate(HELLO))
    ended = time.time_ns()
    span = only(store)
    duration = span["end_unix_nano"] - span["start_unix_nano"]
    assert 0.4e9 <= duration <= ended - started
    assert span["start_unix_nano"] >= started
    assert not any("duration" in key or "time" in key for key in span["attributes"])  # C002-12


def test_r051_a_refused_call_has_a_duration_too(dev, store):
    dev.set_limits(SPENT)
    one_call(lambda: models.generate(HELLO))
    span = only(store)
    assert span["end_unix_nano"] > span["start_unix_nano"] > 0


# -- R-046 and C002-16: no prompt or answer text, no keys, no exception text


def marker_run(fakes: ModelAccessFakes, store, environment: str) -> list[object]:
    """One run through every exit path, with marker text in every place a
    caller can put text: system and user messages, a tool, the answer format, an
    embedded input, a named model, the answer."""
    messages = [
        {"role": "system", "content": MARKER_SYSTEM},
        {"role": "user", "content": MARKER_PROMPT},
    ]
    fakes.gateway.workers_ai = Step(text=MARKER_ANSWER)
    results: list[object] = []

    def calls() -> None:
        def go(fn):
            results.append(attempt(fn))

        go(lambda: models.generate(messages, tools=[TOOL], response_format=FORMAT, **forwards()))
        go(lambda: models.embed([MARKER_EMBED]))
        fakes.gateway.workers_ai = Step(kind="quota", text=MARKER_ANSWER)  # fell back
        go(lambda: models.generate(messages, **forwards()))
        fakes.gateway.workers_ai = fakes.gateway.openrouter = Step(kind="quota")
        go(lambda: models.generate(messages, **forwards()))  # no capacity
        fakes.gateway.openrouter = Step()
        fakes.set_limits(NO_FALLBACK)
        fakes.gateway.workers_ai = Step(kind="error", status=500, text=MARKER_ANSWER)
        go(lambda: models.generate(messages, **forwards()))  # a fault
        go(lambda: models.embed([MARKER_EMBED, ""]))  # invalid
        go(lambda: models.generate(messages, model=MARKER_NAME, **forwards()))  # invalid
        go(lambda: models.generate(messages, max_output_tokens=0, **forwards()))  # invalid
        fakes.set_limits(SPENT)
        go(lambda: models.generate(messages, **forwards()))  # daily limit

    def forwards() -> dict:
        return {"visitor_address": models.NOT_A_VISITOR} if environment == "production" else {}

    request(calls)
    return results


@pytest.mark.parametrize("environment", ["production", "development"])
def test_r046_no_prompt_or_answer_text_is_in_any_exported_span(store, monkeypatch, environment):
    """The conformance row of C-002 and C-009: with marker text in the prompt, the
    answer and the embedded input, none of it is in what the receiver got, on any
    exit path. Development is held to the same rule (OQ-057 (c))."""
    fakes = make(environment, monkeypatch, store)
    try:
        results = marker_run(fakes, store, environment)
    finally:
        fakes.stop()
    kinds = [type(r).__name__ for r in results]
    assert kinds == [
        "Answer",
        "Embeddings",
        "Answer",
        "NoCapacity",
        "ModelFault",
        "InvalidCall",
        "InvalidCall",
        "InvalidCall",
        "LimitReached",
    ]
    assert results[0].text == MARKER_ANSWER  # the marker answer did reach the caller
    spans = llm(store)
    assert len(spans) == len(results)  # one span per call, every exit path
    everything = dump(store)
    for marker in (
        MARKER_PROMPT,
        MARKER_SYSTEM,
        MARKER_TOOL,
        MARKER_FORMAT,
        MARKER_ANSWER,
        MARKER_EMBED,
        MARKER_NAME,
        "marker",
    ):
        assert marker not in everything, marker
    assert Path(store.out).read_text().count("marker") == 0


def test_r046_a_span_carries_no_event_no_exception_and_no_status_message(prod, store):
    prod.gateway.workers_ai = Step(kind="error", status=500, text=MARKER_ANSWER)
    request(lambda: attempt(ask()))
    request(lambda: attempt(lambda: models.generate(HELLO, model=MARKER_NAME)))
    dump_text = dump(store)
    for span in llm(store):
        assert span["events"] == []  # no recorded exception: no message, no stack trace
        assert span["status"]["message"] == ""
        assert not any(
            key.startswith(("exception.", "gen_ai.input", "gen_ai.output"))
            for key in span["attributes"]
        )
    assert "Traceback" not in dump_text and MARKER_NAME not in dump_text


def test_r046_the_forbidden_attributes_of_c002_16_are_never_set(prod, store):
    request(lambda: models.generate(HELLO, tools=[TOOL], visitor_address=models.NOT_A_VISITOR))
    forbidden = {
        "gen_ai.input.messages",
        "gen_ai.output.messages",
        "gen_ai.system_instructions",
        "gen_ai.tool.definitions",
    }
    for span in llm(store):
        assert not forbidden & set(span["attributes"])
    source = Path(models.__file__).read_text()
    for name in forbidden:
        assert name not in source


def test_r046_an_unattributed_environment_call_carries_no_text_either(store, monkeypatch):
    """C002-16: `unattributed` counts as production. The library has no text to
    send in any environment, so nothing differs."""
    fakes = make("development", monkeypatch, store)
    try:
        monkeypatch.setenv("PLATFORM_ENVIRONMENT", "staging")
        telemetry.shutdown()
        telemetry.setup("ask-boris", "api")
        monkeypatch.setenv("PLATFORM_ENVIRONMENT", "development")  # the library's own check
        request(lambda: models.generate([{"role": "user", "content": MARKER_PROMPT}]))
    finally:
        fakes.stop()
    assert llm(store)[0]["resource"]["deployment.environment.name"] == "unattributed"
    assert MARKER_PROMPT not in dump(store)


# -- R-042 (C002-14): no key in a span


def test_r042_no_key_is_in_any_exported_span(store, monkeypatch):
    fakes = make("production", monkeypatch, store)
    try:
        marker_run(fakes, store, "production")
    finally:
        fakes.stop()
    everything = dump(store) + Path(store.out).read_text()
    for key in (PROD_GATEWAY_TOKEN, DEV_GATEWAY_TOKEN, STORE_SECRET, TELEMETRY_TOKEN):
        assert key not in everything
    assert "test-token-0001" not in everything


# -- R-053: no address, cut or whole, nor a hash of it, in a request's telemetry


def digests(*values: str) -> set[str]:
    out = set()
    for value in values:
        for algorithm in (hashlib.sha256, hashlib.sha1, hashlib.md5):
            out.add(algorithm(value.encode()).hexdigest())
    return out


def address_run(fakes: ModelAccessFakes, headers) -> list[object]:
    results: list[object] = []

    def calls() -> None:
        for address in (MARKER_ADDRESS, V6, V4_MAPPED):
            with models.question(address) as q:
                results.append(attempt(lambda: q.generate(HELLO)))
        # the seventh call of a question and the eleventh question of a visitor
        with models.question(MARKER_ADDRESS) as q:
            for _ in range(7):
                results.append(attempt(lambda: q.generate(HELLO)))
        fakes.gateway.openrouter = Step()
        fakes.set_limits(NO_FALLBACK)
        fakes.gateway.workers_ai = Step(kind="error", status=500)
        with models.question(V6) as q:
            results.append(attempt(lambda: q.generate(HELLO)))  # a fault
        fakes.gateway.workers_ai = fakes.gateway.openrouter = Step(kind="quota")
        with models.question(V6) as q:
            results.append(attempt(lambda: q.generate(HELLO)))  # no capacity
        results.append(
            attempt(lambda: models.generate(HELLO, visitor_address=MARKER_ADDRESS))  # invalid
        )

    request(calls, headers=headers)
    return results


@pytest.mark.parametrize(
    "headers",
    [
        None,  # the library's own spans, with nothing masking them
        {"X-Forwarded-For": MARKER_ADDRESS, "Forwarded": f"for={MARKER_ADDRESS}"},
    ],
)
def test_r053_no_address_cut_or_whole_and_no_hash_of_it_is_in_a_requests_telemetry(
    store, monkeypatch, headers
):
    fakes = make("production", monkeypatch, store)
    try:
        results = address_run(fakes, headers)
    finally:
        fakes.stop()
    kinds = {type(r).__name__ for r in results}
    assert {"Answer", "LimitReached", "ModelFault", "NoCapacity", "InvalidCall"} <= kinds
    assert len(llm(store)) == len(results)  # one span per call
    everything = dump(store) + Path(store.out).read_text()
    forbidden = {
        MARKER_ADDRESS,
        V6,
        V6_CUT,
        "2001:db8:1:2",
        "203.0.113.78",  # the IPv4 address an IPv4-mapped one carries
        V4_MAPPED,
        MARKER_ADDRESS.replace(".", "-"),
        *digests(MARKER_ADDRESS, V6, V6_CUT, "203.0.113.78"),
    }
    for value in forbidden:
        assert value not in everything, value
    for result in results:  # the library's own identifiers are not in a span either
        call_id = getattr(result, "call_id", None)
        if call_id:
            assert call_id not in everything


def test_r053_the_address_is_in_no_attribute_name_or_status(prod, store):
    with models.question(MARKER_ADDRESS) as q:
        for _ in range(7):
            attempt(lambda: q.generate(HELLO))
    for span in llm(store):
        assert MARKER_ADDRESS not in json.dumps(span)
        assert not any(
            key.startswith(("client.", "network.", "net.", "http.")) for key in span["attributes"]
        )
        assert span["events"] == [] and span["status"]["message"] == ""


# -- C009-27: the library adds nothing of its own


def test_r051_the_library_adds_no_attribute_beyond_c002_13_on_any_path(dev, store):
    request(lambda: models.embed(["x"]))
    dev.gateway.workers_ai = Step(kind="quota")
    request(lambda: models.generate(HELLO))
    dev.gateway.workers_ai = dev.gateway.openrouter = Step(kind="quota")
    one_call(lambda: models.generate(HELLO))
    for span in llm(store):
        assert set(span["attributes"]) <= C002_13
        assert span["resource"]["service.namespace"] == "ask-boris"
