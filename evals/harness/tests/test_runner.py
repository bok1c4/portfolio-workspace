"""Tests of the runner (design task T-07; R-005, R-006, R-007, R-008, R-010,
R-022; contract C-005, C005-5, C005-6, C005-14). Standard library only: a
fake project in `tests/fake_project/` stands in for a feature.
"""

from __future__ import annotations

import copy
import unittest

from portfolio_evals import allowance, evalset, runner
from portfolio_evals.checks import judged
from portfolio_evals.evalset import EvalSetRefused
from tests.fake_project import entry

ENTRY = "tests.fake_project.entry"


def eval_set(*cases, entry_points=None, prepare=None):
    points = entry_points or {
        "answer": {"callable": f"{ENTRY}:answer", "kind": "answer"},
        "retrieve": {"callable": f"{ENTRY}:retrieve", "kind": "retrieval"},
        "spend": {"callable": f"{ENTRY}:spend", "kind": "answer"},
    }
    counted: dict = {}
    for case in cases:
        for requirement in case["requirements"]:
            counted[requirement] = counted.get(requirement, 0) + 1
    data = {
        "schema_version": 1,
        "project": "example",
        "entry_points": points,
        "thresholds": {r: {"min_passed": n, "of": n} for r, n in counted.items()},
        "cases": list(cases),
    }
    if prepare is not None:
        data["prepare"] = prepare
    return evalset.check(data)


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


def spending(*per_case):
    """An eval set of cases whose calls are the given lists, and a run meter."""
    entry.RECEIVED.clear()
    entry.SPENDING[:] = [list(calls) for calls in per_case]
    cases = [case(f"c{n}", f"case {n}?", entry_point="spend") for n in range(len(per_case))]
    return eval_set(*cases), allowance.Meter(allowance.RUN_UNITS, allowance.RUN_REQUESTS)


class StayingInsideTheAllowance(unittest.TestCase):
    def test_r020_the_calls_of_every_case_are_counted(self) -> None:
        cases, meter = spending([entry.call_using(300), entry.call_using(20, kind="embedding")],
                                [entry.call_using(80)])
        results = runner.run_cases(cases, meter=meter)
        self.assertEqual(len(results), 2)
        self.assertEqual(meter.units, 400)

    def test_r020_no_case_starts_once_1000_units_are_used(self) -> None:
        cases, meter = spending([entry.call_using(600)], [entry.call_using(400)],
                                [entry.call_using(1)])
        with self.assertRaises(runner.AllowanceUsed):
            runner.run_cases(cases, meter=meter)
        self.assertEqual(len(entry.RECEIVED), 2)  # the third case made no call
        self.assertEqual(meter.units, 1000)

    def test_r020_no_case_starts_after_five_fallback_requests(self) -> None:
        request = entry.call_using(1, "openrouter.request")
        cases, meter = spending([request] * 3, [request] * 2, [request])
        with self.assertRaises(runner.AllowanceUsed):
            runner.run_cases(cases, meter=meter)
        self.assertEqual(len(entry.RECEIVED), 2)

    def test_r020_the_last_case_may_reach_the_limit_and_the_run_goes_on(self) -> None:
        cases, meter = spending([entry.call_using(600)], [entry.call_using(400)])
        self.assertEqual(len(runner.run_cases(cases, meter=meter)), 2)
        self.assertFalse(meter.over)

    def test_r020_a_last_case_taking_the_total_to_1040_is_over(self) -> None:
        cases, meter = spending([entry.call_using(600)], [entry.call_using(440)])
        runner.run_cases(cases, meter=meter)
        self.assertTrue(meter.over)  # the caller gives no verdict

    def test_r020_a_call_naming_another_measure_does_not_meet_the_contract(self) -> None:
        cases, meter = spending([entry.call_using(3, "tokens")])
        results = runner.run_cases(cases, meter=meter)
        self.assertEqual(results[0].error, runner.MALFORMED)


_DEFAULT = object()


def prepared(calls=None, raises=None, returns=_DEFAULT, max_units=250):
    entry.RECEIVED.clear()
    entry.PREPARED.clear()

    def behaviour():
        if raises is not None:
            raise raises
        return {"calls": list(calls or [])} if returns is _DEFAULT else returns

    entry.PREPARE = behaviour
    return eval_set(case("a", "Which language?"),
                    prepare={"callable": f"{ENTRY}:prepare", "max_units": max_units})


