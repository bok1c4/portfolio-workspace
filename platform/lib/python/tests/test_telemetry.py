"""Tests of portfolio_platform.telemetry against the fake OTLP receiver.

Each test name starts with the requirement it proves (root CLAUDE.md, rule 4).
The contract rules (C002-N) a test exercises are named in its docstring.
Criteria that need the real store ("readable within 5 minutes") are not here:
they belong to the weekly live tests.
"""

from __future__ import annotations

import logging
import os
import resource
import subprocess
import sys
import threading
import time

import pytest
from conftest import (
    MARKER_ADDRESS,
    MARKER_KEY,
    closed_port,
    items,
    open_sockets,
    point_at,
    send_threads,
    wait_for,
)

from portfolio_platform import telemetry
from portfolio_platform_fakes.otlp_receiver import OtlpReceiver

BUDGET = 1.0
SLACK = 0.25  # at most 250 ms of scheduling noise over the 1 second budget


def one_request(name: str = "GET /ask", **kw):
    with telemetry.request(name, **kw) as span:
        return span


def by_signal(records: list[dict], signal: str) -> list[dict]:
    return [r for r in records if r["signal"] == signal]


# --- R-007, R-008, R-009: the three signals reach the store -----------------


def test_r007_metric_reaches_the_store(store, monkeypatch):
    """C002-1: a metric recorded during a request arrives at /v1/metrics."""
    point_at(monkeypatch, store.url)
    telemetry.setup("ask-boris", "api")
    counter = telemetry.get_meter().create_counter("portfolio.test.requests", unit="1")
    with telemetry.request("GET /ask"):
        counter.add(3, {"route": "/ask"})
    metrics = items(store.records(), "metrics")
    mine = [m for m in metrics if m["name"] == "portfolio.test.requests"]
    assert len(mine) == 1
    assert mine[0]["points"][0]["value"] == 3
    assert mine[0]["points"][0]["attributes"] == {"route": "/ask"}


def test_r008_log_line_reaches_the_store(store, monkeypatch):
    """C002-8: a log line written during a request arrives with that request's ids."""
    point_at(monkeypatch, store.url)
    telemetry.setup("ask-boris", "api")
    log = telemetry.get_logger("ask_boris.api")
    with telemetry.request("GET /ask") as span:
        log.info("answered the question", extra={"route": "/ask"})
        ctx = span.get_span_context()
    records = store.records()
    logs = items(records, "logs")
    assert [entry["body"] for entry in logs] == ["answered the question"]
    assert logs[0]["attributes"]["route"] == "/ask"
    assert logs[0]["trace_id"] == format(ctx.trace_id, "032x")
    assert logs[0]["span_id"] == format(ctx.span_id, "016x")
    spans = items(records, "spans")
    assert spans[0]["trace_id"] == logs[0]["trace_id"]


def test_r009_request_produces_one_trace(store, monkeypatch):
    """C002-7: one server span per request, always sampled."""
    point_at(monkeypatch, store.url)
    telemetry.setup("ask-boris", "api")
    with telemetry.request("GET /ask"):
        pass
    spans = items(store.records(), "spans")
    assert [s["name"] for s in spans] == ["GET /ask"]
    assert spans[0]["kind"] == 2  # SPAN_KIND_SERVER
    assert spans[0]["parent_span_id"] == ""


def test_r009_unsampled_incoming_context_is_still_traced(store, monkeypatch):
    """C002-7: a request is not sampled away, even if the caller's flag says not sampled."""
    point_at(monkeypatch, store.url)
    telemetry.setup("ask-boris", "api")
    parent = "00-" + "ab" * 16 + "-" + "cd" * 8 + "-00"
    with telemetry.request("GET /ask", headers={"traceparent": parent}):
        pass
    spans = items(store.records(), "spans")
    assert len(spans) == 1
    assert spans[0]["trace_id"] == "ab" * 16


