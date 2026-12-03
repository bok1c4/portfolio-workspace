"""Tests of the key and address filters, proxies and span names (review round 2).

Each test name starts with the requirement it proves.
"""

from __future__ import annotations

import socket
import threading

import pytest
from conftest import items, point_at

from portfolio_platform import telemetry


def log_in_request(store, headers, *messages):
    """One request carrying ``headers`` that logs each message; returns the received log bodies."""
    telemetry.setup("ask-boris", "api")
    log = telemetry.get_logger("x")
    with telemetry.request("GET /ask", headers=headers):
        for message in messages:
            log.info(message)
    return [entry["body"] for entry in items(store.records(), "logs")]


# --- R-053: the same address in another spelling ------------------------------


@pytest.mark.parametrize(
    ("header", "logged"),
    [
        ("2001:DB8:0:0::1", "2001:db8::1"),
        ("2001:db8::1", "2001:0DB8:0000:0000:0000:0000:0000:0001"),
        ("[fe80::1%eth0]:443", "fe80::1"),
        ("fe80::1%eth0", "FE80::1"),
        ("::ffff:192.0.2.9", "192.0.2.9"),
        ("192.0.2.9", "::ffff:192.0.2.9"),
        ("192.0.2.9:51234", "192.0.2.9"),
    ],
)
def test_r053_address_is_masked_in_every_spelling(header, logged, store, monkeypatch):
    """C002-15: parsed with ipaddress; compressed, exploded, case, zone, port, mapped IPv4."""
    point_at(monkeypatch, store.url)
    bodies = log_in_request(store, {"X-Forwarded-For": header}, f"visitor was {logged}.")
    assert bodies == ["visitor was [redacted]."]


def test_r053_every_address_of_a_forwarding_list_is_masked(store, monkeypatch):
    """C002-15: X-Forwarded-For lists and the Forwarded for= syntax."""
    point_at(monkeypatch, store.url)
    headers = {
        "X-Forwarded-For": "198.51.100.5, 203.0.113.9",
        "Forwarded": 'for=198.51.100.7;proto=http, for="[2001:DB8::2]:4711";by=192.0.2.200',
    }
    bodies = log_in_request(
        store,
        headers,
        "a 198.51.100.5",
        "b 203.0.113.9",
        "c 198.51.100.7",
        "d 2001:db8:0:0:0:0:0:2",
        "e 192.0.2.200",
    )
    assert bodies == [f"{c} [redacted]" for c in "abcde"]


# --- R-053, R-042: masking does not damage other values ------------------------


def test_r053_address_inside_a_longer_address_is_not_masked(store, monkeypatch):
    """C002-15: 10.0.0.1 must not turn 10.0.0.12 into a mangled value."""
    point_at(monkeypatch, store.url)
    bodies = log_in_request(
        store,
        {"X-Real-IP": "10.0.0.1"},
        "peer 10.0.0.12 then 10.0.0.1 then 010.0.0.1 then v10.0.0.1x then 10.0.0.1.",
    )
    assert bodies == [
        "peer 10.0.0.12 then [redacted] then 010.0.0.1 then v10.0.0.1x then [redacted]."
    ]


def test_r042_short_key_is_masked_only_as_a_whole_word(store, monkeypatch):
    """C002-14: a short key does not mangle longer words."""
    point_at(monkeypatch, store.url)
    telemetry.setup("ask-boris", "api", secrets=["abcd"])
    with telemetry.request("GET /ask"):
        telemetry.get_logger("x").info("abcdef abcd xabcd abcd-1 (abcd)")
    bodies = [entry["body"] for entry in items(store.records(), "logs")]
    assert bodies == ["abcdef [redacted] xabcd abcd-1 ([redacted])"]


# --- R-053: flushes that overlap ------------------------------------------------


