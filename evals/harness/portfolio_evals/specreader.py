"""Reading a project's SPEC.md, and holding an eval set to it (R-004, R-028,
R-048; contract C-005, rule C005-9; shared/CONVENTIONS.md, "Eval plan").

Three things are read from a spec, and nothing else:

- whether it is approved: its status line reads "- Status: Approved <date>";
- its requirements: the headings "### R-NNN: ...";
- its thresholds in force: under "## Eval plan", a heading "Thresholds in
  force" at any level, and exactly one table directly under it with the
  columns Requirement, Cases, Must pass at least, holding bare IDs and bare
  numbers.

A refusal names the heading, the row or the requirement, and never repeats
the spec's text (R-042).
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from portfolio_evals.evalset import EvalSet, EvalSetRefused
from portfolio_evals.verdict import Threshold

HEADING = "Thresholds in force"
COLUMNS = ("Requirement", "Cases", "Must pass at least")

_STATUS = re.compile(r"^- Status: (.*)$", re.MULTILINE)
_APPROVED = re.compile(r"^Approved \d{4}-\d{2}-\d{2}\b")
_REQUIREMENT_HEADING = re.compile(r"^#{2,6} (R-\d{3,}):", re.MULTILINE)
_ANY_HEADING = re.compile(r"^(#{1,6}) +(.*?)\s*$")
_ID = re.compile(r"^R-\d{3,}$")
_NUMBER = re.compile(r"^\d+$")


class SpecRefused(ValueError):
    """The spec cannot be read as the conventions say."""


@dataclass(frozen=True)
class ProjectSpec:
    approved: bool
    requirements: tuple[str, ...]
    thresholds: dict[str, Threshold]


def _cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def _is_table_line(line: str) -> bool:
    return line.lstrip().startswith("|")


def _thresholds_section(text: str) -> list[str]:
    """The lines under the heading, up to the next heading of any level."""
    lines = text.splitlines()
    in_plan, start = False, None
    for number, line in enumerate(lines):
        heading = _ANY_HEADING.match(line)
        if not heading:
            continue
        level, title = len(heading.group(1)), heading.group(2)
        if level <= 2:
            in_plan = level == 2 and title == "Eval plan"
        elif in_plan and title == HEADING:
            if start is not None:
                raise SpecRefused(f'the heading "{HEADING}" is there twice')
            start = number + 1
    if start is None:
        raise SpecRefused(f'no heading "{HEADING}" under "## Eval plan"')
    section = []
    for line in lines[start:]:
        if _ANY_HEADING.match(line):
            break
        section.append(line)
    return section


def _read_thresholds(text: str, requirements: tuple[str, ...]) -> dict[str, Threshold]:
    section = _thresholds_section(text)
    # Directly under the heading: only blank lines before the table.
    first = next((n for n, line in enumerate(section) if line.strip()), None)
    if first is None or not _is_table_line(section[first]):
        raise SpecRefused(f'no table directly under "{HEADING}"')
    table = []
    rest = first
    while rest < len(section) and _is_table_line(section[rest]):
        table.append(section[rest])
        rest += 1
    if any(_is_table_line(line) for line in section[rest:]):
        raise SpecRefused(f'more than one table under "{HEADING}"; exactly one table is read')
    if len(table) < 3:
        raise SpecRefused(f'the table under "{HEADING}" has no row')
    if tuple(_cells(table[0])) != COLUMNS:
        raise SpecRefused(
            f'the table under "{HEADING}" does not have exactly the columns '
            + ", ".join(COLUMNS)
        )
    thresholds: dict[str, Threshold] = {}
    for number, line in enumerate(table[2:], start=1):
        cells = _cells(line)
        if len(cells) != 3 or not _ID.match(cells[0]):
            raise SpecRefused(f"row {number} of the thresholds table does not start with a bare ID")
        requirement = cells[0]
        if not _NUMBER.match(cells[1]) or not _NUMBER.match(cells[2]):
            raise SpecRefused(f"the thresholds row of {requirement} does not hold two bare numbers")
        cases, minimum = int(cells[1]), int(cells[2])
        if cases < 1 or minimum > cases:
            raise SpecRefused(f"the thresholds row of {requirement} asks for more than its cases")
        if requirement in thresholds:
            raise SpecRefused(f"the thresholds table lists {requirement} twice")
        if requirement not in requirements:
            raise SpecRefused(
                f"the thresholds table lists {requirement}, which the spec does not have"
            )
        thresholds[requirement] = Threshold(min_passed=minimum, of=cases)
    return thresholds


def read(text: str) -> ProjectSpec:
    """What the harness reads of a project's spec, or `SpecRefused`."""
    status = _STATUS.search(text)
    approved = bool(status and _APPROVED.match(status.group(1).strip()))
    requirements = tuple(dict.fromkeys(_REQUIREMENT_HEADING.findall(text)))
    return ProjectSpec(
        approved=approved,
        requirements=requirements,
        thresholds=_read_thresholds(text, requirements),
    )


def compare(eval_set: EvalSet, spec: ProjectSpec) -> tuple[str, ...]:
    """Hold an eval set to its project's spec (R-004, R-048).

    Returns the spec's requirements that no case names, for the result
    (R-028). Raises `EvalSetRefused` naming every fault.
    """
    faults = []
    if not spec.approved:
        faults.append("the project's spec is not marked approved")
    named: set[str] = set()
    for case in eval_set.cases:
        for requirement in case.requirements:
            named.add(requirement)
            if requirement not in spec.requirements:
                faults.append(
                    f"case {case.id}: {requirement} is not a requirement of the project's spec"
                )
    for requirement in sorted(set(eval_set.thresholds) | set(spec.thresholds)):
        ours, theirs = eval_set.thresholds.get(requirement), spec.thresholds.get(requirement)
        if theirs is None:
            faults.append(f"{requirement} has a threshold in the eval set and none in the spec")
        elif ours is None:
            faults.append(f"{requirement} has a threshold in the spec and no case in the eval set")
        elif ours != theirs:
            faults.append(
                f"the threshold of {requirement} is {ours.min_passed} of {ours.of} in the "
                f"eval set and {theirs.min_passed} of {theirs.of} in the spec"
            )
    if faults:
        raise EvalSetRefused(faults)
    return tuple(r for r in spec.requirements if r not in named)
