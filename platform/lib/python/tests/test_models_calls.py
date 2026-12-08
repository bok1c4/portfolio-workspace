"""``portfolio_platform.models`` (T-12) run against the fake gateway and the
fake count store Worker, both on localhost, through
``portfolio_platform_fakes.model_access.ModelAccessFakes``. Each test names
the requirement it proves; C-009 rules are named in the docstrings.

The library runs in development here; the production path (visitors,
questions, ``NOT_A_VISITOR``) is in ``test_models_visitors.py`` (T-13).
"""

from __future__ import annotations

import time
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from conftest import closed_port

from portfolio_platform import models
from portfolio_platform_fakes.gateway import Step
from portfolio_platform_fakes.model_access import (
    DEV_GATEWAY_TOKEN,
    PROD_GATEWAY_TOKEN,
    ModelAccessFakes,
)

HELLO = [{"role": "user", "content": "hello"}]
TOOL = {"type": "function", "function": {"name": "look_up", "parameters": {"type": "object"}}}
REQUESTS = {
    "simple": {"messages": HELLO},
    "medium": {"messages": HELLO, "tools": [TOOL]},
    "hard": {"messages": HELLO, "tools": [TOOL] * 4},
}


@pytest.fixture
def fakes():
    with ModelAccessFakes() as f:
        yield f


@pytest.fixture
def store_calls(monkeypatch):
    """Every call the library makes to the count store: (call, body)."""
    seen: list[tuple[str, dict]] = []
    real = models._store

    def spy(config, call, body, seconds):
        seen.append((call, dict(body)))
        return real(config, call, body, seconds)

    monkeypatch.setattr(models, "_store", spy)
    return seen


def on_chat(f: ModelAccessFakes, action) -> None:
    """Runs ``action`` when the gateway receives a chat request (not the token
    check)."""
    f.gateway.on_request = lambda rec: action() if rec.path.endswith("/chat/completions") else None


def settled(f: ModelAccessFakes) -> dict:
    models._wait_for_give_backs()
    return f.usage()


# -- R-015: one gateway for every model call


def test_r015_a_call_reaches_a_model_only_through_the_gateway(fakes, store_calls):
    answer = models.generate(HELLO)
    chats = fakes.gateway.chat_requests()
    assert len(chats) == 1
    chat = chats[0]
    assert chat.path == "/v1/fake-account/fake-gateway/compat/chat/completions"
    assert chat.authorized
    assert chat.body["model"] == models.ROUTE_MODEL
    assert chat.body["messages"] == HELLO
    assert [c for c, _ in store_calls] == ["reserve", "settle"]
    assert len(fakes.gateway.verify_requests()) == 1
    assert len(fakes.gateway.requests) == 2  # the token check and the one call
    assert answer.text == "fake answer"


# -- R-017 as amended by S-12: a labelled call asks the model not to reason


@pytest.mark.parametrize("label", ["simple", "medium", "hard"])
def test_r017_s12_every_labelled_call_turns_reasoning_off(fakes, label):
    """S-12 (OQ-078): the body carries `chat_template_kwargs.enable_thinking`
    false for every label, so the output limit holds the answer; never
    OpenRouter's `reasoning` object, which the fallback refuses."""
    models.generate(**REQUESTS[label])
    (chat,) = fakes.gateway.chat_requests()
    assert chat.metadata["label"] == label
    assert chat.body["chat_template_kwargs"] == {"enable_thinking": False}
    assert "reasoning" not in chat.body


def test_r017_s12_a_structured_answer_keeps_its_output_limit_and_format(fakes):
    """The case of ask-boris's answering call: a JSON object at 400 tokens,
    labelled medium, sent with its limit and format unchanged."""
    fmt = {"type": "json_object"}
    models.generate(HELLO, response_format=fmt, max_output_tokens=400)
    (chat,) = fakes.gateway.chat_requests()
    assert chat.metadata["label"] == "medium"
    assert chat.body["max_tokens"] == 400
    assert chat.body["response_format"] == fmt
    assert chat.body["chat_template_kwargs"] == {"enable_thinking": False}


def test_r017_s12_the_switch_is_not_shared_between_calls(fakes):
    """Each call gets its own copy; a caller or a later call cannot change it."""
    models.generate(HELLO)
    models.generate(HELLO)
    first, second = fakes.gateway.chat_requests()
    assert first.body["chat_template_kwargs"] is not second.body["chat_template_kwargs"]
    assert models.REASONING_OFF == {"chat_template_kwargs": {"enable_thinking": False}}


