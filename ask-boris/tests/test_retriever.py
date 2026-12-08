"""The retriever (design task T-07).

docs/design.md, "A question" ("Retrieval", "Nothing relevant"); ADR-0002.
SPEC.md R-005, R-021, R-036, and what S-30 and S-31 give the retriever
of R-040 and R-047. It runs on the in-memory store. Most tests
give it a scripted embedding call; the last ones run it through platform's
real library against platform's fakes (contract C-009). Every text is made
up for the test.
"""

from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, date, datetime

import pytest
from portfolio_platform import models
from portfolio_platform_fakes.model_access import ModelAccessFakes

from ask_boris import chunker, pipeline, retriever
from ask_boris.chunker import Source
from ask_boris.store import InMemoryStore

NOW = datetime(2026, 12, 6, 12, 0, tzinfo=UTC)
MODEL = models.EMBEDDING_MODEL
VERSION = "v1"
CUTOFF = 0.5
BIG_SHARE = {"share.workers-ai": 10_000}


def _passage(n: int, body: str, commit: str = "a" * 40):
    source = Source(
        kind="repository",
        repository="bok1c4/portfolio-workspace",
        commit=commit,
        path=f"docs/doc{n:02d}.md",
        text=f"# Document {n}\n\n## Part\n\n{body}\n",
    )
    (passage,) = chunker.chunk(source)
    return passage


def _store(vectors: dict, version: str = VERSION, store: InMemoryStore | None = None):
    """A store holding one complete version: these passages with these vectors."""
    store = store or InMemoryStore()
    store.add_embeddings(MODEL, {p.text_hash: v for p, v in vectors.items()})
    store.write_version(version, MODEL, list(vectors))
    store.complete_version(version, units=1.0, at=NOW)
    return store


@dataclass
class _Usage:
    input_tokens: int = 5
    output_tokens: int = 0
    allowance_amount: float | None = 0.1
    allowance_measure: str = "workers_ai.unit"


@dataclass
class _Embeddings:
    vectors: tuple
    usage: _Usage
    provider: str = "workers-ai"
    model: str = MODEL


class ScriptedEmbed:
    """Stands in for `models.embed`: answers every query with one vector."""

    def __init__(self, vector=(1.0, 0.0, 0.0), error: Exception | None = None):
        self.vector = vector
        self.error = error
        self.calls: list[list[str]] = []

    def __call__(self, texts):
        self.calls.append(list(texts))
        if self.error:
            raise self.error
        return _Embeddings(vectors=(tuple(self.vector),), usage=_Usage())


class Watched:
    """Passes every search on to a store and notes how it was asked."""

    def __init__(self, store):
        self.store = store
        self.searches: list[tuple[str, str, int]] = []
        self.asked: list[str] = []
        # When the store was opened and closed, and what was asked while it
        # was not open (R-024, S-30: one connection for a retrieval).
        self.opened_and_closed: list[str] = []
        self.asked_while_closed: list[str] = []
        self.open = False

    @contextmanager
    def opened(self):
        self.opened_and_closed.append("open")
        self.open = True
        try:
            yield self
        finally:
            self.open = False
            self.opened_and_closed.append("close")

    def _note(self, what):
        self.asked.append(what)
        if not self.open:
            self.asked_while_closed.append(what)

    def version_is_complete(self, version):
        self._note("complete?")
        return self.store.version_is_complete(version)

    def record_use(self, version, day):
        self._note("record use")
        self.store.record_use(version, day)

    def search_by_vector(self, version, vector, *, limit):
        self._note("search")
        self.searches.append(("vector", version, limit))
        return self.store.search_by_vector(version, vector, limit=limit)

    def search_by_text(self, version, query, *, limit):
        self._note("search")
        self.searches.append(("text", version, limit))
        return self.store.search_by_text(version, query, limit=limit)


def _retrieve(store, query="How is the service hosted?", *, embed=None, **changes):
    options = {"cutoff": CUTOFF, "embed": embed or ScriptedEmbed(), "now": lambda: NOW}
    options.update(changes)
    return retriever.retriever(store, VERSION, **options)(query)


