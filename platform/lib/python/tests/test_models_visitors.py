"""The visitor and question part of ``portfolio_platform.models`` (task T-13;
requirements R-022 and R-053, and the production path of R-023, R-039, R-048
and R-056 that T-12 could not reach) against the fake gateway and the fake
count store Worker, through ``ModelAccessFakes``. Each test names the
requirement it proves; C-009 rules are named in the docstrings.

The fake count store counts questions as the Worker does (T-25), so what is
proven here is the library's part: what it sends in ``reserve``, what it
refuses before sending, what it makes of the store's refusals, the order of
its give-backs, and what it never keeps or says. The Worker's own counting is
proven by its tests and the shared examples.

Addresses are in the documentation ranges (RFC 5737, RFC 3849); the key
strings are made up.
"""

from __future__ import annotations

import gc
import logging
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

import pytest
from conftest import MARKER_ADDRESS

from portfolio_platform import models
from portfolio_platform_fakes.gateway import Step
from portfolio_platform_fakes.model_access import (
    DEV_GATEWAY_TOKEN,
    ModelAccessFakes,
)

HELLO = [{"role": "user", "content": "hello"}]
MARKER_TEXT = "marker prompt text 7d41c0e2"
V6 = "2001:db8:1:2:aaaa:bbbb:cccc:dddd"  # documentation range (RFC 3849)
V6_CUT = "2001:db8:1:2::"
NO_VISITOR_LIMITS = {"share.workers-ai": 100_000, "share.openrouter": 0}


def limits(**over) -> dict:
    return {**NO_VISITOR_LIMITS, **over}


@pytest.fixture
def prod():
    with ModelAccessFakes("production", limits=limits()) as f:
        yield f


@pytest.fixture
def dev():
    with ModelAccessFakes("development", limits=limits()) as f:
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


def ask(q: models.Question, **kwargs) -> models.Answer:
    return q.generate(HELLO, max_output_tokens=16, **kwargs)


def one_question(address: str, calls: int = 1) -> models.Answer:
    with models.question(address) as q:
        for _ in range(calls):
            answer = ask(q)
    return answer


def reserves(store_calls) -> list[dict]:
    return [b for c, b in store_calls if c == "reserve"]


def visitor_total(f: ModelAccessFakes) -> int:
    models._wait_for_give_backs()
    return sum(r["n"] for r in f.store.store.dump()["visitor_counts"])


def nothing_sent(f: ModelAccessFakes, store_calls) -> None:
    assert f.gateway.requests == []  # not even the token check
    assert store_calls == []


# -- R-022: the question object and the limits it carries (C009-9, C009-21,
# C009-23, C009-31)


def test_r022_a_question_is_answered_up_to_its_sixth_counted_call(prod):
    with models.question(MARKER_ADDRESS) as q:
        answers = [ask(q) for _ in range(6)]
    assert [a.text for a in answers] == ["fake answer"] * 6
    assert len(prod.gateway.chat_requests()) == 6
    assert visitor_total(prod) == 1  # six calls, one question


def test_r022_the_seventh_counted_call_is_refused_and_no_model_is_called(prod):
    with models.question(MARKER_ADDRESS) as q:
        for _ in range(6):
            ask(q)
        with pytest.raises(models.LimitReached) as caught:
            ask(q)
    assert caught.value.limit == "per_question"
    assert not isinstance(caught.value, models.ModelFault | models.NoCapacity)
    assert caught.value.call_id
    assert len(prod.gateway.chat_requests()) == 6  # the seventh reached no model
    assert visitor_total(prod) == 1  # the visitor's count of questions did not change


def test_r022_the_first_call_of_an_eleventh_question_is_refused_and_no_model_is_called(prod):
    for _ in range(10):
        one_question(MARKER_ADDRESS)
    assert visitor_total(prod) == 10
    chats = len(prod.gateway.chat_requests())
    with models.question(MARKER_ADDRESS) as q:
        with pytest.raises(models.LimitReached) as caught:
            ask(q)
    assert caught.value.limit == "per_visitor"
    assert len(prod.gateway.chat_requests()) == chats
    assert visitor_total(prod) == 10


def test_r022_a_visitor_at_ten_questions_can_finish_a_question_already_counted(prod):
    with models.question(MARKER_ADDRESS) as open_one:
        ask(open_one)  # counted at its first call
        for _ in range(9):
            one_question(MARKER_ADDRESS)
        assert visitor_total(prod) == 10
        assert ask(open_one).text == "fake answer"  # a further call within its 6
        with models.question(MARKER_ADDRESS) as eleventh:
            with pytest.raises(models.LimitReached) as caught:
                ask(eleventh)
        assert caught.value.limit == "per_visitor"