def test_r009_decorator_makes_one_request_span(store, monkeypatch):
    """The decorator and the context manager are the same request wrapper."""
    point_at(monkeypatch, store.url)
    telemetry.setup("ask-boris", "api")

    @telemetry.traced("job nightly")
    def job(x):
        return x * 2

    assert job(21) == 42
    assert [s["name"] for s in items(store.records(), "spans")] == ["job nightly"]


def test_r009_async_decorator_makes_one_request_span(store, monkeypatch):
    import asyncio

    point_at(monkeypatch, store.url)
    telemetry.setup("ask-boris", "api")

    @telemetry.traced("async job")
    async def job():
        return "done"

    assert asyncio.run(job()) == "done"
    assert [s["name"] for s in items(store.records(), "spans")] == ["async job"]


def test_r009_two_services_make_one_trace(store, monkeypatch):
    """C002-6: traceparent is injected into an outgoing call and extracted by the next service."""
    point_at(monkeypatch, store.url)
    telemetry.setup("ask-boris", "frontend")
    with telemetry.request("GET /ask"):
        headers = telemetry.inject_headers({"accept": "application/json"})
    assert "traceparent" in headers and headers["accept"] == "application/json"

    # The second service is a separate process, as it would be in production.
    script = (
        "import sys\n"
        "from portfolio_platform import telemetry\n"
        "telemetry.setup('ask-boris', 'backend')\n"
        "with telemetry.request('POST /retrieve', headers={'traceparent': sys.argv[1]}):\n"
        "    pass\n"
    )
    subprocess.run(
        [sys.executable, "-c", script, headers["traceparent"]],
        env=os.environ.copy(),
        check=True,
        timeout=30,
    )
    spans = {s["name"]: s for s in items(store.records(), "spans")}
    front, back = spans["GET /ask"], spans["POST /retrieve"]
    assert front["trace_id"] == back["trace_id"]
    assert back["parent_span_id"] == front["span_id"]
    assert front["resource"]["service.name"] == "frontend"
    assert back["resource"]["service.name"] == "backend"


def test_r009_inject_headers_outside_a_request_adds_nothing(monkeypatch, store):
    point_at(monkeypatch, store.url)
    telemetry.setup("ask-boris", "api")
    assert telemetry.inject_headers() == {}


# --- R-011: one pipeline, one store -----------------------------------------


def test_r011_only_one_destination(store, second_store, monkeypatch):
    """C002-1, C002-2: per-signal variables and other exporters are not honoured."""
    point_at(monkeypatch, store.url)
    for kind in ("TRACES", "METRICS", "LOGS"):
        monkeypatch.setenv(f"OTEL_EXPORTER_OTLP_{kind}_ENDPOINT", second_store.url)
    monkeypatch.setenv("OTEL_TRACES_EXPORTER", "console")
    telemetry.setup("ask-boris", "api")
    with telemetry.request("GET /ask"):
        telemetry.get_logger("x").info("hello")
    records = store.records()
    assert {r["signal"] for r in records} == {"traces", "metrics", "logs"}
    assert {r["path"] for r in records} == {"/v1/traces", "/v1/metrics", "/v1/logs"}
    assert all(r["authorization"] == "PRESENT" for r in records)
    assert second_store.records() == []


def test_r011_endpoint_with_trailing_slash_gets_the_standard_paths(store, monkeypatch):
    """C002-2: the signal paths are appended to the base address."""
    point_at(monkeypatch, store.url + "/")
    telemetry.setup("ask-boris", "api")
    one_request()
    assert {r["path"] for r in store.records()} == {"/v1/traces", "/v1/metrics"}


def test_r011_setup_makes_no_network_call(store, monkeypatch):
    """Design: setup() makes no network call."""
    point_at(monkeypatch, store.url)
    telemetry.setup("ask-boris", "api")
    time.sleep(0.3)
    assert store.records() == []