# -- R-017 as amended by S-13: a labelled call is sent at temperature 0


@pytest.mark.parametrize("label", ["simple", "medium", "hard"])
def test_r017_s13_every_labelled_call_is_sent_at_temperature_0(fakes, label):
    """S-13 (OQ-079): temperature 0 on every label, beside S-12's switch,
    and no seed."""
    models.generate(**REQUESTS[label])
    (chat,) = fakes.gateway.chat_requests()
    assert chat.metadata["label"] == label
    assert chat.body["temperature"] == 0
    assert chat.body["chat_template_kwargs"] == {"enable_thinking": False}
    assert "seed" not in chat.body


def test_r015_proxy_and_provider_variables_change_nothing(fakes, monkeypatch):
    dead = f"http://127.0.0.1:{closed_port()}"
    for name in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy", "ALL_PROXY"):
        monkeypatch.setenv(name, dead)
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-fake-not-a-key")
    monkeypatch.setenv("OPENAI_BASE_URL", dead)
    assert models.generate(HELLO).provider == "workers-ai"
    assert len(fakes.gateway.chat_requests()) == 1


def test_r015_the_token_is_checked_once_per_process(fakes):
    for _ in range(3):
        models.generate(HELLO)
    assert len(fakes.gateway.verify_requests()) == 1
    assert len(fakes.gateway.chat_requests()) == 3


def test_r015_the_library_sends_one_gateway_request_per_call_and_never_retries(fakes):
    fakes.gateway.workers_ai = Step(kind="error", status=502)
    fakes.set_limits({"share.openrouter": 0})
    with pytest.raises(models.ModelFault):
        models.generate(HELLO)
    assert len(fakes.gateway.chat_requests()) == 1


# -- R-016: requests are labelled


@pytest.mark.parametrize("label", ["simple", "medium", "hard"])
def test_r016_every_request_carries_exactly_one_label(fakes, store_calls, label):
    answer = models.generate(**REQUESTS[label])
    reserve = next(b for c, b in store_calls if c == "reserve")
    assert reserve["label"] == label
    assert "model" not in reserve
    (chat,) = fakes.gateway.chat_requests()
    assert chat.metadata["label"] == label
    assert answer.label == label


def test_r016_the_same_request_sent_twice_gets_the_same_label(fakes):
    first = models.generate(**REQUESTS["medium"])
    second = models.generate(**REQUESTS["medium"])
    labels = [c.metadata["label"] for c in fakes.gateway.chat_requests()]
    assert labels == ["medium", "medium"] and first.label == second.label == "medium"


def test_r016_no_model_call_is_made_to_produce_the_label(fakes):
    models.generate(**REQUESTS["hard"])
    # One gateway request in all: the call itself.
    assert len(fakes.gateway.chat_requests()) == 1


# -- R-017: the label picks the model


@pytest.mark.parametrize("label", ["simple", "medium", "hard"])
def test_r017_each_label_is_answered_by_the_model_the_map_names(fakes, label):
    answer = models.generate(**REQUESTS[label])
    assert answer.provider == "workers-ai"
    assert answer.model == fakes.gateway.model_map[label]
    assert answer.fell_back is False


def test_r017_a_request_with_an_unknown_label_is_refused_and_no_model_is_called(
    fakes, store_calls, monkeypatch
):
    monkeypatch.setattr(models, "_label", lambda request: ("enormous", 10))
    with pytest.raises(models.ModelFault, match="label"):
        models.generate(HELLO)
    assert store_calls == []
    assert fakes.gateway.requests == []


def test_r017_a_label_the_route_does_not_know_is_a_fault_and_is_given_back(fakes):
    """The route refuses a label it has no model for (400): a fault, never
    no capacity, and the reservation is given back."""
    del fakes.gateway.model_map["simple"]
    with pytest.raises(models.ModelFault) as caught:
        models.generate(HELLO)
    assert type(caught.value) is models.ModelFault and caught.value.status == 400
    assert settled(fakes)["workers-ai"] == {"reserved": 0, "used": 0}


# -- R-018: the model map and the limits are configuration


def test_r018_a_new_model_for_a_label_answers_with_no_change_to_the_caller(fakes):
    assert models.generate(HELLO).model == "@cf/example/simple"
    fakes.gateway.model_map["simple"] = "@cf/example/simple-v2"
    assert models.generate(HELLO).model == "@cf/example/simple-v2"