def test_r022_another_visitor_is_answered_when_one_is_at_the_limit(prod):
    for _ in range(10):
        one_question("203.0.113.8")
    with models.question("203.0.113.8") as q, pytest.raises(models.LimitReached):
        ask(q)
    assert one_question("203.0.113.9").text == "fake answer"


def test_r022_the_visitors_questions_are_answered_again_the_next_day():
    clock = {"now": datetime(2026, 12, 4, 12, 0, tzinfo=UTC)}
    with ModelAccessFakes("production", limits=limits(), now=lambda: clock["now"]):
        for _ in range(10):
            one_question(MARKER_ADDRESS)
        with models.question(MARKER_ADDRESS) as q, pytest.raises(models.LimitReached):
            ask(q)
        clock["now"] += timedelta(days=1)
        assert one_question(MARKER_ADDRESS).text == "fake answer"


def test_r022_a_question_running_at_midnight_utc_is_a_new_question_with_its_own_six():
    clock = {"now": datetime(2026, 12, 4, 23, 59, tzinfo=UTC)}
    with ModelAccessFakes("production", limits=limits(), now=lambda: clock["now"]) as f:
        with models.question(MARKER_ADDRESS) as q:
            for _ in range(6):
                ask(q)
            with pytest.raises(models.LimitReached):
                ask(q)
            clock["now"] += timedelta(minutes=2)
            for _ in range(6):  # the same object, a new day: a new question
                ask(q)
            with pytest.raises(models.LimitReached) as caught:
                ask(q)
        assert caught.value.limit == "per_question"
        # The Worker deletes the earlier day's rows at the day's first call.
        rows = f.store.store.dump()["visitor_counts"]
        assert [(r["day"], r["n"]) for r in rows] == [("2026-12-05", 1)]


def test_r022_another_question_of_the_same_visitor_is_a_question_of_its_own(prod):
    """The spec's "another demo" criterion as the library can show it: the
    library knows no demo, only questions, and a second question opened for
    the same address while the first holds 6 calls is answered."""
    with models.question(MARKER_ADDRESS) as first:
        for _ in range(6):
            ask(first)
        with models.question(MARKER_ADDRESS) as other:
            assert ask(other).text == "fake answer"
    assert visitor_total(prod) == 2


def test_r022_questions_count_per_address_whichever_demo_opened_them(prod, store_calls):
    """6 questions from one service and 4 from another are 10 of the same
    visitor: the library sends the address only, so the count is the store's
    and a new question is refused."""
    for _ in range(6):
        one_question(MARKER_ADDRESS)
    models._reset_process_state()  # "another service" is another process
    for _ in range(4):
        one_question(MARKER_ADDRESS)
    assert len({b["visitor"] for b in reserves(store_calls)}) == 1
    with models.question(MARKER_ADDRESS) as q, pytest.raises(models.LimitReached) as caught:
        ask(q)
    assert caught.value.limit == "per_visitor"


def test_r022_a_call_refused_by_a_provider_or_failed_counts_nowhere(prod):
    """A refused or failed call is given back, and a question no model
    answered does not count toward the visitor's 10."""
    prod.gateway.workers_ai = Step(kind="quota")
    with models.question(MARKER_ADDRESS) as q, pytest.raises(models.NoCapacity):
        ask(q)
    assert visitor_total(prod) == 0
    prod.gateway.workers_ai = Step(kind="error", status=502)
    with models.question(MARKER_ADDRESS) as q, pytest.raises(models.ModelFault):
        ask(q)
    assert visitor_total(prod) == 0
    assert prod.store.store.dump()["questions"] == []


def test_r022_a_call_refused_by_a_limit_counts_nowhere(prod):
    for _ in range(10):
        one_question(MARKER_ADDRESS)
    with models.question(MARKER_ADDRESS) as q, pytest.raises(models.LimitReached):
        ask(q)
    assert visitor_total(prod) == 10
    assert len(prod.store.store.dump()["questions"]) == 10


def test_r022_a_failed_call_gives_back_its_place_in_the_question(prod):
    with models.question(MARKER_ADDRESS) as q:
        for _ in range(5):
            ask(q)
        prod.gateway.workers_ai = Step(kind="error", status=502)
        with pytest.raises(models.ModelFault):
            ask(q)  # held a place, then given back
        prod.gateway.workers_ai = Step()
        assert ask(q).text == "fake answer"  # the sixth counted call
        with pytest.raises(models.LimitReached):
            ask(q)


