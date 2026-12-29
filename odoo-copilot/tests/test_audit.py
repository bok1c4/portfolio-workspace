"""The audit log in oc_app: entries, reset periods, the clean-up (task T-09;
R-050 to R-054, R-057). Runs on platform's throwaway Postgres
(scripts/test.sh)."""

from __future__ import annotations

import json
import os
import secrets
from datetime import UTC, datetime, timedelta

import psycopg
import pytest
import test_writes as w
from fake_odoo import FakeOdoo
from psycopg import sql

from odoo_copilot import approval, audit, proposals
from odoo_copilot.audit import Event, InvalidEntry

T0 = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
FIRST = "a" * 32 + ".2026121003"
SECOND = "b" * 32 + ".2026121103"


@pytest.fixture
def conn():
    base = os.environ.get("TEST_DATABASE_URL")
    assert base, "run under platform/scripts/test-database.sh (scripts/test.sh does)"
    name = f"oc_app_{secrets.token_hex(4)}"
    with psycopg.connect(base, autocommit=True) as admin:
        admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    info = psycopg.conninfo.conninfo_to_dict(base)
    info["dbname"] = name
    try:
        with psycopg.connect(psycopg.conninfo.make_conninfo(**info), autocommit=True) as c:
            audit.migrate(c)
            yield c
    finally:
        with psycopg.connect(base, autocommit=True) as admin:
            admin.execute(
                sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(sql.Identifier(name))
            )


def test_r050_r051_a_question_with_two_tool_calls_and_an_approved_write(conn):
    audit.observe(conn, "oc_demo", FIRST, T0)
    events = []
    recorder = audit.Recorder(conn, database="oc_demo", actor_kind="visitor", clock=lambda: T0)

    def sink(event):
        events.append(event)
        recorder.event(event)

    with FakeOdoo({"demo": w._database()}) as server:
        store = proposals.Store()
        model = w.Scripted(
            [
                w.Answer(
                    tool_calls=(
                        w.call("search_records", {"model": "res.partner"}, 0),
                        w.call("read_records", {"model": "res.partner", "ids": [1]}, 1),
                    )
                ),
                w.Answer(text="PROPOSE: update"),
                w.Answer(
                    tool_calls=(
                        w.call(
                            "propose_update",
                            {"model": "res.partner", "id": 1, "values": {"city": "Leiden"}},
                        ),
                    )
                ),
            ]
        )
        from odoo_copilot import agent

        result = agent.ask(
            "Move Quillmark to Leiden",
            retrieve=lambda q: w.RETRIEVED,
            call_model=model,
            odoo=w._odoo(server),
            scope=w.SCOPE,
            search_docs=lambda q: [],
            writes=w._writes(store),
            audit=sink,
        )
        proposal_id, token = result.approval
        approval.by_token(
            store,
            proposal_id,
            token,
            database="oc_demo",
            odoo=w._odoo(server),
            read_marker=lambda: w.MARKER,
            audit=sink,
        )
    rows = audit.entries(conn, "oc_demo")
    assert [r["action"] for r in rows] == [
        "search_records",
        "read_records",
        "proposed",
        "approval",
        "written",
    ]
    written = rows[-1]
    # R-051: every item of an approved write's entry
    assert written["at"] == T0 and written["period_id"] is not None
    assert written["actor_kind"] == "visitor"
    assert (written["model"], written["record_id"]) == ("res.partner", 1)
    assert written["field_names"] == ["city"]
    assert written["written_values"] == {"city": "Leiden"}
    assert rows[3]["decision"] == "approved"


def test_r052_an_entry_has_no_room_for_text_addresses_keys_or_sessions(conn):
    columns = {
        r[0]
        for r in conn.execute(
            "SELECT column_name FROM information_schema.columns WHERE table_name = 'audit_entry'"
        )
    }
    assert columns == {
        "id",
        "at",
        "database",
        "period_id",
        "actor_kind",
        "consumer",
        "action",
        "model",
        "record_id",
        "field_names",
        "decision",
        "written_values",
        "code",  # C-007's answer code, a fixed word (C007-23)
    }
    question = "Move Quillmark to Leiden please, my address is 203.0.113.7"
    for event in [
        Event("written_values_free_text"),
        Event("proposed", model=question),
        Event("proposed", fields=(question,)),
        Event("approval", decision="yes, " + question),
        Event("proposed", written_values={"city": "x"}),
        Event("written", written_values={question: 1}),
        Event("search_records", record_id="1"),
        Event("create_draft_vendor_bill", code=question),
    ]:
        with pytest.raises(InvalidEntry):
            audit.record(conn, database="oc_demo", actor_kind="visitor", event=event, now=T0)
    for actor, consumer in [
        ("visitor", "doc-intake"),
        ("consumer", None),
        ("admin", None),
        ("consumer", "Bearer abc.def"),
    ]:
        with pytest.raises(InvalidEntry):
            audit.record(
                conn,
                database="oc_demo",
                actor_kind=actor,
                consumer=consumer,
                event=Event("docs_search"),
                now=T0,
            )


