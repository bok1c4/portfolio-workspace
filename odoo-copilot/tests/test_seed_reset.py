"""The reset command's restore on a real, throwaway Postgres (R-114 as
amended by S-4; ADR-0004; C-008, C008-8 and C008-10).

The database comes from platform's scripts/test-database.sh, which
scripts/test.sh runs pytest under (C-011, rule C011-21). Without it these
tests fail; they never skip.
"""

import os
import secrets
from pathlib import Path

import psycopg
import pytest
from psycopg import errors, sql

from odoo_copilot.seed import reset


def _url(base: str, user: str, password: str, database: str) -> str:
    info = psycopg.conninfo.conninfo_to_dict(base)
    info.update(user=user, password=password, dbname=database)
    return psycopg.conninfo.make_conninfo(**info)


@pytest.fixture(scope="module")
def cluster():
    base = os.environ.get("TEST_DATABASE_URL")
    assert base, "run under platform/scripts/test-database.sh (scripts/test.sh does)"
    tag = secrets.token_hex(4)
    roles = {"odoo": f"odoo_{tag}", "reset": f"reset_{tag}"}
    passwords = {k: secrets.token_hex(16) for k in roles}
    with psycopg.connect(base, autocommit=True) as admin:
        admin.execute(
            sql.SQL("CREATE ROLE {} LOGIN PASSWORD {}").format(
                sql.Identifier(roles["odoo"]), sql.Literal(passwords["odoo"])
            )
        )
        admin.execute(
            sql.SQL("CREATE ROLE {} LOGIN CREATEDB PASSWORD {}").format(
                sql.Identifier(roles["reset"]), sql.Literal(passwords["reset"])
            )
        )
        admin.execute(
            sql.SQL("GRANT pg_signal_backend TO {}").format(sql.Identifier(roles["reset"]))
        )
        for database in reset.DATABASES:
            template = f"{database}_template"
            admin.execute(
                sql.SQL("CREATE DATABASE {} OWNER {}").format(
                    sql.Identifier(template), sql.Identifier(roles["odoo"])
                )
            )
            with psycopg.connect(
                _url(base, "postgres", _password(base), template), autocommit=True
            ) as t:
                t.execute(
                    sql.SQL("ALTER SCHEMA public OWNER TO {}").format(sql.Identifier(roles["odoo"]))
                )
            with psycopg.connect(
                _url(base, roles["odoo"], passwords["odoo"], template), autocommit=True
            ) as t:
                t.execute("CREATE TABLE res_partner (id serial PRIMARY KEY, name text)")
                t.execute("INSERT INTO res_partner (name) VALUES ('Brindlewood Café')")
            admin.execute(
                sql.SQL("ALTER DATABASE {} IS_TEMPLATE true").format(sql.Identifier(template))
            )
    return base, roles, passwords


def _password(base: str) -> str:
    return psycopg.conninfo.conninfo_to_dict(base)["password"]


def _as(cluster, who: str, database: str = "postgres") -> psycopg.Connection:
    base, roles, passwords = cluster
    return psycopg.connect(_url(base, roles[who], passwords[who], database), autocommit=True)


@pytest.mark.parametrize("database", reset.DATABASES)
def test_r114_the_reset_role_owns_the_database_and_odoo_keeps_its_tables(
    cluster, tmp_path, database
):
    _, roles, _ = cluster
    with _as(cluster, "reset") as conn:
        reset.restore(conn, database, roles["odoo"], tmp_path)
    with _as(cluster, "odoo", database) as odoo:
        owner = odoo.execute(
            "SELECT pg_get_userbyid(datdba) FROM pg_database WHERE datname = current_database()"
        ).fetchone()[0]
        assert owner == roles["reset"]
        assert (
            odoo.execute(
                "SELECT tableowner FROM pg_tables WHERE tablename = 'res_partner'"
            ).fetchone()[0]
            == roles["odoo"]
        )
        assert (
            odoo.execute(
                "SELECT pg_get_userbyid(nspowner) FROM pg_namespace WHERE nspname = 'public'"
            ).fetchone()[0]
            == roles["odoo"]
        )
        # Odoo's role works in it: it writes its tables and makes temporary ones.
        odoo.execute("INSERT INTO res_partner (name) VALUES ('Quillfern Bakery')")
        odoo.execute("CREATE TEMPORARY TABLE scratch (x int)")


@pytest.mark.parametrize(
    "statement",
    [
        "UPDATE res_partner SET name = 'x' WHERE false",
        "INSERT INTO res_partner (name) VALUES ('x')",
        "DELETE FROM res_partner WHERE false",
        "TRUNCATE res_partner",
        "ALTER TABLE res_partner ADD COLUMN forbidden int",
        "DROP TABLE res_partner",
    ],
)
def test_r114_the_reset_role_cannot_change_a_table(cluster, tmp_path, statement):
    _, roles, _ = cluster
    with _as(cluster, "reset") as conn:
        reset.restore(conn, "oc_demo", roles["odoo"], tmp_path)
    with _as(cluster, "reset", "oc_demo") as conn:
        with pytest.raises(errors.InsufficientPrivilege):
            conn.execute(statement)


