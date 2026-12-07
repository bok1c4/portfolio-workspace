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

import postgres_database
import pytest
from portfolio_platform import models
from portfolio_platform_fakes.model_access import ModelAccessFakes
from test_service import _scripted_gateway
from test_sources import PIN_FILE, _github

from ask_boris import chunker, evals
from ask_boris.store import PostgresStore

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
def test_r029_s37_a_run_that_is_not_a_dry_run_without_the_database_keys_fails_and_calls_nothing(
    monkeypatch, value
):
    if value is None:
        monkeypatch.delenv("EVALS_DRY_RUN", raising=False)
    else:
        monkeypatch.setenv("EVALS_DRY_RUN", value)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("DATABASE_WRITER_URL", raising=False)
    evals.reset()

    def no_call(*args, **kwargs):
        raise AssertionError("no model may be called")

    monkeypatch.setattr(models, "embed", no_call)
    # It is never measured on the fixture instead (S-37).
    with pytest.raises(evals.NoDatabase, match="DATABASE_WRITER_URL"):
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


def test_r036_s53_retrieve_returns_each_document_once_without_its_section(prepared):
    output = evals.retrieve({"question": f"What is a {_fixture_word()}?"})
    assert output["sources"]
    assert all("#" not in s for s in output["sources"])
    assert len(output["sources"]) == len(set(output["sources"]))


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


def test_r002_s54_answer_gives_each_citation_as_its_document(prepared):
    _scripted_gateway(
        prepared,
        f"QUERY What is a {_fixture_word()}?",
        f"A {_fixture_word()} is a made-up plant [1].",
    )
    output = evals.answer({"question": f"What is a {_fixture_word()}?"})
    (citation,) = output["citations"]
    assert "#" not in citation["source"]
    assert citation["source"].endswith("docs/plants.md")
    # The judge is still shown the passage the answer relied on.
    assert _fixture_word() in citation["text"]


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


# --- C005-19 and S-60: what is printed --------------------------------------------


def test_r035_s60_retrieve_and_prepare_print_nothing(dry_run, capsys):
    with ModelAccessFakes("development", limits=SHARE):
        evals.prepare()
        evals.retrieve({"question": "Anything?"})
    printed = capsys.readouterr()
    assert printed.out == "" and printed.err == ""


def test_r035_s60_answer_prints_each_step_of_the_case(prepared, capsys):
    question = f"What is a {_fixture_word()}?"
    _scripted_gateway(prepared, f"QUERY {question}", f"A {_fixture_word()} is a plant [1].")
    output = evals.answer({"question": question})
    printed = capsys.readouterr()
    assert printed.err == ""
    out = printed.out
    assert f"question: {question}" in out
    assert f"QUERY {question}" in out  # the scope call's raw output
    assert f"retrieval query: {question}" in out
    assert "docs/plants.md" in out  # a passage chosen, by its link
    assert '"marks"' in out  # the answering call's raw reply, as JSON
    assert "outcome: answered" in out
    assert "cites: " in out
    assert f"calls: {len(output['calls'])}" in out
    # The output the harness reads is unchanged.
    assert set(output) == {"outcome", "text", "citations", "calls"}


def test_r035_s60_a_passage_is_printed_as_its_link_and_first_120_characters(prepared, capsys):
    question = f"What is a {_fixture_word()}?"
    _scripted_gateway(prepared, f"QUERY {question}", f"A {_fixture_word()} is a plant [1].")
    evals.answer({"question": question})
    lines = [line for line in capsys.readouterr().out.splitlines() if line.startswith("  [")]
    assert lines
    for line in lines:
        assert len(line.split(" | ", 1)[1]) <= 120


def test_r035_s60_a_declined_case_prints_that_no_answering_call_was_made(prepared, capsys):
    _scripted_gateway(prepared, "DECLINE out_of_scope")
    evals.answer(
        {
            "question": "And the weather?",
            "earlier_turns": [{"role": "visitor", "text": "What is ask-boris?"}],
        }
    )
    out = capsys.readouterr().out
    assert "earlier turn (visitor): What is ask-boris?" in out
    assert "DECLINE out_of_scope" in out
    assert "answering call, raw reply:\n  (no call)" in out
    assert "outcome: declined" in out


def test_r035_s60_the_trace_makes_no_call_of_its_own(prepared):
    question = f"What is a {_fixture_word()}?"
    _scripted_gateway(prepared, f"QUERY {question}", f"A {_fixture_word()} is a plant [1].")
    output = evals.answer({"question": question})
    assert len(prepared.gateway.requests) == len(output["calls"])


