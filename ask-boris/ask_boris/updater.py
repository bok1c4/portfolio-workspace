"""Brings an index in line with a set of passages.

Design task T-06 (docs/design.md, "Updating the index"; ADR-0004).
SPEC.md R-017, R-018 and R-019.

An update writes one version of the index: it embeds the texts that have
no embedding yet, writes the version's list of passages, and marks the
version complete. It deletes nothing. It is safe to stop and to run again:

- Embeddings are written batch by batch, so a run that fails or is killed
  has kept what it embedded, and the next run embeds only the rest.
- It states the most units it may use. When it has used them and more is
  left to embed, it stops and fails without completing the version. The
  maximum is checked before each batch, since a call's cost is known only
  once it is made. So an update can pass its maximum by the cost of one
  batch, never by more; and a last batch that passes it still completes
  the version, because nothing is left to embed (R-019: "when it would
  embed more, then it stops").
- A refusal or a fault of platform's library is passed on unchanged, and
  nothing is called again in that run (contract C-009, rule C009-18).
- One update runs at a time on one store.

This never runs in the serving process. In development it is the
preparation of an eval run; in production a step of the deploy.

Removing old versions is in the approved design but is asked for by no
requirement of the spec, so it is not built here (OPEN_QUESTIONS.md,
OQ-049).
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import datetime

from portfolio_platform import models

from ask_boris import chunker
from ask_boris.chunker import Passage
from ask_boris.store import IndexStore, UpdateInProgress

__all__ = ["MaximumReached", "UpdateInProgress", "UpdateReport", "update_index"]


class MaximumReached(Exception):
    """The update used its maximum with texts still to embed (SPEC.md R-019)."""

    def __init__(self, units_used: float, maximum_units: float):
        super().__init__(
            f"the update used {units_used:g} of its {maximum_units:g} units "
            "with texts still to embed; what it embedded is kept"
        )
        self.units_used = units_used
        self.maximum_units = maximum_units


@dataclass
class UpdateReport:
    """What an update did: the version it completed, and what that cost."""

    version: str
    units_used: float = 0.0
    # Every call made, as platform's library reported it, in the form the
    # eval harness asks of a preparation step (contract C-005, C005-6).
    calls: list[dict] = field(default_factory=list)


def update_index(
    store: IndexStore,
    passages: Sequence[Passage],
    *,
    maximum_units: float,
    units_per_million_tokens: float,
    now: datetime,
    allow_synthetic: bool,
    batch_size: int = 32,
    embed: Callable[[Sequence[str]], object] = models.embed,
) -> UpdateReport:
    """Write and complete the version of the index that holds `passages`.

    `maximum_units` is the most units the update may use, by the rule of
    R-019. `units_per_million_tokens` is the embedding model's rate, used
    only to estimate a call for which the library reports no usage.
    `allow_synthetic` is true in development only: the production index
    never holds a synthetic passage (R-017).
    """
    passages = list(passages)
    if not passages:
        raise ValueError("an index needs at least one passage")
    if not allow_synthetic and any(p.synthetic for p in passages):
        raise ValueError("this index may not hold a synthetic passage (SPEC.md R-017)")
    if batch_size < 1:
        raise ValueError("a batch holds at least one text")

    model = models.EMBEDDING_MODEL
    version = chunker.index_version(passages, model)
    report = UpdateReport(version=version)

    with store.exclusive():
        if store.version_is_complete(version):
            return report

        texts = {p.text_hash: p.embedded_text for p in passages}
        missing = sorted(store.text_hashes_without_embedding(model, texts))
        for start in range(0, len(missing), batch_size):
            if report.units_used >= maximum_units:
                raise MaximumReached(report.units_used, maximum_units)
            batch = missing[start : start + batch_size]
            batch_texts = [texts[text_hash] for text_hash in batch]
            # A refusal or a fault leaves here unchanged; nothing is retried.
            answer = embed(batch_texts)
            store.add_embeddings(model, dict(zip(batch, answer.vectors, strict=True)))
            report.calls.append(_call_record(answer))
            used = answer.usage.allowance_amount
            if used is None:
                # The library could not learn the usage: count our own
                # estimate, so a run never counts less than it may have used.
                characters = sum(len(text) for text in batch_texts)
                used = characters / 4 * units_per_million_tokens / 1_000_000
            report.units_used += used

        store.write_version(version, model, passages)
        store.complete_version(version, units=report.units_used, at=now)
    return report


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