class Preparation(unittest.TestCase):
    def test_r045_preparation_runs_once_with_no_argument(self) -> None:
        runner.prepare(prepared([entry.call_using(190, kind="embedding")]))
        self.assertEqual(entry.PREPARED, [((), {})])
        self.assertEqual(entry.RECEIVED, [])  # it runs no case

    def test_r045_what_it_used_is_measured_apart(self) -> None:
        cases = prepared([entry.call_using(100, kind="embedding"), entry.call_using(90)])
        meter = allowance.Meter(allowance.RUN_UNITS, allowance.RUN_REQUESTS)
        used = runner.prepare(cases)
        runner.run_cases(cases, meter=meter)
        self.assertEqual(used.units, 190)
        self.assertEqual(meter.units, 3.0)  # R-020: the run's total has none of it

    def test_r045_no_preparation_named_means_none_is_run(self) -> None:
        entry.PREPARED.clear()
        self.assertIsNone(runner.prepare(eval_set(case("a", "Which language?"))))
        self.assertEqual(entry.PREPARED, [])

    def test_r045_it_may_use_exactly_its_stated_maximum(self) -> None:
        self.assertEqual(runner.prepare(prepared([entry.call_using(250)])).units, 250)

    def test_r045_using_more_than_stated_is_preparation_failed(self) -> None:
        with self.assertRaises(runner.PreparationFailed):
            runner.prepare(prepared([entry.call_using(250.5)]))

    def test_r045_an_unreported_call_is_counted_high_against_the_maximum(self) -> None:
        with self.assertRaises(runner.PreparationFailed):
            runner.prepare(prepared([entry.call_using(130), entry.call_using(None)]))

    def test_r045_any_error_it_raises_is_preparation_failed(self) -> None:
        for error in (RuntimeError("MARKER-do-not-print"), entry.FakeRefusal("refused")):
            with self.subTest(error=type(error).__name__):
                with self.assertRaises(runner.PreparationFailed) as raised:
                    runner.prepare(prepared(raises=error))
                self.assertNotIn("MARKER", str(raised.exception))
                self.assertIn(type(error).__name__, str(raised.exception))

    def test_r045_a_return_that_is_not_its_calls_is_preparation_failed(self) -> None:
        wrong = (None, [], {"calls": "none"}, {"calls": [{"kind": "text"}]},
                 {"calls": [], "extra": 1}, {})
        for returned in wrong:
            with self.subTest(returned=repr(returned)):
                with self.assertRaises(runner.PreparationFailed):
                    runner.prepare(prepared(returns=returned))

    def test_r045_calls_made_and_none_reported_is_preparation_failed(self) -> None:
        with self.assertRaises(runner.PreparationFailed):
            runner.prepare(prepared([entry.call_using(None)]))

    def test_r003_a_preparation_that_cannot_be_found_refuses_the_set(self) -> None:
        for target in (f"{ENTRY}:no_such_function", "tests.no_such_module:prepare",
                       f"{ENTRY}:NOT_CALLABLE"):
            with self.subTest(target=target):
                cases = eval_set(case("a", "Which language?"),
                                 prepare={"callable": target, "max_units": 10})
                with self.assertRaises(EvalSetRefused) as raised:
                    runner.load_entry_points(cases)
                self.assertIn("prepare", "\n".join(raised.exception.faults))


class AFeatureThatEndsTheProcess(unittest.TestCase):
    """`sys.exit(0)` in a project's code must never read as a pass (R-024)."""

    def test_r007_a_feature_that_exits_fails_its_case_and_the_run_goes_on(self) -> None:
        results = run(case("a", "exits?"), case("b", "Which language?"))
        self.assertEqual(results[0].error, "SystemExit")
        self.assertIs(results[0].passed, False)
        self.assertIs(results[1].passed, True)

    def test_r003_a_module_that_exits_when_imported_refuses_the_set(self) -> None:
        points = {"answer": {"callable": "tests.fake_project.exits_on_import:answer",
                             "kind": "answer"}}
        with self.assertRaises(EvalSetRefused) as raised:
            runner.load_entry_points(eval_set(case("a", "q?"), entry_points=points))
        self.assertIn("SystemExit", "\n".join(raised.exception.faults))

    def test_r003_a_preparation_module_that_exits_when_imported_refuses_the_set(self) -> None:
        cases = eval_set(case("a", "q?"), prepare={
            "callable": "tests.fake_project.exits_on_import:prepare", "max_units": 1})
        with self.assertRaises(EvalSetRefused):
            runner.load_entry_points(cases)

    def test_r045_a_preparation_that_exits_is_preparation_failed(self) -> None:
        cases = eval_set(case("a", "q?"), prepare={
            "callable": f"{ENTRY}:prepare_that_exits", "max_units": 1})
        with self.assertRaises(runner.PreparationFailed) as raised:
            runner.prepare(cases)
        self.assertIn("SystemExit", str(raised.exception))


