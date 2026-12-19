"""`/mcp`: the MCP server over Streamable HTTP, behind bearer keys (task T-11;
R-040, R-041, R-044, R-087; C-007, C007-1 to C007-4 and C007-20;
ADR-0002).

Every test talks to a real server on 127.0.0.1 through the MCP SDK's own
client, so what is proved is what a standard MCP client sees.
"""

from __future__ import annotations

import asyncio
import contextlib
import hashlib
import json
import socket
import threading
import time
import urllib.error
import urllib.request
from collections.abc import Iterator
from typing import Any

import httpx2
import mcp_types as types
import pytest
import test_writes as w
import uvicorn
from fake_odoo import FakeOdoo
from mcp.client import ClientSession
from mcp.client.streamable_http import streamable_http_client

from odoo_copilot import http, keys, mcpserver, proposals
from odoo_copilot.c007 import checks
from odoo_copilot.c007 import fake as c007_fake

INTAKE_KEY = "throwaway-intake-key-not-real"
CLIENT_KEY = "throwaway-client-key-not-real"
SCOPE = frozenset({"res.partner", "res.country"})


def _table() -> keys.Keys:
    return keys.Keys(
        {
            "doc-intake": hashlib.sha256(INTAKE_KEY.encode()).hexdigest(),
            "owner-laptop": hashlib.sha256(CLIENT_KEY.encode()).hexdigest(),
        }
    )


@contextlib.contextmanager
def _serve(app) -> Iterator[str]:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + 10
    while not server.started:
        assert time.monotonic() < deadline, "the server did not start"
        time.sleep(0.02)
    try:
        yield f"http://127.0.0.1:{port}/mcp"
    finally:
        server.should_exit = True
        thread.join(timeout=10)


class _Stack:
    """A chat database on the fake JSON-2 server, C-007's fake service and a
    recorded audit log, served at ``url``."""

    def __init__(self, *, write_tools: bool = False) -> None:
        self.write_tools = write_tools
        self.audit: list[tuple[str, str, Any]] = []

    def __enter__(self) -> _Stack:
        self._exit = contextlib.ExitStack()
        self.odoo = self._exit.enter_context(FakeOdoo({"demo": w._database()}))
        self.store = proposals.Store()
        # C-007's service records its own calls (C007-23), as doc-intake.
        self.intake = c007_fake.fake(
            audit=lambda event: self.audit.append(("doc-intake", "di_demo", event))
        )
        self._exit.callback(self.intake.close)
        chat = mcpserver.Chat(
            odoo=w._odoo(self.odoo),
            database="oc_demo",
            scope=SCOPE,
            store=self.store,
            read_marker=lambda: w.MARKER,
        )

        def audit_for(consumer: keys.Consumer, database: str):
            return lambda event: self.audit.append((consumer.name, database, event))

        server = mcpserver.build(
            chat=chat, intake=self.intake, write_tools=self.write_tools, audit_for=audit_for
        )
        self.url = self._exit.enter_context(_serve(http.app(server, keys=_table())))
        return self

    def __exit__(self, *exc: object) -> None:
        self._exit.close()


async def _accept(context, params):
    return types.ElicitResult(action="accept", content={"approve": True})


async def _decline(context, params):
    return types.ElicitResult(action="decline")


def _session(url: str, key: str | None, steps, *, elicit=None) -> Any:
    """Open an MCP session with ``key``, run ``steps(session)``, return its
    result."""

    async def run():
        headers = {"Authorization": f"Bearer {key}"} if key else {}
        async with httpx2.AsyncClient(headers=headers) as client:
            async with streamable_http_client(url, http_client=client) as streams:
                async with ClientSession(
                    streams[0], streams[1], elicitation_callback=elicit
                ) as session:
                    await session.initialize()
                    return await steps(session)

    return asyncio.run(run())


def _list(url: str, key: str) -> list[str]:
    async def steps(session):
        return [tool.name for tool in (await session.list_tools()).tools]

    return _session(url, key, steps)


def _call(url: str, key: str, tool: str, arguments: dict, *, elicit=None) -> dict:
    async def steps(session):
        result = await session.call_tool(tool, arguments)
        assert result.content and json.loads(result.content[0].text) == result.structured_content
        return result.structured_content

    return _session(url, key, steps, elicit=elicit)