def test_r022_a_questions_pending_give_back_is_sent_before_its_next_reserve(prod, monkeypatch):
    """Design, "Per-visitor limit", Retry: the give-back of the failed call
    ends before the retry's reserve begins, so the retry is not refused
    because of the call it retries. The give-back is made slow here, so a
    library that did not wait would refuse the retry."""
    events: list[tuple[str, str | None, str]] = []
    real = models._store

    def slow(config, call, body, seconds):
        outcome = body.get("outcome")
        events.append((call, outcome, "start"))
        if call == "settle" and outcome == "failed":
            time.sleep(0.4)
        try:
            return real(config, call, body, seconds)
        finally:
            events.append((call, outcome, "end"))

    monkeypatch.setattr(models, "_store", slow)
    with models.question(MARKER_ADDRESS) as q:
        for _ in range(5):
            ask(q)
        prod.gateway.workers_ai = Step(kind="error", status=502)
        with pytest.raises(models.ModelFault):
            ask(q)
        prod.gateway.workers_ai = Step()
        events.clear()
        assert ask(q).text == "fake answer"  # the retry: the sixth that counts
    given_back = events.index(("settle", "failed", "end"))
    assert given_back < events.index(("reserve", None, "start"))


def test_r022_without_the_wait_the_retry_would_be_refused(prod, monkeypatch):
    """The control of the test above: the same run with the wait taken out.
    The failed call still holds its place in the store when the retry's
    reserve arrives, so the retry is the seventh."""
    real = models._store

    def slow(config, call, body, seconds):
        if call == "settle" and body.get("outcome") == "failed":
            time.sleep(0.4)
        return real(config, call, body, seconds)

    monkeypatch.setattr(models, "_store", slow)
    monkeypatch.setattr(models._Pending, "wait", lambda self: None)
    with models.question(MARKER_ADDRESS) as q:
        for _ in range(5):
            ask(q)
        prod.gateway.workers_ai = Step(kind="error", status=502)
        with pytest.raises(models.ModelFault):
            ask(q)
        prod.gateway.workers_ai = Step()
        with pytest.raises(models.LimitReached) as caught:
            ask(q)
        assert caught.value.limit == "per_question"
    models._wait_for_give_backs()


def test_r022_a_give_back_of_one_question_does_not_delay_another(prod, monkeypatch):
    real = models._store

    def slow(config, call, body, seconds):
        if call == "settle" and body.get("outcome") == "failed":
            time.sleep(0.8)
        return real(config, call, body, seconds)

    monkeypatch.setattr(models, "_store", slow)
    prod.gateway.workers_ai = Step(kind="error", status=502)
    with models.question(MARKER_ADDRESS) as failing, pytest.raises(models.ModelFault):
        ask(failing)
    prod.gateway.workers_ai = Step()
    started = time.monotonic()
    one_question("203.0.113.8")  # another question: no waiting for the first's give-back
    assert time.monotonic() - started < 0.6
    models._wait_for_give_backs()


def test_r022_calls_of_one_question_made_at_the_same_moment_cannot_pass_six(prod):
    outcomes: list[str] = []
    lock = threading.Lock()
    with models.question(MARKER_ADDRESS) as q:

        def call(_):
            try:
                ask(q)
                result = "answered"
            except models.LimitReached as e:
                result = e.limit
            with lock:
                outcomes.append(result)

        with ThreadPoolExecutor(12) as pool:
            list(pool.map(call, range(12)))
    assert sorted(outcomes) == ["answered"] * 6 + ["per_question"] * 6
    assert len(prod.gateway.chat_requests()) == 6


def test_r022_each_question_sends_its_own_random_identifier(prod, store_calls):
    with models.question(MARKER_ADDRESS) as a:
        ask(a)
        ask(a)
    with models.question(MARKER_ADDRESS) as b:
        ask(b)
    first, second, third = reserves(store_calls)
    assert first["question"] == second["question"] != third["question"]
    assert all(len(r["question"]) == 36 for r in (first, second, third))
    assert MARKER_ADDRESS.replace(".", "") not in first["question"].replace("-", "")


def test_r022_no_argument_sets_the_identifier_and_no_attribute_reads_it(prod, store_calls):
    import inspect

    assert list(inspect.signature(models.question).parameters) == ["visitor_address"]
    assert list(inspect.signature(models.Question.generate).parameters) == [
        "self",
        "messages",
        "tools",
        "response_format",
        "max_output_tokens",
    ]
    with models.question(MARKER_ADDRESS) as q:
        ask(q)
        sent = reserves(store_calls)[0]
        public = [n for n in dir(q) if not n.startswith("_")]
        assert public == ["generate"]
        for text in (repr(q), str(q)):
            assert sent["question"] not in text
            assert MARKER_ADDRESS not in text