class AmountsThatAreNotNumbers(unittest.TestCase):
    def test_r020_an_infinite_or_undefined_amount_does_not_meet_the_contract(self) -> None:
        for amount in (float("inf"), float("-inf"), float("nan")):
            with self.subTest(amount=amount):
                cases, meter = spending([entry.call_using(amount)])
                results = runner.run_cases(cases, meter=meter)
                self.assertEqual(results[0].error, runner.MALFORMED)
                self.assertEqual(meter.units, 0)

    def test_r045_a_preparation_reporting_an_infinite_amount_fails(self) -> None:
        with self.assertRaises(runner.PreparationFailed):
            runner.prepare(prepared([entry.call_using(float("inf"))]))


class UsageOfACaseThatFailed(unittest.TestCase):
    """S-19 (OQ-061): calls such a case made may be missing from the total."""

    POINTS = {
        "answer": {"callable": f"{ENTRY}:answer", "kind": "answer"},
        "raises": {"callable": f"{ENTRY}:spend_then_raise", "kind": "answer"},
        "wrong": {"callable": f"{ENTRY}:spend_then_malformed", "kind": "answer"},
        "wrong_calls": {"callable": f"{ENTRY}:malformed_calls", "kind": "answer"},
    }

    def run_one(self, entry_point, calls=None):
        entry.RECEIVED.clear()
        entry.SPENDING[:] = [list(calls)] if calls is not None else []
        meter = allowance.Meter(allowance.RUN_UNITS, allowance.RUN_REQUESTS)
        cases = eval_set(case("a", "q?", entry_point=entry_point),
                         case("b", "Which language?"), entry_points=self.POINTS)
        return runner.run_cases(cases, meter=meter), meter

    def test_r020_a_run_whose_cases_all_reported_is_not_estimated(self) -> None:
        _, meter = self.run_one("answer")
        self.assertFalse(meter.estimated)

    def test_r020_a_case_that_raised_marks_the_total_as_estimated(self) -> None:
        results, meter = self.run_one("raises")
        self.assertEqual(results[0].error, "RuntimeError")
        self.assertTrue(meter.estimated)
        self.assertEqual(meter.units, 3.0)  # only the second case's calls
        self.assertFalse(meter.unknown)

    def test_r020_a_wrong_output_with_well_formed_calls_has_them_counted(self) -> None:
        results, meter = self.run_one("wrong", [entry.call_using(120), entry.call_using(30)])
        self.assertEqual(results[0].error, runner.MALFORMED)
        self.assertEqual(meter.units, 153.0)
        self.assertTrue(meter.estimated)
        self.assertEqual(len(results[0].calls), 2)  # shown with the case in a result

    def test_r020_a_wrong_output_with_wrong_calls_has_none_counted(self) -> None:
        results, meter = self.run_one("wrong_calls")
        self.assertEqual(meter.units, 3.0)
        self.assertTrue(meter.estimated)
        self.assertEqual(results[0].calls, ())

    def test_r020_counted_calls_of_a_failed_case_can_use_up_the_allowance(self) -> None:
        entry.RECEIVED.clear()
        entry.SPENDING[:] = [[entry.call_using(1000)]]
        meter = allowance.Meter(allowance.RUN_UNITS, allowance.RUN_REQUESTS)
        cases = eval_set(case("a", "q?", entry_point="wrong"), case("b", "Which language?"),
                         entry_points=self.POINTS)
        with self.assertRaises(runner.AllowanceUsed):
            runner.run_cases(cases, meter=meter)
        self.assertEqual(len(entry.RECEIVED), 1)


def judge_call(amount=1.0, measure="openrouter.request"):
    return {"kind": "text", "provider": "openrouter", "model": "example/judge",
            "fell_back": False, "input_tokens": 300, "output_tokens": 30,
            "allowance_amount": amount, "allowance_measure": measure}


class Judge:
    """Stands in for the judge the run hands the runner (T-15)."""

    def __init__(self, *verdicts, unreadable=False, refuse=False, call=None):
        self.verdicts = list(verdicts)
        self.unreadable = unreadable
        self.refuse = refuse
        self.call = call or judge_call()
        self.asked: list[tuple[str, str]] = []

    def __call__(self, case, output, check):
        self.asked.append((case.id, check))
        if self.refuse:
            raise entry.FakeRefusal("the library refused the judge")
        if self.unreadable:
            raise judged.JudgeAnswerUnreadable(self.call)
        passed = self.verdicts.pop(0) if self.verdicts else True
        return judged.Judgement(check, passed, "One sentence.",
                                {"provider": "openrouter", "model": "example/judge"},
                                self.call, "1")


POINTED = {"outcome": "answered", "reference_points": ["Go"]}
BOTH = ("outcome_is", "supported_by_sources", "states_reference_points")


