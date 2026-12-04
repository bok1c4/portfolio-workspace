"""Fake of the count store Worker (platform design, "The count store Worker",
"Testing without Cloudflare"; ADR-0006).

A small HTTP server on localhost that answers the Worker's calls (``reserve``,
``settle``, ``purge``, ``limits``, ``usage``, ``figures``, ``month``, ``record``,
``health``, each at ``/v1/<call>``) from SQLite, using the same
``platform/store/schema.sql`` and the same statements as the Worker
(``platform/store/worker/src/calls.ts``; keep the two in step). The shared
examples in ``platform/store/examples`` run against both, so the fake cannot
drift from the Worker.

Switches, settable while it runs, for the client library's tests (T-12):

    unreachable    every connection is cut without an answer (a network error)
    delay          seconds to wait before answering (a slow store)
    refuse_secret  every call is answered 401, as with a wrong secret

Run as a process::

    python -m portfolio_platform_fakes.count_store --port 0 --env dev --secret VALUE

which prints ``listening on PORT`` once it is ready; or in a test with
:class:`CountStoreFake`. The schema is found at ``$PLATFORM_STORE_DIR/schema.sql``,
or beside this package in the repository (``platform/store/schema.sql``).

Nothing here logs a request: the server's request log is turned off, and a
visitor's address is used only to compute its HMAC (R-053).
"""

from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import math
import os
import re
import secrets
import socket
import sqlite3
import struct
import threading
import time
from collections.abc import Callable, Sequence
from datetime import UTC, date, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

NOT_A_VISITOR = "NOT_A_VISITOR"
MAX_TOKENS = 10_000_000


def store_dir() -> Path:
    """The folder holding schema.sql and the shared examples."""
    configured = os.environ.get("PLATFORM_STORE_DIR")
    if configured:
        return Path(configured)
    return Path(__file__).resolve().parents[3] / "store"


def schema_version(schema_sql: str) -> int:
    found = re.search(r"^-- schema_version: (\d+)$", schema_sql, re.MULTILINE)
    if not found:
        raise ValueError("schema.sql declares no schema_version")
    return int(found.group(1))


# ---------------------------------------------------------------------------
# Input checks (worker/src/input.ts)


class BadInput(Exception):
    def __init__(self, field: str, message: str):
        super().__init__(message)
        self.field = field


class Conflict(Exception):
    pass


class StoreNotReady(Exception):
    pass


_UUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.I)
_DAY = re.compile(r"^\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])$")
_MONTH = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


def _is_number(v: Any) -> bool:
    return isinstance(v, int | float) and not isinstance(v, bool) and math.isfinite(v)


def _is_whole(v: Any) -> bool:
    return _is_number(v) and float(v).is_integer()


def _str(body: dict, field: str, max_len: int = 200) -> str:
    v = body.get(field)
    if not isinstance(v, str) or not v or len(v) > max_len:
        raise BadInput(field, f"{field} must be a non-empty text of at most {max_len} characters")
    return v


def _uuid(body: dict, field: str) -> str:
    v = body.get(field)
    if not isinstance(v, str) or not _UUID.match(v):
        raise BadInput(field, f"{field} must be a UUID")
    return v.lower()


def _one_of(body: dict, field: str, allowed: Sequence[str]) -> str:
    v = body.get(field)
    if not isinstance(v, str) or v not in allowed:
        raise BadInput(field, f"{field} must be one of: {', '.join(allowed)}")
    return v


def _count(body: dict, field: str, max_value: int = MAX_TOKENS) -> int:
    v = body.get(field)
    if not _is_whole(v) or v < 0 or v > max_value:
        raise BadInput(field, f"{field} must be a whole number from 0 to {max_value}")
    return int(v)


def _bool(body: dict, field: str, fallback: bool) -> bool:
    if field not in body:
        return fallback
    v = body[field]
    if not isinstance(v, bool):
        raise BadInput(field, f"{field} must be true or false")
    return v


def _absent(body: dict, field: str, why: str) -> None:
    if field in body:
        raise BadInput(field, f"{field} {why}")


def _valid_day(v: Any) -> bool:
    if not isinstance(v, str) or not _DAY.match(v):
        return False
    try:
        date.fromisoformat(v)
    except ValueError:
        return False
    return True


def _day(body: dict, field: str) -> str:
    v = body.get(field)
    if not _valid_day(v):
        raise BadInput(field, f"{field} must be a date written YYYY-MM-DD")
    return v


