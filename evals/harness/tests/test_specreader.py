"""Tests of reading a project's SPEC.md and holding an eval set to it
(design task T-05; R-004, R-028, R-048; contract C-005, C005-9). Standard
library only.
"""

from __future__ import annotations

import unittest

from portfolio_evals import evalset, specreader
from portfolio_evals.evalset import EvalSetRefused
from portfolio_evals.specreader import SpecRefused

SPEC = """\
# Spec: example

- Status: Approved 2026-12-04
- Brief: approved 2026-12-04

## Functional requirements

### R-001: Answers with a source

- Requirement: The system shall ...

### R-002: Finds the document

### R-003: Proven by tests only

## Eval plan

Some words about the eval set.

#### Thresholds in force

| Requirement | Cases | Must pass at least |
| --- | --- | --- |
| R-001 | 2 | 1 |
| R-002 | 1 | 1 |

#### Thresholds from a later stage

Not read by the harness.

| Requirement | Cases | Must pass at least |
| --- | --- | --- |
| R-003 | 4 | 3 |

## Out of scope
"""


def eval_set(**thresholds):
    data = {
        "schema_version": 1,
        "project": "example",
        "entry_points": {"answer": {"callable": "example.evals:answer", "kind": "answer"}},
        "thresholds": {"R-001": {"min_passed": 1, "of": 2}, "R-002": {"min_passed": 1, "of": 1}},
        "cases": [
            {"id": f"case-{n}", "requirements": [r], "entry_point": "answer",
             "material": "synthetic", "input": {"question": "A question?"},
             "checks": ["has_citation"]}
            for n, r in enumerate(["R-001", "R-001", "R-002"])
        ],
    }
    data["thresholds"].update(thresholds)
    return data


class ReadingASpec(unittest.TestCase):
    def test_r004_the_requirements_are_the_headings_of_the_spec(self) -> None:
        spec = specreader.read(SPEC)
        self.assertEqual(spec.requirements, ("R-001", "R-002", "R-003"))

    def test_r048_the_status_line_says_whether_the_spec_is_approved(self) -> None:
        self.assertIs(specreader.read(SPEC).approved, True)
        for line in ("- Status: Draft, not approved", "- Status: Not started",
                     "- Status: Draft, awaiting the owner's approval"):
            with self.subTest(line=line):
                draft = SPEC.replace("- Status: Approved 2026-12-04", line)
                self.assertIs(specreader.read(draft).approved, False)

    def test_r048_the_thresholds_are_the_one_table_under_the_heading(self) -> None:
        spec = specreader.read(SPEC)
        self.assertEqual(set(spec.thresholds), {"R-001", "R-002"})
        self.assertEqual((spec.thresholds["R-001"].min_passed, spec.thresholds["R-001"].of), (1, 2))

    def test_r048_the_heading_is_found_at_any_level(self) -> None:
        for marks in ("###", "####", "#####"):
            with self.subTest(marks=marks):
                text = SPEC.replace("#### Thresholds in force", f"{marks} Thresholds in force")
                self.assertEqual(len(specreader.read(text).thresholds), 2)

    def refused(self, text: str, *names: str) -> None:
        with self.assertRaises(SpecRefused) as caught:
            specreader.read(text)
        for name in names:
            self.assertIn(name, str(caught.exception))

    def test_r048_a_spec_without_the_heading_is_refused(self) -> None:
        self.refused(SPEC.replace("#### Thresholds in force", "#### Thresholds"),
                     "Thresholds in force")

    def test_r048_the_heading_outside_the_eval_plan_is_not_the_one(self) -> None:
        moved = SPEC.replace("## Eval plan", "## Something else")
        self.refused(moved, "Eval plan")

    def test_r048_a_second_table_under_the_heading_is_refused(self) -> None:
        second = SPEC.replace(
            "| R-002 | 1 | 1 |\n",
            "| R-002 | 1 | 1 |\n\n| Requirement | Cases | Must pass at least |\n"
            "| --- | --- | --- |\n| R-003 | 4 | 3 |\n", 1)
        self.refused(second, "one table")

    def test_r048_text_between_the_heading_and_the_table_is_refused(self) -> None:
        text = SPEC.replace("#### Thresholds in force\n\n",
                            "#### Thresholds in force\n\nThese are the thresholds.\n\n")
        self.refused(text, "directly")

    def test_r048_other_columns_are_refused(self) -> None:
        head = "| Requirement | Cases | Must pass at least |\n| --- | --- | --- |\n| R-001"
        other = "| Requirement | Cases | Must pass |\n| --- | --- | --- |\n| R-001"
        self.refused(SPEC.replace(head, other, 1), "columns")

    def test_r048_a_cell_that_is_not_a_bare_id_or_number_is_refused(self) -> None:
        self.refused(SPEC.replace("| R-001 | 2 | 1 |", "| R-001 | E-1: 2 | 1 of 2 |"), "R-001")
        self.refused(SPEC.replace("| R-001 | 2 | 1 |", "| `R-001` | 2 | 1 |"), "row 1")
        self.refused(SPEC.replace("| R-001 | 2 | 1 |", "| R-001 | 2 | 3 |"), "R-001")

    def test_r048_a_requirement_listed_twice_is_refused(self) -> None:
        self.refused(SPEC.replace("| R-002 | 1 | 1 |", "| R-001 | 2 | 1 |", 1), "R-001")

    def test_r048_a_table_row_for_a_requirement_the_spec_does_not_have_is_refused(self) -> None:
        self.refused(SPEC.replace("| R-002 | 1 | 1 |", "| R-099 | 1 | 1 |", 1), "R-099")

    def test_r042_a_refusal_does_not_repeat_the_specs_text(self) -> None:
        marker = "MARKER-do-not-print"
        with self.assertRaises(SpecRefused) as caught:
            specreader.read(SPEC.replace("| R-001 | 2 | 1 |", f"| R-001 | {marker} | 1 |"))
        self.assertNotIn(marker, str(caught.exception))