class Judging(unittest.TestCase):
    def judged_run(self, *cases, judge, meter=None, deadline=None):
        entry.RECEIVED.clear()
        return runner.run_cases(eval_set(*cases), stop_on=(entry.FakeRefusal,), judge=judge,
                                meter=meter, deadline=deadline)

    def test_r011_each_judged_check_of_a_case_is_one_judge_call(self) -> None:
        judge = Judge()
        [outcome] = self.judged_run(case("a", "Which language?", checks=BOTH, expected=POINTED),
                                    judge=judge)
        self.assertEqual(judge.asked, [("a", "supported_by_sources"),
                                       ("a", "states_reference_points")])
        self.assertIs(outcome.passed, True)
        self.assertEqual(outcome.judged_pending, ())
        self.assertEqual([j.check for j in outcome.judgements],
                         ["supported_by_sources", "states_reference_points"])

    def test_r011_r018_a_fail_from_the_judge_fails_the_case(self) -> None:
        [outcome] = self.judged_run(case("a", "Which language?", checks=BOTH, expected=POINTED),
                                    judge=Judge(True, False))
        self.assertIs(outcome.passed, False)
        self.assertEqual([j.passed for j in outcome.judgements], [True, False])

    def test_r012_no_judge_call_for_a_case_that_failed_a_fixed_check(self) -> None:
        judge = Judge()
        results = self.judged_run(
            case("a", "weather?", checks=BOTH, expected=POINTED),
            case("b", "Which language?", checks=("outcome_is", "supported_by_sources")),
            judge=judge)
        self.assertEqual(judge.asked, [("b", "supported_by_sources")])
        self.assertEqual(results[0].not_judged, ("supported_by_sources", "states_reference_points"))
        self.assertEqual(results[0].judgements, ())

    def test_r012_no_judge_call_for_a_case_whose_feature_raised(self) -> None:
        judge = Judge()
        self.judged_run(case("a", "please crash", checks=("outcome_is", "supported_by_sources")),
                        judge=judge)
        self.assertEqual(judge.asked, [])

    def test_r020_the_judges_calls_are_counted_against_the_run(self) -> None:
        meter = allowance.Meter(allowance.RUN_UNITS, allowance.RUN_REQUESTS)
        self.judged_run(case("a", "Which language?", checks=BOTH, expected=POINTED),
                        judge=Judge(), meter=meter)
        self.assertEqual(meter.units, 3.0)  # the feature's two calls of 1.5
        self.assertEqual(meter.requests, 2)  # the judge's two calls

    def test_r020_no_judge_call_once_a_limit_is_reached(self) -> None:
        meter = allowance.Meter(allowance.RUN_UNITS, 1)
        judge = Judge()
        with self.assertRaises(runner.AllowanceUsed):
            self.judged_run(case("a", "Which language?", checks=BOTH, expected=POINTED),
                            judge=judge, meter=meter)
        # The first call reached the limit of one request; the second was not made.
        self.assertEqual(judge.asked, [("a", "supported_by_sources")])

    def test_r023_no_judge_call_once_the_deadline_has_passed(self) -> None:
        class Passes:
            def __init__(self):
                self.asked = 0

            @property
            def passed(self):
                # Not passed before the case, passed before its judge call.
                self.asked += 1
                return self.asked > 1

        judge = Judge()
        with self.assertRaises(runner.TimeLimit):
            self.judged_run(case("a", "Which language?", checks=BOTH, expected=POINTED),
                            judge=judge, deadline=Passes())
        self.assertEqual(judge.asked, [])

    def test_r011_r020_an_unreadable_answer_reaches_the_caller_after_its_call_is_counted(
        self,
    ) -> None:
        meter = allowance.Meter(allowance.RUN_UNITS, allowance.RUN_REQUESTS)
        judge = Judge(unreadable=True)
        with self.assertRaises(judged.JudgeAnswerUnreadable):
            self.judged_run(case("a", "Which language?", checks=BOTH, expected=POINTED),
                            judge=judge, meter=meter)
        self.assertEqual(judge.asked, [("a", "supported_by_sources")])
        self.assertEqual(meter.requests, 1)

    def test_r022_a_refused_judge_call_reaches_the_caller(self) -> None:
        with self.assertRaises(entry.FakeRefusal):
            self.judged_run(case("a", "Which language?", checks=BOTH, expected=POINTED),
                            judge=Judge(refuse=True))

    def test_r011_without_a_judge_the_judged_checks_wait(self) -> None:
        [outcome] = run(case("a", "Which language?", checks=BOTH, expected=POINTED))
        self.assertEqual(outcome.judged_pending, ("supported_by_sources", "states_reference_points"))
        self.assertEqual(outcome.judgements, ())
        self.assertIsNone(outcome.passed)


if __name__ == "__main__":
    unittest.main()
