"""The command on real eval set files (design tasks T-01, T-04, T-07; R-001,
R-003, R-024). These read YAML, so they need the environment
`bin/install.sh` builds; no key, no network, no model call.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HARNESS_DIR = Path(__file__).resolve().parents[1]

SPEC = """\
# Spec: example

- Status: Approved 2026-12-04

### R-001: Answers with a source

## Eval plan

### Thresholds in force

| Requirement | Cases | Must pass at least |
| --- | --- | --- |
| R-001 | 1 | 1 |
"""

EVAL_SET = """\
schema_version: 1
project: example
entry_points:
  answer: {callable: "tests.fake_project.entry:answer", kind: answer}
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


class TheCommandOnAFile(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.project = Path(self._tmp.name) / "example"
        (self.project / "evals").mkdir(parents=True)
        (self.project / "platform.yaml").write_text("schema_version: 1\nproject: example\n")
        (self.project / "SPEC.md").write_text(SPEC)
        self.file = self.project / "evals" / "eval-set.yaml"

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def command(self, text: str | None, extra: dict | None = None) -> subprocess.CompletedProcess:
        if text is not None:
            self.file.write_text(text)
        # Not a run on main in CI, whatever machine runs this test.
        env = {k: v for k, v in os.environ.items()
               if not k.startswith(("EVALS_", "GITHUB_")) and k != "PLATFORM_ENVIRONMENT"}
        env.update(extra or {})
        env["PYTHONPATH"] = str(HARNESS_DIR)
        return subprocess.run(
            [sys.executable, "-m", "portfolio_evals", "run", str(self.file)],
            env=env, capture_output=True, text=True, timeout=60, check=False,
        )

    def test_r003_a_faulty_eval_set_ends_with_status_3_and_names_the_fault(self) -> None:
        done = self.command(EVAL_SET.replace("    material: synthetic\n", ""))
        self.assertEqual(done.returncode, 3)
        self.assertIn("material", done.stderr)
        self.assertIn("answers-with-source", done.stderr)
        self.assertNotIn("Traceback", done.stderr)

    def test_r003_a_missing_eval_set_file_ends_with_status_3(self) -> None:
        done = self.command(None)
        self.assertEqual(done.returncode, 3)

    def test_r048_thresholds_that_are_not_the_specs_end_with_status_3(self) -> None:
        done = self.command(EVAL_SET.replace("{min_passed: 1, of: 1}", "{min_passed: 0, of: 1}"))
        self.assertEqual(done.returncode, 3)
        self.assertIn("R-001", done.stderr)

    def test_r003_an_entry_point_that_cannot_be_found_ends_with_status_3(self) -> None:
        done = self.command(EVAL_SET.replace("entry:answer", "entry:no_such_function"))
        self.assertEqual(done.returncode, 3)
        self.assertIn("answer", done.stderr)

    def test_r026_without_the_environment_a_good_eval_set_is_not_run(self) -> None:
        done = self.command(EVAL_SET)
        self.assertEqual(done.returncode, 2, done.stderr)
        self.assertIn("not started in development", done.stdout)
        self.assertNotIn("Traceback", done.stderr)

    def test_r024_r026_in_development_a_good_eval_set_runs_to_its_verdict(self) -> None:
        # The fake project's entry point calls no model.
        done = self.command(EVAL_SET, {"PLATFORM_ENVIRONMENT": "development"})
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("passed", done.stdout)


if __name__ == "__main__":
    unittest.main()
