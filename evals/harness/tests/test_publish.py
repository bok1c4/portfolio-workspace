"""Tests of `publish` (design tasks T-18 and T-24; R-033 to R-037, R-049;
contract C-010, C010-2 to C010-7). Standard library and git only: results
are built by the harness's own writer from the fake project, and the
results place is a folder made for each test.
"""

from __future__ import annotations

import dataclasses
import datetime
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from portfolio_evals import allowance, publish, result, schema, usagefile
from portfolio_evals.status import ExitStatus
from tests.test_cli import run_main
from tests.test_result import BAD, GOOD, IDENTITY, finished

HARNESS_DIR = Path(__file__).resolve().parents[1]
EXAMPLES = HARNESS_DIR.parent / "contracts" / "examples" / "c-010"
MAIN_IN_CI = {"GITHUB_ACTIONS": "true", "GITHUB_REF": "refs/heads/main"}


def at(day: int, commit: str = IDENTITY.commit) -> result.Identity:
    return dataclasses.replace(
        IDENTITY, commit=commit, ci_run_url=None,
        ran_at=datetime.datetime(2026, 12, day, 10, 15, 0, tzinfo=datetime.UTC))


def document(identity: result.Identity, kind: str = "passed") -> dict:
    if kind == "did_not_finish":
        meter = allowance.Meter(allowance.RUN_UNITS, allowance.RUN_REQUESTS)
        return result.did_not_finish(identity, "no_capacity", meter=meter)
    made = finished(GOOD) if kind == "passed" else finished(GOOD, BAD)
    made.pop("ci_run_url", None)
    for key in ("project", "kind", "commit"):
        made[key] = getattr(identity, key)
    made["id"] = result.run_id(identity)
    made["ran_at"] = f"{identity.ran_at:%Y-%m-%dT%H:%M:%SZ}"
    return made


class Publishing(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name) / "results"
        self.root.mkdir()
        self.job = Path(self._tmp.name) / "job"
        self.job.mkdir()

    def file(self, made: dict | str) -> Path:
        path = self.job / result.FILE_NAME
        path.write_text(made if isinstance(made, str) else json.dumps(made, indent=2))
        return path

    def publish(self, identity: result.Identity, made: dict | str | None = None,
                kind: str = "passed"):
        made = document(identity, kind) if made is None else made
        return publish.publish(self.file(made), root=self.root, identity=identity)

    def index(self, project: str = "example") -> dict:
        made = json.loads((self.root / project / "index.json").read_text())
        self.assertEqual(schema.faults(made), [])
        return made

    def tree(self) -> dict[str, bytes]:
        return {str(p.relative_to(self.root)): p.read_bytes()
                for p in sorted(self.root.rglob("*")) if p.is_file() and ".git" not in p.parts}


class TheListOfResults(Publishing):
    def test_r033_three_runs_are_listed_newest_first_with_the_last_that_passed(self) -> None:
        self.publish(at(10), kind="failed")
        self.publish(at(12), kind="did_not_finish")
        self.publish(at(11))  # published out of order: the list is by time
        index = self.index()
        self.assertEqual([r["id"] for r in index["runs"]],
                         [result.run_id(at(12)), result.run_id(at(11)), result.run_id(at(10))])
        self.assertEqual([r["verdict"] for r in index["runs"]],
                         ["did_not_finish", "passed", "failed"])
        self.assertEqual(index["runs"][0]["reason"], "no_capacity")
        self.assertNotIn("reason", index["runs"][1])
        self.assertEqual(index["last_passed"], result.run_id(at(11)))
        for entry in index["runs"]:
            self.assertEqual(entry["commit"], IDENTITY.commit)
            self.assertEqual(entry["kind"], "eval")
            self.assertTrue((self.root / "example" / entry["file"]).is_file())

    def test_r033_a_finished_run_of_the_list_carries_its_counts_of_cases(self) -> None:
        self.publish(at(10), kind="failed")       # two cases, one passed
        self.publish(at(11))                      # one case, passed
        self.publish(at(12), kind="did_not_finish")
        newest, passed, failed = self.index()["runs"]
        self.assertEqual((passed["cases"], passed["passed"]), (1, 1))
        self.assertEqual((failed["cases"], failed["passed"]), (2, 1))
        # C010-16: no count for a run that did not finish.
        self.assertNotIn("cases", newest)
        self.assertNotIn("passed", newest)

    def test_r033_r036_the_list_names_its_project_and_its_format(self) -> None:
        self.publish(at(10), kind="failed")
        index = self.index()
        self.assertEqual((index["format_version"], index["document"], index["project"]),
                         (1, "index", "example"))
        self.assertIsNone(index["last_passed"])

    def test_r033_c010_2_a_result_is_placed_under_its_project_by_its_id(self) -> None:
        done = self.publish(at(10))
        expected = self.root / "example" / "runs" / f"{result.run_id(at(10))}.json"
        self.assertEqual(done.path, expected)
        self.assertEqual(done.refused, ())
        self.assertEqual(sorted(self.tree()),
                         ["example/index.json", f"example/runs/{expected.name}"])

    def test_r033_two_projects_do_not_touch_each_others_files(self) -> None:
        self.publish(at(10))
        before = self.tree()
        other = dataclasses.replace(at(11), project="other")
        self.publish(other)
        after = self.tree()
        for name, content in before.items():
            self.assertEqual(after[name], content)
        self.assertEqual(self.index("other")["runs"][0]["id"], result.run_id(other))


