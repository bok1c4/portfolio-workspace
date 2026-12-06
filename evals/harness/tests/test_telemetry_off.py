"""R-038 where no telemetry can be sent at all (design task T-13). Standard
library only: platform's library is not installed here, which is one of the
ways telemetry can be missing, and a run must not notice.
"""

from __future__ import annotations

import contextlib
import io
import unittest

from portfolio_evals import ending, realrun, runner, telemetry
from portfolio_evals.evalset import Loaded
from portfolio_evals.status import ExitStatus
from tests.fake_project import entry
from tests.test_runner import case, eval_set

GOOD = case("answers", "Which language?", checks=("outcome_is", "has_citation"))
BAD = case("weather", "weather?")


class WithoutTelemetry(unittest.TestCase):
    def test_r038_a_reporter_that_cannot_be_set_up_does_nothing_and_raises_nothing(self) -> None:
        reporter = telemetry.start("example")
        with reporter.preparation():
            pass
        with reporter.case(eval_set(GOOD).cases[0]):
            pass
        reporter.close()
        reporter.close()

    def test_r038_the_verdict_is_the_same_without_telemetry(self) -> None:
        for cases, status in (((GOOD,), ExitStatus.PASSED), ((GOOD, BAD), ExitStatus.FAILED)):
            with self.subTest(status=status):
                entry.RECEIVED.clear()
                done = realrun.run(Loaded(eval_set(*cases), ()), ending.Deadline(),
                                   environment="development", refusals=(), out=io.StringIO(),
                                   leave=lambda status: None)
                self.assertIs(done, status)


class AroundEachCase(unittest.TestCase):
    def test_r038_each_case_is_one_unit_of_work_entered_and_left_in_order(self) -> None:
        seen: list[str] = []

        class Around:
            def __init__(self, case_id: str) -> None:
                self.case_id = case_id

            def __enter__(self) -> None:
                seen.append(f"enter {self.case_id} after {len(entry.RECEIVED)} calls")

            def __exit__(self, *error: object) -> None:
                seen.append(f"leave {self.case_id} after {len(entry.RECEIVED)} calls")

        entry.RECEIVED.clear()
        results = runner.run_cases(eval_set(GOOD, case("crashes", "crash?"), BAD),
                                   around=lambda case: Around(case.id))
        self.assertEqual(seen, [
            "enter answers after 0 calls", "leave answers after 1 calls",
            "enter crashes after 1 calls", "leave crashes after 2 calls",
            "enter weather after 2 calls", "leave weather after 3 calls"])
        self.assertEqual([r.passed for r in results], [True, False, False])


class _Helper:
    """Stands in for platform's helper: every unit takes `flush` seconds to end."""

    def __init__(self, clock: list, flush: float) -> None:
        self.clock, self.flush, self.units, self.shut = clock, flush, [], 0

    @contextlib.contextmanager
    def request(self, name, *, kind=None, attributes=None):
        self.units.append(attributes["evals.case"])
        yield
        self.clock[0] += self.flush

    def shutdown(self) -> None:
        self.shut += 1


class TheTimeTelemetryMayCost(unittest.TestCase):
    def reporter(self, flush: float, **kwargs):
        clock = [100.0]
        helper = _Helper(clock, flush)
        return helper, telemetry.Reporter(helper, None, "example", clock=lambda: clock[0],
                                          **kwargs)

    def report(self, reporter, units: int) -> None:
        cases = eval_set(*[case(f"c{n}", "q?") for n in range(units)]).cases
        for one in cases:
            with reporter.case(one):
                pass

    def test_r023_r038_the_allowance_is_15_seconds(self) -> None:
        self.assertEqual(telemetry.TIME_ALLOWANCE_SECONDS, 15.0)

    def test_r023_r038_reporting_stops_once_ending_units_has_cost_more_than_that(self) -> None:
        helper, reporter = self.reporter(flush=1.0)
        self.report(reporter, 40)
        # 15 units cost 15 seconds, which is the allowance; the 16th passes it.
        self.assertEqual(len(helper.units), 16)
        self.assertEqual(helper.units, [f"c{n}" for n in range(16)])

    def test_r038_a_store_that_is_quick_is_reported_to_the_end(self) -> None:
        helper, reporter = self.reporter(flush=0.01)
        self.report(reporter, 40)
        self.assertEqual(len(helper.units), 40)

    def test_r038_one_slow_flush_does_not_stop_the_reporting(self) -> None:
        helper, reporter = self.reporter(flush=0.0)
        helper.flush = 1.0
        self.report(reporter, 1)
        helper.flush = 0.0
        self.report(reporter, 30)
        self.assertEqual(len(helper.units), 31)

    def test_r038_a_reporter_that_stopped_still_forgets_its_configuration(self) -> None:
        helper, reporter = self.reporter(flush=1.0, allowance_seconds=2.0)
        self.report(reporter, 10)
        self.assertEqual(len(helper.units), 3)
        reporter.close()
        reporter.close()
        self.assertEqual(helper.shut, 1)


if __name__ == "__main__":
    unittest.main()
