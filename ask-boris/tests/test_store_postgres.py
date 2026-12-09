"""What only the Postgres store has: its migration, its two roles and its
connections.

Design task T-05 (docs/design.md, "Data", "Two database roles", "Details
that matter"; S-38, S-40, S-42, S-43). Contract C-011, rules C011-4 to
C011-6, C011-8, C011-10, C011-12, C011-13, C011-14 and C011-18. SPEC.md
R-018, R-024 and R-047.

Against the throwaway Postgres of C011-21, set up with platform's own
script. The interface every store shares is proven in tests/test_store.py.
"""

import threading
import time
from datetime import UTC, date, datetime, timedelta

import postgres_database
import psycopg
import pytest

from ask_boris import chunker, day_numbers, question_log, store
from ask_boris.chunker import Source
from ask_boris.store import PostgresStore, StoreUnreachable, UpdateInProgress

MODEL = "bge-m3"
NOW = datetime(2026, 12, 7, 12, 0, tzinfo=UTC)

(PASSAGE,) = chunker.chunk(
    Source(
        kind="repository",
        repository="bok1c4/portfolio-workspace",
        commit="a" * 40,
        path="docs/one.md",
        text="# One\n\n## Part\n\nThe service runs on Railway and sleeps when idle.\n",
        synthetic=False,
    )
)


@pytest.fixture
def database(database):
    postgres_database.empty(database)
    PostgresStore(database.writer).migrate()
    return database


def _write_complete_version(database, version="v1"):
    with PostgresStore(database.writer).opened() as writer:
        writer.add_embeddings(MODEL, {PASSAGE.text_hash: (1.0, 0.0, 0.0)})
        writer.write_version(version, MODEL, [PASSAGE])
        writer.complete_version(version, units=1.0, at=NOW)


def _admin(database, sql, params=()):
    with psycopg.connect(database.admin, autocommit=True) as connection:
        return connection.execute(sql, params).fetchall()


# --- the migration (C011-5, C011-17, C011-18) -------------------------------------


def test_r018_c011_18_the_migration_can_be_run_again(database):
    PostgresStore(database.writer).migrate()
    _write_complete_version(database)
    PostgresStore(database.writer).migrate()
    with PostgresStore(database.writer).opened() as writer:
        assert writer.version_is_complete("v1")


def test_r018_c011_5_the_migration_creates_its_tables_in_this_projects_schema(database):
    rows = _admin(
        database,
        "select table_schema, table_name from information_schema.tables where table_name = any(%s)",
        (list(postgres_database.TABLES),),
    )
    assert sorted(rows) == sorted((postgres_database.SCHEMA, t) for t in postgres_database.TABLES)


# --- S-42: the serving role's rights, table by table (C011-6) ---------------------


def test_r024_s42_the_serving_role_has_exactly_the_rights_of_the_design(database):
    tables = _admin(
        database,
        "select table_name, privilege_type from information_schema.role_table_grants "
        "where grantee = %s and table_schema = %s",
        (postgres_database.SERVING, postgres_database.SCHEMA),
    )
    assert sorted(tables) == sorted(
        [
            ("embeddings", "SELECT"),
            ("passages", "SELECT"),
            ("index_versions", "SELECT"),
            ("index_state", "SELECT"),
            # T-11: add one question's counts to the day's row.
            ("daily_numbers", "SELECT"),
            ("daily_numbers", "INSERT"),
            ("daily_numbers", "UPDATE"),
            # T-22: add an entry to the question log, and nothing else (S-71).
            ("question_log", "INSERT"),
        ]
    )
    columns = _admin(
        database,
        "select table_name, column_name from information_schema.column_privileges "
        "where grantee = %s and table_schema = %s and privilege_type <> 'SELECT' "
        "and table_name not in ('daily_numbers', 'question_log')",
        (postgres_database.SERVING, postgres_database.SCHEMA),
    )
    assert columns == [("index_state", "last_used")]


def test_r047_s42_the_serving_role_can_retrieve_and_record_the_day(database):
    _write_complete_version(database)
    with PostgresStore(database.serving).opened() as serving:
        assert serving.version_is_complete("v1")
        serving.record_use("v1", date(2026, 12, 7))
        (hit,) = serving.search_by_vector("v1", (1.0, 0.0, 0.0), limit=5)
        assert hit.passage == PASSAGE
        assert serving.search_by_text("v1", "Railway", limit=5) == [PASSAGE]
        assert serving.versions()[0].last_used == date(2026, 12, 7)