def test_r022_opening_a_question_sends_nothing_and_counts_nothing(prod, store_calls):
    with models.question(MARKER_ADDRESS):
        pass
    nothing_sent(prod, store_calls)
    assert visitor_total(prod) == 0


@pytest.mark.parametrize("environment", ["development", "production"])
def test_r022_q_generate_outside_its_block_is_invalid_and_nothing_is_sent(environment, store_calls):
    """C009-9, C009-31: before the block and after it, in both environments."""
    with ModelAccessFakes(environment, limits=limits()) as f:
        q = models.question(MARKER_ADDRESS)
        with pytest.raises(models.InvalidCall):
            ask(q)
        with q:
            ask(q)
        del store_calls[:]
        before = len(f.gateway.requests)
        with pytest.raises(models.InvalidCall) as caught:
            ask(q)
        assert MARKER_ADDRESS not in str(caught.value)
        assert (store_calls, len(f.gateway.requests)) == ([], before)
        with pytest.raises(models.InvalidCall), q:  # a question is used once
            pass


@pytest.mark.parametrize("environment", ["development", "production"])
@pytest.mark.parametrize("address", [MARKER_ADDRESS, V6, "", "not an address", 5])
def test_r022_generate_with_a_visitors_address_is_invalid_and_nothing_is_sent(
    environment, address, store_calls
):
    with ModelAccessFakes(environment, limits=limits()) as f:
        with pytest.raises(models.InvalidCall) as caught:
            models.generate(HELLO, visitor_address=address)
        if address in (MARKER_ADDRESS, V6):
            assert address not in str(caught.value)
        assert caught.value.call_id is None
        nothing_sent(f, store_calls)


@pytest.mark.parametrize(
    "address",
    [None, "", "not an address", "203.0.113.999", "203.0.113.7/24", " 203.0.113.7", "1", 5],
)
def test_r022_in_production_question_refuses_what_is_not_an_address(address, store_calls):
    """C009-9, C009-22, C009-31: raised by question() itself, nothing sent."""
    with ModelAccessFakes("production", limits=limits()) as f:
        with pytest.raises(models.InvalidCall) as caught:
            models.question(address)
        assert caught.value.__cause__ is None and caught.value.__context__ is None
        if isinstance(address, str) and len(address) > 3:
            assert address not in str(caught.value)
        nothing_sent(f, store_calls)


@pytest.mark.parametrize("address", [None, "not an address", 5])
def test_r022_in_development_question_does_not_check_the_address(dev, address):
    with models.question(address) as q:
        assert ask(q).text == "fake answer"


def test_r022_in_development_neither_the_address_nor_a_question_is_sent(dev, store_calls):
    """C009-9, C009-23: no visitor or question is ever counted in development,
    and the address is not used, so it is not sent."""
    with models.question(MARKER_ADDRESS) as q:
        for _ in range(8):  # past 6: no cap in development
            ask(q)
    assert len(dev.gateway.chat_requests()) == 8
    for body in reserves(store_calls):
        assert "visitor" not in body and "question" not in body
    assert MARKER_ADDRESS not in repr(store_calls)
    assert dev.store.store.dump()["visitor_counts"] == []


def test_r022_generate_with_neither_is_answered_in_development(dev, store_calls):
    assert models.generate(HELLO, max_output_tokens=16).text == "fake answer"
    assert "visitor" not in reserves(store_calls)[0]


def test_r022_generate_with_not_a_visitor_in_development_sends_no_visitor(dev, store_calls):
    models.generate(HELLO, visitor_address=models.NOT_A_VISITOR, max_output_tokens=16)
    assert "visitor" not in reserves(store_calls)[0]


def test_r022_a_production_call_with_neither_is_invalid_and_nothing_is_sent(prod, store_calls):
    """C009-9, C009-21: forgetting the address cannot skip the limit."""
    with pytest.raises(models.InvalidCall) as caught:
        models.generate(HELLO)
    assert type(caught.value) is models.InvalidCall
    assert caught.value.call_id is None
    nothing_sent(prod, store_calls)


def test_r022_generate_with_not_a_visitor_in_production_counts_for_no_visitor(prod, store_calls):
    for _ in range(8):  # no cap of 6, no visitor
        answer = models.generate(HELLO, visitor_address=models.NOT_A_VISITOR, max_output_tokens=16)
    assert answer.text == "fake answer"
    for body in reserves(store_calls):
        assert body["visitor"] == "NOT_A_VISITOR"
        assert "question" not in body
    assert prod.store.store.dump()["visitor_counts"] == []
    assert prod.store.store.dump()["questions"] == []


