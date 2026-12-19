"""The audit log in ``oc_app``, its reset periods and its clean-up (task
T-09; R-050 to R-054, R-057; ADR-0005; docs/design.md, "Data").

- **Entries (R-050, R-051).** One entry per tool call, proposal, approval
  decision and write. "Each tool call" is each call the model made, whether
  it ran or was refused before running (not offered, bad arguments, a
  write-list refusal); a refused call is recorded by its tool's name, or
  ``unknown_tool``, with the model only when it is one in scope. An approval
  attempt that names no stored proposal, or a wrong token or database, is
  not an approval decision and is not recorded. Each entry holds the time,
  the reset period, the kind of actor, the action, the model, the record by
  id, the names of the fields changed, the approval decision, and for a
  write its written values.
- **Nothing else (R-052).** An entry has no column for free text. The
  question, the answer, an address, a key or a session id cannot be stored:
  every value is checked to be a name, a number, a fixed word or, for a
  write, the values written to Odoo.
- **Reset periods (R-053, ADR-0005).** ``observe`` is given each reading of
  a database's reset marker. When the marker shows a new reset, the open
  period is closed, the written values of that database's closed periods,
  and of any entry made with no period, are set to null, and a new period
  opens. ``record`` reads the period under the same lock, and refuses a
  write with no open period. The rest of each entry stays
  (R-057); the reset job itself never connects to ``oc_app``.
- **C-007's calls (C007-23).** Each of ``doc-intake``'s calls is an entry
  under its tool's name, with the code it was answered with (C007-14), or
  none when it succeeded. A code is a fixed word.
- **Clean-up (R-054).** ``clean_up`` removes entries, and ended periods,
  older than 30 days.
"""

from __future__ import annotations

import json
import re
import zlib
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

import psycopg

from . import marker

KEEP = timedelta(days=30)

ACTORS = frozenset({"visitor", "consumer", "owner"})
ACTIONS = frozenset(
    {
        "search_records",
        "read_records",
        "aggregate",
        "docs_search",
        "propose_create",
        "propose_update",
        "propose_action",
        "unknown_tool",
        "lookup_vendors",
        "lookup_purchase_taxes",
        "lookup_currencies",
        "intake_status",
        "create_draft_vendor_bill",
        "proposed",
        "approval",
        "written",
        "not_written",
    }
)
DECISIONS = frozenset({"approved", "declined"})
CODES = frozenset(
    {
        "vendor_unknown",
        "tax_unknown",
        "currency_inactive",
        "validation_error",
        "period_limit",
        "not_approved",
        "duplicate_key",
        "timeout",
        "odoo_unreachable",
        "invalid_request",
    }
)
_NAME = re.compile(r"^[a-z_][a-z0-9_.]{0,79}$")
_CONSUMER = re.compile(r"^[a-z][a-z0-9-]{0,39}$")

SCHEMA = """
CREATE TABLE IF NOT EXISTS reset_period (
    id bigserial PRIMARY KEY,
    database text NOT NULL,
    reset_id text NOT NULL,
    started_at timestamptz NOT NULL,
    ended_at timestamptz
);
CREATE UNIQUE INDEX IF NOT EXISTS reset_period_open
    ON reset_period (database) WHERE ended_at IS NULL;
CREATE TABLE IF NOT EXISTS audit_entry (
    id bigserial PRIMARY KEY,
    at timestamptz NOT NULL,
    database text NOT NULL,
    period_id bigint REFERENCES reset_period (id) ON DELETE SET NULL,
    actor_kind text NOT NULL,
    consumer text,
    action text NOT NULL,
    model text,
    record_id bigint,
    field_names text[] NOT NULL DEFAULT '{}',
    decision text,
    written_values jsonb,
    code text
);
CREATE INDEX IF NOT EXISTS audit_entry_at ON audit_entry (at);
CREATE INDEX IF NOT EXISTS audit_entry_period ON audit_entry (period_id);
"""


class InvalidEntry(ValueError):
    """An entry with a value the log does not take (R-052)."""


@dataclass(frozen=True)
class Event:
    """What happened, without who or when: the recorder adds those."""

    action: str
    model: str | None = None
    record_id: int | None = None
    fields: tuple[str, ...] = ()
    decision: str | None = None
    written_values: dict[str, Any] | None = None
    code: str | None = None  # C-007's answer code (C007-23)


def migrate(conn: psycopg.Connection) -> None:
    conn.execute(SCHEMA)


def _lock(conn: psycopg.Connection, database: str) -> None:
    conn.execute("SELECT pg_advisory_xact_lock(%s)", [zlib.crc32(f"audit:{database}".encode())])


def current_period(conn: psycopg.Connection, database: str) -> int | None:
    row = conn.execute(
        "SELECT id FROM reset_period WHERE database = %s AND ended_at IS NULL", [database]
    ).fetchone()
    return row[0] if row else None