def _raw_post(url: str, authorization: str | None) -> int:
    body = json.dumps(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": "search_records", "arguments": {"model": "res.partner"}},
        }
    ).encode()
    request = urllib.request.Request(url, data=body, method="POST")
    request.add_header("Content-Type", "application/json")
    request.add_header("Accept", "application/json, text/event-stream")
    if authorization is not None:
        request.add_header("Authorization", authorization)
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return response.status
    except urllib.error.HTTPError as error:
        return error.code


# -- R-044: no public endpoint --


@pytest.mark.parametrize(
    "authorization", [None, "", "Bearer", "Bearer not-a-key", f"Basic {CLIENT_KEY}"]
)
def test_r044_a_call_without_a_known_key_is_refused_before_any_tool_runs(authorization):
    with _Stack() as stack:
        status = _raw_post(stack.url, authorization)
        calls = list(stack.odoo.calls)
    assert status == 401
    assert calls == []
    assert stack.audit == []


def test_r044_the_mcp_client_is_refused_without_a_key():
    with _Stack() as stack, pytest.raises(Exception):  # noqa: B017 - any failure to connect
        _list(stack.url, None)
    assert stack.odoo.calls == []


# -- R-040: read tools for any MCP client --


def test_r040_a_standard_client_lists_and_calls_the_read_tools():
    with _Stack() as stack:
        listed = _list(stack.url, CLIENT_KEY)
        found = _call(
            stack.url,
            CLIENT_KEY,
            "search_records",
            {"model": "res.partner", "domain": [["city", "=", "Ghent"]], "fields": ["name"]},
        )
        read = _call(stack.url, CLIENT_KEY, "read_records", {"model": "res.partner", "ids": [1]})
    assert listed == list(keys.READ_TOOLS)
    assert found["ok"] is True
    assert [row["name"] for row in found["rows"]] == ["Harbour Tea"]
    assert read["rows"][0]["display_name"] == "Quillmark Paper"


def test_r040_a_refused_read_is_a_result_with_its_code():
    with _Stack() as stack:
        result = _call(stack.url, CLIENT_KEY, "search_records", {"model": "hr.employee"})
    assert result["ok"] is False
    assert result["code"] == "model_not_readable"


def test_r050_each_mcp_tool_call_is_audited_as_its_named_consumer():
    with _Stack() as stack:
        _call(stack.url, CLIENT_KEY, "search_records", {"model": "res.partner"})
        _call(stack.url, INTAKE_KEY, "lookup_currencies", {})
    who = [(name, database, event.action) for name, database, event in stack.audit]
    assert ("owner-laptop", "oc_demo", "search_records") in who
    assert ("doc-intake", "di_demo", "lookup_currencies") in who


# -- R-041: write tools are off unless turned on --


def test_r041_by_default_no_write_tool_is_listed_and_a_call_to_one_is_refused():
    arguments = {"model": "res.partner", "id": 1, "values": {"city": "Leiden"}}
    with _Stack() as stack:
        listed = _list(stack.url, CLIENT_KEY)
        result = _call(stack.url, CLIENT_KEY, "propose_update", arguments, elicit=_accept)
        sent = w._writes_sent(stack.odoo)
    assert not set(listed) & set(keys.WRITE_TOOLS)
    assert result == {"ok": False, "code": "unknown_tool", "message": result["message"]}
    assert sent == []
    assert len(stack.store) == 0


def test_r041_r011_turned_on_a_write_runs_only_after_the_users_accept():
    arguments = {"model": "res.partner", "id": 1, "values": {"city": "Leiden"}}
    with _Stack(write_tools=True) as stack:
        listed = _list(stack.url, CLIENT_KEY)
        result = _call(stack.url, CLIENT_KEY, "propose_update", arguments, elicit=_accept)
        sent = w._writes_sent(stack.odoo)
    assert set(keys.WRITE_TOOLS) <= set(listed)
    assert result["ok"] is True
    assert result["written"] == {"model": "res.partner", "id": 1, "values": {"city": "Leiden"}}
    assert [(c.model, c.method) for c in sent] == [("res.partner", "write")]
    decisions = [e.decision for _, _, e in stack.audit if e.action == "approval"]
    assert decisions == ["approved"]


