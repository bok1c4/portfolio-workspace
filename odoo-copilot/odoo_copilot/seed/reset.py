"""The reset command's restore: steps 1 and 2 of docs/design.md, "The reset
job and the seed generator" (R-114 as amended by S-4; ADR-0004; C-008,
C008-8 and C008-10).

As the reset role, and with no SQL on Odoo's tables:

1. ``DROP DATABASE … WITH (FORCE)``, which ends Odoo's open connections to
   it; ``CREATE DATABASE … TEMPLATE <database>_template``, so the reset role
   owns the database while every table inside stays Odoo's role's; and
   ``GRANT CONNECT, CREATE, TEMPORARY`` on it to Odoo's role.
2. The template's filestore is copied over the database's.

While it runs, the command holds a Postgres advisory lock, so two resets
never overlap (C008-10). The restored database's marker reads
``resetting`` from the template (ADR-0005), so the backend treats it as not
usable until the reset's last step.

Steps 3 and 4 (the generator's business through JSON-2 as the seed user,
then a new marker), the hourly guard that reads the marker, and the
``reset --database …|--all`` entry point come with T-03's next part. They
need a seed user's key on a real Odoo 20.0.
"""

from __future__ import annotations

import shutil
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import psycopg
from psycopg import sql

# The only databases a reset may touch: C-008, C008-0's `args`.
DATABASES = ("oc_demo", "di_demo")
# One advisory lock for every reset, in the `postgres` database.
LOCK_KEY = 0x0C_0003


class ResetBusy(RuntimeError):
    """Another reset holds the lock."""


class TemplateUnusable(RuntimeError):
    """The template is missing, not marked as a template, or in use. Nothing
    was dropped."""


def _checked(database: str) -> str:
    if database not in DATABASES:
        raise ValueError(f"not a database the reset may touch: {database!r}")
    return database


@contextmanager
def lock(conn: psycopg.Connection) -> Iterator[None]:
    """Hold the reset lock for the length of the block, or raise ResetBusy."""
    taken = conn.execute("SELECT pg_try_advisory_lock(%s)", (LOCK_KEY,)).fetchone()[0]
    if not taken:
        raise ResetBusy("another reset is running")
    try:
        yield
    finally:
        conn.execute("SELECT pg_advisory_unlock(%s)", (LOCK_KEY,))


def check_template(conn: psycopg.Connection, database: str) -> None:
    """Refuse before anything is dropped if the copy could not succeed."""
    template = f"{_checked(database)}_template"
    row = conn.execute(
        "SELECT datistemplate FROM pg_database WHERE datname = %s", (template,)
    ).fetchone()
    if row is None:
        raise TemplateUnusable(f"{template} does not exist")
    if not row[0]:
        raise TemplateUnusable(f"{template} is not marked as a template")
    in_use = conn.execute(
        "SELECT count(*) FROM pg_stat_activity WHERE datname = %s", (template,)
    ).fetchone()[0]
    if in_use:
        raise TemplateUnusable(f"{template} has {in_use} open connection(s)")


def recreate(conn: psycopg.Connection, database: str, odoo_role: str) -> None:
    """Step 1. ``conn`` is the reset role's, in autocommit, to ``postgres``.

    The template is checked first, so a reset that could not copy it leaves
    the database as it was rather than gone (C008-11).
    """
    check_template(conn, database)
    name = sql.Identifier(_checked(database))
    template = sql.Identifier(f"{database}_template")
    conn.execute(sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(name))
    conn.execute(sql.SQL("CREATE DATABASE {} TEMPLATE {}").format(name, template))
    conn.execute(
        sql.SQL("GRANT CONNECT, CREATE, TEMPORARY ON DATABASE {} TO {}").format(
            name, sql.Identifier(odoo_role)
        )
    )


def copy_filestore(filestore: Path, database: str) -> None:
    """Step 2. ``filestore`` is Odoo's ``<data_dir>/filestore``."""
    target = filestore / _checked(database)
    source = filestore / f"{database}_template"
    if target.exists():
        shutil.rmtree(target)
    if source.exists():
        shutil.copytree(source, target)
    else:
        target.mkdir(parents=True)


def restore(conn: psycopg.Connection, database: str, odoo_role: str, filestore: Path) -> None:
    """Steps 1 and 2 under the reset lock."""
    _checked(database)
    with lock(conn):
        recreate(conn, database, odoo_role)
        copy_filestore(filestore, database)