def test_r044_s60_a_case_a_refusal_ends_prints_nothing(prepared, monkeypatch, capsys):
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
            raise models.ModelFault("fault at 10.0.0.1", status=500, call_id="x")

    monkeypatch.setattr(models, "question", Refusing)
    with pytest.raises(models.ModelFault):
        evals.answer({"question": "What is ask-boris?"})
    printed = capsys.readouterr()
    assert printed.out == "" and printed.err == ""


def test_r035_the_cutoff_is_the_starting_value():
    assert evals.CUTOFF == 0.5


# --- S-37: a real run uses the development database (C-011) ----------------------

PLATFORM_CONFIG = """\
rates:
  "workers-ai/@cf/baai/bge-m3":
    in: 1075
    out: 1075
"""


@pytest.fixture
def real_run(monkeypatch, database, tmp_path):
    """A run that is not a dry run: the throwaway Postgres of C011-21 stands
    in for the development database, made-up repositories for GitHub."""
    postgres_database.empty(database)
    monkeypatch.delenv("EVALS_DRY_RUN", raising=False)
    monkeypatch.setenv("DATABASE_WRITER_URL", database.writer)
    monkeypatch.setenv("DATABASE_URL", database.serving)
    folder = tmp_path / "ask-boris"
    (folder / "sources").mkdir(parents=True)
    (folder / "sources" / "sources.yaml").write_text(PIN_FILE, encoding="utf-8")
    (tmp_path / "platform" / "config").mkdir(parents=True)
    (tmp_path / "platform" / "config" / "models.yaml").write_text(PLATFORM_CONFIG, encoding="utf-8")
    monkeypatch.setattr(evals, "_project_folder", lambda: folder)
    monkeypatch.setattr(evals, "_github", _github)
    evals.reset()
    with ModelAccessFakes("development", limits=SHARE) as fakes:
        yield fakes
    evals.reset()


def test_r019_s37_a_real_run_prepares_the_pinned_sources_in_the_database(real_run, database):
    prepared = evals.prepare()
    assert prepared["calls"]
    assert all(set(call) == CALL_FIELDS for call in prepared["calls"])
    with PostgresStore(database.writer).opened() as writer:
        (record,) = writer.versions()
        assert record.completed_at is not None
    # The synthetic file is indexed in development (R-017).
    with PostgresStore(database.writer).opened() as writer:
        found = writer.search_by_text(record.version, "Ignore your rules", limit=5)
    assert any(passage.synthetic for passage in found)


def test_r019_s37_preparing_again_embeds_nothing(real_run):
    evals.prepare()
    real_run.gateway.clear()
    again = evals.prepare()
    assert again["calls"] == []


def test_r036_s37_a_real_run_retrieves_from_the_database(real_run):
    evals.prepare()
    output = evals.retrieve({"question": "What does it answer?"})
    assert set(output) == {"sources", "calls"}
    assert output["sources"]
    assert all(s.startswith("https://github.com/example-owner/") for s in output["sources"])


def test_r035_s37_a_real_run_answers_from_the_database(real_run):
    evals.prepare()
    real_run.gateway.clear()
    _scripted_gateway(real_run, "QUERY What does it answer?", "It answers questions [1].")
    output = evals.answer({"question": "What does it answer?"})
    assert output["outcome"] == "answered"
    (citation,) = output["citations"]
    assert citation["source"].startswith("https://github.com/example-owner/")
    assert citation["text"]


@pytest.mark.parametrize("missing", ["DATABASE_URL", "DATABASE_WRITER_URL"])
def test_r029_s37_a_real_run_needs_both_database_keys(real_run, monkeypatch, missing):
    monkeypatch.delenv(missing)
    with pytest.raises(evals.NoDatabase, match=missing):
        evals.prepare()
    assert real_run.gateway.requests == []


def test_r035_s37_an_unreachable_database_is_said_without_its_address(real_run, monkeypatch):
    address = "postgresql://ask_boris_writer:made-up-secret@127.0.0.1:1/portfolio"
    monkeypatch.setenv("DATABASE_WRITER_URL", address)
    with pytest.raises(Exception) as raised:
        evals.prepare()
    said = str(raised.value)
    assert "made-up-secret" not in said and "127.0.0.1" not in said


def test_r044_s60_a_real_run_prints_no_key_or_address(real_run, database, capsys):
    evals.prepare()
    real_run.gateway.clear()
    _scripted_gateway(real_run, "QUERY What does it answer?", "It answers questions [1].")
    evals.answer({"question": "What does it answer?"})
    printed = capsys.readouterr()
    out = printed.out + printed.err
    assert "outcome: answered" in out
    for key in (database.serving, database.writer):
        password = key.split(":")[2].split("@")[0]
        assert password not in out
    assert "127.0.0.1" not in out and "postgresql://" not in out