# Three passages. NEAR lies in the direction of the query; the others do not.
NEAR = _passage(1, "The service runs on Railway and sleeps when idle.")
SIDE = _passage(2, "Decision D-047 sets ten questions a day for one visitor.")
FAR = _passage(3, "The site lives in its own repository on Vercel.")
THREE = {NEAR: (1.0, 0.0, 0.0), SIDE: (0.6, 0.8, 0.0), FAR: (0.0, 0.0, 1.0)}


# --- R-036: retrieval finds the source ---------------------------------------


def test_r036_the_query_is_embedded_once_and_the_call_is_reported():
    embed = ScriptedEmbed()
    found = _retrieve(_store(THREE), "How is the service hosted?", embed=embed)
    assert embed.calls == [["How is the service hosted?"]]
    assert found.calls == (
        {
            "kind": "embedding",
            "provider": "workers-ai",
            "model": MODEL,
            "fell_back": False,
            "input_tokens": 5,
            "output_tokens": 0,
            "allowance_amount": 0.1,
            "allowance_measure": "workers_ai.unit",
        },
    )


def test_r036_what_is_returned_is_what_the_pipeline_asks_of_a_retriever():
    # OPEN_QUESTIONS.md, OQ-054: a function from the query to `Retrieved`.
    found = _retrieve(_store(THREE))
    assert isinstance(found, pipeline.Retrieved)
    assert isinstance(found.passages, tuple)


def test_r036_the_index_is_searched_both_ways_20_passages_each_in_this_version():
    store = Watched(_store(THREE))
    _retrieve(store)
    assert sorted(store.searches) == [("text", VERSION, 20), ("vector", VERSION, 20)]


def test_r036_the_nearest_passage_by_vector_comes_first_when_the_words_find_nothing():
    found = _retrieve(_store(THREE), "kubernetes")
    assert found.passages == (NEAR, SIDE, FAR)


def test_r036_a_passage_found_both_ways_comes_before_one_found_one_way():
    # By vector the order is NEAR, SIDE, FAR. The words find SIDE alone, so
    # SIDE is second by vector and first by text, and NEAR first by vector only.
    found = _retrieve(_store(THREE), "What does D-047 say?")
    assert found.passages == (SIDE, NEAR, FAR)


def test_r036_an_identifier_far_from_the_query_by_vector_is_found_by_its_text():
    # 25 passages nearer the query than the one that names the identifier:
    # the vector search's 20 leave it out, the text search brings it in.
    vectors = {_passage(n, f"Filler passage number {n}."): (1.0, n / 1000, 0.0) for n in range(25)}
    named = _passage(99, "Decision D-047 sets ten questions a day for one visitor.")
    vectors[named] = (0.0, 0.0, 1.0)
    found = _retrieve(_store(vectors), "What does D-047 say?")
    assert named in found.passages


def test_r036_two_lists_that_disagree_are_merged_by_rank_alternately():
    # By vector: A, B, C. By text ("alpha beta gamma", rarer words weighing
    # more; S-47): C, B, A. D holds none of the words, so none of them is in
    # every passage, and it is last by vector.
    a = _passage(1, "gamma only here.")
    b = _passage(2, "beta gamma here.")
    c = _passage(3, "alpha beta gamma here.")
    d = _passage(4, "nothing of that.")
    store = _store(
        {a: (1.0, 0.0, 0.0), b: (0.8, 0.6, 0.0), c: (0.0, 1.0, 0.0), d: (-1.0, 0.0, 0.0)}
    )
    found = _retrieve(store, "alpha beta gamma")
    # A and C are first in one list and third in the other; B is second in
    # both. First-and-third outranks second-and-second, and a tie is broken
    # the same way every time.
    assert found.passages[2] == b
    assert set(found.passages[:2]) == {a, c}
    assert _retrieve(store, "alpha beta gamma").passages == found.passages


def test_r036_a_passage_is_returned_once_though_both_searches_find_it():
    found = _retrieve(_store(THREE), "Railway service idle")
    assert len(found.passages) == len(set(found.passages)) == 3