def test_r011_token_is_not_printed(store, monkeypatch, capsys, caplog):
    """C002-3: the token is not printed at start-up or logged."""
    point_at(monkeypatch, store.url, token="Bearer " + MARKER_KEY)
    with caplog.at_level(logging.DEBUG):
        telemetry.setup("ask-boris", "api")
        one_request()
    out = capsys.readouterr()
    assert MARKER_KEY not in out.out + out.err + caplog.text


# --- R-012: telemetry names its source --------------------------------------


@pytest.mark.parametrize("project", [None, "", "   "])
def test_r012_setup_refuses_without_project(project, store, monkeypatch):
    """C002-5."""
    point_at(monkeypatch, store.url)
    with pytest.raises(telemetry.TelemetryConfigError):
        telemetry.setup(project, "api")


@pytest.mark.parametrize("service", [None, "", "unknown_service", "unknown_service:python"])
def test_r012_setup_refuses_without_service(service, store, monkeypatch):
    """C002-5: the SDK's unknown_service fallback counts as missing."""
    point_at(monkeypatch, store.url)
    with pytest.raises(telemetry.TelemetryConfigError):
        telemetry.setup("ask-boris", service)


def test_r012_every_signal_names_project_service_environment(store, monkeypatch):
    """C002-4: all three resource attributes on spans, logs and metrics."""
    point_at(monkeypatch, store.url)
    monkeypatch.setenv("PLATFORM_ENVIRONMENT", "production")
    telemetry.setup("odoo-copilot", "mcp-server")
    with telemetry.request("tool call"):
        telemetry.get_logger("x").warning("w")
    records = store.records()
    expected = {
        "service.namespace": "odoo-copilot",
        "service.name": "mcp-server",
        "deployment.environment.name": "production",
    }
    for kind in ("spans", "logs", "metrics"):
        found = items(records, kind)
        assert found, kind
        for item in found:
            assert {k: item["resource"][k] for k in expected} == expected


@pytest.mark.parametrize("value", [None, "", "staging", "Production", "ask-boris"])
def test_r012_missing_environment_is_unattributed(value, store, monkeypatch):
    """C002-5: missing, empty or unknown environment arrives as unattributed."""
    point_at(monkeypatch, store.url)
    if value is None:
        monkeypatch.delenv("PLATFORM_ENVIRONMENT")
    else:
        monkeypatch.setenv("PLATFORM_ENVIRONMENT", value)
    telemetry.setup("ask-boris", "api")
    with telemetry.request("GET /ask"):
        pass
    for kind in ("spans", "metrics"):
        for item in items(store.records(), kind):
            assert item["resource"]["deployment.environment.name"] == "unattributed"


def test_r012_resource_attributes_variable_cannot_override_source(store, monkeypatch):
    """C002-5: OTEL_RESOURCE_ATTRIBUTES must not override the environment or the project."""
    point_at(monkeypatch, store.url)
    monkeypatch.setenv(
        "OTEL_RESOURCE_ATTRIBUTES",
        "deployment.environment.name=site,service.namespace=site,service.name=other",
    )
    monkeypatch.setenv("OTEL_SERVICE_NAME", "other")
    telemetry.setup("ask-boris", "api")
    one_request()
    for span in items(store.records(), "spans"):
        assert span["resource"]["deployment.environment.name"] == "development"
        assert span["resource"]["service.namespace"] == "ask-boris"
        assert span["resource"]["service.name"] == "api"


def test_r012_two_projects_can_be_told_apart(tmp_path, monkeypatch):
    """Filtering by project returns only that project's telemetry."""
    receiver = OtlpReceiver(tmp_path / "both.jsonl").start()
    try:
        point_at(monkeypatch, receiver.url)
        for project in ("ask-boris", "doc-intake"):
            telemetry.setup(project, "api")
            one_request(f"request of {project}")
        spans = items(receiver.records(), "spans")
        for project in ("ask-boris", "doc-intake"):
            mine = [s for s in spans if s["resource"]["service.namespace"] == project]
            assert [s["name"] for s in mine] == [f"request of {project}"]
    finally:
        receiver.stop()


# --- R-013: sent at request time only ---------------------------------------