def test_r018_a_changed_share_is_enforced_from_the_next_call(fakes):
    models.generate(HELLO)
    fakes.set_limits({"share.workers-ai": 0, "share.openrouter": 0})
    with pytest.raises(models.LimitReached):
        models.generate(HELLO)


# -- R-019: fall back when a quota is used up


def test_r019_with_the_workers_ai_share_spent_the_fallback_answers(fakes):
    fakes.set_limits({"share.workers-ai": 1})
    answer = models.generate(HELLO)
    assert (answer.provider, answer.model, answer.fell_back) == (
        "openrouter",
        "recursive/flint-v1.1:free",
        True,
    )
    (chat,) = fakes.gateway.chat_requests()
    assert chat.metadata == {
        "label": "simple",
        "tier": "fallback",
        "fallback_allowed": False,
        "image": False,
    }
    assert answer.usage.allowance_measure == "openrouter.request"
    assert answer.usage.allowance_amount == 1.0


@pytest.mark.parametrize("refusal", [Step(kind="quota"), Step(kind="quota_code", status=400)])
def test_r019_a_quota_refusal_by_workers_ai_is_answered_by_the_fallback(fakes, refusal):
    fakes.gateway.workers_ai = refusal
    answer = models.generate(HELLO)
    assert answer.provider == "openrouter" and answer.fell_back is True
    (chat,) = fakes.gateway.chat_requests()
    assert chat.metadata["tier"] == "primary" and chat.metadata["fallback_allowed"] is True


def test_r019_a_fallback_answer_counts_one_openrouter_request_and_no_units(fakes):
    fakes.gateway.workers_ai = Step(kind="quota")
    models.generate(HELLO)
    usage = settled(fakes)
    assert usage["openrouter"] == {"reserved": 0, "used": 1}
    assert usage["workers-ai"] == {"reserved": 0, "used": 0}


def test_r019_a_workers_ai_answer_gives_back_the_held_openrouter_request(fakes):
    answer = models.generate(HELLO)
    usage = settled(fakes)
    assert usage["openrouter"] == {"reserved": 0, "used": 0}
    assert usage["workers-ai"]["reserved"] == 0
    assert usage["workers-ai"]["used"] == answer.usage.allowance_amount


# -- R-020: no capacity is reported, not hidden


@pytest.mark.parametrize(
    "refusal", [Step(kind="quota"), Step(kind="quota_code", status=500, code="example-quota-code")]
)
def test_r020_every_provider_refusing_is_no_capacity_within_5_seconds(fakes, refusal):
    fakes.gateway.workers_ai = refusal
    fakes.gateway.openrouter = refusal
    started = time.monotonic()
    with pytest.raises(models.NoCapacity) as caught:
        models.generate(HELLO)
    assert time.monotonic() - started < 5
    assert not isinstance(caught.value, models.ModelFault | models.LimitReached)
    assert caught.value.call_id is not None


def test_r020_with_no_fallback_allowed_a_workers_ai_refusal_is_no_capacity(fakes):
    fakes.set_limits({"share.openrouter": 0})
    fakes.gateway.workers_ai = Step(kind="quota")
    with pytest.raises(models.NoCapacity):
        models.generate(HELLO)
    (chat,) = fakes.gateway.chat_requests()
    assert chat.metadata["fallback_allowed"] is False


def test_r020_no_capacity_is_raised_before_the_reservation_is_given_back(fakes):
    """C009-18: giving back runs after the raise and never delays it."""
    fakes.gateway.workers_ai = fakes.gateway.openrouter = Step(kind="quota")

    on_chat(fakes, lambda: setattr(fakes.store, "delay", 1.0))
    started = time.monotonic()
    with pytest.raises(models.NoCapacity):
        models.generate(HELLO)
    assert time.monotonic() - started < 0.9
    fakes.store.delay = 0.0  # the give-back already sent still waits its second
    usage = settled(fakes)
    assert usage["workers-ai"]["reserved"] == 0 and usage["openrouter"]["reserved"] == 0


def test_r020_a_refused_call_is_given_back_and_nothing_is_counted(fakes):
    fakes.gateway.workers_ai = fakes.gateway.openrouter = Step(kind="quota")
    with pytest.raises(models.NoCapacity):
        models.generate(HELLO)
    usage = settled(fakes)
    assert usage == {
        "openrouter": {"reserved": 0, "used": 0},
        "workers-ai": {"reserved": 0, "used": 0},
    }


