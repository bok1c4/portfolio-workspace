"""Tests of the fake count store Worker (design task T-11; design, "Testing
without Cloudflare"). The shared examples run in test_count_store_examples.py;
these prove what the examples cannot express: the switches the library's tests
will rely on, the schema, concurrency, the salt and the purge across days, and
what the store holds.
"""

from __future__ import annotations

import http.client
import json
import subprocess
import sys
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime

import pytest
from count_store_client import ask, call, set_limits, simple

from portfolio_platform_fakes.count_store import (
    NOT_A_VISITOR,
    CountStore,
    CountStoreFake,
    schema_version,
    store_dir,
)

VISITOR = "203.0.113.7"  # documentation range (RFC 5737), not a real visitor
VISITOR_V6 = "2001:db8:85a3:8d3::"  # documentation range (RFC 3849)
SECRET = "fake-count-store-secret"
TABLES = {
    "visitor_counts",
    "questions",
    "salts",
    "usage",
    "reservations",
    "limits",
    "record_figures",
    "monthly",
    "service_memory",
}


class Clock:
    def __init__(self, when: str):
        self.now = datetime.fromisoformat(when)

    def __call__(self) -> datetime:
        return self.now


@pytest.fixture
def dev():
    with CountStoreFake("dev", SECRET) as fake:
        set_limits(fake)
        yield fake


@pytest.fixture
def prod():
    with CountStoreFake("prod", SECRET) as fake:
        set_limits(fake)
        yield fake


# -- schema and health ------------------------------------------------------


def test_r056_schema_applies_twice_and_creates_only_the_designed_tables():
    schema = (store_dir() / "schema.sql").read_text()
    store = CountStore("dev", schema, lambda: datetime.now(UTC))
    store._db.executescript(schema)  # applying it again changes nothing
    assert set(store.dump()) == TABLES


def test_r056_health_returns_the_schema_version_of_schema_sql(dev):
    version = schema_version((store_dir() / "schema.sql").read_text())
    worker_source = (store_dir() / "worker" / "src" / "index.ts").read_text()
    assert f"export const SCHEMA_VERSION = {version};" in worker_source
    assert call(dev, "health") == (200, {"env": "dev", "schema": version})


# -- the switches -----------------------------------------------------------


def test_r056_unreachable_switch_cuts_the_connection_without_an_answer(dev):
    dev.unreachable = True
    with pytest.raises((ConnectionError, http.client.HTTPException, OSError)):
        call(dev, "reserve", simple())
    dev.unreachable = False
    assert call(dev, "health")[0] == 200
    assert dev.store.dump()["reservations"] == []


def test_r056_slow_switch_delays_the_answer_past_a_client_timeout(dev):
    dev.delay = 0.5
    started = time.monotonic()
    with pytest.raises(TimeoutError):
        call(dev, "health", timeout=0.2)
    assert time.monotonic() - started < 0.45
    dev.delay = 0
    assert call(dev, "health")[0] == 200


def test_r025_refuse_secret_switch_answers_401_even_with_the_right_secret(dev):
    dev.refuse_secret = True
    assert call(dev, "health") == (401, {"env": "dev", "error": "unauthorized"})


def test_r056_a_stopped_fake_refuses_connections():
    fake = CountStoreFake("dev", SECRET).start()
    port = fake.port
    fake.stop()
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=2)
    with pytest.raises(ConnectionRefusedError):
        conn.request("GET", "/v1/health")


def test_r056_fake_runs_as_its_own_process():
    proc = subprocess.Popen(
        [sys.executable, "-m", "portfolio_platform_fakes.count_store", "--port", "0",
         "--env", "prod", "--secret", SECRET],
        stdout=subprocess.PIPE,
        text=True,
    )
    try:
        port = int(proc.stdout.readline().split()[-1])
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
        conn.request("GET", "/v1/health", headers={"Authorization": f"Bearer {SECRET}"})
        response = conn.getresponse()
        assert response.status == 200
        assert json.loads(response.read())["env"] == "prod"
    finally:
        proc.terminate()
        proc.wait(timeout=5)


# -- authentication and answers --------------------------------------------


@pytest.mark.parametrize("auth", ["none", "wrong", "Bearer", "Basic ZmFrZTpmYWtl"])
def test_r025_a_wrong_secret_is_refused_and_the_store_untouched(prod, auth):
    before = prod.store.dump()
    for name in ("reserve", "settle", "purge", "limits", "usage", "figures", "month",
                 "record", "health"):
        status, body = call(prod, name, simple(visitor=VISITOR), auth=auth)
        assert (status, body) == (401, {"env": "prod", "error": "unauthorized"}), name
    assert prod.store.dump() == before


