"""The per-visitor limit counted in questions (R-022 as amended by S-8,
2026-12-04; design task T-25) against the Python fake of the count store
Worker, and the move of a version 1 database to schema version 2. The Worker's
own tests (platform/store/worker/test/questions.test.ts and
migration.test.ts) prove the same points in Cloudflare's local runtime; the
concurrency tests are in test_count_store_fake.py.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import re
import sqlite3
import uuid
from datetime import UTC, datetime

import pytest
from count_store_client import BASE_LIMITS, ask, call, set_limits, simple

from portfolio_platform_fakes.count_store import (
    NOT_A_VISITOR,
    CountStore,
    CountStoreFake,
    schema_version,
    store_dir,
)

VISITOR = "203.0.113.7"  # documentation range (RFC 5737), not a real visitor
OTHER = "203.0.113.8"
SECRET = "fake-count-store-secret"

SCHEMA = (store_dir() / "schema.sql").read_text()
MIGRATION = (store_dir() / "migrations" / "0002-questions.sql").read_text()
SCHEMA_V1 = (store_dir() / "worker" / "test" / "fixtures" / "schema-v1.sql").read_text()


class Clock:
    def __init__(self, when: str):
        self.now = datetime.fromisoformat(when)

    def __call__(self) -> datetime:
        return self.now


def q() -> str:
    return str(uuid.uuid4())


@pytest.fixture
def prod():
    with CountStoreFake("prod", SECRET) as fake:
        set_limits(fake)  # visitor.limit 10, visitor.calls_per_question 6
        yield fake


def reserve(fake, body) -> dict:
    status, answer = call(fake, "reserve", body)
    assert status == 200, answer
    return answer


def visitor_counts(fake) -> list[int]:
    return [r["n"] for r in fake.store.dump()["visitor_counts"]]


def ask_questions(fake, n: int, visitor: str = VISITOR) -> None:
    for _ in range(n):
        assert reserve(fake, ask(visitor, q()))["tier"] == "primary"


# -- the acceptance criteria of R-022 -----------------------------------------


def test_r022_a_question_is_answered_up_to_and_including_its_sixth_call(prod):
    ask_questions(prod, 9)
    question = q()
    for i in range(6):
        assert reserve(prod, ask(VISITOR, question))["tier"] == "primary", i
    assert visitor_counts(prod) == [10]


def test_r022_the_seventh_call_of_a_question_is_refused_and_changes_nothing(prod):
    question = q()
    for _ in range(6):
        reserve(prod, ask(VISITOR, question))
    before = prod.store.dump()
    answer = reserve(prod, ask(VISITOR, question))
    assert (answer["tier"], answer["units_reserved"], answer["refused"]) == (None, 0, "question")
    assert prod.store.dump() == before
    assert visitor_counts(prod) == [1]


def test_r022_an_eleventh_question_is_refused_at_its_first_call(prod):
    ask_questions(prod, 10)
    before = prod.store.dump()
    assert reserve(prod, ask(VISITOR, q()))["refused"] == "visitor"
    assert prod.store.dump() == before


def test_r022_a_visitor_at_ten_finishes_an_open_question_within_its_six(prod):
    open_question = q()
    reserve(prod, ask(VISITOR, open_question))
    ask_questions(prod, 9)
    assert reserve(prod, ask(VISITOR, q()))["refused"] == "visitor"
    for i in range(5):
        assert reserve(prod, ask(VISITOR, open_question))["tier"] == "primary", i
    assert reserve(prod, ask(VISITOR, open_question))["refused"] == "question"


def test_r022_another_visitor_is_answered_while_one_is_at_ten(prod):
    ask_questions(prod, 10)
    assert reserve(prod, ask(OTHER, q()))["tier"] == "primary"


def test_r022_a_visitor_at_ten_is_answered_again_the_next_day():
    clock = Clock("2026-03-10T23:59:00+00:00")
    with CountStoreFake("prod", SECRET, now=clock) as fake:
        set_limits(fake)
        ask_questions(fake, 10)
        assert reserve(fake, ask(VISITOR, q()))["refused"] == "visitor"
        clock.now = datetime.fromisoformat("2026-03-11T00:01:00+00:00")
        answer = reserve(fake, ask(VISITOR, q()))
        assert (answer["day"], answer["tier"]) == ("2026-03-11", "primary")


def test_r022_six_questions_in_one_demo_and_four_in_another_make_ten(prod):
    for question in [q() for _ in range(6)] + [q() for _ in range(4)]:
        assert reserve(prod, ask(VISITOR, question))["tier"] == "primary"
    assert reserve(prod, ask(VISITOR, q()))["refused"] == "visitor"
    assert reserve(prod, ask(VISITOR, q()))["refused"] == "visitor"


def test_r022_another_demos_call_for_the_same_visitor_is_a_call_of_another_question(prod):
    demo_a = q()
    for _ in range(6):
        reserve(prod, ask(VISITOR, demo_a))
    assert reserve(prod, ask(VISITOR, demo_a))["refused"] == "question"
    assert reserve(prod, ask(VISITOR, q()))["tier"] == "primary"
    assert visitor_counts(prod) == [2]


@pytest.mark.parametrize("outcome", ["refused", "failed", "not_sent"])
def test_r022_a_call_not_answered_gives_back_its_place_in_its_question(prod, outcome):
    question = q()
    calls = [ask(VISITOR, question) for _ in range(6)]
    for body in calls:
        reserve(prod, body)
    assert reserve(prod, ask(VISITOR, question))["refused"] == "question"
    assert call(prod, "settle", {"id": calls[2]["id"], "outcome": outcome}) == (
        200,
        {"env": "prod", "known": True, "units_used": 0},
    )
    assert [r["calls"] for r in prod.store.dump()["questions"]] == [5]
    assert reserve(prod, ask(VISITOR, question))["tier"] == "primary"
    assert reserve(prod, ask(VISITOR, question))["refused"] == "question"


def test_r022_a_question_no_call_of_which_was_answered_is_given_back(prod):
    ask_questions(prod, 9)
    question = q()
    calls = [ask(VISITOR, question) for _ in range(3)]
    for body in calls:
        reserve(prod, body)
    assert reserve(prod, ask(VISITOR, q()))["refused"] == "visitor"
    for i, (body, outcome) in enumerate(zip(calls, ["failed", "refused", "not_sent"], strict=True)):
        call(prod, "settle", {"id": body["id"], "outcome": outcome})
        assert visitor_counts(prod) == [10 if i < 2 else 9]
    assert all(r["question"] != question for r in prod.store.dump()["questions"])
    assert reserve(prod, ask(VISITOR, q()))["tier"] == "primary"


def test_r022_a_question_with_an_answered_call_stays_counted(prod):
    ask_questions(prod, 9)
    question = q()
    answered, failed = ask(VISITOR, question), ask(VISITOR, question)
    reserve(prod, answered)
    reserve(prod, failed)
    call(prod, "settle", {"id": answered["id"], "outcome": "answered", "provider": "workers-ai",
                          "model": "workers-ai/@cf/example/simple", "tokens_in": 100,
                          "tokens_out": 100})
    call(prod, "settle", {"id": failed["id"], "outcome": "failed"})
    assert visitor_counts(prod) == [10]
    assert reserve(prod, ask(VISITOR, q()))["refused"] == "visitor"


def test_r022_settling_or_reserving_twice_counts_once(prod):
    question = q()
    first = ask(VISITOR, question)
    reserve(prod, first)
    reserve(prod, first)
    reserve(prod, ask(VISITOR, question))
    assert [r["calls"] for r in prod.store.dump()["questions"]] == [2]
    assert call(prod, "settle", {"id": first["id"], "outcome": "failed"})[1]["known"] is True
    assert call(prod, "settle", {"id": first["id"], "outcome": "failed"})[1]["known"] is False
    assert [r["calls"] for r in prod.store.dump()["questions"]] == [1]
    assert visitor_counts(prod) == [1]


def test_r022_a_question_running_at_midnight_is_a_new_question_on_the_new_day():
    clock = Clock("2026-03-10T23:59:00+00:00")
    with CountStoreFake("prod", SECRET, now=clock) as fake:
        set_limits(fake)
        question = q()
        for _ in range(6):
            reserve(fake, ask(VISITOR, question))
        assert reserve(fake, ask(VISITOR, question))["refused"] == "question"
        clock.now = datetime.fromisoformat("2026-03-11T00:01:00+00:00")
        answer = reserve(fake, ask(VISITOR, question))
        assert (answer["day"], answer["tier"]) == ("2026-03-11", "primary")
        stored = fake.store.dump()
        assert [(r["day"], r["question"], r["calls"]) for r in stored["questions"]] == [
            ("2026-03-11", question, 1)
        ]
        assert [(r["day"], r["n"]) for r in stored["visitor_counts"]] == [("2026-03-11", 1)]


def test_r022_a_visitor_at_ten_is_not_refused_an_embedding(prod):
    ask_questions(prod, 10)
    answer = reserve(prod, {"id": q(), "kind": "embed", "tokens_in_estimate": 1000,
                            "tokens_out_max": 0})
    assert (answer["tier"], answer["refused"]) == ("primary", None)


# -- input --------------------------------------------------------------------


@pytest.mark.parametrize(
    "body",
    [
        simple(visitor=VISITOR),
        simple(visitor=VISITOR, question="not-a-uuid"),
        simple(visitor=VISITOR, question=42),
        simple(visitor=NOT_A_VISITOR, question=str(uuid.uuid4())),
        {"id": str(uuid.uuid4()), "kind": "embed", "tokens_in_estimate": 10, "tokens_out_max": 0,
         "question": str(uuid.uuid4())},
    ],
    ids=["address-no-question", "not-a-uuid", "a-number", "not-a-visitor", "embedding"],
)
def test_r022_a_question_without_an_address_or_an_address_without_a_question_is_400(prod, body):
    status, answer = call(prod, "reserve", body)
    assert (status, answer["error"], answer["field"]) == (400, "bad_input", "question")
    assert VISITOR not in json.dumps(answer)
    assert prod.store.dump()["reservations"] == []


def test_r022_the_development_fake_ignores_a_question():
    with CountStoreFake("dev", SECRET) as fake:
        set_limits(fake, {"visitor.calls_per_question": 1})
        question = q()
        for _ in range(3):
            assert reserve(fake, ask(VISITOR, question))["refused"] is None
        assert fake.store.dump()["questions"] == []


@pytest.mark.parametrize("value", [None, 0, -1, 2.5, "6"])
def test_r018_calls_per_question_is_required_and_at_least_one(value):
    limits = dict(BASE_LIMITS)
    if value is None:
        del limits["visitor.calls_per_question"]
    else:
        limits["visitor.calls_per_question"] = value
    with CountStoreFake("dev", SECRET) as fake:
        status, answer = call(fake, "limits", {"limits": limits})
        assert (status, answer["field"]) == (400, "limits.visitor.calls_per_question")
        assert fake.store.dump()["limits"] == []


# -- what is stored (R-053, R-056) -------------------------------------------


def test_r053_questions_hold_no_address_and_are_purged_with_the_day():
    clock = Clock("2026-03-10T12:00:00+00:00")
    with CountStoreFake("prod", SECRET, now=clock) as fake:
        set_limits(fake)
        reserve(fake, ask(VISITOR, q()))
        reserve(fake, ask("2001:db8:85a3:8d3::", q()))
        day1 = fake.store.dump()
        assert len(day1["questions"]) == 2
        for fragment in ("203.0.113", "2001:db8"):
            assert fragment not in json.dumps(day1)
        fake.store.forget_memory()
        clock.now = datetime.fromisoformat("2026-03-11T00:05:00+00:00")
        status, answer = call(fake, "purge")
        assert answer["deleted"]["questions"] == 2
        day2 = fake.store.dump()
        assert day2["questions"] == []
        for row in day1["questions"]:
            assert row["question"] not in json.dumps(day2)


def test_r056_with_version_1_limits_reserve_fails_closed(prod):
    prod.store.batch([("delete from limits where name = 'visitor.calls_per_question'", [])])
    status, answer = call(prod, "reserve", ask(VISITOR, q()))
    assert (status, answer["error"]) == (500, "store_error")
    assert prod.store.dump()["reservations"] == []


# -- schema version 1 to 2 (T-25) ---------------------------------------------


def _migration_target() -> tuple[str, str]:
    found = re.search(r"^-- applies_when_missing: ([a-z_]+)\.([a-z_]+)$", MIGRATION, re.M)
    assert found, "the migration names no column"
    return found.group(1), found.group(2)


def _has_column(db: sqlite3.Connection, table: str, column: str) -> bool:
    return any(r[0] == column for r in db.execute(f"select name from pragma_table_info('{table}')"))


def _bring_to_current(db: sqlite3.Connection) -> bool:
    """What scripts/deploy-count-store.sh does: schema.sql, then the migration
    only when its column is missing. Returns whether it was applied."""
    db.executescript(SCHEMA)
    table, column = _migration_target()
    if _has_column(db, table, column):
        return False
    db.executescript(MIGRATION)
    assert _has_column(db, table, column)
    return True


def _shape(db: sqlite3.Connection) -> dict:
    out = {}
    for kind, name, table in db.execute(
        "select type, name, tbl_name from sqlite_master where type in ('table', 'index') "
        "and name not like 'sqlite_%' order by type, name"
    ):
        out[f"{kind} {name}"] = (
            [tuple(r) for r in db.execute(f"select name, type, \"notnull\", dflt_value, pk "
                                          f"from pragma_table_info('{name}') order by cid")]
            if kind == "table" else table
        )
    return out


def _version_one_store(env: str, clock) -> CountStore:
    """A store as the version 1 Worker left it, today: an open reservation,
    usage and, in production, a salt and a visitor counted at 10 calls."""
    store = CountStore(env, SCHEMA_V1, clock)
    assert store.schema == 1
    today = clock().date().isoformat()
    salt = "ab" * 32
    visitor = (
        hmac.new(bytes.fromhex(salt), VISITOR.encode(), hashlib.sha256).hexdigest()
        if env == "prod" else None
    )
    store._db.execute(
        "insert into usage (day, provider, reserved, used) values (?, 'workers-ai', 10, 30)",
        (today,),
    )
    store._db.execute(
        "insert into reservations (id, day, visitor_hmac, wai_units, or_requests, applied) "
        "values ('11111111-2222-4333-8444-555555555555', ?, ?, 10, 0, 1)",
        (today, visitor),
    )
    if env == "prod":
        store._db.execute("insert into salts (day, salt) values (?, ?)", (today, salt))
        store._db.execute(
            "insert into visitor_counts (day, visitor_hmac, n) values (?, ?, 10)",
            (today, visitor),
        )
    return store


def test_r056_a_version_1_database_brought_to_version_2_matches_schema_sql():
    clock = Clock("2026-03-10T12:00:00+00:00")
    store = _version_one_store("dev", clock)
    before = store.dump()
    assert "questions" not in before
    assert _bring_to_current(store._db) is True
    fresh = sqlite3.connect(":memory:")
    fresh.executescript(SCHEMA)
    assert _shape(store._db) == _shape(fresh)
    after = store.dump()
    assert after["usage"] == before["usage"]
    assert after["reservations"] == [{**before["reservations"][0], "question": None}]
    # Applied again: nothing to do, nothing changed.
    assert _bring_to_current(store._db) is False
    assert store.dump() == after
    # The migration run directly on a database that has the column fails and
    # changes nothing.
    with pytest.raises(sqlite3.OperationalError, match="duplicate column"):
        store._db.executescript(MIGRATION)
    assert store.dump() == after
    assert _bring_to_current(fresh) is False


def test_r022_the_fake_at_version_2_works_on_a_migrated_production_database():
    clock = Clock("2026-03-10T12:00:00+00:00")
    store = _version_one_store("prod", clock)
    _bring_to_current(store._db)
    store.schema = schema_version(SCHEMA)
    with CountStoreFake("prod", SECRET, now=clock) as fake:
        fake.store = store
        assert call(fake, "health") == (200, {"env": "prod", "schema": 2})
        set_limits(fake)
        # The visitor's 10 calls of version 1 count as 10 questions.
        assert reserve(fake, ask(VISITOR, q()))["refused"] == "visitor"
        assert reserve(fake, ask(OTHER, q()))["tier"] == "primary"
        # The old reservation belongs to no question: settling it gives back
        # usage only, never a question.
        status, answer = call(fake, "settle", {"id": "11111111-2222-4333-8444-555555555555",
                                               "outcome": "failed"})
        assert (status, answer["known"]) == (200, True)
        stored = fake.store.dump()
        assert sorted(r["n"] for r in stored["visitor_counts"]) == [1, 10]
        assert [r["reserved"] for r in stored["usage"] if r["provider"] == "workers-ai"] == [1]


def test_r056_the_fake_reports_the_schema_version_of_schema_sql():
    assert schema_version(SCHEMA) == 2
    assert CountStore("dev", SCHEMA, lambda: datetime.now(UTC)).schema == 2