def test_r011_a_declined_elicitation_writes_nothing():
    arguments = {"model": "res.partner", "id": 1, "values": {"city": "Leiden"}}
    with _Stack(write_tools=True) as stack:
        result = _call(stack.url, CLIENT_KEY, "propose_update", arguments, elicit=_decline)
        sent = w._writes_sent(stack.odoo)
    assert result["ok"] is False
    assert result["code"] == "declined"
    assert sent == []


def test_r012_a_client_that_cannot_elicit_cannot_write():
    arguments = {"model": "res.partner", "id": 1, "values": {"city": "Leiden"}}
    with _Stack(write_tools=True) as stack:
        result = _call(stack.url, CLIENT_KEY, "propose_update", arguments)
        sent = w._writes_sent(stack.odoo)
    assert result["ok"] is False
    assert result["code"] == "elicitation_unsupported"
    assert sent == []


def test_r012_the_approval_token_never_reaches_the_client():
    arguments = {"model": "res.partner", "id": 1, "values": {"city": "Leiden"}}
    seen: list[str] = []

    async def watch(context, params):
        seen.append(params.model_dump_json())
        return types.ElicitResult(action="decline")

    with _Stack(write_tools=True) as stack:
        result = _call(stack.url, CLIENT_KEY, "propose_update", arguments, elicit=watch)
    assert "token" not in json.dumps(result)
    assert seen and "Leiden" in seen[0]
    assert "token" not in seen[0]


# -- R-087: doc-intake's key reaches only its tools, in its database --


def test_r087_doc_intakes_key_lists_exactly_c007s_five_tools():
    with _Stack(write_tools=True) as stack:
        listed = _list(stack.url, INTAKE_KEY)
    assert listed == list(checks.TOOLS)


@pytest.mark.parametrize("tool", ["search_records", "read_records", "propose_update", "nope"])
def test_r087_doc_intakes_key_is_refused_any_other_tool(tool):
    with _Stack(write_tools=True) as stack:
        result = _call(stack.url, INTAKE_KEY, tool, {"model": "res.partner", "ids": [1]})
        calls = list(stack.odoo.calls)
    assert result["ok"] is False
    assert result["code"] == "invalid_request"
    assert calls == []


def test_r087_no_argument_can_name_another_database():
    with _Stack() as stack:
        result = _call(stack.url, INTAKE_KEY, "lookup_vendors", {"database": "oc_demo"})
    assert result["ok"] is False
    assert result["code"] == "invalid_request"


def test_r080_doc_intakes_key_reaches_its_lookups():
    with _Stack() as stack:
        result = _call(stack.url, INTAKE_KEY, "lookup_currencies", {})
    assert result["ok"] is True
    assert {c["code"] for c in result["currencies"]} >= {"EUR"}


def test_r087_another_consumers_key_is_refused_c007s_tools():
    with _Stack() as stack:
        result = _call(stack.url, CLIENT_KEY, "lookup_currencies", {})
    assert result["ok"] is False
    assert result["code"] == "unknown_tool"


# -- C007-1 and C007-20: a stand-alone call, and the fake's server --


def test_c007_1_a_client_may_initialize_call_one_tool_and_end():
    with _Stack() as stack:
        first = _call(stack.url, INTAKE_KEY, "intake_status", {})
        second = _call(stack.url, INTAKE_KEY, "intake_status", {})
    assert first["ok"] is True and second["ok"] is True


def test_r089_c007_20_the_fake_serves_mcp_on_loopback_with_no_key():
    service = c007_fake.fake()
    try:
        with _serve(c007_fake.app(service)) as url:
            listed = _list(url, None)
            vendors = _call(url, None, "lookup_vendors", {})
    finally:
        service.close()
    assert listed == list(checks.TOOLS)
    assert vendors["ok"] is True and vendors["vendors"]


def test_c007_20_the_fakes_start_command_binds_only_to_loopback():
    options = c007_fake.parse_arguments(["--port", "8099"])
    assert (options.host, options.port) == ("127.0.0.1", 8099)
    with pytest.raises(SystemExit):
        c007_fake.parse_arguments(["--host", "0.0.0.0"])