class APublishedResultNeverChanges(Publishing):
    def test_r034_earlier_results_are_byte_for_byte_the_same(self) -> None:
        self.publish(at(10))
        self.publish(at(11), kind="failed")
        before = {n: c for n, c in self.tree().items() if "/runs/" in n}
        self.publish(at(12))
        after = self.tree()
        for name, content in before.items():
            self.assertEqual(after[name], content)
        self.assertEqual(len([n for n in after if "/runs/" in n]), 3)

    def test_r034_the_published_file_is_the_jobs_file_byte_for_byte(self) -> None:
        done = self.publish(at(10))
        self.assertEqual(done.path.read_bytes(), (self.job / result.FILE_NAME).read_bytes())

    def test_r034_r035_a_result_whose_name_exists_is_not_written_over(self) -> None:
        self.publish(at(10))
        before = self.tree()
        with self.assertRaises(publish.PublishFailed) as failed:
            self.publish(at(10), kind="failed")
        self.assertIn("not published", str(failed.exception))
        self.assertEqual(self.tree(), before)

    def test_r036_a_file_in_the_results_place_that_is_no_result_stops_the_publish(self) -> None:
        self.publish(at(10))
        (self.root / "example" / "runs" / "20261201T000000Z-0000000.json").write_text("{}")
        with self.assertRaises(publish.PublishFailed) as failed:
            self.publish(at(11))
        self.assertIn("20261201T000000Z-0000000.json", str(failed.exception))

    @unittest.skipIf(os.geteuid() == 0, "root writes anywhere")
    def test_r035_a_results_place_that_refuses_the_write_fails_the_publish(self) -> None:
        self.root.chmod(0o500)
        self.addCleanup(self.root.chmod, 0o700)
        with self.assertRaises(publish.PublishFailed) as failed:
            self.publish(at(10))
        self.assertIn("not published", str(failed.exception))


