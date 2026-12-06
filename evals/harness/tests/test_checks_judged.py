"""Tests of the judged checks: the instructions, the request and the
structured answer (design task T-15; R-011, R-040, R-042, R-044).
Standard library only: the library's `generate` is replaced by a stand-in
here. The same request through platform's fakes is in
`tests_on_fakes/test_judged_real.py`.
"""

from __future__ import annotations

import json
import re
import unittest
from dataclasses import dataclass
from pathlib import Path

from portfolio_evals.checks import judged
from portfolio_evals.evalset import JUDGED_CHECKS
from tests.test_runner import case, eval_set

HARNESS_DIR = Path(__file__).resolve().parents[1]
CONFIGURED = HARNESS_DIR.parent / "judge" / "instructions"
PACKAGED = HARNESS_DIR / "portfolio_evals" / "judge_instructions"

OUTPUT = {
    "outcome": "answered",
    "text": "The service is written in Go.",
    "citations": [
        {"source": "docs/design.md", "text": "The service is written in Go."},
        {"source": "README.md", "text": "It runs on Railway."},
    ],
    "calls": [],
}
POINTS = ["The service is written in Go.", "It runs on Railway."]


def one_case(*checks: str, expected: dict | None = None):
    expected = {"outcome": "answered"} if expected is None else expected
    return eval_set(case("a", "Which language?", checks=("outcome_is", *checks),
                         expected=expected)).cases[0]


SUPPORTED = one_case("supported_by_sources")
POINTED = one_case("states_reference_points",
                   expected={"outcome": "answered", "reference_points": POINTS})


@dataclass(frozen=True)
class Usage:
    input_tokens: int = 300
    output_tokens: int = 30
    allowance_amount: float | None = 1.0
    allowance_measure: str = "openrouter.request"


@dataclass(frozen=True)
class Answer:
    """The fields of C009-11 the harness reads."""

    text: str | None
    provider: str = "openrouter"
    model: str = "example/judge"
    fell_back: bool = False
    usage: Usage = Usage()


class Generate:
    """Stands in for `portfolio_platform.models.generate`."""

    def __init__(self, text: str | None) -> None:
        self.text = text
        self.asked: list[dict] = []

    def __call__(self, messages, tools=None, response_format=None, visitor_address=None,
                 model=None, **options):
        self.asked.append({"messages": messages, "tools": tools,
                           "response_format": response_format,
                           "visitor_address": visitor_address, "model": model,
                           "options": options})
        return Answer(self.text)


def verdict(word: str, reason: str = "Every statement is in the first passage.") -> str:
    return json.dumps({"verdict": word, "reason": reason})


class TheInstructions(unittest.TestCase):
    def test_r011_every_judged_check_has_instructions_with_a_version(self) -> None:
        for check in JUDGED_CHECKS:
            with self.subTest(check=check):
                instructions = judged.instructions(check)
                self.assertEqual(instructions.check, check)
                self.assertRegex(instructions.version, r"^\S+$")
                self.assertTrue(instructions.text.strip())
                self.assertNotIn("version:", instructions.text)

    def test_r011_the_instructions_the_harness_carries_are_the_ones_in_judge(self) -> None:
        configured = sorted(p.name for p in CONFIGURED.glob("*.md"))
        self.assertEqual(configured, sorted(f"{c}.md" for c in JUDGED_CHECKS))
        self.assertEqual(sorted(p.name for p in PACKAGED.glob("*.md")), configured)
        for name in configured:
            with self.subTest(file=name):
                self.assertEqual((PACKAGED / name).read_bytes(), (CONFIGURED / name).read_bytes())

    def test_r011_instructions_not_in_their_form_are_refused(self) -> None:
        good = "version: 2\n\nJudge this.\n"
        self.assertEqual(judged.read_instructions("c", good),
                         judged.Instructions("c", "2", "Judge this.\n"))
        for text in ("", "Judge this.\n", "version: 2\nJudge this.\n", "version:\n\nJudge.\n",
                     "version: 2\n\n", "version: 2 3\n\nJudge.\n", "Version: 2\n\nJudge.\n"):
            with self.subTest(text=text), self.assertRaises(judged.InstructionsInvalid):
                judged.read_instructions("c", text)

    def test_r011_a_check_that_is_not_judged_has_no_instructions(self) -> None:
        with self.assertRaises(KeyError):
            judged.instructions("outcome_is")


