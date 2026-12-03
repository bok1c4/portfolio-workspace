"""Shared fixtures: a fake store on a local port and a clean environment.

Everything runs against localhost. No data files: every input is built here.
"""

from __future__ import annotations

import socket
import time

import pytest

from portfolio_platform import telemetry
from portfolio_platform_fakes.otlp_receiver import OtlpReceiver

# Marker values. None of them is a real key or address: the address is in the
# documentation range TEST-NET-3 (RFC 5737).
MARKER_KEY = "sk-test-MARKER-5f2c9a41d8e7"
MARKER_ADDRESS = "203.0.113.77"

_OTEL_AND_PLATFORM_VARS = (
    "OTEL_EXPORTER_OTLP_ENDPOINT",
    "OTEL_EXPORTER_OTLP_HEADERS",
    "OTEL_EXPORTER_OTLP_PROTOCOL",
    "OTEL_EXPORTER_OTLP_TRACES_ENDPOINT",
    "OTEL_EXPORTER_OTLP_METRICS_ENDPOINT",
    "OTEL_EXPORTER_OTLP_LOGS_ENDPOINT",
    "OTEL_EXPORTER_OTLP_TIMEOUT",
    "OTEL_RESOURCE_ATTRIBUTES",
    "OTEL_SERVICE_NAME",
    "OTEL_TRACES_EXPORTER",
    "OTEL_METRICS_EXPORTER",
    "OTEL_LOGS_EXPORTER",
    "OTEL_TRACES_SAMPLER",
    "PLATFORM_ENVIRONMENT",
)


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch):
    for name in _OTEL_AND_PLATFORM_VARS:
        monkeypatch.delenv(name, raising=False)
    yield
    telemetry.shutdown()


@pytest.fixture
def store(tmp_path):
    receiver = OtlpReceiver(tmp_path / "received.jsonl").start()
    yield receiver
    receiver.stop()


@pytest.fixture
def second_store(tmp_path):
    receiver = OtlpReceiver(tmp_path / "second.jsonl").start()
    yield receiver
    receiver.stop()


def closed_port() -> int:
    """A local port nothing listens on (the store is unreachable)."""
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def point_at(monkeypatch, url: str, token: str = "Bearer test-token-0001") -> None:
    monkeypatch.setenv("OTEL_EXPORTER_OTLP_ENDPOINT", url)
    monkeypatch.setenv("OTEL_EXPORTER_OTLP_HEADERS", f"Authorization={token}")
    monkeypatch.setenv("PLATFORM_ENVIRONMENT", "development")


def wait_for(predicate, timeout: float = 3.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.02)
    return predicate()


def items(records: list[dict], kind: str) -> list[dict]:
    """All decoded spans, logs or metrics across the received requests."""
    return [item for record in records for item in record[kind]]


def send_threads() -> list[str]:
    """Live threads of the helper's sends (they must not outlive their flush's deadline)."""
    import threading

    return [t.name for t in threading.enumerate() if t.name == "portfolio-telemetry-flush"]


def open_sockets() -> int:
    """Number of open sockets of this process (Linux), to see that none outlives a flush."""
    import os

    try:
        fds = os.listdir("/proc/self/fd")
    except OSError:
        pytest.skip("needs /proc")
    count = 0
    for fd in fds:
        try:
            if os.readlink(f"/proc/self/fd/{fd}").startswith("socket:"):
                count += 1
        except OSError:
            pass
    return count


def start_process(out, *extra):
    """The fake receiver as its own process. Returns (process, port)."""
    import subprocess
    import sys

    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "portfolio_platform_fakes.otlp_receiver",
            "--port",
            "0",
            "--out",
            str(out),
            *extra,
        ],
        stdout=subprocess.PIPE,
        text=True,
    )
    port = int(proc.stdout.readline().split()[-1])
    return proc, port