def observe(
    conn: psycopg.Connection, database: str, value: str | None, now: datetime
) -> tuple[int | None, bool]:
    """Take one reading of ``database``'s reset marker. Returns the open
    period's id and whether a new period began. While the marker reads
    ``resetting``, or there is none, nothing changes."""
    if value is None or value == marker.RESETTING:
        return current_period(conn, database), False
    with conn.transaction():
        _lock(conn, database)
        row = conn.execute(
            "SELECT id, reset_id FROM reset_period WHERE database = %s AND ended_at IS NULL",
            [database],
        ).fetchone()
        if row and row[1] == value:
            return row[0], False
        if row:
            conn.execute("UPDATE reset_period SET ended_at = %s WHERE id = %s", [now, row[0]])
        # R-053: the written values of every ended period of this database
        # go, and of any entry made with no period at all.
        conn.execute(
            "UPDATE audit_entry e SET written_values = NULL FROM reset_period p"
            " WHERE e.period_id = p.id AND p.database = %s AND p.ended_at IS NOT NULL"
            " AND e.written_values IS NOT NULL",
            [database],
        )
        conn.execute(
            "UPDATE audit_entry SET written_values = NULL"
            " WHERE database = %s AND period_id IS NULL AND written_values IS NOT NULL",
            [database],
        )
        period = conn.execute(
            "INSERT INTO reset_period (database, reset_id, started_at)"
            " VALUES (%s, %s, %s) RETURNING id",
            [database, value, now],
        ).fetchone()[0]
    return period, True


def _check(database: str, actor_kind: str, consumer: str | None, event: Event) -> None:
    if not _NAME.match(database):
        raise InvalidEntry("database")
    if actor_kind not in ACTORS:
        raise InvalidEntry("actor_kind")
    if (consumer is None) != (actor_kind != "consumer"):
        raise InvalidEntry("consumer")
    if consumer is not None and not _CONSUMER.match(consumer):
        raise InvalidEntry("consumer")
    if event.action not in ACTIONS:
        raise InvalidEntry("action")
    if event.model is not None and not _NAME.match(event.model):
        raise InvalidEntry("model")
    if event.record_id is not None and (
        isinstance(event.record_id, bool) or not isinstance(event.record_id, int)
    ):
        raise InvalidEntry("record_id")
    if not all(isinstance(f, str) and _NAME.match(f) for f in event.fields):
        raise InvalidEntry("fields")
    if event.decision is not None and event.decision not in DECISIONS:
        raise InvalidEntry("decision")
    if event.code is not None and event.code not in CODES:
        raise InvalidEntry("code")
    if event.written_values is not None:
        if event.action != "written" or not isinstance(event.written_values, dict):
            raise InvalidEntry("written_values")
        if not all(isinstance(k, str) and _NAME.match(k) for k in event.written_values):
            raise InvalidEntry("written_values")


def record(
    conn: psycopg.Connection,
    *,
    database: str,
    actor_kind: str,
    event: Event,
    now: datetime,
    consumer: str | None = None,
) -> int:
    """Write one entry in the database's open reset period.

    The period is read under the same lock ``observe`` takes, so an entry
    never lands in a period that ended meanwhile with its values intact. A
    write with no open period is refused: its values would have no reset to
    go with (R-053); the executor writes nothing without a marker anyway."""
    _check(database, actor_kind, consumer, event)
    written = (
        json.dumps(event.written_values, default=str) if event.written_values is not None else None
    )
    with conn.transaction():
        _lock(conn, database)
        period = current_period(conn, database)
        if period is None and event.written_values is not None:
            raise InvalidEntry("a write needs an open reset period")
        return _insert(conn, database, period, actor_kind, consumer, event, written, now)


def _insert(conn, database, period, actor_kind, consumer, event, written, now) -> int:
    return conn.execute(
        "INSERT INTO audit_entry (at, database, period_id, actor_kind, consumer, action, model,"
        " record_id, field_names, decision, written_values, code)"
        " VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s) RETURNING id",
        [
            now,
            database,
            period,
            actor_kind,
            consumer,
            event.action,
            event.model,
            event.record_id,
            list(event.fields),
            event.decision,
            written,
            event.code,
        ],
    ).fetchone()[0]


def clean_up(conn: psycopg.Connection, now: datetime) -> int:
    """R-054: remove entries, and ended periods, older than 30 days. Returns
    how many entries were removed."""
    cutoff = now - KEEP
    with conn.transaction():
        removed = conn.execute("DELETE FROM audit_entry WHERE at < %s", [cutoff]).rowcount
        conn.execute(
            "DELETE FROM reset_period WHERE ended_at IS NOT NULL AND ended_at < %s", [cutoff]
        )
    return removed


class Recorder:
    """Records events for one request: one database, one kind of actor. The
    agent and the approval functions take ``recorder.event``."""

    def __init__(
        self,
        conn: psycopg.Connection,
        *,
        database: str,
        actor_kind: str,
        consumer: str | None = None,
        clock=lambda: datetime.now(UTC),
    ) -> None:
        self._conn = conn
        self._database = database
        self._actor = actor_kind
        self._consumer = consumer
        self._clock = clock

    def event(self, event: Event) -> int:
        """Record ``event``; return its entry's id."""
        return record(
            self._conn,
            database=self._database,
            actor_kind=self._actor,
            consumer=self._consumer,
            event=event,
            now=self._clock(),
        )


def entries(conn: psycopg.Connection, database: str) -> Sequence[dict[str, Any]]:
    """Every entry of a database, oldest first (for the public list, T-13)."""
    rows = conn.execute(
        "SELECT id, at, period_id, actor_kind, consumer, action, model, record_id,"
        " field_names, decision, written_values, code FROM audit_entry"
        " WHERE database = %s ORDER BY id",
        [database],
    )
    names = [c.name for c in rows.description]
    return [dict(zip(names, r, strict=True)) for r in rows.fetchall()]