def test_r053_address_is_masked_when_the_request_ends_during_another_flush(store, monkeypatch):
    """C002-15: B's flush takes A's log while A runs; A ends before B has filtered it."""
    address = "203.0.113.77"
    point_at(monkeypatch, store.url)
    telemetry.setup("ask-boris", "api")
    log = telemetry.get_logger("x")
    a_logged, a_may_end, a_done = threading.Event(), threading.Event(), threading.Event()

    def request_a():
        with telemetry.request("A", headers={"X-Forwarded-For": address}):
            log.info(f"visitor {address}")
            a_logged.set()
            a_may_end.wait(5)
        a_done.set()

    thread = threading.Thread(target=request_a)
    thread.start()
    assert a_logged.wait(5)
    real_encode = telemetry.encode_logs

    def encode_after_a_ended(records):
        a_may_end.set()  # A finishes, flushes and releases its address ...
        assert a_done.wait(5)
        return real_encode(records)  # ... and only now is B's data filtered

    monkeypatch.setattr(telemetry, "encode_logs", encode_after_a_ended)
    telemetry.flush()  # B
    thread.join()
    assert address not in store.out.read_text()
    assert "visitor [redacted]" in [e["body"] for e in items(store.records(), "logs")]


# --- R-042: which names are dropped ---------------------------------------------

KEPT = [
    "sort_key",
    "cache.key",
    "idempotency_key",
    "messaging.kafka.message.key",
    "db.redis.key",
    "http.route",
    "cookie_consent",
    "max_tokens",
    "token_count",
    "input_tokens_count",
    "token_type",
    "gen_ai.token.type",
    "gen_ai.usage.input_tokens",
    "portfolio.llm.token_count",
    "portfolio.llm.allowance.amount",
]
DROPPED = [
    "authorization",
    "http.request.header.authorization",
    "cookie",
    "http.request.header.cookie",
    "http.request.header.set-cookie",
    "password",
    "db.password",
    "passwd",
    "client_secret",
    "credential",
    "credentials",
    "apikey",
    "session_token",
    "auth_token",
    "api_key",
    "http.request.header.x-api-key",
    "access_key",
    "secret_key",
    "private_key",
    "signing_key",
    "auth_key",
    "refresh_token_usage",
    "auth_token_limit",
]


def test_r042_names_kept_and_dropped():
    """C002-14: last-segment rule; key only after api, access, secret, private, signing, auth."""
    wrongly_dropped = [n for n in KEPT if telemetry._is_credential_name(n)]
    wrongly_kept = [n for n in DROPPED if not telemetry._is_credential_name(n)]
    assert wrongly_dropped == []
    assert wrongly_kept == []


# --- R-011: proxies -------------------------------------------------------------


def test_r011_proxy_variables_are_ignored(store, monkeypatch):
    """C002-1: the one address is contacted directly; HTTP_PROXY and the like are not used."""
    seen = []
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen(8)
    stop = threading.Event()

    def accept():
        listener.settimeout(0.1)
        while not stop.is_set():
            try:
                conn, _ = listener.accept()
                seen.append(conn)
            except OSError:
                pass

    thread = threading.Thread(target=accept)
    thread.start()
    try:
        proxy = f"http://127.0.0.1:{listener.getsockname()[1]}"
        for name in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy"):
            monkeypatch.setenv(name, proxy)
        monkeypatch.delenv("NO_PROXY", raising=False)
        point_at(monkeypatch, f"http://localhost:{store.port}")
        telemetry.setup("ask-boris", "api")
        with telemetry.request("GET /ask"):
            pass
        assert {r["signal"] for r in store.records()} == {"traces", "metrics"}
    finally:
        stop.set()
        thread.join()
        listener.close()
    assert seen == []


# --- R-053: span names ----------------------------------------------------------


def test_r053_request_name_is_documented_as_a_fixed_route_name(store, monkeypatch):
    """The helper builds no name from a path; the docs tell callers to give a fixed route name."""
    for fn in (telemetry.request, telemetry.arequest, telemetry.traced):
        assert "fixed route name" in (fn.__doc__ or "")
    point_at(monkeypatch, store.url)
    telemetry.setup("ask-boris", "api")

    @telemetry.traced()
    def handler():
        pass

    handler()
    assert [s["name"] for s in items(store.records(), "spans")] == [
        "test_r053_request_name_is_documented_as_a_fixed_route_name.<locals>.handler"
    ]