def test_r022_a_question_opened_with_not_a_visitor_counts_for_no_visitor(prod, store_calls):
    """C009-31: the same agent code serves work no visitor caused; no cap."""
    with models.question(models.NOT_A_VISITOR) as q:
        for _ in range(8):
            ask(q)
    for body in reserves(store_calls):
        assert body["visitor"] == "NOT_A_VISITOR"
        assert "question" not in body
    assert prod.store.store.dump()["visitor_counts"] == []


def test_r022_a_visitors_call_sends_the_address_and_the_question_to_reserve(prod, store_calls):
    one_question("203.0.113.8")
    (body,) = reserves(store_calls)
    assert body["visitor"] == "203.0.113.8"
    assert body["question"]
    assert set(body) == {
        "id",
        "kind",
        "label",
        "image",
        "tokens_in_estimate",
        "tokens_out_max",
        "visitor",
        "question",
    }


@pytest.mark.parametrize(
    ("address", "sent"),
    [
        ("203.0.113.8", "203.0.113.8"),
        (V6, V6_CUT),
        ("2001:DB8:1:2::1", V6_CUT),
        ("2001:db8:1:2:ffff:ffff:ffff:ffff", V6_CUT),
        ("2001:db8:1:3::1", "2001:db8:1:3::"),
        ("::1", "::"),
        ("fe80::1%eth0", "fe80::"),
        ("::ffff:203.0.113.8", "203.0.113.8"),
    ],
)
def test_r022_an_ipv6_address_is_cut_to_its_first_64_bits_before_it_is_sent(address, sent):
    assert models._cut_address(address) == sent


def test_r022_two_addresses_of_one_ipv6_block_are_one_visitor(store_calls):
    with ModelAccessFakes("production", limits=limits(**{"visitor.limit": 1})) as f:
        assert one_question(V6).text == "fake answer"
        with models.question("2001:db8:1:2:ffff::9") as q, pytest.raises(models.LimitReached):
            ask(q)
        assert one_question("2001:db8:1:3::1").text == "fake answer"  # another block
        assert {b["visitor"] for b in reserves(store_calls)} >= {V6_CUT}
        assert visitor_total(f) == 2


def test_r022_ipv4_mapped_visitors_are_not_one_block(store_calls):
    """Interpretation: an IPv4-mapped IPv6 address is the IPv4 address it
    carries; cut to 64 bits it would put every such visitor in one count."""
    with ModelAccessFakes("production", limits=limits(**{"visitor.limit": 1})):
        one_question("::ffff:203.0.113.8")
        assert one_question("::ffff:203.0.113.9").text == "fake answer"


def test_r022_the_address_the_helper_returned_is_the_address_sent(prod, store_calls, monkeypatch):
    monkeypatch.setitem(models._ADDRESS_HEADERS, "railway", "X-Test-Client-Address")
    headers = {"x-test-client-address": "203.0.113.8", "X-Forwarded-For": "203.0.113.99"}
    address = models.address_from_headers(headers, "railway")
    assert address == "203.0.113.8"
    one_question(address)
    assert reserves(store_calls)[0]["visitor"] == "203.0.113.8"


def test_r022_address_from_headers_reads_the_one_header_of_the_host(monkeypatch):
    monkeypatch.setitem(models._ADDRESS_HEADERS, "railway", "X-Test-Railway-Address")
    monkeypatch.setitem(models._ADDRESS_HEADERS, "vercel", "X-Test-Vercel-Address")
    both = {"X-Test-Railway-Address": "203.0.113.1", "x-test-vercel-address": "203.0.113.2"}
    assert models.address_from_headers(both, "railway") == "203.0.113.1"
    assert models.address_from_headers(both, "vercel") == "203.0.113.2"
    assert models.address_from_headers({"X-TEST-RAILWAY-ADDRESS": "2001:db8::1"}, "railway") == (
        "2001:db8::1"  # as the host gave it: not cut here
    )
    assert models.address_from_headers({}, "railway") is None
    assert models.address_from_headers({"X-Test-Railway-Address": ""}, "railway") is None
    forgeable = {"X-Forwarded-For": "203.0.113.5", "X-Real-IP": "203.0.113.6", "Forwarded": "x"}
    assert models.address_from_headers(forgeable, "railway") is None  # only the one named
    assert models.address_from_headers(forgeable, "vercel") is None
    with pytest.raises(models.InvalidCall):
        models.address_from_headers(both, "heroku")  # type: ignore[arg-type]


