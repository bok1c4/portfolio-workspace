"""The MCP server's tools, by consumer (task T-11; R-040, R-041, R-087;
C-007, C007-4; ADR-0002; docs/design.md, "How each requirement is met").

``build`` returns the Python MCP SDK's low-level ``Server``; ``http.app``
serves it at ``/mcp`` behind the bearer keys. The consumer a request's key
named is in the request's state, put there by the HTTP layer, so every
``tools/list`` and ``tools/call`` is answered for that consumer only.

- **An MCP client's key** (R-040): the read tools ``search_records``,
  ``read_records`` and ``aggregate`` over the chat database, with the same
  checks and readable scope as the agent's (``tools.run``). The proposal
  tools are listed and callable only when write tools are turned on
  (R-041). A proposal is carried out only after the client's user accepts
  an MCP elicitation (ADR-0002): the server keeps the approval token to
  itself and calls ``approval.by_elicitation``. A client that cannot
  elicit cannot write (R-012).
- **``doc-intake``'s key** (R-087): every call goes to C-007's service,
  which answers its five tools in ``doc-intake``'s database and refuses
  anything else with ``invalid_request``. No argument names a database.
- **Answers.** Every tool answers with a JSON object as the result's
  structured content, and the same JSON as text. A refusal is a result with
  ``"ok": false`` and a ``code``, never a protocol error (C-007's rule,
  kept for every tool).
- **Audit** (R-050). Each call of a client's tool is recorded as that
  consumer; C-007's service records its own calls (C007-23).

Odoo is called from worker threads, since the JSON-2 client blocks.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any

import anyio
import anyio.from_thread
import anyio.to_thread
import mcp_types as types
from mcp.server.lowlevel import Server

from . import approval, executor, proposals, tools, writelist
from .audit import Event
from .c007.service import Service
from .keys import READ_TOOLS, Consumer
from .odoo import OdooClient, OdooError

NAME = "odoo-copilot"

# audit_for(consumer, database) -> a function that records one event.
AuditFor = Callable[[Consumer, str], Callable[[Event], Any]]


@dataclass(frozen=True)
class Chat:
    """The chat database, as MCP clients read and write it."""

    odoo: OdooClient
    database: str
    scope: frozenset[str]
    store: proposals.Store
    read_marker: Callable[[], str | None]
    hidden: Callable[[], frozenset[tuple[str, int]]] = field(default=lambda: frozenset())


class _Refused(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(code)
        self.code = code
        self.message = message


def _schema(name: str) -> dict[str, Any]:
    specs = tools.SPECS if name in tools.SPECS else proposals.SPECS
    function = specs[name]["function"]
    return {"description": function["description"], "input_schema": function["parameters"]}


# C-007's tools, as C007-5 to C007-9 give their arguments.
_C007_SCHEMAS: dict[str, dict[str, Any]] = {
    "lookup_vendors": {
        "description": "List the intake database's vendors, by VAT or whole name.",
        "input_schema": {
            "type": "object",
            "properties": {"vat": {"type": "string"}, "name": {"type": "string"}},
            "additionalProperties": False,
        },
    },
    "lookup_purchase_taxes": {
        "description": "List the purchase taxes that may be used on a draft vendor bill.",
        "input_schema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    "lookup_currencies": {
        "description": "List the intake database's active currencies.",
        "input_schema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    "intake_status": {
        "description": "Whether the intake database can be used now, and its next reset.",
        "input_schema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    "create_draft_vendor_bill": {
        "description": (
            "Create one draft vendor bill from a document a person accepted in review. "
            "The acceptance is the approval (C-007, C007-10)."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "idempotency_key": {"type": "string", "maxLength": 64},
                "acceptance": {"type": "object"},
                "source_document": {"type": "string", "maxLength": 64},
                "vendor_id": {"type": "integer"},
                "bill_reference": {"type": "string", "maxLength": 64},
                "bill_date": {"type": "string"},
                "due_date": {"type": "string"},
                "currency": {"type": "string"},
                "lines": {"type": "array", "items": {"type": "object"}},
                "stated_totals": {"type": "object"},
            },
            "required": [
                "idempotency_key",
                "acceptance",
                "source_document",
                "vendor_id",
                "bill_reference",
                "bill_date",
                "currency",
                "lines",
            ],
        },
    },
}


def _tool(name: str) -> types.Tool:
    spec = _C007_SCHEMAS[name] if name in _C007_SCHEMAS else _schema(name)
    return types.Tool(name=name, description=spec["description"], input_schema=spec["input_schema"])


def _result(payload: Mapping[str, Any]) -> types.CallToolResult:
    body = dict(payload)
    return types.CallToolResult(
        content=[types.TextContent(text=json.dumps(body, default=str, sort_keys=True))],
        structured_content=body,
    )


def _refusal(code: str, message: str) -> types.CallToolResult:
    return _result({"ok": False, "code": code, "message": message})


def _consumer(ctx: Any) -> Consumer | None:
    request = getattr(ctx, "request", None)
    state = getattr(request, "state", None)
    found = getattr(state, "consumer", None)
    return found if isinstance(found, Consumer) else None


def build(
    *,
    chat: Chat | None = None,
    intake: Service | None = None,
    write_tools: bool = False,
    audit_for: AuditFor | None = None,
) -> Server:
    """The MCP server. ``chat`` serves MCP clients, ``intake`` serves
    ``doc-intake``; either may be absent, and then its consumers get no
    tools."""

    def offered(consumer: Consumer) -> tuple[str, ...]:
        if consumer.intake:
            return consumer.tools(write_tools=write_tools) if intake else ()
        return consumer.tools(write_tools=write_tools) if chat else ()

    async def list_tools(ctx: Any, params: Any) -> types.ListToolsResult:
        consumer = _consumer(ctx)
        names = offered(consumer) if consumer else ()
        return types.ListToolsResult(tools=[_tool(n) for n in names])

    async def call_tool(ctx: Any, params: types.CallToolRequestParams) -> types.CallToolResult:
        consumer = _consumer(ctx)
        if consumer is None:  # the HTTP layer lets none through; fail closed
            return _refusal("not_approved", "No key.")
        arguments = params.arguments or {}
        if consumer.intake:
            if intake is None:
                return _refusal("odoo_unreachable", "The intake database is not served here.")
            # The service refuses any tool but C-007's (R-087), and records
            # every call (C007-23).
            return _result(await anyio.to_thread.run_sync(intake.call, params.name, arguments))
        if chat is None or params.name not in offered(consumer):
            return _refusal("unknown_tool", "This key does not reach that tool.")
        audit = audit_for(consumer, chat.database) if audit_for else None
        if params.name in READ_TOOLS:
            return await anyio.to_thread.run_sync(_read, chat, params.name, arguments, audit)
        return await _write(ctx, chat, params.name, arguments, audit)

    return Server(NAME, on_list_tools=list_tools, on_call_tool=call_tool)


def _record_read(audit: Callable[[Event], Any] | None, name: str, arguments: Any, chat: Chat):
    if audit is None:
        return
    asked = arguments.get("model") if isinstance(arguments, Mapping) else None
    model = asked if isinstance(asked, str) and asked in chat.scope else None
    audit(Event(name, model))


def _read(
    chat: Chat, name: str, arguments: Any, audit: Callable[[Event], Any] | None
) -> types.CallToolResult:
    _record_read(audit, name, arguments, chat)
    try:
        found = tools.run(
            name,
            arguments,
            odoo=chat.odoo,
            scope=chat.scope,
            search_docs=lambda query: [],
            hidden=chat.hidden(),
        )
    except tools.ToolError as error:
        return _refusal(error.code, "The read was refused.")
    except OdooError as error:
        return _refusal(error.code, "Odoo could not be asked.")
    return _result({"ok": True, **found})


async def _write(
    ctx: Any,
    chat: Chat,
    name: str,
    arguments: Any,
    audit: Callable[[Event], Any] | None,
) -> types.CallToolResult:
    """Store the proposal, then ask the client's user. Only the user's accept
    writes; the token stays in this function (R-012)."""
    try:
        proposal, token = await anyio.to_thread.run_sync(_propose, chat, name, arguments)
    except writelist.Refused as refused:
        return _refusal(refused.code, refused.detail or "The proposal was refused.")
    except OdooError as error:
        return _refusal(error.code, "Odoo could not be asked.")
    if audit:
        audit(Event("proposed", proposal.model, proposal.record_id, tuple(proposal.values)))

    can_elicit = _can_elicit(ctx)

    def elicit(message: str, card: dict) -> Mapping[str, Any]:
        if not can_elicit:
            raise approval.ElicitationUnsupported()
        text = f"{message}\n\n{json.dumps(card, default=str, indent=2)}"
        try:
            answer = anyio.from_thread.run(
                ctx.session.elicit_form, text, approval.ELICITATION_SCHEMA, ctx.request_id
            )
        except Exception:  # no back-channel, or the client failed: not approved
            raise approval.ElicitationUnsupported() from None
        return {"action": answer.action, "content": answer.content}

    def carry_out() -> executor.Written:
        return approval.by_elicitation(
            chat.store,
            proposal.id,
            token,
            elicit=elicit,
            database=chat.database,
            odoo=chat.odoo,
            read_marker=chat.read_marker,
            audit=audit,
        )

    try:
        written = await anyio.to_thread.run_sync(carry_out)
    except approval.ApprovalRefused as refused:
        return _refusal(refused.code, "Nothing was written.")
    except executor.NotCarriedOut as refused:
        return _refusal(refused.code, "Nothing was written.")
    except OdooError as error:
        return _refusal(error.code, "Odoo could not be asked; nothing is known to be written.")
    return _result(
        {
            "ok": True,
            "written": {"model": written.model, "id": written.record_id, "values": written.values},
        }
    )


def _propose(chat: Chat, name: str, arguments: Any) -> tuple[proposals.Proposal, str]:
    return proposals.propose(
        name,
        arguments,
        odoo=chat.odoo,
        database=chat.database,
        store=chat.store,
        read_marker=chat.read_marker,
        hidden=chat.hidden(),
    )


def _can_elicit(ctx: Any) -> bool:
    session = getattr(ctx, "session", None)
    params = getattr(session, "client_params", None)
    capabilities = getattr(params, "capabilities", None)
    return getattr(capabilities, "elicitation", None) is not None
