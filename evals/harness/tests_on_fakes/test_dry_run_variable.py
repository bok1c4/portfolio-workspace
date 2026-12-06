"""The variable that tells a project's code it is called by a dry run
(amendment S-22; C005-16; R-009, R-025). In process, from the command, on
the fake project; no key and no network.
"""

from __future__ import annotations

import os
from pathlib import Path
from unittest import mock

from portfolio_evals.status import ExitStatus
from tests.fake_project import entry
from tests.test_cli import run_main
from tests_on_fakes.test_command_run import NOT_IN_CI, TheCommandRuns

STORE = Path(__file__).resolve().parents[3] / "platform" / "store"

LOOKING = """\
schema_version: 1
project: example
entry_points:
  answer: {callable: "tests.fake_project.entry:answer_and_look", kind: answer}
prepare: {callable: "tests.fake_project.entry:prepare_and_look", max_units: 10}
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


class TheDryRunVariable(TheCommandRuns):
    def setUp(self) -> None:
        super().setUp()
        self.file.write_text(LOOKING)
        entry.DRY_RUN_SEEN.clear()
        os.environ.pop("EVALS_DRY_RUN", None)

    def command(self, *options: str, before: str | None = None):
        # The dry run starts platform's fakes, which find their store here.
        variables = dict(NOT_IN_CI, PLATFORM_ENVIRONMENT="development",
                         PLATFORM_STORE_DIR=str(STORE))
        if before is not None:
            variables["EVALS_DRY_RUN"] = before
        with mock.patch.dict(os.environ, variables):
            status, out, err = run_main("run", str(self.file), *options)
            after = os.environ.get("EVALS_DRY_RUN")
        return status, after

    def test_r009_a_dry_run_shows_the_projects_code_the_value_1(self) -> None:
        status, after = self.command("--dry")
        self.assertEqual(status, ExitStatus.PASSED.value)
        self.assertEqual(entry.DRY_RUN_SEEN, [("prepare", "1"), ("entry point", "1")])
        self.assertIsNone(after)

    def test_r009_after_a_dry_run_the_variable_is_as_it_was(self) -> None:
        for before in ("0", "1"):
            with self.subTest(before=before):
                entry.DRY_RUN_SEEN.clear()
                status, after = self.command("--dry", before=before)
                self.assertEqual(entry.DRY_RUN_SEEN, [("prepare", "1"), ("entry point", "1")])
                self.assertEqual(after, before)

    def test_r009_a_refused_dry_run_puts_the_variable_back_too(self) -> None:
        self.file.write_text(LOOKING.replace("schema_version: 1", "schema_version: 9"))
        status, after = self.command("--dry", before="0")
        self.assertEqual(status, ExitStatus.REFUSED.value)
        self.assertEqual(after, "0")

    def test_r025_a_real_run_never_shows_the_variable_to_the_projects_code(self) -> None:
        for before in (None, "1"):
            with self.subTest(before=before):
                entry.DRY_RUN_SEEN.clear()
                status, after = self.command(before=before)
                self.assertEqual(status, ExitStatus.PASSED.value)
                self.assertEqual(entry.DRY_RUN_SEEN,
                                 [("prepare", None), ("entry point", None)])
                self.assertIsNone(after)
