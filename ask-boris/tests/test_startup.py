"""The start-up checks (design task T-12; docs/design.md, "Deployment and
operations", "Start"). SPEC.md R-039 (no production deploy without the
judged checks) and R-017 (the production index holds no synthetic source).

The checks read only what they are given: the environment's name, the
eval set's text and the passages in the image. Nothing is contacted.
Every text here is made up for the test, except the eval set of this
folder, read where a test says so.
"""

from pathlib import Path

import pytest

from ask_boris import chunker, startup
from ask_boris.chunker import Source

EVAL_SET = Path(__file__).resolve().parent.parent / "evals" / "eval-set.yaml"

STAGE_A = """\
cases:
  - id: e2-01
    requirements: [R-002, R-037]
    entry_point: answer
    checks: [outcome_is, has_citation]
"""

STAGE_B = """\
cases:
  - id: e2-01
    requirements: [R-002, R-037]
    entry_point: answer
    checks: [outcome_is, has_citation]
  - id: e3-01
    requirements: [R-001]
    entry_point: answer
    checks: [outcome_is, has_citation, supported_by_sources]
"""

# A judged check, but on a case that names only R-008.
JUDGED_FOR_ANOTHER = """\
cases:
  - id: e3-02
    requirements: [R-008]
    entry_point: answer
    checks: [outcome_is, states_reference_points]
"""


def _passages(*, synthetic: bool = False):
    source = Source(
        kind="repository",
        repository="bok1c4/portfolio-workspace",
        commit="a" * 40,
        path="ask-boris/evals/synthetic/planted.md" if synthetic else "docs/real.md",
        text="# A document\n\nSome text.\n",
        synthetic=synthetic,
    )
    return chunker.chunk(source)


# --- R-039: no production start without a judged check for R-001 ----------------


def test_r039_production_refuses_to_start_with_an_eval_set_in_stage_a():
    with pytest.raises(startup.RefusedToStart, match="R-039"):
        startup.check("production", STAGE_A, _passages())


def test_r039_production_starts_with_a_judged_check_for_r001():
    startup.check("production", STAGE_B, _passages())


def test_r039_a_judged_check_for_another_requirement_is_not_enough():
    with pytest.raises(startup.RefusedToStart, match="R-039"):
        startup.check("production", JUDGED_FOR_ANOTHER, _passages())


def test_r039_this_folders_eval_set_is_in_stage_a_so_production_refuses_it():
    text = EVAL_SET.read_text(encoding="utf-8")
    with pytest.raises(startup.RefusedToStart, match="R-039"):
        startup.check("production", text, _passages())


@pytest.mark.parametrize("text", ["", "cases: [", "not: a list of cases\n", "cases: 3\n"])
def test_r039_an_eval_set_that_cannot_be_read_refuses_production(text):
    with pytest.raises(startup.RefusedToStart, match="R-039"):
        startup.check("production", text, _passages())


# --- R-017: no synthetic passage in production -----------------------------------


def test_r017_production_refuses_to_start_with_a_synthetic_passage_in_the_image():
    passages = [*_passages(), *_passages(synthetic=True)]
    with pytest.raises(startup.RefusedToStart, match="R-017"):
        startup.check("production", STAGE_B, passages)


def test_r017_r039_both_reasons_are_named_when_both_hold():
    passages = [*_passages(), *_passages(synthetic=True)]
    with pytest.raises(startup.RefusedToStart) as refused:
        startup.check("production", STAGE_A, passages)
    assert "R-039" in str(refused.value) and "R-017" in str(refused.value)


# --- Development, and an environment that is neither ------------------------------


def test_r039_r017_development_starts_in_stage_a_with_synthetic_passages():
    # Development is where stage A runs and where synthetic sources live.
    startup.check("development", STAGE_A, [*_passages(), *_passages(synthetic=True)])


@pytest.mark.parametrize("environment", ["", "Production", "prod", "staging"])
def test_r039_an_environment_that_is_neither_refuses_to_start(environment):
    # A misspelt name must not pass for development and skip the checks.
    with pytest.raises(startup.RefusedToStart, match="environment"):
        startup.check(environment, STAGE_B, _passages())
