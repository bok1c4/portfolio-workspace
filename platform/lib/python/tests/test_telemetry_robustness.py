"""Tests added after review: dropped data, slow and hung stores, and what must not leak.

Each test name starts with the requirement it proves.
"""

from __future__ import annotations

import asyncio
import json
import os
import socket
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote, quote_plus

import pytest
from conftest import (
    MARKER_KEY,
    items,
    open_sockets,
    point_at,
    send_threads,
    start_process,
    wait_for,
)
from opentelemetry import trace

from portfolio_platform import telemetry

BUDGET = 1.0
SLACK = 0.25  # at most 250 ms of scheduling noise over the 1 second budget


# --- R-014: metrics are running totals (S-7) ----------------------------------


def metric_points(store, name):
    """(value, start_time_unix_nano) of every point of the named metric, in arrival order."""
    return [
        (p["value"], p["start_time_unix_nano"])
        for m in items(store.records(), "metrics")
        if m["name"] == name
        for p in m["points"]
    ]


def test_r014_sums_and_histograms_are_cumulative_on_the_wire(store, monkeypatch):
    """C002-10, S-7: sums and histograms are sent with cumulative temporality."""
    point_at(monkeypatch, store.url)
    telemetry.setup("ask-boris", "api")
    meter = telemetry.get_meter()
    counter = meter.create_counter("portfolio.test.calls")
    histogram = meter.create_histogram("portfolio.test.latency")
    with telemetry.request("first"):
        counter.add(1)
        histogram.record(0.5)
    kinds = {}
    for m in items(store.records(), "metrics"):
        if m["type"] in ("sum", "histogram"):
            kinds[m["type"]] = kinds.get(m["type"], set()) | {m["temporality"]}
    assert kinds == {"sum": {"cumulative"}, "histogram": {"cumulative"}}


def test_r014_second_flush_carries_the_running_total_and_the_same_start_time(store, monkeypatch):
    """C002-10, S-7: two requests adding 1 each report 1 then 2, with one start time."""
    point_at(monkeypatch, store.url)
    telemetry.setup("ask-boris", "api")
    counter = telemetry.get_meter().create_counter("portfolio.test.calls")
    with telemetry.request("first"):
        counter.add(1, {"s": "x"})
    with telemetry.request("second"):
        counter.add(1, {"s": "x"})
    points = metric_points(store, "portfolio.test.calls")
    assert [v for v, _ in points] == [1, 2]
    assert points[0][1] == points[1][1] != 0


def test_r014_abandoned_metric_flush_is_not_retried_but_the_next_total_includes_it(
    store, monkeypatch
):
    """C002-10, S-7: nothing arrives on its own; logs and spans of the abandoned flush never do."""
    point_at(monkeypatch, store.url)
    telemetry.setup("ask-boris", "api")
    counter = telemetry.get_meter().create_counter("portfolio.test.calls")
    store.delay = 3  # the first flush is not accepted in time and is abandoned
    with telemetry.request("abandoned"):
        counter.add(1)
        telemetry.get_logger("x").info("abandoned-log")
    store.delay = 0
    cut = time.time()
    time.sleep(0.1)
    with telemetry.request("healthy"):
        counter.add(1)
        telemetry.get_logger("x").info("healthy-log")
    time.sleep(1.5)  # a retry or a timer would show up now
    later = [r for r in store.records() if r["t_wall"] > cut]
    values = [
        p["value"]
        for m in items(later, "metrics")
        if m["name"] == "portfolio.test.calls"
        for p in m["points"]
    ]
    assert values == [2]  # one total that includes the abandoned request's count
    assert [s["name"] for s in items(later, "spans")] == ["healthy"]
    assert [log["body"] for log in items(later, "logs")] == ["healthy-log"]


