"""The question log: its entry, its switch and the owner's command.

Design task T-22 (docs/design.md, "A question": "The question log";
"Data"; "Deployment and operations": "Settings", "The owner's command for
the log", "The daily purge"; S-71, S-72). SPEC.md R-026, R-044 and R-048.
What every store does with the log is in tests/test_store.py; the
serving role's rights in tests/test_store_postgres.py.
"""

import io
from datetime import UTC, datetime, timedelta

import pytest

from ask_boris import question_log
from ask_boris.store import InMemoryStore, StoreUnreachable

WRITER = "postgresql://writer:not-a-real-password@192.0.2.10/db"
PRODUCTION = {"PLATFORM_ENVIRONMENT": "production", "DATABASE_WRITER_URL": WRITER}


def _hour(days_ago=0, hours_ago=0):
    now = datetime.now(UTC).replace(minute=0, second=0, microsecond=0)
    return now - timedelta(days=days_ago, hours=hours_ago)


def _entry(question="How is it hosted?", hour=None, **changes):
    values = {
        "asked_hour": hour or _hour(),
        "question": question,
        "rewritten": "How is ask-boris hosted?",
        "result_kind": "answered",
        "result_text": "It runs on Railway [1].",
        "cited_links": ("https://github.com/bok1c4/portfolio-workspace/blob/a/x.md#y",),
        "earlier_turns": 0,
        "index_version": "v1",
    }
    values.update(changes)
    return question_log.Entry(**values)


class Opener:
    """Stands in for `PostgresStore`: hands out one store, records the key."""

    def __init__(self, store=None, error=None):
        self.store = store if store is not None else InMemoryStore()
        self.error = error
        self.addresses = []

    def __call__(self, address):
        self.addresses.append(address)
        if self.error is not None:
            raise self.error
        return self.store


def _run(argv, *, environ=None, opener=None, answer=""):
    opener = opener if opener is not None else Opener()
    out, err = io.StringIO(), io.StringIO()
    status = question_log.main(
        argv,
        environ=PRODUCTION if environ is None else environ,
        open_store=opener,
        out=out,
        err=err,
    )
    return status, out.getvalue(), err.getvalue(), opener


# --- the entry and the switch --------------------------------------------------------


def test_r048_an_entry_keeps_the_hour_cut_down_and_the_number_of_turns():
    at = datetime(2026, 12, 9, 16, 44, 48, tzinfo=UTC)
    entry = question_log.entry(
        at=at,
        question="And what about it?",
        rewritten="What about cross-shop?",
        result_kind="answered",
        result_text="It searches Amazon and eBay [1].",
        cited_links=["https://github.com/bok1c4/cross-shop/blob/a/README.md#what-it-is"],
        earlier_turns=2,
        index_version="v1",
    )
    assert entry.asked_hour == datetime(2026, 12, 9, 16, 0, tzinfo=UTC)
    assert entry.earlier_turns == 2
    assert entry.cited_links == (
        "https://github.com/bok1c4/cross-shop/blob/a/README.md#what-it-is",
    )
    # Nothing else: no address, no hash, no earlier turn's text (R-048).
    assert set(vars(entry)) == {
        "asked_hour",
        "question",
        "rewritten",
        "result_kind",
        "result_text",
        "cited_links",
        "earlier_turns",
        "index_version",
    }


@pytest.mark.parametrize(
    ("environment", "setting", "on"),
    [
        ("production", "on", True),
        ("production", None, False),
        ("production", "ON", False),
        ("production", "yes", False),
        ("production", "on ", False),
        ("development", "on", False),
        (None, "on", False),
    ],
)
def test_r048_the_log_is_on_only_when_exactly_on_in_production(environment, setting, on):
    environ = {"PLATFORM_ENVIRONMENT": environment, "QUESTION_LOG": setting}
    environ = {k: v for k, v in environ.items() if v is not None}
    assert question_log.is_on(environ) is on


# --- the owner's command ---------------------------------------------------------------


def test_r048_list_prints_the_entries_newest_first(capsys):
    store = InMemoryStore()
    store.log_question(_entry("older question", hour=_hour(days_ago=2)))
    store.log_question(_entry("newer question", hour=_hour(hours_ago=1)))
    status, out, err, opener = _run(["list", "--days", "7"], opener=Opener(store))
    assert status == 0, err
    assert out.index("newer question") < out.index("older question")
    assert "How is ask-boris hosted?" in out and "It runs on Railway [1]." in out
    assert opener.addresses == [WRITER]


def test_r048_list_shows_only_the_days_asked_for():
    store = InMemoryStore()
    store.log_question(_entry("old question", hour=_hour(days_ago=5)))
    store.log_question(_entry("new question"))
    status, out, _, _ = _run(["list", "--days", "1"], opener=Opener(store))
    assert status == 0
    assert "new question" in out and "old question" not in out


