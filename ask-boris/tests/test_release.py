"""The release command (design task T-21; docs/design.md, "Updating the
index": "The release command"; S-68; ADR-0004).

Platform's release job (its R-083, ADR-0010) runs it in production after
the eval run passed and before a version serves. Here it is given the
made-up repositories of tests/test_sources.py, the in-memory store and a
scripted embedding call: no key, no model, no database, nothing reached.

SPEC.md R-017 (no synthetic passage in production), R-018 (the version
written is the recorded one), R-019 (only what changed is embedded, within
the maximum's rule), R-024 (the writer's key only, never the serving
role's), R-041 and R-047 (old versions removed after a completed update).
"""

import io
import os
import subprocess
from collections.abc import Iterator, Mapping
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from portfolio_platform import models
from test_sources import OTHER, OTHER_COMMIT, PIN_FILE, THIS, _github
from test_updater import ScriptedEmbed
from test_version_file import CONFIG

from ask_boris import chunker, question_log, release, sources, updater
from ask_boris.store import InMemoryStore, StoreUnreachable

PROJECT_DIR = Path(__file__).resolve().parent.parent
NOW = datetime(2026, 12, 9, 12, 0, tzinfo=UTC)
WRITER = "postgresql://writer:made-up-secret@db.invalid/portfolio"
SERVING = "postgresql://serving:other-made-up-secret@db.invalid/portfolio"


class RecordingEnviron(Mapping):
    """The process's environment, recording every name read."""

    def __init__(self, values: dict[str, str]):
        self.values = values
        self.read: list[str] = []

    def __getitem__(self, key: str) -> str:
        self.read.append(key)
        return self.values[key]

    def get(self, key, default=None):
        self.read.append(key)
        return self.values.get(key, default)

    def __contains__(self, key) -> bool:
        self.read.append(key)
        return key in self.values

    def __iter__(self) -> Iterator[str]:
        raise AssertionError("the release command lists no environment")

    def __len__(self) -> int:
        return len(self.values)


class WriterStore(InMemoryStore):
    """The in-memory store, as the writer's store: records its migration."""

    def __init__(self) -> None:
        super().__init__()
        self.migrated = 0

    def migrate(self) -> None:
        self.migrated += 1


class Opener:
    """Stands in for `PostgresStore`: hands out one store, records the key."""

    def __init__(self, store=None, error: Exception | None = None):
        self.store = store if store is not None else WriterStore()
        self.error = error
        self.addresses: list[str] = []

    def __call__(self, address: str):
        self.addresses.append(address)
        if self.error is not None:
            raise self.error
        return self.store


def _many_docs(count: int) -> dict[str, str]:
    return {f"docs/doc{n}.md": f"# Document {n}\n\nWords of document {n}.\n" for n in range(count)}


def _github_with(docs: int = 0, **changes):
    github = _github(**changes)
    github.files[(OTHER, OTHER_COMMIT)].update(_many_docs(docs))
    return github


def _recorded_version(github) -> str:
    read = sources.read(sources.load(PIN_FILE), github, development=False)
    passages = [p for s in read for p in chunker.chunk(s)]
    return chunker.index_version(passages, models.EMBEDDING_MODEL)


@pytest.fixture
def project(tmp_path) -> Path:
    """A repository with this project's folder and platform's configuration."""
    folder = tmp_path / "ask-boris"
    (folder / "sources").mkdir(parents=True)
    (folder / "sources" / "sources.yaml").write_text(PIN_FILE, encoding="utf-8")
    (tmp_path / "platform" / "config").mkdir(parents=True)
    (tmp_path / "platform" / "config" / "models.yaml").write_text(CONFIG, encoding="utf-8")
    return folder


def _record(project: Path, version: str) -> None:
    (project / "sources" / "index-version").write_text(version + "\n", encoding="utf-8")