def test_r052_a_named_consumer_is_recorded_by_name(conn):
    audit.observe(conn, "di_demo", FIRST, T0)
    audit.record(
        conn,
        database="di_demo",
        actor_kind="consumer",
        consumer="doc-intake",
        event=Event("written", "account.move", 5, ("ref",), None, {"ref": "INV-1"}),
        now=T0,
    )
    row = audit.entries(conn, "di_demo")[0]
    assert (row["actor_kind"], row["consumer"]) == ("consumer", "doc-intake")


def _write(conn, database, now, values):
    return audit.record(
        conn,
        database=database,
        actor_kind="visitor",
        now=now,
        event=Event("written", "res.partner", 1, tuple(values), None, values),
    )


def test_r053_r057_a_reset_clears_written_values_and_keeps_the_entries(conn):
    first, began = audit.observe(conn, "oc_demo", FIRST, T0)
    assert began
    _write(conn, "oc_demo", T0, {"city": "Leiden"})
    audit.record(
        conn,
        database="oc_demo",
        actor_kind="visitor",
        now=T0,
        event=Event("search_records", "res.partner"),
    )
    # The same marker again: nothing changes.
    assert audit.observe(conn, "oc_demo", FIRST, T0 + timedelta(minutes=1)) == (first, False)
    # While it resets: nothing changes either.
    assert audit.observe(conn, "oc_demo", "resetting", T0 + timedelta(hours=1)) == (first, False)
    second, began = audit.observe(conn, "oc_demo", SECOND, T0 + timedelta(hours=15))
    assert began and second != first
    rows = audit.entries(conn, "oc_demo")
    assert len(rows) == 2  # R-057: the entries stay
    assert rows[0]["written_values"] is None  # R-053: the values go
    assert rows[0]["field_names"] == ["city"] and rows[0]["record_id"] == 1
    _write(conn, "oc_demo", T0 + timedelta(hours=16), {"city": "Gouda"})
    assert audit.entries(conn, "oc_demo")[-1]["written_values"] == {"city": "Gouda"}
    assert audit.entries(conn, "oc_demo")[-1]["period_id"] == second


def test_r053_each_database_has_its_own_reset_period(conn):
    audit.observe(conn, "oc_demo", FIRST, T0)
    audit.observe(conn, "di_demo", FIRST, T0)
    _write(conn, "oc_demo", T0, {"city": "Leiden"})
    _write(conn, "di_demo", T0, {"city": "Ghent"})
    audit.observe(conn, "oc_demo", SECOND, T0 + timedelta(hours=1))
    assert audit.entries(conn, "oc_demo")[0]["written_values"] is None
    assert audit.entries(conn, "di_demo")[0]["written_values"] == {"city": "Ghent"}


def test_r054_entries_older_than_30_days_are_removed(conn):
    audit.observe(conn, "oc_demo", FIRST, T0 - timedelta(days=40))
    old = _write(conn, "oc_demo", T0 - timedelta(days=31), {"city": "Old"})
    kept = _write(conn, "oc_demo", T0 - timedelta(days=29), {"city": "New"})
    audit.observe(conn, "oc_demo", SECOND, T0 - timedelta(days=1))
    assert audit.clean_up(conn, T0) == 1
    ids = [r["id"] for r in audit.entries(conn, "oc_demo")]
    assert old not in ids and kept in ids
    periods = conn.execute("SELECT count(*) FROM reset_period").fetchone()[0]
    assert periods == 2  # the first ended a day ago, so it stays


def test_r050_a_declined_elicitation_and_a_refused_write_are_recorded(conn):
    audit.observe(conn, "oc_demo", FIRST, T0)
    recorder = audit.Recorder(conn, database="oc_demo", actor_kind="visitor", clock=lambda: T0)
    with FakeOdoo({"demo": w._database()}) as server:
        store = proposals.Store()
        proposal, token = w._propose(
            server,
            "propose_update",
            {"model": "res.partner", "id": 1, "values": {"city": "Leiden"}},
            store,
        )
        with pytest.raises(approval.ApprovalRefused):
            approval.by_elicitation(
                store,
                proposal.id,
                token,
                elicit=lambda m, c: {"action": "decline"},
                database="oc_demo",
                odoo=w._odoo(server),
                read_marker=lambda: w.MARKER,
                audit=recorder.event,
            )
        proposal, token = w._propose(
            server,
            "propose_update",
            {"model": "res.partner", "id": 1, "values": {"city": "Leiden"}},
            store,
        )
        with pytest.raises(Exception, match="reset_since_proposed"):
            approval.by_token(
                store,
                proposal.id,
                token,
                database="oc_demo",
                odoo=w._odoo(server),
                read_marker=lambda: SECOND,
                audit=recorder.event,
            )
    rows = audit.entries(conn, "oc_demo")
    assert [(r["action"], r["decision"]) for r in rows] == [
        ("approval", "declined"),
        ("approval", "approved"),
        ("not_written", None),
    ]
    assert json.dumps([r["written_values"] for r in rows]) == "[null, null, null]"


