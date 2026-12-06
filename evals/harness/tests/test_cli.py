"""Tests of the command and its exit statuses (design task T-01).

Each test names the requirement of evals/SPEC.md it proves. They use the
standard library only, so they run with no install and no network.
"""

from __future__ import annotations

import ast
import io
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from portfolio_evals import cli, judges
from portfolio_evals.status import ExitStatus

HARNESS_DIR = Path(__file__).resolve().parents[1]

# Every way the standard library reads an environment variable.
ENVIRONMENT_NAMES = frozenset({"environ", "environb", "getenv", "getenvb"})
# The functions of `cli.py` that may touch the environment: the one reader
# of the declared variables, and the two that set and remove EVALS_DRY_RUN
# (S-22; C005-16).
ENVIRONMENT_FUNCTIONS = frozenset({"_workflow_variables", "_dry_run_variable",
                                   "_no_dry_run_variable"})


def run_main(*argv: str) -> tuple[int, str, str]:
    """Run the command in process; return its status and what it printed."""
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        status = cli.main(list(argv))
    return status, out.getvalue(), err.getvalue()


class ExitStatusValues(unittest.TestCase):
    def test_r024_only_passed_is_zero(self) -> None:
        # R-024: exit status zero only when the run finished and every
        # requirement was met.
        zero = [s for s in ExitStatus if s.value == 0]
        self.assertEqual(zero, [ExitStatus.PASSED])

    def test_r024_failed_unfinished_and_refused_are_three_different_values(self) -> None:
        # R-024, fifth criterion: three different non-zero values.
        three = {
            ExitStatus.FAILED.value,
            ExitStatus.DID_NOT_FINISH.value,
            ExitStatus.REFUSED.value,
        }
        self.assertEqual(len(three), 3)
        self.assertNotIn(0, three)

    def test_r024_the_values_are_those_of_c005_11(self) -> None:
        # C005-11 fixes the numbers a person reading a run sees.
        self.assertEqual(
            {s.name: s.value for s in ExitStatus},
            {
                "PASSED": 0,
                "FAILED": 1,
                "DID_NOT_FINISH": 2,
                "REFUSED": 3,
                "HARNESS_FAILED": 4,
            },
        )