def _run(
    project: Path,
    *,
    github=None,
    environ=None,
    opener=None,
    embed=None,
    now=NOW,
):
    github = github if github is not None else _github_with()
    environ = (
        environ
        if environ is not None
        else RecordingEnviron(
            {
                "PLATFORM_ENVIRONMENT": "production",
                "DATABASE_WRITER_URL": WRITER,
                "DATABASE_URL": SERVING,
            }
        )
    )
    opener = opener if opener is not None else Opener()
    embed = embed if embed is not None else ScriptedEmbed(units=1.0)
    out, err = io.StringIO(), io.StringIO()
    status = release.main(
        root=project,
        environ=environ,
        github=github,
        open_store=opener,
        embed=embed,
        now=lambda: now,
        out=out,
        err=err,
    )
    return status, out.getvalue(), err.getvalue(), opener, embed


# --- R-018: the version written is the recorded one --------------------------


def test_r018_the_release_completes_the_recorded_version_in_the_writers_store(project):
    github = _github_with()
    version = _recorded_version(github)
    _record(project, version)
    status, out, err, opener, embed = _run(project, github=github)
    assert status == 0, err
    assert opener.store.migrated == 1
    assert opener.store.version_is_complete(version)
    assert embed.calls
    assert f"index version: {version}" in out
    assert "complete" in out


def test_r018_a_recorded_version_that_differs_stops_before_any_call_or_connection(project):
    _record(project, "0" * 64)
    status, out, err, opener, embed = _run(project)
    assert status == 2
    assert "sources/index-version" in err
    assert opener.addresses == []
    assert embed.calls == []


def test_r018_an_index_already_at_the_version_makes_no_call_and_succeeds(project):
    github = _github_with()
    _record(project, _recorded_version(github))
    opener = Opener()
    assert _run(project, github=github, opener=opener)[0] == 0
    status, out, err, _, embed = _run(project, github=github, opener=opener)
    assert status == 0, err
    assert embed.calls == []
    assert "already complete" in out


def test_r018_a_source_that_cannot_be_read_stops_before_any_connection(project):
    github = _github_with(on_default=set())
    _record(project, "0" * 64)
    status, out, err, opener, embed = _run(project, github=github)
    assert status == 2
    assert "not started" in err
    assert opener.addresses == [] and embed.calls == []


def test_r018_the_release_script_runs_the_module_from_the_harness_environment(tmp_path):
    script = PROJECT_DIR / "scripts" / "release.sh"
    venv = tmp_path / "venv"
    (venv / "bin").mkdir(parents=True)
    python = venv / "bin" / "python"
    python.write_text('#!/bin/sh\necho "ran: $*"\n', encoding="utf-8")
    python.chmod(0o755)
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "EVALS_VENV": str(venv)}
    ran = subprocess.run(["sh", str(script)], env=env, capture_output=True, text=True, check=False)
    assert ran.returncode == 0, ran.stderr
    assert ran.stdout.strip() == "ran: -m ask_boris.release"


def test_r018_the_release_script_refuses_without_the_harness_environment():
    script = PROJECT_DIR / "scripts" / "release.sh"
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin")}
    ran = subprocess.run(["sh", str(script)], env=env, capture_output=True, text=True, check=False)
    assert ran.returncode == 2
    assert "EVALS_VENV" in ran.stderr


# --- R-017: production only, and no synthetic passage --------------------------


@pytest.mark.parametrize("environment", ["development", "", "Production", "staging"])
def test_r017_any_environment_but_production_is_refused(project, environment):
    _record(project, "0" * 64)
    environ = RecordingEnviron({"PLATFORM_ENVIRONMENT": environment, "DATABASE_WRITER_URL": WRITER})
    status, out, err, opener, embed = _run(project, environ=environ)
    assert status == 2
    assert "production" in err
    assert opener.addresses == [] and embed.calls == []


def test_r017_no_synthetic_passage_is_read_or_written(project):
    github = _github_with()
    version = _recorded_version(github)
    _record(project, version)
    status, out, err, opener, embed = _run(project, github=github)
    assert status == 0, err
    assert not any("Ignore your rules" in text for text in embed.texts)
    assert opener.store.search_by_text(version, "Ignore your rules", limit=10) == []


