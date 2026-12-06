"""Tests of the C-010 schema check (design task T-11; R-028, R-030, R-036;
"Contract" in the design's test plan). Standard library only.
"""

from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

from portfolio_evals import schema

EVALS = Path(__file__).resolve().parents[2]
EXAMPLES = EVALS / "contracts" / "examples" / "c-010"


def example(name: str) -> dict:
    return json.loads((EXAMPLES / name).read_text(encoding="utf-8"))


class TheContractsExamples(unittest.TestCase):
    def test_r036_every_example_of_c010_is_accepted(self) -> None:
        names = sorted(p.name for p in EXAMPLES.glob("*.json"))
        self.assertGreaterEqual(len(names), 6)
        for name in names:
            with self.subTest(example=name):
                self.assertEqual(schema.faults(example(name)), [])

    def test_r036_the_packaged_schema_is_the_contracts_schema(self) -> None:
        contract = (EVALS / "contracts" / "c-010-eval-result.schema.json").read_bytes()
        packaged = (Path(schema.__file__).parent / "c-010-eval-result.schema.json").read_bytes()
        self.assertEqual(packaged, contract)


class WhatIsRefused(unittest.TestCase):
    def refused(self, name: str, change) -> list[str]:
        document = copy.deepcopy(example(name))
        change(document)
        faults = schema.faults(document)
        self.assertNotEqual(faults, [], "the changed example was accepted")
        return faults

    def test_r036_a_result_without_its_format_version(self) -> None:
        self.refused("result-passed.json", lambda d: d.pop("format_version"))
        self.refused("result-passed.json", lambda d: d.update(format_version=2))
        self.refused("index.json", lambda d: d.pop("format_version"))

    def test_r030_a_run_that_did_not_finish_with_any_score(self) -> None:
        for field, value in (("cases", []), ("requirements", []), ("checks", []),
                             ("judges", []), ("requirements_without_case", [])):
            with self.subTest(field=field):
                self.refused("result-did-not-finish.json", lambda d, f=field, v=value: d.update({f: v}))

    def test_r030_r033_a_run_of_the_list_that_did_not_finish_with_a_count(self) -> None:
        # C010-16: no total for a run that did not finish, in the list either.
        for field in ("cases", "passed"):
            with self.subTest(field=field):
                self.refused("index.json", lambda d, f=field: d["runs"][0].update({f: 3}))

    def test_r033_a_count_in_the_list_that_is_not_a_whole_number_of_at_least_0(self) -> None:
        for value in (-1, 1.5, "3", True, None):
            with self.subTest(value=value):
                self.refused("index.json", lambda d, v=value: d["runs"][1].update(cases=v))

    def test_r033_a_finished_run_of_the_list_may_carry_its_counts_or_not(self) -> None:
        with_counts = copy.deepcopy(example("index.json"))
        with_counts["runs"][1].update(cases=3, passed=3)
        self.assertEqual(schema.faults(with_counts), [])
        without = copy.deepcopy(example("index.json"))
        for field in ("cases", "passed"):
            without["runs"][1].pop(field, None)
        self.assertEqual(schema.faults(without), [])

    def test_r030_a_run_that_did_not_finish_without_a_reason(self) -> None:
        self.refused("result-did-not-finish.json", lambda d: d.pop("reason"))
        self.refused("result-did-not-finish.json", lambda d: d.update(reason="Limit reached"))

    def test_r030_a_lower_bound_on_a_reason_that_may_not_carry_one(self) -> None:
        self.refused("result-did-not-finish.json", lambda d: d["usage"].update(lower_bound=True))

    def test_r028_a_finished_run_missing_a_required_part(self) -> None:
        for field in ("requirements", "checks", "cases", "judges", "eval_set", "sampling",
                      "not_measured", "requirements_without_case", "usage", "commit"):
            with self.subTest(field=field):
                self.refused("result-passed.json", lambda d, f=field: d.pop(f))

    def test_r028_passed_with_a_requirement_that_is_not_met(self) -> None:
        self.refused("result-passed.json", lambda d: d["requirements"][0].update(met=False))

    def test_r028_failed_with_every_requirement_met(self) -> None:
        self.refused("result-passed.json", lambda d: d.update(verdict="failed"))

    def test_r028_a_finished_run_with_a_reason(self) -> None:
        self.refused("result-passed.json", lambda d: d.update(reason="limit_reached"))

    def test_r028_wrong_types_and_unknown_fields(self) -> None:
        changes = (
            lambda d: d.update(extra=1),
            lambda d: d.update(commit="0123456"),
            lambda d: d.update(id="2026-12-10"),
            lambda d: d.update(ran_at="yesterday"),
            lambda d: d["usage"].update(workers_ai_units=-1),
            lambda d: d["usage"].update(openrouter_requests=1.5),
            lambda d: d["usage"].update(estimated=1),
            lambda d: d["cases"][0].update(material="private"),
            lambda d: d["cases"][0].update(requirements=[]),
            lambda d: d["cases"][0]["output"].update(calls=[]),
            lambda d: d["cases"][0]["checks"][0].update(passed="yes"),
            lambda d: d["cases"][0]["answered_by"][0].update(provider="elsewhere"),
            lambda d: d["judges"][0].pop("run_id"),
            lambda d: d.update(format_version=True),
        )
        for number, change in enumerate(changes):
            with self.subTest(change=number):
                self.refused("result-passed.json", change)

    def test_r049_a_project_may_only_publish_its_own_kind(self) -> None:
        self.refused("result-passed.json", lambda d: d.update(project="evals"))
        self.refused("result-judge-agreement.json", lambda d: d.update(project="example"))

    def test_r042_a_fault_names_the_place_and_never_the_value(self) -> None:
        faults = self.refused("result-passed.json", lambda d: d.update(commit="MARKER-value"))
        self.assertTrue(any("commit" in fault for fault in faults))
        self.assertNotIn("MARKER", "\n".join(faults))

    def test_r036_what_is_not_a_document_at_all(self) -> None:
        for document in (None, [], "result", 3, {}):
            with self.subTest(document=repr(document)):
                self.assertNotEqual(schema.faults(document), [])


