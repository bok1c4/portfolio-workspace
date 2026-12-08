"""Brings an index in line with a set of passages.

Design task T-06 (docs/design.md, "Updating the index"; ADR-0004).
SPEC.md R-017, R-018, R-019 and R-047.

An update writes one version of the index: it embeds the texts that have
no embedding yet, writes the version's list of passages, and marks the
version complete. It is safe to stop and to run again:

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

After it has completed a version, and still holding the store, it removes
the old versions R-047 does not keep. An update that fails, stops at its
maximum, or finds its version already complete removes nothing.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from portfolio_platform import models

from ask_boris import chunker
from ask_boris.chunker import Passage
from ask_boris.store import IndexStore, UpdateInProgress, VersionRecord

__all__ = ["MaximumReached", "UpdateInProgress", "UpdateReport", "update_index"]


# SPEC.md R-047: what is kept when old versions are removed.
KEPT_VERSIONS = 5
KEPT_AFTER_COMPLETION = timedelta(hours=24)
KEPT_AFTER_USE = timedelta(days=7)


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
    # How many texts were embedded, and which old versions were removed
    # (R-047): what the release command reports (S-68).
    embedded: int = 0
    removed: tuple[str, ...] = ()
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

    # One opening of the store for the whole update: for the Postgres store,
    # one connection of the writer role, which holds the update's lock.
    with store.opened() as index, index.exclusive():
        if index.version_is_complete(version):
            return report

        texts = {p.text_hash: p.embedded_text for p in passages}
        missing = sorted(index.text_hashes_without_embedding(model, texts))
        for start in range(0, len(missing), batch_size):
            if report.units_used >= maximum_units:
                raise MaximumReached(report.units_used, maximum_units)
            batch = missing[start : start + batch_size]
            batch_texts = [texts[text_hash] for text_hash in batch]
            # A refusal or a fault leaves here unchanged; nothing is retried.
            answer = embed(batch_texts)
            index.add_embeddings(model, dict(zip(batch, answer.vectors, strict=True)))
            report.calls.append(_call_record(answer))
            report.embedded += len(batch)
            used = answer.usage.allowance_amount
            if used is None:
                # The library could not learn the usage: count our own
                # estimate, so a run never counts less than it may have used.
                characters = sum(len(text) for text in batch_texts)
                used = characters / 4 * units_per_million_tokens / 1_000_000
            report.units_used += used

        index.write_version(version, model, passages)
        index.complete_version(version, units=report.units_used, at=now)
        # Still under the lock, and only after a version was completed (R-047).
        old = _versions_to_remove(index.versions(), just_completed=version, now=now)
        if old:
            index.remove_versions(old)
            report.removed = tuple(old)
    return report


def _versions_to_remove(
    records: Sequence[VersionRecord], *, just_completed: str, now: datetime
) -> list[str]:
    """The versions R-047 does not keep.

    Kept: the version just completed and the four completed most recently
    before it; any version completed in the last 24 hours; any version a
    question was answered from in the last 7 days. A version that was never completed
    is none of these, and no other update can be writing it while this one
    holds the store.
    """
    completed = [r for r in records if r.completed_at is not None and r.version != just_completed]
    completed.sort(key=lambda r: (r.completed_at, r.version), reverse=True)
    kept = {just_completed, *(r.version for r in completed[: KEPT_VERSIONS - 1])}
    first_day_kept = (now - KEPT_AFTER_USE).date()
    for record in completed:
        if record.completed_at >= now - KEPT_AFTER_COMPLETION:
            kept.add(record.version)
        if record.last_used is not None and record.last_used >= first_day_kept:
            kept.add(record.version)
    return sorted(r.version for r in records if r.version not in kept)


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
