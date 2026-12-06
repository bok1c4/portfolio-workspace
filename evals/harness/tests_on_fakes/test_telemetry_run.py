"""R-038 through platform's telemetry helper, against platform's fake
receiver (design task T-13; C-002). No key, no network beyond this machine.
"""

from __future__ import annotations

import io
import json
import os
import socket
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from portfolio_platform import telemetry as platform_telemetry
from portfolio_platform_fakes.otlp_receiver import OtlpReceiver

from portfolio_evals import ending, evalset, realrun, telemetry
from portfolio_evals.evalset import Loaded
from portfolio_evals.status import ExitStatus

PREPARED: list = []


def answer(input):  # noqa: A002 - the contract's word
    if "crash" in input["question"]:
        raise RuntimeError("MARKER-do-not-send")
    outcome = "declined" if "weather" in input["question"] else "answered"
    return {"outcome": outcome, "text": "An answer.", "citations": [], "calls": []}


def prepare():
    PREPARED.append(1)
    return {"calls": []}


def loaded(*questions: str, prepared: bool = False) -> Loaded:
    data = {
        "schema_version": 1,
        "project": "example",
        "entry_points": {"answer": {"callable": f"{__name__}:answer", "kind": "answer"}},
        "thresholds": {"R-001": {"min_passed": len(questions), "of": len(questions)}},
        "cases": [{"id": f"case-{n}", "requirements": ["R-001"], "entry_point": "answer",
                   "material": "synthetic", "input": {"question": q},
                   "expected": {"outcome": "answered"}, "checks": ["outcome_is"]}
                  for n, q in enumerate(questions)],
    }
    if prepared:
        data["prepare"] = {"callable": f"{__name__}:prepare", "max_units": 1}
    return Loaded(evalset.check(data), ())


def run(eval_set: Loaded) -> ExitStatus:
    return realrun.run(eval_set, ending.Deadline(), environment="development",
                       out=io.StringIO(), leave=lambda status: None)


def closed_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


