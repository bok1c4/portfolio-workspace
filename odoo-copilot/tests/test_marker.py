"""The reset marker is found by its external id (ADR-0005; R-053, R-114)."""

import pytest
from fake_odoo import READER, FakeOdoo, sample_database

from odoo_copilot import marker
from odoo_copilot.config import load
from odoo_copilot.odoo import OdooClient, OdooError

KEY = "synthetic-reader"


def _client(server: FakeOdoo) -> OdooClient:
    return OdooClient(
        load({"ODOO_URL": server.url, "ODOO_DATABASE_OC": "demo", "ODOO_API_KEY_OC": KEY}).odoo
    )


@pytest.mark.parametrize("value", ["resetting", "3f9a0c4e5b6d7e8f9a0b1c2d3e4f5a6b"])
def test_r114_the_least_rights_user_reads_the_marker_by_external_id(value):
    with FakeOdoo({"demo": sample_database(keys={KEY: READER}, marker=value)}) as server:
        client = _client(server)
        assert marker.read(client) == value
        # Only the external id was used to find it, never a numeric id given
        # from outside.
        assert [(c.model, c.method) for c in server.calls] == [
            ("ir.model.data", "search_read"),
            ("res.partner", "read"),
        ]


def test_r053_the_marker_stays_out_of_searches():
    with FakeOdoo({"demo": sample_database(keys={KEY: READER}, marker="resetting")}) as server:
        client = _client(server)
        marker_id = marker.find(client)
        assert marker_id is not None
        assert client.call("res.partner", "search", domain=[["id", "=", marker_id]]) == []
        assert client.call(
            "res.partner",
            "search",
            domain=[["id", "=", marker_id]],
            context={"active_test": False},
        ) == [marker_id]


def test_r053_a_database_without_a_marker_reads_none():
    # A company's own Odoo has no marker (G-5).
    with FakeOdoo({"demo": sample_database(keys={KEY: READER})}) as server:
        assert marker.read(_client(server)) is None


def test_r114_a_user_who_may_not_read_external_ids_gets_access_denied():
    rights = READER - {"ir.model.data"}
    with FakeOdoo({"demo": sample_database(keys={KEY: rights}, marker="resetting")}) as server:
        with pytest.raises(OdooError, match="^access_denied$"):
            marker.read(_client(server))


@pytest.mark.parametrize("empty", [False, "", "   "])
def test_r053_an_empty_marker_is_an_error_not_a_missing_marker(empty):
    # ADR-0005: before a write the marker is read; an empty one must stop the
    # write, so it cannot read like a database without a marker (None).
    database = sample_database(keys={KEY: READER}, marker="resetting")
    database.records["res.partner"][-1]["ref"] = empty
    with FakeOdoo({"demo": database}) as server:
        with pytest.raises(OdooError, match="^invalid_response$"):
            marker.read(_client(server))