SDK_TIMER_THREADS = ("OtelPeriodicExportingMetricReader", "OtelBatchSpanRecordProcessor")


def sdk_timer_threads() -> list[str]:
    return [
        t.name
        for t in threading.enumerate()
        if t.name.startswith(("Otel", "OtelBatch", "OtelPeriodic"))
    ]


def test_r013_nothing_is_sent_without_a_request(store, monkeypatch):
    """C002-9: telemetry produced outside a request is held, never sent on its own."""
    point_at(monkeypatch, store.url)
    telemetry.setup("ask-boris", "api")
    telemetry.get_meter().create_counter("portfolio.test.startup").add(1)
    telemetry.get_logger("startup").info("starting up")
    time.sleep(3)
    assert store.records() == []
    assert sdk_timer_threads() == []


def test_r013_nothing_is_sent_after_the_flush(store, monkeypatch):
    """C002-9: after the flush nothing more arrives, idle longer than the SDK timers."""
    point_at(monkeypatch, store.url)
    telemetry.setup("ask-boris", "api")
    sockets = open_sockets()
    with telemetry.request("GET /ask"):
        telemetry.get_logger("x").info("hello")
    after_flush = len(store.records())
    assert after_flush >= 3
    time.sleep(6)  # longer than the batch processors' 5 s default
    assert len(store.records()) == after_flush
    assert sdk_timer_threads() == []
    assert send_threads() == []  # no helper thread outlives the flush
    assert open_sockets() == sockets  # and no connection stays open


def test_r013_all_telemetry_of_a_request_arrives_within_the_budget(store, monkeypatch):
    """C002-9, C002-10: everything arrives within 1 second after the request ends."""
    point_at(monkeypatch, store.url)
    telemetry.setup("ask-boris", "api")
    with telemetry.request("GET /ask"):
        telemetry.get_logger("x").info("hello")
        ended = time.monotonic()
    arrivals = [r["t_mono"] for r in store.records()]
    assert len(arrivals) >= 3
    assert all(ended - 0.1 <= a <= ended + BUDGET + SLACK for a in arrivals)


def test_r013_no_timer_based_reader_or_processor(store, monkeypatch):
    """C002-9: no periodic reader and no batch processors are configured."""
    point_at(monkeypatch, store.url)
    telemetry.setup("ask-boris", "api")
    kinds = telemetry._debug_component_names()
    assert not any("Periodic" in k or "Batch" in k for k in kinds), kinds


def test_r013_telemetry_held_outside_a_request_goes_with_the_next_flush(store, monkeypatch):
    """C002-9: held data is sent with the next flush."""
    point_at(monkeypatch, store.url)
    telemetry.setup("ask-boris", "api")
    telemetry.get_logger("startup").info("starting up")
    one_request()
    assert "starting up" in [entry["body"] for entry in items(store.records(), "logs")]


# --- R-014: a telemetry failure does not fail the request -------------------


def handle_request() -> str:
    with telemetry.request("GET /ask"):
        telemetry.get_logger("x").info("work")
        return "the normal answer"


def timed(fn):
    start = time.monotonic()
    result = fn()
    return result, time.monotonic() - start


def test_r014_request_completes_when_store_is_down(monkeypatch):
    """C002-11: an unreachable store does not change the answer or raise."""
    point_at(monkeypatch, f"http://127.0.0.1:{closed_port()}")
    telemetry.setup("ask-boris", "api")
    answer, elapsed = timed(handle_request)
    assert answer == "the normal answer"
    assert elapsed <= 0.5  # refused at once: no waiting, no retry


@pytest.mark.parametrize("status", [400, 401, 429, 500, 503])
def test_r014_request_completes_when_store_refuses(status, store, monkeypatch):
    """C002-11: a refusal is swallowed."""
    store.status = status
    point_at(monkeypatch, store.url)
    telemetry.setup("ask-boris", "api")
    answer, _ = timed(handle_request)
    assert answer == "the normal answer"


