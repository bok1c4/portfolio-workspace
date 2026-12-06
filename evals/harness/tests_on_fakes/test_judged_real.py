"""The judged checks through platform's library and its fakes (design task
T-15; R-011, R-012, R-022, R-040, R-044). No key and no network: the fake
gateway answers the judge's calls with scripted text.

The fake project's entry points call no model, so every request the fake
gateway sees is one the harness made itself.
"""

from __future__ import annotations

import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from portfolio_platform_fakes.gateway import Step
from portfolio_platform_fakes.model_access import ModelAccessFakes

from portfolio_evals import ending, realrun, result, runner, schema
from portfolio_evals.checks import judged
from portfolio_evals.evalset import Loaded
from portfolio_evals.status import ExitStatus
from tests.test_judges import FAMILIES, Results
from tests.test_result import IDENTITY
from tests.test_runner import POINTED, case, eval_set

STORE = Path(__file__).resolve().parents[3] / "platform" / "store"
_STORE_DIR = mock.patch.dict(os.environ, {"PLATFORM_STORE_DIR": str(STORE)})


def setUpModule() -> None:  # noqa: N802 - unittest's name
    _STORE_DIR.start()


def tearDownModule() -> None:  # noqa: N802
    _STORE_DIR.stop()


# On the fakes' allowed list (`ALLOWED_NAMES`), as a named judge must be (C009-7).
JUDGE = "openrouter/example/judge"
BOTH = ("outcome_is", "supported_by_sources", "states_reference_points")
MARKER = "MARKER-must-not-reach-the-judge"
# Variables that hold keys or tokens in CI or on a developer's machine, and
# one of no meaning, each holding the marker for the length of the test.
PLANTED = {
    name: f"{MARKER}-{name}"
    for name in ("OPENROUTER_API_KEY", "CLOUDFLARE_API_TOKEN", "CLOUDFLARE_ACCOUNT_ID",
                 "GITHUB_TOKEN", "ANTHROPIC_API_KEY", "OPENAI_API_KEY", "NEON_API_KEY",
                 "RAILWAY_TOKEN", "EVALS_SOMETHING_ELSE")
}


def _fakes() -> ModelAccessFakes:
    # The example limits allow two OpenRouter requests a day; these tests
    # make up to three judge calls.
    return ModelAccessFakes(limits={"share.openrouter": 10})


def judge_with(model: str = JUDGE):
    def judge(case_, output, check):
        return judged.judge(check, case_, output, model)

    return judge


def run(*cases):
    return runner.run_cases(eval_set(*cases), stop_on=ending.stop_on(ending.library_refusals()),
                            judge=judge_with())


def answer(word: str) -> Step:
    return Step(text=json.dumps({"verdict": word, "reason": "The passage says so."}))


class TheJudgesCalls(unittest.TestCase):
    def test_r040_r012_the_harness_calls_once_for_each_judged_check_and_no_more(self) -> None:
        with _fakes() as fakes:
            fakes.gateway.openrouter = answer("pass")
            results = run(
                case("two", "Which language?", checks=BOTH, expected=POINTED),
                case("one", "Which language?", checks=("outcome_is", "supported_by_sources")),
                case("failed", "weather?", checks=BOTH, expected=POINTED),
                case("fixed", "Which language?"),
            )
            asked = list(fakes.gateway.asked)
            requests = [r.body for r in fakes.gateway.chat_requests()]
        self.assertEqual(asked, [(JUDGE, False)] * 3)
        self.assertEqual([r["model"] for r in requests], [JUDGE] * 3)
        self.assertEqual([len(r.judgements) for r in results], [2, 1, 0, 0])
        self.assertEqual([r.passed for r in results], [True, True, False, True])

    def test_r011_the_judges_fail_through_the_library_fails_the_case(self) -> None:
        with _fakes() as fakes:
            fakes.gateway.openrouter = answer("fail")
            [outcome] = run(case("one", "Which language?",
                                 checks=("outcome_is", "supported_by_sources")))
        [judgement] = outcome.judgements
        self.assertIs(judgement.passed, False)
        self.assertEqual(judgement.reason, "The passage says so.")
        self.assertEqual(judgement.judged_by, {"provider": "openrouter", "model": "example/judge"})
        self.assertEqual(judgement.call["allowance_measure"], "openrouter.request")
        self.assertIs(outcome.passed, False)

    def test_r011_an_unreadable_answer_through_the_library_ends_the_run(self) -> None:
        with _fakes() as fakes:
            fakes.gateway.openrouter = Step(text="I think it passes.")
            with self.assertRaises(judged.JudgeAnswerUnreadable) as raised:
                run(case("one", "Which language?", checks=("outcome_is", "supported_by_sources")))
        self.assertEqual(ending.reason_for(raised.exception, ending.library_refusals()),
                         "judge_answer_unreadable")

    def test_r022_a_refused_judge_call_ends_the_run_with_the_refusals_reason(self) -> None:
        with _fakes() as fakes:
            fakes.gateway.openrouter = Step(kind="quota")
            with self.assertRaises(Exception) as raised:
                run(case("one", "Which language?", checks=("outcome_is", "supported_by_sources")))
        self.assertEqual(ending.reason_for(raised.exception, ending.library_refusals()),
                         "no_capacity")

    def test_r022_a_judge_that_is_not_on_the_allowed_list_is_refused_before_any_request(
        self,
    ) -> None:
        with _fakes() as fakes:
            with self.assertRaises(Exception) as raised:
                runner.run_cases(
                    eval_set(case("one", "Which language?",
                                  checks=("outcome_is", "supported_by_sources"))),
                    stop_on=ending.stop_on(ending.library_refusals()),
                    judge=judge_with("openrouter/not/allowed"))
            seen = len(fakes.gateway.chat_requests())
        self.assertEqual(ending.reason_for(raised.exception, ending.library_refusals()),
                         "model_fault")
        self.assertEqual(seen, 0)