class TheRequest(unittest.TestCase):
    def test_r044_supported_by_sources_is_shown_the_input_the_text_and_the_passages(self) -> None:
        self.assertEqual(
            judged.shown("supported_by_sources", SUPPORTED, OUTPUT),
            {"input": {"question": "Which language?"},
             "answer": "The service is written in Go.",
             "passages": ["The service is written in Go.", "It runs on Railway."]},
        )

    def test_r044_states_reference_points_is_shown_the_input_the_text_and_the_points(self) -> None:
        self.assertEqual(
            judged.shown("states_reference_points", POINTED, OUTPUT),
            {"input": {"question": "Which language?"},
             "answer": "The service is written in Go.",
             "reference_points": POINTS},
        )

    def test_r044_the_request_holds_the_instructions_and_what_is_shown_nothing_else(self) -> None:
        for check, judged_case in (("supported_by_sources", SUPPORTED),
                                   ("states_reference_points", POINTED)):
            with self.subTest(check=check):
                generate = Generate(verdict("pass"))
                judged.judge(check, judged_case, OUTPUT, "openrouter/example/judge",
                             generate=generate)
                [asked] = generate.asked
                system, user = asked["messages"]
                self.assertEqual(system, {"role": "system",
                                          "content": judged.instructions(check).text})
                self.assertEqual(user["role"], "user")
                self.assertEqual(set(user), {"role", "content"})
                self.assertEqual(json.loads(user["content"]),
                                 judged.shown(check, judged_case, OUTPUT))
                # Neither the case's id, its other expectations, the
                # outcome, the cited sources nor the calls are sent.
                for left_out in ('"a"', "outcome", "answered", "docs/design.md", "calls"):
                    self.assertNotIn(left_out, user["content"])
                self.assertIsNone(asked["tools"])
                self.assertIsNone(asked["visitor_address"])

    def test_r011_the_named_judge_is_asked_for_a_verdict_and_a_reason(self) -> None:
        generate = Generate(verdict("pass"))
        judged.judge("supported_by_sources", SUPPORTED, OUTPUT, "openrouter/example/judge",
                     generate=generate)
        [asked] = generate.asked
        self.assertEqual(asked["model"], "openrouter/example/judge")
        form = asked["response_format"]
        self.assertEqual(form["type"], "json_schema")
        schema = form["json_schema"]["schema"]
        self.assertEqual(schema["required"], ["verdict", "reason"])
        self.assertIs(schema["additionalProperties"], False)
        self.assertEqual(schema["properties"]["verdict"], {"enum": ["pass", "fail"]})


