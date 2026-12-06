"""The judges (design task T-16; R-013, R-014, R-032).

`config/judges.yaml` lists the candidate judges in order of preference,
carried in this package as a copy that a test holds identical. A candidate
judges a project's case only once it is verified for the check: its newest
finished measurement, published under the project `evals` in the results
root (C010-13), was made with the instructions now in use and agreed with
the owner's labels on at least 90 percent of at least 20 cases (R-032).

The measurements are read from the result files under `evals/runs/`, not
from the list beside them, and every file there must be a result of
`evals`: a file that cannot be read could be the newest measurement of a
pair, so when one is found no judge is verified.

For a case, the first verified candidate is chosen whose family differs
from that of every model that answered for the feature, the fallback model
included (R-013). Which judge a run may name is also limited by platform's
allowed list, which is not read here (P-011 (a)): a test compares the two
files, and the library refuses a name that is not on it before sending
anything (C009-7).
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Any

from portfolio_evals import schema
from portfolio_evals.checks import judged

PROJECT = "evals"
KIND = "judge_agreement"
# R-032: at least 18 of 20, that is 90 percent, on at least 20 cases.
MIN_CASES = 20
MIN_SHARE_TENTHS = 9
_ENTRY = re.compile(r'^  - "((?:workers-ai|openrouter)/[^"\s]+)"$')


class ListInvalid(ValueError):
    """The list of judges is not in the form its header promises."""


class NoJudgeOfOtherFamily(Exception):
    """Every verified judge of the check is of a family that answered the case."""

    def __init__(self) -> None:
        super().__init__("no verified judge is of another family than the models that answered")


class UnknownModelFamily(Exception):
    """A model that answered the case has no family in the list of R-047."""

    def __init__(self) -> None:
        super().__init__("a model that answered has no known family")


@dataclass(frozen=True)
class Verified:
    check: str
    # `<provider>/<model>`, as the list and platform's allowed list write it.
    judge: str
    # The agreement of C010-12, with the measurement's `run_id`: what a
    # result shows beside every score this judge gives.
    agreement: Mapping[str, Any]


def read(text: str) -> tuple[str, ...]:
    """The candidates `text` lists, in its order."""
    listed: list[str] = []
    opened = False
    for number, line in enumerate(text.splitlines(), start=1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if not opened:
            if line != "judges:":
                raise ListInvalid(f"line {number}: the list starts with `judges:`")
            opened = True
            continue
        entry = _ENTRY.match(line)
        if entry is None:
            raise ListInvalid(f"line {number}: not an entry of the list")
        if entry.group(1) in listed:
            raise ListInvalid(f"line {number}: a judge is listed twice")
        listed.append(entry.group(1))
    if not listed:
        raise ListInvalid("the list names no judge")
    return tuple(listed)


@cache
def load() -> tuple[str, ...]:
    """The list this harness carries."""
    return read(Path(__file__).with_name("judges.yaml").read_text(encoding="utf-8"))


def _meets_the_bar(agreement: Mapping[str, Any]) -> bool:
    cases, agreed = agreement["cases"], agreement["agreed"]
    return cases >= MIN_CASES and agreed * 10 >= cases * MIN_SHARE_TENTHS


def _measurements(root: Path) -> list[dict[str, Any]] | None:
    """Every result under `<root>/evals/runs/`, or None when one of the
    files there is not a result of `evals` named by its id."""
    runs = root / PROJECT / "runs"
    if not runs.is_dir():
        return []
    found = []
    for path in sorted(runs.iterdir()):
        try:
            document = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, ValueError, RecursionError):
            return None
        if (
            not isinstance(document, dict)
            or document.get("document") != "result"
            or schema.faults(document)
            or path.name != f"{document['id']}.json"
            or document["project"] != PROJECT
            or document["kind"] != KIND
        ):
            return None
        found.append(document)
    return found


def verified(
    root: Path | None, checks: Iterable[str], candidates: Sequence[str]
) -> dict[str, list[Verified]]:
    """The verified judges of each check, in the order of `candidates`.

    A check with none is left out. With no results root, or one that holds
    a file that is not a result of `evals`, no judge is verified (R-014).
    """
    if root is None:
        return {}
    measurements = _measurements(root)
    if not measurements:
        return {}
    # The newest finished measurement of each (check, judge): ids sort by time.
    newest: dict[tuple[str, str], dict[str, Any]] = {}
    for document in sorted(measurements, key=lambda d: d["id"]):
        if document["verdict"] == "did_not_finish":
            continue
        [agreement] = document["agreements"]
        judge = f"{agreement['judge']['provider']}/{agreement['judge']['model']}"
        newest[(agreement["check"], judge)] = dict(agreement, run_id=document["id"])
    found: dict[str, list[Verified]] = {}
    for check in checks:
        version = judged.instructions(check).version
        for judge in candidates:
            agreement = newest.get((check, judge))
            if (
                agreement is not None
                and agreement["instructions_version"] == version
                and _meets_the_bar(agreement)
            ):
                found.setdefault(check, []).append(Verified(check, judge, agreement))
    return found


def missing(found: Mapping[str, Sequence[Verified]], checks: Iterable[str]) -> list[str]:
    """The checks with no verified judge, by name."""
    return sorted(check for check in checks if not found.get(check))


def choose(
    check: str,
    found: Mapping[str, Sequence[Verified]],
    calls: Iterable[Mapping[str, Any]],
    families: Mapping[str, str],
) -> Verified:
    """The first verified judge of `check` whose family differs from that of
    every model that answered, as the case's reported calls name them
    (R-013). Embedding calls answer nothing (design, "Families")."""
    answered = set()
    for call in calls:
        if call["kind"] != "text":
            continue
        family = families.get(f"{call['provider']}/{call['model']}")
        if family is None:
            raise UnknownModelFamily
        answered.add(family)
    for candidate in found.get(check, ()):
        family = families.get(candidate.judge)
        if family is not None and family not in answered:
            return candidate
    raise NoJudgeOfOtherFamily