def test_r022_on_railway_the_address_is_read_from_x_real_ip_and_from_nothing_else():
    """T-03, seen on 2026-12-04 (OQ-063): Railway sets X-Real-Ip itself and
    passes on every other address-like header a caller sends (C009-22)."""
    assert models._ADDRESS_HEADERS["railway"] == "X-Real-Ip"
    as_railway_sends = {
        "X-Real-Ip": "203.0.113.6",
        "X-Forwarded-For": "203.0.113.6, 198.51.100.1",
        "Forwarded": "for=203.0.113.9",
        "True-Client-Ip": "203.0.113.9",
        "Cf-Connecting-Ip": "203.0.113.9",
        "X-Envoy-External-Address": "203.0.113.9",
    }
    assert models.address_from_headers(as_railway_sends, "railway") == "203.0.113.6"
    assert models.address_from_headers({"x-real-ip": "203.0.113.6"}, "railway") == "203.0.113.6"
    without = {k: v for k, v in as_railway_sends.items() if k != "X-Real-Ip"}
    assert models.address_from_headers(without, "railway") is None


def test_r022_on_vercel_the_helper_finds_no_address_so_a_visitor_call_fails_closed():
    """Vercel's header is not known yet (C009-22), so no header is read there."""
    assert models._ADDRESS_HEADERS["vercel"] is None
    headers = {"X-Forwarded-For": "203.0.113.5", "X-Real-IP": "203.0.113.6"}
    assert models.address_from_headers(headers, "vercel") is None


def test_r022_a_limit_refusal_is_not_a_fault_and_carries_a_call_id(prod):
    for _ in range(10):
        one_question(MARKER_ADDRESS)
    with models.question(MARKER_ADDRESS) as q, pytest.raises(models.LimitReached) as caught:
        ask(q)
    assert caught.value.call_id
    assert caught.value.limit == "per_visitor"


def test_r022_with_every_share_spent_the_refusal_is_daily_whatever_the_visitors_counts():
    """C009-15: per_visitor and per_question only when share is left."""
    with ModelAccessFakes("production", limits=limits()) as f:
        for _ in range(10):
            one_question(MARKER_ADDRESS)
        f.set_limits({"share.workers-ai": 0, "share.openrouter": 0})
        with models.question(MARKER_ADDRESS) as q, pytest.raises(models.LimitReached) as caught:
            ask(q)
        assert caught.value.limit == "daily"


# -- R-023: the daily cap on the production path


def test_r023_in_production_with_share_left_a_visitors_call_is_answered(prod):
    assert one_question(MARKER_ADDRESS).text == "fake answer"
    assert models.generate(HELLO, visitor_address=models.NOT_A_VISITOR).text == "fake answer"


def test_r023_in_production_with_every_share_spent_no_model_is_called(prod, store_calls):
    prod.set_limits({"share.workers-ai": 0, "share.openrouter": 0})
    with models.question(MARKER_ADDRESS) as q, pytest.raises(models.LimitReached) as caught:
        ask(q)
    assert caught.value.limit == "daily"
    with pytest.raises(models.LimitReached) as caught:
        models.generate(HELLO, visitor_address=models.NOT_A_VISITOR)
    assert caught.value.limit == "daily"
    assert prod.gateway.chat_requests() == []
    assert visitor_total(prod) == 0  # a refused call counts nowhere


def test_r023_in_production_the_cap_reached_one_day_is_gone_the_next():
    clock = {"now": datetime(2026, 12, 4, 23, 59, tzinfo=UTC)}
    with ModelAccessFakes(
        "production", limits=limits(**{"share.workers-ai": 1}), now=lambda: clock["now"]
    ) as f:
        f.gateway.workers_ai = Step(tokens_in=10_000_000, tokens_out=10_000_000)
        one_question(MARKER_ADDRESS)  # spends far more than the share
        with models.question(MARKER_ADDRESS) as q, pytest.raises(models.LimitReached) as caught:
            ask(q)
        assert caught.value.limit == "daily"
        clock["now"] += timedelta(minutes=2)
        f.gateway.workers_ai = Step()
        assert one_question(MARKER_ADDRESS).text == "fake answer"


# -- R-039: the production token, now through a real production call


def test_r039_a_development_token_in_production_fails_every_call_and_reaches_no_model():
    with ModelAccessFakes("production", limits=limits(), gateway_token=DEV_GATEWAY_TOKEN) as f:
        for _ in range(2):
            with pytest.raises(models.ModelFault) as caught:
                models.generate(HELLO, visitor_address=models.NOT_A_VISITOR)
            assert type(caught.value) is models.ModelFault
        with models.question(MARKER_ADDRESS) as q, pytest.raises(models.ModelFault):
            ask(q)
        assert f.gateway.chat_requests() == []
        assert f.store.store.dump()["visitor_counts"] == []  # no reserve was made


# -- R-048: development cannot use up what visitors need (criterion 2)