def _month(body: dict, field: str) -> str:
    v = body.get(field)
    if not isinstance(v, str) or not _MONTH.match(v):
        raise BadInput(field, f"{field} must be a month written YYYY-MM")
    return v


def _list(body: dict, field: str, max_len: int) -> list:
    v = body.get(field)
    if not isinstance(v, list) or not v or len(v) > max_len:
        raise BadInput(field, f"{field} must be a list of 1 to {max_len} entries")
    return v


def _entry(v: Any, field: str) -> dict:
    if not isinstance(v, dict):
        raise BadInput(field, f"{field} must be an object")
    return v


def _number_or_null(body: dict, field: str, path: str) -> float | int | None:
    v = body.get(field)
    if v is None:
        return None
    if not _is_number(v) or v < 0:
        raise BadInput(path, f"{path} must be a number of at least 0, or null")
    return v


def _scalar(body: dict, field: str, path: str) -> float | int | str | None:
    v = body.get(field)
    if v is None:
        return None
    if _is_number(v):
        return v
    if isinstance(v, str) and len(v) <= 200:
        return v
    raise BadInput(path, f"{path} must be a number, a text or null")


def _number_text(v: int | float) -> str:
    """A number as JavaScript's String() writes it, for the cases used here."""
    if isinstance(v, int) or float(v).is_integer():
        return str(int(v))
    return repr(float(v))


# ---------------------------------------------------------------------------
# Statements (worker/src/calls.ts)


def _units_of(model: str, tokens_in: str, tokens_out: str) -> str:
    return f"""(select cast(x as integer) + (x > cast(x as integer)) from (select
      {tokens_in} * cast((select value from limits where name = 'rate_in.' || {model}) as real)
        / 1000000.0
    + {tokens_out} * cast((select value from limits where name = 'rate_out.' || {model}) as real)
        / 1000000.0
    as x))"""


# Parameters as in calls.ts: ?1 id, ?2 day, ?3 visitor hash or null, ?4 named
# model or null, ?5 limits name of the model, ?6 and ?7 Workers AI and
# OpenRouter may be reserved, ?8 and ?9 tokens in and out, ?10 question or
# null (S-8: a production visitor's call has both ?3 and ?10, every other call
# neither).
_MODEL = "coalesce(?4, (select value from limits where name = ?5))"

_DECISION = f"""
select
  u.units as units,
  (?6 = 1 and u.units is not null and s.wai_share is not null
     and s.wai_spent < s.wai_share and s.wai_spent + u.units <= s.wai_share) as wai_ok,
  (?7 = 1 and s.or_share is not null and s.or_spent < s.or_share) as or_ok,
  (?3 is null or (s.vlimit is not null and s.qlimit is not null and (
     (s.qcalls is not null and s.qcalls < s.qlimit)
     or (s.qcalls is null and s.vn < s.vlimit)))) as visitor_ok,
  (?3 is not null and s.qcalls is not null and s.qlimit is not null
     and s.qcalls >= s.qlimit) as question_full,
  (s.wai_share is not null and s.or_share is not null and s.vlimit is not null
     and s.qlimit is not null) as limits_set
from
  (select {_units_of(_MODEL, "?8", "?9")} as units) as u,
  (select
     cast((select value from limits where name = 'share.workers-ai') as integer) as wai_share,
     cast((select value from limits where name = 'share.openrouter') as integer) as or_share,
     cast((select value from limits where name = 'visitor.limit') as integer) as vlimit,
     cast((select value from limits where name = 'visitor.calls_per_question') as integer)
       as qlimit,
     coalesce((select reserved + used from usage where day = ?2 and provider = 'workers-ai'), 0)
       as wai_spent,
     coalesce((select reserved + used from usage where day = ?2 and provider = 'openrouter'), 0)
       as or_spent,
     coalesce((select n from visitor_counts where day = ?2 and visitor_hmac = ?3), 0) as vn,
     (select calls from questions where day = ?2 and visitor_hmac = ?3 and question = ?10)
       as qcalls
  ) as s"""

_NEW_ROW = "exists (select 1 from reservations where id = ?1 and applied = 0)"