def test_r014_every_process_has_its_own_instance_id(store, monkeypatch):
    """C002-10, S-7: service.instance.id is non-empty, on every signal and new per set-up.

    The helper reads no caller-supplied value (C002-5), so OTEL_RESOURCE_ATTRIBUTES does not set it.
    """
    point_at(monkeypatch, store.url)
    monkeypatch.setenv("OTEL_RESOURCE_ATTRIBUTES", "service.instance.id=from-env")
    ids = []
    for _ in range(2):
        telemetry.setup("ask-boris", "api")
        before = len(store.records())
        with telemetry.request("req"):
            telemetry.get_logger("x").info("work")
        new = store.records()[before:]
        found = {
            item["resource"].get("service.instance.id")
            for kind in ("metrics", "spans", "logs")
            for item in items(new, kind)
        }
        assert len(found) == 1
        (instance_id,) = found
        assert instance_id and instance_id != "from-env"
        ids.append(instance_id)
        telemetry.shutdown()
    assert ids[0] != ids[1]


# --- R-014: async requests ---------------------------------------------------


def test_r014_overlapping_async_requests_are_each_at_most_one_second_slower(store, monkeypatch):
    """C002-10: arequest never waits on a shared pool; the app's executor is not starved."""
    point_at(monkeypatch, store.url)
    telemetry.setup("ask-boris", "api")
    store.delay = 5

    async def one(i):
        start = time.monotonic()
        async with telemetry.arequest(f"request {i}"):
            telemetry.get_logger("x").info("work")
        return time.monotonic() - start

    async def own_executor_work():
        await asyncio.sleep(0.2)
        start = time.monotonic()
        await asyncio.get_running_loop().run_in_executor(None, lambda: 1)
        return time.monotonic() - start

    async def main():
        return await asyncio.gather(*[one(i) for i in range(60)], own_executor_work())

    *elapsed, executor_wait = asyncio.run(main())
    assert max(elapsed) <= BUDGET + SLACK  # each at most about 1 s slower
    assert executor_wait <= 0.5
    assert wait_for(lambda: send_threads() == [], timeout=6)


# --- R-014: a hung name lookup, a black hole, a stalled handshake -------------


def test_r014_hung_name_lookup_sends_nothing_late(store, monkeypatch):
    """C002-10: a lookup that ends after the budget does not go on to connect and send."""
    real = socket.getaddrinfo

    def slow(*args, **kwargs):
        time.sleep(2.5)
        return real(*args, **kwargs)

    monkeypatch.setattr(socket, "getaddrinfo", slow)
    point_at(monkeypatch, f"http://localhost:{store.port}")
    telemetry.setup("ask-boris", "api")
    start = time.monotonic()
    with telemetry.request("GET /ask"):
        pass
    assert time.monotonic() - start <= BUDGET + SLACK
    assert wait_for(lambda: send_threads() == [], timeout=5)  # the late threads end
    assert store.records() == []  # having sent nothing


def test_r014_send_threads_are_capped(store, monkeypatch):
    """C002-10: threads stuck in a lookup do not pile up; a flush over the cap is dropped."""
    real = socket.getaddrinfo

    def slow(*args, **kwargs):
        time.sleep(2.5)
        return real(*args, **kwargs)

    monkeypatch.setattr(socket, "getaddrinfo", slow)
    point_at(monkeypatch, f"http://localhost:{store.port}")
    telemetry.setup("ask-boris", "api")
    peak = [0]
    stop = threading.Event()

    def watch():
        while not stop.is_set():
            peak[0] = max(peak[0], len(send_threads()))
            time.sleep(0.005)

    watcher = threading.Thread(target=watch)
    watcher.start()
    try:
        with ThreadPoolExecutor(30) as pool:
            futures = [pool.submit(_one_request, i) for i in range(30)]
            for f in futures:
                f.result()
        assert wait_for(lambda: send_threads() == [], timeout=5)
    finally:
        stop.set()
        watcher.join()
    assert 0 < peak[0] <= telemetry.MAX_LIVE_SENDS
    assert store.records() == []


def _one_request(i):
    with telemetry.request(f"r{i}"):
        telemetry.get_logger("x").info("work")


@pytest.mark.parametrize("scheme", ["http", "https"])
def test_r014_black_hole_store_costs_one_second_and_leaves_nothing_open(
    scheme, tmp_path, monkeypatch
):
    """C002-10: a store that accepts and never answers (https: no handshake)."""
    out = tmp_path / "hole.jsonl"
    proc, port = start_process(out, "--blackhole")
    try:
        point_at(monkeypatch, f"{scheme}://127.0.0.1:{port}")
        telemetry.setup("ask-boris", "api")
        sockets = open_sockets()
        start = time.monotonic()
        with telemetry.request("GET /ask"):
            pass
        elapsed = time.monotonic() - start
        assert BUDGET - 0.1 <= elapsed <= BUDGET + SLACK
        time.sleep(0.3)
        assert send_threads() == []
        assert open_sockets() == sockets
        assert out.read_text().strip()  # it did connect
    finally:
        proc.terminate()
        proc.wait(timeout=10)