def test_r048_s72_delete_by_id_removes_that_entry_and_no_other():
    store = InMemoryStore()
    store.log_question(_entry("keep me"))
    store.log_question(_entry("delete me"))
    logged = store.logged_questions(since=_hour(days_ago=1))
    (target,) = [k for k in logged if k.entry.question == "delete me"]
    status, out, err, _ = _run(["delete", "--id", target.id], opener=Opener(store))
    assert status == 0, err
    assert "deleted: 1" in out
    left = store.logged_questions(since=_hour(days_ago=1))
    assert [k.entry.question for k in left] == ["keep me"]


def test_r048_s72_delete_by_text_shows_what_it_would_remove_and_removes_only_with_yes():
    store = InMemoryStore()
    store.log_question(_entry("Is Boris free for Jane Example's project?"))
    store.log_question(_entry("How is it hosted?"))
    day = _hour().date().isoformat()
    argv = ["delete", "--matching", "Jane Example", "--day", day]
    status, out, _, _ = _run(argv, opener=Opener(store))
    assert status == 0
    assert "Jane Example" in out and "would delete: 1" in out
    assert len(store.logged_questions(since=_hour(days_ago=1))) == 2
    status, out, _, _ = _run([*argv, "--yes"], opener=Opener(store))
    assert status == 0 and "deleted: 1" in out
    left = store.logged_questions(since=_hour(days_ago=1))
    assert [k.entry.question for k in left] == ["How is it hosted?"]


def test_r048_s72_purge_prints_only_the_number_removed():
    store = InMemoryStore()
    store.log_question(_entry("a question kept"))
    status, out, err, _ = _run(["purge"], opener=Opener(store))
    assert status == 0, err
    assert out.strip() == "question_log purge: 0 removed"
    assert "a question kept" not in out + err


@pytest.mark.parametrize("ci", ["CI", "GITHUB_ACTIONS"])
@pytest.mark.parametrize("argv", [["list"], ["delete", "--id", "x"]])
def test_r048_reading_or_deleting_refuses_to_run_in_ci(ci, argv):
    store = InMemoryStore()
    store.log_question(_entry("a visitor's question"))
    status, out, err, opener = _run(argv, environ=PRODUCTION | {ci: "true"}, opener=Opener(store))
    assert status == 2
    assert "a visitor's question" not in out + err
    assert opener.addresses == []


def test_r048_s72_purge_runs_in_a_job():
    status, out, err, _ = _run(["purge"], environ=PRODUCTION | {"GITHUB_ACTIONS": "true"})
    assert status == 0, err


@pytest.mark.parametrize("argv", [["purge"], ["list"]])
def test_r048_it_does_not_start_outside_production(argv):
    environ = PRODUCTION | {"PLATFORM_ENVIRONMENT": "development"}
    status, out, err, opener = _run(argv, environ=environ)
    assert status == 2 and "PLATFORM_ENVIRONMENT" in err
    assert opener.addresses == []


def test_r048_without_the_writer_key_it_does_not_start_and_names_it():
    status, out, err, opener = _run(["purge"], environ={"PLATFORM_ENVIRONMENT": "production"})
    assert status == 2 and "DATABASE_WRITER_URL" in err
    assert opener.addresses == []


def test_r044_r048_an_unreachable_database_fails_without_its_address():
    opener = Opener(error=StoreUnreachable("the database cannot be reached"))
    status, out, err, _ = _run(["purge"], opener=opener)
    assert status == 1
    assert "not-a-real-password" not in out + err and "192.0.2.10" not in out + err


def test_r044_r048_an_unexpected_fault_is_named_by_its_kind_only():
    opener = Opener(error=RuntimeError(f"could not connect to {WRITER}"))
    status, out, err, _ = _run(["purge"], opener=opener)
    assert status == 1 and "RuntimeError" in err
    assert "not-a-real-password" not in out + err and "192.0.2.10" not in out + err


def test_r048_s73_the_purge_keeps_14_days_when_one_daily_run_is_a_day_late():
    # C-011, rule C011-23: a run up to a day late still keeps the promise.
    asked = datetime(2026, 12, 1, 10, 59, tzinfo=UTC)
    hour = question_log.entry(
        at=asked,
        question="q",
        rewritten=None,
        result_kind="answered",
        result_text="x",
        cited_links=(),
        earlier_turns=0,
        index_version="v1",
    ).asked_hour
    # Daily runs at 00:05 UTC; the first that removes it, and the next one.
    runs = [datetime(2026, 12, d, 0, 5, tzinfo=UTC) for d in range(2, 20)]
    first = next(run for run in runs if question_log.expired(hour, run))
    assert first - asked <= timedelta(days=13)
    assert first + timedelta(days=1) - asked < timedelta(days=14)
