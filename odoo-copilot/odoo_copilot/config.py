"""Which Odoo the backend talks to (SPEC.md R-042).

Everything about the Odoo comes from the environment: its address, and for
each database its name and the API key of the backend's user there. Nothing
here is specific to the demo, so a company's own Odoo 20.0 is reached by
setting the same names (G-5; the setup guide, task T-16).

- ``ODOO_URL``: the Odoo's address, an http or https origin with no path.
- ``ODOO_DATABASE_OC`` and ``ODOO_API_KEY_OC``: the database the chat and
  the MCP tools read and write, and its key (C-008: ``oc_demo``).
- ``ODOO_DATABASE_DI`` and ``ODOO_API_KEY_DI``: optional, both or neither.
  The database C-007's tools write drafts into (C-008: ``di_demo``).

No model is configured here: models are asked for by label through
platform's library, which reads its own settings (R-113; C-009). A key and
Odoo's address are never shown by ``repr``, and no error holds a value
(R-115).
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from urllib.parse import urlsplit

# Odoo's own rule for a database name (odoo/service/db.py, DBNAME_PATTERN),
# and Postgres's 63-character limit on a name.
_DATABASE_NAME = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.-]+")
_DATABASE_NAME_MAX = 63


class ConfigError(ValueError):
    """A setting is missing or malformed. The message names the setting, never
    its value."""


@dataclass(frozen=True)
class OdooConnection:
    """One database of one Odoo, and the key of the backend's user in it.

    Neither the key nor the address is shown by ``repr``: in the demo the
    address is Odoo's internal one, which R-115 keeps out of log lines and
    eval output, as it keeps the key.
    """

    url: str = field(repr=False)
    database: str
    api_key: str = field(repr=False)


@dataclass(frozen=True)
class Settings:
    odoo: OdooConnection
    intake: OdooConnection | None


def _get(environ: Mapping[str, str], name: str) -> str | None:
    try:
        value = environ[name]
    except KeyError:
        return None
    value = value.strip()
    return value or None


def _required(environ: Mapping[str, str], name: str) -> str:
    value = _get(environ, name)
    if value is None:
        raise ConfigError(f"{name} is not set")
    return value


def _origin(value: str) -> str:
    message = "ODOO_URL must be an http or https address with no path, query or credentials"
    try:
        parts = urlsplit(value)
        port_ok = parts.port is None or parts.port > 0
    except ValueError:
        raise ConfigError(message) from None
    if (
        parts.scheme not in ("http", "https")
        or not parts.hostname
        or " " in value
        or parts.username is not None
        or parts.password is not None
        or parts.path not in ("", "/")
        or parts.query
        or parts.fragment
        or not port_ok
    ):
        raise ConfigError(message)
    return f"{parts.scheme}://{parts.netloc}"


def _database(value: str, name: str) -> str:
    if len(value) > _DATABASE_NAME_MAX or not _DATABASE_NAME.fullmatch(value):
        raise ConfigError(f"{name} is not a valid Odoo database name")
    return value


def load(environ: Mapping[str, str]) -> Settings:
    """Read the settings from ``environ``, usually ``os.environ``."""
    url = _origin(_required(environ, "ODOO_URL"))
    odoo = OdooConnection(
        url=url,
        database=_database(_required(environ, "ODOO_DATABASE_OC"), "ODOO_DATABASE_OC"),
        api_key=_required(environ, "ODOO_API_KEY_OC"),
    )
    di_database = _get(environ, "ODOO_DATABASE_DI")
    di_key = _get(environ, "ODOO_API_KEY_DI")
    intake = None
    if di_database is not None or di_key is not None:
        if di_database is None or di_key is None:
            raise ConfigError("ODOO_DATABASE_DI and ODOO_API_KEY_DI are set together or not at all")
        intake = OdooConnection(
            url=url, database=_database(di_database, "ODOO_DATABASE_DI"), api_key=di_key
        )
    return Settings(odoo=odoo, intake=intake)