def test_r036_only_this_builds_version_is_searched():
    old = _passage(7, "The service ran on a home server.", commit="b" * 40)
    store = _store(THREE)
    _store({old: (1.0, 0.0, 0.0)}, version="v0", store=store)
    found = _retrieve(store, "home server service")
    assert old not in found.passages and NEAR in found.passages


def test_r036_a_version_that_is_not_complete_is_an_error_not_an_empty_answer():
    store = InMemoryStore()
    with pytest.raises(LookupError):
        _retrieve(store)


def test_r036_a_fault_of_the_embedding_call_is_passed_on_unchanged():
    # The pipeline gives it the request's one retry (OQ-054).
    error = models.NoCapacity("none")
    with pytest.raises(models.NoCapacity) as raised:
        _retrieve(_store(THREE), embed=ScriptedEmbed(error=error))
    assert raised.value is error


def test_r029_the_retriever_embeds_through_platforms_library_by_default():
    assert retriever.retriever.__kwdefaults__["embed"] is models.embed


# --- R-021: the passages fit the answering call ------------------------------


def _many(count: int, chars: int):
    """Passages of `chars` characters each, nearest the query first."""
    vectors = {}
    for n in range(count):
        body = f"Passage {n:02d} " + "w" * (chars - len(f"Passage {n:02d} "))
        vectors[_passage(n, body)] = (1.0, n / 100, 0.0)
    return vectors


def test_r036_s55_at_most_two_passages_of_one_document_are_chosen():
    # Five sections of one document lie nearest the query; three other
    # documents a little further. Taking every section of the first would
    # leave a single document for the answer and for R-036 (OQ-081).
    big = chunker.chunk(
        Source(
            kind="repository",
            repository="bok1c4/portfolio-workspace",
            commit="a" * 40,
            path="docs/big.md",
            text="# Big\n\n"
            + "".join(f"## Part {n}\n\nThe service runs here, part {n}.\n\n" for n in range(5)),
        )
    )
    assert len({p.url for p in big}) >= 5
    others = [_passage(n, f"Other text number {n}.") for n in range(1, 4)]
    vectors = {p: (1.0, 0.0, 0.0) for p in big} | {p: (0.9, 0.1, 0.0) for p in others}
    found = _retrieve(_store(vectors), "kubernetes")
    paths = [p.path for p in found.passages]
    assert paths.count("docs/big.md") == retriever.MAX_PER_DOCUMENT == 2
    assert set(paths) == {"docs/big.md", *(p.path for p in others)}


def test_r021_s63_at_most_six_passages_are_chosen():
    found = _retrieve(_store(_many(10, 200)), "kubernetes")
    assert retriever.MAX_PASSAGES == 6
    assert len(found.passages) == 6
    assert [p.text[:10] for p in found.passages] == [f"Passage {n:02d}" for n in range(6)]


def test_r036_s62_the_profile_is_not_held_to_the_per_document_cap():
    # The profile's sections lie nearest the query; each is a separate fact
    # the owner wrote to be answered from, so all of them are taken.
    profile = chunker.chunk(
        Source(
            kind="profile",
            repository="bok1c4/portfolio-workspace",
            commit="a" * 40,
            path="ask-boris/sources/profile.md",
            text="# Boris\n\n"
            + "".join(f"## Fact {n}\n\nHe built thing {n} in Go.\n\n" for n in range(5)),
        )
    )
    assert len({p.url for p in profile}) >= 5
    others = [_passage(n, f"Other text number {n}.") for n in range(1, 4)]
    vectors = {p: (1.0, 0.0, 0.0) for p in profile} | {p: (0.9, 0.1, 0.0) for p in others}
    found = _retrieve(_store(vectors), "kubernetes")
    kinds = [p.kind for p in found.passages]
    assert kinds.count("profile") == len(profile) == 5
    # The place left still goes to another document (6 passages, S-63).
    assert len(found.passages) == 6
    assert {p.path for p in found.passages if p.kind != "profile"} <= {p.path for p in others}


def test_r021_passages_are_taken_until_2000_estimated_tokens_are_filled():
    # Six passages of the longest size would be 2,100 estimated tokens.
    found = _retrieve(_store(_many(10, chunker.PASSAGE_CHARS)), "kubernetes")
    assert len(found.passages) == 5
    assert sum(len(p.text) for p in found.passages) / 4 <= 2000