def test_r025_every_answer_names_its_environment(dev):
    answers = [
        call(dev, "nothing"),
        call(dev, "reserve", method="GET"),
        call(dev, "reserve", raw_body=b"not json"),
        call(dev, "reserve", {"id": "x"}),
        call(dev, "record", {}),
        call(dev, "reserve", simple()),
    ]
    assert [a[0] for a in answers] == [404, 405, 400, 400, 404, 200]
    assert all(a[1]["env"] == "dev" for a in answers)
    assert answers[2][1]["field"] == "body"
    assert answers[3][1]["field"] == "id"


def test_r025_each_environment_counts_in_its_own_store(dev, prod):
    call(dev, "reserve", simple())
    call(dev, "reserve", simple())
    call(prod, "reserve", simple(visitor=VISITOR, question=str(uuid.uuid4())))
    day = datetime.now(UTC).date().isoformat()
    dev_usage = call(dev, "usage", query={"day": day})[1]
    prod_usage = call(prod, "usage", query={"day": day})[1]
    wai = [u for u in dev_usage["usage"] if u["provider"] == "workers-ai"][0]
    assert (dev_usage["env"], wai["reserved"]) == ("dev", 20)
    wai = [u for u in prod_usage["usage"] if u["provider"] == "workers-ai"][0]
    assert (prod_usage["env"], wai["reserved"]) == ("prod", 10)


def test_r056_with_no_limits_reserve_answers_500_and_writes_nothing():
    with CountStoreFake("dev", SECRET) as fake:
        status, body = call(fake, "reserve", simple())
        assert (status, body["error"]) == (500, "store_error")
        assert fake.store.dump()["reservations"] == []


# -- images have no fallback (S-9, approved 2026-12-04) ---------------------
# The same cases as the Worker's tests titled "R-055, R-019" (worker.test.ts).


@pytest.mark.parametrize("label", ["simple", "medium", "hard"])
def test_r055_r019_image_request_reserves_only_workers_ai(dev, label):
    status, body = call(dev, "reserve", simple(label=label, image=True))
    assert status == 200
    assert (body["tier"], body["fallback_allowed"], body["refused"]) == ("primary", False, None)
    stored = dev.store.dump()
    assert [r["or_requests"] for r in stored["reservations"]] == [0]
    assert [u["reserved"] for u in stored["usage"] if u["provider"] == "openrouter"] in ([], [0])


@pytest.mark.parametrize("label", ["simple", "medium", "hard"])
def test_r055_r019_image_request_with_workers_ai_share_spent_is_refused_daily(dev, label):
    set_limits(dev, {"share.workers-ai": 0})
    before = dev.store.dump()
    status, body = call(dev, "reserve", simple(label=label, image=True))
    assert status == 200
    assert body["tier"] is None
    assert body["fallback_allowed"] is False
    assert (body["units_reserved"], body["refused"]) == (0, "daily")
    after = dev.store.dump()
    assert after["reservations"] == before["reservations"]
    assert after["usage"] == before["usage"]


def test_r055_r019_image_request_that_does_not_fit_the_share_left_is_refused_daily(dev):
    set_limits(dev, {"share.workers-ai": 19})  # the image call needs 20 units
    _, body = call(dev, "reserve", simple(image=True))
    assert (body["tier"], body["refused"]) == (None, "daily")
    _, text = call(dev, "reserve", simple())
    assert (text["tier"], text["fallback_allowed"]) == ("primary", True)


def test_r055_r019_production_image_request_with_share_spent_counts_no_question(prod):
    set_limits(prod, {"share.workers-ai": 0})
    _, body = call(prod, "reserve", ask(VISITOR, str(uuid.uuid4()), image=True))
    assert (body["tier"], body["fallback_allowed"], body["refused"]) == (None, False, "daily")
    stored = prod.store.dump()
    assert stored["reservations"] == []
    assert stored["visitor_counts"] == []
    assert stored["questions"] == []


def test_r019_text_request_with_workers_ai_share_spent_still_falls_back(dev):
    set_limits(dev, {"share.workers-ai": 0})
    _, body = call(dev, "reserve", simple(label="hard"))
    assert (body["tier"], body["fallback_allowed"], body["refused"]) == ("fallback", False, None)


# -- concurrency ------------------------------------------------------------


