"""Tests of the usage file (design task T-25; R-020, R-027, R-030): what a
run on `main` leaves of its usage while it runs, so that a job that was cut
off can still be published with what it had used. Standard library only.
"""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from pathlib import Path

from portfolio_evals import allowance, ending, realrun, usagefile
from portfolio_evals.evalset import Loaded
from portfolio_evals.status import ExitStatus
from tests.fake_project import entry
from tests.test_result import IDENTITY
from tests.test_runner import ENTRY, case, eval_set

POINTS = {"look": {"callable": f"{ENTRY}:spend_and_look", "kind": "answer"}}
PREPARE = {"callable": f"{ENTRY}:prepare", "max_units": 10}


class TheMeterTells(unittest.TestCase):
    def test_r020_the_meter_tells_each_time_it_learns_what_a_call_used(self) -> None:
        told: list[float] = []
        meter = allowance.Meter(1000, 5, changed=lambda: told.append(meter.units))
        meter.add([entry.call_using(3)])
        meter.add([entry.call_using(4), entry.call_using(1)])
        meter.calls_may_be_missing()
        self.assertEqual(told, [3, 8, 8])

    def test_r020_calls_that_were_refused_whole_tell_nothing(self) -> None:
        told: list[int] = []
        meter = allowance.Meter(1000, 5, changed=lambda: told.append(1))
        with self.assertRaises(ValueError):
            meter.add([entry.call_using(3), entry.call_using(-1)])
        self.assertEqual(told, [])


class TheFile(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.folder = Path(self._tmp.name) / "out"

    def test_r020_what_was_written_is_what_is_read(self) -> None:
        meter = allowance.Meter(1000, 5)
        meter.add([entry.call_using(3.5), entry.call_using(None),
                   entry.call_using(1, measure="openrouter.request")])
        prepared = allowance.Meter(10)
        prepared.add([entry.call_using(2, kind="embedding")])
        usagefile.write(self.folder, meter, prepared)
        self.assertEqual(sorted(p.name for p in self.folder.iterdir()), [usagefile.FILE_NAME])
        read = usagefile.read(self.folder / usagefile.FILE_NAME)
        self.assertEqual(read, usagefile.Recorded(
            workers_ai_units=7.0, openrouter_requests=1, estimated=True,
            preparation_workers_ai_units=2.0))

    def test_r020_a_later_write_takes_the_place_of_the_earlier(self) -> None:
        meter = allowance.Meter(1000, 5)
        usagefile.write(self.folder, meter, None)
        meter.add([entry.call_using(9)])
        usagefile.write(self.folder, meter, None)
        read = usagefile.read(self.folder / usagefile.FILE_NAME)
        self.assertEqual((read.workers_ai_units, read.preparation_workers_ai_units), (9.0, None))

    def test_r030_a_file_that_is_missing_or_not_a_usage_file_records_nothing(self) -> None:
        path = self.folder / usagefile.FILE_NAME
        self.assertIsNone(usagefile.read(path))
        self.folder.mkdir()
        good = {"usage_file_version": 1, "workers_ai_units": 1.0, "openrouter_requests": 0,
                "estimated": False}
        path.write_text(json.dumps(good))
        self.assertIsNotNone(usagefile.read(path))
        wrong = ["not json", "[]", json.dumps(dict(good, workers_ai_units=-1)),
                 json.dumps(dict(good, workers_ai_units=True)),
                 json.dumps(dict(good, openrouter_requests=1.5)),
                 json.dumps(dict(good, estimated="no")),
                 json.dumps(dict(good, usage_file_version=2)),
                 json.dumps(dict(good, extra="MARKER")),
                 json.dumps(dict(good, preparation_workers_ai_units="x")),
                 json.dumps({k: v for k, v in good.items() if k != "estimated"}),
                 json.dumps(good).replace("1.0", "NaN"),
                 json.dumps(good).replace("1.0", "1e999")]
        for text in wrong:
            with self.subTest(text=text[:40]):
                path.write_text(text)
                self.assertIsNone(usagefile.read(path))


class ARunLeavesItsUsage(unittest.TestCase):
    def setUp(self) -> None:
        entry.RECEIVED.clear()
        entry.SPENDING.clear()
        entry.SEEN.clear()
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.folder = Path(self._tmp.name) / "out"
        entry.LOOK_AT[0] = self.folder / usagefile.FILE_NAME

    def run_it(self, *cases, on_main=True, environment="development", prepare=None):
        loaded = Loaded(eval_set(*cases, entry_points=POINTS, prepare=prepare), ())
        return realrun.run(
            loaded, ending.Deadline(), environment=environment,
            identity=IDENTITY if on_main else None, folder=self.folder if on_main else None,
            refusals=(), out=io.StringIO(), leave=lambda status: None)

    def test_r020_it_is_written_at_the_start_and_after_every_case(self) -> None:
        entry.SPENDING[:] = [[entry.call_using(3)], [entry.call_using(4)]]
        entry.PREPARE = lambda: {"calls": [entry.call_using(2, kind="embedding")]}
        status = self.run_it(case("a", "q?", entry_point="look"),
                             case("b", "q?", entry_point="look"), prepare=PREPARE)
        self.assertIs(status, ExitStatus.PASSED)
        # What each case found in the file while it ran.
        first, second = (usagefile.read_text(text) for text in entry.SEEN)
        self.assertEqual((first.workers_ai_units, first.preparation_workers_ai_units), (0.0, 2.0))
        self.assertEqual(second.workers_ai_units, 3.0)
        after = usagefile.read(self.folder / usagefile.FILE_NAME)
        self.assertEqual(after.workers_ai_units, 7.0)

    def test_r020_it_is_there_before_the_preparation_and_before_any_check(self) -> None:
        seen: list = []

        def looks():
            seen.append(usagefile.read(self.folder / usagefile.FILE_NAME))
            return {"calls": []}

        entry.PREPARE = looks
        entry.SPENDING[:] = [[entry.call_using(1)]]
        self.run_it(case("a", "q?", entry_point="look"), prepare=PREPARE)
        self.assertEqual(seen[0].workers_ai_units, 0.0)
        self.assertIsNone(seen[0].preparation_workers_ai_units)

        self.setUp()
        self.assertIs(self.run_it(case("a", "q?", entry_point="look"),
                                  environment="production"), ExitStatus.DID_NOT_FINISH)
        self.assertEqual(usagefile.read(self.folder / usagefile.FILE_NAME).workers_ai_units, 0.0)

    def test_r020_a_case_that_failed_marks_it_estimated(self) -> None:
        entry.SPENDING[:] = [[entry.call_using(3)], "raise"]
        self.run_it(case("a", "q?", entry_point="look"), case("b", "q?", entry_point="look"))
        after = usagefile.read(self.folder / usagefile.FILE_NAME)
        self.assertEqual((after.workers_ai_units, after.estimated), (3.0, True))

    def test_r037_a_run_that_is_not_on_main_writes_no_usage_file(self) -> None:
        entry.SPENDING[:] = [[entry.call_using(3)]]
        self.assertIs(self.run_it(case("a", "q?", entry_point="look"), on_main=False),
                      ExitStatus.PASSED)
        self.assertFalse(self.folder.exists())


if __name__ == "__main__":
    unittest.main()