class OnlyWhatTheWorkflowSays(Publishing):
    def refused(self, identity: result.Identity, made: dict) -> dict:
        done = self.publish(identity, made)
        self.assertNotEqual(done.refused, ())
        published = json.loads(done.path.read_text())
        self.assertEqual(schema.faults(published), [])
        self.assertEqual(done.path.name, f"{result.run_id(identity)}.json")
        self.assertEqual(published["verdict"], "did_not_finish")
        self.assertEqual(published["reason"], "result_refused")
        for key in ("project", "kind", "commit"):
            self.assertEqual(published[key], getattr(identity, key))
        self.assertEqual(published["usage"]["workers_ai_units"], 0)
        self.assertEqual(published["usage"]["openrouter_requests"], 0)
        self.assertIs(published["usage"]["lower_bound"], True)
        self.assertEqual(self.index(identity.project)["runs"][0]["reason"], "result_refused")
        return published

    def test_r049_a_file_that_says_otherwise_is_replaced_by_a_refused_result(self) -> None:
        workflow = at(10)
        others = {
            "project": dataclasses.replace(workflow, project="other"),
            "commit": dataclasses.replace(workflow, commit="f" * 40),
            "ran_at": at(9),
        }
        for field, other in others.items():
            with self.subTest(field=field):
                self.setUp()
                made = document(other)
                if field != "ran_at":
                    made["id"] = result.run_id(workflow)  # only the one field differs
                self.refused(workflow, made)
                self.assertFalse((self.root / "other").exists())

    def test_r049_an_id_the_workflow_did_not_give_is_refused(self) -> None:
        made = document(at(10))
        made["id"] = result.run_id(at(11))
        self.refused(at(10), made)

    def test_r049_a_projects_job_cannot_publish_a_judge_measurement(self) -> None:
        measurement = json.loads((EXAMPLES / "result-judge-agreement.json").read_text())
        workflow = result.Identity(
            project="example", kind="eval", commit=measurement["commit"],
            ran_at=datetime.datetime(2026, 12, 9, 9, 0, 0, tzinfo=datetime.UTC))
        measurement["project"] = "example"
        self.refused(workflow, measurement)

    def test_r049_the_evals_job_publishes_only_a_measurement(self) -> None:
        measurement = json.loads((EXAMPLES / "result-judge-agreement.json").read_text())
        workflow = result.Identity(
            project="evals", kind="judge_agreement", commit=measurement["commit"],
            ran_at=datetime.datetime(2026, 12, 9, 9, 0, 0, tzinfo=datetime.UTC))
        done = self.publish(workflow, measurement)
        self.assertEqual(done.refused, ())
        self.assertIsNone(self.index("evals")["last_passed"])  # C010-6: of kind `eval` only
        # A measurement has labelled cases, not cases of an eval set: no counts.
        self.assertNotIn("cases", self.index("evals")["runs"][0])

        eval_result = document(dataclasses.replace(at(10), project="evals"))
        later = dataclasses.replace(workflow, ran_at=at(10).ran_at, commit=IDENTITY.commit)
        published = self.refused(later, eval_result)
        self.assertEqual(published["usage"]["limit_workers_ai_units"], 2000)

    def test_r049_a_workflow_that_names_the_wrong_kind_for_its_project_publishes_nothing(
        self,
    ) -> None:
        for project, kind in (("evals", "eval"), ("example", "judge_agreement")):
            workflow = dataclasses.replace(at(10), project=project, kind=kind)
            with self.subTest(project=project), self.assertRaises(publish.PublishFailed):
                publish.publish(self.file(document(at(10))), root=self.root, identity=workflow)
        self.assertEqual(self.tree(), {})

    def test_r049_a_job_started_again_stands_beside_the_earlier_one(self) -> None:
        self.publish(at(10), kind="failed")
        self.publish(at(11))  # the same commit, a later attempt
        ids = [r["id"] for r in self.index()["runs"]]
        self.assertEqual(ids, [result.run_id(at(11)), result.run_id(at(10))])

    def test_r036_r042_r049_a_file_that_is_no_result_is_refused_and_not_repeated(self) -> None:
        for text in ("MARKER not json", json.dumps({"document": "result", "x": "MARKER"})):
            with self.subTest(text=text[:12]):
                self.setUp()
                self.refused(at(10), text)
                for content in self.tree().values():
                    self.assertNotIn(b"MARKER", content)



