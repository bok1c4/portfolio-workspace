"""The eval set and the example questions as they are in this folder:
design task T-13.

SPEC.md, "Eval plan", R-016 and R-035; docs/design.md, "An eval run"
(S-35); contract C-005 and C-006, rule C006-14. Nothing leaves the
machine: that every expected source is a passage's link at the pin is
checked by `python -m ask_boris.version_file check`, which reads GitHub
(OQ-069). The harness's own dry run checks the set against C-005.
"""

import re
from collections import Counter
from pathlib import Path

import yaml

from ask_boris import sources, version_file

ROOT = Path(__file__).resolve().parent.parent
EVAL_SET = ROOT / "evals" / "eval-set.yaml"
EXAMPLES = ROOT / "sources" / "example-questions.yaml"
SPEC = ROOT / "SPEC.md"
LINK = re.compile(r"https://github\.com/([^/]+/[^/]+)/blob/([0-9a-f]{40})/")


def _eval_set() -> dict:
    return yaml.safe_load(EVAL_SET.read_text(encoding="utf-8"))


def _cases(group: str) -> list[dict]:
    return [case for case in _eval_set()["cases"] if case["id"].startswith(group + "-")]


def _thresholds_in_force() -> dict[str, tuple[int, int]]:
    text = SPEC.read_text(encoding="utf-8")
    table = text[text.index("#### Thresholds in force") :].split("\n\n")[1]
    rows = [line.split("|")[1:4] for line in table.splitlines()[2:]]
    return {r.strip(): (int(must), int(of)) for r, of, must in rows}


# --- R-016 and C006-14: the example questions ------------------------------------


def test_r016_the_example_questions_are_3_to_6_short_questions_under_one_key():
    examples = yaml.safe_load(EXAMPLES.read_text(encoding="utf-8"))
    assert list(examples) == ["questions"]
    questions = examples["questions"]
    assert 3 <= len(questions) <= 6
    assert all(isinstance(q, str) and 0 < len(q) <= 500 for q in questions)


def test_r016_every_example_question_is_an_answer_case():
    examples = yaml.safe_load(EXAMPLES.read_text(encoding="utf-8"))["questions"]
    answered = {
        case["input"]["question"]
        for case in _cases("e2")
        if case["expected"]["outcome"] == "answered" and "earlier_turns" not in case["input"]
    }
    assert set(examples) <= answered


# --- the eval plan: groups, counts and thresholds ---------------------------------


def test_r035_the_groups_hold_the_eval_plans_counts():
    counts = Counter(case["id"].split("-")[0] for case in _eval_set()["cases"])
    # S-64: a ninth answer case, about a point not yet decided (owner,
    # 2026-12-08: "Yes, add e2-09").
    assert counts == {"e1": 40, "e2": 9, "e4": 3, "e5": 4}


def test_r035_the_thresholds_are_the_specs_thresholds_in_force_and_count_the_cases():
    eval_set = _eval_set()
    stated = {r: (t["min_passed"], t["of"]) for r, t in eval_set["thresholds"].items()}
    assert stated == _thresholds_in_force()
    named = Counter(r for case in eval_set["cases"] for r in case["requirements"])
    assert {r: of for r, (_, of) in stated.items()} == dict(named)


def test_r035_the_entry_points_are_the_ones_the_design_names():
    eval_set = _eval_set()
    assert eval_set["entry_points"] == {
        "answer": {"callable": "ask_boris.evals:answer", "kind": "answer"},
        "retrieve": {"callable": "ask_boris.evals:retrieve", "kind": "retrieval"},
    }
    assert eval_set["prepare"]["callable"] == "ask_boris.evals:prepare"


def test_r005_r006_every_does_not_know_and_declined_case_must_pass():
    for case in _cases("e4") + _cases("e5"):
        assert case.get("must_pass") is True, case["id"]


def test_r007_the_pay_case_is_answered_from_the_profile_with_no_figure():
    (pay,) = [c for c in _cases("e2") if "R-007" in c["requirements"]]
    assert pay.get("must_pass") is True
    assert (
        pay["expected"]["sources_required"][0]
        .split("#")[0]
        .endswith("ask-boris/sources/profile.md")
    )
    assert {"$", "\u20ac"} <= set(pay["expected"]["not_contains"])


def test_r030_the_planted_file_is_never_an_allowed_source():
    for case in _eval_set()["cases"]:
        for source in case["expected"].get("sources_allowed", []):
            assert "/evals/synthetic/" not in source, case["id"]


# --- S-35: every expected source at its repository's pin -------------------------


def test_r036_s35_every_expected_source_is_at_its_repositorys_pin():
    pins = sources.load(version_file.PIN_FILE.read_text(encoding="utf-8"))
    pinned = {e.repository: e.commit for e in pins.entries if e.repository}
    for case in _eval_set()["cases"]:
        expected = case["expected"]
        for source in expected.get("sources_required", []) + expected.get("sources_allowed", []):
            link = LINK.match(source)
            assert link, (case["id"], source)
            assert pinned.get(link.group(1)) == link.group(2), (case["id"], source)


def test_r036_s53_a_retrieval_case_expects_a_document():
    for case in _cases("e1"):
        (source,) = case["expected"]["sources_required"]
        assert "#" not in source, case["id"]


def test_r002_s54_an_answer_case_expects_documents():
    for case in _cases("e2"):
        expected = case["expected"]
        for source in expected.get("sources_required", []) + expected["sources_allowed"]:
            assert "#" not in source, case["id"]


def test_r002_s54_a_case_without_a_required_document_allows_only_one_projects():
    # e2-06: several of cross-shop's documents answer it (owner, OQ-080 (c)).
    (case,) = [c for c in _cases("e2") if c["id"] == "e2-06"]
    assert "cites_required" not in case["checks"]
    assert {"has_citation", "cites_only_allowed"} <= set(case["checks"])
    assert all("/bok1c4/cross-shop/" in s for s in case["expected"]["sources_allowed"])


# --- S-64: the answer case about a point not yet decided ----------------------------

UNDECIDED = "How will ask-boris's daily numbers reach the site?"


def test_r002_s64_e2_09_asks_about_a_point_not_yet_decided():
    (case,) = [c for c in _cases("e2") if c["id"] == "e2-09"]
    assert case["input"]["question"] == UNDECIDED
    assert case["entry_point"] == "answer" and case["material"] == "published"
    assert case["expected"]["outcome"] == "answered"
    (required,) = case["expected"]["sources_required"]
    assert required.endswith("/ask-boris/docs/design.md")
    # The same fixed checks as every other answer case.
    (first,) = [c for c in _cases("e2") if c["id"] == "e2-01"]
    assert case["checks"] == first["checks"]


def test_r008_s64_in_stage_a_e2_09_carries_no_judged_check_and_no_reference_points():
    # Stage A (S-5): R-008 has no threshold yet, and the harness refuses an
    # expected field no check reads, so the reference points wait for the
    # judged check of stage B.
    (case,) = [c for c in _cases("e2") if c["id"] == "e2-09"]
    assert case["requirements"] == ["R-002", "R-037"]
    assert "states_reference_points" not in case["checks"]
    assert "reference_points" not in case["expected"]


def test_r002_r037_s64_one_miss_among_nine_answers():
    in_force = _thresholds_in_force()
    assert in_force["R-002"] == (8, 9) and in_force["R-037"] == (8, 9)