@pytest.mark.parametrize("status", [400, 401, 403, 500, 502, 503])
def test_r020_a_gateway_error_that_is_no_quota_refusal_is_a_fault(fakes, status):
    fakes.gateway.workers_ai = Step(kind="error", status=status)
    fakes.set_limits({"share.openrouter": 0})
    with pytest.raises(models.ModelFault) as caught:
        models.generate(HELLO)
    assert caught.value.status == status
    assert settled(fakes)["workers-ai"]["reserved"] == 0


def test_r020_a_retired_model_is_a_fault_with_status_410(fakes):
    fakes.gateway.retired.add("workers-ai/@cf/example/simple")
    fakes.set_limits({"share.openrouter": 0})
    with pytest.raises(models.ModelFault) as caught:
        models.generate(HELLO)
    assert caught.value.status == 410
    assert type(caught.value) is models.ModelFault


def test_r020_a_wrong_gateway_token_is_a_fault(fakes):
    fakes.gateway.token = "fake-gateway-token-other-0002"  # the gateway now wants another
    with pytest.raises(models.ModelFault) as caught:
        models.generate(HELLO)
    assert caught.value.status == 401


def test_r020_an_unreachable_gateway_is_a_fault_and_is_given_back(fakes):
    models.generate(HELLO)  # the token check is made and remembered
    fakes.gateway.unreachable = True
    with pytest.raises(models.ModelFault) as caught:
        models.generate(HELLO)
    assert type(caught.value) is models.ModelFault and caught.value.status is None
    assert settled(fakes)["workers-ai"]["reserved"] == 0


def test_r020_a_provider_that_does_not_answer_in_time_is_a_fault(fakes, monkeypatch):
    monkeypatch.setattr(models, "GATEWAY_SECONDS", 0.5)
    fakes.gateway.workers_ai = Step(kind="hang", delay=1.5)
    started = time.monotonic()
    with pytest.raises(models.ModelFault) as caught:
        models.generate(HELLO)
    assert time.monotonic() - started < 1.4
    assert type(caught.value) is models.ModelFault
    assert settled(fakes)["workers-ai"]["reserved"] == 0


def test_r020_an_answer_that_is_not_a_chat_completion_is_a_fault_and_stays_counted(fakes):
    """A 200 means a model may have run: the reservation stands (over-counted,
    never lost; C009-18)."""
    fakes.gateway.workers_ai = Step(kind="malformed")
    with pytest.raises(models.ModelFault) as caught:
        models.generate(HELLO)
    assert caught.value.status == 200
    assert settled(fakes)["workers-ai"]["reserved"] > 0


def test_r020_an_answer_that_does_not_say_who_answered_is_a_fault(fakes):
    """No `cf-aig-provider` and no provider prefix in the model name: a model
    may have run, so the reservation stands (C009-18)."""
    fakes.gateway.workers_ai = Step(routed_provider="")
    with pytest.raises(models.ModelFault, match="which provider") as caught:
        models.generate(HELLO)
    assert caught.value.status == 200
    assert settled(fakes)["workers-ai"]["reserved"] > 0


def test_r020_an_error_in_the_ai_error_shape_that_is_no_quota_code_is_a_fault(fakes):
    """Seen: a model that does not exist answers HTTP 400 with `internalCode`
    5007. It is a fault, however it is shaped."""
    fakes.gateway.workers_ai = Step(kind="ai_error", status=400, code=5007)
    fakes.set_limits({"share.openrouter": 0})
    with pytest.raises(models.ModelFault) as caught:
        models.generate(HELLO)
    assert type(caught.value) is models.ModelFault
    assert caught.value.status == 400
    assert settled(fakes)["workers-ai"]["reserved"] == 0


@pytest.mark.parametrize("code", [3036, "3036"])
def test_r020_a_quota_code_in_the_ai_error_shape_is_no_capacity(fakes, code):
    """The store's quota codes are matched against `internalCode` too, so a
    quota refusal in the shape of the AI error is told from a fault. (Such a
    refusal has not been seen; only the shape has.)"""
    fakes.gateway.workers_ai = Step(kind="ai_error", status=400, code=code)
    fakes.set_limits({"share.openrouter": 0})
    with pytest.raises(models.NoCapacity) as caught:
        models.generate(HELLO)
    assert not isinstance(caught.value, models.ModelFault)
    assert settled(fakes)["workers-ai"]["reserved"] == 0  # given back


