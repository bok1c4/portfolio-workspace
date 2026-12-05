"""Tests of the runner (design task T-07; R-005, R-006, R-007, R-008, R-010,
R-022; contract C-005, C005-5, C005-6, C005-14). Standard library only: a
fake project in `tests/fake_project/` stands in for a feature.
"""

from __future__ import annotations

import copy
import unittest

from portfolio_evals import evalset, runner
from portfolio_evals.evalset import EvalSetRefused
from tests.fake_project import entry

ENTRY = "tests.fake_project.entry"


def eval_set(*cases, entry_points=None):
    points = entry_points or {
        "answer": {"callable": f"{ENTRY}:answer", "kind": "answer"},
        "retrieve": {"callable": f"{ENTRY}:retrieve", "kind": "retrieval"},
    }
    counted: dict = {}
    for case in cases:
        for requirement in case["requirements"]:
            counted[requirement] = counted.get(requirement, 0) + 1
    return evalset.check({
        "schema_version": 1,
        "project": "example",
        "entry_points": points,
        "thresholds": {r: {"min_passed": n, "of": n} for r, n in counted.items()},
        "cases": list(cases),
    })


def case(case_id, question, checks=("outcome_is",), expected=None, entry_point="answer",
         marker=None):
    expected = {"outcome": "answered"} if expected is None else expected
    if marker:
        expected = dict(expected, not_contains=[marker])
        checks = (*checks, "not_contains")
    return {
        "id": case_id, "requirements": ["R-001"], "entry_point": entry_point,
        "material": "synthetic", "input": {"question": question},
        "expected": expected, "checks": list(checks),
    }


def run(*cases, **kwargs):
    entry.RECEIVED.clear()
    return runner.run_cases(eval_set(*cases, **kwargs), stop_on=(entry.FakeRefusal,))


class CallingTheFeature(unittest.TestCase):
    def test_r005_each_cases_input_reaches_its_entry_point(self) -> None:
        results = run(case("a", "Which language?"),
                      case("b", "Which documents?", checks=("source_in_top_k",),
                           expected={"sources_required": ["docs/design.md"], "k": 1},
                           entry_point="retrieve"))
        self.assertEqual([r.case.id for r in results], ["a", "b"])
        self.assertEqual(results[0].output["text"], "The service is written in Go.")
        self.assertEqual(results[1].output["sources"][0], "docs/design.md")

    def test_r008_each_case_is_run_exactly_once_in_the_files_order(self) -> None:
        run(case("a", "one?"), case("b", "two?"), case("c", "three?"))
        self.assertEqual([i["question"] for i in entry.RECEIVED], ["one?", "two?", "three?"])

    def test_r008_a_case_that_fails_a_check_is_not_run_again(self) -> None:
        results = run(case("a", "weather?"))
        self.assertEqual(len(entry.RECEIVED), 1)
        self.assertIs(results[0].passed, False)

    def test_r006_the_entry_point_receives_only_the_input(self) -> None:
        marker = "MARKER-expected-value"
        run(case("a", "Which language?", marker=marker))
        self.assertEqual(entry.RECEIVED, [{"question": "Which language?"}])
        self.assertNotIn(marker, repr(entry.RECEIVED))

    def test_r006_an_entry_point_cannot_change_the_case(self) -> None:
        points = {"answer": {"callable": f"{ENTRY}:changes_its_input", "kind": "answer"}}
        results = run(case("a", "Which language?"), entry_points=points)
        self.assertEqual(results[0].case.input, {"question": "Which language?"})


class Scoring(unittest.TestCase):
    def test_r010_the_fixed_checks_of_a_case_are_scored(self) -> None:
        results = run(case("a", "Which language?", checks=("outcome_is", "has_citation")))
        self.assertEqual(results[0].check_scores, {"outcome_is": True, "has_citation": True})
        self.assertIs(results[0].passed, True)
        self.assertIsNone(results[0].error)

    def test_r018_one_failed_check_fails_the_case_and_is_named(self) -> None:
        results = run(case("a", "weather?", checks=("outcome_is", "has_citation"),
                           expected={"outcome": "declined"}))
        self.assertEqual(results[0].check_scores, {"outcome_is": True, "has_citation": False})
        self.assertIs(results[0].passed, False)

    def test_r011_a_judged_check_is_left_unscored_for_the_judge(self) -> None:
        results = run(case("a", "Which language?", checks=("outcome_is", "supported_by_sources")))
        self.assertEqual(results[0].check_scores, {"outcome_is": True})
        self.assertEqual(results[0].judged_pending, ("supported_by_sources",))
        # Not passed until the judge has scored it (T-15).
        self.assertIsNone(results[0].passed)

    def test_r012_a_failed_fixed_check_leaves_nothing_for_the_judge(self) -> None:
        results = run(case("a", "weather?", checks=("outcome_is", "supported_by_sources")))
        self.assertEqual(results[0].judged_pending, ())
        self.assertEqual(results[0].not_judged, ("supported_by_sources",))
        self.assertIs(results[0].passed, False)

    def test_r020_the_calls_a_feature_reports_come_with_the_result(self) -> None:
        results = run(case("a", "Which language?"))
        self.assertEqual([c["kind"] for c in results[0].calls], ["text", "embedding"])