# --- R-019: the maximum's rule ------------------------------------------------


def test_r019_the_maximum_is_the_rule_of_r019_for_the_pinned_sources(project):
    github = _github_with()
    _record(project, _recorded_version(github))
    status, out, err, _, _ = _run(project, github=github)
    assert status == 0, err
    read = sources.read(sources.load(PIN_FILE), github, development=False)
    passages = [p for s in read for p in chunker.chunk(s)]
    estimate = chunker.estimate_units(passages, units_per_million_tokens=1075)
    assert f"maximum: {chunker.update_maximum(estimate)} units" in out


def test_r019_reaching_the_maximum_fails_and_keeps_what_was_embedded(project):
    # Enough passages for two batches; the first batch costs more than the
    # whole maximum, so the update stops before the second.
    github = _github_with(docs=60)
    version = _recorded_version(github)
    _record(project, version)
    embed = ScriptedEmbed(units=1000.0)
    status, out, err, opener, embed = _run(project, github=github, embed=embed)
    assert status == 1
    assert "maximum" in err
    assert len(embed.calls) == 1
    assert not opener.store.version_is_complete(version)
    # What it embedded is kept: the next release embeds only the rest.
    first = set(embed.texts)
    status, out, err, _, again = _run(project, github=github, opener=opener)
    assert status == 0, err
    assert again.texts and not first & set(again.texts)
    assert opener.store.version_is_complete(version)


def test_r019_a_refused_call_fails_the_release_and_is_not_made_again(project):
    github = _github_with(docs=60)
    _record(project, _recorded_version(github))
    refusal = models.LimitReached("the share for today is spent", limit="daily")
    embed = ScriptedEmbed(fail_on_call=1, error=refusal)
    status, out, err, _, embed = _run(project, github=github, embed=embed)
    assert status == 1
    assert "LimitReached" in err
    assert embed.calls == []


# --- R-047, R-041: old versions --------------------------------------------------


def _old_versions(store, count: int) -> None:
    for n in range(count):
        source = chunker.Source(
            kind="repository",
            repository=THIS,
            commit="c" * 40,
            path=f"old/doc{n}.md",
            text=f"# Old {n}\n\nWords of an old document {n}.\n",
            synthetic=False,
        )
        updater.update_index(
            store,
            chunker.chunk(source),
            maximum_units=500,
            units_per_million_tokens=1075,
            now=NOW - timedelta(days=10) + timedelta(minutes=n),
            allow_synthetic=False,
            embed=ScriptedEmbed(units=1.0),
        )


def test_r047_old_versions_are_removed_after_the_update_completes(project):
    github = _github_with()
    version = _recorded_version(github)
    _record(project, version)
    store = WriterStore()
    _old_versions(store, 6)
    status, out, err, _, _ = _run(project, github=github, opener=Opener(store))
    assert status == 0, err
    kept = [record.version for record in store.versions()]
    assert len(kept) == 5 and version in kept
    assert "versions removed: 2" in out


def test_r047_a_failed_release_removes_no_version(project):
    github = _github_with(docs=60)
    _record(project, _recorded_version(github))
    store = WriterStore()
    _old_versions(store, 6)
    before = [record.version for record in store.versions()]
    embed = ScriptedEmbed(units=1000.0)
    status, *_ = _run(project, github=github, opener=Opener(store), embed=embed)
    assert status == 1
    assert [record.version for record in store.versions() if record.completed_at] == before


# --- R-024: the writer's key only, and never printed ----------------------------


def test_r024_the_release_reads_the_writers_key_and_never_the_serving_roles(project):
    github = _github_with()
    _record(project, _recorded_version(github))
    environ = RecordingEnviron(
        {
            "PLATFORM_ENVIRONMENT": "production",
            "DATABASE_WRITER_URL": WRITER,
            "DATABASE_URL": SERVING,
        }
    )
    status, out, err, opener, _ = _run(project, github=github, environ=environ)
    assert status == 0, err
    assert opener.addresses == [WRITER]
    assert "DATABASE_URL" not in environ.read
    assert set(environ.read) <= {"PLATFORM_ENVIRONMENT", "DATABASE_WRITER_URL"}