def test_r014_request_completes_when_the_address_does_not_resolve(monkeypatch):
    """C002-11: a name that does not resolve is swallowed too."""
    point_at(monkeypatch, "http://store.invalid:4318")
    telemetry.setup("ask-boris", "api")
    answer, elapsed = timed(handle_request)
    assert answer == "the normal answer"
    assert elapsed <= BUDGET + SLACK


def test_r014_an_exception_in_the_request_still_propagates(store, monkeypatch):
    """The wrapper reports the failure and does not swallow the caller's own exception."""
    point_at(monkeypatch, store.url)
    telemetry.setup("ask-boris", "api")
    with pytest.raises(ZeroDivisionError):
        with telemetry.request("GET /boom"):
            _ = 1 / 0
    span = items(store.records(), "spans")[0]
    assert span["status"]["code"] == 2  # STATUS_CODE_ERROR


def test_r014_request_at_most_one_second_slower(store, monkeypatch):
    """C002-10: with a store that answers after 5 s, the request is at most 1 s slower."""
    point_at(monkeypatch, store.url)
    telemetry.setup("ask-boris", "api")
    handle_request()  # warm up
    _, normal = timed(handle_request)
    store.delay = 5
    answer, slow = timed(handle_request)
    assert answer == "the normal answer"
    assert slow - normal <= BUDGET + SLACK
    assert slow >= BUDGET - 0.1  # the budget is used when the store is slow


def test_r014_the_three_exports_share_one_budget(store, monkeypatch):
    """C002-10: concurrent, one budget of 1 s in total, not 1 s each."""
    store.delay = 5
    point_at(monkeypatch, store.url)
    telemetry.setup("ask-boris", "api")
    _, elapsed = timed(handle_request)
    assert elapsed <= BUDGET + SLACK
    wait_for(lambda: {r["signal"] for r in store.records()} == {"traces", "metrics", "logs"})
    arrivals = [r["t_mono"] for r in store.records()]
    assert max(arrivals) - min(arrivals) < 0.5  # all three were started together


def test_r014_exports_are_not_retried(store, monkeypatch):
    """C002-10: one attempt per signal, even when the store says try again."""
    store.status = 503
    point_at(monkeypatch, store.url)
    telemetry.setup("ask-boris", "api")
    handle_request()
    time.sleep(2.5)  # the SDK would have retried within this time
    counts = {s: len(by_signal(store.records(), s)) for s in ("traces", "metrics", "logs")}
    assert counts == {"traces": 1, "metrics": 1, "logs": 1}


def test_r014_unaccepted_telemetry_is_dropped_not_resent(store, monkeypatch):
    """C002-10: what the store has not accepted is dropped; a later flush does not carry it."""
    point_at(monkeypatch, store.url)
    telemetry.setup("ask-boris", "api")
    store.delay = 3
    with telemetry.request("first request"):
        telemetry.get_logger("x").info("first log")
    store.delay = 0
    with telemetry.request("second request"):
        telemetry.get_logger("x").info("second log")
    time.sleep(3.2)  # until the slow answers to the first flush would have come back
    records = store.records()
    spans = [s["name"] for s in items(records, "spans")]
    logs = [entry["body"] for entry in items(records, "logs")]
    assert spans.count("first request") == 1  # sent once, at the first flush, never again
    assert logs.count("first log") == 1
    second = [r for r in records if r["t_mono"] > records[0]["t_mono"] + 0.5]
    assert second, "the second flush arrived"
    for r in second:
        assert "first request" not in [s["name"] for s in r["spans"]]
        assert "first log" not in [entry["body"] for entry in r["logs"]]


def test_r014_data_for_a_down_store_is_not_sent_when_it_returns(tmp_path, monkeypatch):
    """C002-10: telemetry dropped while the store was down never arrives later."""
    port = closed_port()
    point_at(monkeypatch, f"http://127.0.0.1:{port}")
    telemetry.setup("ask-boris", "api")
    one_request("while the store is down")
    receiver = OtlpReceiver(tmp_path / "back.jsonl", port=port).start()
    try:
        one_request("after the store is back")
        names = [s["name"] for s in items(receiver.records(), "spans")]
        assert names == ["after the store is back"]
    finally:
        receiver.stop()


