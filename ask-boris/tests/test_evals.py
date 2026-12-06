"""The eval entry points: the code half of design task T-13.

docs/design.md, "An eval run" (S-35, S-37); contract C-005, rules C005-5,
C005-6, C005-14, C005-16, C005-17 and C005-19. SPEC.md R-029, R-035 and
R-036.

The harness calls `prepare` once, then `retrieve` or `answer` once per
case, in one process. A dry run sets `EVALS_DRY_RUN` to `1` while it does
(C005-16); only then do the entry points use the in-memory store over the
made-up fixture. Every model call here goes to platform's fakes. Every
text is made up for the test.
"""

import importlib

import pytest
from portfolio_platform import models
from portfolio_platform_fakes.model_access import ModelAccessFakes
from test_service import _scripted_gateway

from ask_boris import chunker, evals

SHARE = {"share.workers-ai": 10_000}
CALL_FIELDS = {
    "kind",
    "provider",
    "model",
    "fell_back",
    "input_tokens",
    "output_tokens",
    "allowance_amount",
    "allowance_measure",
}


@pytest.fixture
def dry_run(monkeypatch):
    monkeypatch.setenv("EVALS_DRY_RUN", "1")
    evals.reset()
    yield
    evals.reset()


@pytest.fixture
def prepared(dry_run):
    with ModelAccessFakes("development", limits=SHARE) as fakes:
        evals.prepare()
        fakes.gateway.clear()
        yield fakes


def _fixture_word() -> str:
    """A word that occurs in one fixture document only, so text search finds it."""
    return "quillwort"


# --- the spellings the eval set names (C005-2, C005-5, C005-17) ------------------


@pytest.mark.parametrize("name", ["answer", "retrieve", "prepare"])
def test_r035_each_entry_point_the_design_names_can_be_imported(name):
    module, _, function = f"ask_boris.evals:{name}".partition(":")
    assert callable(getattr(importlib.import_module(module), function))


# --- S-37: the fixture only when a dry run says so --------------------------------


@pytest.mark.parametrize("value", [None, "", "0", "true", " 1", "1 ", "yes"])
def test_r029_s37_without_the_exact_dry_run_value_prepare_fails_and_calls_nothing(
    monkeypatch, value
):
    if value is None:
        monkeypatch.delenv("EVALS_DRY_RUN", raising=False)
    else:
        monkeypatch.setenv("EVALS_DRY_RUN", value)
    evals.reset()

    def no_call(*args, **kwargs):
        raise AssertionError("no model may be called")

    monkeypatch.setattr(models, "embed", no_call)
    with pytest.raises(evals.NoDatabase, match="C-011"):
        evals.prepare()
    # Nothing was built, so a case cannot run on a fixture either.
    with pytest.raises(evals.NotPrepared):
        evals.retrieve({"question": "Anything?"})


def test_r029_s37_in_a_dry_run_prepare_embeds_the_fixture_through_the_library(dry_run):
    with ModelAccessFakes("development", limits=SHARE) as fakes:
        prepared = evals.prepare()
        assert set(prepared) == {"calls"}
        assert prepared["calls"]
        for call in prepared["calls"]:
            assert set(call) == CALL_FIELDS
            assert call["kind"] == "embedding"
        assert fakes.gateway.requests


def test_s37_the_fixture_is_synthetic_and_not_this_repository():
    passages = [p for source in evals.fixture_sources() for p in chunker.chunk(source)]
    assert passages
    assert all(p.synthetic for p in passages)
    assert all(p.repository != "bok1c4/portfolio-workspace" for p in passages)


def test_r029_a_case_before_prepare_fails_that_case(dry_run):
    with pytest.raises(evals.NotPrepared):
        evals.answer({"question": "Anything?"})


# --- R-036, S-35: retrieve returns links, best first, each once -------------------


def test_r036_s35_retrieve_returns_the_passages_links_best_first_each_once(prepared):
    output = evals.retrieve({"question": f"What is a {_fixture_word()}?"})
    assert set(output) == {"sources", "calls"}
    sources = output["sources"]
    assert sources
    assert len(sources) == len(set(sources))
    assert all(s.startswith("https://github.com/") for s in sources)
    # The fixture document that holds the word is found.
    assert any("plants.md" in s for s in sources)