class AJobThatLeftNoResult(Publishing):
    def left_none(self, identity: result.Identity, usage: str | None = None,
                  command_failed: bool = True):
        if usage is not None:
            (self.job / usagefile.FILE_NAME).write_text(usage)
        return publish.publish(self.job / result.FILE_NAME, root=self.root, identity=identity,
                               command_failed=command_failed)

    def no_result(self, done, identity: result.Identity) -> dict:
        self.assertIs(done.no_result, True)
        self.assertEqual(done.refused, ())
        self.assertEqual(done.path.name, f"{result.run_id(identity)}.json")
        published = json.loads(done.path.read_text())
        self.assertEqual(schema.faults(published), [])
        self.assertEqual((published["verdict"], published["reason"]),
                         ("did_not_finish", "no_result"))
        self.assertIs(published["usage"]["lower_bound"], True)
        for field in ("cases", "requirements", "checks"):
            self.assertNotIn(field, published)
        self.assertEqual(self.index(identity.project)["runs"][0]["reason"], "no_result")
        return published

    def test_r027_r030_it_gets_a_result_with_the_usage_last_recorded(self) -> None:
        usage = json.dumps({"usage_file_version": 1, "workers_ai_units": 214.0,
                            "openrouter_requests": 1, "estimated": True,
                            "preparation_workers_ai_units": 2.0})
        published = self.no_result(self.left_none(at(10), usage), at(10))
        self.assertEqual(published["usage"], {
            "workers_ai_units": 214.0, "openrouter_requests": 1, "estimated": True,
            "limit_workers_ai_units": 1000, "limit_openrouter_requests": 5,
            "preparation_workers_ai_units": 2.0, "lower_bound": True})
        self.assertEqual(published["commit"], IDENTITY.commit)

    def test_r030_with_no_recorded_usage_its_numbers_are_zero(self) -> None:
        for usage in (None, "MARKER not a usage file"):
            with self.subTest(usage=usage):
                self.setUp()
                published = self.no_result(self.left_none(at(10), usage), at(10))
                self.assertEqual((published["usage"]["workers_ai_units"],
                                  published["usage"]["openrouter_requests"],
                                  published["usage"]["estimated"]), (0, 0, False))
                self.assertNotIn("MARKER", json.dumps(published))

    def test_r027_a_measurement_that_left_none_has_the_measurements_limits(self) -> None:
        workflow = dataclasses.replace(at(10), project="evals", kind="judge_agreement")
        published = self.no_result(self.left_none(workflow), workflow)
        self.assertEqual((published["usage"]["limit_workers_ai_units"],
                          published["usage"]["limit_openrouter_requests"]), (2000, 0))

    def test_r027_a_measurement_that_ended_with_zero_and_no_result_publishes_nothing(
        self,
    ) -> None:
        workflow = dataclasses.replace(at(10), project="evals", kind="judge_agreement")
        self.assertIsNone(self.left_none(workflow, command_failed=False))
        self.assertEqual(self.tree(), {})

    def test_r027_an_eval_job_that_ended_with_zero_and_no_result_gets_no_result(self) -> None:
        # S-20: a run of an eval set always leaves a result, so a missing
        # one is a failure whatever the command's status.
        usage = json.dumps({"usage_file_version": 1, "workers_ai_units": 12.0,
                            "openrouter_requests": 0, "estimated": False})
        done = self.left_none(at(10), usage, command_failed=False)
        published = self.no_result(done, at(10))
        self.assertEqual(published["usage"]["workers_ai_units"], 12.0)
        self.assertIn("ended without writing one", published["reason_detail"])

    def test_r027_a_failed_command_that_left_its_result_publishes_that_result(self) -> None:
        self.file(document(at(10), "failed"))
        done = self.left_none(at(10))
        self.assertIs(done.no_result, False)
        self.assertEqual(json.loads(done.path.read_text())["verdict"], "failed")


def git(root: Path, *args: str) -> str:
    done = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True,
                          check=True)
    return done.stdout