def test_r014_slow_answer_from_a_separate_process_is_dropped_in_one_second(tmp_path, monkeypatch):
    """C002-10: --delay as a process, answers after 4 s."""
    out = tmp_path / "slow.jsonl"
    proc, port = start_process(out, "--delay", "4")
    try:
        point_at(monkeypatch, f"http://127.0.0.1:{port}")
        telemetry.setup("ask-boris", "api")
        start = time.monotonic()
        with telemetry.request("GET /ask"):
            pass
        assert time.monotonic() - start <= BUDGET + SLACK
        time.sleep(0.3)
        assert send_threads() == []
    finally:
        proc.terminate()
        proc.wait(timeout=10)


# --- R-014: no telemetry error reaches the caller ----------------------------


def test_r014_request_does_not_raise_after_shutdown_in_another_thread(store, monkeypatch):
    point_at(monkeypatch, store.url)
    telemetry.setup("ask-boris", "api")
    with telemetry.request("GET /ask"):
        t = threading.Thread(target=telemetry.shutdown)
        t.start()
        t.join()
        answer = "ok"
    assert answer == "ok"
    with telemetry.request("GET /again") as span:  # not set up at all
        assert span is not None


def test_r009_headers_as_a_list_of_byte_pairs_continue_the_trace(store, monkeypatch):
    """C002-6: ASGI-style headers."""
    point_at(monkeypatch, store.url)
    telemetry.setup("ask-boris", "api")
    parent = "00-" + "ab" * 16 + "-" + "cd" * 8 + "-01"
    asgi = [(b"Host", b"example.test"), (b"TraceParent", parent.encode())]
    ctx = telemetry.extract_context(asgi)
    assert trace.get_current_span(ctx).get_span_context().trace_id == int("ab" * 16, 16)
    with telemetry.request("GET /ask", headers=asgi):
        pass
    assert items(store.records(), "spans")[0]["trace_id"] == "ab" * 16
    assert telemetry.extract_context(object()) is not None  # nonsense does not raise


def test_r014_many_threads_each_request_is_sent_once(store, monkeypatch):
    """C002-10: concurrent requests from threads; nothing lost, nothing sent twice."""
    point_at(monkeypatch, store.url)
    telemetry.setup("ask-boris", "api")
    names = [f"t{t}-r{r}" for t in range(8) for r in range(5)]

    def work(t):
        for r in range(5):
            with telemetry.request(f"t{t}-r{r}"):
                telemetry.get_logger("x").info(f"log t{t}-r{r}")

    with ThreadPoolExecutor(8) as pool:
        for f in [pool.submit(work, t) for t in range(8)]:
            f.result()
    assert sorted(s["name"] for s in items(store.records(), "spans")) == sorted(names)
    assert sorted(entry["body"] for entry in items(store.records(), "logs")) == sorted(
        f"log {n}" for n in names
    )


# --- R-013: a forked child sends nothing of its parent's ---------------------


@pytest.mark.skipif(not hasattr(os, "fork"), reason="needs fork")
def test_r013_forked_child_does_not_send_what_the_parent_holds(store, monkeypatch):
    point_at(monkeypatch, store.url)
    telemetry.setup("ask-boris", "api")
    telemetry.get_logger("x").info("held in the parent")
    pid = os.fork()
    if pid == 0:  # child
        try:
            telemetry.flush()
        finally:
            os._exit(0)
    os.waitpid(pid, 0)
    assert "held in the parent" not in [e["body"] for e in items(store.records(), "logs")]
    with telemetry.request("GET /ask"):
        pass
    assert "held in the parent" in [e["body"] for e in items(store.records(), "logs")]


# --- R-042: keys in other spellings, query strings ---------------------------


