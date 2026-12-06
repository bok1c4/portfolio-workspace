"""Creates one project's schema and two roles in one database.

Platform SPEC R-057, R-058, R-059; contract C-011; design-databases.md,
"Setting up a database", task T-27. Run through database-setup.sh, by the
owner, on the owner's machine:

    sh platform/scripts/database-setup.sh <environment> <project> [--rotate]

    <environment>  development | production | test
    <project>      the project's folder name, for example ask-boris
    --rotate       set new passwords for roles that already exist

The administrator's address is read from the variable DATABASE_ADMIN_URL,
or asked for without echo when that is unset. It is never printed, never
written anywhere, and never placed on a command line: psql gets it through
PG* variables in its environment.

What it does: runs database-setup.sql, then, when it created the roles or
rotated their passwords, appends the two addresses to the secrets file as

    <PROJECT>_DATABASE_URL_<ENV> (<environment>)=<serving role, pooled address>
    <PROJECT>_DATABASE_WRITER_URL_<ENV> (<environment>)=<writer role, direct address>

<ENV> is DEV, PROD or TEST: the name the value has as a GitHub secret
(owner, 2026-12-06: a secret's name says which environment it is for).

The secrets file is platform/keys/LOCAL-SECRETS.txt, which Git ignores
(LOCAL_SECRETS_FILE names another place, for the tests). It is created
readable by the owner only. The owner pastes the values where they are
used and then destroys the file with `shred -u`.

When both roles exist already and --rotate is not given, nothing is
changed and nothing is written: their passwords cannot be read back.

psql 15 or newer is used when it is on the PATH; otherwise the psql of the
pinned image of test-database.sh, through Docker, with the host's network.

Exit status: 0 done; 2 wrong arguments; 3 it could not run or psql failed.
Standard library only.
"""

from __future__ import annotations

import getpass
import os
import re
import secrets
import shutil
import string
import subprocess
import sys
from pathlib import Path
from typing import NoReturn
from urllib.parse import parse_qs, quote, unquote, urlsplit

HERE = Path(__file__).resolve().parent
SQL = HERE / "database-setup.sql"
ENVIRONMENTS = ("development", "production", "test")
# The end of a secret's name in GitHub, by environment (design-databases.md).
SUFFIX = {"development": "DEV", "production": "PROD", "test": "TEST"}
# The project names C-001 allows: lower case, digits and hyphens.
PROJECT = re.compile(r"^[a-z][a-z0-9]*(-[a-z0-9]+)*$")
ALPHABET = string.ascii_letters + string.digits


def fail(message: str, status: int = 3) -> NoReturn:
    print(f"database-setup: {message}", file=sys.stderr)
    raise SystemExit(status)


def names(project: str) -> tuple[str, str, str]:
    """The schema and the two role names of a project (C011-4)."""
    schema = project.replace("-", "_")
    return schema, f"{schema}_writer", f"{schema}_serving"


def pooled_host(host: str) -> str:
    """Neon's pooled host name for a direct one; any other host unchanged.

    Neon writes the pooled address by adding `-pooler` to the first label
    of the host name (its documentation, read 2026-12-06).
    """
    if not host.endswith(".neon.tech"):
        return host
    first, _, rest = host.partition(".")
    if first.endswith("-pooler"):
        return host
    return f"{first}-pooler.{rest}"


def direct_host(host: str) -> str:
    if not host.endswith(".neon.tech"):
        return host
    first, _, rest = host.partition(".")
    return f"{first.removesuffix('-pooler')}.{rest}"


def parse_admin(url: str) -> dict[str, str]:
    """The parts of the administrator's address. Never echoes the address."""
    parts = urlsplit(url)
    if parts.scheme not in ("postgres", "postgresql"):
        fail("the administrator's address must start with postgresql://")
    if not parts.hostname or not parts.username or parts.password is None:
        fail("the administrator's address needs a user, a password and a host")
    database = parts.path.lstrip("/")
    if not database:
        fail("the administrator's address names no database")
    query = parse_qs(parts.query)
    return {
        "host": direct_host(parts.hostname),
        "port": str(parts.port or 5432),
        "user": unquote(parts.username),
        "password": unquote(parts.password),
        "database": unquote(database),
        "sslmode": query.get("sslmode", [""])[0],
    }


def address(role: str, password: str, host: str, admin: dict[str, str]) -> str:
    """A complete connection address for one role (C011-8, C011-9)."""
    # A hosted database is reached with TLS only; the loopback address of
    # the throwaway database of the tests has none to offer.
    local = host in ("127.0.0.1", "localhost", "::1")
    sslmode = admin["sslmode"] or ("disable" if local else "require")
    if not local and sslmode not in ("require", "verify-ca", "verify-full"):
        sslmode = "require"
    netloc = f"{quote(role, safe='')}:{quote(password, safe='')}@{host}:{admin['port']}"
    return f"postgresql://{netloc}/{quote(admin['database'], safe='')}?sslmode={sslmode}"