def test_r020_exception_messages_hold_no_request_text_or_key(fakes):
    marker = "MARKER-PROMPT-91c3"
    fakes.gateway.workers_ai = fakes.gateway.openrouter = Step(kind="quota")
    with pytest.raises(models.NoCapacity) as caught:
        models.generate([{"role": "user", "content": marker}])
    text = str(caught.value) + repr(caught.value.args)
    for secret in (marker, DEV_GATEWAY_TOKEN, fakes.store.secret):
        assert secret not in text


# -- R-021: the answer names its model


def test_r021_the_answer_states_provider_and_model_and_every_c009_field(fakes):
    answer = models.generate(HELLO)
    assert answer.provider == "workers-ai"
    assert answer.model == "@cf/example/simple"
    assert answer.label == "simple"
    assert answer.fell_back is False
    assert answer.text == "fake answer" and answer.tool_calls == ()
    assert answer.finish_reason == "stop"
    assert (answer.usage.input_tokens, answer.usage.output_tokens) == (50, 20)
    assert answer.usage.allowance_measure == "workers_ai.unit"
    # 50 tokens in at 4,000 and 20 out at 6,000 units a million: 0.32, rounded up.
    assert answer.usage.allowance_amount == 1.0
    assert uuid.UUID(answer.call_id).version == 4
    assert answer.gateway_log_id and len(answer.gateway_log_id) == 32


def test_r021_after_a_fallback_the_answer_names_the_fallback(fakes):
    fakes.gateway.workers_ai = Step(kind="quota")
    answer = models.generate(HELLO)
    assert (answer.provider, answer.model) == ("openrouter", "recursive/flint-v1.1:free")


def test_r021_tool_calls_come_back_in_the_openai_form(fakes):
    call = {
        "id": "call_1",
        "type": "function",
        "function": {"name": "look_up", "arguments": '{"q": "x"}'},
    }
    fakes.gateway.workers_ai = Step(text=None, tool_calls=[call], finish_reason="tool_calls")
    answer = models.generate(**REQUESTS["medium"])
    assert answer.text is None
    assert answer.tool_calls == (call,)
    assert answer.finish_reason == "tool_calls"
    (chat,) = fakes.gateway.chat_requests()
    assert chat.body["tools"] == [TOOL]


def test_r021_a_structured_answer_is_requested_and_returned_as_text(fakes):
    fmt = {"type": "json_schema", "json_schema": {"name": "x", "schema": {"type": "object"}}}
    fakes.gateway.workers_ai = Step(text='{"a": 1}')
    answer = models.generate(HELLO, response_format=fmt)
    assert answer.text == '{"a": 1}'
    (chat,) = fakes.gateway.chat_requests()
    assert chat.body["response_format"] == fmt


def test_r021_a_model_name_with_its_provider_is_read_from_the_answer(fakes):
    fakes.gateway.workers_ai = Step(model="openrouter/example/free", routed_provider="")
    answer = models.generate(HELLO)
    assert (answer.provider, answer.model) == ("openrouter", "openrouter/example/free")


def test_r021_a_routed_answer_is_read_from_cf_aig_provider(fakes, store_calls):
    """Seen: the body's model is `@cf/...` with no prefix, and the header
    `cf-aig-provider` says `workers-ai`."""
    answer = models.generate(HELLO)
    assert (answer.provider, answer.model) == ("workers-ai", "@cf/example/simple")
    (chat,) = fakes.gateway.chat_requests()
    assert chat.metadata["tier"] == "primary"
    (settle,) = [b for c, b in store_calls if c == "settle"]
    assert (settle["provider"], settle["model"]) == ("workers-ai", "workers-ai/@cf/example/simple")


def test_r021_the_header_decides_over_a_step_that_says_nothing(fakes):
    """`cf-aig-step` is 0 on every answer, the fallback's too: the fallback is
    told by its provider header, never by the step."""
    fakes.gateway.workers_ai = Step(kind="quota")
    answer = models.generate(HELLO)
    assert (answer.provider, answer.model, answer.fell_back) == (
        "openrouter",
        "recursive/flint-v1.1:free",
        True,
    )
    assert answer.usage.allowance_measure == "openrouter.request"