def test_r021_six_passages_that_fill_exactly_2000_estimated_tokens_are_all_taken():
    vectors = _many(5, 1400)
    vectors[_passage(50, "x" * 1000)] = (0.0, 1.0, 0.0)
    found = _retrieve(_store(vectors), "kubernetes", cutoff=2.0)
    assert len(found.passages) == 6
    assert sum(len(p.text) for p in found.passages) / 4 == 2000


def test_r021_taking_stops_at_the_first_passage_that_does_not_fit():
    # In merged order: five long passages, then one that does not fit, then
    # a short one that would. Taking is in order, so the short one is left.
    vectors = _many(6, chunker.PASSAGE_CHARS)
    short = _passage(60, "A short passage.")
    vectors[short] = (0.0, 1.0, 0.0)
    found = _retrieve(_store(vectors), "kubernetes")
    assert len(found.passages) == 5 and short not in found.passages


# --- R-005: nothing relevant -------------------------------------------------


def test_r005_nothing_is_found_beyond_the_cutoff_when_no_word_matches():
    # The query points away from every passage and none of its words occur.
    embed = ScriptedEmbed(vector=(0.0, 1.0, 0.0))
    found = _retrieve(
        _store({NEAR: (1.0, 0.0, 0.0), FAR: (0.0, 0.0, 1.0)}), "kubernetes", embed=embed
    )
    assert found.passages == ()
    # The embedding was made and is still reported.
    assert [call["kind"] for call in found.calls] == ["embedding"]


def test_r005_a_word_that_is_found_is_enough_though_every_distance_is_beyond_the_cutoff():
    embed = ScriptedEmbed(vector=(0.0, 1.0, 0.1))
    store = _store({NEAR: (1.0, 0.0, 0.0), FAR: (0.0, 0.0, 1.0)})
    assert store.search_by_vector(VERSION, embed.vector, limit=1)[0].distance > CUTOFF
    found = _retrieve(store, "Is it on Vercel?", embed=embed)
    assert found.passages[0] == FAR


def test_r005_a_distance_within_the_cutoff_is_enough_though_no_word_is_found():
    found = _retrieve(_store(THREE), "kubernetes")
    assert found.passages[0] == NEAR


def test_r005_a_best_distance_exactly_at_the_cutoff_is_not_beyond_it():
    # SIDE is at distance 0.4 from the query (1 - 0.6); nothing is nearer.
    store = _store({SIDE: (0.6, 0.8, 0.0), FAR: (0.0, 0.0, 1.0)})
    (best,) = store.search_by_vector(VERSION, (1.0, 0.0, 0.0), limit=1)
    assert _retrieve(store, "kubernetes", cutoff=best.distance).passages != ()
    assert _retrieve(store, "kubernetes", cutoff=best.distance - 0.01).passages == ()


# --- R-040 (S-30): the index is asked for at retrieval ------------------------


def test_r040_s30_retrieval_asks_whether_the_version_is_complete_before_it_searches():
    embed, store = ScriptedEmbed(), Watched(_store(THREE))
    _retrieve(store, embed=embed)
    assert store.asked[0] == "complete?"
    assert store.asked.index("complete?") < store.asked.index("search")


def test_r040_s30_an_index_without_this_version_is_an_error_and_nothing_is_searched():
    incomplete = InMemoryStore()
    incomplete.add_embeddings(MODEL, {NEAR.text_hash: (1.0, 0.0, 0.0)})
    incomplete.write_version(VERSION, MODEL, [NEAR])
    for held in (InMemoryStore(), incomplete):
        store = Watched(held)
        with pytest.raises(LookupError):
            _retrieve(store)
        assert store.asked == ["complete?"]


def test_r040_s30_the_store_is_not_touched_before_the_embedding_was_answered():
    # The embedding is a call of platform's library like any other: when
    # it is refused, no connection has been opened.
    store = Watched(_store(THREE))
    with pytest.raises(models.LimitReached):
        _retrieve(store, embed=ScriptedEmbed(error=models.LimitReached("daily", limit="daily")))
    assert store.asked == []
    assert store.opened_and_closed == []


