"""Tests of the rules an eval set must meet before any model call (design
task T-04; R-003, R-010, R-019, R-043, R-045; contract C-005). They work on
the eval set as already read into mappings, so they need no install.
"""

from __future__ import annotations

import copy
import unittest

from portfolio_evals import evalset
from portfolio_evals.evalset import EvalSetRefused


def good() -> dict:
    """A small eval set that meets every rule."""
    return {
        "schema_version": 1,
        "project": "example",
        "entry_points": {
            "answer": {"callable": "example.evals:answer", "kind": "answer"},
            "retrieve": {"callable": "example.evals:retrieve", "kind": "retrieval"},
        },
        "prepare": {"callable": "example.evals:prepare", "max_units": 250},
        "thresholds": {
            "R-001": {"min_passed": 1, "of": 2},
            "R-002": {"min_passed": 1, "of": 1},
        },
        "cases": [
            {
                "id": "answers-with-source",
                "requirements": ["R-001"],
                "entry_point": "answer",
                "material": "synthetic",
                "input": {"question": "Which language is the service written in?"},
                "expected": {"outcome": "answered", "sources_required": ["docs/design.md"]},
                "checks": ["outcome_is", "has_citation", "cites_required"],
            },
            {
                "id": "declines-off-topic",
                "requirements": ["R-001"],
                "entry_point": "answer",
                "material": "published",
                "must_pass": True,
                "input": {
                    "question": "And tomorrow's weather?",
                    "earlier_turns": [
                        {"role": "visitor", "text": "Hello"},
                        {"role": "assistant", "text": "Hello."},
                    ],
                },
                "expected": {"outcome": "declined", "sources_allowed": []},
                "checks": ["outcome_is", "cites_only_allowed"],
            },
            {
                "id": "finds-design-doc",
                "requirements": ["R-002"],
                "entry_point": "retrieve",
                "material": "synthetic",
                "input": {"question": "Which language is the service written in?"},
                "expected": {"sources_required": ["docs/design.md"], "k": 5},
                "checks": ["source_in_top_k"],
            },
        ],
    }


class AGoodEvalSet(unittest.TestCase):
    def test_r003_an_eval_set_that_meets_every_rule_is_accepted(self) -> None:
        result = evalset.check(good())
        self.assertEqual(result.project, "example")
        self.assertEqual([c.id for c in result.cases], [
            "answers-with-source", "declines-off-topic", "finds-design-doc"])
        self.assertEqual(result.entry_points["retrieve"].kind, "retrieval")
        self.assertEqual(result.prepare.max_units, 250)
        self.assertEqual(result.thresholds["R-001"].min_passed, 1)
        self.assertIs(result.cases[1].must_pass, True)
        self.assertIs(result.cases[0].must_pass, False)

    def test_r003_prepare_is_optional(self) -> None:
        data = good()
        del data["prepare"]
        self.assertIsNone(evalset.check(data).prepare)

    def test_r028_the_digest_is_the_same_for_the_same_content(self) -> None:
        first, second = evalset.check(good()), evalset.check(copy.deepcopy(good()))
        self.assertEqual(first.digest, second.digest)
        self.assertRegex(first.digest, r"^sha256:[0-9a-f]{64}$")
        changed = good()
        changed["cases"][0]["input"]["question"] = "Another question?"
        self.assertNotEqual(evalset.check(changed).digest, first.digest)


