"""Reading an eval set from its file (design task T-04; R-002, R-003;
contract C-005, C005-1 and C005-2). These tests read YAML, so they need the
environment `bin/install.sh` builds; they use no key and no network.
"""

from __future__ import annotations

import tempfile
import textwrap
import unittest
from pathlib import Path

from portfolio_evals import evalset_file
from portfolio_evals.evalset import EvalSetRefused

GOOD = """\
schema_version: 1
project: example
entry_points:
  answer: {callable: "example.evals:answer", kind: answer}
thresholds:
  R-001: {min_passed: 1, of: 1}
cases:
  - id: answers-with-source
    requirements: [R-001]
    entry_point: answer
    material: synthetic
    input: {question: "Which language is the service written in?"}
    expected: {outcome: answered}
    checks: [outcome_is, has_citation]
"""


SPEC = """\
# Spec: example

- Status: Approved 2026-12-04

### R-001: Answers with a source

### R-002: Proven by tests only

## Eval plan

### Thresholds in force

| Requirement | Cases | Must pass at least |
| --- | --- | --- |
| R-001 | 1 | 1 |
"""


class FromAFile(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.project = Path(self._tmp.name) / "example"
        (self.project / "evals").mkdir(parents=True)
        (self.project / "platform.yaml").write_text(
            "schema_version: 1\nproject: example\nservice: api\ntarget: railway\n"
            "tests: sh test.sh\n"
        )
        (self.project / "SPEC.md").write_text(SPEC)
        self.file = self.project / "evals" / "eval-set.yaml"

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def load(self, text: str = GOOD):
        self.file.write_text(text)
        return evalset_file.load(self.file)

    def refused(self, text: str, *names: str) -> None:
        with self.assertRaises(EvalSetRefused) as caught:
            self.load(text)
        for name in names:
            self.assertIn(name, str(caught.exception))

    def test_r002_an_eval_set_is_read_from_the_projects_folder(self) -> None:
        loaded = self.load()
        self.assertEqual(loaded.eval_set.project, "example")
        self.assertEqual(len(loaded.eval_set.cases), 1)

    def test_r028_the_specs_requirements_no_case_names_come_with_it(self) -> None:
        self.assertEqual(self.load().requirements_without_case, ("R-002",))

    def test_r048_a_threshold_that_is_not_the_specs_is_refused(self) -> None:
        self.refused(GOOD.replace("{min_passed: 1, of: 1}", "{min_passed: 0, of: 1}"), "R-001")

    def test_r004_a_requirement_the_spec_does_not_have_is_refused(self) -> None:
        text = GOOD.replace("R-001", "R-007")
        self.refused(text, "R-007", "answers-with-source")

    def test_r048_a_project_without_a_spec_is_refused(self) -> None:
        (self.project / "SPEC.md").unlink()
        self.refused(GOOD, "SPEC.md")

    def test_r048_a_spec_whose_thresholds_cannot_be_read_is_refused(self) -> None:
        (self.project / "SPEC.md").write_text(SPEC.replace("Thresholds in force", "Thresholds"))
        self.refused(GOOD, "Thresholds in force")

    def test_r048_a_spec_that_is_not_approved_is_refused(self) -> None:
        (self.project / "SPEC.md").write_text(
            SPEC.replace("- Status: Approved 2026-12-04", "- Status: Draft, not approved")
        )
        self.refused(GOOD, "approved")

    def test_r003_a_file_that_is_not_yaml_is_refused(self) -> None:
        self.refused("cases: [unclosed\n", "YAML")

    def test_r003_a_key_written_twice_is_refused(self) -> None:
        # YAML would keep the last one without a word.
        twice = GOOD.replace("    material: synthetic\n",
                             "    material: synthetic\n    material: published\n")
        self.refused(twice, "material", "twice")

    def test_r003_a_file_that_builds_objects_is_refused(self) -> None:
        self.refused(GOOD + "extra: !!python/object/apply:os.getcwd []\n", "YAML")

    def test_r003_an_eval_set_that_breaks_a_rule_is_refused_with_the_case_named(self) -> None:
        self.refused(GOOD.replace("    material: synthetic\n", ""),
                     "material", "answers-with-source")

    def test_r002_the_project_must_be_the_folder_the_file_is_in(self) -> None:
        # C005-2: `project` equals the project's folder and its platform.yaml.
        self.refused(GOOD.replace("project: example", "project: another"), "project")

    def test_r002_the_project_must_be_the_one_its_description_names(self) -> None:
        (self.project / "platform.yaml").write_text(
            "schema_version: 1\nproject: renamed\nservice: api\ntarget: railway\n"
            "tests: sh test.sh\n"
        )
        self.refused(GOOD, "platform.yaml")

    def test_r002_an_eval_set_outside_any_project_is_refused(self) -> None:
        (self.project / "platform.yaml").unlink()
        self.refused(GOOD, "platform.yaml")

    def split_into_parts(self, *names: str, project: str = "example") -> None:
        # C005-1 since S-27: one description per part, one folder down.
        (self.project / "platform.yaml").unlink()
        for name in names:
            (self.project / name).mkdir(exist_ok=True)
            (self.project / name / "platform.yaml").write_text(
                f"schema_version: 1\nproject: {project}\nservice: {name}\n"
                "target: railway\ntests: sh test.sh\n"
            )

    def test_r002_a_project_with_one_description_per_part_is_read(self) -> None:
        self.split_into_parts("api", "review")
        loaded = self.load()
        self.assertEqual(loaded.eval_set.project, "example")
        self.assertEqual(loaded.requirements_without_case, ("R-002",))

    def test_r002_every_parts_description_must_name_the_project(self) -> None:
        self.split_into_parts("api", "review")
        (self.project / "review" / "platform.yaml").write_text(
            "schema_version: 1\nproject: renamed\nservice: review\ntarget: railway\n"
            "tests: sh test.sh\n"
        )
        self.refused(GOOD, "platform.yaml", "review")

    def test_r002_an_eval_set_inside_a_part_is_refused_with_the_reason(self) -> None:
        self.split_into_parts("api", "review")
        self.file = self.project / "api" / "eval-set.yaml"
        self.refused(GOOD, "part", "SPEC.md")

    def test_r002_parts_without_the_projects_spec_make_no_project(self) -> None:
        self.split_into_parts("api")
        (self.project / "SPEC.md").unlink()
        self.refused(GOOD, "platform.yaml")

    def test_r002_a_description_two_folders_down_makes_no_project(self) -> None:
        (self.project / "platform.yaml").unlink()
        deep = self.project / "services" / "api"
        deep.mkdir(parents=True)
        (deep / "platform.yaml").write_text(
            "schema_version: 1\nproject: example\nservice: api\ntarget: railway\n"
            "tests: sh test.sh\n"
        )
        self.refused(GOOD, "platform.yaml")

    def test_r003_a_missing_file_is_refused(self) -> None:
        with self.assertRaises(EvalSetRefused):
            evalset_file.load(self.project / "evals" / "no-such-file.yaml")

    def test_r042_a_refusal_does_not_repeat_the_files_text(self) -> None:
        marker = "MARKER-do-not-print"
        text = textwrap.dedent(f"""\
            schema_version: 1
            project: example
            cases: [{marker}
            """)
        with self.assertRaises(EvalSetRefused) as caught:
            self.load(text)
        self.assertNotIn(marker, str(caught.exception))


if __name__ == "__main__":
    unittest.main()