class WhenTheFeatureBreaks(unittest.TestCase):
    def test_r007_an_ordinary_error_fails_that_case_and_the_run_goes_on(self) -> None:
        questions = [f"question {n}?" for n in range(9)]
        cases = [case(f"c{n}", q) for n, q in enumerate(questions)]
        cases.insert(3, case("broken", "please crash"))
        results = run(*cases)
        self.assertEqual(len(results), 10)
        broken = results[3]
        self.assertIs(broken.passed, False)
        self.assertEqual(broken.error, "RuntimeError")
        self.assertIsNone(broken.output)
        self.assertEqual(sum(1 for r in results if r.passed), 9)

    def test_r042_the_errors_text_is_never_kept(self) -> None:
        results = run(case("broken", "please crash"))
        self.assertNotIn("MARKER", repr(results[0]))

    def test_r007_an_output_that_does_not_meet_c_005_fails_the_case(self) -> None:
        results = run(case("a", "malformed?"), case("b", "not a mapping?"),
                      case("c", "Which language?"))
        self.assertEqual([r.error for r in results],
                         ["output does not meet C-005", "output does not meet C-005", None])
        self.assertEqual([r.passed for r in results], [False, False, True])
        self.assertIsNone(results[0].output)

    def test_r022_a_refusal_of_the_library_is_not_caught(self) -> None:
        # C005-14: it reaches the harness, which ends the run (T-10).
        with self.assertRaises(entry.FakeRefusal):
            run(case("a", "one?"), case("b", "refused?"), case("c", "three?"))
        self.assertEqual(len(entry.RECEIVED), 2)

    def test_r007_a_keyboard_interrupt_is_not_a_failed_case(self) -> None:
        self.assertFalse(issubclass(KeyboardInterrupt, Exception))


class FindingEntryPoints(unittest.TestCase):
    def refused(self, target: str, *names: str) -> None:
        points = {"answer": {"callable": target, "kind": "answer"}}
        entry.RECEIVED.clear()
        with self.assertRaises(EvalSetRefused) as caught:
            run(case("a", "Which language?"), entry_points=points)
        self.assertEqual(entry.RECEIVED, [], "a case was run")
        for name in names:
            self.assertIn(name, str(caught.exception))

    def test_r003_an_entry_point_that_cannot_be_found_refuses_the_eval_set(self) -> None:
        self.refused("tests.fake_project.no_such_module:answer", "answer")
        self.refused(f"{ENTRY}:no_such_function", "answer")
        self.refused(f"{ENTRY}:NOT_CALLABLE", "answer")

    def test_r003_every_entry_point_is_found_before_any_case_runs(self) -> None:
        points = {
            "answer": {"callable": f"{ENTRY}:answer", "kind": "answer"},
            "retrieve": {"callable": f"{ENTRY}:no_such_function", "kind": "retrieval"},
        }
        entry.RECEIVED.clear()
        with self.assertRaises(EvalSetRefused):
            run(case("a", "Which language?"), entry_points=points)
        self.assertEqual(entry.RECEIVED, [])


class OutputShapes(unittest.TestCase):
    GOOD = entry.answer({"question": "Which language?"})

    def meets(self, output, kind="answer") -> bool:
        return runner.output_meets_contract(output, kind)

    def test_r007_a_good_answer_and_a_good_retrieval_meet_the_contract(self) -> None:
        self.assertIs(self.meets(self.GOOD), True)
        self.assertIs(self.meets(entry.retrieve({"question": "x"}), "retrieval"), True)

    def test_r007_what_does_not_meet_c005_6(self) -> None:
        def changed(**changes):
            output = copy.deepcopy(self.GOOD)
            output.update(changes)
            return output

        wrong = [
            None, [], "text",
            {k: v for k, v in self.GOOD.items() if k != "outcome"},
            {k: v for k, v in self.GOOD.items() if k != "calls"},
            changed(outcome=""), changed(outcome=3), changed(text=None),
            changed(citations="docs/design.md"), changed(citations=[{"text": "no source"}]),
            changed(citations=[{"source": 1, "text": "x"}]),
            changed(citations=[{"source": "a", "text": 2}]),
            changed(calls="none"), changed(calls=[{"kind": "chat"}]),
            changed(calls=[{"kind": "text", "provider": "p"}]),
            changed(calls=[dict(self.GOOD["calls"][0], fell_back="no")]),
            changed(calls=[dict(self.GOOD["calls"][0], input_tokens=True)]),
            changed(calls=[dict(self.GOOD["calls"][0], allowance_amount="1")]),
            changed(extra_field=1),
        ]
        for output in wrong:
            with self.subTest(output=repr(output)[:60]):
                self.assertIs(self.meets(output), False)
        self.assertIs(self.meets(self.GOOD, "retrieval"), False)
        self.assertIs(self.meets({"sources": ["a", 2], "calls": []}, "retrieval"), False)

    def test_r020_a_call_may_leave_its_usage_unreported(self) -> None:
        # C009-11: the library may not learn a call's usage; R-020 counts it.
        call = dict(self.GOOD["calls"][0], allowance_amount=None, input_tokens=None,
                    output_tokens=None)
        output = copy.deepcopy(self.GOOD)
        output["calls"] = [call]
        self.assertIs(self.meets(output), True)


if __name__ == "__main__":
    unittest.main()
