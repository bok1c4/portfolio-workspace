"""The structure and docs indexes in ``oc_app``, with pgvector (R-030, R-034,
R-126, R-129, R-142; docs/design.md, "Data": ``index_entry``).

A build makes a new version of the index. It is served only once it is
whole, so a refused, capped or failed build leaves the previous version in
service (R-129):

- **Hash-skip (R-126).** A text whose hash any earlier version already holds
  takes that vector; only new texts are embedded. A repeat build of the same
  texts embeds nothing and uses no units.
- **The maximum (R-126, R-142).** The units of the new texts are estimated
  before anything is embedded; above the maximum the build is refused. While
  embedding, the units spent are added up, and the build stops before a
  batch would pass the maximum.
- **The version (R-034).** Each version records the Odoo version and the
  documentation's commit it was built from; ``ready`` is false when the
  served version's Odoo version differs from the connected Odoo's.

- **One build at a time.** A build holds a Postgres advisory lock, and a
  finished build removes only the entries of versions older than itself.
- **The embedding stamp.** Each version records which embedding made its
  vectors (the library's model and the dimensions); a vector is reused only
  from versions with the same stamp, so two models never mix in one index.
- **Vectors paid for are kept.** A capped or failed build keeps what it
  embedded, under its own version, so the next build's hash-skip reuses it.
  They are removed when a later build is whole.
- **Refusals pass through.** The library's own refusals (``LimitReached``,
  ``NoCapacity``) are raised again after the version is marked failed, so an
  eval run can end "did not finish" (C-005, C005-13, C005-14). Any other
  error marks the version failed and is returned as its kind only, never its
  text.

Units are estimated as platform's library settles an embedding: the texts'
compact JSON in characters, divided by 4 and rounded up, at the embedding model's 1,075
units per million tokens (``platform/config/models.yaml``).
"""

from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

import psycopg
from portfolio_platform import models as platform_models

from .sources import Entry

DIMENSIONS = 1024  # bge-m3
UNITS_PER_MILLION_TOKENS = 1075  # bge-m3 on Workers AI, platform/config/models.yaml

# R-126: one and a half times the estimate of 450, rounded up to the next 50.
PRODUCTION_MAX_UNITS = 700
# R-142: the eval preparation's stated maximum.
EVAL_MAX_UNITS = 450

BATCH = 50

# The advisory lock a build holds (an arbitrary constant of this project).
LOCK_KEY = 7_204_041

# What made the vectors: the library's one embedding model, and dimensions.
EMBEDDING = f"{platform_models.EMBEDDING_MODEL}/{DIMENSIONS}"

Embed = Callable[[Sequence[str]], Sequence[Sequence[float]]]

SCHEMA = f"""
CREATE TABLE IF NOT EXISTS index_version (
    id bigserial PRIMARY KEY,
    odoo_version text NOT NULL,
    docs_commit text NOT NULL,
    embedding text NOT NULL,
    state text NOT NULL CHECK (state IN ('building', 'built', 'capped', 'failed')),
    units double precision NOT NULL DEFAULT 0,
    started_at timestamptz NOT NULL DEFAULT now(),
    finished_at timestamptz
);
CREATE TABLE IF NOT EXISTS index_entry (
    version_id bigint NOT NULL REFERENCES index_version (id) ON DELETE CASCADE,
    kind text NOT NULL CHECK (kind IN ('model', 'field', 'page')),
    reference text NOT NULL,
    title text NOT NULL,
    text_hash text NOT NULL,
    text text NOT NULL,
    embedding vector({DIMENSIONS}) NOT NULL
);
CREATE INDEX IF NOT EXISTS index_entry_version_kind ON index_entry (version_id, kind);
CREATE INDEX IF NOT EXISTS index_entry_hash ON index_entry (text_hash);
"""


@dataclass(frozen=True)
class Version:
    id: int
    odoo_version: str
    docs_commit: str


class IndexBusy(RuntimeError):
    """Another build holds the lock."""


