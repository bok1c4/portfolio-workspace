"""The reset command: ``python -m odoo_copilot.seed reset --database
oc_demo|di_demo`` or ``reset --all`` (C-008, C008-0 and C008-10; docs/design.md,
"The reset job and the seed generator").

For each database, under one Postgres advisory lock held for the whole run:

0. The hourly guard: if the marker already shows a reset finished in this
   UTC hour, the database is skipped (R-066). The reset goes ahead only when
   the marker is missing or empty, or Odoo does not serve the database; if
   Odoo refuses the seed key or cannot be reached, the run stops before
   anything is dropped.
1. and 2. ``reset.restore``: drop, create from the template, grant, copy
   the filestore. The marker now reads ``resetting``. The command then
   waits until Odoo serves the new database.
3. The generator's business (``oc_demo``) or ``doc-intake``'s file
   (``di_demo``), written through JSON-2 as the seed user.
4. A new marker value.

A failure stops the run with a non-zero exit, and the database stays as
the failed run left it, its marker ``resetting``, so the backend treats it
as not usable until the next reset succeeds (C008-11; ADR-0005).

Settings, all from the environment:

- ``RESET_DB_HOST``, ``RESET_DB_PORT`` (default 5432), ``RESET_DB_USER``,
  ``RESET_DB_PASSWORD``: the reset role's connection (C008-8, C008-14).
- ``ODOO_DB_ROLE``: Odoo's role in Postgres, granted on each new database.
- ``ODOO_FILESTORE_DIR``: Odoo's ``<data_dir>/filestore``.
- ``ODOO_URL`` and ``ODOO_API_KEY_SEED``: Odoo's address and the seed user's
  key, the same user in both templates (C008-14).
- ``INTAKE_FILE``: ``doc-intake``'s data file, optional (C008-9a).

No setting names a model (R-113); no key is printed (R-115).
"""

from __future__ import annotations

import argparse
import sys
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

import psycopg

from .. import marker
from ..config import ConfigError, _origin
from ..odoo import OdooClient, OdooError
from . import intake, plan, reset, write


@dataclass(frozen=True)
class Settings:
    db_host: str
    db_port: int
    db_user: str
    db_password: str = field(repr=False)
    odoo_role: str = "odoo"
    filestore: Path = Path("/var/lib/odoo/filestore")
    odoo_url: str = field(default="", repr=False)
    seed_key: str = field(default="", repr=False)
    intake_file: Path | None = None


def settings(environ: Mapping[str, str]) -> Settings:
    def need(name: str) -> str:
        value = (environ.get(name) or "").strip()
        if not value:
            raise ConfigError(f"{name} is not set")
        return value

    port = (environ.get("RESET_DB_PORT") or "5432").strip()
    if not port.isdigit():
        raise ConfigError("RESET_DB_PORT must be a number")
    intake_file = (environ.get("INTAKE_FILE") or "").strip()
    return Settings(
        db_host=need("RESET_DB_HOST"),
        db_port=int(port),
        db_user=need("RESET_DB_USER"),
        db_password=need("RESET_DB_PASSWORD"),
        odoo_role=need("ODOO_DB_ROLE"),
        filestore=Path(need("ODOO_FILESTORE_DIR")),
        odoo_url=_origin(need("ODOO_URL")),
        seed_key=need("ODOO_API_KEY_SEED"),
        intake_file=Path(intake_file) if intake_file else None,
    )


def _client(s: Settings, database: str) -> OdooClient:
    from ..config import OdooConnection

    return OdooClient(OdooConnection(url=s.odoo_url, database=database, api_key=s.seed_key))


class GuardRefused(RuntimeError):
    """The marker could not be read for a reason that says nothing about the
    database: a wrong or expired seed key, missing rights, or Odoo down. The
    reset stops before anything is dropped."""

    def __init__(self, code: str, database: str = "") -> None:
        super().__init__(code)
        self.code = code
        self.database = database