def test_r042_key_value_in_encoded_forms_never_appears(store, monkeypatch):
    """C002-14: percent-encoded and JSON-escaped forms are masked too."""
    secret = MARKER_KEY + ' a/b"c+d'
    point_at(monkeypatch, store.url)
    telemetry.setup("ask-boris", "api", secrets=[secret])
    log = telemetry.get_logger("x")
    with telemetry.request(f"GET /ask?k={quote(secret, safe='')}") as span:
        span.set_attribute("form", quote_plus(secret))
        span.set_attribute("json", json.dumps({"k": secret}))
        log.info("body %s", json.dumps(secret))
    text = store.out.read_text()
    forms = {secret, quote(secret, safe=""), quote_plus(secret), json.dumps(secret)[1:-1]}
    for form in forms:
        assert form not in text
        assert json.dumps(form)[1:-1] not in text
    assert MARKER_KEY not in text


def test_r042_query_strings_are_dropped_from_urls(store, monkeypatch):
    """C002-14: a query string can carry a key."""
    point_at(monkeypatch, store.url)
    telemetry.setup("ask-boris", "api")
    with telemetry.request("GET /ask") as span:
        span.set_attribute("url.full", "https://example.test/a?token=abc123xyz&q=1#frag")
        span.set_attribute("http.url", "https://example.test/b?apikey=qqq777")
        span.set_attribute("url.query", "q=zzz-query-text")
    attrs = items(store.records(), "spans")[0]["attributes"]
    assert attrs["url.full"] == "https://example.test/a"
    assert attrs["http.url"] == "https://example.test/b"
    assert "url.query" not in attrs
    text = store.out.read_text()
    assert "abc123xyz" not in text and "zzz-query-text" not in text and "qqq777" not in text


def test_r042_legitimate_data_is_not_damaged(store, monkeypatch):
    """C002-14: whole-word matching; counts and look-alike names survive."""
    monkeypatch.setenv("KEYCLOAK_URL", "https://id.example.test/realms/x")
    monkeypatch.setenv("MONKEY_X", "monkey-value-12345")
    point_at(monkeypatch, store.url)
    telemetry.setup("ask-boris", "api")
    with telemetry.request("GET /ask") as span:
        span.set_attribute("portfolio.llm.token_count", 5)
        span.set_attribute("cookie_consent", True)
        span.set_attribute("gen_ai.usage.output_tokens", 7)
        span.set_attribute("idp", "https://id.example.test/realms/x")
        span.set_attribute("animal", "monkey-value-12345")
        span.set_attribute("session_token", "dropped-1")
        span.set_attribute("http.request.header.x-api-key", "dropped-2")
    attrs = items(store.records(), "spans")[0]["attributes"]
    assert attrs["portfolio.llm.token_count"] == 5
    assert attrs["cookie_consent"] is True
    assert attrs["gen_ai.usage.output_tokens"] == 7
    assert attrs["idp"] == "https://id.example.test/realms/x"
    assert attrs["animal"] == "monkey-value-12345"
    assert "session_token" not in attrs and "http.request.header.x-api-key" not in attrs


# --- R-053: the visitor's address by value -----------------------------------


def test_r053_visitor_address_from_headers_is_masked_everywhere(store, monkeypatch):
    """C002-15: forwarding-header values are masked in names, logs, exceptions, attributes."""
    a1, a2, a3, a4 = "203.0.113.77", "198.51.100.23", "192.0.2.99", "2001:db8::7"
    point_at(monkeypatch, store.url)
    telemetry.setup("ask-boris", "api")
    headers = {
        "X-Forwarded-For": f"{a1}, 10.9.8.7",
        "CF-Connecting-IP": a2,
        "True-Client-IP": a3,
        "Forwarded": f'for="[{a4}]";proto=https',
    }
    log = telemetry.get_logger("x")
    with pytest.raises(ValueError):
        with telemetry.request(f"GET /ask from {a1}", headers=headers) as span:
            span.set_attribute("note", f"seen {a2}")
            span.set_attribute("http.request.header.cf-connecting-ip", a2)
            log.info("visitor %s and %s", a3, a4)
            raise ValueError(f"bad request from {a1}")
    text = store.out.read_text()
    for address in (a1, a2, a3, a4, "10.9.8.7"):
        assert address not in text
    assert telemetry._debug_visitor_values() == []  # held only for that request
