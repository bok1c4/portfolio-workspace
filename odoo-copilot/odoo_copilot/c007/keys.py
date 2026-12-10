"""C-007's idempotency keys in ``oc_app`` (C007-15, C007-16; R-083;
docs/design.md, "Data": ``c007_key``).

A key is kept with the reset it was used in, by the reset marker's value,
and is forgotten once ``di_demo`` has been reset again: the bill it named
is gone, and the same key then makes a new one. Nothing else is kept: the
content's hash, the bill's id, and the result as it was answered, which
holds what Odoo holds for the bill and no key or address.
"""

from __future__ import annotations

import json
import threading
from datetime import datetime
from typing import Any

import psycopg

from .service import Stored

SCHEMA = """
CREATE TABLE IF NOT EXISTS c007_key (
    key text NOT NULL,
    reset_id text NOT NULL,
    content_hash text NOT NULL,
    started_at timestamptz NOT NULL,
    bill_id bigint,
    result jsonb,
    PRIMARY KEY (reset_id, key)
);
-- One key per bill (C007-15): a bill found again is never held by two.
CREATE UNIQUE INDEX IF NOT EXISTS c007_key_bill ON c007_key (reset_id, bill_id)
    WHERE bill_id IS NOT NULL;
"""


def migrate(conn: psycopg.Connection) -> None:
    conn.execute(SCHEMA)


class PostgresKeys:
    """The keys, on one autocommit connection shared by the service's
    workers; one statement at a time."""

    def __init__(self, conn: psycopg.Connection) -> None:
        if not conn.autocommit:
            raise ValueError("PostgresKeys needs an autocommit connection")
        self._conn = conn
        self._lock = threading.Lock()

    def _run(self, query: str, params: list[Any]) -> psycopg.Cursor:
        with self._lock:
            return self._conn.execute(query, params)

    def forget_other(self, reset_id: str) -> None:
        self._run("DELETE FROM c007_key WHERE reset_id <> %s", [reset_id])

    def get(self, key: str, reset_id: str) -> Stored | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT content_hash, started_at, bill_id, result FROM c007_key"
                " WHERE reset_id = %s AND key = %s",
                [reset_id, key],
            ).fetchone()
        if row is None:
            return None
        return Stored(content_hash=row[0], started_at=row[1], bill_id=row[2], result=row[3])

    def begin(self, key: str, reset_id: str, content_hash: str, now: datetime) -> None:
        self._run(
            "INSERT INTO c007_key (key, reset_id, content_hash, started_at)"
            " VALUES (%s, %s, %s, %s)",
            [key, reset_id, content_hash, now],
        )

    def claim(self, key: str, reset_id: str, bill_id: int) -> bool:
        """Tie ``bill_id`` to this key, unless another key holds it."""
        with self._lock:
            try:
                with self._conn.transaction():
                    changed = self._conn.execute(
                        "UPDATE c007_key SET bill_id = %s WHERE reset_id = %s AND key = %s",
                        [bill_id, reset_id, key],
                    ).rowcount
            except psycopg.errors.UniqueViolation:
                return False
        return changed == 1

    def settle(self, key: str, reset_id: str, bill_id: int, result: dict[str, Any]) -> None:
        self._run(
            "UPDATE c007_key SET bill_id = %s, result = %s::jsonb WHERE reset_id = %s AND key = %s",
            [bill_id, json.dumps(result), reset_id, key],
        )

    def drop(self, key: str, reset_id: str) -> None:
        self._run("DELETE FROM c007_key WHERE reset_id = %s AND key = %s", [reset_id, key])

    def count(self, reset_id: str) -> int:
        with self._lock:
            return self._conn.execute(
                "SELECT count(*) FROM c007_key WHERE reset_id = %s", [reset_id]
            ).fetchone()[0]

    def claimed(self, reset_id: str) -> set[int]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT bill_id FROM c007_key WHERE reset_id = %s AND bill_id IS NOT NULL",
                [reset_id],
            ).fetchall()
        return {r[0] for r in rows}