# The answers that mean "this database has no usable marker": Odoo does not
# serve the database (yet), or the marker is empty after a failed reset.
_NO_USABLE_MARKER = frozenset({"not_found", "invalid_response"})


def _guard_hit(client: OdooClient, now: datetime, database: str = "") -> bool:
    try:
        return marker.reset_this_hour(marker.read(client), now)
    except OdooError as error:
        if error.code in _NO_USABLE_MARKER:
            return False
        raise GuardRefused(error.code, database) from None


def wait_until_served(
    client: OdooClient,
    *,
    timeout: float = 120.0,
    pause: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
) -> None:
    """Wait until Odoo serves the restored database.

    Odoo keeps a registry per database. After the drop and the copy, its
    first answers for that name can be 404 until it notices the new
    database; it was seen on Odoo 20.0 on 2026-12-09. A cheap read is tried
    until it succeeds.
    """
    deadline = clock() + timeout
    while True:
        try:
            client.call("res.partner", "search_count", domain=[["id", "=", 0]])
            return
        except OdooError as error:
            if error.code not in ("not_found", "odoo_unreachable", "invalid_response"):
                raise
            if clock() >= deadline:
                raise
        pause(2.0)


def reset_one(
    conn: psycopg.Connection,
    s: Settings,
    database: str,
    *,
    now: Callable[[], datetime] = lambda: datetime.now(UTC),
    say: Callable[[str], None] = print,
) -> bool:
    """Reset one database; False when the hourly guard skipped it. The caller
    holds the lock."""
    client = _client(s, database)
    if _guard_hit(client, now(), database):
        say(f"{database}: already reset this hour, skipped")
        return False
    say(f"{database}: restoring from its template")
    reset.recreate(conn, database, s.odoo_role)
    reset.copy_filestore(s.filestore, database)
    wait_until_served(client)
    if database == "oc_demo":
        day = now().astimezone(UTC).date()
        say(f"{database}: writing the business for {day.isoformat()}")
        write.business(client, plan.generate(day))
    elif s.intake_file is not None:
        data = intake.load(s.intake_file)
        if data is not None:
            say(f"{database}: writing doc-intake's file")
            write.intake(client, data)
    marker.write(client, marker.new_value(now()))
    say(f"{database}: done")
    return True


def main(argv: list[str] | None = None, environ: Mapping[str, str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m odoo_copilot.seed")
    sub = parser.add_subparsers(dest="command", required=True)
    command = sub.add_parser("reset", help="restore and seed the demo databases")
    which = command.add_mutually_exclusive_group(required=True)
    which.add_argument("--database", choices=reset.DATABASES)
    which.add_argument("--all", action="store_true")
    args = parser.parse_args(argv)

    import os

    try:
        s = settings(os.environ if environ is None else environ)
    except ConfigError as error:
        print(f"reset: {error}", file=sys.stderr)
        return 2
    databases = reset.DATABASES if args.all else (args.database,)
    try:
        with (
            psycopg.connect(
                host=s.db_host,
                port=s.db_port,
                user=s.db_user,
                password=s.db_password,
                dbname="postgres",
                autocommit=True,
            ) as conn,
            reset.lock(conn),
        ):
            for database in databases:
                reset_one(conn, s, database)
    except reset.ResetBusy:
        print("reset: another reset is running", file=sys.stderr)
        return 3
    except GuardRefused as error:
        # With --all, an earlier database may already have been reset; the
        # message is about this one only.
        print(
            f"reset: {error.database}: the marker could not be read "
            f"(Odoo answered {error.code}); {error.database} was not dropped",
            file=sys.stderr,
        )
        return 1
    except reset.TemplateUnusable as error:
        print(f"reset: {error}; nothing was dropped", file=sys.stderr)
        return 1
    except OdooError as error:
        print(f"reset: Odoo answered {error.code}", file=sys.stderr)
        return 1
    except write.SeedError as error:
        print(f"reset: {error}", file=sys.stderr)
        return 1
    except psycopg.Error as error:
        print(f"reset: database error {type(error).__name__}", file=sys.stderr)
        return 1
    return 0
