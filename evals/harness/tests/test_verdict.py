"""Tests of the verdict (design task T-08; R-018, R-019, R-024; C005-11,
C005-12). Standard library only.
"""

from __future__ import annotations

import unittest

from portfolio_evals import verdict
from portfolio_evals.status import ExitStatus
from portfolio_evals.verdict import CaseScore, Threshold, Verdict


def cases_for(requirement: str, passed: int, total: int, must_pass_failed: int = 0):
    """`total` cases naming `requirement`, the first `passed` of them passed.

    The last `must_pass_failed` failed cases are marked "must pass".
    """
    out = []
    for n in range(total):
        ok = n < passed
        must = (not ok) and (total - n) <= must_pass_failed
        out.append(
            CaseScore(
                id=f"{requirement}-{n}", requirements=(requirement,), passed=ok, must_pass=must
            )
        )
    return out


class ACase(unittest.TestCase):
    def test_r018_a_case_passes_when_every_check_passed(self) -> None:
        self.assertIs(verdict.case_passed({"outcome_is": True, "has_citation": True}), True)

    def test_r018_a_case_with_one_failed_check_of_three_is_failed(self) -> None:
        scores = {"outcome_is": True, "has_citation": False, "max_length": True}
        self.assertIs(verdict.case_passed(scores), False)

    def test_r018_the_failed_checks_of_a_case_can_be_named(self) -> None:
        # R-018: "the result shows which check failed".
        scores = {"outcome_is": True, "has_citation": False, "max_length": False}
        self.assertEqual(verdict.failed_checks(scores), ("has_citation", "max_length"))

    def test_r018_a_case_with_no_check_is_never_passed(self) -> None:
        # C005-3 gives every case at least one check; a case without any is a
        # fault of the eval set, not a pass.
        with self.assertRaises(ValueError):
            verdict.case_passed({})


class ARequirement(unittest.TestCase):
    def one(self, cases, min_passed, of):
        (result,) = verdict.score_requirements(cases, {"R-001": Threshold(min_passed, of)})
        return result

    def test_r019_eight_of_ten_passed_meets_a_threshold_of_eight(self) -> None:
        result = self.one(cases_for("R-001", 8, 10), 8, 10)
        self.assertIs(result.met, True)
        self.assertEqual((result.cases, result.passed, result.min_passed), (10, 8, 8))

    def test_r019_seven_of_ten_passed_does_not_meet_it(self) -> None:
        self.assertIs(self.one(cases_for("R-001", 7, 10), 8, 10).met, False)

    def test_r019_a_failed_must_pass_case_means_not_met_whatever_the_count(self) -> None:
        result = self.one(cases_for("R-001", 9, 10, must_pass_failed=1), 8, 10)
        self.assertIs(result.met, False)
        self.assertEqual(result.must_pass_failed, 1)

    def test_r019_a_passed_must_pass_case_changes_nothing(self) -> None:
        cases = cases_for("R-001", 8, 10)
        cases[0] = CaseScore(id="R-001-0", requirements=("R-001",), passed=True, must_pass=True)
        result = self.one(cases, 8, 10)
        self.assertIs(result.met, True)
        self.assertEqual(result.must_pass_failed, 0)

    def test_r019_a_case_naming_two_requirements_counts_for_both(self) -> None:
        # C005-12.
        cases = [
            CaseScore(id="a", requirements=("R-001", "R-002"), passed=True, must_pass=False),
            CaseScore(id="b", requirements=("R-002",), passed=False, must_pass=False),
        ]
        results = verdict.score_requirements(
            cases, {"R-001": Threshold(1, 1), "R-002": Threshold(2, 2)}
        )
        by_id = {r.id: r for r in results}
        self.assertEqual((by_id["R-001"].cases, by_id["R-001"].passed), (1, 1))
        self.assertIs(by_id["R-001"].met, True)
        self.assertEqual((by_id["R-002"].cases, by_id["R-002"].passed), (2, 1))
        self.assertIs(by_id["R-002"].met, False)

    def test_r019_requirements_come_back_in_the_order_of_their_ids(self) -> None:
        cases = cases_for("R-010", 1, 1) + cases_for("R-002", 1, 1)
        results = verdict.score_requirements(
            cases, {"R-010": Threshold(1, 1), "R-002": Threshold(1, 1)}
        )
        self.assertEqual([r.id for r in results], ["R-002", "R-010"])

    def test_r019_a_threshold_whose_count_is_not_the_number_of_cases_is_a_fault(self) -> None:
        # R-019, fourth criterion: "8 of 10" for a requirement nine cases
        # name. The eval set is refused before a run (T-04); the verdict
        # never scores such a requirement.
        with self.assertRaises(ValueError):
            verdict.score_requirements(cases_for("R-001", 9, 9), {"R-001": Threshold(8, 10)})

    def test_r019_a_requirement_with_cases_and_no_threshold_is_a_fault(self) -> None:
        with self.assertRaises(ValueError):
            verdict.score_requirements(cases_for("R-001", 1, 1), {})

    def test_r019_a_threshold_with_no_case_is_a_fault(self) -> None:
        with self.assertRaises(ValueError):
            verdict.score_requirements(
                cases_for("R-001", 1, 1),
                {"R-001": Threshold(1, 1), "R-002": Threshold(1, 1)},
            )

    def test_r019_a_threshold_cannot_ask_for_more_than_there_are(self) -> None:
        with self.assertRaises(ValueError):
            Threshold(min_passed=11, of=10)
        with self.assertRaises(ValueError):
            Threshold(min_passed=-1, of=10)


class ARun(unittest.TestCase):
    def results(self, *met: bool):
        cases, thresholds = [], {}
        for n, ok in enumerate(met, start=1):
            rid = f"R-{n:03d}"
            cases += cases_for(rid, 1 if ok else 0, 1)
            thresholds[rid] = Threshold(1, 1)
        return verdict.score_requirements(cases, thresholds)

    def test_r024_a_finished_run_with_every_requirement_met_passed(self) -> None:
        self.assertIs(verdict.finished_run_verdict(self.results(True, True)), Verdict.PASSED)

    def test_r024_a_finished_run_with_one_requirement_not_met_failed(self) -> None:
        results = self.results(True, False, True)
        self.assertIs(verdict.finished_run_verdict(results), Verdict.FAILED)
        # R-024: "the output names the requirement".
        self.assertEqual(verdict.unmet(results), ("R-002",))

    def test_r024_a_run_with_no_requirement_scored_never_passed(self) -> None:
        # R-003: an eval set with no cases never passes.
        with self.assertRaises(ValueError):
            verdict.finished_run_verdict([])

    def test_r024_only_passed_gives_exit_status_zero(self) -> None:
        self.assertEqual(verdict.exit_status(Verdict.PASSED), ExitStatus.PASSED)
        self.assertEqual(verdict.exit_status(Verdict.FAILED), ExitStatus.FAILED)
        self.assertEqual(verdict.exit_status(Verdict.DID_NOT_FINISH), ExitStatus.DID_NOT_FINISH)
        zero = [v for v in Verdict if verdict.exit_status(v).value == 0]
        self.assertEqual(zero, [Verdict.PASSED])

    def test_r024_the_verdicts_are_the_three_words_of_c_010(self) -> None:
        self.assertEqual(
            {v.value for v in Verdict}, {"passed", "failed", "did_not_finish"}
        )


if __name__ == "__main__":
    unittest.main()
