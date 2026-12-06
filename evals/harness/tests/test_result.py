"""Tests of the result writer (design task T-11; R-027 to R-031, R-036,
R-037, R-042; contract C-010). Standard library only.
"""

from __future__ import annotations

import datetime
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from portfolio_evals import allowance, result, runner, schema
from tests.fake_project import entry
from tests.test_runner import case, eval_set

COMMIT = "0123456789abcdef0123456789abcdef01234567"
IDENTITY = result.Identity(
    project="example", kind="eval", commit=COMMIT,
    ran_at=datetime.datetime(2026, 12, 10, 10, 15, 0, tzinfo=datetime.UTC),
    ci_run_url="https://github.com/bok1c4/portfolio-workspace/actions/runs/1",
)
FAMILIES = {"workers-ai/example-model": "family-a"}


def meter() -> allowance.Meter:
    return allowance.Meter(allowance.RUN_UNITS, allowance.RUN_REQUESTS)


def finished(*cases, prepared=None, without_case=("R-003",), families=FAMILIES, used=None):
    entry.RECEIVED.clear()
    cases_ = eval_set(*cases)
    used = used or meter()
    results = runner.run_cases(cases_, meter=used)
    return result.finished(IDENTITY, cases_, results, requirements_without_case=without_case,
                           meter=used, prepared=prepared, families=families)


GOOD = case("answers", "Which language?", checks=("outcome_is", "has_citation"))
BAD = case("weather", "weather?")  # declined, so outcome_is fails
RETRIEVAL = case("finds", "Which documents?", checks=("source_in_top_k",),
                 expected={"sources_required": ["docs/design.md"], "k": 1},
                 entry_point="retrieve")


class TheRunsIdentity(unittest.TestCase):
    def test_r049_the_id_is_the_start_time_and_the_start_of_the_commit(self) -> None:
        self.assertEqual(result.run_id(IDENTITY), "20261210T101500Z-0123456")

    def test_r049_a_start_time_that_is_not_utc_is_refused(self) -> None:
        naive = datetime.datetime(2026, 12, 10, 10, 15, 0)
        with self.assertRaises(ValueError):
            result.Identity(project="example", kind="eval", commit=COMMIT, ran_at=naive)


