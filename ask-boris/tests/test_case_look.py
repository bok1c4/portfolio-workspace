"""The command that runs one answer case of the eval set against the
development database and real models, printing what each step saw (OQ-076;
docs/design.md, "An eval run", S-58). SPEC.md R-035 (an eval case is run as
the eval runs it) and R-044 (no address is written anywhere).

Here against the throwaway Postgres of C-011, rule C011-21, and platform's
fakes: no key, no real model.
"""

import pytest
from psycopg import connect
from test_evals import real_run  # noqa: F401 - a fixture
from test_service import _scripted_gateway

from ask_boris import case_look, evals
from ask_boris.store import PostgresStore

QUESTION = "What does it answer?"
EVAL_SET = """\
cases:
  - id: e2-99
    entry_point: answer
    input:
      question: "What does it answer?"
  - id: e1-99
    entry_point: retrieve
    input:
      question: "What does it answer?"
"""


@pytest.fixture
def prepared(real_run, tmp_path):  # noqa: F811
    evals.prepare()
    version = evals._state["index"].version
    files = {"evalset": tmp_path / "eval-set.yaml", "version": tmp_path / "index-version"}
    files["evalset"].write_text(EVAL_SET, encoding="utf-8")
    files["version"].write_text(version + "\n", encoding="utf-8")
    real_run.gateway.clear()
    return real_run, files


def _look(files, case="e2-99"):
    return case_look.main(
        [case, "--eval-set", str(files["evalset"]), "--index-version", str(files["version"])]
    )


def test_r035_s58_the_case_is_run_and_every_step_is_printed(prepared, capsys):
    fakes, files = prepared
    _scripted_gateway(fakes, f"QUERY {QUESTION}", "It answers questions [1].")
    assert _look(files) == 0
    printed = capsys.readouterr().out
    assert f"QUERY {QUESTION}" in printed  # the scope call's raw output
    assert f"retrieval query: {QUESTION}" in printed
    assert "README.md" in printed or "docs/" in printed  # the passages chosen
    assert '"marks"' in printed  # the answering call's raw reply, as JSON
    assert "outcome: answered" in printed


def test_r044_s58_no_address_or_key_is_printed(prepared, capsys, database):
    fakes, files = prepared
    _scripted_gateway(fakes, f"QUERY {QUESTION}", "It answers questions [1].")
    _look(files)
    printed = capsys.readouterr().out
    password = database.serving.split(":")[2].split("@")[0]
    assert password not in printed
    assert "127.0.0.1" not in printed and "postgresql://" not in printed


def test_r035_s58_nothing_is_written_to_the_database(prepared, database):
    fakes, files = prepared
    _scripted_gateway(fakes, f"QUERY {QUESTION}", "It answers questions [1].")
    _look(files)
    with PostgresStore(database.writer).opened() as writer:
        (record,) = writer.versions()
    # A question's retrieval would stamp the day (S-31); this command does not.
    assert record.last_used is None
    with connect(database.writer, autocommit=True) as connection:
        (count,) = connection.execute("select count(*) from index_state").fetchone()
    assert count == 1


@pytest.mark.parametrize(
    "name",
    ["DATABASE_URL", "PLATFORM_ENVIRONMENT", "CLOUDFLARE_GATEWAY_TOKEN", "COUNT_STORE_SECRET"],
)
def test_r035_s58_a_missing_setting_is_named_and_nothing_is_called(
    prepared, monkeypatch, capsys, name
):
    fakes, files = prepared
    monkeypatch.delenv(name, raising=False)
    assert _look(files) == 2
    printed = capsys.readouterr()
    assert name in printed.err
    assert fakes.gateway.requests == []


def test_r035_s58_it_refuses_outside_development(prepared, monkeypatch, capsys):
    fakes, files = prepared
    monkeypatch.setenv("PLATFORM_ENVIRONMENT", "production")
    assert _look(files) == 2
    assert "development" in capsys.readouterr().err
    assert fakes.gateway.requests == []


def test_r035_s58_only_an_answer_case_is_looked_at(prepared, capsys):
    _, files = prepared
    assert _look(files, "e1-99") == 2
    assert "answer" in capsys.readouterr().err
