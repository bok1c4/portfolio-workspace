"""Tests of a measurement of one judge on one judged check against the
owner's labels (design task T-17; R-015, R-016, R-023, R-026, R-027, R-037,
R-046). Standard library only: the library's `generate` is replaced by a
stand-in that answers as told, so no model is called. Through platform's
fakes: `tests_on_fakes/test_measure_real.py`.
"""

from __future__ import annotations

import datetime
import io
import json
import tempfile
import unittest
from dataclasses import dataclass
from pathlib import Path

from portfolio_evals import ending, judges, labels, measure, result, schema, usagefile
from portfolio_evals.checks import judged
from portfolio_evals.status import ExitStatus
from tests.test_labels import DIGEST, label_data

JUDGE = "workers-ai/@cf/example/named"
FAMILIES = {JUDGE: "family-b"}
IDENTITY = result.Identity(
    project="evals", kind="judge_agreement", commit="89abcde" + "0" * 33,
    ran_at=datetime.datetime(2026, 12, 9, 9, 0, 0, tzinfo=datetime.UTC),
    ci_run_url="https://github.com/bok1c4/portfolio-workspace/actions/runs/2",
)


class Refusal(Exception):
    """Stands in for platform's NoCapacity."""


REFUSALS = ((Refusal, "no_capacity"),)


@dataclass(frozen=True)
class Usage:
    input_tokens: int = 1800
    output_tokens: int = 60
    allowance_amount: float | None = 80.0
    allowance_measure: str = "workers_ai.unit"


@dataclass(frozen=True)
class Answer:
    text: str | None
    usage: Usage
    provider: str = "workers-ai"
    model: str = "@cf/example/named"
    fell_back: bool = False


class Judge:
    """Answers each call with the next of `scores`; `None` is unreadable."""

    def __init__(self, scores, *, units=80.0, refuse_at=None):
        self.scores = list(scores)
        self.units = units
        self.refuse_at = refuse_at
        self.asked: list[dict] = []

    def __call__(self, messages, response_format=None, model=None, **options):
        self.asked.append({"messages": messages, "model": model,
                           "response_format": response_format})
        if self.refuse_at is not None and len(self.asked) == self.refuse_at:
            raise Refusal("refused")
        score = self.scores.pop(0)
        text = ("It is not a verdict." if score is None
                else json.dumps({"verdict": score, "reason": f"Judged {score}."}))
        return Answer(text, Usage(allowance_amount=self.units))


def owner_scores(passes=10, fails=10):
    return ["pass"] * passes + ["fail"] * fails