class AJudgedRealRun(unittest.TestCase):
    """A real run of an eval set with judged checks, through the library on
    its fakes, with a results root holding the judge's measurements (T-16;
    R-013, R-014)."""

    def setUp(self) -> None:
        self.results = Results()
        self.addCleanup(self.results.close)
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.folder = Path(self._tmp.name) / "out"

    def test_r013_r014_r028_the_verified_judge_judges_and_the_result_says_so(self) -> None:
        measured = [self.results.measured(JUDGE, check=check, agreed=19)
                    for check in ("supported_by_sources", "states_reference_points")]
        loaded = Loaded(eval_set(case("two", "Which language?", checks=BOTH,
                                      expected=POINTED)), ())
        out = io.StringIO()
        with _fakes() as fakes:
            fakes.gateway.openrouter = answer("pass")
            status = realrun.run(loaded, ending.Deadline(), environment="development",
                                 identity=IDENTITY, folder=self.folder, out=out,
                                 families=FAMILIES, results_root=self.results.root,
                                 candidates=(JUDGE,))
            asked = list(fakes.gateway.asked)
        self.assertIs(status, ExitStatus.PASSED, out.getvalue())
        self.assertEqual(asked, [(JUDGE, False)] * 2)
        document = json.loads((self.folder / result.FILE_NAME).read_text())
        self.assertEqual(schema.faults(document), [])
        self.assertEqual([j["run_id"] for j in document["judges"]], measured)
        self.assertEqual(document["usage"]["openrouter_requests"], 2)


class WhatTheJudgeIsSent(unittest.TestCase):
    def test_r044_no_value_of_the_environment_reaches_a_judge_request(self) -> None:
        with mock.patch.dict(os.environ, PLANTED), _fakes() as fakes:
            fakes.gateway.openrouter = answer("pass")
            run(case("two", "Which language?", checks=BOTH, expected=POINTED))
            requests = [r.body for r in fakes.gateway.chat_requests()]
            secrets = [v for k, v in fakes.environ().items() if k != "PLATFORM_ENVIRONMENT"]
        self.assertEqual(len(requests), 2)
        for body in requests:
            sent = json.dumps(body)
            self.assertNotIn(MARKER, sent)
            for secret in secrets:
                self.assertNotIn(secret, sent)

    def test_r044_a_request_holds_the_instructions_and_four_named_parts_only(self) -> None:
        with _fakes() as fakes:
            fakes.gateway.openrouter = answer("pass")
            run(case("two", "Which language?", checks=BOTH, expected=POINTED))
            requests = [r.body for r in fakes.gateway.chat_requests()]
        shown_keys = []
        for body, check in zip(requests, ("supported_by_sources", "states_reference_points"),
                               strict=True):
            system, user = body["messages"]
            self.assertEqual(system, {"role": "system",
                                      "content": judged.instructions(check).text})
            shown_keys.append(sorted(json.loads(user["content"])))
        self.assertEqual(shown_keys, [["answer", "input", "passages"],
                                      ["answer", "input", "reference_points"]])


if __name__ == "__main__":
    unittest.main()
