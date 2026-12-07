"""Finds the passages a question is answered from.

Design task T-07 (docs/design.md, "A question": "Retrieval" and "Nothing
relevant"; ADR-0002). SPEC.md R-005, R-021, R-036.

One embedding of the query. Then, and not before, the store is opened: a
connection is opened only after a call of platform's library was
answered (S-30), and it is closed before retrieval returns. The
retriever asks whether the index holds its version, complete; if not,
that is a `LookupError`, which the pipeline shows as "unavailable". It
records the day against the version, which the store does at most once a
day (R-047, S-31). The index is searched by vector distance and by text
search, 20 passages each, within one version, and the two lists are
merged by rank. Passages are taken in merged order until 8 are chosen or
2,000 estimated tokens are filled. If the best vector distance is beyond
the cut-off and the text search found nothing, nothing is returned, and
the pipeline answers "does not know" without a second call.

Three things the design leaves to the build (OPEN_QUESTIONS.md, OQ-058):

- "Merged by rank" is built as reciprocal rank fusion: a passage scores
  1 / (5 + its rank) in each list that holds it, and the sums are ordered
  from the highest. The constant was 60 until S-61: with 60, a passage
  both lists hold in their middle outranked the first of one list.
  Passages with the same score are ordered by their passage hash, so the
  order never depends on chance.
- A passage's estimated tokens are the characters of its text divided by
  four. Its title, section and status line are not counted here; the
  pipeline's own test of the answering call's size covers them.
- The cut-off has no value yet (OQ-033), so it is given by whoever binds
  the retriever and has no default.

A refusal or fault of platform's library, and any error of the store, are
passed on unchanged: the pipeline decides what each one means (OQ-054).
"""

from collections.abc import Callable, Sequence
from datetime import UTC, datetime

from portfolio_platform import models

from ask_boris.chunker import Passage
from ask_boris.pipeline import Retrieved
from ask_boris.store import IndexStore

SEARCH_LIMIT = 20
# docs/design.md, "Retrieval" (S-62): 6 until S-62; the budget still holds.
MAX_PASSAGES = 8
# docs/design.md, "Retrieval" (S-55): at most this many passages of one
# document are chosen, so that one long document cannot fill the budget.
# The profile is not held to it (S-62): its sections are separate facts the
# owner wrote to be answered from.
MAX_PER_DOCUMENT = 2
PASSAGE_BUDGET_TOKENS = 2000
# docs/design.md, "Retrieval" (S-61).
RANK_CONSTANT = 5


def retriever(
    store: IndexStore,
    version: str,
    *,
    cutoff: float,
    embed: Callable[[Sequence[str]], object] = models.embed,
    now: Callable[[], datetime] = lambda: datetime.now(UTC),
) -> Callable[[str], Retrieved]:
    """The retrieval the pipeline is handed, bound to one version of the index.

    `cutoff` is the vector distance beyond which the nearest passage does
    not count as relevant on its own.
    """

    def retrieve(query: str) -> Retrieved:
        answer = embed([query])
        calls = (_call_record(answer),)
        # One opening of the store for all of retrieval: for the Postgres
        # store, one connection, closed before this returns (R-024, S-30).
        with store.opened() as index:
            if not index.version_is_complete(version):
                raise LookupError("the index does not hold this build's version, complete")
            index.record_use(version, now().date())
            by_vector = index.search_by_vector(version, answer.vectors[0], limit=SEARCH_LIMIT)
            by_text = index.search_by_text(version, query, limit=SEARCH_LIMIT)
        nothing_near = not by_vector or by_vector[0].distance > cutoff
        if nothing_near and not by_text:
            return Retrieved(passages=(), calls=calls)
        merged = _merge([hit.passage for hit in by_vector], by_text)
        return Retrieved(passages=_within_budget(merged), calls=calls)

    return retrieve


def _merge(*lists: Sequence[Passage]) -> list[Passage]:
    """The lists as one, by reciprocal rank fusion."""
    scores: dict[str, float] = {}
    passages: dict[str, Passage] = {}
    for ranked in lists:
        for rank, passage in enumerate(ranked, start=1):
            key = passage.passage_hash
            passages[key] = passage
            scores[key] = scores.get(key, 0.0) + 1.0 / (RANK_CONSTANT + rank)
    return [passages[key] for key in sorted(scores, key=lambda key: (-scores[key], key))]


def _within_budget(merged: Sequence[Passage]) -> tuple[Passage, ...]:
    """The first passages of the merged order that fit the budget of R-021,
    at most `MAX_PER_DOCUMENT` of one document (S-55), the profile excepted
    (S-62)."""
    chosen: list[Passage] = []
    characters = 0
    per_document: dict[str, int] = {}
    for passage in merged:
        if len(chosen) == MAX_PASSAGES:
            break
        document = passage.url.split("#", 1)[0]
        capped = passage.kind != "profile"
        if capped and per_document.get(document, 0) == MAX_PER_DOCUMENT:
            continue
        if (characters + len(passage.text)) / 4 > PASSAGE_BUDGET_TOKENS:
            break
        chosen.append(passage)
        per_document[document] = per_document.get(document, 0) + 1
        characters += len(passage.text)
    return tuple(chosen)


def _call_record(answer) -> dict:
    return {
        "kind": "embedding",
        "provider": answer.provider,
        "model": answer.model,
        "fell_back": False,
        "input_tokens": answer.usage.input_tokens,
        "output_tokens": answer.usage.output_tokens,
        "allowance_amount": answer.usage.allowance_amount,
        "allowance_measure": answer.usage.allowance_measure,
    }