class HoldingAnEvalSetToItsSpec(unittest.TestCase):
    def compare(self, data, spec_text=SPEC):
        return specreader.compare(evalset.check(data), specreader.read(spec_text))

    def refused(self, data, *names: str, spec_text=SPEC) -> None:
        with self.assertRaises(EvalSetRefused) as caught:
            self.compare(data, spec_text)
        for name in names:
            self.assertIn(name, str(caught.exception))

    def test_r048_thresholds_equal_to_the_specs_are_accepted(self) -> None:
        self.compare(eval_set())

    def test_r048_a_threshold_that_differs_is_refused_and_named(self) -> None:
        # R-048, first criterion: the spec says 1 of 2, the eval set 0 of 2.
        self.refused(eval_set(**{"R-001": {"min_passed": 0, "of": 2}}), "R-001")

    def test_r048_a_threshold_the_spec_does_not_list_is_refused(self) -> None:
        data = eval_set(**{"R-003": {"min_passed": 1, "of": 1}})
        data["cases"].append(dict(data["cases"][0], id="case-9", requirements=["R-003"]))
        self.refused(data, "R-003")

    def test_r048_a_row_of_the_spec_no_case_names_is_refused(self) -> None:
        # Cases cannot be dropped to escape a threshold.
        data = eval_set()
        data["cases"] = data["cases"][:2]
        del data["thresholds"]["R-002"]
        self.refused(data, "R-002")

    def test_r048_a_spec_that_is_not_approved_is_refused(self) -> None:
        draft = SPEC.replace("- Status: Approved 2026-12-04", "- Status: Draft, not approved")
        self.refused(eval_set(), "approved", spec_text=draft)

    def test_r004_a_case_naming_a_requirement_the_spec_does_not_have_is_refused(self) -> None:
        # R-004, second criterion.
        spec = SPEC.replace("### R-002: Finds the document\n", "").replace(
            "| R-002 | 1 | 1 |\n", "")
        data = eval_set()
        self.refused(data, "R-002", "case-2", spec_text=spec)

    def test_r028_requirements_no_case_names_are_listed(self) -> None:
        # R-028, third criterion: for the result.
        without = self.compare(eval_set())
        self.assertEqual(without, ("R-003",))


if __name__ == "__main__":
    unittest.main()