class AMeasurement(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.folder = Path(self._tmp.name) / "out"
        self.out = io.StringIO()
        self.left: list[int] = []
        self.label_set = labels.check(label_data(), DIGEST)

    def measure(self, judge, *, label_set=None, on_main=True, environment="development",
                deadline=None):
        return measure.run(
            label_set or self.label_set, JUDGE, deadline or ending.Deadline(),
            environment=environment,
            identity=IDENTITY if on_main else None, folder=self.folder if on_main else None,
            families=FAMILIES, refusals=REFUSALS, generate=judge, out=self.out,
            leave=self.left.append,
        )

    def written(self) -> dict:
        self.assertEqual(sorted(p.name for p in self.folder.iterdir()),
                         [result.FILE_NAME, usagefile.FILE_NAME])
        document = json.loads((self.folder / result.FILE_NAME).read_text())
        self.assertEqual(schema.faults(document), [])
        return document

    def did_not_finish(self, reason: str) -> dict:
        document = self.written()
        self.assertEqual(document["verdict"], "did_not_finish")
        self.assertEqual(document["reason"], reason)
        for field in ("agreements", "labelled_cases", "eval_set"):
            self.assertNotIn(field, document)
        self.assertEqual(document["attempted"], {
            "check": "supported_by_sources",
            "judge": {"provider": "workers-ai", "model": "@cf/example/named",
                      "family": "family-b"},
            "instructions_version": judged.instructions("supported_by_sources").version,
            "label_set_digest": DIGEST,
        })
        return document


class Agreement(AMeasurement):
    def test_r015_19_of_20_is_reported_as_19_of_20_and_passes(self) -> None:
        scores = owner_scores()
        scores[3] = "fail"  # the owner passed it
        status = self.measure(Judge(scores))
        self.assertIs(status, ExitStatus.PASSED)
        document = self.written()
        self.assertEqual(document["verdict"], "passed")
        self.assertEqual(document["kind"], "judge_agreement")
        self.assertEqual(document["project"], "evals")
        [agreement] = document["agreements"]
        self.assertEqual((agreement["cases"], agreement["agreed"], agreement["share"]),
                         (20, 19, 0.95))
        self.assertIn("19 of 20", self.out.getvalue())

    def test_r015_the_record_names_judge_instructions_labels_date_and_both_disagreements(
        self,
    ) -> None:
        scores = owner_scores()
        scores[0] = "fail"   # owner passed, judge failed
        scores[15] = "pass"  # owner failed, judge passed
        scores[16] = "pass"
        self.measure(Judge(scores))
        document = self.written()
        [agreement] = document["agreements"]
        self.assertEqual(agreement["check"], "supported_by_sources")
        self.assertEqual(agreement["judge"], {"provider": "workers-ai",
                                              "model": "@cf/example/named",
                                              "family": "family-b"})
        self.assertEqual(agreement["instructions_version"],
                         judged.instructions("supported_by_sources").version)
        self.assertEqual(agreement["label_set_digest"], DIGEST)
        self.assertEqual(agreement["measured_at"], "2026-12-09T09:00:00Z")
        self.assertEqual(agreement["owner_pass_judge_fail"], 1)
        self.assertEqual(agreement["owner_fail_judge_pass"], 2)
        self.assertEqual(document["eval_set"], {"schema_version": 1, "digest": DIGEST,
                                                "cases": 20})

    def test_r032_under_the_bar_the_measurement_is_finished_and_failed(self) -> None:
        scores = owner_scores()
        scores[0] = scores[1] = scores[2] = "fail"  # 17 of 20
        self.assertIs(self.measure(Judge(scores)), ExitStatus.FAILED)
        document = self.written()
        self.assertEqual(document["verdict"], "failed")
        self.assertEqual(document["agreements"][0]["agreed"], 17)

    def test_r015_each_labelled_case_shows_what_the_judge_was_shown_and_both_scores(
        self,
    ) -> None:
        scores = owner_scores()
        scores[19] = "pass"
        self.measure(Judge(scores))
        cases = self.written()["labelled_cases"]
        self.assertEqual(len(cases), 20)
        self.assertEqual(cases[0], {
            "id": "label-01", "material": "synthetic",
            "shown": {"input": {"question": "Question 1?"}, "answer": "Answer 1.",
                      "passages": ["Passage 1."]},
            "owner_label": "pass", "judge_score": "pass", "reason": "Judged pass.",
            "agreed": True,
        })
        self.assertEqual((cases[19]["owner_label"], cases[19]["judge_score"],
                          cases[19]["agreed"]), ("fail", "pass", False))

    def test_r044_the_judge_is_shown_the_labelled_case_as_a_project_case_would_be(
        self,
    ) -> None:
        judge = Judge(owner_scores())
        self.measure(judge)
        self.assertEqual(len(judge.asked), 20)
        first = judge.asked[0]
        self.assertEqual(first["model"], JUDGE)
        self.assertEqual(first["messages"][0]["content"],
                         judged.instructions("supported_by_sources").text)
        self.assertEqual(json.loads(first["messages"][1]["content"]),
                         self.label_set.cases[0].shown)
        self.assertEqual(first["response_format"], judged.RESPONSE_FORMAT)

    def test_r046_a_measurement_of_1600_units_finishes(self) -> None:
        self.assertIs(self.measure(Judge(owner_scores(), units=80.0)), ExitStatus.PASSED)
        document = self.written()
        self.assertEqual(document["usage"]["workers_ai_units"], 1600.0)
        self.assertEqual(document["usage"]["limit_workers_ai_units"], 2000)

    def test_r037_off_main_it_says_its_agreement_and_writes_no_file(self) -> None:
        self.assertIs(self.measure(Judge(owner_scores()), on_main=False), ExitStatus.PASSED)
        self.assertFalse(self.folder.exists())
        self.assertIn("20 of 20", self.out.getvalue())

    def test_r015_the_judges_verified_from_a_published_measurement_read_it_back(self) -> None:
        # What `measure` writes is what `judges` reads (T-16).
        self.measure(Judge(owner_scores()))
        document = self.written()
        root = Path(self._tmp.name) / "results"
        runs = root / "evals" / "runs"
        runs.mkdir(parents=True)
        (runs / f"{document['id']}.json").write_text(json.dumps(document))
        [verified] = judges.verified(root, ["supported_by_sources"], [JUDGE])[
            "supported_by_sources"]
        self.assertEqual(verified.agreement["run_id"], document["id"])


class WhatEndsAMeasurementEarly(AMeasurement):
    def test_r046_at_2000_units_with_cases_left_it_ends_with_no_agreement(self) -> None:
        judge = Judge(owner_scores(), units=100.0)
        self.label_set = labels.check(label_data(passes=11, fails=10), DIGEST)
        self.assertIs(self.measure(judge), ExitStatus.DID_NOT_FINISH)
        self.did_not_finish("run_allowance_used")
        self.assertEqual(len(judge.asked), 20)  # the 21st call was not made

    def test_r046_a_last_call_that_crosses_2000_units_gets_no_agreement(self) -> None:
        self.assertIs(self.measure(Judge(owner_scores(), units=101.0)),
                      ExitStatus.DID_NOT_FINISH)
        document = self.did_not_finish("run_allowance_used")
        self.assertEqual(document["usage"]["workers_ai_units"], 2020.0)

    def test_r020_usage_no_call_reported_ends_with_no_agreement(self) -> None:
        self.assertIs(self.measure(Judge(owner_scores(), units=None)),
                      ExitStatus.DID_NOT_FINISH)
        self.did_not_finish("usage_unknown")

    def test_r011_an_unreadable_answer_ends_it_and_its_call_is_counted(self) -> None:
        scores = owner_scores()
        scores[4] = None
        self.assertIs(self.measure(Judge(scores)), ExitStatus.DID_NOT_FINISH)
        document = self.did_not_finish("judge_answer_unreadable")
        self.assertEqual(document["usage"]["workers_ai_units"], 400.0)

    def test_r022_a_refused_call_ends_it_with_the_refusals_reason(self) -> None:
        self.assertIs(self.measure(Judge(owner_scores(), refuse_at=3)),
                      ExitStatus.DID_NOT_FINISH)
        self.did_not_finish("no_capacity")

    def test_r026_outside_development_it_ends_before_any_call(self) -> None:
        judge = Judge(owner_scores())
        self.assertIs(self.measure(judge, environment="production"), ExitStatus.DID_NOT_FINISH)
        self.did_not_finish("wrong_environment")
        self.assertEqual(judge.asked, [])

    def test_r023_a_deadline_that_passed_ends_it(self) -> None:
        class Passed:
            passed = True
            left = 0.0

        judge = Judge(owner_scores())
        self.assertIs(self.measure(judge, deadline=Passed()), ExitStatus.DID_NOT_FINISH)
        self.did_not_finish("time_limit")
        self.assertEqual(judge.asked, [])

    def test_r046_r049_it_is_a_measurement_of_evals_or_nothing(self) -> None:
        for identity in (
            result.Identity("evals", "eval", IDENTITY.commit, IDENTITY.ran_at),
            result.Identity("ask-boris", "judge_agreement", IDENTITY.commit, IDENTITY.ran_at),
        ):
            with self.subTest(identity=identity), self.assertRaises(ValueError):
                measure.run(self.label_set, JUDGE, ending.Deadline(),
                            environment="development", identity=identity,
                            folder=self.folder, families=FAMILIES, generate=Judge([]),
                            out=self.out, leave=self.left.append)


if __name__ == "__main__":
    unittest.main()