class TheCommand(unittest.TestCase):
    def test_r001_run_takes_one_eval_set_file(self) -> None:
        # R-001: one command, started with the project's eval set.
        with mock.patch.object(cli, "run_eval_set", return_value=ExitStatus.PASSED) as run:
            status, _, _ = run_main("run", "eval-set.yaml")
        self.assertEqual(status, 0)
        run.assert_called_once()
        self.assertEqual(run.call_args.kwargs["eval_set"], Path("eval-set.yaml"))
        self.assertIs(run.call_args.kwargs["dry"], False)

    def test_r001_run_without_an_eval_set_is_not_started(self) -> None:
        with mock.patch.object(cli, "run_eval_set") as run:
            status, _, err = run_main("run")
        run.assert_not_called()
        self.assertEqual(status, ExitStatus.HARNESS_FAILED.value)
        self.assertIn("eval set", err)

    def test_r001_run_with_two_eval_sets_is_not_started(self) -> None:
        # R-001, second criterion: each run runs one project's cases only.
        with mock.patch.object(cli, "run_eval_set") as run:
            status, _, _ = run_main("run", "a.yaml", "b.yaml")
        run.assert_not_called()
        self.assertEqual(status, ExitStatus.HARNESS_FAILED.value)

    def test_r009_dry_is_passed_on_to_the_run(self) -> None:
        # R-009: the same command offers a dry run.
        with mock.patch.object(cli, "run_eval_set", return_value=ExitStatus.PASSED) as run:
            run_main("run", "--dry", "eval-set.yaml")
        self.assertIs(run.call_args.kwargs["dry"], True)

    def test_r024_the_commands_status_is_the_runs_verdict(self) -> None:
        for verdict in ExitStatus:
            with self.subTest(verdict=verdict.name):
                with mock.patch.object(cli, "run_eval_set", return_value=verdict):
                    status, _, _ = run_main("run", "eval-set.yaml")
                self.assertEqual(status, verdict.value)

    def test_r024_an_unexpected_error_ends_with_a_non_zero_status(self) -> None:
        # R-024, fourth criterion: a harness that itself fails is not a pass.
        with mock.patch.object(cli, "run_eval_set", side_effect=RuntimeError("boom")):
            status, _, err = run_main("run", "eval-set.yaml")
        self.assertEqual(status, ExitStatus.HARNESS_FAILED.value)
        self.assertIn("RuntimeError", err)

    def test_r024_project_code_that_exits_with_0_is_never_a_pass(self) -> None:
        # Whatever slips past the runner: an exit raised while an eval set is
        # being run is the harness failing, never the status it carries.
        for code in (0, None, 1, "text"):
            with self.subTest(code=code), mock.patch.object(
                cli, "run_eval_set", side_effect=SystemExit(code)
            ):
                status, _, err = run_main("run", "eval-set.yaml")
                self.assertEqual(status, ExitStatus.HARNESS_FAILED.value)
                self.assertIn("SystemExit", err)

    def test_r042_an_unexpected_error_is_reported_by_its_kind_only(self) -> None:
        # R-042, second criterion: the text of an error is never written.
        marker = "MARKER-do-not-print"
        with mock.patch.object(cli, "run_eval_set", side_effect=RuntimeError(marker)):
            _, out, err = run_main("run", "eval-set.yaml")
        self.assertNotIn(marker, out + err)

    def test_r024_an_unknown_command_or_option_ends_non_zero(self) -> None:
        for argv in (["frobnicate"], ["run", "--no-such-option", "x.yaml"], []):
            with self.subTest(argv=argv):
                status, _, _ = run_main(*argv)
                self.assertEqual(status, ExitStatus.HARNESS_FAILED.value)