@dataclass(frozen=True)
class BuildResult:
    """``state`` is ``built``, ``refused`` (over the maximum before it
    started), ``capped`` (stopped at the maximum) or ``failed``; for a
    failed build, ``reason`` is the error's kind, never its text."""

    state: str
    version_id: int | None
    units: float
    embedded: int
    reused: int
    reason: str | None = None


@dataclass(frozen=True)
class Hit:
    kind: str
    reference: str
    title: str
    text: str
    distance: float


def migrate(conn: psycopg.Connection) -> None:
    """Create the index's tables. The ``vector`` extension is made by the
    setup that creates ``oc_app`` (C-008), not here."""
    conn.execute(SCHEMA)


def text_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def estimate_units(texts: Sequence[str]) -> float:
    if not texts:
        return 0.0
    characters = len(json.dumps(list(texts), separators=(",", ":"), ensure_ascii=False))
    return math.ceil(characters / 4) * UNITS_PER_MILLION_TOKENS / 1_000_000


def _literal(vector: Sequence[float]) -> str:
    if len(vector) != DIMENSIONS:
        raise ValueError(f"an embedding has {len(vector)} dimensions, not {DIMENSIONS}")
    return "[" + ",".join(repr(float(x)) for x in vector) + "]"


def platform_embed(texts: Sequence[str]) -> list[tuple[float, ...]]:
    """Embed through platform's library (C-009): its one embedding model, no visitor."""
    from portfolio_platform import models

    return list(models.embed(list(texts)).vectors)


def active(conn: psycopg.Connection) -> Version | None:
    """The version in service: the newest whole build."""
    row = conn.execute(
        "SELECT id, odoo_version, docs_commit FROM index_version"
        " WHERE state = 'built' ORDER BY id DESC LIMIT 1"
    ).fetchone()
    return Version(*row) if row else None


def ready(conn: psycopg.Connection, odoo_version: str) -> bool:
    """R-034: an index is served only for the connected Odoo's version."""
    version = active(conn)
    return version is not None and version.odoo_version == odoo_version


def _known(conn: psycopg.Connection, hashes: set[str], embedding: str) -> dict[str, str]:
    if not hashes:
        return {}
    rows = conn.execute(
        "SELECT DISTINCT ON (e.text_hash) e.text_hash, e.embedding::text"
        " FROM index_entry e JOIN index_version v ON v.id = e.version_id"
        " WHERE e.text_hash = ANY(%s) AND v.embedding = %s"
        " ORDER BY e.text_hash, e.version_id DESC",
        [sorted(hashes), embedding],
    ).fetchall()
    return dict(rows)


def _insert(conn: psycopg.Connection, version_id: int, rows: list[tuple[Any, ...]]) -> None:
    if not rows:
        return
    with conn.cursor() as cur:
        cur.executemany(
            "INSERT INTO index_entry"
            " (version_id, kind, reference, title, text_hash, text, embedding)"
            " VALUES (%s, %s, %s, %s, %s, %s, %s::vector)",
            [(version_id, *row) for row in rows],
        )


def _finish(conn: psycopg.Connection, version_id: int, state: str, units: float) -> None:
    conn.execute(
        "UPDATE index_version SET state = %s, units = %s, finished_at = now() WHERE id = %s",
        [state, units, version_id],
    )


def _retire(conn: psycopg.Connection, version_id: int) -> None:
    """Remove the entries of versions older than ``version_id``, which is
    whole. A newer version, built meanwhile, is never touched."""
    conn.execute("DELETE FROM index_entry WHERE version_id < %s", [version_id])


def _rows(entries, hashes, vectors, only=None):
    return [
        (e.kind, e.reference, e.title, h, e.text, vectors[h])
        for e, h in zip(entries, hashes, strict=True)
        if h in vectors and (only is None or h in only)
    ]


