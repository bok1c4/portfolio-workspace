"""The eval set a project hands over, and the rules it must meet before any
model call (R-003, R-004, R-010, R-019, R-043, R-045; contract C-005).

`check` takes the eval set as mappings already read from the file and
returns it as an `EvalSet`, or raises `EvalSetRefused` naming every fault it
found and the case each is in. It never repeats a case's text (R-042).

Not checked here, because they need more than the file: that each
requirement exists in the project's spec and that the thresholds equal the
spec's (R-004, R-048; design task T-05), and that the eval set sits in the
project's folder.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from portfolio_evals.checks import fixed
from portfolio_evals.verdict import Threshold

SCHEMA_VERSION = 1
KINDS = frozenset({"answer", "retrieval"})
MATERIALS = frozenset({"synthetic", "published"})
ROLES = frozenset({"visitor", "assistant"})

# The judged checks of C005-8, and what each reads from `expected`.
JUDGED_CHECKS: Mapping[str, tuple[str, ...]] = {
    "supported_by_sources": (),
    "states_reference_points": ("reference_points",),
}

_REQUIREMENT = re.compile(r"^R-\d{3,}$")
_CALLABLE = re.compile(r"^[A-Za-z_]\w*(\.[A-Za-z_]\w*)*:[A-Za-z_]\w*$")
_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")


class EvalSetRefused(ValueError):
    """The eval set does not meet C-005. Nothing was run."""

    def __init__(self, faults: list[str]):
        self.faults = list(faults)
        super().__init__("; ".join(faults))


@dataclass(frozen=True)
class EntryPoint:
    name: str
    callable: str
    kind: str


@dataclass(frozen=True)
class Prepare:
    callable: str
    max_units: int


@dataclass(frozen=True)
class Case:
    id: str
    requirements: tuple[str, ...]
    entry_point: str
    material: str
    input: Mapping[str, Any]
    expected: Mapping[str, Any]
    checks: tuple[str, ...]
    must_pass: bool


@dataclass(frozen=True)
class EvalSet:
    project: str
    entry_points: Mapping[str, EntryPoint]
    prepare: Prepare | None
    thresholds: Mapping[str, Threshold]
    cases: tuple[Case, ...]
    digest: str

    def judged_checks(self) -> set[str]:
        """The judged checks any case names (R-014)."""
        return {c for case in self.cases for c in case.checks if c in JUDGED_CHECKS}


@dataclass(frozen=True)
class Loaded:
    """An eval set read from its file that met every rule, and what the
    result needs with it. It is here, not with the reader of the file, so
    that a run can be handed one without the YAML reader being installed."""

    eval_set: EvalSet
    # Requirements of the project's spec that no case names (R-028).
    requirements_without_case: tuple[str, ...]


def _or(value: Any, kind: Any, otherwise: Any) -> Any:
    return value if isinstance(value, kind) else otherwise


def _is_one_of(value: Any, words: frozenset[str]) -> bool:
    # A list or a mapping cannot be looked up in a set; it is not a word.
    return isinstance(value, str) and value in words


def _shown(key: Any) -> str:
    """A key of the file as it may be printed: only when it is a plain name."""
    return key if isinstance(key, str) and _NAME.match(key) else "with a name that is not plain"


def _is_count(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _keys(mapping: Any, where: str, required: tuple[str, ...], optional: tuple[str, ...],
          faults: list[str]) -> bool:
    """Record missing and unknown keys of `mapping`; False when it is no mapping."""
    if not isinstance(mapping, Mapping):
        faults.append(f"{where} is not a mapping")
        return False
    for key in required:
        if key not in mapping:
            faults.append(f"{where}: {key} is missing")
    for key in mapping:
        if key not in required and key not in optional:
            faults.append(f"{where}: unknown field {_shown(key)}")
    return True


def _callable(value: Any, where: str, faults: list[str]) -> str:
    if not isinstance(value, str) or not _CALLABLE.match(value):
        faults.append(f'{where}: callable is not written "package.module:function"')
        return ""
    return value


def _check_input(value: Any, where: str, faults: list[str]) -> None:
    if not _keys(value, f"{where} input", ("question",), ("earlier_turns",), faults):
        return
    question = value.get("question")
    if "question" in value and (not isinstance(question, str) or not question.strip()):
        faults.append(f"{where} input: question is not a text")
    if "earlier_turns" in value:
        turns = value["earlier_turns"]
        if not isinstance(turns, list):
            faults.append(f"{where} input: earlier_turns is not a list")
            return
        for turn in turns:
            if not _keys(turn, f"{where} input: an earlier turn", ("role", "text"), (), faults):
                continue
            if not _is_one_of(turn.get("role"), ROLES):
                faults.append(f"{where} input: an earlier turn's role is not visitor or assistant")
            if "text" in turn and not isinstance(turn["text"], str):
                faults.append(f"{where} input: an earlier turn's text is not a text")


def _check_checks(case: Mapping[str, Any], where: str, kind: str | None,
                  faults: list[str]) -> tuple[str, ...]:
    checks = case.get("checks")
    if not isinstance(checks, list) or not checks:
        faults.append(f"{where}: checks names no check")
        return ()
    expected = case.get("expected", {})
    if not isinstance(expected, Mapping):
        faults.append(f"{where}: expected is not a mapping")
        expected = {}
    read: set[str] = set()
    seen: set[str] = set()
    for name in checks:
        if not isinstance(name, str):
            faults.append(f"{where}: a check is not named by a text")
            continue
        if name in seen:
            faults.append(f"{where}: the check {name} is named twice")
            continue
        seen.add(name)
        if name in fixed.FIXED_CHECKS:
            applies = fixed.APPLIES_TO[name]
            read.update(fixed.expected_keys(name))
            try:
                fixed.check_expected(name, expected)
            except fixed.MissingExpected as missing:
                key = missing.args[0]
                faults.append(f"{where}: {name} reads expected.{key}, which is missing")
            except fixed.BadExpected as bad:
                faults.append(f"{where}: {name}: expected {bad}")
        elif name in JUDGED_CHECKS:
            applies = frozenset({"answer"})
            for key in JUDGED_CHECKS[name]:
                read.add(key)
                points = expected.get(key)
                if key not in expected:
                    faults.append(f"{where}: {name} reads expected.{key}, which is missing")
                elif (not isinstance(points, list) or not points
                      or not all(isinstance(p, str) and p.strip() for p in points)):
                    faults.append(f"{where}: {name}: expected {key} is not a list of texts")
        else:
            faults.append(f"{where}: unknown check {name}")
            continue
        if kind is not None and kind not in applies:
            faults.append(f"{where}: the check {name} does not apply to a {kind} output")
    for key in expected:
        if key not in read:
            faults.append(
                f"{where}: an expected value, {_shown(key)}, is read by none of the case's checks"
            )
    return tuple(name for name in checks if isinstance(name, str))


def _digest(data: Mapping[str, Any]) -> str:
    canonical = json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return "sha256:" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def check(data: Any) -> EvalSet:
    """The eval set as an `EvalSet`, or `EvalSetRefused` naming every fault."""
    faults: list[str] = []
    top = ("schema_version", "project", "entry_points", "thresholds", "cases")
    if not _keys(data, "the eval set", top, ("prepare",), faults):
        raise EvalSetRefused(faults)

    version = data.get("schema_version")
    if "schema_version" in data and (isinstance(version, bool) or version != SCHEMA_VERSION):
        faults.append(f"the eval set: schema_version is not {SCHEMA_VERSION}")

    project = data.get("project")
    if "project" in data and (not isinstance(project, str) or not _NAME.match(project)):
        faults.append("the eval set: project is not a project's name")

    entry_points: dict[str, EntryPoint] = {}
    raw_points = data.get("entry_points")
    if "entry_points" in data:
        if not isinstance(raw_points, Mapping) or not raw_points:
            faults.append("the eval set: entry_points names no entry point")
        else:
            for name, value in raw_points.items():
                where = f"entry point {name}"
                if not isinstance(name, str) or not _NAME.match(name):
                    faults.append("the eval set: an entry point's name is not a plain name")
                    continue
                if not _keys(value, where, ("callable", "kind"), (), faults):
                    continue
                target = ""
                if "callable" in value:
                    target = _callable(value.get("callable"), where, faults)
                kind = value.get("kind")
                if "kind" in value and not _is_one_of(kind, KINDS):
                    faults.append(f"{where}: kind is not answer or retrieval")
                    kind = None
                entry_points[name] = EntryPoint(name=name, callable=target, kind=kind or "")

    prepare = None
    if "prepare" in data:
        raw = data["prepare"]
        if _keys(raw, "prepare", ("callable", "max_units"), (), faults):
            target = _callable(raw.get("callable"), "prepare", faults) if "callable" in raw else ""
            units = raw.get("max_units")
            if "max_units" in raw and not _is_count(units):
                faults.append("prepare: max_units is not a whole number of at least 0")
                units = 0
            prepare = Prepare(callable=target, max_units=units or 0)

    cases: list[Case] = []
    counted: dict[str, int] = {}
    raw_cases = data.get("cases")
    if "cases" in data:
        if not isinstance(raw_cases, list) or not raw_cases:
            faults.append("the eval set: there is no case")
            raw_cases = []
        ids: set[str] = set()
        for position, raw in enumerate(raw_cases, start=1):
            case_id = raw.get("id") if isinstance(raw, Mapping) else None
            named = isinstance(case_id, str) and bool(_NAME.match(case_id))
            where = f"case {case_id}" if named else f"case number {position}"
            required = ("id", "requirements", "entry_point", "material", "input", "checks")
            if not _keys(raw, where, required, ("expected", "must_pass"), faults):
                continue
            if "id" in raw and not named:
                faults.append(f"{where}: id is not a plain name")
            elif named and case_id in ids:
                faults.append(f"{where}: the id is used by two cases")
            elif named:
                ids.add(case_id)

            requirements = raw.get("requirements")
            if "requirements" in raw:
                if (not isinstance(requirements, list) or not requirements
                        or not all(isinstance(r, str) and _REQUIREMENT.match(r)
                                   for r in requirements)):
                    faults.append(f"{where}: requirements does not name at least one R-NNN")
                    requirements = []
                elif len(set(requirements)) != len(requirements):
                    faults.append(f"{where}: requirements names one requirement twice")
            for requirement in set(requirements or []):
                counted[requirement] = counted.get(requirement, 0) + 1

            kind = None
            point = raw.get("entry_point")
            if "entry_point" in raw:
                if not isinstance(point, str) or point not in entry_points:
                    shown = point if isinstance(point, str) and _NAME.match(point) else "it names"
                    faults.append(f"{where}: the eval set has no entry point {shown}")
                else:
                    kind = entry_points[point].kind or None

            if "material" in raw and not _is_one_of(raw["material"], MATERIALS):
                faults.append(f"{where}: material is not synthetic or published")
            if "input" in raw:
                _check_input(raw["input"], where, faults)
            checks = _check_checks(raw, where, kind, faults) if "checks" in raw else ()
            must_pass = raw.get("must_pass", False)
            if not isinstance(must_pass, bool):
                faults.append(f"{where}: must_pass is not true or false")
                must_pass = False
            cases.append(
                Case(
                    id=case_id if named else "",
                    requirements=tuple(requirements or ()),
                    entry_point=point if isinstance(point, str) else "",
                    material=_or(raw.get("material"), str, ""),
                    input=_or(raw.get("input"), Mapping, {}),
                    expected=_or(raw.get("expected"), Mapping, {}),
                    checks=checks,
                    must_pass=must_pass,
                )
            )

    thresholds: dict[str, Threshold] = {}
    raw_thresholds = data.get("thresholds")
    if "thresholds" in data:
        if not isinstance(raw_thresholds, Mapping):
            faults.append("the eval set: thresholds is not a mapping")
            raw_thresholds = {}
        for requirement, raw in raw_thresholds.items():
            if not isinstance(requirement, str) or not _REQUIREMENT.match(requirement):
                faults.append("thresholds: a threshold is not named by an R-NNN")
                continue
            where = f"threshold of {requirement}"
            if not _keys(raw, where, ("min_passed", "of"), (), faults):
                continue
            if "min_passed" not in raw or "of" not in raw:
                continue
            minimum, of = raw["min_passed"], raw["of"]
            if not _is_count(minimum) or not _is_count(of) or of < 1 or minimum > of:
                faults.append(
                    f"{where}: it asks for between 0 and all of its cases, of at least one"
                )
                continue
            if requirement not in counted:
                faults.append(f"{where}: no case names {requirement}")
                continue
            if of != counted[requirement]:
                faults.append(
                    f"{where}: it counts {of} cases, and {counted[requirement]} name {requirement}"
                )
                continue
            thresholds[requirement] = Threshold(min_passed=minimum, of=of)
        for requirement in sorted(counted):
            if requirement not in raw_thresholds:
                faults.append(f"thresholds: {requirement} has cases and no threshold")

    if faults:
        raise EvalSetRefused(faults)
    return EvalSet(
        project=project,
        entry_points=entry_points,
        prepare=prepare,
        thresholds=thresholds,
        cases=tuple(cases),
        digest=_digest(data),
    )
