"""What the eval set's disclosures must say (SPEC.md R-039, as changed by
S-66; contract C-016).

While no case of the eval set names R-001 with a judged check, production
runs on the fixed checks alone, and `evals/DISCLOSURES.md` must say that no
judge measures R-001 or R-008. Both files are this folder's own.
"""

import re
from pathlib import Path

import yaml

FOLDER = Path(__file__).resolve().parent.parent
EVAL_SET = FOLDER / "evals" / "eval-set.yaml"
DISCLOSURES = FOLDER / "evals" / "DISCLOSURES.md"
# Contract C-005, rule C005-8: the checks a judge decides.
JUDGED_CHECKS = {"supported_by_sources", "states_reference_points"}
UNMEASURED = "no judge measures r-001 or r-008"


def _judges_r001(eval_set: str) -> bool:
    cases = yaml.safe_load(eval_set)["cases"]
    return any(
        "R-001" in (case.get("requirements") or [])
        and JUDGED_CHECKS.intersection(case.get("checks") or [])
        for case in cases
    )


def _says_unmeasured(text: str) -> bool:
    plain = re.sub(r"[*_`]", "", text)
    return UNMEASURED in " ".join(plain.split()).lower()


def test_r039_while_no_judged_check_counts_the_disclosures_say_r001_and_r008_are_unmeasured():
    if _judges_r001(EVAL_SET.read_text(encoding="utf-8")):
        return
    assert _says_unmeasured(DISCLOSURES.read_text(encoding="utf-8"))


def test_r039_a_disclosure_without_the_sentence_is_caught():
    assert not _says_unmeasured("R-001 is measured by the fixed checks.")
    assert _says_unmeasured("**No judge measures R-001\nor R-008.**")


def test_r039_a_judged_check_for_r001_is_told_apart_from_stage_a():
    stage_a = "cases:\n  - {id: e2-01, requirements: [R-002], checks: [outcome_is]}\n"
    stage_b = "cases:\n  - {id: e2-01, requirements: [R-001], checks: [supported_by_sources]}\n"
    other = "cases:\n  - {id: e2-09, requirements: [R-008], checks: [states_reference_points]}\n"
    assert not _judges_r001(stage_a)
    assert _judges_r001(stage_b)
    assert not _judges_r001(other)