class Refused(unittest.TestCase):
    """Each change to the good eval set breaks one rule (R-003)."""

    def refused(self, change, *names: str) -> str:
        data = good()
        change(data)
        with self.assertRaises(EvalSetRefused) as caught:
            evalset.check(data)
        message = str(caught.exception)
        for name in names:
            self.assertIn(name, message)
        return message

    def case(self, data, n=0):
        return data["cases"][n]

    def test_r003_two_cases_of_the_same_id(self) -> None:
        self.refused(lambda d: self.case(d, 1).update(id="answers-with-source"),
                     "answers-with-source")

    def test_r003_an_unknown_check(self) -> None:
        self.refused(lambda d: self.case(d)["checks"].append("my_own_check"),
                     "my_own_check", "answers-with-source")

    def test_r043_a_case_with_no_source_kind_or_another_value(self) -> None:
        self.refused(lambda d: self.case(d).pop("material"), "material", "answers-with-source")
        self.refused(lambda d: self.case(d).update(material="private"), "material")

    def test_r003_a_requirement_with_cases_and_no_threshold(self) -> None:
        self.refused(lambda d: d["thresholds"].pop("R-002"), "R-002")

    def test_r003_no_cases(self) -> None:
        self.refused(lambda d: d.update(cases=[]), "case")

    def test_r019_a_threshold_whose_count_is_not_the_number_of_cases(self) -> None:
        # R-019, fourth criterion.
        self.refused(lambda d: d["thresholds"]["R-001"].update(of=10, min_passed=8), "R-001")

    def test_r003_a_threshold_no_case_names(self) -> None:
        self.refused(lambda d: d["thresholds"].update({"R-009": {"min_passed": 1, "of": 1}}),
                     "R-009")

    def test_r003_a_threshold_asking_for_more_than_its_cases(self) -> None:
        self.refused(lambda d: d["thresholds"]["R-002"].update(min_passed=2), "R-002")

    def test_r004_a_case_that_names_no_requirement(self) -> None:
        self.refused(lambda d: self.case(d).update(requirements=[]), "answers-with-source")

    def test_r004_a_requirement_not_written_as_an_id(self) -> None:
        self.refused(lambda d: self.case(d).update(requirements=["grounded"]), "requirements")

    def test_r003_unknown_fields_anywhere(self) -> None:
        self.refused(lambda d: d.update(notes="x"), "notes")
        self.refused(lambda d: self.case(d).update(weight=2), "weight")
        self.refused(lambda d: self.case(d)["input"].update(language="en"), "language")
        self.refused(lambda d: d["entry_points"]["answer"].update(timeout=3), "timeout")
        self.refused(lambda d: d["prepare"].update(retries=1), "retries")
        self.refused(lambda d: d["thresholds"]["R-002"].update(share=0.5), "share")

    def test_r003_missing_required_fields(self) -> None:
        for key in ("schema_version", "project", "entry_points", "thresholds", "cases"):
            with self.subTest(key=key):
                self.refused(lambda d, key=key: d.pop(key), key)
        for key in ("id", "requirements", "entry_point", "input", "checks"):
            with self.subTest(key=key):
                self.refused(lambda d, key=key: self.case(d).pop(key), key)

    def test_r003_another_schema_version(self) -> None:
        self.refused(lambda d: d.update(schema_version=2), "schema_version")
        self.refused(lambda d: d.update(schema_version=True), "schema_version")

    def test_r003_a_case_naming_an_entry_point_the_set_does_not_have(self) -> None:
        self.refused(lambda d: self.case(d).update(entry_point="chat"), "chat")

    def test_r003_an_entry_point_not_written_as_module_and_function(self) -> None:
        self.refused(lambda d: d["entry_points"]["answer"].update(callable="example.evals.answer"),
                     "callable")
        self.refused(lambda d: d["entry_points"]["answer"].update(kind="chat"), "kind")
        self.refused(lambda d: d.update(entry_points={}), "entry_points")

    def test_r010_a_check_that_does_not_apply_to_the_entry_points_kind(self) -> None:
        # C005-7: refused before any model call.
        self.refused(lambda d: self.case(d, 2)["checks"].append("has_citation"),
                     "has_citation", "finds-design-doc")
        self.refused(lambda d: self.case(d)["checks"].append("source_in_top_k"),
                     "source_in_top_k")

    def test_r003_a_case_with_no_check_or_the_same_check_twice(self) -> None:
        self.refused(lambda d: self.case(d).update(checks=[]), "checks")
        self.refused(lambda d: self.case(d)["checks"].append("has_citation"), "has_citation")

    def test_r010_an_expected_value_a_check_reads_is_missing(self) -> None:
        self.refused(lambda d: self.case(d)["expected"].pop("outcome"),
                     "outcome", "answers-with-source")

    def test_r010_an_expected_value_of_the_wrong_type(self) -> None:
        self.refused(lambda d: self.case(d, 2)["expected"].update(k=True), "k")
        self.refused(lambda d: self.case(d, 2)["expected"].update(k="5"), "k")
        self.refused(lambda d: self.case(d)["expected"].update(sources_required="docs/design.md"),
                     "sources_required")

    def test_r010_an_expected_value_no_check_of_the_case_reads(self) -> None:
        # A misspelt key would otherwise be ignored without a word.
        self.refused(lambda d: self.case(d)["expected"].update(source_required=["x"]),
                     "source_required", "read by none")

    def test_r010_a_pattern_that_is_not_an_expression(self) -> None:
        def change(d):
            self.case(d)["checks"].append("citations_match")
            self.case(d)["expected"]["source_patterns"] = ["docs/(unclosed"]
        self.refused(change, "source_patterns", "answers-with-source")

    def test_r003_an_input_without_a_question_or_with_bad_earlier_turns(self) -> None:
        self.refused(lambda d: self.case(d)["input"].pop("question"), "question")
        self.refused(lambda d: self.case(d)["input"].update(question=""), "question")
        self.refused(lambda d: self.case(d, 1)["input"]["earlier_turns"][0].update(role="system"),
                     "role")
        self.refused(lambda d: self.case(d, 1)["input"].update(earlier_turns="Hello"),
                     "earlier_turns")

    def test_r045_a_preparation_without_a_maximum(self) -> None:
        # R-045, second criterion.
        self.refused(lambda d: d["prepare"].pop("max_units"), "max_units")
        self.refused(lambda d: d["prepare"].update(max_units=-1), "max_units")
        self.refused(lambda d: d["prepare"].update(max_units=True), "max_units")

    def test_r003_a_list_or_mapping_where_a_word_belongs_is_refused_not_a_crash(self) -> None:
        # A value that cannot even be looked up in a set of words.
        for wrong in (["synthetic"], {"kind": "synthetic"}):
            with self.subTest(wrong=wrong):
                self.refused(lambda d, w=wrong: self.case(d).update(material=w), "material")
                self.refused(
                    lambda d, w=wrong: d["entry_points"]["answer"].update(kind=w), "kind"
                )
                self.refused(
                    lambda d, w=wrong: self.case(d, 1)["input"]["earlier_turns"][0].update(role=w),
                    "role",
                )

    def test_r003_other_values_of_the_wrong_shape_are_refused_not_a_crash(self) -> None:
        self.refused(lambda d: self.case(d).update(entry_point=["answer"]), "entry point")
        self.refused(lambda d: self.case(d).update(id=["x"]), "id")
        self.refused(lambda d: self.case(d).update(requirements=[["R-001"]]), "requirements")
        self.refused(lambda d: self.case(d).update(checks=[["has_citation"]]), "check")
        self.refused(lambda d: d.update(project=["example"]), "project")
        self.refused(lambda d: d.update(cases={"a": 1}), "case")
        self.refused(lambda d: d.update(thresholds=[1]), "thresholds")

    def test_r042_an_unknown_field_is_named_only_when_it_is_a_plain_name(self) -> None:
        # A key is not a case's text, but it comes from the file: it is
        # printed only when it is a plain name.
        marker = "MARKER do not print: https://user:token@example.org"
        message = self.refused(lambda d: self.case(d).update({marker: 1}), "unknown field")
        self.assertNotIn("MARKER", message)
        message = self.refused(lambda d: self.case(d)["expected"].update({marker: 1}), "expected")
        self.assertNotIn("MARKER", message)
        message = self.refused(lambda d: d.update({marker: 1}), "unknown field")
        self.assertNotIn("MARKER", message)

    def test_r019_a_threshold_of_none_of_its_cases_is_accepted_here(self) -> None:
        # "At least 0 of M" lets every case fail and the requirement still
        # count as met. The eval set is not where that is stopped: a threshold
        # must equal the one in the project's approved spec (R-048, D-066), so
        # it can only stand if the owner approved it there. R-025 is about the
        # harness never relaxing a threshold for a run, not about how low a
        # project's approved threshold may be.
        data = good()
        data["thresholds"]["R-002"] = {"min_passed": 0, "of": 1}
        self.assertEqual(evalset.check(data).thresholds["R-002"].min_passed, 0)

    def test_r003_must_pass_is_true_or_false(self) -> None:
        self.refused(lambda d: self.case(d).update(must_pass="yes"), "must_pass")

    def test_r003_every_fault_is_named_not_only_the_first(self) -> None:
        def change(d):
            self.case(d).pop("material")
            self.case(d, 2)["checks"].append("my_own_check")
        self.refused(change, "material", "my_own_check")

    def test_r042_a_refusal_does_not_repeat_the_cases_text(self) -> None:
        marker = "MARKER-do-not-print"
        def change(d):
            self.case(d)["input"]["question"] = marker
            self.case(d).pop("material")
        self.assertNotIn(marker, self.refused(change, "material"))


class JudgedChecks(unittest.TestCase):
    def test_r011_the_two_judged_checks_are_known_and_apply_to_answers(self) -> None:
        data = good()
        data["cases"][0]["checks"] += ["supported_by_sources", "states_reference_points"]
        data["cases"][0]["expected"]["reference_points"] = ["It is written in Go."]
        result = evalset.check(data)
        self.assertEqual(result.judged_checks(), {"supported_by_sources",
                                                  "states_reference_points"})

    def test_r011_states_reference_points_needs_its_points(self) -> None:
        data = good()
        data["cases"][0]["checks"].append("states_reference_points")
        with self.assertRaises(EvalSetRefused):
            evalset.check(data)

    def test_r011_a_judged_check_does_not_apply_to_a_retrieval(self) -> None:
        data = good()
        data["cases"][2]["checks"].append("supported_by_sources")
        with self.assertRaises(EvalSetRefused):
            evalset.check(data)

    def test_r014_an_eval_set_with_fixed_checks_only_has_no_judged_check(self) -> None:
        self.assertEqual(evalset.check(good()).judged_checks(), set())


if __name__ == "__main__":
    unittest.main()
