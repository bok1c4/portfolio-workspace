"""The owner's label sets, against which a judge is measured (design task
T-17; R-015, R-016, R-017; C005-18; design, "Data").

A label set is `labels/<check>/labels.yaml` in `evals/`, for one judged
check. Each labelled case gives its id, whether its material is synthetic
or published, what the judge is shown, exactly as a project's case would
show it (C005-8), and the owner's label: the score, `labelled_by: owner`,
how it was given and on which date. A session drafts a case with no label
and the owner gives it; the harness never writes or changes one (R-016).

The rules here take the file as plain data; `labels_file` reads it. A set
that breaks them is refused whole, before any model call. Its faults name
the place, by a case's id once that id is a plain name, and repeat no other
value of the file (R-042).
"""

from __future__ import annotations

import datetime
import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from portfolio_evals.checks import judged
from portfolio_evals.evalset import JUDGED_CHECKS, MATERIALS

SCHEMA_VERSION = 1
# R-017: at least 20 cases, and at least a quarter of each score.
MIN_CASES = 20
SCORES = ("pass", "fail")
OWNER = "owner"
_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class LabelSetRefused(ValueError):
    """The label set breaks its rules. Nothing was measured."""

    def __init__(self, faults: list[str]) -> None:
        self.faults = list(faults)
        super().__init__("; ".join(self.faults))


@dataclass(frozen=True)
class Labelled:
    id: str
    material: str
    # What the judge is shown, by the parts of `judged.SHOWN`.
    shown: Mapping[str, Any]
    # The owner's score.
    owner_passed: bool


@dataclass(frozen=True)
class LabelSet:
    check: str
    # `sha256:` and the hexadecimal digest of the file's bytes.
    digest: str
    cases: tuple[Labelled, ...]


def _is_date(value: Any) -> bool:
    if isinstance(value, datetime.datetime):
        return False
    if isinstance(value, datetime.date):
        return True
    if not isinstance(value, str) or not _DATE.match(value):
        return False
    try:
        datetime.date.fromisoformat(value)
    except ValueError:
        return False
    return True


def _texts(value: Any, *, empty: bool) -> bool:
    return (
        isinstance(value, list)
        and (empty or bool(value))
        and all(isinstance(text, str) and text.strip() for text in value)
    )


def _shown_faults(check: str, shown: Any, where: str) -> list[str]:
    if not isinstance(shown, Mapping) or set(shown) != set(judged.SHOWN[check]):
        parts = ", ".join(judged.SHOWN[check])
        return [f"{where}: shown has exactly {parts} for {check}"]
    faults = []
    if not isinstance(shown["input"], Mapping):
        faults.append(f"{where}: shown.input is a mapping")
    if not isinstance(shown["answer"], str):
        faults.append(f"{where}: shown.answer is a text")
    if "passages" in shown and not _texts(shown["passages"], empty=True):
        faults.append(f"{where}: shown.passages is a list of texts")
    if "reference_points" in shown and not _texts(shown["reference_points"], empty=False):
        faults.append(f"{where}: shown.reference_points is a list of texts, not empty")
    return faults


def _label_faults(label: Any, where: str) -> list[str]:
    if not isinstance(label, Mapping):
        return [f"{where}: has no label"]
    faults = []
    extra = set(label) - {"score", "labelled_by", "given", "on"}
    if extra:
        faults.append(f"{where}: the label has fields it may not have")
    if label.get("score") not in SCORES:
        faults.append(f"{where}: the label's score is pass or fail")
    # R-016: who set it, how and when, or it is no label.
    if label.get("labelled_by") != OWNER:
        faults.append(f"{where}: the label is not recorded as set by the owner")
    given = label.get("given")
    if not isinstance(given, str) or not given.strip():
        faults.append(f"{where}: the label does not say how the owner gave it")
    if not _is_date(label.get("on")):
        faults.append(f"{where}: the label has no date it was given, as YYYY-MM-DD")
    return faults


def check(data: Any, digest: str) -> LabelSet:
    """The label set `data` holds, or `LabelSetRefused` with every fault."""
    if not isinstance(data, Mapping):
        raise LabelSetRefused(["the label set is not a mapping"])
    faults = []
    if set(data) != {"schema_version", "check", "cases"}:
        faults.append("the label set has exactly schema_version, check and cases")
    if data.get("schema_version") != SCHEMA_VERSION:
        faults.append(f"schema_version is {SCHEMA_VERSION}")
    name = data.get("check")
    if name not in JUDGED_CHECKS:
        raise LabelSetRefused([*faults, "check names a judged check of C005-8"])
    cases = data.get("cases")
    if not isinstance(cases, list) or not cases:
        raise LabelSetRefused([*faults, "cases is a list of labelled cases"])
    found: list[Labelled] = []
    seen: set[str] = set()
    for number, case in enumerate(cases, start=1):
        where = f"case {number}"
        if not isinstance(case, Mapping):
            faults.append(f"{where}: is not a mapping")
            continue
        case_id = case.get("id")
        if isinstance(case_id, str) and _ID.match(case_id):
            where = case_id
            if case_id in seen:
                faults.append(f"{where}: the id is given twice")
            seen.add(case_id)
        else:
            faults.append(f"{where}: the id is a name of letters, digits, _ . -")
        if set(case) != {"id", "material", "shown", "label"}:
            faults.append(f"{where}: a case has exactly id, material, shown and label")
        if case.get("material") not in MATERIALS:
            faults.append(f"{where}: material is synthetic or published")
        case_faults = _shown_faults(name, case.get("shown"), where)
        case_faults += _label_faults(case.get("label"), where)
        faults += case_faults
        if not case_faults:
            found.append(Labelled(case_id, case["material"], dict(case["shown"]),
                                  case["label"]["score"] == "pass"))
    total = len(cases)
    if total < MIN_CASES:
        faults.append(f"the label set has {total} cases; it needs at least {MIN_CASES}")
    passes = sum(1 for c in found if c.owner_passed)
    fails = sum(1 for c in found if not c.owner_passed)
    if passes * 4 < total or fails * 4 < total:
        faults.append(
            f"a quarter of the labels at least must be passes and a quarter fails; "
            f"there are {passes} passes and {fails} fails"
        )
    if faults:
        raise LabelSetRefused(faults)
    return LabelSet(name, digest, tuple(found))
