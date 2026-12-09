"""T-02 client checks for R-042, R-114 and R-115.

Most run against the fake JSON-2 server. Answers the fake never gives (a
5xx, a 200 that is not JSON, a redirect) come from a canned loopback server.
"""

import http.client
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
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


# --- Answers the fake does not give: a canned server --------------------------


class _Canned:
    """A loopback server that gives every POST one fixed answer."""

    def __init__(self, status: int, body: bytes, headers: dict[str, str] | None = None) -> None:
        canned = self
        self.requests = 0

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                canned.requests += 1
                self.rfile.read(int(self.headers.get("Content-Length") or 0))
                self.send_response(status)
                for name, value in (headers or {}).items():
                    self.send_header(name, value)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self._thread = threading.Thread(
            target=self._server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True
        )

    def __enter__(self):
        self._thread.start()
        host, port = self._server.server_address[:2]
        return self, f"http://{host}:{port}"

    def __exit__(self, *exc):
        self._server.shutdown()
        self._server.server_close()


def _client(url: str) -> OdooClient:
    return OdooClient(
        load({"ODOO_URL": url, "ODOO_DATABASE_OC": "demo", "ODOO_API_KEY_OC": "synthetic"}).odoo
    )


def _odoo_error_body(name: str) -> bytes:
    return json.dumps(
        {"name": name, "message": "upstream detail", "arguments": [], "context": {}, "debug": "tb"}
    ).encode()


@pytest.mark.parametrize("status", [500, 502, 503, 504])
def test_r042_a_5xx_answer_is_odoo_unreachable(status):
    with _Canned(status, _odoo_error_body("builtins.Exception")) as (_, url):
        with pytest.raises(OdooError) as error:
            _client(url).call("res.partner", "search")
    assert error.value.code == "odoo_unreachable"


def test_r042_a_5xx_answer_that_is_not_json_is_odoo_unreachable():
    with _Canned(502, b"<html>Bad Gateway</html>") as (_, url):
        with pytest.raises(OdooError, match="^odoo_unreachable$"):
            _client(url).call("res.partner", "search")


@pytest.mark.parametrize("body", [b"", b"<html>login</html>", b"{not json"])
def test_r042_a_200_answer_that_is_not_json_is_invalid_response(body):
    with _Canned(200, body, {"Content-Type": "text/html"}) as (_, url):
        with pytest.raises(OdooError, match="^invalid_response$"):
            _client(url).call("res.partner", "search")


@pytest.mark.parametrize("status", [301, 302, 303, 307, 308])
def test_r114_a_redirect_is_not_followed(status):
    # A redirect could send the key to another address; the client stops.
    with _Canned(status, b"", {"Location": "http://127.0.0.1:9/elsewhere"}) as (canned, url):
        with pytest.raises(OdooError, match="^invalid_response$"):
            _client(url).call("res.partner", "search")
    assert canned.requests == 1


@pytest.mark.parametrize(
    ("name", "code"),
    [
        ("odoo.exceptions.ValidationError", "validation_error"),
        ("odoo.exceptions.UserError", "validation_error"),
        ("odoo.exceptions.AccessDenied", "authentication_failed"),
    ],
)
def test_r115_odoos_exception_becomes_a_code_without_its_message(name, code):
    with _Canned(422, _odoo_error_body(name)) as (_, url):
        with pytest.raises(OdooError) as error:
            _client(url).call("res.partner", "search")
    assert error.value.code == code
    assert "upstream detail" not in str(error.value)


@pytest.mark.parametrize(
    ("model", "method"),
    [
        ("res.partner/../../web", "search"),
        ("res partner", "search"),
        ("", "search"),
        ("res.partner", "_search"),
        ("res.partner", "search?x=1"),
        ("res.partner", "search/extra"),
        ("res.partner", ""),
    ],
)
def test_r114_a_name_not_in_odoos_form_is_refused_before_any_request(model, method):
    with _Canned(200, b"[]") as (canned, url):
        with pytest.raises(OdooError, match="^invalid_request$"):
            _client(url).call(model, method)
    assert canned.requests == 0


def test_r115_arguments_that_are_not_json_are_refused_before_any_request():
    with _Canned(200, b"[]") as (canned, url):
        with pytest.raises(OdooError, match="^invalid_request$"):
            _client(url).call("res.partner", "search", domain=[["x", "=", float("nan")]])
    assert canned.requests == 0


def test_r115_the_key_is_sent_only_as_the_bearer_header():
    seen = {}

    class Capture(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            seen["headers"] = dict(self.headers)
            seen["path"] = self.path
            seen["body"] = self.rfile.read(int(self.headers["Content-Length"]))
            self.send_response(200)
            self.send_header("Content-Length", "2")
            self.end_headers()
            self.wfile.write(b"[]")

    server = ThreadingHTTPServer(("127.0.0.1", 0), Capture)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        host, port = server.server_address[:2]
        assert _client(f"http://{host}:{port}").call("res.partner", "search", domain=[]) == []
    finally:
        server.shutdown()
        server.server_close()
    assert seen["headers"]["Authorization"] == "bearer synthetic"
    assert seen["headers"]["X-Odoo-Database"] == "demo"
    assert seen["path"] == "/json/2/res.partner/search"
    assert b"synthetic" not in seen["body"]