class TheCommand(Publishing):
    def setUp(self) -> None:
        super().setUp()
        git(self.root, "init", "-q")
        git(self.root, "config", "user.name", "Publish test")
        git(self.root, "config", "user.email", "publish-test@example.invalid")
        git(self.root, "config", "commit.gpgsign", "false")

    def command(self, identity: result.Identity, made: dict | None, workflow=MAIN_IN_CI,
                extra=()):
        path = self.job / result.FILE_NAME if made is None else self.file(made)
        argv = ["publish", str(path), *extra, "--results", str(self.root),
                "--project", identity.project, "--kind", identity.kind,
                "--commit", identity.commit, "--ran-at", f"{identity.ran_at:%Y-%m-%dT%H:%M:%SZ}"]
        with mock.patch.dict("os.environ", workflow):
            return run_main(*argv)

    def test_r033_r034_it_ends_0_with_one_commit_of_the_result_and_the_list(self) -> None:
        status, out, err = self.command(at(10), document(at(10)))
        self.assertEqual(status, 0, err)
        self.assertIn(result.run_id(at(10)), out)
        self.assertEqual(git(self.root, "rev-list", "--count", "HEAD").strip(), "1")
        self.assertEqual(sorted(git(self.root, "show", "--name-only", "--format=", "HEAD").split()),
                         ["example/index.json", f"example/runs/{result.run_id(at(10))}.json"])
        self.assertEqual(git(self.root, "status", "--porcelain"), "")

        self.assertEqual(self.command(at(11), document(at(11), "failed"))[0], 0)
        self.assertEqual(git(self.root, "rev-list", "--count", "HEAD").strip(), "2")

    def test_r049_a_refused_file_ends_non_zero_with_the_refused_result_committed(self) -> None:
        status, _, err = self.command(at(10), document(at(9)))
        self.assertEqual(status, ExitStatus.DID_NOT_FINISH.value)
        self.assertIn("refused", err)
        self.assertEqual(self.index()["runs"][0]["reason"], "result_refused")
        self.assertEqual(git(self.root, "status", "--porcelain"), "")

    def test_r027_a_failed_job_with_no_file_ends_0_with_the_no_result_result_committed(
        self,
    ) -> None:
        status, out, err = self.command(at(10), None, extra=("--command-failed",))
        self.assertEqual(status, 0, err)
        self.assertIn("no_result", out)
        self.assertEqual(self.index()["runs"][0]["reason"], "no_result")
        self.assertEqual(git(self.root, "rev-list", "--count", "HEAD").strip(), "1")
        self.assertEqual(git(self.root, "status", "--porcelain"), "")

    def test_r027_r015_a_measurement_with_no_file_and_no_failure_ends_0_with_nothing(
        self,
    ) -> None:
        workflow = dataclasses.replace(at(10), project="evals", kind="judge_agreement")
        status, out, err = self.command(workflow, None)
        self.assertEqual(status, 0, err)
        self.assertIn("nothing to publish", out.lower())
        self.assertEqual(self.tree(), {})
        self.assertEqual(git(self.root, "status", "--porcelain"), "")

    def test_r027_an_eval_job_with_no_file_and_no_failure_fails_the_publish(self) -> None:
        # S-20: status zero and no result is how a project's code that ended
        # the process itself would look (OQ-063).
        status, _, err = self.command(at(10), None)
        self.assertEqual(status, ExitStatus.DID_NOT_FINISH.value)
        self.assertIn("left no result", err)
        self.assertEqual(self.index()["runs"][0]["reason"], "no_result")
        self.assertEqual(git(self.root, "rev-list", "--count", "HEAD").strip(), "1")
        self.assertEqual(git(self.root, "status", "--porcelain"), "")

    def test_r037_outside_a_run_on_main_in_ci_it_does_nothing(self) -> None:
        for workflow in ({"GITHUB_ACTIONS": "true", "GITHUB_REF": "refs/pull/7/merge"},
                         {"GITHUB_ACTIONS": "", "GITHUB_REF": ""}):
            with self.subTest(workflow=workflow):
                status, _, err = self.command(at(10), document(at(10)), workflow)
                self.assertEqual(status, ExitStatus.HARNESS_FAILED.value)
                self.assertIn("main", err)
        self.assertEqual(self.tree(), {})

    def test_r035_a_result_that_cannot_be_published_ends_non_zero_and_says_so(self) -> None:
        self.assertEqual(self.command(at(10), document(at(10)))[0], 0)
        status, _, err = self.command(at(10), document(at(10)))
        self.assertEqual(status, ExitStatus.HARNESS_FAILED.value)
        self.assertIn("not published", err)
        self.assertEqual(git(self.root, "rev-list", "--count", "HEAD").strip(), "1")

    def test_r035_a_results_place_that_is_no_checkout_ends_non_zero(self) -> None:
        plain = Path(self._tmp.name) / "plain"
        plain.mkdir()
        self.root = plain
        with mock.patch.dict("os.environ", {"GIT_CEILING_DIRECTORIES": self._tmp.name}):
            status, _, err = self.command(at(10), document(at(10)))
        self.assertEqual(status, ExitStatus.HARNESS_FAILED.value)
        self.assertIn("not published", err)

    def test_r049_a_start_time_or_commit_the_command_cannot_read_is_a_misuse(self) -> None:
        for flag, value in (("--ran-at", "yesterday"), ("--commit", "abc"), ("--kind", "other")):
            argv = ["publish", str(self.file(document(at(10)))), "--results", str(self.root),
                    "--project", "example", "--kind", "eval", "--commit", IDENTITY.commit,
                    "--ran-at", "2026-12-10T10:15:00Z"]
            argv[argv.index(flag) + 1] = value
            with self.subTest(flag=flag), mock.patch.dict("os.environ", MAIN_IN_CI):
                self.assertEqual(run_main(*argv)[0], ExitStatus.HARNESS_FAILED.value)
        self.assertEqual(self.tree(), {})


if __name__ == "__main__":
    unittest.main()
