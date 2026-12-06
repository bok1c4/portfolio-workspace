"""Tests of a real run from a loaded eval set to its verdict, its exit
status and, on `main`, its result file (R-014, R-020, R-022 to R-024,
R-026, R-027, R-030, R-037, R-042, R-045). Standard library only: the fake
project stands in for a feature, and no model is called.
"""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from pathlib import Path

from portfolio_evals import ending, realrun, result, schema, usagefile
from portfolio_evals.evalset import Loaded
from portfolio_evals.status import ExitStatus
from tests.fake_project import entry
from tests.test_result import IDENTITY
from tests.test_checks_judged import Generate
from tests.test_judges import JUDGE_A, JUDGE_B, Results
from tests.test_judges import FAMILIES as JUDGE_FAMILIES
from tests.test_runner import ENTRY, case, eval_set

REFUSALS = ((entry.FakeRefusal, "no_capacity"),)
POINTS = {
    "answer": {"callable": f"{ENTRY}:answer", "kind": "answer"},
    "spend": {"callable": f"{ENTRY}:spend", "kind": "answer"},
    "stuck": {"callable": f"{ENTRY}:stuck", "kind": "answer"},
}
PREPARE = {"callable": f"{ENTRY}:prepare", "max_units": 10}

GOOD = case("answers", "Which language?", checks=("outcome_is", "has_citation"))
BAD = case("weather", "weather?")  # declined, so outcome_is fails


def spending(case_id):
    return case(case_id, "q?", entry_point="spend")


class ARun(unittest.TestCase):
    def setUp(self) -> None:
        entry.RECEIVED.clear()
        entry.PREPARED.clear()
        entry.SPENDING.clear()
        self._tmp = tempfile.TemporaryDirectory()
        self.folder = Path(self._tmp.name) / "out"
        self.out = io.StringIO()
        self.left: list[int] = []

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def run_it(self, *cases, on_main=True, environment="development", prepare=None,
               deadline=None, without_case=()):
        loaded = Loaded(eval_set(*cases, entry_points=POINTS, prepare=prepare),
                        tuple(without_case))
        return realrun.run(
            loaded, deadline or ending.Deadline(),
            environment=environment,
            identity=IDENTITY if on_main else None,
            folder=self.folder if on_main else None,
            refusals=REFUSALS, out=self.out, leave=self.left.append,
        )

    def written(self) -> dict:
        files = sorted(p.name for p in self.folder.iterdir())
        # One result, and beside it the usage the run kept while it ran (R-020).
        self.assertEqual(files, [result.FILE_NAME, usagefile.FILE_NAME])
        document = json.loads((self.folder / result.FILE_NAME).read_text())
        self.assertEqual(schema.faults(document), [])
        return document

    def did_not_finish(self, reason: str) -> dict:
        document = self.written()
        self.assertEqual(document["verdict"], "did_not_finish")
        self.assertEqual(document["reason"], reason)
        for field in ("cases", "requirements", "checks"):
            self.assertNotIn(field, document)
        return document


class AFinishedRun(ARun):
    def test_r024_r027_a_run_that_passed_ends_0_and_leaves_a_result(self) -> None:
        status = self.run_it(GOOD, without_case=("R-003",))
        self.assertIs(status, ExitStatus.PASSED)
        document = self.written()
        self.assertEqual(document["verdict"], "passed")
        self.assertEqual(document["id"], result.run_id(IDENTITY))
        self.assertEqual(document["requirements_without_case"], ["R-003"])
        self.assertEqual(len(entry.RECEIVED), 1)
        self.assertIn("passed", self.out.getvalue())

    def test_r024_r027_a_run_that_failed_ends_1_and_names_the_requirement(self) -> None:
        status = self.run_it(GOOD, BAD)
        self.assertIs(status, ExitStatus.FAILED)
        self.assertEqual(self.written()["verdict"], "failed")
        said = self.out.getvalue()
        self.assertIn("R-001", said)
        self.assertIn("weather", said)
        self.assertIn("outcome_is", said)

    def test_r007_r042_a_case_that_raised_is_named_by_the_kind_of_error_only(self) -> None:
        status = self.run_it(GOOD, case("crashes", "crash?"))
        self.assertIs(status, ExitStatus.FAILED)
        said = self.out.getvalue()
        self.assertIn("RuntimeError", said)
        self.assertNotIn("MARKER", said)
        self.assertNotIn("MARKER", (self.folder / result.FILE_NAME).read_text())

    def test_r037_a_run_that_is_not_on_main_gets_its_verdict_and_writes_no_file(self) -> None:
        self.assertIs(self.run_it(GOOD, on_main=False), ExitStatus.PASSED)
        self.assertIs(self.run_it(GOOD, BAD, on_main=False), ExitStatus.FAILED)
        self.assertFalse(self.folder.exists())
        self.assertIn("No result file was written", self.out.getvalue())

    def test_r037_who_the_run_is_and_where_its_file_goes_are_given_together(self) -> None:
        loaded = Loaded(eval_set(GOOD, entry_points=POINTS), ())
        for identity, folder in ((IDENTITY, None), (None, self.folder)):
            with self.assertRaises(ValueError):
                realrun.run(loaded, ending.Deadline(), environment="development",
                            identity=identity, folder=folder, refusals=REFUSALS, out=self.out)
        self.assertEqual(entry.RECEIVED, [])