def test_r048_a_production_call_is_answered_beside_a_spent_development_share():
    with ModelAccessFakes("development", limits=limits()) as dev:
        dev.set_limits({"share.workers-ai": 0, "share.openrouter": 0})
        with pytest.raises(models.LimitReached) as caught:
            models.generate(HELLO)
        assert caught.value.limit == "daily"
        with ModelAccessFakes("production", limits=limits()) as prod:  # its own store
            assert one_question(MARKER_ADDRESS).text == "fake answer"
            assert models.generate(HELLO, visitor_address=models.NOT_A_VISITOR).provider == (
                "workers-ai"
            )
            assert len(prod.gateway.chat_requests()) == 2
        with pytest.raises(models.LimitReached):  # development is still refused
            models.generate(HELLO)
        assert dev.gateway.chat_requests() == []


# -- R-056: counts outlast a sleeping service, and fail closed (production)


def test_r056_a_visitors_count_of_questions_survives_the_service_sleeping(store_calls):
    """4 questions, then a new process: the count is still 4, so a fifth is
    answered and a sixth refused when the limit is 5."""
    with ModelAccessFakes("production", limits=limits(**{"visitor.limit": 5})) as f:
        for _ in range(4):
            one_question(MARKER_ADDRESS)
        assert visitor_total(f) == 4
        models._reset_process_state()  # the service sleeps and wakes
        assert visitor_total(f) == 4
        assert one_question(MARKER_ADDRESS).text == "fake answer"
        with models.question(MARKER_ADDRESS) as q, pytest.raises(models.LimitReached) as caught:
            ask(q)
        assert caught.value.limit == "per_visitor"


@pytest.mark.parametrize("switch", ["unreachable", "slow"])
def test_r056_in_production_a_store_that_cannot_be_reached_is_no_capacity_and_no_model_is_called(
    prod, switch, monkeypatch
):
    if switch == "unreachable":
        prod.store.unreachable = True
    else:
        monkeypatch.setattr(models, "RESERVE_SECONDS", 0.3)
        prod.store.delay = 1.0
    started = time.monotonic()
    with models.question(MARKER_ADDRESS) as q, pytest.raises(models.NoCapacity):
        ask(q)
    with pytest.raises(models.NoCapacity):
        models.generate(HELLO, visitor_address=models.NOT_A_VISITOR)
    assert time.monotonic() - started < 5
    assert prod.gateway.chat_requests() == []
    prod.store.unreachable = False
    prod.store.delay = 0.0
    time.sleep(1.1)  # let the slow reserves end before the fake stops


def test_r056_in_production_a_store_answering_for_development_is_a_fault():
    with ModelAccessFakes("production", store_env="dev", limits=limits()) as f:
        with models.question(MARKER_ADDRESS) as q, pytest.raises(models.ModelFault) as caught:
            ask(q)
        assert type(caught.value) is models.ModelFault
        assert f.gateway.chat_requests() == []


# -- R-053: the address is not kept by the library


def _everything_raised(f: ModelAccessFakes) -> list[BaseException]:
    """Every kind of outcome a visitor's call ends in, with the exceptions."""
    caught: list[BaseException] = []

    def attempt(action):
        try:
            action()
        except models.ModelAccessError as e:
            caught.append(e)

    for address in (MARKER_ADDRESS, V6):
        attempt(lambda a=address: models.question("x" + a))  # not an address
        attempt(lambda a=address: models.generate(HELLO, visitor_address=a))
        attempt(lambda a=address: models.generate(HELLO, tools=5, visitor_address=a))  # type: ignore[arg-type]
        with models.question(address) as q:
            f.gateway.workers_ai = Step(kind="error", status=502)
            attempt(lambda: ask(q))  # a fault
            f.gateway.workers_ai = Step(kind="quota")
            attempt(lambda: ask(q))  # no capacity
            f.gateway.workers_ai = Step()
            f.store.unreachable = True
            attempt(lambda: ask(q))  # store unreachable
            f.store.unreachable = False
            for _ in range(7):
                attempt(lambda: ask(q))  # the seventh: per_question
        attempt(lambda: ask(q))  # outside the block
        for _ in range(10):
            try:
                one_question(address)
            except models.LimitReached as e:
                caught.append(e)
    return caught


def test_r053_the_address_is_in_no_exception_message_log_line_or_output(
    prod, caplog, capsys, store_calls
):
    caplog.set_level(logging.DEBUG)
    raised = _everything_raised(prod)
    models._wait_for_give_backs()
    kinds = {type(e) for e in raised}
    assert {models.LimitReached, models.NoCapacity, models.ModelFault, models.InvalidCall} <= kinds
    limits_seen = {e.limit for e in raised if isinstance(e, models.LimitReached)}
    assert {"per_question", "per_visitor"} <= limits_seen
    forbidden = [MARKER_ADDRESS, V6, V6_CUT, MARKER_ADDRESS.replace(".", ""), "2001:db8"]
    import traceback

    for e in raised:
        text = " ".join(
            [str(e), repr(e), repr(e.args)]
            + traceback.format_exception(type(e), e, e.__traceback__)
            + [repr(e.__cause__), repr(e.__context__)]
        )
        for marker in forbidden:
            assert marker not in text
    assert caplog.records == []  # the library logs nothing at all
    out = capsys.readouterr()
    assert out.out == "" and out.err == ""


