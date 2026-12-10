"""The index in ``oc_app``: hash-skip, the maximum, the version stamp, and
serving the previous index (R-030, R-034, R-126, R-129, R-142). Runs on
platform's throwaway Postgres with pgvector (scripts/test.sh)."""

import hashlib
import math
import os
import secrets

import psycopg
import pytest
from psycopg import sql

from odoo_copilot.retrieval import index
from odoo_copilot.retrieval.sources import Entry


def _vector(text: str) -> list[float]:
    """A fake embedding: words hashed into 1,024 buckets, then normalised, so
    texts sharing words are near each other."""
    v = [0.0] * index.DIMENSIONS
    for word in text.lower().split():
        v[int(hashlib.sha256(word.encode()).hexdigest(), 16) % index.DIMENSIONS] += 1.0
    norm = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / norm for x in v]


class Embedder:
    def __init__(self, fail_after: int | None = None):
        self.texts: list[str] = []
        self.fail_after = fail_after

    def __call__(self, texts):
        if self.fail_after is not None and len(self.texts) >= self.fail_after:
            raise RuntimeError("the gateway failed")
        self.texts.extend(texts)
        return [_vector(t) for t in texts]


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
            c.execute("CREATE EXTENSION IF NOT EXISTS vector")
            index.migrate(c)
            yield c
    finally:
        with psycopg.connect(base, autocommit=True) as admin:
            admin.execute(
                sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(sql.Identifier(name))
            )


ENTRIES = [
    Entry("field", "sale.order.partner_id", "Customer", "sale.order.partner_id: Customer"),
    Entry("field", "sale.order.date_order", "Order Date", "sale.order.date_order: Order Date"),
    Entry("model", "res.partner", "Contact", "res.partner: Contact, a person or company"),
    Entry(
        "page",
        "https://www.odoo.com/documentation/20.0/q.html",
        "Create a quotation",
        "Open the Sales app and click New to create a quotation",
    ),
]


def _build(conn, entries=ENTRIES, embed=None, max_units=index.PRODUCTION_MAX_UNITS, odoo="20.0"):
    return index.build(
        conn,
        entries,
        odoo_version=odoo,
        docs_commit="a" * 40,
        embed=embed or Embedder(),
        max_units=max_units,
    )


def test_r126_the_maximum_is_the_specs():
    assert index.PRODUCTION_MAX_UNITS == 700


def test_r142_the_eval_preparation_maximum_is_450():
    assert index.EVAL_MAX_UNITS == 450


def test_r126_units_are_estimated_as_platforms_library_settles_them():
    # Compact JSON of the texts, in characters, divided by 4 and rounded up;
    # 1,075 units per million tokens for bge-m3 (platform/config/models.yaml).
    texts = ["x" * 400]
    tokens = math.ceil(len('["' + "x" * 400 + '"]') / 4)
    assert index.estimate_units(texts) == pytest.approx(tokens * 1075 / 1_000_000)


def test_r126_a_rebuild_of_the_same_texts_embeds_nothing(conn):
    first = _build(conn)
    assert first.state == "built" and first.embedded == len(ENTRIES)
    again = Embedder()
    second = _build(conn, embed=again)
    assert second.state == "built"
    assert again.texts == [] and second.embedded == 0 and second.units == 0
    assert second.reused == len(ENTRIES)
    assert index.active(conn).id == second.version_id


def test_r126_only_changed_texts_are_embedded(conn):
    _build(conn)
    changed = [*ENTRIES[:-1], Entry("page", ENTRIES[-1].reference, "Quotations", "A new text")]
    embed = Embedder()
    result = _build(conn, changed, embed=embed)
    assert embed.texts == ["A new text"] and result.reused == len(ENTRIES) - 1


def test_r126_a_build_over_the_maximum_refuses_and_the_previous_index_stays(conn):
    built = _build(conn)
    bigger = [*ENTRIES, Entry("page", "https://x/big.html", "Big", "word " * 50_000)]
    embed = Embedder()
    result = _build(conn, bigger, embed=embed, max_units=1)
    assert result.state == "refused" and embed.texts == []
    assert index.active(conn).id == built.version_id


def test_r126_a_build_stops_when_it_reaches_the_maximum(conn):
    built = _build(conn)
    many = [
        Entry("page", f"https://x/{i}.html", "P", f"page {i} " + "word " * 300) for i in range(8)
    ]
    need = index.estimate_units([e.text for e in many])
    embed = Embedder()
    # Allowed to start (the check is on the estimate), then cut short as the
    # batches use more than the maximum allows.
    result = index.build(
        conn,
        many,
        odoo_version="20.0",
        docs_commit="a" * 40,
        embed=embed,
        max_units=need,
        batch=3,
        spent=lambda texts: index.estimate_units(texts) * 2,
    )
    assert result.state == "capped"
    assert 0 < len(embed.texts) < len(many)
    assert index.active(conn).id == built.version_id


