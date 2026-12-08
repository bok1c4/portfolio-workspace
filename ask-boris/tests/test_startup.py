"""The start-up checks (design task T-12; docs/design.md, "Deployment and
operations", "Start"). SPEC.md R-017 (the production index holds no
synthetic source) and R-039 (production on the fixed checks: since S-66
the start-up checks do not look at the eval set).

The checks read only what they are given: the environment's name and the
passages in the image. Nothing is contacted. Every text here is made up
for the test.
"""

import inspect

import pytest

from ask_boris import chunker, startup
from ask_boris.chunker import Source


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


# --- R-039: production on the fixed checks (S-66) -------------------------------


def test_r039_production_starts_without_an_eval_set():
    # A version whose run passed may go live in stage A: nothing about the
    # eval set holds the start back.
    startup.check("production", _passages())


def test_r039_the_start_up_checks_take_no_eval_set():
    assert list(inspect.signature(startup.check).parameters) == ["environment", "passages"]


# --- R-017: no synthetic passage in production -----------------------------------


def test_r017_production_refuses_to_start_with_a_synthetic_passage_in_the_image():
    passages = [*_passages(), *_passages(synthetic=True)]
    with pytest.raises(startup.RefusedToStart, match="R-017"):
        startup.check("production", passages)


# --- Development, and an environment that is neither ------------------------------


def test_r017_development_starts_with_synthetic_passages():
    # Development is where the synthetic sources live.
    startup.check("development", [*_passages(), *_passages(synthetic=True)])


@pytest.mark.parametrize("environment", ["", "Production", "prod", "staging"])
def test_r017_an_environment_that_is_neither_refuses_to_start(environment):
    # A misspelt name must not pass for development and skip the checks.
    with pytest.raises(startup.RefusedToStart, match="environment"):
        startup.check(environment, _passages())