class ChecksThatSpendNothing(ARun):
    def test_r026_outside_development_the_run_ends_before_any_call(self) -> None:
        for environment in ("production", "", None, "Development"):
            with self.subTest(environment=environment):
                entry.PREPARE = lambda: {"calls": []}
                status = self.run_it(GOOD, environment=environment, on_main=False,
                                     prepare=PREPARE)
                self.assertIs(status, ExitStatus.DID_NOT_FINISH)
                self.assertEqual(entry.RECEIVED, [])
                self.assertEqual(entry.PREPARED, [])

    def test_r026_r027_on_main_it_leaves_a_result_with_that_reason(self) -> None:
        self.assertIs(self.run_it(GOOD, environment="production"), ExitStatus.DID_NOT_FINISH)
        document = self.did_not_finish("wrong_environment")
        self.assertEqual(document["usage"]["workers_ai_units"], 0)
        self.assertIn("not started in development", self.out.getvalue())

    def test_r014_a_judged_check_with_no_verified_judge_ends_before_any_call(self) -> None:
        judged = case("judged", "Which language?",
                      checks=("outcome_is", "supported_by_sources"))
        entry.PREPARE = lambda: {"calls": []}
        status = self.run_it(GOOD, judged, prepare=PREPARE)
        self.assertIs(status, ExitStatus.DID_NOT_FINISH)
        self.did_not_finish("judge_not_verified")
        self.assertEqual(entry.RECEIVED, [])
        self.assertEqual(entry.PREPARED, [])

    def test_r014_fixed_checks_alone_need_no_judge(self) -> None:
        self.assertIs(self.run_it(GOOD), ExitStatus.PASSED)


POINTED = {"outcome": "answered", "reference_points": ["Go"]}
JUDGED = case("judged", "Which language?",
              checks=("outcome_is", "supported_by_sources", "states_reference_points"),
              expected=POINTED)