def test_r129_a_failed_build_serves_the_previous_index(conn):
    built = _build(conn)
    others = [Entry("page", f"https://x/{i}.html", "P", f"other text {i}") for i in range(6)]
    result = index.build(
        conn,
        others,
        odoo_version="20.0",
        docs_commit="a" * 40,
        embed=Embedder(fail_after=2),
        max_units=index.PRODUCTION_MAX_UNITS,
        batch=2,
    )
    assert result.state == "failed"
    assert index.active(conn).id == built.version_id
    assert index.ready(conn, "20.0") is True
    hits = index.search(conn, _vector("create a quotation"), kinds=("page",), limit=1)
    assert hits[0].reference == "https://www.odoo.com/documentation/20.0/q.html"


def test_r034_an_index_for_another_odoo_version_is_not_ready(conn):
    assert index.ready(conn, "20.0") is False  # no index yet
    _build(conn, odoo="19.0")
    assert index.ready(conn, "20.0") is False
    _build(conn, odoo="20.0")
    assert index.ready(conn, "20.0") is True


def test_r034_the_index_records_its_odoo_version_and_documentation_commit(conn):
    _build(conn)
    version = index.active(conn)
    assert version.odoo_version == "20.0" and version.docs_commit == "a" * 40


def test_r129_an_older_build_finishing_late_leaves_the_newer_index_whole(conn):
    # Build A (older id) finishing after build B must not remove B's entries.
    older = _build(conn)
    changed = [*ENTRIES[:-1], Entry("page", ENTRIES[-1].reference, "Q", "Another text")]
    newer = _build(conn, changed)
    index._retire(conn, older.version_id)  # what A does when it finishes
    assert index.active(conn).id == newer.version_id
    count = conn.execute(
        "SELECT count(*) FROM index_entry WHERE version_id = %s", [newer.version_id]
    ).fetchone()[0]
    assert count == len(changed)


def test_r126_two_builds_cannot_run_at_once(conn):
    base = psycopg.conninfo.conninfo_to_dict(os.environ["TEST_DATABASE_URL"])
    base["dbname"] = conn.info.dbname
    with psycopg.connect(psycopg.conninfo.make_conninfo(**base), autocommit=True) as holder:
        holder.execute("SELECT pg_advisory_lock(%s)", [index.LOCK_KEY])
        with pytest.raises(index.IndexBusy):
            _build(conn)
    assert _build(conn).state == "built"  # the lock is free again


def test_r126_a_build_needs_an_autocommit_connection(conn):
    conn.autocommit = False
    try:
        with pytest.raises(ValueError, match="autocommit"):
            _build(conn)
    finally:
        conn.rollback()
        conn.autocommit = True


def test_r126_vectors_are_reused_only_from_the_same_embedding(conn):
    _build(conn)
    embed = Embedder()
    result = index.build(
        conn,
        ENTRIES,
        odoo_version="20.0",
        docs_commit="a" * 40,
        embed=embed,
        embedding="another-model/1024",
    )
    assert result.state == "built" and len(embed.texts) == len(ENTRIES)


def test_r126_a_capped_build_keeps_what_it_paid_for(conn):
    many = [
        Entry("page", f"https://x/{i}.html", "P", f"page {i} " + "word " * 300) for i in range(8)
    ]
    need = index.estimate_units([e.text for e in many])
    first = Embedder()
    capped = index.build(
        conn,
        many,
        odoo_version="20.0",
        docs_commit="a" * 40,
        embed=first,
        max_units=need,
        batch=3,
        spent=lambda texts: index.estimate_units(texts) * 2,
    )
    assert capped.state == "capped"
    second = Embedder()
    built = _build(conn, many, embed=second)
    assert built.state == "built"
    assert len(second.texts) == len(many) - len(first.texts)


def test_r142_a_refusal_of_the_library_passes_through_and_the_previous_index_stays(conn):
    from portfolio_platform import models

    built = _build(conn)

    def refuse(texts):
        raise models.LimitReached("spent", limit="daily")

    others = [Entry("page", "https://x/n.html", "N", "new text")]
    with pytest.raises(models.LimitReached):
        _build(conn, others, embed=refuse)
    assert index.active(conn).id == built.version_id
    state = conn.execute("SELECT state FROM index_version ORDER BY id DESC LIMIT 1").fetchone()
    assert state == ("failed",)


def test_r129_another_error_is_reported_by_its_kind_only(conn):
    def broken(texts):
        raise KeyError("secret detail")

    result = _build(conn, embed=broken)
    assert result.state == "failed" and result.reason == "KeyError"


def test_r030_search_returns_the_nearest_fields_of_the_active_index(conn):
    _build(conn)
    hits = index.search(conn, _vector("customer"), kinds=("field", "model"), limit=2)
    assert hits[0].reference == "sale.order.partner_id"
    assert {h.kind for h in hits} <= {"field", "model"}
    assert len(hits) == 2


def test_r030_an_empty_index_returns_nothing(conn):
    assert index.search(conn, _vector("customer"), kinds=("field",), limit=5) == []
