"""The reset marker is found by its external id (ADR-0005, as amended for
OQ-040; R-053, R-114)."""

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
        # Found by its external id through res.partner alone: ir.model.data is
        # closed to this user, as on Odoo 20.0.
        assert [(c.model, c.method) for c in server.calls] == [
            ("res.partner", "search"),
            ("res.partner", "get_external_id"),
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


def test_r114_ir_model_data_is_closed_and_the_marker_is_still_found():
    with FakeOdoo({"demo": sample_database(keys={KEY: READER}, marker="resetting")}) as server:
        client = _client(server)
        with pytest.raises(OdooError, match="^access_denied$"):
            client.call("ir.model.data", "search_count", domain=[])
        assert marker.read(client) == "resetting"


def test_r053_a_renamed_marker_and_a_decoy_named_like_it_change_nothing():
    database = sample_database(keys={KEY: READER}, marker="resetting")
    partners = database.records["res.partner"]
    partners[-1]["name"] = "Renamed by a visitor"
    partners.append(
        {
            "id": 99,
            "name": "Reset marker",
            "active": False,
            "ref": "decoy",
            "is_company": False,
            "email": False,
            "supplier_rank": 0,
        }
    )
    with FakeOdoo({"demo": database}) as server:
        assert marker.read(_client(server)) == "resetting"


def test_r053_a_known_id_is_confirmed_before_use_and_searched_again_if_wrong():
    with FakeOdoo({"demo": sample_database(keys={KEY: READER}, marker="resetting")}) as server:
        client = _client(server)
        marker_id = marker.find(client)
        server.calls.clear()
        assert marker.read(client, known_id=marker_id) == "resetting"
        assert [c.method for c in server.calls] == ["get_external_id", "read"]
        server.calls.clear()
        assert marker.read(client, known_id=1) == "resetting"  # not the marker
        assert [c.method for c in server.calls] == [
            "get_external_id",
            "search",
            "get_external_id",
            "read",
        ]


@pytest.mark.parametrize("empty", [False, "", "   "])
def test_r053_an_empty_marker_is_an_error_not_a_missing_marker(empty):
    # ADR-0005: before a write the marker is read; an empty one must stop the
    # write, so it cannot read like a database without a marker (None).
    database = sample_database(keys={KEY: READER}, marker="resetting")
    database.records["res.partner"][-1]["ref"] = empty
    with FakeOdoo({"demo": database}) as server:
        with pytest.raises(OdooError, match="^invalid_response$"):
            marker.read(_client(server))