class NothingRelaxesARun(unittest.TestCase):
    def test_r025_the_declared_options_are_exactly_the_known_ones(self) -> None:
        # R-025: no option makes a run pass below its thresholds. The options
        # are declared in one table; this test lists them, so adding one means
        # changing this test and looking at R-025 and R-008 again.
        declared = {(o.command, o.flag) for o in cli.OPTIONS}
        # The options of `publish` say where the results place is and who
        # the run is, as the workflow gives it (R-049); none reaches a run.
        # `measure` is told the one judge it measures (R-046).
        self.assertEqual(declared, {
            ("run", "--dry"), ("publish", "--command-failed"),
            ("publish", "--results"), ("publish", "--project"),
            ("publish", "--kind"), ("publish", "--commit"), ("publish", "--ran-at"),
            ("measure", "--judge"),
        })
        self.assertEqual({o.flag for o in cli.OPTIONS if o.command == "run"}, {"--dry"})

    def test_r025_the_parser_accepts_no_option_outside_the_table(self) -> None:
        parser = cli.build_parser()
        found = set()
        for command, sub in cli.subparsers_of(parser).items():
            for action in sub._actions:
                for flag in action.option_strings:
                    if flag not in ("-h", "--help"):
                        found.add((command, flag))
        self.assertEqual(found, {(o.command, o.flag) for o in cli.OPTIONS})

    def test_r025_the_harness_reads_only_the_variables_it_declares(self) -> None:
        # R-025: no variable may relax a run. The harness declares the
        # environment variables it reads in `VARIABLES_READ`. This test reads
        # the package's source and fails when the environment is touched
        # anywhere but in the one function that reads exactly those names,
        # and the two that set and remove `EVALS_DRY_RUN` alone (S-22).
        found = set()
        for source in sorted((HARNESS_DIR / "portfolio_evals").rglob("*.py")):
            tree = ast.parse(source.read_text(), filename=str(source))
            inside = {
                id(node)
                for function in ast.walk(tree)
                if isinstance(function, ast.FunctionDef)
                and function.name in ENVIRONMENT_FUNCTIONS
                and source.name == "cli.py"
                for node in ast.walk(function)
            }
            for node in ast.walk(tree):
                name = None
                if isinstance(node, ast.Attribute) and node.attr in ENVIRONMENT_NAMES:
                    name = node.attr
                elif isinstance(node, ast.Name) and node.id in ENVIRONMENT_NAMES:
                    name = node.id
                elif isinstance(node, ast.ImportFrom) and node.module == "os":
                    hits = [a.name for a in node.names if a.name in ENVIRONMENT_NAMES]
                    name = hits[0] if hits else None
                if name is not None and id(node) not in inside:
                    found.add(f"{source.relative_to(HARNESS_DIR)}:{node.lineno}: {name}")
        self.assertEqual(found, set(), "the harness touches the environment")

    def test_r009_r025_the_dry_run_variable_is_set_and_put_back_and_nothing_else(
        self,
    ) -> None:
        for before in ({}, {"EVALS_DRY_RUN": "0"}, {"EVALS_DRY_RUN": "1"}):
            with self.subTest(before=before):
                others = {"GITHUB_TOKEN": "MARKER", "EVALS_PROJECT": "example"}
                with mock.patch.dict("os.environ", {**others, **before}, clear=True):
                    with cli._dry_run_variable():
                        self.assertEqual(dict(os.environ), {**others, "EVALS_DRY_RUN": "1"})
                    self.assertEqual(dict(os.environ), {**others, **before})

    def test_r009_the_dry_run_variable_is_put_back_however_the_dry_run_ends(self) -> None:
        with mock.patch.dict("os.environ", {}, clear=True):
            with self.assertRaises(RuntimeError), cli._dry_run_variable():
                raise RuntimeError("the dry run failed")
            self.assertNotIn("EVALS_DRY_RUN", os.environ)

    def test_r025_a_real_run_removes_the_dry_run_variable_and_nothing_else(self) -> None:
        others = {"GITHUB_TOKEN": "MARKER", "EVALS_PROJECT": "example"}
        for before in ({}, {"EVALS_DRY_RUN": "1"}, {"EVALS_DRY_RUN": "yes"}):
            with self.subTest(before=before):
                with mock.patch.dict("os.environ", {**others, **before}, clear=True):
                    cli._no_dry_run_variable()
                    self.assertEqual(dict(os.environ), others)

    def test_r025_the_one_reader_returns_only_declared_variables(self) -> None:
        everything = {"GITHUB_ACTIONS": "true", "GITHUB_REF": "refs/heads/main",
                      "EVALS_PROJECT": "example", "EVALS_RELAX": "1", "GITHUB_TOKEN": "MARKER",
                      "PLATFORM_ENVIRONMENT": "development", "CLOUDFLARE_GATEWAY_TOKEN": "MARKER",
                      "PLATFORM_GATEWAY_URL": "MARKER", "COUNT_STORE_SECRET": "MARKER",
                      "PLATFORM_COUNT_STORE_URL": "MARKER"}
        with mock.patch.dict("os.environ", everything, clear=True):
            self.assertEqual(cli._workflow_variables(),
                             {"GITHUB_ACTIONS": "true", "GITHUB_REF": "refs/heads/main",
                              "EVALS_PROJECT": "example", "PLATFORM_ENVIRONMENT": "development"})

    def test_r025_the_harness_declares_exactly_the_workflow_variables(self) -> None:
        # Adding a variable means changing this test and looking at R-025
        # again. The two GitHub sets say whether this is a run on main in CI;
        # the EVALS_ values say who such a run is and where its result goes
        # (R-049; set by the gate's eval job, OQ-066); EVALS_RESULTS_ROOT is
        # where such a run reads the judges' measurements (R-014; agreed with
        # platform in P-010 (2)), which can verify a judge but never relax
        # a run; PLATFORM_ENVIRONMENT says whether a run may start (R-026),
        # the one variable of C009-2 a consumer may read (C-009 version
        # 0.5). None is a key.
        self.assertEqual(tuple(cli.VARIABLES_READ), (
            "GITHUB_ACTIONS", "GITHUB_REF", "GITHUB_SHA", "GITHUB_SERVER_URL",
            "GITHUB_REPOSITORY", "GITHUB_RUN_ID", "EVALS_PROJECT", "EVALS_KIND",
            "EVALS_RAN_AT", "EVALS_RESULT_DIR", "EVALS_RESULTS_ROOT",
            "PLATFORM_ENVIRONMENT"))

    def test_r026_the_environment_is_taken_only_in_its_exact_form(self) -> None:
        # C009-2: exactly `development` or `production`; anything else is
        # neither, as the library takes it.
        for value, taken in (("development", "development"), ("production", "production"),
                             ("", None), ("Development", None), (" development", None),
                             ("dev", None), ("staging", None)):
            with self.subTest(value=value), mock.patch.dict(
                    "os.environ", {"PLATFORM_ENVIRONMENT": value}, clear=True):
                self.assertEqual(cli._environment(), taken)
        with mock.patch.dict("os.environ", {}, clear=True):
            self.assertIsNone(cli._environment())

    def test_r025_the_declared_variables_can_only_refuse(self) -> None:
        # Whatever the variables hold, an eval set that cannot be read never
        # passes: they decide whether this is a run on main, who it is and
        # where its result goes, and can refuse; they cannot make it pass.
        identity = {"GITHUB_SHA": "0" * 40, "EVALS_PROJECT": "example",
                    "EVALS_KIND": "eval", "EVALS_RAN_AT": "2026-12-06T17:27:18Z",
                    "PLATFORM_ENVIRONMENT": "development"}
        for value in ("true", "false", "", "1"):
            for ref in ("refs/heads/main", "refs/pull/7/merge", ""):
                with self.subTest(actions=value, ref=ref), \
                        tempfile.TemporaryDirectory() as folder, mock.patch.dict(
                    "os.environ", {"GITHUB_ACTIONS": value, "GITHUB_REF": ref,
                                   "EVALS_RESULT_DIR": folder, **identity}
                ):
                    for argv in (["run", "no-such-file.yaml"],
                                 ["run", "--dry", "no-such-file.yaml"]):
                        status, _, _ = run_main(*argv)
                        self.assertNotEqual(status, 0)

    def test_r008_no_option_repeats_a_case(self) -> None:
        # R-008, second criterion, as far as it can be said before a runner
        # exists: no declared option is about repeating or retrying.
        for option in cli.OPTIONS:
            for word in ("repeat", "retry", "rerun", "again", "attempt"):
                self.assertNotIn(word, option.flag)


