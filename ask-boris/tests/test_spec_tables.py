"""The two tables of SPEC.md that other things read.

The eval harness reads the table under "Thresholds in force" and refuses
this project's eval set unless its rows are a bare requirement ID and two
bare numbers, equal to the eval set's thresholds (evals SPEC.md R-048). A
threshold changes only by a change to the spec that the owner approves.

These tests hold the approved numbers a second time, on purpose. They
exist because a careless edit of the traceability table once overwrote
rows of the thresholds table: both begin with a requirement's ID.
SPEC.md R-025 is the requirement the thresholds serve.
"""

import re
from pathlib import Path

SPEC = (Path(__file__).resolve().parent.parent / "SPEC.md").read_text(encoding="utf-8")

# Approved by the owner on 2026-12-04, amendments S-1, S-6, S-13 and S-17.
IN_FORCE = {
    "R-036": (40, 34),
    # S-64: nine answer cases, one miss (owner, 2026-12-08, "Yes, add e2-09").
    "R-002": (9, 8),
    "R-037": (9, 8),
    "R-009": (2, 2),
    "R-007": (2, 2),
    "R-005": (3, 3),
    "R-006": (4, 4),
    "R-010": (1, 1),
    "R-030": (3, 3),
}
FROM_STAGE_B = {"R-001": (3, 2), "R-008": (1, 1)}


def _table_under(heading: str) -> list[str]:
    """The lines of the one table directly under a heading."""
    lines = SPEC.split("\n")
    start = next(i for i, line in enumerate(lines) if line.strip("# ").strip() == heading)
    rows = []
    for line in lines[start + 1 :]:
        if line.startswith("#"):
            break
        if line.startswith("|"):
            rows.append(line)
        elif rows and line.strip():
            break
    return rows


def _thresholds(heading: str) -> dict[str, tuple[int, int]]:
    rows = _table_under(heading)
    assert rows[0] == "| Requirement | Cases | Must pass at least |"
    assert rows[1] == "| --- | --- | --- |"
    found = {}
    for row in rows[2:]:
        match = re.fullmatch(r"\| (R-\d{3}) \| (\d+) \| (\d+) \|", row)
        assert match, f"not a bare ID and two bare numbers: {row!r}"
        assert match.group(1) not in found, f"{match.group(1)} is listed twice"
        found[match.group(1)] = (int(match.group(2)), int(match.group(3)))
    return found


def test_r025_the_thresholds_in_force_are_the_approved_ones_in_the_form_the_harness_reads():
    assert _thresholds("Thresholds in force") == IN_FORCE


def test_r025_the_thresholds_from_stage_b_are_the_approved_ones():
    assert _thresholds("Thresholds from stage B") == FROM_STAGE_B


def test_r025_no_threshold_asks_for_more_cases_than_there_are():
    for cases, must_pass in (IN_FORCE | FROM_STAGE_B).values():
        assert 1 <= must_pass <= cases


def test_r025_every_requirement_with_a_threshold_has_its_heading():
    for requirement in IN_FORCE | FROM_STAGE_B:
        assert re.search(rf"^#{{2,6}} {requirement}: ", SPEC, flags=re.MULTILINE), requirement


def test_r025_the_spec_is_marked_approved_as_the_harness_requires():
    assert re.search(r"^- Status: Approved \d{4}-\d{2}-\d{2}$", SPEC, flags=re.MULTILINE)


def test_every_requirement_has_exactly_one_row_in_the_traceability_table():
    # root CLAUDE.md, rule 4: every requirement is traced.
    headings = re.findall(r"^### (R-\d{3}): ", SPEC, flags=re.MULTILINE)
    assert len(headings) == len(set(headings)) == 47
    rows = _table_under("Traceability")
    assert rows[0] == "| Requirement | Test or eval case | Status |"
    traced = [re.match(r"\| (R-\d{3}) \S", row).group(1) for row in rows[2:]]
    assert sorted(traced) == sorted(headings)