RESERVE_SQL = [
    f"""insert into reservations
     (id, day, visitor_hmac, wai_units, or_requests, applied, question)
   select ?1, ?2, ?3,
          case when d.wai_ok then d.units else 0 end,
          case when d.or_ok then 1 else 0 end,
          0, ?10
   from ({_DECISION}) as d
   where (d.wai_ok or d.or_ok) and d.visitor_ok and d.limits_set
     and (?6 = 0 or d.units is not null)
     and not exists (select 1 from reservations where id = ?1)""",
    f"""insert into usage (day, provider, reserved, used)
   select ?2, p.provider, 0, 0
   from (select 'workers-ai' as provider union all select 'openrouter') as p
   where {_NEW_ROW}
   on conflict (day, provider) do nothing""",
    f"""update usage set reserved = reserved
       + (select wai_units from reservations where id = ?1 and applied = 0)
   where day = ?2 and provider = 'workers-ai' and {_NEW_ROW}""",
    f"""update usage set reserved = reserved
       + (select or_requests from reservations where id = ?1 and applied = 0)
   where day = ?2 and provider = 'openrouter' and {_NEW_ROW}""",
    f"""insert into visitor_counts (day, visitor_hmac, n)
   select ?2, ?3, 1
   where ?3 is not null and ?10 is not null and {_NEW_ROW}
     and not exists (
       select 1 from questions where day = ?2 and visitor_hmac = ?3 and question = ?10)
   on conflict (day, visitor_hmac) do update set n = n + 1""",
    f"""insert into questions (day, visitor_hmac, question, calls)
   select ?2, ?3, ?10, 1
   where ?3 is not null and ?10 is not null and {_NEW_ROW}
   on conflict (day, visitor_hmac, question) do update set calls = calls + 1""",
    "update reservations set applied = 1 where id = ?1 and applied = 0",
    f"""select r.wai_units as wai_units, r.or_requests as or_requests, r.day as rday,
          d.units as units, d.wai_ok as wai_ok, d.or_ok as or_ok,
          d.visitor_ok as visitor_ok, d.question_full as question_full,
          d.limits_set as limits_set,
          (select value from limits where name = 'quota_codes') as quota_codes
   from ({_DECISION}) as d left join reservations as r on r.id = ?1""",
]

_OPEN = "exists (select 1 from reservations where id = ?1 and day = ?2 and applied = 1)"
_WAI_USED = f"""(case when ?3 = 1
  then coalesce({_units_of("?6", "?7", "?8")}, (select wai_units from reservations where id = ?1))
  else 0 end)"""

# The question row of the reservation being settled (S-8); matches nothing for
# a reservation with no question.
_ITS_QUESTION = """day = (select day from reservations where id = ?1)
     and visitor_hmac = (select visitor_hmac from reservations where id = ?1)
     and question = (select question from reservations where id = ?1)"""

SETTLE_SQL = [
    f"""update usage set
     reserved = max(0, reserved - (select wai_units from reservations where id = ?1)),
     used = used + {_WAI_USED}
   where day = ?2 and provider = 'workers-ai' and {_OPEN}""",
    f"""update usage set
     reserved = max(0, reserved - (select or_requests from reservations where id = ?1)),
     used = used + ?4
   where day = ?2 and provider = 'openrouter' and {_OPEN}""",
    f"""update visitor_counts set n = n - 1
   where ?5 = 1 and n > 0 and {_OPEN}
     and day = (select day from reservations where id = ?1)
     and visitor_hmac = (select visitor_hmac from reservations where id = ?1)
     and exists (select 1 from questions where {_ITS_QUESTION} and calls <= 1)""",
    f"""update questions set calls = calls - 1
   where ?5 = 1 and calls > 0 and {_OPEN} and {_ITS_QUESTION}""",
    f"delete from questions where ?5 = 1 and calls <= 0 and {_OPEN} and {_ITS_QUESTION}",
    f"select {_OPEN} as known, {_WAI_USED} as units_used",
    "delete from reservations where id = ?1 and day = ?2 and applied = 1",
]
_SETTLE_READ = len(SETTLE_SQL) - 2

_NOT_RECORDED = "not exists (select 1 from monthly where month = ?1)"

_WHOLE_NUMBERS = ("share.workers-ai", "share.openrouter", "visitor.limit")
_POSITIVE_WHOLE_NUMBERS = ("visitor.calls_per_question",)
_MODEL_NAMES = ("model.simple", "model.medium", "model.hard", "model.image", "model.embed")
_RATE = re.compile(r"^rate_(in|out)\.(.{1,200})$", re.S)
_LABELS = ("simple", "medium", "hard")