def test_r014_flush_never_raises(monkeypatch):
    """C002-11: even a malformed address does not raise into the caller."""
    point_at(monkeypatch, "not a url at all")
    telemetry.setup("ask-boris", "api")
    assert handle_request() == "the normal answer"
    telemetry.flush()


# --- R-029: peak memory ------------------------------------------------------


def test_r029_peak_memory_is_recorded(store, monkeypatch):
    """C002-17: a gauge in bytes, named portfolio.process.memory.peak, at each flush."""
    point_at(monkeypatch, store.url)
    telemetry.setup("ask-boris", "api")
    one_request()
    one_request()
    peaks = [
        m for m in items(store.records(), "metrics") if m["name"] == "portfolio.process.memory.peak"
    ]
    assert len(peaks) == 2  # one per flush
    for metric in peaks:
        assert metric["unit"] == "By"
        assert metric["type"] == "gauge"
        assert len(metric["points"]) == 1
    value = peaks[-1]["points"][0]["value"]
    # Read from the operating system, not estimated: it cannot be below the
    # current resident size and a Python process is always over a megabyte.
    assert value > 1_000_000
    kib_or_bytes = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    expected = kib_or_bytes if sys.platform == "darwin" else kib_or_bytes * 1024
    assert value <= expected * 1.05 + 1_000_000


def test_r029_peak_memory_follows_a_real_allocation(store, monkeypatch):
    """C002-17: a larger peak after the process really used more memory."""
    point_at(monkeypatch, store.url)
    telemetry.setup("ask-boris", "api")
    one_request()
    before = [m for m in items(store.records(), "metrics") if "memory" in m["name"]][-1]
    # The peak is a high-water mark, so a process that used more memory earlier
    # (the whole suite shares one) must first climb back to it: the ballast is
    # 120 MiB above the current resident size, not above the old peak.
    try:
        with open("/proc/self/statm") as statm:
            resident = int(statm.read().split()[1]) * os.sysconf("SC_PAGE_SIZE")
    except (OSError, ValueError):
        resident = before["points"][0]["value"]
    gap = max(0, before["points"][0]["value"] - resident)
    ballast = bytearray(gap + 120 * 1024 * 1024)
    ballast[::4096] = b"x" * len(ballast[::4096])  # touch the pages so they are resident
    one_request()
    after = [m for m in items(store.records(), "metrics") if "memory" in m["name"]][-1]
    del ballast
    assert after["points"][0]["value"] >= before["points"][0]["value"] + 100 * 1024 * 1024


# --- R-042: no key in telemetry ----------------------------------------------


def test_r042_key_value_never_appears(store, monkeypatch, capsys):
    """C002-3, C002-14: key values are found nowhere in what arrived."""
    store_token = MARKER_KEY + "-store"
    env_key = MARKER_KEY + "-env"
    added_key = MARKER_KEY + "-added"
    point_at(monkeypatch, store.url, token="Bearer " + store_token)
    monkeypatch.setenv("PORTFOLIO_PROVIDER_API_KEY", env_key)
    telemetry.setup("ask-boris", "api")
    telemetry.add_secret(added_key)
    meter = telemetry.get_meter()
    counter = meter.create_counter("portfolio.test.calls")
    log = telemetry.get_logger("ask_boris.api")
    with pytest.raises(RuntimeError):
        with telemetry.request(f"GET /ask?key={env_key}") as span:
            span.set_attribute("note", f"called with {store_token}")
            span.set_attribute("http.request.header.authorization", f"Bearer {added_key}")
            span.set_attribute("http.request.header.cookie", "session=abc")
            span.set_attribute("provider_api_key", "anything")
            span.set_attribute("gen_ai.usage.input_tokens", 812)
            span.add_event("retrying", {"detail": f"key {added_key}"})
            counter.add(1, {"who": env_key})
            log.info("calling with %s", added_key, extra={"auth_token": "x", "ok": env_key})
            log.error("failed using " + store_token)
            raise RuntimeError(f"upstream refused {env_key}")
    raw = "\n".join(line for line in store.out.read_text().splitlines())
    for key in (store_token, env_key, added_key):
        assert key not in raw
    shown = capsys.readouterr()
    assert MARKER_KEY not in shown.out + shown.err
    # The filter is not over-eager: ordinary names and values survive, and the
    # store still got its write token in the header.
    spans = items(store.records(), "spans")
    assert spans[0]["attributes"]["gen_ai.usage.input_tokens"] == 812
    assert "http.request.header.authorization" not in spans[0]["attributes"]
    assert "http.request.header.cookie" not in spans[0]["attributes"]
    assert all(r["authorization"] == "PRESENT" for r in store.records())


