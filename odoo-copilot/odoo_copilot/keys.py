"""Bearer keys: who is calling ``/mcp``, and which tools they reach (task
T-11; R-044, R-087; C-007, C007-2 to C007-4; docs/design.md, ``keys``).

- **Only a key's check value is held.** The backend is given, for each named
  consumer, the SHA-256 of its key in hex, never the key itself: the
  setting ``MCP_KEY_SHA256_<CONSUMER>``. ``DOC_INTAKE`` names ``doc-intake``,
  the consumer of C-007; every other name is an MCP client of the read
  tools (G-5). The owner makes each key and its check value offline
  (C007-3; ``check_value``), and no session makes or handles a key.
- **No key, no call.** A request without ``Authorization: Bearer <key>``, or
  with a key whose check value is not configured, names no consumer and is
  refused by the HTTP layer before any tool runs (R-044). With no key
  configured at all, no one is let in.
- **What each consumer reaches.** ``doc-intake``'s key reaches C-007's five
  tools, in ``doc-intake``'s database, and nothing else (R-087). Any other
  key reaches the read tools, and the proposal tools only when the
  configuration turns write tools on (R-040, R-041).

A key is compared by its digest, so the comparison takes the same time
whichever key is asked for. No error or ``repr`` holds a key or a check
value (R-115).
"""

from __future__ import annotations

import hashlib
import hmac
import re
from collections.abc import Mapping
from dataclasses import dataclass

from .c007 import checks
from .config import ConfigError

INTAKE = "doc-intake"
PREFIX = "MCP_KEY_SHA256_"
READ_TOOLS = ("search_records", "read_records", "aggregate")
WRITE_TOOLS = ("propose_create", "propose_update", "propose_action")
MAX_KEY_CHARS = 512

# The audit log's rule for a consumer's name (audit._CONSUMER).
_CONSUMER = re.compile(r"^[a-z][a-z0-9-]{0,39}$")
_HEX = re.compile(r"^[0-9a-f]{64}$")


@dataclass(frozen=True)
class Consumer:
    """A named holder of a key."""

    name: str

    @property
    def intake(self) -> bool:
        return self.name == INTAKE

    def tools(self, *, write_tools: bool) -> tuple[str, ...]:
        """The tools this consumer may list and call."""
        if self.intake:
            return checks.TOOLS
        return READ_TOOLS + WRITE_TOOLS if write_tools else READ_TOOLS


def check_value(key: str) -> str:
    """The check value the backend holds for ``key``: its SHA-256 in hex."""
    return hashlib.sha256(key.encode()).hexdigest()


class Keys:
    """Check values by consumer name."""

    def __init__(self, check_values: Mapping[str, str]) -> None:
        seen: set[str] = set()
        for name, value in check_values.items():
            if not _CONSUMER.match(name):
                raise ConfigError(f"{PREFIX}<CONSUMER> names an invalid consumer")
            if not isinstance(value, str) or not _HEX.match(value):
                raise ConfigError(f"the key check value of {name} is not a SHA-256 in hex")
            if value in seen:
                raise ConfigError(f"the key check value of {name} is also another consumer's")
            seen.add(value)
        self._digests = {name: bytes.fromhex(value) for name, value in check_values.items()}

    def __repr__(self) -> str:
        return f"Keys({sorted(self._digests)})"

    @classmethod
    def from_environ(cls, environ: Mapping[str, str]) -> Keys:
        """Read every ``MCP_KEY_SHA256_<CONSUMER>`` setting. ``DOC_INTAKE``
        becomes ``doc-intake``."""
        values: dict[str, str] = {}
        for setting, value in environ.items():
            if not setting.startswith(PREFIX):
                continue
            name = setting[len(PREFIX) :].lower().replace("_", "-")
            if not _CONSUMER.match(name):
                raise ConfigError(f"{PREFIX}<CONSUMER> names an invalid consumer")
            values[name] = value.strip()
        return cls(values)

    def consumer(self, authorization: str | None) -> Consumer | None:
        """The consumer whose key the ``Authorization`` header carries, or
        ``None``."""
        if not isinstance(authorization, str) or not authorization.startswith("Bearer "):
            return None
        key = authorization[len("Bearer ") :]
        if not key or len(key) > MAX_KEY_CHARS:
            return None
        digest = hashlib.sha256(key.encode()).digest()
        found = None
        for name, expected in self._digests.items():
            if hmac.compare_digest(digest, expected):
                found = name
        return Consumer(found) if found else None
