"""R-038 where no telemetry can be sent at all (design task T-13). Standard
library only: platform's library is not installed here, which is one of the
ways telemetry can be missing, and a run must not notice.
"""

from __future__ import annotations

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


if __name__ == "__main__":
    unittest.main()