def _max_param(sql: str) -> int:
    return max((int(n) for n in re.findall(r"\?(\d+)", sql)), default=0)


class _Result:
    def __init__(self, rows: list[dict], changes: int):
        self.rows = rows
        self.changes = changes


# ---------------------------------------------------------------------------
# The store


class CountStore:
    """The calls of the Worker over one SQLite database. Each call's effect is
    one transaction, as one D1 batch is."""

    def __init__(self, env: str, schema_sql: str, now: Callable[[], datetime]):
        if env not in ("dev", "prod"):
            raise ValueError("env must be dev or prod")
        self.env = env
        self.now = now
        self.schema = schema_version(schema_sql)
        self._lock = threading.Lock()
        self._db = sqlite3.connect(":memory:", check_same_thread=False, isolation_level=None)
        self._db.row_factory = sqlite3.Row
        self._db.executescript(schema_sql)
        self._memory: tuple[str, bytes | None] | None = None

    # -- plumbing

    def batch(self, statements: list[tuple[str, Sequence[Any]]]) -> list[_Result]:
        """Runs the statements in order in one transaction; all or nothing."""
        with self._lock:
            self._db.execute("begin immediate")
            try:
                out = []
                for sql, params in statements:
                    cur = self._db.execute(sql, tuple(params[: _max_param(sql)]))
                    rows = [dict(r) for r in cur.fetchall()] if cur.description else []
                    out.append(_Result(rows, max(cur.rowcount, 0) if not cur.description else 0))
                self._db.execute("commit")
                return out
            except BaseException:
                self._db.execute("rollback")
                raise

    def dump(self) -> dict[str, list[dict]]:
        """Every row of every table, for tests of what the store holds."""
        with self._lock:
            names = [
                r[0]
                for r in self._db.execute(
                    "select name from sqlite_master where type = 'table' "
                    "and name not like 'sqlite_%' order by name"
                )
            ]
            return {n: [dict(r) for r in self._db.execute(f"select * from {n}")] for n in names}

    def forget_memory(self) -> None:
        self._memory = None

    def today(self) -> str:
        return self.now().astimezone(UTC).date().isoformat()

    # -- the day's salt (R-053)

    def _day_batch(self) -> tuple[str | None, dict]:
        now = self.now().astimezone(UTC)
        today = now.date().isoformat()
        year, month = (now.year, now.month - 1) if now.month > 1 else (now.year - 1, 12)
        previous_month_start = f"{year:04d}-{month:02d}-01"
        p = [today, secrets.token_hex(32), previous_month_start]
        statements: list[tuple[str, Sequence[Any]]] = []
        if self.env == "prod":
            statements.append(
                ("insert into salts (day, salt) values (?1, ?2) on conflict (day) do nothing", p)
            )
        statements += [
            ("delete from salts where day < ?1", p),
            ("delete from visitor_counts where day < ?1", p),
            ("delete from questions where day < ?1", p),
            ("delete from reservations where day < ?1", p),
        ]
        if self.env == "dev":
            statements.append(("delete from usage where day < ?3", p))
        statements.append(("select salt from salts where day = ?1", p))
        results = self.batch(statements)
        offset = 1 if self.env == "prod" else 0
        deleted = {
            "salts": results[offset].changes,
            "visitor_counts": results[offset + 1].changes,
            "questions": results[offset + 2].changes,
            "reservations": results[offset + 3].changes,
        }
        if self.env == "dev":
            deleted["usage"] = results[offset + 4].changes
        salt_rows = results[-1].rows
        salt = salt_rows[0]["salt"] if (self.env == "prod" and salt_rows) else None
        return salt, deleted

    def _todays_key(self) -> bytes | None:
        today = self.today()
        if self._memory is not None and self._memory[0] == today:
            return self._memory[1]
        salt, _ = self._day_batch()
        if self.env == "prod" and not salt:
            raise RuntimeError("no salt after the day batch")
        self._memory = (today, bytes.fromhex(salt) if salt else None)
        return self._memory[1]

    def _visitor_hash(self, address: str) -> str:
        key = self._todays_key()
        if key is None:
            raise RuntimeError("no salt")
        return hmac.new(key, address.encode(), hashlib.sha256).hexdigest()

    # -- the calls

    def purge(self, body: dict, query: dict) -> dict:
        salt, deleted = self._day_batch()
        self._memory = (self.today(), bytes.fromhex(salt) if salt else None)
        return {"day": self.today(), "deleted": deleted}

    def reserve(self, b: dict, query: dict) -> dict:
        id_ = _uuid(b, "id")
        kind = _one_of(b, "kind", ("generate", "embed"))
        image = _bool(b, "image", False)
        tokens_in = _count(b, "tokens_in_estimate")
        tokens_out = _count(b, "tokens_out_max")
        if tokens_in + tokens_out < 1:
            raise BadInput(
                "tokens_in_estimate", "tokens_in_estimate and tokens_out_max add up to 0"
            )

        named = None
        limits_name = None
        wai, openrouter = 1, 1
        if kind == "embed":
            _absent(b, "label", "is not taken by an embedding")
            _absent(b, "model", "is not taken by an embedding")
            limits_name = "model.embed"
            openrouter = 0
        elif "model" in b:
            _absent(b, "label", "and model cannot both be given")
            if self.env == "prod":
                raise BadInput("model", "a named model is refused in production (R-054)")
            named = _str(b, "model")
            if named.startswith("workers-ai/"):
                openrouter = 0
            elif named.startswith("openrouter/"):
                wai = 0
            else:
                raise BadInput("model", "model must start with workers-ai/ or openrouter/")
        else:
            label = _one_of(b, "label", _LABELS)
            limits_name = "model.image" if image else f"model.{label}"
            if image:
                # R-055, R-019 (S-9, proposed): the fallback model does not
                # read images, so a request with an image has no fallback. No
                # OpenRouter request is reserved, tier `fallback` is never
                # answered, and with no Workers AI share left it is refused:
                # daily. Mirrors the Worker (calls.ts, reserve).
                openrouter = 0

        # The question (S-8): its form is checked wherever it is sent; an
        # embedding never belongs to one.
        if kind == "embed":
            _absent(b, "question", "is not taken by an embedding")
        sent_question = _uuid(b, "question") if "question" in b else None

        # The visitor and the question (R-022, R-053). Development ignores
        # both; embeddings skip both.
        visitor = None
        question = None
        if self.env == "prod" and kind == "generate":
            v = b.get("visitor")
            if not isinstance(v, str) or not v or len(v) > 64:
                raise BadInput(
                    "visitor", "a text call in production needs a visitor address or NOT_A_VISITOR"
                )
            if v == NOT_A_VISITOR:
                if sent_question is not None:
                    raise BadInput(
                        "question", "a question needs a visitor address, not NOT_A_VISITOR"
                    )
            else:
                if sent_question is None:
                    raise BadInput(
                        "question", "a text call with a visitor address needs its question"
                    )
                question = sent_question
                visitor = self._visitor_hash(v)
        if visitor is None:
            self._todays_key()

        today = self.today()
        p = [
            id_, today, visitor, named, limits_name, wai, openrouter, tokens_in, tokens_out,
            question,
        ]
        results = self.batch([(sql, p) for sql in RESERVE_SQL])
        row = results[-1].rows[0]
        try:
            quota_codes = json.loads(row["quota_codes"]) if row["quota_codes"] else []
        except ValueError:
            quota_codes = []

        if row["rday"] is not None:
            wai_units = row["wai_units"] or 0
            or_requests = row["or_requests"] or 0
            return {
                "day": row["rday"],
                "tier": "primary" if wai_units > 0 else "fallback" if or_requests > 0 else None,
                "fallback_allowed": wai_units > 0 and or_requests > 0,
                "units_reserved": wai_units,
                "refused": None,
                "quota_codes": quota_codes,
            }
        if wai == 1 and row["units"] is None:
            if named is not None:
                raise BadInput("model", "the store holds no rate for this model")
            raise StoreNotReady("the store's limits are not set")
        if not row["limits_set"]:
            raise StoreNotReady("the store's limits are not set")
        # With no share left, daily whatever the visitor's counts; otherwise
        # question or visitor, which never both apply (calls.ts, refusal).
        share_left = bool(row["wai_ok"]) or bool(row["or_ok"])
        if not share_left or row["visitor_ok"]:
            refused = "daily"
        else:
            refused = "question" if row["question_full"] else "visitor"
        return {
            "day": today,
            "tier": None,
            "fallback_allowed": False,
            "units_reserved": 0,
            "refused": refused,
            "quota_codes": quota_codes,
        }

    def settle(self, b: dict, query: dict) -> dict:
        id_ = _uuid(b, "id")
        outcome = _one_of(b, "outcome", ("answered", "refused", "failed", "not_sent"))
        provider = model = None
        tokens_in = tokens_out = 0
        if outcome == "answered":
            provider = _one_of(b, "provider", ("workers-ai", "openrouter"))
            model = _str(b, "model")
            tokens_in = _count(b, "tokens_in")
            tokens_out = _count(b, "tokens_out")
        self._todays_key()
        p = [
            id_,
            self.today(),
            1 if provider == "workers-ai" else 0,
            1 if provider == "openrouter" else 0,
            0 if outcome == "answered" else 1,
            model,
            tokens_in,
            tokens_out,
        ]
        results = self.batch([(sql, p) for sql in SETTLE_SQL])
        row = results[_SETTLE_READ].rows[0]
        return {"known": bool(row["known"]), "units_used": row["units_used"] or 0}

    def limits(self, b: dict, query: dict) -> dict:
        given = b.get("limits")
        if not isinstance(given, dict):
            raise BadInput("limits", "limits must be an object of name and value")
        stored: list[tuple[str, str]] = []
        rated: set[tuple[str, str]] = set()
        for name, value in given.items():
            field = f"limits.{name}"
            rate = _RATE.match(name)
            if name in _WHOLE_NUMBERS:
                if not _is_whole(value) or value < 0:
                    raise BadInput(field, f"{field} must be a whole number of at least 0")
                stored.append((name, _number_text(value)))
            elif name in _POSITIVE_WHOLE_NUMBERS:
                if not _is_whole(value) or value < 1:
                    raise BadInput(field, f"{field} must be a whole number of at least 1")
                stored.append((name, _number_text(value)))
            elif name in _MODEL_NAMES:
                if not isinstance(value, str) or not value or len(value) > 200:
                    raise BadInput(field, f"{field} must be a model name")
                stored.append((name, value))
            elif rate:
                if not _is_number(value) or value <= 0:
                    raise BadInput(field, f"{field} must be a number above 0")
                rated.add((rate.group(1), rate.group(2)))
                stored.append((name, _number_text(value)))
            elif name == "quota_codes":
                if not isinstance(value, list) or not all(
                    (isinstance(c, str) and c) or (isinstance(c, int) and not isinstance(c, bool))
                    for c in value
                ):
                    raise BadInput(field, f"{field} must be a list of codes")
                stored.append((name, json.dumps(value, separators=(",", ":"))))
            else:
                raise BadInput(field, f"unknown limit {name}")
        for name in (*_WHOLE_NUMBERS, *_POSITIVE_WHOLE_NUMBERS, *_MODEL_NAMES, "quota_codes"):
            if given.get(name) is None:
                raise BadInput(f"limits.{name}", f"missing limit {name}")
        for name in _MODEL_NAMES:
            model = given[name]
            for side in ("in", "out"):
                if (side, model) not in rated:
                    raise BadInput(f"limits.rate_{side}.{model}", f"missing rate for {model}")
        for side, model in rated:
            other = "out" if side == "in" else "in"
            if (other, model) not in rated:
                raise BadInput(f"limits.rate_{other}.{model}", f"missing rate for {model}")
        self.batch(
            [("delete from limits", [])]
            + [("insert into limits (name, value) values (?1, ?2)", [n, v]) for n, v in stored]
        )
        return {"written": len(stored)}

    def _usage_statement(self, kind: str, value: str) -> tuple[str, list]:
        where = "day = ?1" if kind == "day" else "substr(day, 1, 7) = ?1"
        return (
            f"select day, provider, reserved, used from usage where {where} order by day, provider",
            [value],
        )

    def usage(self, b: dict, query: dict) -> dict:
        d, m = query.get("day"), query.get("month")
        if (d is None) == (m is None):
            raise BadInput("day", "give exactly one of day or month")
        if d is not None:
            kind, value = "day", _day({"day": d}, "day")
        else:
            kind, value = "month", _month({"month": m}, "month")
        rows = self.batch([self._usage_statement(kind, value)])[0].rows
        return {kind: value, "usage": rows}

    def figures(self, b: dict, query: dict) -> dict:
        m = _month(b, "month")
        statements = []
        for i, item in enumerate(_list(b, "figures", 100)):
            f = _entry(item, f"figures.{i}")
            key = _str(f, "key")
            value = _scalar(f, "value", f"figures.{i}.value")
            if not _valid_day(f.get("collected_on")):
                raise BadInput(
                    f"figures.{i}.collected_on", "collected_on must be a date written YYYY-MM-DD"
                )
            statements.append(
                (
                    "insert into record_figures (month, key, value, collected_on) "
                    "values (?1, ?2, ?3, ?4) on conflict (month, key) do update set "
                    "value = excluded.value, collected_on = excluded.collected_on",
                    [m, key, value, f["collected_on"]],
                )
            )
        results = self.batch(statements)
        return {"written": sum(r.changes for r in results)}

    def month(self, b: dict, query: dict) -> dict:
        m = _month({"month": query.get("month")}, "month")
        results = self.batch(
            [
                (
                    "select key, value, collected_on from record_figures "
                    "where month = ?1 order by key",
                    [m],
                ),
                self._usage_statement("month", m),
                (
                    "select month, provider, usd, usage, source from monthly "
                    "where month < ?1 order by month, provider",
                    [m],
                ),
                (
                    "select month, service, budget_mb, peak_mb from service_memory "
                    "where month < ?1 order by month, service",
                    [m],
                ),
            ]
        )
        return {
            "month": m,
            "figures": results[0].rows,
            "usage": results[1].rows,
            "records": {"monthly": results[2].rows, "service_memory": results[3].rows},
        }

    def record(self, b: dict, query: dict) -> dict:
        m = _month(b, "month")
        providers = []
        for i, item in enumerate(_list(b, "monthly", 20)):
            f = _entry(item, f"monthly.{i}")
            providers.append(
                (
                    _str(f, "provider"),
                    _number_or_null(f, "usd", f"monthly.{i}.usd"),
                    _scalar(f, "usage", f"monthly.{i}.usage"),
                    _str(f, "source"),
                )
            )
        if len({p[0] for p in providers}) != len(providers):
            raise BadInput("monthly", "a provider is named twice")
        services = []
        if "service_memory" in b:
            for i, item in enumerate(_list(b, "service_memory", 50)):
                f = _entry(item, f"service_memory.{i}")
                budget = _count(f, "budget_mb", 1_000_000)
                services.append(
                    (
                        _str(f, "service"),
                        budget,
                        _number_or_null(f, "peak_mb", f"service_memory.{i}.peak_mb"),
                    )
                )
        if len({s[0] for s in services}) != len(services):
            raise BadInput("service_memory", "a service is named twice")

        values = ", ".join(
            f"(?{2 + i * 4}, ?{3 + i * 4}, ?{4 + i * 4}, ?{5 + i * 4})"
            for i in range(len(providers))
        )
        statements: list[tuple[str, Sequence[Any]]] = [
            (
                "insert into service_memory (month, service, budget_mb, peak_mb) "
                f"select ?1, ?2, ?3, ?4 where {_NOT_RECORDED}",
                [m, *s],
            )
            for s in services
        ]
        statements.append(
            (f"delete from usage where substr(day, 1, 7) = ?1 and {_NOT_RECORDED}", [m])
        )
        statements.append(
            (
                "insert into monthly (month, provider, usd, usage, source) "
                f"select ?1, column1, column2, column3, column4 from (values {values}) "
                f"where {_NOT_RECORDED}",
                [m, *[v for p in providers for v in p]],
            )
        )
        results = self.batch(statements)
        written = results[-1].changes
        if written == 0:
            raise Conflict(f"{m} already has a record")
        service_rows = sum(r.changes for r in results[: len(services)])
        return {"written": written + service_rows, "usage_deleted": results[len(services)].changes}

    def health(self, b: dict, query: dict) -> dict:
        return {"schema": self.schema}