class _AgainstAStore(unittest.TestCase):
    """Platform's fake receiver, and the variables that point a run at a store."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.addCleanup(platform_telemetry.shutdown)
        self.store = OtlpReceiver(Path(self._tmp.name) / "received.jsonl").start()
        self.addCleanup(self.store.stop)

    def pointed_at(self, url: str | None):
        env = {"PLATFORM_ENVIRONMENT": "development",
               "OTEL_EXPORTER_OTLP_HEADERS": "Authorization=Bearer test-token-0001"}
        if url is not None:
            env["OTEL_EXPORTER_OTLP_ENDPOINT"] = url
        patch = mock.patch.dict(os.environ, env)
        if url is None:
            os.environ.pop("OTEL_EXPORTER_OTLP_ENDPOINT", None)
        return patch

    def spans(self) -> list[dict]:
        return [span for record in self.store.records() for span in record["spans"]]



class ARunReportsItself(_AgainstAStore):
    def test_r038_the_receiver_holds_one_trace_for_each_case_marked_development(self) -> None:
        with self.pointed_at(self.store.url):
            status = run(loaded("Which language?", "And where?", "weather?"))
        self.assertIs(status, ExitStatus.FAILED)
        spans = self.spans()
        self.assertEqual(len(spans), 3)
        self.assertEqual(len({span["trace_id"] for span in spans}), 3)
        self.assertEqual(sorted(span["attributes"][telemetry.CASE] for span in spans),
                         ["case-0", "case-1", "case-2"])
        for span in spans:
            self.assertEqual(span["name"], telemetry.CASE_UNIT)
            self.assertEqual(span["attributes"][telemetry.EVALUATED_PROJECT], "example")
            resource = span["resource"]
            self.assertEqual(resource["deployment.environment.name"], "development")
            self.assertEqual(resource["service.namespace"], telemetry.PROJECT)
            self.assertEqual(resource["service.name"], telemetry.SERVICE)

    def test_r038_the_preparation_is_a_unit_of_work_of_its_own(self) -> None:
        with self.pointed_at(self.store.url):
            self.assertIs(run(loaded("Which language?", prepared=True)), ExitStatus.PASSED)
        names = sorted(span["name"] for span in self.spans())
        self.assertEqual(names, sorted([telemetry.CASE_UNIT, telemetry.PREPARATION_UNIT]))
        self.assertEqual(len({span["trace_id"] for span in self.spans()}), 2)

    def test_r038_the_verdict_is_the_same_when_the_store_cannot_be_reached(self) -> None:
        questions = ("Which language?", "weather?")
        with self.pointed_at(self.store.url):
            reached = run(loaded(*questions))
        platform_telemetry.shutdown()
        for url in (f"http://127.0.0.1:{closed_port()}", None, "not an address"):
            with self.subTest(url=url), self.pointed_at(url):
                self.assertIs(run(loaded(*questions)), reached)
                platform_telemetry.shutdown()
        self.assertIs(reached, ExitStatus.FAILED)

    def test_r038_a_store_that_refuses_does_not_change_the_verdict(self) -> None:
        self.store.status = 500
        with self.pointed_at(self.store.url):
            self.assertIs(run(loaded("Which language?")), ExitStatus.PASSED)

    def test_r042_the_text_of_a_features_error_is_not_sent(self) -> None:
        with self.pointed_at(self.store.url):
            self.assertIs(run(loaded("crash?")), ExitStatus.FAILED)
        self.assertEqual(len(self.spans()), 1)
        self.assertNotIn("MARKER", json.dumps(self.store.records()))

    def test_r038_telemetry_is_forgotten_when_the_run_ends(self) -> None:
        with self.pointed_at(self.store.url):
            run(loaded("Which language?"))
            before = len(self.spans())
            with platform_telemetry.request("after the run"):
                pass
        self.assertEqual(len(self.spans()), before)


class _SilentStore:
    """A store that accepts connections and never reads or answers."""

    def __init__(self) -> None:
        self._server = socket.socket()
        self._server.bind(("127.0.0.1", 0))
        self._server.listen(64)
        self._held: list = []
        self.url = f"http://127.0.0.1:{self._server.getsockname()[1]}"
        threading.Thread(target=self._accept, daemon=True).start()

    def _accept(self) -> None:
        while True:
            try:
                self._held.append(self._server.accept()[0])
            except OSError:
                return

    def stop(self) -> None:
        self._server.close()
        for held in self._held:
            held.close()


class WhatTelemetryCostsARun(_AgainstAStore):
    """R-023 beside R-038: the time a store that does not answer takes
    from a run's 25 minutes. Platform's helper gives each flush one budget
    of 1 second (C002-10), and a unit of work ends with one flush."""

    CASES = 3
    # A store that does not make a run wait must cost clearly less than
    # one that does: under two of the three budgets the silent store
    # costs. The bound is wide on purpose, for a slow machine.
    QUICK = 2.0

    def seconds(self, url: str) -> float:
        with self.pointed_at(url):
            started = time.monotonic()
            status = run(loaded(*["Which language?"] * self.CASES))
            spent = time.monotonic() - started
        platform_telemetry.shutdown()
        self.assertIs(status, ExitStatus.PASSED)
        return spent

    def test_r023_r038_a_store_that_never_answers_costs_one_budget_for_each_case(self) -> None:
        silent = _SilentStore()
        self.addCleanup(silent.stop)
        spent = self.seconds(silent.url)
        budget = platform_telemetry.BUDGET_SECONDS
        self.assertEqual(budget, 1.0)
        # The whole budget for each case, and not more than that.
        self.assertGreater(spent, self.CASES * budget * 0.8)
        self.assertGreater(spent, self.QUICK)
        self.assertLess(spent, self.CASES * (budget + 1.0))

    def test_r023_r038_past_its_allowance_a_run_stops_waiting_for_the_store(self) -> None:
        silent = _SilentStore()
        self.addCleanup(silent.stop)
        cases = 6
        with self.pointed_at(silent.url):
            started = time.monotonic()
            status = realrun.run(
                loaded(*["Which language?"] * cases), ending.Deadline(),
                environment="development", out=io.StringIO(), leave=lambda status: None,
                telemetry=telemetry.start("example", allowance_seconds=1.5))
            spent = time.monotonic() - started
        self.assertIs(status, ExitStatus.PASSED)
        # Two units pass 1.5 seconds; the other four wait for nothing.
        # Without the allowance the six would cost at least 4.8 seconds.
        self.assertGreater(spent, 1.6)
        self.assertLess(spent, 4.5)

    def test_r023_r038_a_store_that_refuses_the_connection_costs_almost_nothing(self) -> None:
        self.assertLess(self.seconds(f"http://127.0.0.1:{closed_port()}"), self.QUICK)

    def test_r023_r038_a_store_that_answers_costs_almost_nothing(self) -> None:
        self.assertLess(self.seconds(self.store.url), self.QUICK)


if __name__ == "__main__":
    unittest.main()