class AJudgedRun(ARun):
    """A run whose eval set has judged checks, with a results root holding
    the judges' measurements (T-16; R-013, R-014). The library's `generate`
    is replaced by a stand-in, so no model is called."""

    def setUp(self) -> None:
        super().setUp()
        self.results = Results()
        self.addCleanup(self.results.close)
        self.generate = Generate(json.dumps({"verdict": "pass", "reason": "It says Go."}))

    def run_judged(self, *cases, candidates=(JUDGE_B,), on_main=True):
        loaded = Loaded(eval_set(*cases, entry_points=POINTS), ())
        return realrun.run(
            loaded, ending.Deadline(), environment="development",
            identity=IDENTITY if on_main else None, folder=self.folder if on_main else None,
            refusals=REFUSALS, out=self.out, leave=self.left.append,
            families=JUDGE_FAMILIES, results_root=self.results.root, candidates=candidates,
            generate=self.generate,
        )

    def measure_both(self, judge=JUDGE_B) -> list[str]:
        return [self.results.measured(judge, check=check, agreed=19)
                for check in ("supported_by_sources", "states_reference_points")]

    def test_r013_r014_r028_a_verified_judge_judges_and_the_result_shows_its_agreement(
        self,
    ) -> None:
        measured = self.measure_both()
        self.assertIs(self.run_judged(JUDGED), ExitStatus.PASSED)
        document = self.written()
        self.assertEqual([a["run_id"] for a in document["judges"]], measured)
        self.assertEqual([a["check"] for a in document["judges"]],
                         ["supported_by_sources", "states_reference_points"])
        judged_checks = [c for c in document["cases"][0]["checks"] if c["kind"] == "judged"]
        self.assertEqual([c["judged_by"]["model"] for c in judged_checks],
                         ["example/judge", "example/judge"])
        self.assertEqual([a["model"] for a in self.generate.asked], [JUDGE_B, JUDGE_B])

    def test_r011_a_fail_from_the_judge_fails_the_run(self) -> None:
        self.measure_both()
        self.generate.text = json.dumps({"verdict": "fail", "reason": "Not stated."})
        self.assertIs(self.run_judged(JUDGED), ExitStatus.FAILED)
        self.assertIn("supported_by_sources", self.out.getvalue())

    def test_r014_one_judged_check_without_a_verified_judge_ends_before_any_call(self) -> None:
        self.results.measured(JUDGE_B, check="supported_by_sources", agreed=20)
        entry.PREPARE = lambda: {"calls": []}
        loaded = Loaded(eval_set(JUDGED, entry_points=POINTS, prepare=PREPARE), ())
        status = realrun.run(loaded, ending.Deadline(), environment="development",
                             identity=IDENTITY, folder=self.folder, refusals=REFUSALS,
                             out=self.out, leave=self.left.append, families=JUDGE_FAMILIES,
                             results_root=self.results.root, candidates=(JUDGE_B,),
                             generate=self.generate)
        self.assertIs(status, ExitStatus.DID_NOT_FINISH)
        self.did_not_finish("judge_not_verified")
        self.assertIn("states_reference_points", self.out.getvalue())
        self.assertEqual((entry.RECEIVED, entry.PREPARED, self.generate.asked), ([], [], []))

    def test_r013_a_case_answered_by_every_verified_judges_family_ends_the_run(self) -> None:
        # The fake project's answers come from `workers-ai/example-model`,
        # family A, and the only verified judge is of family A too.
        self.measure_both(JUDGE_A)
        self.assertIs(self.run_judged(JUDGED, candidates=(JUDGE_A,)),
                      ExitStatus.DID_NOT_FINISH)
        self.did_not_finish("no_judge_of_other_family")
        self.assertEqual(self.generate.asked, [])

    def test_r013_the_judge_of_the_other_family_is_chosen(self) -> None:
        self.measure_both(JUDGE_A)
        self.measure_both(JUDGE_B)
        self.assertIs(self.run_judged(JUDGED, candidates=(JUDGE_A, JUDGE_B)), ExitStatus.PASSED)
        self.assertEqual({a["model"] for a in self.generate.asked}, {JUDGE_B})

    def test_r013_a_model_of_unknown_family_ends_the_run_when_its_case_is_reached(
        self,
    ) -> None:
        self.measure_both()
        unknown = case("unknown", "q?", entry_point="spend",
                       checks=("outcome_is", "supported_by_sources"))
        entry.SPENDING[:] = [[dict(entry.call_using(1), model="not-listed")]]
        self.assertIs(self.run_judged(JUDGED, unknown), ExitStatus.DID_NOT_FINISH)
        self.did_not_finish("unknown_model_family")
        # The first case was judged before the second was reached.
        self.assertEqual(len(self.generate.asked), 2)

    def test_r011_an_unreadable_answer_ends_the_run_with_the_call_counted(self) -> None:
        self.measure_both()
        self.generate.text = "It passes, I think."
        self.assertIs(self.run_judged(JUDGED), ExitStatus.DID_NOT_FINISH)
        document = self.did_not_finish("judge_answer_unreadable")
        self.assertEqual(document["usage"]["openrouter_requests"], 1)

    def test_r037_not_on_main_a_judged_run_gets_its_verdict_and_writes_no_file(self) -> None:
        self.measure_both()
        self.assertIs(self.run_judged(JUDGED, on_main=False), ExitStatus.PASSED)
        self.assertFalse(self.folder.exists())