def test_r021_a_fallback_tier_answer_is_read_from_the_header_too(fakes):
    fakes.set_limits({"share.workers-ai": 1})  # the route runs only the fallback
    answer = models.generate(HELLO)
    assert (answer.provider, answer.fell_back) == ("openrouter", True)
    (chat,) = fakes.gateway.chat_requests()
    assert chat.metadata["tier"] == "fallback"


def test_r021_the_bodys_own_provider_field_is_not_taken_for_ours(fakes):
    """An OpenRouter answer's body says `"provider": "Recursive"`: that is
    OpenRouter's upstream. With no header and no prefix the call is a fault,
    not an answer by a provider read from that field."""
    fakes.gateway.workers_ai = Step(kind="quota")
    fakes.gateway.openrouter = Step(routed_provider="")
    with pytest.raises(models.ModelFault, match="which provider"):
        models.generate(HELLO)


def test_r021_a_header_naming_an_unknown_provider_is_not_believed(fakes):
    fakes.gateway.workers_ai = Step(routed_provider="some-other-provider")
    with pytest.raises(models.ModelFault, match="which provider"):
        models.generate(HELLO)


def test_r021_a_named_model_takes_its_provider_from_the_name(fakes):
    """A call naming a model carries neither routed header; the library knows
    the provider from the name."""
    answer = models.generate(HELLO, model="workers-ai/@cf/example/named")
    assert (answer.provider, answer.fell_back) == ("workers-ai", False)
    (chat,) = fakes.gateway.chat_requests()
    assert chat.metadata is None


# -- R-023: daily cap (in development configuration; see the module docstring)


def test_r023_with_share_left_a_call_is_answered(fakes):
    assert models.generate(HELLO).text == "fake answer"


def test_r023_with_every_share_spent_the_call_is_limit_reached_and_no_model_is_called(fakes):
    fakes.set_limits({"share.workers-ai": 0, "share.openrouter": 0})
    with pytest.raises(models.LimitReached) as caught:
        models.generate(HELLO)
    assert caught.value.limit == "daily"
    assert not isinstance(caught.value, models.ModelFault | models.NoCapacity)
    assert fakes.gateway.chat_requests() == []
    assert settled(fakes) == {}  # a refused reserve writes nothing


def test_r023_after_the_cap_was_reached_calls_are_answered_the_next_day():
    clock = {"now": datetime(2026, 12, 4, 23, 59, tzinfo=UTC)}
    with ModelAccessFakes(now=lambda: clock["now"]) as f:
        f.gateway.workers_ai = Step(tokens_in=100_000, tokens_out=100_000)
        models.generate(HELLO)  # uses far more than the share of 100 units
        f.set_limits({"share.openrouter": 0})
        with pytest.raises(models.LimitReached):
            models.generate(HELLO)
        clock["now"] += timedelta(minutes=2)
        f.gateway.workers_ai = Step()
        assert models.generate(HELLO).provider == "workers-ai"


def test_r023_a_larger_max_output_reserves_more(fakes, store_calls):
    models.generate(HELLO, max_output_tokens=4_096)
    models.generate(HELLO)
    reserves = [b for c, b in store_calls if c == "reserve"]
    assert [r["tokens_out_max"] for r in reserves] == [4_096, 1_024]
    assert reserves[0]["tokens_in_estimate"] == reserves[1]["tokens_in_estimate"] > 0
    assert [c.body["max_tokens"] for c in fakes.gateway.chat_requests()] == [4_096, 1_024]


def test_r023_a_settle_out_of_time_still_returns_the_answer_and_gives_nothing_back(
    fakes, monkeypatch, store_calls
):
    """C009-26: past its 2 seconds the answer is returned with no allowance
    amount, and nothing is given back."""
    monkeypatch.setattr(models, "SETTLE_SECONDS", 0.3)

    on_chat(fakes, lambda: setattr(fakes.store, "delay", 0.8))
    started = time.monotonic()
    answer = models.generate(HELLO)
    assert time.monotonic() - started < 0.75
    assert answer.text == "fake answer"
    assert answer.usage.allowance_amount is None
    models._wait_for_give_backs()
    assert [(c, b["outcome"]) for c, b in store_calls if c == "settle"] == [("settle", "answered")]
    fakes.store.delay = 0.0
    time.sleep(0.6)  # let the late settle reach the fake before it stops


