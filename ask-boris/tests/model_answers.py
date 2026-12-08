"""What a model asked for a JSON answer writes (docs/design.md, "Call 2";
S-49), for the tests that script the answering call.

Tests script an answer as the lines a reader would see, `It runs on Railway
[1].`, as they did before S-49; `as_json` writes it as the JSON the
answering call now asks for. `Raw` marks a step that is sent as it stands,
for tests of what the pipeline does with an answer that is not that JSON.
"""

import json
import re

_MARKS = re.compile(r"^(?P<text>.*?)(?P<marks>(?:\s*\[[0-9, ]+\])+)\s*(?P<end>[.;,:!?]?)$")


class Raw(str):
    """A scripted answer sent exactly as written."""


class Cut(str):
    """A scripted answer sent exactly as written, cut at the call's output
    limit: the library reports `finish_reason` `length` (S-63)."""


def as_json(answer: str) -> str:
    if isinstance(answer, Raw):
        return str(answer)
    lines, not_covered = [], False
    for line in answer.splitlines():
        stripped = line.strip()
        if stripped == "UNKNOWN":
            return json.dumps({"unknown": True})
        if stripped == "NOT COVERED":
            not_covered = True
            continue
        if not stripped:
            continue
        found = _MARKS.match(stripped)
        if found is None:
            lines.append({"text": stripped, "marks": []})
            continue
        marks = [
            int(number)
            for group in re.findall(r"\[([0-9, ]+)\]", found["marks"])
            for number in group.replace(" ", "").split(",")
            if number
        ]
        lines.append({"text": found["text"].rstrip() + found["end"], "marks": marks})
    return json.dumps({"lines": lines, "not_covered": not_covered})


def wants_json(body: dict) -> bool:
    """Whether a recorded chat request asked for a JSON answer."""
    return isinstance(body, dict) and body.get("response_format") is not None