class AFinishedRun(unittest.TestCase):
    def test_r028_r036_a_passed_run_is_a_valid_result(self) -> None:
        document = finished(GOOD, RETRIEVAL)
        self.assertEqual(schema.faults(document), [])
        self.assertEqual(document["format_version"], 1)
        self.assertEqual(document["verdict"], "passed")
        self.assertEqual((document["project"], document["commit"], document["kind"]),
                         ("example", COMMIT, "eval"))
        self.assertEqual(document["ran_at"], "2026-12-10T10:15:00Z")
        self.assertEqual(document["id"], "20261210T101500Z-0123456")
        self.assertEqual(document["harness_version"], "0.1.0")

    def test_r028_a_failed_run_is_a_valid_result_too(self) -> None:
        document = finished(GOOD, BAD)
        self.assertEqual(schema.faults(document), [])
        self.assertEqual(document["verdict"], "failed")

    def test_r028_the_eval_sets_version_digest_and_size(self) -> None:
        document = finished(GOOD, BAD)
        self.assertEqual(document["eval_set"]["schema_version"], 1)
        self.assertTrue(document["eval_set"]["digest"].startswith("sha256:"))
        self.assertEqual(document["eval_set"]["cases"], 2)

    def test_r028_each_requirements_cases_passes_and_threshold(self) -> None:
        document = finished(GOOD, BAD)
        self.assertEqual(document["requirements"], [
            {"id": "R-001", "cases": 2, "passed": 1, "min_passed": 2,
             "must_pass_failed": 0, "met": False}])

    def test_r028_requirements_no_case_names_are_listed(self) -> None:
        self.assertEqual(finished(GOOD)["requirements_without_case"], ["R-003"])

    def test_r028_each_checks_totals(self) -> None:
        document = finished(GOOD, BAD)
        self.assertEqual(document["checks"], [
            {"name": "outcome_is", "kind": "fixed", "cases": 2, "passed": 1},
            {"name": "has_citation", "kind": "fixed", "cases": 1, "passed": 1}])

    def test_r028_r029_a_case_shows_its_text_and_its_scores(self) -> None:
        shown = finished(GOOD)["cases"][0]
        self.assertEqual(shown["id"], "answers")
        self.assertEqual(shown["requirements"], ["R-001"])
        self.assertEqual(shown["material"], "synthetic")
        self.assertEqual(shown["entry_point"], "answer")
        self.assertEqual(shown["input"], {"question": "Which language?"})
        self.assertEqual(shown["expected"], {"outcome": "answered"})
        self.assertEqual(shown["output"], {
            "outcome": "answered", "text": "The service is written in Go.",
            "citations": [{"source": "docs/design.md", "text": "The service is written in Go."}]})
        self.assertIs(shown["passed"], True)
        self.assertEqual(shown["checks"], [
            {"name": "outcome_is", "kind": "fixed", "passed": True},
            {"name": "has_citation", "kind": "fixed", "passed": True}])

    def test_r029_a_retrieval_case_shows_its_sources(self) -> None:
        shown = finished(RETRIEVAL)["cases"][0]
        self.assertEqual(shown["output"], {"sources": ["docs/design.md", "README.md"]})

    def test_r028_the_models_that_answered_with_their_family(self) -> None:
        shown = finished(GOOD)["cases"][0]
        self.assertEqual(shown["answered_by"], [
            {"provider": "workers-ai", "model": "example-model", "family": "family-a",
             "fell_back": False}])

    def test_r028_an_embedding_model_did_not_answer(self) -> None:
        self.assertEqual(finished(RETRIEVAL)["cases"][0]["answered_by"], [])

    def test_r028_what_each_case_used(self) -> None:
        shown = finished(GOOD)["cases"][0]
        self.assertEqual(shown["calls"], {"text_calls": 1, "embedding_calls": 1,
                                          "workers_ai_units": 3.0, "openrouter_requests": 0})
        self.assertEqual(shown["judge_calls"], {"calls": 0, "workers_ai_units": 0})

    def test_r028_what_the_run_used(self) -> None:
        document = finished(GOOD, RETRIEVAL)
        self.assertEqual(document["usage"], {
            "workers_ai_units": 4.5, "openrouter_requests": 0, "estimated": False,
            "limit_workers_ai_units": 1000, "limit_openrouter_requests": 5})

    def test_r045_preparation_is_shown_apart(self) -> None:
        prepared = allowance.Meter(250)
        prepared.add([entry.call_using(190, kind="embedding")])
        usage = finished(GOOD, prepared=prepared)["usage"]
        self.assertEqual(usage["preparation_workers_ai_units"], 190)
        self.assertEqual(usage["workers_ai_units"], 3.0)

    def test_r020_an_estimated_total_is_marked(self) -> None:
        used = meter()
        used.add([entry.call_using(None)])
        self.assertIs(finished(GOOD, used=used)["usage"]["estimated"], True)

    def test_r007_r042_a_case_whose_feature_raised_shows_the_kind_of_error(self) -> None:
        document = finished(case("crashes", "crash?"), GOOD)
        shown = document["cases"][0]
        self.assertEqual(shown["error"], "RuntimeError")
        self.assertNotIn("output", shown)
        self.assertIs(shown["passed"], False)
        self.assertNotIn("MARKER", json.dumps(document))
        self.assertEqual(schema.faults(document), [])

    def test_r020_a_case_that_raised_makes_the_runs_total_estimated(self) -> None:
        document = finished(case("crashes", "crash?"), GOOD)
        self.assertIs(document["usage"]["estimated"], True)
        self.assertEqual(schema.faults(document), [])

    def test_r028_no_judge_was_used_when_no_check_is_judged(self) -> None:
        self.assertEqual(finished(GOOD)["judges"], [])

    def test_r031_how_far_it_can_be_repeated(self) -> None:
        document = finished(GOOD)
        self.assertIsNone(document["sampling"]["settings"])
        self.assertEqual(document["sampling"]["note"], result.NO_SAMPLING)
        self.assertIn("second run on the same commit may score differently", result.NO_SAMPLING)
        self.assertIn(result.NOT_MEASURED_VARIANCE, document["not_measured"])

    def test_r021_the_skipped_check_of_the_days_share_is_listed(self) -> None:
        self.assertIn(result.NOT_MEASURED_DAILY_SHARE, finished(GOOD)["not_measured"])

    def test_r020_a_run_over_its_allowance_gets_no_finished_result(self) -> None:
        entry.RECEIVED.clear()
        cases_, used = eval_set(GOOD), meter()
        results = runner.run_cases(cases_, meter=used)
        used.add([entry.call_using(1040)])
        with self.assertRaises(ValueError):
            result.finished(IDENTITY, cases_, results, requirements_without_case=(),
                            meter=used, prepared=None, families=FAMILIES)

    def test_r020_a_run_whose_usage_is_unknown_gets_no_finished_result(self) -> None:
        used = meter()
        used.add([entry.call_using(None)])
        entry.RECEIVED.clear()
        cases_ = eval_set(case("a", "crash?"))
        results = runner.run_cases(cases_, meter=used)
        with self.assertRaises(ValueError):
            result.finished(IDENTITY, cases_, results, requirements_without_case=(),
                            meter=used, prepared=None, families=FAMILIES)

    def test_r012_a_case_still_waiting_for_a_judge_gets_no_finished_result(self) -> None:
        judged = case("judged", "Which language?",
                      checks=("outcome_is", "supported_by_sources"))
        with self.assertRaises(ValueError):
            finished(judged)