def test_r053_the_address_goes_only_to_reserve_and_never_to_the_gateway_or_settle(
    prod, store_calls
):
    prod.gateway.workers_ai = Step(kind="error", status=502)
    with models.question(V6) as q, pytest.raises(models.ModelFault):
        ask(q)  # a give-back is sent
    prod.gateway.workers_ai = Step()
    with models.question(V6) as q:
        ask(q)
    models._wait_for_give_backs()
    for call, body in store_calls:
        if call == "reserve":
            assert body["visitor"] == V6_CUT  # the cut form only: never the whole address
        else:
            assert "visitor" not in body and "question" not in body
        assert V6 not in repr(body)
    for rec in prod.gateway.requests:
        assert V6 not in repr(rec.headers) + repr(rec.body) + rec.path
        assert V6_CUT not in repr(rec.headers) + repr(rec.body) + rec.path


def test_r053_the_stores_rows_hold_no_address(prod):
    """R-053, first criterion, the library's side: everything the fake store
    holds about the calls, searched. (The hash, the salt and the purge are
    the Worker's, and are proven by its tests.)"""
    prod.gateway.workers_ai = Step(kind="error", status=502)
    with models.question(MARKER_ADDRESS) as q, pytest.raises(models.ModelFault):
        ask(q)
    prod.gateway.workers_ai = Step()
    for address in (MARKER_ADDRESS, V6):
        one_question(address)
    models._wait_for_give_backs()
    dump = repr(prod.store.store.dump())
    for marker in (MARKER_ADDRESS, V6, V6_CUT, "203.0.113", "2001:db8"):
        assert marker not in dump


def test_r053_the_library_keeps_the_address_only_cut_and_only_in_its_question(prod):
    with models.question(V6) as q:
        answer = ask(q)
        models._wait_for_give_backs()
        gc.collect()
        for marker in (V6, V6_CUT):
            assert marker not in repr(answer)
            assert marker not in repr(
                {k: v for k, v in vars(models).items() if k not in ("__doc__",)}
            )
        assert V6 not in repr(q._visitor) and q._visitor == V6_CUT  # never the whole address
    assert not hasattr(q, "__dict__")  # no attribute can be added to hold it


def test_r053_the_answer_and_the_call_id_hold_nothing_about_the_visitor(prod):
    answer = one_question(MARKER_ADDRESS)
    assert MARKER_ADDRESS not in repr(answer)
    assert MARKER_ADDRESS.replace(".", "") not in answer.call_id.replace("-", "")


def test_r053_no_text_of_the_request_is_in_an_exception_of_a_visitors_call(prod):
    prod.gateway.workers_ai = Step(kind="error", status=502)
    with models.question(MARKER_ADDRESS) as q, pytest.raises(models.ModelFault) as caught:
        q.generate([{"role": "user", "content": MARKER_TEXT}], max_output_tokens=16)
    assert MARKER_TEXT not in str(caught.value) + repr(caught.value)


def test_r053_a_visitor_call_with_the_wrong_environments_token_leaks_nothing():
    """The token check comes before `reserve`: the address goes nowhere."""
    with ModelAccessFakes("production", limits=limits(), gateway_token=DEV_GATEWAY_TOKEN) as f:
        with models.question(MARKER_ADDRESS) as q, pytest.raises(models.ModelFault) as caught:
            ask(q)
        assert MARKER_ADDRESS not in str(caught.value)
        assert MARKER_ADDRESS not in repr(f.store.store.dump())
        assert f.gateway.chat_requests() == []


def test_r022_in_production_a_named_model_is_invalid_and_neither_fake_sees_a_request(
    prod, store_calls
):
    """C009-7, C009-9: the conformance row for production configuration."""
    with pytest.raises(models.InvalidCall):
        models.generate(
            HELLO, visitor_address=models.NOT_A_VISITOR, model="workers-ai/@cf/example/named"
        )
    nothing_sent(prod, store_calls)


def test_r022_the_new_names_are_exported():
    for name in ("NOT_A_VISITOR", "Question", "question", "address_from_headers"):
        assert name in models.__all__
    assert models.NOT_A_VISITOR == "NOT_A_VISITOR"