class TheChecker(unittest.TestCase):
    """The checker knows the keywords the schema uses and refuses any other,
    so a keyword added to the schema cannot be passed over in silence."""

    def test_r036_a_keyword_it_does_not_know_is_an_error(self) -> None:
        with self.assertRaises(schema.UnknownKeyword):
            schema.check(1, {"type": "integer", "multipleOf": 2}, {})

    def test_r036_true_is_not_a_number_and_one_is_not_true(self) -> None:
        self.assertNotEqual(schema.check(True, {"type": "integer"}, {}), [])
        self.assertNotEqual(schema.check(True, {"type": "number"}, {}), [])
        self.assertNotEqual(schema.check(1, {"const": True}, {}), [])
        self.assertNotEqual(schema.check(True, {"enum": [1, 2]}, {}), [])
        self.assertEqual(schema.check(1, {"const": 1}, {}), [])

    def test_r036_a_whole_number_written_with_a_point_is_an_integer(self) -> None:
        self.assertEqual(schema.check(2.0, {"type": "integer"}, {}), [])
        self.assertNotEqual(schema.check(2.5, {"type": "integer"}, {}), [])

    def test_r036_one_of_means_exactly_one(self) -> None:
        both = {"oneOf": [{"type": "integer"}, {"minimum": 0}]}
        self.assertNotEqual(schema.check(1, both, {}), [])
        self.assertEqual(schema.check(-1, both, {}), [])

    def test_r036_if_then_else(self) -> None:
        rule = {"if": {"properties": {"a": {"const": 1}}}, "then": {"required": ["b"]},
                "else": {"properties": {"b": False}}}
        self.assertEqual(schema.check({"a": 1, "b": 2}, rule, {}), [])
        self.assertNotEqual(schema.check({"a": 1}, rule, {}), [])
        self.assertNotEqual(schema.check({"a": 2, "b": 2}, rule, {}), [])
        self.assertEqual(schema.check({"a": 2}, rule, {}), [])

    def test_r036_contains_items_and_counts(self) -> None:
        rule = {"type": "array", "minItems": 1, "maxItems": 2, "items": {"type": "string"},
                "contains": {"const": "x"}}
        self.assertEqual(schema.check(["x", "y"], rule, {}), [])
        for wrong in ([], ["y"], ["x", "y", "z"], ["x", 1]):
            with self.subTest(wrong=wrong):
                self.assertNotEqual(schema.check(wrong, rule, {}), [])

    def test_r036_a_date_and_time(self) -> None:
        rule = {"type": "string", "format": "date-time"}
        self.assertEqual(schema.check("2026-12-10T10:15:00Z", rule, {}), [])
        for wrong in ("2026-12-10", "2026-13-40T10:15:00Z", "10:15", ""):
            with self.subTest(wrong=wrong):
                self.assertNotEqual(schema.check(wrong, rule, {}), [])


if __name__ == "__main__":
    unittest.main()
