"""T-02 probes for an owner-provisioned, disposable Odoo 20.0 (R-042, R-114)."""

import json
import os
from http.client import HTTPConnection, HTTPSConnection
from urllib.parse import urlsplit

import pytest

from odoo_copilot.config import load
from odoo_copilot.odoo import OdooClient, OdooError


def _probe(url, path):
    origin = urlsplit(url)
    assert origin.scheme in {"http", "https"}
    connect = HTTPSConnection if origin.scheme == "https" else HTTPConnection
    connection = connect(origin.hostname, origin.port, timeout=20)
    try:
        connection.request("GET", path)
        with connection.getresponse() as response:
            assert response.status == 200
            return json.loads(response.read())
    finally:
        connection.close()


@pytest.fixture(scope="module")
def health_url():
    url = os.environ.get("ODOO_T02_HEALTH_URL")
    if not url:
        pytest.skip("set ODOO_T02_HEALTH_URL to the disposable Odoo origin")
    return url


@pytest.fixture(scope="module")
def live_url():
    if os.environ.get("ODOO_T02_LIVE") != "1":
        pytest.skip("set ODOO_T02_LIVE=1 to run against the disposable Odoo fixture")
    return os.environ["ODOO_URL"]


def test_r042_odoo20_web_health(health_url):
    assert _probe(health_url, "/web/version")["version_info"][:2] == [20, 0]
    _probe(health_url, "/web/health")


def test_r114_least_privilege_user_can_read_archived_marker(live_url):
    client = OdooClient(load(os.environ).odoo)
    marker_id = int(os.environ["ODOO_T02_MARKER_ID"])
    domain = [["id", "=", marker_id]]
    assert client.call("res.partner", "search", domain=domain) == []
    assert client.call(
        "res.partner",
        "search_read",
        domain=domain,
        context={"active_test": False},
        fields=["active", "ref"],
    ) == [{"id": marker_id, "active": False, "ref": "resetting"}]
    with pytest.raises(OdooError, match="^access_denied$"):
        client.call("ir.config_parameter", "search", domain=[], limit=1)


def test_r042_expired_key_is_rejected(live_url):
    """Use a key from the same fixture user that worked before its recorded expiry."""
    good = load(os.environ).odoo
    expired = load({**os.environ, "ODOO_API_KEY_OC": os.environ["ODOO_T02_EXPIRED_KEY"]}).odoo
    assert good.api_key != expired.api_key, "the live and expired keys must be distinct"
    assert isinstance(OdooClient(good).call("res.partner", "search", domain=[], limit=1), list)
    with pytest.raises(OdooError, match="^authentication_failed$"):
        OdooClient(expired).call("res.partner", "search", domain=[], limit=1)