def test_r060_a_restore_brings_back_the_template_and_ends_odoos_connections(cluster, tmp_path):
    _, roles, _ = cluster
    with _as(cluster, "reset") as conn:
        reset.restore(conn, "oc_demo", roles["odoo"], tmp_path)
    odoo = _as(cluster, "odoo", "oc_demo")
    odoo.execute("INSERT INTO res_partner (name) VALUES ('written by a visitor')")
    with _as(cluster, "reset") as conn:
        reset.restore(conn, "oc_demo", roles["odoo"], tmp_path)
    # FORCE ended the open connection.
    with pytest.raises(psycopg.OperationalError):
        odoo.execute("SELECT 1")
    odoo.close()
    with _as(cluster, "odoo", "oc_demo") as fresh:
        names = [r[0] for r in fresh.execute("SELECT name FROM res_partner ORDER BY id")]
    assert names == ["Brindlewood Café"]


def test_r066_a_second_reset_waits_for_none_it_is_refused(cluster, tmp_path):
    _, roles, _ = cluster
    with _as(cluster, "reset") as first, _as(cluster, "reset") as second:
        with reset.lock(first):
            with pytest.raises(reset.ResetBusy):
                reset.restore(second, "oc_demo", roles["odoo"], tmp_path)
        # Released: the next one runs.
        reset.restore(second, "oc_demo", roles["odoo"], tmp_path)


@pytest.mark.parametrize("database", ["postgres", "oc_app", "oc_demo_template", 'x"; DROP'])
def test_r114_only_the_two_project_databases_may_be_reset(tmp_path, database):
    with pytest.raises(ValueError):
        reset.copy_filestore(tmp_path, database)
    with pytest.raises(ValueError):
        reset.restore(None, database, "odoo", tmp_path)  # refused before any SQL


def test_r060_the_filestore_is_the_templates(tmp_path: Path):
    (tmp_path / "oc_demo_template" / "ab").mkdir(parents=True)
    (tmp_path / "oc_demo_template" / "ab" / "abcd").write_bytes(b"template file")
    (tmp_path / "oc_demo" / "zz").mkdir(parents=True)
    (tmp_path / "oc_demo" / "zz" / "upload").write_bytes(b"a visitor's upload")
    reset.copy_filestore(tmp_path, "oc_demo")
    files = sorted(
        p.relative_to(tmp_path / "oc_demo")
        for p in (tmp_path / "oc_demo").rglob("*")
        if p.is_file()
    )
    assert files == [Path("ab/abcd")]
    # No template filestore yet: an empty one.
    reset.copy_filestore(tmp_path, "di_demo")
    assert (tmp_path / "di_demo").is_dir() and not any((tmp_path / "di_demo").iterdir())


def _partner_names(cluster, database):
    with _as(cluster, "odoo", database) as odoo:
        return [r[0] for r in odoo.execute("SELECT name FROM res_partner ORDER BY id")]


def test_r064_c008_11_a_reset_without_a_usable_template_leaves_the_database(cluster, tmp_path):
    base, roles, _ = cluster
    with _as(cluster, "reset") as conn:
        reset.restore(conn, "di_demo", roles["odoo"], tmp_path)
    with _as(cluster, "odoo", "di_demo") as odoo:
        odoo.execute("INSERT INTO res_partner (name) VALUES ('kept')")
    before = _partner_names(cluster, "di_demo")
    with psycopg.connect(base, autocommit=True) as admin:
        admin.execute("ALTER DATABASE di_demo_template IS_TEMPLATE false")
        try:
            with _as(cluster, "reset") as conn:
                with pytest.raises(reset.TemplateUnusable, match="not marked"):
                    reset.restore(conn, "di_demo", roles["odoo"], tmp_path)
        finally:
            admin.execute("ALTER DATABASE di_demo_template IS_TEMPLATE true")
    assert _partner_names(cluster, "di_demo") == before


def test_r064_c008_11_a_template_in_use_is_refused_before_the_drop(cluster, tmp_path):
    _, roles, _ = cluster
    with _as(cluster, "reset") as conn:
        reset.restore(conn, "di_demo", roles["odoo"], tmp_path)
    before = _partner_names(cluster, "di_demo")
    with _as(cluster, "odoo", "di_demo_template"):
        with _as(cluster, "reset") as conn:
            with pytest.raises(reset.TemplateUnusable, match="open connection"):
                reset.restore(conn, "di_demo", roles["odoo"], tmp_path)
    assert _partner_names(cluster, "di_demo") == before