# name: (method, production only)
CALLS = {
    "reserve": ("POST", False),
    "settle": ("POST", False),
    "purge": ("POST", False),
    "limits": ("POST", False),
    "usage": ("GET", False),
    "figures": ("POST", True),
    "month": ("GET", True),
    "record": ("POST", True),
    "health": ("GET", False),
}


class _Server(ThreadingHTTPServer):
    # Room for many calls arriving at once (the concurrency tests send 20).
    request_queue_size = 128


class CountStoreFake:
    """The fake Worker on a local port. Use as a context manager or call
    :meth:`start` and :meth:`stop`."""

    def __init__(
        self,
        env: str = "dev",
        secret: str = "fake-count-store-secret",
        *,
        port: int = 0,
        schema_path: Path | None = None,
        now: Callable[[], datetime] | None = None,
    ):
        schema_sql = (schema_path or store_dir() / "schema.sql").read_text()
        self.store = CountStore(env, schema_sql, now or (lambda: datetime.now(UTC)))
        self.env = env
        self.secret = secret
        self.unreachable = False
        self.delay = 0.0
        self.refuse_secret = False
        self._server = _Server(("127.0.0.1", port), _handler(self))
        self._server.daemon_threads = True
        self._thread: threading.Thread | None = None

    @property
    def port(self) -> int:
        return self._server.server_address[1]

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    def start(self) -> CountStoreFake:
        self._thread = threading.Thread(
            target=self._server.serve_forever,
            kwargs={"poll_interval": 0.05},
            name="count-store-fake",
            daemon=True,
        )
        self._thread.start()
        return self

    def stop(self) -> None:
        self._server.shutdown()
        self._server.server_close()

    def __enter__(self) -> CountStoreFake:
        return self.start()

    def __exit__(self, *exc) -> None:
        self.stop()

    def answer(self, method: str, path: str, headers: dict, raw_body: bytes) -> tuple[int, dict]:
        """One call, as the Worker answers it: (status, body)."""
        env = self.env

        def out(status: int, body: dict) -> tuple[int, dict]:
            return status, {"env": env, **body}

        sent = hashlib.sha256((headers.get("authorization") or "").encode()).digest()
        wanted = hashlib.sha256(f"Bearer {self.secret}".encode()).digest()
        if self.refuse_secret or not self.secret or not hmac.compare_digest(sent, wanted):
            return out(401, {"error": "unauthorized"})

        parts = urlsplit(path)
        match = re.fullmatch(r"/v1/([a-z]+)", parts.path)
        spec = CALLS.get(match.group(1)) if match else None
        if spec is None or (spec[1] and env != "prod"):
            return out(404, {"error": "not_found"})
        if method != spec[0]:
            return out(405, {"error": "method_not_allowed", "message": f"use {spec[0]}"})
        body: dict = {}
        if method == "POST":
            try:
                parsed = json.loads(raw_body or b"null")
            except ValueError:
                parsed = None
            if not isinstance(parsed, dict):
                return out(
                    400,
                    {
                        "error": "bad_input",
                        "field": "body",
                        "message": "the body must be a JSON object",
                    },
                )
            body = parsed
        query = {k: v[0] for k, v in parse_qs(parts.query, keep_blank_values=True).items()}
        try:
            return out(200, getattr(self.store, match.group(1))(body, query))
        except BadInput as e:
            return out(400, {"error": "bad_input", "field": e.field, "message": str(e)})
        except Conflict as e:
            return out(409, {"error": "conflict", "message": str(e)})
        except StoreNotReady as e:
            return out(500, {"error": "store_error", "message": str(e)})
        except Exception:
            return out(500, {"error": "store_error"})