def test_r023_twenty_reserves_at_once_against_room_for_ten_grant_exactly_ten(dev):
    set_limits(dev, {"share.workers-ai": 100, "share.openrouter": 0})
    with ThreadPoolExecutor(max_workers=20) as pool:
        answers = list(pool.map(lambda _: call(dev, "reserve", simple()), range(20)))
    assert all(status == 200 for status, _ in answers)
    assert sum(1 for _, b in answers if b["tier"] == "primary") == 10
    assert sum(1 for _, b in answers if b["refused"] == "daily") == 10
    stored = dev.store.dump()
    assert len(stored["reservations"]) == 10
    assert [u["reserved"] for u in stored["usage"] if u["provider"] == "workers-ai"] == [100]


def _at_once(fake, bodies):
    barrier = threading.Barrier(len(bodies))

    def one(body):
        barrier.wait()
        return call(fake, "reserve", body)

    with ThreadPoolExecutor(max_workers=len(bodies)) as pool:
        return list(pool.map(one, bodies))


def test_r022_twenty_new_questions_of_one_visitor_at_once_let_exactly_ten_through(prod):
    set_limits(prod, {"share.workers-ai": 100000, "share.openrouter": 0})
    prod.store.forget_memory()
    bodies = [simple(visitor=VISITOR, question=str(uuid.uuid4())) for _ in range(20)]
    answers = _at_once(prod, bodies)
    assert all(status == 200 for status, _ in answers)
    assert sum(1 for _, b in answers if b["tier"] == "primary") == 10
    assert sum(1 for _, b in answers if b["refused"] == "visitor") == 10
    stored = prod.store.dump()
    assert len(stored["salts"]) == 1
    assert [row["n"] for row in stored["visitor_counts"]] == [10]
    assert sorted(row["calls"] for row in stored["questions"]) == [1] * 10


def test_r022_twenty_calls_of_one_question_at_once_let_exactly_six_through(prod):
    set_limits(prod, {"share.workers-ai": 100000, "share.openrouter": 0})
    prod.store.forget_memory()
    question = str(uuid.uuid4())
    answers = _at_once(prod, [simple(visitor=VISITOR, question=question) for _ in range(20)])
    assert all(status == 200 for status, _ in answers)
    assert sum(1 for _, b in answers if b["tier"] == "primary") == 6
    assert sum(1 for _, b in answers if b["refused"] == "question") == 14
    stored = prod.store.dump()
    assert [row["n"] for row in stored["visitor_counts"]] == [1]
    assert [(r["question"], r["calls"]) for r in stored["questions"]] == [(question, 6)]
    assert len(stored["reservations"]) == 6


# -- days, salts and the purge (R-022, R-023, R-053) -----------------------


def test_r022_a_visitor_at_the_limit_is_answered_again_the_next_day():
    clock = Clock("2026-03-10T23:59:00+00:00")
    with CountStoreFake("prod", SECRET, now=clock) as fake:
        set_limits(fake, {"visitor.limit": 2})
        body = lambda: ask(VISITOR, str(uuid.uuid4()))  # noqa: E731
        call(fake, "reserve", body())
        call(fake, "reserve", body())
        assert call(fake, "reserve", body())[1]["refused"] == "visitor"
        clock.now = datetime.fromisoformat("2026-03-11T00:01:00+00:00")
        answer = call(fake, "reserve", body())[1]
        assert (answer["day"], answer["tier"]) == ("2026-03-11", "primary")


def test_r023_the_daily_cap_is_lifted_the_next_day():
    clock = Clock("2026-03-10T23:59:00+00:00")
    with CountStoreFake("prod", SECRET, now=clock) as fake:
        set_limits(fake, {"share.workers-ai": 10, "share.openrouter": 0})
        assert call(fake, "reserve", simple(visitor=NOT_A_VISITOR))[1]["tier"] == "primary"
        assert call(fake, "reserve", simple(visitor=NOT_A_VISITOR))[1]["refused"] == "daily"
        clock.now = datetime.fromisoformat("2026-03-11T00:01:00+00:00")
        assert call(fake, "reserve", simple(visitor=NOT_A_VISITOR))[1]["tier"] == "primary"


def test_r053_no_stored_row_contains_a_visitor_address(prod):
    for visitor in (VISITOR, VISITOR_V6):
        first = ask(visitor, str(uuid.uuid4()))
        call(prod, "reserve", first)
        call(prod, "reserve", ask(visitor, str(uuid.uuid4())))
        call(prod, "settle", {"id": first["id"], "outcome": "failed"})
    stored = prod.store.dump()
    text = json.dumps(stored)
    for fragment in (VISITOR, "203.0.113", "2001:db8"):
        assert fragment not in text
    assert len(stored["visitor_counts"]) == 2
    assert len(stored["questions"]) == 2
    assert all(len(r["visitor_hmac"]) == 64 for r in stored["visitor_counts"] + stored["questions"])