def test_r024_s30_a_retrieval_opens_the_store_once_and_closes_it_before_it_returns():
    # The Postgres store holds one connection while it is open (C-011, rule
    # C011-12): every question it asks goes through that one.
    store = Watched(_store(THREE))
    _retrieve(store)
    assert store.opened_and_closed == ["open", "close"]
    assert store.asked and store.asked_while_closed == []


def test_r024_s30_the_store_is_closed_when_the_index_lacks_the_version():
    store = Watched(InMemoryStore())
    with pytest.raises(LookupError):
        _retrieve(store)
    assert store.opened_and_closed == ["open", "close"]


# --- R-047 (S-31): a question records the day its version was used ------------


def test_r047_s31_retrieval_records_the_day_against_its_version():
    store = _store(THREE)
    _retrieve(store)
    (record,) = store.versions()
    assert record.last_used == date(2026, 12, 6)


def test_r047_s31_the_day_is_recorded_though_nothing_relevant_was_found():
    store = _store({NEAR: (1.0, 0.0, 0.0)})
    found = _retrieve(store, "kubernetes", embed=ScriptedEmbed(vector=(0.0, 1.0, 0.0)))
    assert found.passages == ()
    assert store.versions()[0].last_used == date(2026, 12, 6)


def test_r047_s31_a_second_question_the_same_day_changes_nothing_in_the_index():
    store = _store(THREE)
    _retrieve(store)
    before = store.versions()
    found = store.search_by_vector(VERSION, (1.0, 0.0, 0.0), limit=5)
    _retrieve(store)
    assert store.versions() == before
    assert store.search_by_vector(VERSION, (1.0, 0.0, 0.0), limit=5) == found


def test_r047_s31_a_version_that_is_not_complete_has_no_day_recorded():
    store = InMemoryStore()
    store.add_embeddings(MODEL, {NEAR.text_hash: (1.0, 0.0, 0.0)})
    store.write_version(VERSION, MODEL, [NEAR])
    with pytest.raises(LookupError):
        _retrieve(store)
    assert [record.last_used for record in store.versions()] == [None]


# --- through platform's library, and with the pipeline -----------------------


def test_r036_through_platforms_library_a_query_is_embedded_and_passages_are_found():
    with ModelAccessFakes("development", limits=BIG_SHARE) as fakes:
        (vector,) = models.embed(["anything"]).vectors
        store = _store({NEAR: vector, FAR: tuple(-x for x in vector)})
        found = retriever.retriever(store, VERSION, cutoff=3.0, now=lambda: NOW)(
            "Where does the service run?"
        )
        assert len(fakes.gateway.embed_requests()) == 2
    assert NEAR in found.passages
    assert found.calls[0]["kind"] == "embedding"
    assert found.calls[0]["model"].endswith("bge-m3")


def test_r005_through_platforms_library_a_spent_share_is_the_librarys_refusal():
    store = _store(THREE)
    with ModelAccessFakes("development", limits={"share.workers-ai": 0}):
        with pytest.raises(models.LimitReached):
            retriever.retriever(store, VERSION, cutoff=CUTOFF, now=lambda: NOW)(
                "Where does the service run?"
            )


# --- S-61: the merged order's constant -----------------------------------------


def test_r036_s61_the_merged_orders_constant_is_5():
    assert retriever.RANK_CONSTANT == 5


def test_r036_s61_the_first_of_one_list_outranks_a_passage_both_lists_hold_in_their_middle():
    first = _passage(1, "First by vector, not found by its words.")
    middle = _passage(2, "Tenth in both lists.")
    by_vector = [first, *(_passage(10 + n, f"Vector filler {n}.") for n in range(8)), middle]
    by_text = [*(_passage(30 + n, f"Text filler {n}.") for n in range(9)), middle]
    merged = retriever._merge(by_vector, by_text)
    # 1 / (5 + 1) against 1 / (5 + 10) twice. With a constant of 60 the
    # order would be the other way round (1/61 against 2/70).
    assert merged.index(first) < merged.index(middle)