class TheMeasureCommandLine(unittest.TestCase):
    """What `measure` refuses before it reads anything (T-17; R-046)."""

    def test_r046_two_judges_in_one_measurement_are_refused(self) -> None:
        candidate = judges.load()[0]
        status, out, err = run_main("measure", "labels.yaml", "--judge", candidate,
                                    "--judge", candidate)
        self.assertEqual(status, ExitStatus.HARNESS_FAILED.value)
        self.assertIn("exactly one judge", err)

    def test_r046_two_label_sets_in_one_measurement_are_refused(self) -> None:
        status, out, err = run_main("measure", "a.yaml", "b.yaml", "--judge", judges.load()[0])
        self.assertEqual(status, ExitStatus.HARNESS_FAILED.value)

    def test_r046_a_measurement_needs_a_judge(self) -> None:
        status, out, err = run_main("measure", "labels.yaml")
        self.assertEqual(status, ExitStatus.HARNESS_FAILED.value)
        self.assertIn("--judge", err)

    def test_r014_a_judge_that_is_not_on_the_list_of_judges_is_refused(self) -> None:
        status, out, err = run_main("measure", "labels.yaml", "--judge",
                                    "workers-ai/MARKER-not-listed")
        self.assertEqual(status, ExitStatus.HARNESS_FAILED.value)
        self.assertIn("list of judges", err)
        self.assertNotIn("MARKER", err)


if __name__ == "__main__":
    unittest.main()