def test_r042_key_in_resource_attribute_value_is_masked(store, monkeypatch):
    """C002-14: resource attributes are covered too."""
    point_at(monkeypatch, store.url)
    monkeypatch.setenv("SOME_SECRET", MARKER_KEY)
    telemetry.setup("ask-boris", MARKER_KEY + "-svc")
    one_request()
    assert MARKER_KEY not in store.out.read_text()


# --- R-053: a visitor's address is not kept -----------------------------------


ADDRESS_ATTRIBUTES = (
    "client.address",
    "client.port",
    "network.peer.address",
    "network.peer.port",
    "http.request.header.forwarded",
    "http.request.header.x-forwarded-for",
    "http.request.header.x-real-ip",
    "http.client_ip",
    "net.peer.ip",
    "net.sock.peer.addr",
    "net.sock.peer.port",
    "net.peer.port",
    "net.peer.name",
)


def test_r053_client_address_never_appears(store, monkeypatch):
    """C002-15: no address attribute, forwarding header or host-set header reaches the store."""
    point_at(monkeypatch, store.url)
    telemetry.setup("ask-boris", "api", client_address_headers=["X-Visitor-Address"])
    meter = telemetry.get_meter()
    counter = meter.create_counter("portfolio.test.calls")
    log = telemetry.get_logger("ask_boris.api")
    incoming = {
        "X-Forwarded-For": MARKER_ADDRESS,
        "Forwarded": f"for={MARKER_ADDRESS}",
        "X-Real-IP": MARKER_ADDRESS,
        "X-Visitor-Address": MARKER_ADDRESS,
    }
    with telemetry.request("GET /ask", headers=incoming) as span:
        for name in ADDRESS_ATTRIBUTES:
            span.set_attribute(name, MARKER_ADDRESS)
        span.set_attribute("http.request.header.x-visitor-address", MARKER_ADDRESS)
        span.set_attribute("http.route", "/ask")
        counter.add(1, {"client.address": MARKER_ADDRESS, "http.route": "/ask"})
        log.info(
            "served",
            extra={"client.address": MARKER_ADDRESS, "network.peer.address": MARKER_ADDRESS},
        )
        span.add_event("seen", {"client.address": MARKER_ADDRESS})
    assert MARKER_ADDRESS not in store.out.read_text()
    spans = items(store.records(), "spans")
    assert spans[0]["attributes"] == {"http.route": "/ask"}  # the rest is kept
    point = [m for m in items(store.records(), "metrics") if m["name"] == "portfolio.test.calls"][0]
    assert point["points"][0]["attributes"] == {"http.route": "/ask"}


def test_r053_incoming_headers_are_not_recorded(store, monkeypatch):
    """C002-15: the wrapper reads trace context from the headers and nothing else."""
    point_at(monkeypatch, store.url)
    telemetry.setup("ask-boris", "api")
    with telemetry.request(
        "GET /ask", headers={"X-Forwarded-For": MARKER_ADDRESS, "Cookie": "a=b"}
    ):
        pass
    text = store.out.read_text()
    assert MARKER_ADDRESS not in text
    assert "a=b" not in text
