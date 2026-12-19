"""Bearer keys and the tools each consumer reaches (task T-11; R-044, R-087;
C-007, C007-2 and C007-4)."""

from __future__ import annotations

import hashlib

import pytest

from odoo_copilot import keys
from odoo_copilot.c007 import checks
from odoo_copilot.config import ConfigError

INTAKE_KEY = "throwaway-intake-key-not-real"
CLIENT_KEY = "throwaway-client-key-not-real"


def _sha(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


def _keys() -> keys.Keys:
    return keys.Keys.from_environ(
        {
            "MCP_KEY_SHA256_DOC_INTAKE": _sha(INTAKE_KEY),
            "MCP_KEY_SHA256_OWNER_LAPTOP": _sha(CLIENT_KEY),
            "ODOO_URL": "http://odoo:8069",
        }
    )


def test_r044_a_known_key_names_its_consumer():
    table = _keys()
    assert table.consumer(f"Bearer {INTAKE_KEY}") == keys.Consumer("doc-intake")
    assert table.consumer(f"Bearer {CLIENT_KEY}") == keys.Consumer("owner-laptop")


@pytest.mark.parametrize(
    "header",
    [
        None,
        "",
        "Bearer",
        "Bearer ",
        f"Basic {INTAKE_KEY}",
        f"bearer{INTAKE_KEY}",
        "Bearer unknown-key",
        f"Bearer {INTAKE_KEY}x",
        f"Bearer {_sha(INTAKE_KEY)}",  # the check value itself is not a key
        "Bearer " + "k" * 5000,
    ],
)
def test_r044_no_key_or_an_unknown_key_names_no_consumer(header):
    assert _keys().consumer(header) is None


def test_r044_the_check_value_is_the_keys_sha256():
    assert keys.check_value(INTAKE_KEY) == _sha(INTAKE_KEY)


def test_r044_no_key_configured_lets_no_one_in():
    assert keys.Keys.from_environ({}).consumer(f"Bearer {INTAKE_KEY}") is None


@pytest.mark.parametrize(
    "environ",
    [
        {"MCP_KEY_SHA256_DOC_INTAKE": "not-hex"},
        {"MCP_KEY_SHA256_DOC_INTAKE": _sha(INTAKE_KEY).upper()[:63]},
        {"MCP_KEY_SHA256_": _sha(INTAKE_KEY)},
        {"MCP_KEY_SHA256_9LIVES": _sha(INTAKE_KEY)},
        {"MCP_KEY_SHA256_A": _sha(INTAKE_KEY), "MCP_KEY_SHA256_B": _sha(INTAKE_KEY)},
    ],
)
def test_r044_a_malformed_key_setting_is_refused_without_its_value(environ):
    with pytest.raises(ConfigError) as caught:
        keys.Keys.from_environ(environ)
    for value in environ.values():
        assert value not in str(caught.value)


def test_r087_doc_intakes_key_reaches_only_c007s_tools():
    intake = keys.Consumer("doc-intake")
    assert intake.tools(write_tools=False) == checks.TOOLS
    assert intake.tools(write_tools=True) == checks.TOOLS


def test_r040_r041_another_consumer_gets_the_read_tools_and_writes_only_when_on():
    client = keys.Consumer("owner-laptop")
    assert client.tools(write_tools=False) == keys.READ_TOOLS
    assert client.tools(write_tools=True) == keys.READ_TOOLS + keys.WRITE_TOOLS
    assert not set(client.tools(write_tools=True)) & set(checks.TOOLS)
