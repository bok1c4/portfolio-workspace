"""The throwaway Postgres the store's tests run against.

docs/design.md, test strategy, "Store" (S-43); contract C-011, rule
C011-21. The test command runs pytest under
`platform/scripts/test-database.sh`, which starts a Postgres of the same
major version and `vector` version as the hosted databases, sets
`TEST_DATABASE_URL` (an administrator's address on the loopback address)
and `TEST_DATABASE_CONTAINER`, and removes the database when the command
ends. It holds no key of any environment.

The schema and the two roles are made with platform's own
`database-setup.sql`, as C011-4 describes them, run with the container's
psql. Without the database a test that needs it fails; it is never
skipped (C011-21).
"""

import os
import secrets
import subprocess
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import psycopg
import pytest

ROOT = Path(__file__).resolve().parent.parent
REPOSITORY = Path(os.environ.get("ASK_BORIS_REPOSITORY") or ROOT.parent)
SETUP_SQL = REPOSITORY / "platform" / "scripts" / "database-setup.sql"

SCHEMA = "ask_boris"
WRITER = "ask_boris_writer"
SERVING = "ask_boris_serving"
TABLES = (
    "index_versions",
    "index_state",
    "passages",
    "embeddings",
    "daily_numbers",
    "question_log",
)


@dataclass(frozen=True)
class Database:
    """Addresses of the throwaway database, one per role."""

    admin: str
    writer: str
    serving: str


def _as_role(address: str, role: str, password: str) -> str:
    # The administrator's address with the role's name and the password
    # made for this run. Only for this throwaway database: a consumer of a
    # real one never builds an address from parts (C011-8).
    parts = urlsplit(address)
    host = parts.hostname or "127.0.0.1"
    netloc = f"{role}:{password}@{host}" + (f":{parts.port}" if parts.port else "")
    return urlunsplit(parts._replace(netloc=netloc))


def start() -> Database:
    """Set up the schema and the two roles once, with platform's script."""
    address = os.environ.get("TEST_DATABASE_URL")
    container = os.environ.get("TEST_DATABASE_CONTAINER")
    if not address or not container:
        pytest.fail(
            "no test database: the store's tests run under "
            "platform/scripts/test-database.sh (contract C-011, rule C011-21)"
        )
    admin = urlsplit(address)
    environment = {
        "DB_SCHEMA": SCHEMA,
        "DB_WRITER": WRITER,
        "DB_SERVING": SERVING,
        "DB_WRITER_PASSWORD": secrets.token_hex(16),
        "DB_SERVING_PASSWORD": secrets.token_hex(16),
        # Set every time, so the passwords are the ones made here.
        "DB_ROTATE": "yes",
    }
    command = ["docker", "exec", "-i"]
    for name in environment:
        command += ["-e", name]
    command += [
        container,
        "psql",
        "-X",
        "-q",
        "-U",
        admin.username or "postgres",
        "-d",
        admin.path.lstrip("/") or "postgres",
        "-v",
        "ON_ERROR_STOP=1",
        "-f",
        "-",
    ]
    subprocess.run(
        command,
        input=SETUP_SQL.read_bytes(),
        env={**os.environ, **environment},
        check=True,
        capture_output=True,
    )
    return Database(
        admin=address,
        writer=_as_role(address, WRITER, environment["DB_WRITER_PASSWORD"]),
        serving=_as_role(address, SERVING, environment["DB_SERVING_PASSWORD"]),
    )


def empty(database: Database) -> None:
    """Drop every table of the schema, so that each test starts from none."""
    with psycopg.connect(database.writer, autocommit=True) as connection:
        connection.execute(f"drop table if exists {', '.join(TABLES)} cascade")