class AJudgedCase(unittest.TestCase):
    def judged_result(self, *verdicts):
        from tests.test_runner import POINTED, Judge

        entry.RECEIVED.clear()
        cases_ = eval_set(case("judged", "Which language?",
                               checks=("outcome_is", "supported_by_sources",
                                       "states_reference_points"), expected=POINTED))
        used = meter()
        results = runner.run_cases(cases_, meter=used, judge=Judge(*verdicts))
        families = dict(FAMILIES, **{"openrouter/example/judge": "family-b"})
        return result.finished(IDENTITY, cases_, results, requirements_without_case=(),
                               meter=used, prepared=None, families=families)

    def test_r028_a_judged_check_shows_its_score_who_judged_it_and_the_reason(self) -> None:
        document = self.judged_result(True, False)
        self.assertEqual(schema.faults(document), [])
        shown = document["cases"][0]
        judge = {"provider": "openrouter", "model": "example/judge", "family": "family-b"}
        self.assertEqual(shown["checks"], [
            {"name": "outcome_is", "kind": "fixed", "passed": True},
            {"name": "supported_by_sources", "kind": "judged", "passed": True,
             "judged_by": judge, "reason": "One sentence."},
            {"name": "states_reference_points", "kind": "judged", "passed": False,
             "judged_by": judge, "reason": "One sentence."},
        ])
        self.assertIs(shown["passed"], False)

    def test_r028_r020_a_case_shows_what_judging_it_used(self) -> None:
        shown = self.judged_result(True, True)["cases"][0]
        # Two OpenRouter requests, which are no Workers AI units.
        self.assertEqual(shown["judge_calls"], {"calls": 2, "workers_ai_units": 0})
        # The judge's calls are not the feature's.
        self.assertEqual(shown["calls"]["text_calls"], 1)
        self.assertNotIn("example/judge", [m["model"] for m in shown["answered_by"]])

    def test_r028_the_check_totals_count_judged_scores(self) -> None:
        document = self.judged_result(True, False)
        totals = {t["name"]: t for t in document["checks"]}
        self.assertEqual(totals["supported_by_sources"],
                         {"name": "supported_by_sources", "kind": "judged", "cases": 1,
                          "passed": 1, "not_judged": 0})
        self.assertEqual(totals["states_reference_points"]["passed"], 0)

    def test_r020_the_run_counts_the_judges_calls(self) -> None:
        document = self.judged_result(True, True)
        self.assertEqual(document["usage"]["openrouter_requests"], 2)


class ARunThatDidNotFinish(unittest.TestCase):
    def test_r030_it_holds_the_reason_the_commit_and_the_usage_and_no_score(self) -> None:
        used = meter()
        used.add([entry.call_using(388)])
        document = result.did_not_finish(IDENTITY, "limit_reached", meter=used)
        self.assertEqual(schema.faults(document), [])
        self.assertEqual(document["verdict"], "did_not_finish")
        self.assertEqual(document["reason"], "limit_reached")
        self.assertEqual(document["commit"], COMMIT)
        self.assertEqual(document["usage"]["workers_ai_units"], 388)
        for field in ("cases", "requirements", "checks", "judges", "eval_set"):
            self.assertNotIn(field, document)

    def test_r030_every_reason_of_c010_the_harness_gives_is_valid(self) -> None:
        for reason in result.REASONS:
            with self.subTest(reason=reason):
                document = result.did_not_finish(IDENTITY, reason, meter=meter())
                self.assertEqual(schema.faults(document), [])
                self.assertTrue(document["reason_detail"])

    def test_r030_a_reason_c010_does_not_list_is_refused(self) -> None:
        with self.assertRaises(ValueError):
            result.did_not_finish(IDENTITY, "something_else", meter=meter())

    def test_r020_unknown_usage_is_shown_as_a_lower_bound(self) -> None:
        used = meter()
        used.add([entry.call_using(None), entry.call_using(1, "openrouter.request")])
        document = result.did_not_finish(IDENTITY, "usage_unknown", meter=used)
        self.assertEqual(schema.faults(document), [])
        self.assertIs(document["usage"]["lower_bound"], True)
        self.assertEqual(document["usage"]["workers_ai_units"], 0)
        self.assertEqual(document["usage"]["openrouter_requests"], 1)

    def test_r045_a_failed_preparation_shows_no_preparation_figure_it_cannot_trust(self) -> None:
        document = result.did_not_finish(IDENTITY, "preparation_failed", meter=meter())
        self.assertNotIn("preparation_workers_ai_units", document["usage"])