@pytest.mark.parametrize(
    "write",
    [
        lambda s: s.add_embeddings(MODEL, {"0" * 64: (0.0, 1.0, 0.0)}),
        lambda s: s.write_version("v2", MODEL, [PASSAGE]),
        lambda s: s.remove_versions(["v1"]),
        lambda s: s.migrate(),
    ],
    ids=["embeddings", "version", "remove", "migrate"],
)
def test_r024_s42_the_serving_role_cannot_change_the_index(database, write):
    _write_complete_version(database)
    with PostgresStore(database.serving).opened() as serving:
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            write(serving)
    with PostgresStore(database.writer).opened() as writer:
        assert writer.version_is_complete("v1")


# --- connections (C011-8, C011-12, C011-13, C011-14; R-024; S-38) -----------------


def _serving_connections(database) -> int:
    (row,) = _admin(
        database,
        "select count(*) from pg_stat_activity where usename = %s",
        (postgres_database.SERVING,),
    )
    return row[0]


def test_r024_c011_12_a_store_connects_only_when_opened_and_closes_after(database):
    _write_complete_version(database)
    unopened = PostgresStore(database.serving)
    with pytest.raises(RuntimeError):
        unopened.version_is_complete("v1")
    assert _serving_connections(database) == 0
    with unopened.opened() as serving:
        serving.version_is_complete("v1")
        serving.search_by_text("v1", "Railway", limit=5)
        assert _serving_connections(database) == 1
    deadline = time.monotonic() + 5
    while _serving_connections(database) and time.monotonic() < deadline:
        time.sleep(0.05)
    assert _serving_connections(database) == 0


def test_c011_13_an_unreachable_database_is_said_so_without_its_address():
    address = "postgresql://ask_boris_serving:made-up-secret@127.0.0.1:1/portfolio"
    with pytest.raises(StoreUnreachable) as raised:
        with PostgresStore(address).opened():
            pass
    said = str(raised.value)
    assert "made-up-secret" not in said and "127.0.0.1" not in said
    # Nothing of the driver's error, which may hold the address, travels on.
    assert raised.value.__cause__ is None and raised.value.__suppress_context__


def test_c011_13_a_connection_attempt_is_allowed_five_seconds():
    assert PostgresStore("postgresql://x@127.0.0.1/x").connect_seconds == 5.0


def test_s38_at_most_five_connections_are_held_at_once(database):
    assert store.MAX_CONNECTIONS == 5
    # Every store of the process shares one count unless given its own.
    assert PostgresStore(database.serving).slots is store.CONNECTIONS
    slots = threading.BoundedSemaphore(store.MAX_CONNECTIONS)
    opened = [
        PostgresStore(database.serving, slots=slots).opened() for _ in range(store.MAX_CONNECTIONS)
    ]
    for each in opened:
        each.__enter__()
    try:
        started = time.monotonic()
        with pytest.raises(StoreUnreachable):
            with PostgresStore(database.serving, slots=slots, connect_seconds=0.3).opened():
                pass
        # The wait for a free place counts toward the time to connect.
        assert time.monotonic() - started < 2
        opened.pop().__exit__(None, None, None)
        with PostgresStore(database.serving, slots=slots, connect_seconds=0.3).opened() as sixth:
            assert sixth.versions() == []
    finally:
        for each in opened:
            each.__exit__(None, None, None)


def test_s38_a_place_is_given_back_when_connecting_fails():
    slots = threading.BoundedSemaphore(1)
    address = "postgresql://ask_boris_serving@127.0.0.1:1/portfolio"
    for _ in range(2):
        with pytest.raises(StoreUnreachable):
            with PostgresStore(address, slots=slots).opened():
                pass
    assert slots.acquire(blocking=False)


def test_r042_c011_10_a_query_limit_ends_a_slow_query_and_no_setting_outlives_it(database):
    with PostgresStore(database.serving, statement_seconds=0.2).opened() as serving:
        with pytest.raises(StoreUnreachable):
            serving._fetch("select pg_sleep(2)")
        # The limit was set for its own transaction only (SET LOCAL), as the
        # pooled address requires: the session's setting is untouched.
        assert serving._connection.execute("show statement_timeout").fetchone() == ("0",)


# --- one update at a time (R-018; design, "It can be stopped") --------------------


def test_r018_an_update_holds_the_store_alone(database):
    with PostgresStore(database.writer).opened() as first:
        with first.exclusive():
            with PostgresStore(database.writer).opened() as second:
                with pytest.raises(UpdateInProgress):
                    with second.exclusive():
                        pass
    with PostgresStore(database.writer).opened() as again:
        with again.exclusive():
            pass


# --- T-11: the day's numbers and their view (R-034; S-41, S-42) ---------------------


def _one_question(day):
    return day_numbers.Question(
        day=day,
        kind="answered",
        counted_calls=2,
        units=9.0,
        fallback_answers=0,
        time_range=3,
        start_range=None,
    )


