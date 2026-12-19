"""The HTTP layer: ``/mcp`` behind bearer keys (task T-11; R-044; C-007,
C007-1 and C007-2; docs/design.md, ``http``).

``app(server, keys=...)`` is an ASGI app. Every request to ``/mcp`` must
carry ``Authorization: Bearer <key>`` with a key ``keys`` knows; any other
is answered ``401`` before the MCP server sees it, so no tool runs (R-044).
The consumer the key names is put in the request's state for the tools
(``mcpserver``).

- **Transport.** MCP's Streamable HTTP, through the Python MCP SDK. The
  server keeps MCP sessions in memory: an MCP elicitation, the only way an
  MCP client approves a write (ADR-0002), needs the session's back-channel,
  which the SDK's stateless mode does not give. A client may still
  initialize, call one tool and end (C007-1). Sessions are in this one
  process, which is right because the backend runs as one replica (R-122).
- **Loopback only, or behind the tunnel.** ``local=True`` keeps the SDK's
  DNS-rebinding protection for 127.0.0.1 and localhost. On the cluster the
  backend is reached only through the tunnel at its one public address
  (C-008's appendix), and ``local=False`` turns that protection off.
- **The fake** (C007-20) is served with ``keys=None`` and ``open_as``
  ``doc-intake``, on loopback only: it needs no key.

The chat API, ``/ready`` and CORS for the chat app come with the chat app's
task (T-13) and the deployment (T-15).
"""

from __future__ import annotations

import json
from typing import Any

from mcp.server.lowlevel import Server
from mcp.server.transport_security import TransportSecuritySettings

from .keys import Consumer, Keys

MCP_PATH = "/mcp"


def app(
    server: Server,
    *,
    keys: Keys | None,
    open_as: Consumer | None = None,
    local: bool = True,
):
    """The ASGI app serving ``server`` at ``/mcp``. Exactly one of ``keys``
    and ``open_as`` is given; ``open_as`` only with ``local``."""
    if (keys is None) == (open_as is None):
        raise ValueError("give keys, or open_as for the fake, not both")
    if open_as is not None and not local:
        raise ValueError("a server without keys is served on loopback only")
    security = None if local else TransportSecuritySettings(enable_dns_rebinding_protection=False)
    inner = server.streamable_http_app(
        streamable_http_path=MCP_PATH,
        host="127.0.0.1" if local else "0.0.0.0",
        transport_security=security,
    )

    async def asgi(scope: dict[str, Any], receive, send) -> None:
        if scope["type"] == "http":
            consumer = open_as or keys.consumer(_authorization(scope))
            if consumer is None:
                await _unauthorized(send)
                return
            scope.setdefault("state", {})["consumer"] = consumer
        await inner(scope, receive, send)

    return asgi


def _authorization(scope: dict[str, Any]) -> str | None:
    found = [v for k, v in scope.get("headers", ()) if k.lower() == b"authorization"]
    if len(found) != 1:
        return None
    try:
        return found[0].decode("ascii")
    except UnicodeDecodeError:
        return None


async def _unauthorized(send) -> None:
    body = json.dumps({"error": "unauthorized"}).encode()
    await send(
        {
            "type": "http.response.start",
            "status": 401,
            "headers": [
                (b"content-type", b"application/json"),
                (b"www-authenticate", b"Bearer"),
                (b"content-length", str(len(body)).encode()),
            ],
        }
    )
    await send({"type": "http.response.body", "body": body})