def test_r023_a_settle_that_cannot_reach_the_store_leaves_the_reservation_standing(fakes):
    on_chat(fakes, lambda: setattr(fakes.store, "unreachable", True))
    answer = models.generate(HELLO)
    assert answer.usage.allowance_amount is None
    fakes.store.unreachable = False
    usage = settled(fakes)
    assert usage["workers-ai"]["reserved"] > 0  # over-counted, never lost
    assert usage["openrouter"]["reserved"] == 1


# -- R-039: two sets of keys


def test_r039_a_production_token_in_development_fails_every_call_and_reaches_nothing():
    with ModelAccessFakes(gateway_token=PROD_GATEWAY_TOKEN) as f:
        for _ in range(2):
            with pytest.raises(models.ModelFault) as caught:
                models.generate(HELLO)
            assert type(caught.value) is models.ModelFault
            assert "environment" in str(caught.value)
        assert len(f.gateway.verify_requests()) == 1  # remembered for the process
        assert f.gateway.chat_requests() == []
        assert f.usage() == {}  # the store saw no reserve


def test_r039_a_development_token_in_production_is_refused_by_the_token_check():
    """The production path of the check, called directly; through a production
    call it is in test_models_visitors.py."""
    with ModelAccessFakes() as f:  # a gateway that knows both tokens
        config = models._Config(
            "production", f.gateway.url, DEV_GATEWAY_TOKEN, f.store.url, f.store.secret
        )
        with pytest.raises(models.ModelFault, match="environment"):
            models._check_gateway_key(config, "call")
        config = models._Config(
            "production", f.gateway.url, PROD_GATEWAY_TOKEN, f.store.url, f.store.secret
        )
        models._check_gateway_key(config, "call")  # the right one passes


@pytest.mark.parametrize("status", [401, 403, 500])
def test_r039_a_token_check_that_fails_is_a_fault_and_is_tried_again_next_call(fakes, status):
    fakes.gateway.verify_status = status
    with pytest.raises(models.ModelFault) as caught:
        models.generate(HELLO)
    assert caught.value.status == status
    assert fakes.usage() == {} and fakes.gateway.chat_requests() == []
    fakes.gateway.verify_status = None
    assert models.generate(HELLO).text == "fake answer"


def test_r039_a_token_check_that_cannot_be_made_is_a_fault(fakes, monkeypatch):
    monkeypatch.setattr(models, "TOKEN_VERIFY_URL", f"http://127.0.0.1:{closed_port()}/v")
    with pytest.raises(models.ModelFault) as caught:
        models.generate(HELLO)
    assert type(caught.value) is models.ModelFault
    assert fakes.gateway.chat_requests() == []


def test_r039_a_count_store_of_the_other_environment_is_a_fault_and_the_gateway_is_not_called():
    with ModelAccessFakes(store_env="prod") as f:
        with pytest.raises(models.ModelFault) as caught:
            models.generate(HELLO)
        assert type(caught.value) is models.ModelFault
        assert "environment" in str(caught.value)
        assert f.gateway.chat_requests() == []


def test_r039_a_reserve_answer_for_the_other_environment_is_a_fault(fakes, monkeypatch):
    real = models._store

    def other_env(config, call, body, seconds):
        response = real(config, call, body, seconds)
        if call == "reserve":
            response.body["env"] = "prod"
        return response

    monkeypatch.setattr(models, "_store", other_env)
    with pytest.raises(models.ModelFault, match="environment"):
        models.generate(HELLO)
    assert fakes.gateway.chat_requests() == []
    assert settled(fakes)["workers-ai"]["reserved"] == 0  # given back


def test_r039_a_count_store_refusing_the_secret_is_a_fault_not_no_capacity(fakes):
    fakes.store.refuse_secret = True
    with pytest.raises(models.ModelFault) as caught:
        models.generate(HELLO)
    assert caught.value.status == 401
    assert fakes.gateway.chat_requests() == []


# -- R-048: development cannot use up what visitors need


def test_r048_development_past_its_share_is_refused_with_limit_reached(fakes):
    fakes.set_limits({"share.workers-ai": 0, "share.openrouter": 0})
    with pytest.raises(models.LimitReached) as caught:
        models.generate(HELLO)
    assert caught.value.limit == "daily"
    assert fakes.gateway.chat_requests() == []


def test_r048_development_reserves_before_it_calls(fakes, store_calls):
    """The share is checked by reserve before the gateway is called, so
    calls at once cannot overshoot it."""
    on_chat(fakes, lambda: store_calls.append(("gateway", {})))
    models.generate(HELLO)
    assert [c for c, _ in store_calls] == ["reserve", "gateway", "settle"]