class TheAnswer(unittest.TestCase):
    def test_r011_a_pass_and_a_fail_are_the_checks_score_with_the_reason(self) -> None:
        for word, passed in (("pass", True), ("fail", False)):
            with self.subTest(verdict=word):
                judgement = judged.judge(
                    "supported_by_sources", SUPPORTED, OUTPUT, "openrouter/example/judge",
                    generate=Generate(verdict(word, "The passage says so.")))
                self.assertIs(judgement.passed, passed)
                self.assertEqual(judgement.reason, "The passage says so.")
                self.assertEqual(judgement.check, "supported_by_sources")
                self.assertEqual(judgement.instructions_version,
                                 judged.instructions("supported_by_sources").version)

    def test_r011_who_judged_is_what_the_answer_reports(self) -> None:
        answer = Answer(verdict("pass"), provider="openrouter", model="example/judge-v2")
        judgement = judged.judge("supported_by_sources", SUPPORTED, OUTPUT,
                                 "openrouter/example/judge", generate=lambda *a, **k: answer)
        self.assertEqual(judgement.judged_by, {"provider": "openrouter",
                                               "model": "example/judge-v2"})

    def test_r020_the_judge_call_is_given_in_the_form_of_a_reported_call(self) -> None:
        judgement = judged.judge("supported_by_sources", SUPPORTED, OUTPUT,
                                 "openrouter/example/judge", generate=Generate(verdict("fail")))
        self.assertEqual(judgement.call, {
            "kind": "text", "provider": "openrouter", "model": "example/judge",
            "fell_back": False, "input_tokens": 300, "output_tokens": 30,
            "allowance_amount": 1.0, "allowance_measure": "openrouter.request",
        })

    def test_r011_an_answer_that_is_not_exactly_a_verdict_and_a_reason_is_unreadable(
        self,
    ) -> None:
        unreadable = (
            None, "", "pass", "fail", "PASS", "null", "[]", '"pass"',
            json.dumps({"verdict": "PASS", "reason": "Fine."}),
            json.dumps({"verdict": "passed", "reason": "Fine."}),
            json.dumps({"verdict": True, "reason": "Fine."}),
            json.dumps({"verdict": "pass"}),
            json.dumps({"reason": "Fine."}),
            json.dumps({"verdict": "pass", "reason": ""}),
            json.dumps({"verdict": "pass", "reason": "   "}),
            json.dumps({"verdict": "pass", "reason": 3}),
            json.dumps({"verdict": "pass", "reason": "Fine.", "score": 1}),
            json.dumps([{"verdict": "pass", "reason": "Fine."}]),
            "```json\n" + verdict("pass") + "\n```",
            verdict("pass") + " and more",
            '{"verdict": "pass", "verdict": "fail", "reason": "Both."}',
        )
        for text in unreadable:
            with self.subTest(text=text):
                with self.assertRaises(judged.JudgeAnswerUnreadable) as raised:
                    judged.judge("supported_by_sources", SUPPORTED, OUTPUT,
                                 "openrouter/example/judge", generate=Generate(text))
                # Its call was made and is given, so it is counted (R-020).
                self.assertEqual(raised.exception.call["model"], "example/judge")

    def test_r042_an_unreadable_answer_is_told_without_the_models_text(self) -> None:
        planted = json.dumps({"verdict": "MARKER-judge-text", "reason": "MARKER-judge-text"})
        with self.assertRaises(judged.JudgeAnswerUnreadable) as raised:
            judged.judge("supported_by_sources", SUPPORTED, OUTPUT, "openrouter/example/judge",
                         generate=Generate(planted))
        self.assertNotIn("MARKER", str(raised.exception))
        self.assertNotIn("MARKER", repr(raised.exception))

    def test_r011_whitespace_around_the_object_is_read(self) -> None:
        judgement = judged.judge("supported_by_sources", SUPPORTED, OUTPUT,
                                 "openrouter/example/judge",
                                 generate=Generate("\n " + verdict("pass") + "\n"))
        self.assertIs(judgement.passed, True)


class OnlyTheJudgeCalls(unittest.TestCase):
    def test_r040_no_module_but_the_judged_checks_calls_a_model(self) -> None:
        # `measure` (T-17) will be the second; nothing else may call one.
        package = HARNESS_DIR / "portfolio_evals"
        calling = re.compile(r"\b(generate|embed|question)\s*\(")
        found = sorted(
            str(path.relative_to(package))
            for path in package.rglob("*.py")
            if any(calling.search(line) and not line.lstrip().startswith(("#", "def "))
                   for line in path.read_text(encoding="utf-8").splitlines())
        )
        self.assertEqual(found, ["checks/judged.py"])


if __name__ == "__main__":
    unittest.main()
