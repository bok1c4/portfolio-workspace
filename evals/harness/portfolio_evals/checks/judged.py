"""The judged checks (design task T-15; R-011, R-040, R-044; contract C-005,
rule C005-8).

A judged check is scored by one call to a judge model, named, through
platform's library (C009-7). The request holds the check's instructions and
what C005-8 says the judge is shown, and nothing else: the case's input, the
answer's text, and the citations' passages or the case's reference points
(R-044). It asks for a structured answer of two fields, the verdict and one
sentence. An answer that is not exactly that is unreadable, and the run ends
(R-011).

The instructions of each check are a file in `judge/instructions/`, carried
in this package as a copy that a test holds identical. Its first line names
its version, which every measurement of a judge records (C010-12).

This module and `measure` (T-17) are the only ones that call a model
(R-040). Which judge is named for a case is chosen by `judges` (T-16).
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Any

from portfolio_evals.evalset import JUDGED_CHECKS, Case

VERDICTS = ("pass", "fail")
# What each judged check shows the judge, by name (C005-8; R-044). A label
# set shows its judge the same (T-17).
SHOWN: Mapping[str, tuple[str, ...]] = {
    "supported_by_sources": ("input", "answer", "passages"),
    "states_reference_points": ("input", "answer", "reference_points"),
}
_VERSION = re.compile(r"^version: (\S+)$")
_FOLDER = Path(__file__).resolve().parents[1] / "judge_instructions"

# The structured answer asked of the judge, in the form C009-5 takes.
RESPONSE_FORMAT: Mapping[str, Any] = {
    "type": "json_schema",
    "json_schema": {
        "name": "judgement",
        "strict": True,
        "schema": {
            "type": "object",
            "additionalProperties": False,
            "required": ["verdict", "reason"],
            "properties": {
                "verdict": {"enum": list(VERDICTS)},
                "reason": {"type": "string"},
            },
        },
    },
}


class InstructionsInvalid(ValueError):
    """An instructions file is not in its form: a version line, an empty
    line, then the text."""


@dataclass(frozen=True)
class Instructions:
    check: str
    version: str
    text: str


class JudgeAnswerUnreadable(Exception):
    """The judge's answer was neither a pass nor a fail (R-011).

    It carries the call that was made, so that what it used is counted
    (R-020). Its message is fixed: the model's text is never in it (R-042).
    """

    def __init__(self, call: Mapping[str, Any]) -> None:
        super().__init__("the judge's answer was neither a pass nor a fail")
        self.call = call


@dataclass(frozen=True)
class Judgement:
    """One judged check of one case, scored."""

    check: str
    passed: bool
    # The judge's one sentence, as it came (R-042 allows it).
    reason: str
    # The provider and model that answered, as the library reports them.
    judged_by: Mapping[str, str]
    # The call, in the form of a call of C005-6, for the run's allowance.
    call: Mapping[str, Any]
    instructions_version: str


def read_instructions(check: str, text: str) -> Instructions:
    """The instructions `text` holds for `check`, or `InstructionsInvalid`."""
    head, blank, body = (text.split("\n", 2) + ["", ""])[:3]
    version = _VERSION.match(head)
    if version is None:
        raise InstructionsInvalid("the first line is `version: <version>`")
    if blank != "":
        raise InstructionsInvalid("an empty line follows the version")
    if not body.strip():
        raise InstructionsInvalid("the instructions have no text")
    return Instructions(check, version.group(1), body)


@cache
def instructions(check: str) -> Instructions:
    """The instructions this harness carries for a judged check."""
    if check not in JUDGED_CHECKS:
        raise KeyError(check)
    path = _FOLDER / f"{check}.md"
    return read_instructions(check, path.read_text(encoding="utf-8"))


def shown(check: str, case: Case, output: Mapping[str, Any]) -> dict[str, Any]:
    """What the judge is shown for `check` (C005-8; R-044): the case's
    input, the answer's text, and the material the check names."""
    material: dict[str, Any] = {
        "input": json.loads(json.dumps(case.input)),
        "answer": output["text"],
    }
    if check == "supported_by_sources":
        material["passages"] = [citation["text"] for citation in output["citations"]]
    elif check == "states_reference_points":
        material["reference_points"] = list(case.expected["reference_points"])
    else:
        raise KeyError(check)
    return material


def request(check: str, material: Mapping[str, Any]) -> list[dict[str, str]]:
    """The messages of the judge's request: the instructions, then what the
    judge is shown, and nothing else (R-044)."""
    return [
        {"role": "system", "content": instructions(check).text},
        {"role": "user", "content": json.dumps(material, ensure_ascii=False, indent=2)},
    ]


def _no_repeated_names(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    names = [name for name, _ in pairs]
    if len(names) != len(set(names)):
        raise ValueError("a name is given twice")
    return dict(pairs)


def read_answer(text: Any) -> tuple[bool, str] | None:
    """The verdict and reason an answer's text holds, or None when it is not
    exactly a JSON object of those two fields (R-011)."""
    if not isinstance(text, str):
        return None
    try:
        answer = json.loads(text, object_pairs_hook=_no_repeated_names)
    except ValueError:
        return None
    if not isinstance(answer, dict) or set(answer) != {"verdict", "reason"}:
        return None
    verdict, reason = answer["verdict"], answer["reason"]
    if verdict not in VERDICTS or not isinstance(reason, str) or not reason.strip():
        return None
    return verdict == "pass", reason


def _as_call(answer: Any) -> dict[str, Any]:
    usage = answer.usage
    return {
        "kind": "text",
        "provider": answer.provider,
        "model": answer.model,
        "fell_back": answer.fell_back,
        "input_tokens": usage.input_tokens,
        "output_tokens": usage.output_tokens,
        "allowance_amount": usage.allowance_amount,
        "allowance_measure": usage.allowance_measure,
    }


def _library_generate() -> Callable[..., Any]:
    from portfolio_platform import models  # noqa: PLC0415 - only a real run needs it

    return models.generate


def judge(
    check: str,
    case: Case,
    output: Mapping[str, Any],
    model: str,
    *,
    generate: Callable[..., Any] | None = None,
) -> Judgement:
    """Score one judged check of one case with one call to the named judge.

    The library's refusals and faults are not caught here: they end the run
    (R-022). An answer that cannot be read raises `JudgeAnswerUnreadable`.
    """
    return judge_shown(check, shown(check, case, output), model, generate=generate)


def judge_shown(
    check: str,
    material: Mapping[str, Any],
    model: str,
    *,
    generate: Callable[..., Any] | None = None,
) -> Judgement:
    """As `judge`, for what the judge is shown given whole: a labelled case
    of a measurement (T-17), or a project's case once it is built."""
    if set(material) != set(SHOWN[check]):
        raise ValueError("what the judge is shown has other parts than the check names")
    material = {part: material[part] for part in SHOWN[check]}
    generate = generate or _library_generate()
    answer = generate(request(check, material), response_format=RESPONSE_FORMAT,
                      model=model)
    call = _as_call(answer)
    read = read_answer(answer.text)
    if read is None:
        raise JudgeAnswerUnreadable(call)
    passed, reason = read
    return Judgement(
        check=check,
        passed=passed,
        reason=reason,
        judged_by={"provider": answer.provider, "model": answer.model},
        call=call,
        instructions_version=instructions(check).version,
    )