def test_r034_s42_the_serving_role_adds_a_question_to_the_days_row(database):
    PostgresStore(database.writer).migrate()
    today = datetime.now(UTC).date()
    with PostgresStore(database.serving).opened() as serving:
        serving.add_question(_one_question(today))
        serving.add_question(_one_question(today))
    with PostgresStore(database.writer).opened() as writer:
        (row,) = [r for r in writer.day_rows() if r.kind == "answered"]
    assert row.count == 2 and row.time_ranges[3] == 2


def test_r034_s42_the_serving_role_cannot_read_the_view(database):
    # The view is for whatever publishes the numbers (OQ-027), not the service.
    PostgresStore(database.writer).migrate()
    with PostgresStore(database.serving).opened() as serving, pytest.raises(psycopg.Error):
        serving._fetch("select * from daily_numbers_by_day")


def test_r034_the_migration_runs_again_and_keeps_the_days_rows(database):
    store_ = PostgresStore(database.writer)
    store_.migrate()
    today = datetime.now(UTC).date()
    with store_.opened() as writer:
        writer.add_question(_one_question(today))
    store_.migrate()
    with store_.opened() as writer:
        assert sum(r.count for r in writer.day_rows()) == 1


# --- T-22: the question log (R-048; S-71, S-72) -------------------------------------


def _hour(days_ago=0):
    now = datetime.now(UTC).replace(minute=0, second=0, microsecond=0)
    return now - timedelta(days=days_ago)


def _entry(question="How is it hosted?", hour=None):
    return question_log.Entry(
        asked_hour=hour or _hour(),
        question=question,
        rewritten="How is ask-boris hosted?",
        result_kind="answered",
        result_text="It runs on Railway [1].",
        cited_links=("https://github.com/bok1c4/portfolio-workspace/blob/a/x.md#y",),
        earlier_turns=1,
        index_version="v1",
    )


def test_r048_s71_the_serving_role_logs_a_question(database):
    with PostgresStore(database.serving).opened() as serving:
        serving.log_question(_entry("logged by the serving role"))
    with PostgresStore(database.writer).opened() as writer:
        (logged,) = writer.logged_questions(since=_hour(days_ago=1))
    assert logged.entry == _entry("logged by the serving role", hour=logged.entry.asked_hour)


@pytest.mark.parametrize(
    "act",
    [
        lambda s: s.logged_questions(since=datetime(2026, 1, 1, tzinfo=UTC)),
        lambda s: s._fetch("select question from question_log"),
        lambda s: s.delete_logged_questions(["00000000-0000-0000-0000-000000000000"]),
        lambda s: s._fetch("update question_log set question = 'x' returning 1"),
    ],
    ids=["read", "select", "delete", "update"],
)
def test_r048_s71_the_serving_role_cannot_read_change_or_delete_the_log(database, act):
    with PostgresStore(database.serving).opened() as serving:
        serving.log_question(_entry())
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            act(serving)


def test_r048_s71_only_the_writer_and_the_serving_role_may_run_the_purge(database):
    (row,) = _admin(
        database,
        "select array(select distinct pg_get_userbyid(a.grantee) from "
        "aclexplode(p.proacl) as a where a.privilege_type = 'EXECUTE') "
        "from pg_proc p join pg_namespace n on n.oid = p.pronamespace "
        "where n.nspname = %s and p.proname = 'purge_question_log'",
        (postgres_database.SCHEMA,),
    )
    # No grant to PUBLIC, which a function has unless it is taken away.
    assert sorted(row[0]) == sorted([postgres_database.WRITER, postgres_database.SERVING])


def test_r048_s73_the_serving_roles_purge_removes_entries_12_days_old(database):
    with PostgresStore(database.writer).opened() as writer:
        writer.log_question(_entry("young", hour=_hour(days_ago=11)))
    # An old entry put there directly, as if no purge had run for days.
    with psycopg.connect(database.admin, autocommit=True) as connection:
        connection.execute(
            f"insert into {postgres_database.SCHEMA}.question_log (asked_hour, question, "
            "result_kind, result_text, cited_links, earlier_turns, index_version) "
            "values (%s, 'old', 'answered', 'x', '{}', 0, 'v1')",
            (_hour(days_ago=12),),
        )
    with PostgresStore(database.serving).opened() as serving:
        assert serving.purge_question_log() == 1
    with PostgresStore(database.writer).opened() as writer:
        kept = writer.logged_questions(since=_hour(days_ago=30))
    assert [k.entry.question for k in kept] == ["young"]


def test_r048_the_migration_runs_again_and_keeps_the_log(database):
    with PostgresStore(database.writer).opened() as writer:
        writer.log_question(_entry("kept across a migration"))
    PostgresStore(database.writer).migrate()
    with PostgresStore(database.writer).opened() as writer:
        assert len(writer.logged_questions(since=_hour(days_ago=1))) == 1