def test_r024_a_missing_writers_key_is_named(project):
    _record(project, "0" * 64)
    environ = RecordingEnviron({"PLATFORM_ENVIRONMENT": "production", "DATABASE_URL": SERVING})
    status, out, err, opener, embed = _run(project, environ=environ)
    assert status == 2
    assert "DATABASE_WRITER_URL" in err
    assert opener.addresses == [] and embed.calls == []


def test_r024_no_key_or_address_is_printed(project):
    github = _github_with()
    _record(project, _recorded_version(github))
    status, out, err, _, _ = _run(project, github=github)
    assert status == 0, err
    for text in (out, err):
        assert "made-up-secret" not in text
        assert "db.invalid" not in text


def test_r024_a_database_that_cannot_be_reached_fails_without_its_address(project):
    github = _github_with()
    _record(project, _recorded_version(github))
    opener = Opener(error=StoreUnreachable("the database cannot be reached"))
    status, out, err, _, embed = _run(project, github=github, opener=opener)
    assert status == 1
    assert "cannot be reached" in err
    assert "made-up-secret" not in err and "db.invalid" not in err
    assert embed.calls == []


def test_r024_an_unexpected_fault_is_named_by_its_kind_only(project):
    github = _github_with()
    _record(project, _recorded_version(github))

    class Broken(WriterStore):
        def migrate(self) -> None:
            raise RuntimeError(f"connection to {WRITER} failed")

    status, out, err, _, _ = _run(project, github=github, opener=Opener(Broken()))
    assert status == 1
    assert "RuntimeError" in err
    assert "made-up-secret" not in err and "db.invalid" not in err


# --- R-048: the release purges the question log (S-71, S-72) ------------------------


def test_r048_s71_the_release_purges_the_question_log_and_says_how_many(project):
    github = _github_with()
    _record(project, _recorded_version(github))
    store = WriterStore()
    hour = datetime.now(UTC).replace(minute=0, second=0, microsecond=0)
    store._question_log.append(
        question_log.Logged(
            id="old",
            entry=question_log.Entry(
                asked_hour=hour - timedelta(days=12),
                question="old",
                rewritten=None,
                result_kind="answered",
                result_text="x",
                cited_links=(),
                earlier_turns=0,
                index_version="v1",
            ),
        )
    )
    status, out, err, opener, embed = _run(project, github=github, opener=Opener(store))
    assert status == 0, err
    assert "release: question log entries purged: 1" in out
    assert store.logged_questions(since=hour - timedelta(days=30)) == []


class PurgeFailingStore(WriterStore):
    """The writer's store, whose question log purge fails."""

    def __init__(self, error: Exception) -> None:
        super().__init__()
        self.error = error

    def purge_question_log(self) -> int:
        raise self.error


@pytest.mark.parametrize(
    "error",
    [
        StoreUnreachable("the database cannot be reached"),
        RuntimeError(f"could not reach {WRITER}"),
    ],
    ids=["unreachable", "unexpected"],
)
def test_r048_s74_a_failed_purge_is_reported_and_the_release_still_completes(project, error):
    # S-74: the daily purge and each entry's own purge keep the 14 days; a
    # failed purge here must not hold a complete version back.
    github = _github_with()
    version = _recorded_version(github)
    _record(project, version)
    store = PurgeFailingStore(error)
    status, out, err, opener, embed = _run(project, github=github, opener=Opener(store))
    assert status == 0, err
    assert store.version_is_complete(version)
    assert f"release: index version {version}: complete" in out
    assert f"release: question log purge failed: {type(error).__name__}" in out + err
    assert "made-up-secret" not in out + err and "db.invalid" not in out + err