def build(
    conn: psycopg.Connection,
    entries: Sequence[Entry],
    *,
    odoo_version: str,
    docs_commit: str,
    embed: Embed = platform_embed,
    embedding: str = EMBEDDING,
    max_units: float = PRODUCTION_MAX_UNITS,
    batch: int = BATCH,
    spent: Callable[[Sequence[str]], float] = estimate_units,
) -> BuildResult:
    """Build a new version of the index from ``entries``.

    The connection must be in autocommit, so each step is kept even if a
    later one fails, and the lock is the session's. So it must be a direct
    connection to Postgres, never one through a transaction pooler, where
    the lock could be taken and released on different server sessions. ``spent`` gives the units
    a batch used; by default the estimate the library settles with.
    """
    if not conn.autocommit:
        raise ValueError("index.build needs a connection in autocommit")
    if not conn.execute("SELECT pg_try_advisory_lock(%s)", [LOCK_KEY]).fetchone()[0]:
        raise IndexBusy("another index build is running")
    try:
        return _build(
            conn, entries, odoo_version, docs_commit, embed, embedding, max_units, batch, spent
        )
    finally:
        conn.execute("SELECT pg_advisory_unlock(%s)", [LOCK_KEY])


def _build(conn, entries, odoo_version, docs_commit, embed, embedding, max_units, batch, spent):
    hashes = [text_hash(e.text) for e in entries]
    known = _known(conn, set(hashes), embedding)
    new: dict[str, str] = {}
    for entry, h in zip(entries, hashes, strict=True):
        if h not in known:
            new.setdefault(h, entry.text)
    if estimate_units(list(new.values())) > max_units:
        return BuildResult("refused", None, 0.0, 0, 0)

    version_id = conn.execute(
        "INSERT INTO index_version (odoo_version, docs_commit, embedding, state)"
        " VALUES (%s, %s, %s, 'building') RETURNING id",
        [odoo_version, docs_commit, embedding],
    ).fetchone()[0]
    vectors = dict(known)
    paid: set[str] = set()
    used = 0.0
    pending = list(new.items())

    def keep_paid(state: str) -> None:
        # The vectors this build paid for stay, under its own version, for
        # the next build's hash-skip.
        _insert(conn, version_id, _rows(entries, hashes, vectors, only=paid))
        _finish(conn, version_id, state, used)

    try:
        for start in range(0, len(pending), batch):
            chunk = pending[start : start + batch]
            texts = [t for _, t in chunk]
            if used + estimate_units(texts) > max_units:
                keep_paid("capped")
                return BuildResult("capped", version_id, used, len(paid), 0)
            answer = list(embed(texts))
            if len(answer) != len(texts):
                raise ValueError("the embedding answer has the wrong number of vectors")
            used += spent(texts)
            for (h, _), vector in zip(chunk, answer, strict=True):
                vectors[h] = _literal(vector)
                paid.add(h)
        _insert(conn, version_id, _rows(entries, hashes, vectors))
    except (platform_models.LimitReached, platform_models.NoCapacity):
        _mark_failed(conn, version_id, used, keep_paid)
        raise
    except Exception as error:  # noqa: BLE001 - reported by kind, below
        _mark_failed(conn, version_id, used, keep_paid)
        return BuildResult("failed", version_id, used, len(paid), 0, type(error).__name__)
    _finish(conn, version_id, "built", used)
    _retire(conn, version_id)
    reused = sum(1 for h in hashes if h in known)
    return BuildResult("built", version_id, used, len(new), reused)


def _mark_failed(conn, version_id, used, keep_paid) -> None:
    try:
        keep_paid("failed")
    except psycopg.Error:
        # The database itself failed; the version stays "building", which
        # is never served.
        pass


def search(
    conn: psycopg.Connection,
    vector: Sequence[float],
    *,
    kinds: Sequence[str],
    limit: int,
) -> list[Hit]:
    """The entries of the served index nearest ``vector`` by cosine
    distance, among ``kinds``."""
    version = active(conn)
    if version is None:
        return []
    rows = conn.execute(
        "SELECT kind, reference, title, text, embedding <=> %s::vector AS distance"
        " FROM index_entry WHERE version_id = %s AND kind = ANY(%s)"
        " ORDER BY distance LIMIT %s",
        [_literal(vector), version.id, list(kinds), limit],
    ).fetchall()
    return [Hit(*row) for row in rows]