def _handler(fake: CountStoreFake):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, format, *args):  # noqa: A002 - nothing is logged (R-053)
            pass

        def _serve(self, method: str) -> None:
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length) if length else b""
            if fake.unreachable:
                # Cut the connection with a reset and no answer.
                self.connection.setsockopt(
                    socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0)
                )
                self.close_connection = True
                return
            if fake.delay:
                time.sleep(fake.delay)
            headers = {k.lower(): v for k, v in self.headers.items()}
            status, body = fake.answer(method, self.path, headers, raw)
            data = json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):  # noqa: N802
            self._serve("GET")

        def do_POST(self):  # noqa: N802
            self._serve("POST")

        def do_PUT(self):  # noqa: N802
            self._serve("PUT")

        def do_DELETE(self):  # noqa: N802
            self._serve("DELETE")

    return Handler


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--env", choices=("dev", "prod"), default="dev")
    parser.add_argument("--secret", required=True)
    parser.add_argument("--delay", type=float, default=0.0)
    parser.add_argument("--unreachable", action="store_true")
    parser.add_argument("--refuse-secret", action="store_true")
    args = parser.parse_args()
    fake = CountStoreFake(args.env, args.secret, port=args.port)
    fake.delay = args.delay
    fake.unreachable = args.unreachable
    fake.refuse_secret = args.refuse_secret
    print(f"listening on {fake.port}", flush=True)
    try:
        fake._server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