class WhatEndsARunEarly(ARun):
    def test_r022_r030_a_refusal_ends_the_run_with_its_reason_and_no_score(self) -> None:
        status = self.run_it(GOOD, case("refused", "refused?"), GOOD | {"id": "never"})
        self.assertIs(status, ExitStatus.DID_NOT_FINISH)
        self.did_not_finish("no_capacity")
        self.assertEqual(len(entry.RECEIVED), 2)

    def test_r020_a_limit_reached_with_cases_left_ends_the_run(self) -> None:
        entry.SPENDING[:] = [[entry.call_using(1000)], [entry.call_using(1)]]
        status = self.run_it(spending("a"), spending("b"))
        self.assertIs(status, ExitStatus.DID_NOT_FINISH)
        document = self.did_not_finish("run_allowance_used")
        self.assertEqual(document["usage"]["workers_ai_units"], 1000)
        self.assertEqual(len(entry.RECEIVED), 1)

    def test_r020_a_last_case_that_crosses_the_limit_gets_no_verdict(self) -> None:
        entry.SPENDING[:] = [[entry.call_using(999)], [entry.call_using(2)]]
        status = self.run_it(spending("a"), spending("b"))
        self.assertIs(status, ExitStatus.DID_NOT_FINISH)
        self.assertEqual(self.did_not_finish("run_allowance_used")["usage"]["workers_ai_units"],
                         1001)

    def test_r020_a_last_case_that_only_reaches_the_limit_is_a_finished_run(self) -> None:
        entry.SPENDING[:] = [[entry.call_using(999)], [entry.call_using(1)]]
        self.assertIs(self.run_it(spending("a"), spending("b")), ExitStatus.PASSED)
        self.assertEqual(self.written()["usage"]["workers_ai_units"], 1000)

    def test_r020_usage_that_no_call_reported_ends_the_run_as_a_lower_bound(self) -> None:
        entry.SPENDING[:] = [[entry.call_using(None)]]
        self.assertIs(self.run_it(spending("a")), ExitStatus.DID_NOT_FINISH)
        self.assertIs(self.did_not_finish("usage_unknown")["usage"]["lower_bound"], True)

    def test_r045_a_failed_preparation_ends_the_run_before_any_case(self) -> None:
        def fails():
            raise RuntimeError("MARKER-do-not-print")

        entry.PREPARE = fails
        self.assertIs(self.run_it(GOOD, prepare=PREPARE), ExitStatus.DID_NOT_FINISH)
        self.did_not_finish("preparation_failed")
        self.assertEqual(entry.RECEIVED, [])
        self.assertIn("RuntimeError", self.out.getvalue())
        self.assertNotIn("MARKER", self.out.getvalue())

    def test_r045_the_preparations_use_is_shown_apart(self) -> None:
        entry.PREPARE = lambda: {"calls": [entry.call_using(4, kind="embedding")]}
        self.assertIs(self.run_it(GOOD, prepare=PREPARE), ExitStatus.PASSED)
        usage = self.written()["usage"]
        self.assertEqual(usage["preparation_workers_ai_units"], 4)
        self.assertEqual(usage["workers_ai_units"], 3.0)  # the two calls of `answer`

    def test_r023_a_deadline_that_passed_between_cases_ends_the_run(self) -> None:
        clock = iter([0.0, 0.0, 0.0, 5.0, 5.0, 5.0, 5.0, 5.0, 5.0, 5.0])
        deadline = ending.Deadline(1.0, clock=lambda: next(clock, 5.0))
        self.assertIs(self.run_it(GOOD, GOOD | {"id": "second"}, deadline=deadline),
                      ExitStatus.DID_NOT_FINISH)
        self.did_not_finish("time_limit")

    def test_r023_r027_stuck_inside_a_call_the_watchdog_writes_the_one_result(self) -> None:
        entry.STUCK[0] = 0.4
        status = self.run_it(case("stuck", "q?", entry_point="stuck"),
                             deadline=ending.Deadline(0.05))
        # `leave` ends the process in a real run; here it only records.
        self.assertEqual(self.left, [ExitStatus.DID_NOT_FINISH.value])
        self.assertIs(status, ExitStatus.DID_NOT_FINISH)
        self.did_not_finish("time_limit")

    def test_r023_not_on_main_the_watchdog_still_ends_the_run_and_writes_nothing(self) -> None:
        entry.STUCK[0] = 0.4
        status = self.run_it(case("stuck", "q?", entry_point="stuck"),
                             deadline=ending.Deadline(0.05), on_main=False)
        self.assertEqual(self.left, [ExitStatus.DID_NOT_FINISH.value])
        self.assertIs(status, ExitStatus.DID_NOT_FINISH)
        self.assertFalse(self.folder.exists())

    def test_r024_a_run_that_ended_in_time_is_not_ended_by_the_watchdog(self) -> None:
        self.assertIs(self.run_it(GOOD), ExitStatus.PASSED)
        self.assertEqual(self.left, [])


if __name__ == "__main__":
    unittest.main()
