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


class FromAFile(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.project = Path(self._tmp.name) / "example"
        (self.project / "evals").mkdir(parents=True)
        (self.project / "platform.yaml").write_text(
            "schema_version: 1\nproject: example\nservice: api\ntarget: railway\n"
            "tests: sh test.sh\n"
        )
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
        result = self.load()
        self.assertEqual(result.project, "example")
        self.assertEqual(len(result.cases), 1)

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
