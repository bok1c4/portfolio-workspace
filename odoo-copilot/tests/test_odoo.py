"""T-02 client checks for R-042, R-114 and R-115."""

import http.client
from unittest.mock import patch

import pytest
from fake_odoo import READER, FakeOdoo, sample_database

from odoo_copilot.config import load
from odoo_copilot.odoo import OdooClient, OdooError


def test_r042_calls_only_the_configured_database_and_origin():
    for name in ("first", "second"):
        key = f"synthetic-{name}"
        database = sample_database(keys={key: READER}, partners=[{"name": name}])
        with FakeOdoo({name: database}) as server:
            config = load(
                {"ODOO_URL": server.url, "ODOO_DATABASE_OC": name, "ODOO_API_KEY_OC": key}
            )
            result = OdooClient(config.odoo).call(
                "res.partner", "search_read", domain=[], fields=["name"]
            )
            assert result == [{"id": 1, "name": name}]


@pytest.mark.parametrize(
    ("key", "model", "method", "arguments", "code"),
    [
        ("unknown", "res.partner", "search", {}, "authentication_failed"),
        ("reader", "res.users", "search", {}, "access_denied"),
        ("reader", "res.partner", "read", {"ids": [999]}, "not_found"),
        ("reader", "res.partner", "search", {"ids": [1]}, "invalid_request"),
    ],
)
def test_r114_r115_maps_errors_without_upstream_details(key, model, method, arguments, code):
    with FakeOdoo({"demo": sample_database(keys={"reader": READER})}) as server:
        config = load({"ODOO_URL": server.url, "ODOO_DATABASE_OC": "demo", "ODOO_API_KEY_OC": key})
        client = OdooClient(config.odoo)
        with pytest.raises(OdooError) as error:
            client.call(model, method, **arguments)
        assert str(error.value) == error.value.code == code
        assert error.value.__cause__ is None


def test_r042_uses_twenty_second_timeout():
    with patch.object(http.client.HTTPConnection, "connect", side_effect=TimeoutError):
        config = load(
            {
                "ODOO_URL": "http://localhost",
                "ODOO_DATABASE_OC": "demo",
                "ODOO_API_KEY_OC": "synthetic",
            }
        )
        with patch("odoo_copilot.odoo.HTTPConnection", wraps=http.client.HTTPConnection) as factory:
            with pytest.raises(OdooError, match="^timeout$"):
                OdooClient(config.odoo).call("res.partner", "search")
        assert factory.call_args.kwargs["timeout"] == 20