# -- R-056: counts outlast a sleeping service; the store fails closed


@pytest.mark.parametrize("how", ["unreachable", "slow", "error", "closed"])
def test_r056_a_count_store_that_cannot_be_reached_is_no_capacity_and_the_gateway_is_not_called(
    fakes, monkeypatch, how
):
    if how == "unreachable":
        fakes.store.unreachable = True
    elif how == "slow":
        fakes.store.delay = 2.5
    elif how == "error":
        fakes.store.store.batch([("delete from limits", [])])  # the store answers 500
    else:
        monkeypatch.setenv("PLATFORM_COUNT_STORE_URL", f"http://127.0.0.1:{closed_port()}")
    started = time.monotonic()
    with pytest.raises(models.NoCapacity) as caught:
        models.generate(HELLO)
    assert time.monotonic() - started < 5
    assert not isinstance(caught.value, models.ModelFault)
    assert fakes.gateway.chat_requests() == []
    fakes.store.delay = 0.0
    fakes.store.unreachable = False


def test_r056_a_reserve_that_timed_out_is_given_back(fakes, store_calls):
    fakes.store.delay = 2.5
    with pytest.raises(models.NoCapacity):
        models.generate(HELLO)
    models._wait_for_give_backs()
    calls = [(c, b.get("outcome")) for c, b in store_calls]
    assert calls == [("reserve", None), ("settle", "not_sent")]
    assert store_calls[0][1]["id"] == store_calls[1][1]["id"]
    fakes.store.delay = 0.0


@pytest.mark.parametrize(
    "answer",
    [
        {"env": "dev"},
        {"env": "dev", "refused": None, "tier": "secondary", "fallback_allowed": True},
        {"env": "dev", "refused": "weekly", "tier": None},
        {"env": "dev", "refused": None, "tier": "primary", "fallback_allowed": "yes"},
        {
            "env": "dev",
            "refused": None,
            "tier": "fallback",
            "fallback_allowed": True,
            "quota_codes": [],
        },
        {"env": "dev", "refused": None, "tier": "primary", "fallback_allowed": True},
        None,
    ],
)
def test_r056_a_reserve_answer_not_understood_fails_closed(fakes, monkeypatch, answer):
    def odd(config, call, body, seconds):
        return models._Response(200, {}, answer)

    monkeypatch.setattr(models, "_store", odd)
    with pytest.raises(models.ModelFault) as caught:
        models.generate(HELLO)
    assert type(caught.value) is models.ModelFault
    assert fakes.gateway.chat_requests() == []


def test_r056_counts_live_in_the_store_not_in_the_process(fakes):
    """Development usage recorded by one process (a CI run) is counted
    against the same share when another process (the owner's machine) calls
    on the same day."""
    fakes.gateway.workers_ai = Step(tokens_in=100_000, tokens_out=100_000)
    models.generate(HELLO)
    models._reset_process_state()  # a new process: nothing remembered
    fakes.set_limits({"share.openrouter": 0})
    with pytest.raises(models.LimitReached):
        models.generate(HELLO)
    assert settled(fakes)["workers-ai"]["used"] >= 100


def test_r039_a_production_call_with_no_known_token_id_sends_nothing_and_holds_no_key(
    monkeypatch,
):
    """The production gateway token's id has not been read, so the library
    holds none: a production call fails closed with `ModelFault` before the
    token check, the count store or the gateway is touched."""
    with ModelAccessFakes("production") as f:
        # Undone before the fakes stop, which put back the library's own.
        with monkeypatch.context() as patch:
            patch.setattr(models, "GATEWAY_TOKEN_IDENTIFIERS", {"development": "0" * 32})
            for _ in range(2):
                with pytest.raises(models.ModelFault) as caught:
                    models.generate(HELLO, visitor_address=models.NOT_A_VISITOR)
                assert type(caught.value) is models.ModelFault
                assert PROD_GATEWAY_TOKEN not in str(caught.value)
            with pytest.raises(models.ModelFault):
                models.embed(["alpha"])
        assert f.gateway.requests == []  # not even the token check
        assert f.usage() == {}  # the store saw no reserve


def test_r039_the_shipped_library_holds_both_gateway_token_ids():
    """Since go-live (2026-12-08) the library knows the production gateway
    token's id as well as the development one's."""
    assert set(models.GATEWAY_TOKEN_IDENTIFIERS) == {"development", "production"}