def psql_command() -> list[str]:
    """psql on this machine if it knows \\getenv (15 or newer), else the image's."""
    local = shutil.which("psql")
    if local:
        out = subprocess.run([local, "--version"], capture_output=True, text=True).stdout
        found = re.search(r"\)\s*(\d+)", out)
        major = int(found.group(1)) if found else 0
        if major >= 15:
            return [local]
    if not shutil.which("docker"):
        fail("neither psql 15 or newer nor docker is on the PATH")
    image = ""
    for line in (HERE / "test-database.sh").read_text().splitlines():
        if line.startswith("IMAGE="):
            image = line.split("=", 1)[1].strip().strip('"')
    if not image:
        fail("no IMAGE line in test-database.sh")
    variables = ["PGHOST", "PGPORT", "PGUSER", "PGPASSWORD", "PGDATABASE", "PGSSLMODE",
                 "PGCONNECT_TIMEOUT", "DB_SCHEMA", "DB_WRITER", "DB_SERVING",
                 "DB_WRITER_PASSWORD", "DB_SERVING_PASSWORD", "DB_ROTATE"]
    command = ["docker", "run", "--rm", "-i", "--network", "host"]
    for name in variables:
        command += ["-e", name]  # the value comes from this process's environment
    return command + [image, "psql"]


def run_psql(admin: dict[str, str], extra: dict[str, str], *arguments: str,
             stdin: str | None = None) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ)
    env.update({
        "PGHOST": admin["host"], "PGPORT": admin["port"], "PGUSER": admin["user"],
        "PGPASSWORD": admin["password"], "PGDATABASE": admin["database"],
        "PGCONNECT_TIMEOUT": "15",
    })
    if admin["sslmode"]:
        env["PGSSLMODE"] = admin["sslmode"]
    elif admin["host"] not in ("127.0.0.1", "localhost", "::1"):
        env["PGSSLMODE"] = "require"
    env.update(extra)
    return subprocess.run(
        psql_command() + ["-X", "-v", "ON_ERROR_STOP=1", *arguments],
        input=stdin, env=env, capture_output=True, text=True,
    )


def scrub(text: str, *values: str) -> str:
    """Error text with every secret it could hold struck out."""
    for value in values:
        if value:
            text = text.replace(value, "(hidden)")
    return text


def main(argv: list[str]) -> int:
    rotate = "--rotate" in argv
    arguments = [a for a in argv if a != "--rotate"]
    if len(arguments) != 2 or any(a.startswith("-") for a in arguments):
        fail("usage: database-setup.sh <environment> <project> [--rotate]", 2)
    environment, project = arguments
    if environment not in ENVIRONMENTS:
        fail(f"the environment must be one of: {', '.join(ENVIRONMENTS)}", 2)
    if not PROJECT.match(project):
        fail("the project is its folder name: lower case letters, digits and hyphens", 2)
    schema, writer, serving = names(project)

    url = os.environ.get("DATABASE_ADMIN_URL", "")
    if not url:
        if not sys.stdin.isatty():
            fail("DATABASE_ADMIN_URL is not set, and there is no terminal to ask on")
        url = getpass.getpass("The administrator's address (not shown): ")
    admin = parse_admin(url.strip())

    writer_password = "".join(secrets.choice(ALPHABET) for _ in range(32))
    serving_password = "".join(secrets.choice(ALPHABET) for _ in range(32))
    hidden = (admin["password"], writer_password, serving_password)

    # Which of the two roles exist already? Asked first, because a password
    # can be handed out only for a role this run creates or rotates.
    found = run_psql(
        admin, {"DB_WRITER": writer, "DB_SERVING": serving}, "-At", "-f", "-",
        stdin="\\getenv writer DB_WRITER\n\\getenv serving DB_SERVING\n"
              "select count(*) from pg_roles where rolname in (:'writer', :'serving');\n",
    )
    if found.returncode != 0:
        fail("could not reach the database: " + scrub(found.stderr.strip(), *hidden))
    existing = int(found.stdout.strip() or "0")
    if existing == 1:
        fail(f"only one of the roles {writer} and {serving} exists: "
             "run again with --rotate to bring both to a known state")
    # With both roles present and no --rotate the statements still run:
    # they bring rights back to what C-011 says and change nothing when
    # all is as it should be. No password is handed out then.
    writes = not (existing == 2 and not rotate)

    done = run_psql(admin, {
        "DB_SCHEMA": schema, "DB_WRITER": writer, "DB_SERVING": serving,
        "DB_WRITER_PASSWORD": writer_password, "DB_SERVING_PASSWORD": serving_password,
        "DB_ROTATE": "yes" if rotate else "no",
    }, "-q", "-f", "-", stdin=SQL.read_text())
    if done.returncode != 0:
        fail("the setup statements failed: " + scrub(done.stderr.strip(), *hidden))

    print(f"database-setup: {environment}: schema {schema}, roles {writer} and {serving}")
    if not writes:
        print("database-setup: both roles existed; no password was changed and "
              "nothing was written. Use --rotate for new passwords.")
        return 0

    upper = schema.upper()
    suffix = SUFFIX[environment]
    lines = [
        f"{upper}_DATABASE_URL_{suffix} ({environment})="
        + address(serving, serving_password, pooled_host(admin["host"]), admin),
        f"{upper}_DATABASE_WRITER_URL_{suffix} ({environment})="
        + address(writer, writer_password, admin["host"], admin),
    ]
    target = Path(os.environ.get("LOCAL_SECRETS_FILE", "")
                  or HERE.parent / "keys" / "LOCAL-SECRETS.txt")
    descriptor = os.open(target, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
    with os.fdopen(descriptor, "a") as handle:
        os.chmod(target, 0o600)
        handle.write("\n".join(lines) + "\n")
    print(f"database-setup: wrote {upper}_DATABASE_URL_{suffix} and "
          f"{upper}_DATABASE_WRITER_URL_{suffix} "
          f"({environment}) to {target}")
    print("database-setup: paste them where they are used, add them to the key "
          "record by name, then destroy the file: shred -u " + str(target))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