def test_r053_hashes_differ_across_days_and_a_past_salt_no_longer_exists():
    clock = Clock("2026-03-10T12:00:00+00:00")
    with CountStoreFake("prod", SECRET, now=clock) as fake:
        set_limits(fake)
        call(fake, "reserve", ask(VISITOR, str(uuid.uuid4())))
        first = fake.store.dump()
        salt1, hash1 = first["salts"][0]["salt"], first["visitor_counts"][0]["visitor_hmac"]
        clock.now = datetime.fromisoformat("2026-03-11T00:01:00+00:00")
        call(fake, "reserve", ask(VISITOR, str(uuid.uuid4())))
        second = fake.store.dump()
        assert [s["day"] for s in second["salts"]] == ["2026-03-11"]
        assert salt1 not in json.dumps(second)
        assert [r["day"] for r in second["visitor_counts"]] == ["2026-03-11"]
        assert second["visitor_counts"][0]["visitor_hmac"] != hash1


def test_r053_purge_deletes_earlier_days_and_reports_what_it_deleted():
    clock = Clock("2026-03-10T23:00:00+00:00")
    with CountStoreFake("prod", SECRET, now=clock) as fake:
        set_limits(fake)
        call(fake, "reserve", ask(VISITOR, str(uuid.uuid4())))
        call(fake, "reserve", ask("203.0.113.8", str(uuid.uuid4())))
        fake.store.forget_memory()
        clock.now = datetime.fromisoformat("2026-03-11T00:05:00+00:00")
        status, body = call(fake, "purge")
        assert (status, body) == (200, {
            "env": "prod",
            "day": "2026-03-11",
            "deleted": {"salts": 1, "visitor_counts": 2, "questions": 2, "reservations": 2},
        })
        stored = fake.store.dump()
        assert [s["day"] for s in stored["salts"]] == ["2026-03-11"]
        assert stored["visitor_counts"] == [] and stored["reservations"] == []
        assert stored["questions"] == []


def test_r053_the_development_store_keeps_no_salt_visitor_or_question():
    with CountStoreFake("dev", SECRET) as fake:
        set_limits(fake, {"visitor.limit": 1, "visitor.calls_per_question": 1})
        question = str(uuid.uuid4())
        for _ in range(3):
            assert call(fake, "reserve", simple(visitor=VISITOR))[1]["refused"] is None
            assert call(fake, "reserve", ask(VISITOR, question))[1]["refused"] is None
        stored = fake.store.dump()
        assert stored["salts"] == [] and stored["visitor_counts"] == []
        assert stored["questions"] == []
        assert all(r["question"] is None for r in stored["reservations"])


# -- limits and records -----------------------------------------------------


def test_r018_a_limits_call_replaces_the_whole_set(dev):
    set_limits(dev, {
        "rate_in.workers-ai/@cf/example/named": None,
        "rate_out.workers-ai/@cf/example/named": None,
    })
    names = [r["name"] for r in dev.store.dump()["limits"]]
    assert "rate_in.workers-ai/@cf/example/named" not in names
    assert len(names) == 20


def test_r030_record_deletes_that_months_usage_rows_only():
    clock = Clock("2026-01-20T10:00:00+00:00")
    with CountStoreFake("prod", SECRET, now=clock) as fake:
        set_limits(fake)
        call(fake, "reserve", ask(VISITOR, str(uuid.uuid4())))
        clock.now = datetime.fromisoformat("2026-02-01T10:00:00+00:00")
        call(fake, "reserve", ask(VISITOR, str(uuid.uuid4())))
        status, body = call(fake, "record", {
            "month": "2026-01",
            "monthly": [{"provider": "cloudflare", "usd": 0, "usage": 10, "source": "count store"}],
        })
        assert (status, body) == (200, {"env": "prod", "written": 1, "usage_deleted": 2})
        assert {u["day"] for u in fake.store.dump()["usage"]} == {"2026-02-01"}


def test_r030_a_409_writes_and_deletes_nothing(prod):
    record = {"month": "2026-03",
              "monthly": [{"provider": "cloudflare", "usd": 0, "usage": 1, "source": "x"}]}
    assert call(prod, "record", record)[0] == 200
    before = prod.store.dump()
    again = dict(record, monthly=[{"provider": "openrouter", "usd": 0, "usage": 1, "source": "y"}],
                 service_memory=[{"service": "s", "budget_mb": 1, "peak_mb": 1}])
    assert call(prod, "record", again)[0] == 409
    assert prod.store.dump() == before
