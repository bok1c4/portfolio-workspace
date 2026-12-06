"""A real run started by the command (R-024, R-026, R-027, R-037, R-049;
OQ-066). In process, on the fake project; the fake project's entry points
call no model, so no key and no network are needed.
"""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from portfolio_evals import result, schema, usagefile
from portfolio_evals.status import ExitStatus
from tests.fake_project import entry
from tests.test_cli import run_main
from tests_on_fakes.test_cli_run import EVAL_SET, SPEC

COMMIT = "0123456789abcdef0123456789abcdef01234567"
NOT_IN_CI = {"GITHUB_ACTIONS": "", "GITHUB_REF": ""}
FAILING = EVAL_SET.replace('"Which language is the service written in?"', '"weather?"')


class TheCommandRuns(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        root = Path(self._tmp.name)
        self.project = root / "example"
        (self.project / "evals").mkdir(parents=True)
        (self.project / "platform.yaml").write_text("schema_version: 1\nproject: example\n")
        (self.project / "SPEC.md").write_text(SPEC)
        self.file = self.project / "evals" / "eval-set.yaml"
        self.file.write_text(EVAL_SET)
        self.out = root / "result"
        self.out.mkdir()
        entry.RECEIVED.clear()
        # Nothing of the machine's own workflow may leak into a test.
        names = [n for n in os.environ
                 if n.startswith(("EVALS_", "GITHUB_")) or n == "PLATFORM_ENVIRONMENT"]
        patch = mock.patch.dict(os.environ)
        patch.start()
        self.addCleanup(patch.stop)
        for name in names:
            del os.environ[name]

    def on_main(self, **changes: str | None) -> dict[str, str]:
        workflow = {
            "GITHUB_ACTIONS": "true", "GITHUB_REF": "refs/heads/main", "GITHUB_SHA": COMMIT,
            "GITHUB_SERVER_URL": "https://github.com", "GITHUB_REPOSITORY": "owner/repo",
            "GITHUB_RUN_ID": "47597335806",
            "EVALS_PROJECT": "example", "EVALS_KIND": "eval",
            "EVALS_RAN_AT": "2026-12-06T17:27:18Z", "EVALS_RESULT_DIR": str(self.out),
        }
        for name, value in changes.items():
            if value is None:
                workflow.pop(name)
            else:
                workflow[name] = value
        return workflow

    def run_command(self, workflow: dict[str, str], *, environment: str | None = "development"):
        variables = dict(workflow)
        if environment is not None:
            variables["PLATFORM_ENVIRONMENT"] = environment
        with mock.patch.dict(os.environ, variables):
            return run_main("run", str(self.file))

    def written(self) -> dict:
        document = json.loads((self.out / result.FILE_NAME).read_text())
        self.assertEqual(schema.faults(document), [])
        return document


class OutsideDevelopment(TheCommandRuns):
    def test_r026_a_run_outside_development_ends_before_any_call(self) -> None:
        for environment in ("production", None, "", "Development", "staging"):
            with self.subTest(environment=environment):
                entry.RECEIVED.clear()
                status, out, _ = self.run_command(NOT_IN_CI, environment=environment)
                self.assertEqual(status, ExitStatus.DID_NOT_FINISH.value)
                self.assertEqual(entry.RECEIVED, [])
                self.assertIn("not started in development", out)

    def test_r026_r027_on_main_it_leaves_a_result_with_that_reason(self) -> None:
        status, _, _ = self.run_command(self.on_main(), environment="production")
        self.assertEqual(status, ExitStatus.DID_NOT_FINISH.value)
        self.assertEqual(self.written()["reason"], "wrong_environment")
        self.assertEqual(entry.RECEIVED, [])


class InDevelopment(TheCommandRuns):
    def test_r024_r037_not_on_main_it_ends_with_its_verdict_and_writes_nothing(self) -> None:
        self.assertEqual(self.run_command(NOT_IN_CI)[0], ExitStatus.PASSED.value)
        self.file.write_text(FAILING)
        status, out, _ = self.run_command(NOT_IN_CI)
        self.assertEqual(status, ExitStatus.FAILED.value)
        self.assertIn("R-001", out)
        self.assertEqual(list(self.out.iterdir()), [])
        self.assertEqual(len(entry.RECEIVED), 2)

    def test_r027_r049_on_main_the_result_carries_the_workflows_values(self) -> None:
        status, _, err = self.run_command(self.on_main())
        self.assertEqual(status, ExitStatus.PASSED.value, err)
        document = self.written()
        self.assertEqual(
            {k: document[k] for k in ("id", "project", "kind", "commit", "ran_at", "verdict")},
            {"id": "20261206T172718Z-0123456", "project": "example", "kind": "eval",
             "commit": COMMIT, "ran_at": "2026-12-06T17:27:18Z", "verdict": "passed"})
        self.assertEqual(document["ci_run_url"],
                         "https://github.com/owner/repo/actions/runs/47597335806")
        self.assertTrue((self.out / usagefile.FILE_NAME).is_file())

    def test_r027_a_failed_run_on_main_leaves_its_result_and_ends_1(self) -> None:
        self.file.write_text(FAILING)
        self.assertEqual(self.run_command(self.on_main())[0], ExitStatus.FAILED.value)
        self.assertEqual(self.written()["verdict"], "failed")

    def test_r049_without_the_runs_address_the_result_names_none(self) -> None:
        for name in ("GITHUB_SERVER_URL", "GITHUB_REPOSITORY", "GITHUB_RUN_ID"):
            with self.subTest(missing=name):
                for path in self.out.iterdir():
                    path.unlink()
                self.assertEqual(self.run_command(self.on_main(**{name: None}))[0], 0)
                self.assertNotIn("ci_run_url", self.written())

    def test_r003_r027_on_main_a_refused_eval_set_leaves_a_result(self) -> None:
        self.file.write_text(EVAL_SET.replace("    material: synthetic\n", ""))
        status, _, err = self.run_command(self.on_main())
        self.assertEqual(status, ExitStatus.REFUSED.value)
        self.assertIn("material", err)
        document = self.written()
        self.assertEqual((document["verdict"], document["reason"]),
                         ("did_not_finish", "invalid_eval_set"))
        self.assertEqual(entry.RECEIVED, [])

    def test_r049_on_main_a_workflow_value_missing_or_wrong_fails_before_anything(self) -> None:
        wrong = {
            "GITHUB_SHA": [None, "abc", COMMIT.upper()],
            "EVALS_PROJECT": [None, "", "../other"],
            "EVALS_KIND": [None, "judge_agreement", "other"],
            "EVALS_RAN_AT": [None, "yesterday", "2026-12-06T17:27:18+01:00"],
            "EVALS_RESULT_DIR": [None, ""],
        }
        for name, values in wrong.items():
            for value in values:
                with self.subTest(name=name, value=value):
                    status, out, err = self.run_command(self.on_main(**{name: value}))
                    self.assertEqual(status, ExitStatus.HARNESS_FAILED.value)
                    self.assertIn(name, err)
                    if value:
                        self.assertNotIn(value, err)
        self.assertEqual(entry.RECEIVED, [])
        self.assertEqual(list(self.out.iterdir()), [])


JUDGED = EVAL_SET.replace("checks: [outcome_is, has_citation]",
                          "checks: [outcome_is, has_citation, supported_by_sources]")


class TheResultsRoot(TheCommandRuns):
    """Where a run on `main` reads the judges' measurements (R-014): the
    checkout the gate's eval job names in `EVALS_RESULTS_ROOT` (P-010 (2),
    agreed with platform in its OQ-072)."""

    def handed(self, workflow: dict[str, str]) -> object:
        from portfolio_evals import realrun

        with mock.patch.object(realrun, "run", wraps=realrun.run) as run:
            self.run_command(workflow)
        return run.call_args.kwargs["results_root"]

    def test_r014_on_main_the_run_is_handed_the_checkout_the_workflow_names(self) -> None:
        checkout = Path(self._tmp.name) / "eval-results"
        checkout.mkdir()
        self.assertEqual(self.handed(self.on_main(EVALS_RESULTS_ROOT=str(checkout))), checkout)

    def test_r014_on_main_without_the_variable_the_run_is_handed_none(self) -> None:
        for workflow in (self.on_main(), self.on_main(EVALS_RESULTS_ROOT="")):
            with self.subTest(workflow=workflow.get("EVALS_RESULTS_ROOT")):
                for path in self.out.iterdir():
                    path.unlink()
                self.assertIsNone(self.handed(workflow))

    def test_r014_r037_off_main_the_variable_is_not_read(self) -> None:
        checkout = Path(self._tmp.name) / "eval-results"
        checkout.mkdir()
        self.assertIsNone(self.handed(dict(NOT_IN_CI, EVALS_RESULTS_ROOT=str(checkout))))

    def test_r014_r027_a_judged_set_with_an_empty_checkout_ends_before_any_call(self) -> None:
        checkout = Path(self._tmp.name) / "eval-results"
        checkout.mkdir()
        self.file.write_text(JUDGED)
        status, out, err = self.run_command(self.on_main(EVALS_RESULTS_ROOT=str(checkout)))
        self.assertEqual(status, ExitStatus.DID_NOT_FINISH.value)
        self.assertEqual(self.written()["reason"], "judge_not_verified")
        self.assertEqual(entry.RECEIVED, [])


if __name__ == "__main__":
    unittest.main()