class WritingTheFile(unittest.TestCase):
    def test_r027_one_result_file_is_written(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = result.write(finished(GOOD), Path(folder) / "out")
            self.assertEqual(path.name, "result.json")
            self.assertEqual([p.name for p in path.parent.iterdir()], ["result.json"])
            self.assertEqual(schema.faults(json.loads(path.read_text(encoding="utf-8"))), [])

    def test_r027_passed_failed_and_did_not_finish_each_leave_one(self) -> None:
        documents = (finished(GOOD), finished(BAD),
                     result.did_not_finish(IDENTITY, "time_limit", meter=meter()))
        for document in documents:
            with self.subTest(verdict=document["verdict"]), tempfile.TemporaryDirectory() as folder:
                written = json.loads(result.write(document, Path(folder)).read_text("utf-8"))
                self.assertEqual(written, document)

    def test_r036_a_result_the_schema_refuses_is_not_written(self) -> None:
        document = finished(GOOD)
        document["verdict"] = "failed"
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(result.ResultInvalid):
                result.write(document, Path(folder))
            self.assertEqual(list(Path(folder).iterdir()), [])

    def test_r034_a_result_already_there_is_not_written_over(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            result.write(finished(GOOD), Path(folder))
            with self.assertRaises(FileExistsError):
                result.write(finished(BAD), Path(folder))


class AWriteThatFails(unittest.TestCase):
    def test_r027_a_write_cut_short_leaves_no_partial_result(self) -> None:
        # The file appears under its name only once it is whole.
        document = finished(GOOD)
        with tempfile.TemporaryDirectory() as folder:
            with mock.patch("json.dump", side_effect=OSError("disk")):
                with self.assertRaises(OSError):
                    result.write(document, Path(folder))
            self.assertEqual(list(Path(folder).iterdir()), [])
            # and a later write is not blocked by what the first left
            self.assertEqual(result.write(document, Path(folder)).name, "result.json")

    def test_r036_a_number_that_is_not_finite_is_never_written(self) -> None:
        document = finished(GOOD)
        document["usage"]["workers_ai_units"] = float("inf")
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises((result.ResultInvalid, ValueError)):
                result.write(document, Path(folder))
            self.assertEqual(list(Path(folder).iterdir()), [])

    def test_r034_two_writers_cannot_both_leave_a_result(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            result.write(finished(GOOD), Path(folder))
            with self.assertRaises(FileExistsError):
                result.write(finished(BAD), Path(folder))
            self.assertEqual([p.name for p in Path(folder).iterdir()], ["result.json"])


class OnlyOnMain(unittest.TestCase):
    MAIN = {"GITHUB_ACTIONS": "true", "GITHUB_REF": "refs/heads/main"}

    def test_r037_a_run_on_main_in_ci_writes_a_result(self) -> None:
        self.assertIs(result.on_main_in_ci(self.MAIN, dry=False), True)

    def test_r037_nothing_else_does(self) -> None:
        others = (
            ({}, False),
            (self.MAIN, True),  # a dry run
            ({"GITHUB_REF": "refs/heads/main"}, False),  # someone's machine
            ({"GITHUB_ACTIONS": "true", "GITHUB_REF": "refs/pull/7/merge"}, False),
            ({"GITHUB_ACTIONS": "true", "GITHUB_REF": "refs/heads/main-2"}, False),
            ({"GITHUB_ACTIONS": "false", "GITHUB_REF": "refs/heads/main"}, False),
        )
        for environ, dry in others:
            with self.subTest(environ=environ, dry=dry):
                self.assertIs(result.on_main_in_ci(environ, dry=dry), False)


class NothingSecret(unittest.TestCase):
    def test_r042_no_value_of_the_environment_reaches_a_result(self) -> None:
        markers = {name: f"MARKER-{name}" for name in (
            "CLOUDFLARE_API_TOKEN", "OPENROUTER_API_KEY", "PLATFORM_GATEWAY_TOKEN",
            "GITHUB_TOKEN", "HOME", "USER")}
        with mock.patch.dict(os.environ, markers):
            documents = (finished(GOOD, BAD, case("crashes", "crash?")),
                         result.did_not_finish(IDENTITY, "harness_error", meter=meter()))
        for document in documents:
            self.assertNotIn("MARKER", json.dumps(document))


if __name__ == "__main__":
    unittest.main()