def test_r036_retrieve_makes_one_embedding_call_and_no_text_call(prepared):
    output = evals.retrieve({"question": f"What is a {_fixture_word()}?"})
    assert [call["kind"] for call in output["calls"]] == ["embedding"]
    assert all(set(call) == CALL_FIELDS for call in output["calls"])
    assert prepared.gateway.chat_requests() == []


# --- answer: the output of C005-6 -------------------------------------------------


def test_r035_answer_returns_the_result_its_citations_with_their_passages_and_calls(prepared):
    _scripted_gateway(
        prepared,
        f"QUERY What is a {_fixture_word()}?",
        f"A {_fixture_word()} is a made-up plant [1].",
    )
    output = evals.answer({"question": f"What is a {_fixture_word()}?"})
    assert set(output) == {"outcome", "text", "citations", "calls"}
    assert output["outcome"] == "answered"
    assert "[1]" in output["text"]
    (citation,) = output["citations"]
    assert set(citation) == {"source", "text"}
    assert citation["source"].startswith("https://github.com/")
    # The judge is shown the passage the citation relies on.
    assert _fixture_word() in citation["text"]
    kinds = [call["kind"] for call in output["calls"]]
    assert kinds.count("text") == 2
    assert kinds.count("embedding") == 1
    # Exactly the fields of C005-6: the harness refuses an output with more.
    assert all(set(call) == CALL_FIELDS for call in output["calls"])


def test_r035_answer_takes_earlier_turns(prepared):
    _scripted_gateway(prepared, "DECLINE out_of_scope")
    output = evals.answer(
        {
            "question": "And the weather?",
            "earlier_turns": [
                {"role": "visitor", "text": "What is ask-boris?"},
                {"role": "assistant", "text": "It answers questions."},
            ],
        }
    )
    assert output["outcome"] == "declined"
    assert output["citations"] == []
    sent = prepared.gateway.chat_requests()[0]
    assert "What is ask-boris?" in str(sent)


# --- C005-14: a refusal or fault of the library reaches the harness ---------------


def test_r035_a_limit_the_library_refuses_with_reaches_the_harness(dry_run):
    with ModelAccessFakes("development", limits=SHARE) as fakes:
        evals.prepare()
        # Both shares used up, so no provider can be fallen back to.
        fakes.set_limits({"share.workers-ai": 0, "share.openrouter": 0})
        with pytest.raises(models.LimitReached):
            evals.answer({"question": "What is ask-boris?"})


def test_r035_no_capacity_reaches_the_harness_and_is_not_turned_into_a_result(
    prepared, monkeypatch
):
    real = models.question

    class Refusing:
        def __init__(self, address):
            self.inner = real(address)

        def __enter__(self):
            self.asking = self.inner.__enter__()
            return self

        def __exit__(self, *exc):
            return self.inner.__exit__(*exc)

        def generate(self, *args, **kwargs):
            raise models.NoCapacity("no capacity")

    monkeypatch.setattr(models, "question", Refusing)
    with pytest.raises(models.NoCapacity):
        evals.answer({"question": "What is ask-boris?"})


def test_r035_a_refusal_during_retrieve_reaches_the_harness(prepared, monkeypatch):
    def refusing(texts):
        raise models.ModelFault("fault", status=500, call_id="x")

    monkeypatch.setattr(models, "embed", refusing)
    with pytest.raises(models.ModelFault):
        evals.retrieve({"question": "Anything?"})


# --- C005-19: nothing printed -----------------------------------------------------


def test_r035_the_entry_points_print_nothing(prepared, capsys):
    _scripted_gateway(prepared, "DECLINE out_of_scope")
    evals.retrieve({"question": "Anything?"})
    evals.answer({"question": "Anything?"})
    printed = capsys.readouterr()
    assert printed.out == "" and printed.err == ""


def test_r035_the_cutoff_is_the_starting_value():
    assert evals.CUTOFF == 0.5