# -- the review of PR 383 --


def test_r053_a_write_with_no_open_period_is_refused(conn):
    with pytest.raises(InvalidEntry, match="open reset period"):
        _write(conn, "oc_demo", T0, {"city": "Leiden"})
    # Entries without values may have no period, before the first reading.
    audit.record(conn, database="oc_demo", actor_kind="visitor", now=T0, event=Event("docs_search"))
    assert audit.entries(conn, "oc_demo")[0]["period_id"] is None


def test_r053_values_of_an_entry_with_no_period_go_at_the_next_reset(conn):
    # Made impossible by record(); a row from before this rule still goes.
    conn.execute(
        "INSERT INTO audit_entry (at, database, actor_kind, action, model, record_id,"
        " field_names, written_values) VALUES (%s, 'oc_demo', 'visitor', 'written',"
        " 'res.partner', 1, '{city}', '{\"city\": \"Leiden\"}')",
        [T0],
    )
    audit.observe(conn, "oc_demo", FIRST, T0 + timedelta(hours=1))
    assert audit.entries(conn, "oc_demo")[0]["written_values"] is None


def _connect(conn):
    base = psycopg.conninfo.conninfo_to_dict(os.environ["TEST_DATABASE_URL"])
    base["dbname"] = conn.info.dbname
    return psycopg.connect(psycopg.conninfo.make_conninfo(**base), autocommit=True)


def test_r053_a_write_recorded_during_a_reset_never_keeps_its_values(conn):
    import threading

    for round_ in range(10):
        start = T0 + timedelta(days=round_)
        audit.observe(conn, "oc_demo", f"{round_:032x}.old", start)
        barrier = threading.Barrier(5)
        errors = []

        def write(n, start=start, barrier=barrier, errors=errors):
            with _connect(conn) as own:
                barrier.wait()
                try:
                    _write(own, "oc_demo", start, {"city": f"C{n}"})
                except Exception as error:  # noqa: BLE001 - collected for the assert
                    errors.append(error)

        def reset(start=start, barrier=barrier, round_=round_):
            with _connect(conn) as own:
                barrier.wait()
                audit.observe(own, "oc_demo", f"{round_:032x}.new", start + timedelta(hours=1))

        workers = [threading.Thread(target=write, args=(n,)) for n in range(4)]
        workers.append(threading.Thread(target=reset))
        for worker in workers:
            worker.start()
        for worker in workers:
            worker.join()
        assert errors == []
        kept = conn.execute(
            "SELECT count(*) FROM audit_entry e JOIN reset_period p ON p.id = e.period_id"
            " WHERE p.ended_at IS NOT NULL AND e.written_values IS NOT NULL"
        ).fetchone()[0]
        assert kept == 0


def test_r050_refused_tool_calls_are_recorded_by_name(conn):
    from odoo_copilot import agent

    audit.observe(conn, "oc_demo", FIRST, T0)
    recorder = audit.Recorder(conn, database="oc_demo", actor_kind="visitor", clock=lambda: T0)
    with FakeOdoo({"demo": w._database()}) as server:
        model = w.Scripted(
            [
                w.Answer(
                    tool_calls=(
                        w.call("aggregate", {"model": "res.partner"}, 0),  # not offered here
                        w.call("drop_tables", {"model": "res.partner"}, 1),
                        w.call("search_records", "{not json", 2),
                    )
                ),
                w.Answer(text="PROPOSE: update"),
                w.Answer(
                    tool_calls=(
                        w.call(
                            "propose_update",
                            {"model": "res.partner", "id": 1, "values": {"vat": "BE1"}},
                        ),
                    )
                ),
            ]
        )
        result = agent.ask(
            "q",
            retrieve=lambda q: agent.Retrieved(pages=w.RETRIEVED.fields and ()),
            call_model=model,
            odoo=w._odoo(server),
            scope=w.SCOPE,
            search_docs=lambda q: [],
            writes=w._writes(proposals.Store()),
            audit=recorder.event,
        )
    assert result.reason == "not_on_write_list"
    rows = audit.entries(conn, "oc_demo")
    assert [(r["action"], r["model"]) for r in rows] == [
        ("aggregate", "res.partner"),
        ("unknown_tool", "res.partner"),
        ("search_records", None),
        ("propose_update", "res.partner"),
    ]
