"""The index store: its interface, and the store kept in memory.

Design task T-05, the in-memory half (docs/design.md, "Data" and "Updating
the index"; ADR-0002). SPEC.md R-018, R-019, R-041, R-047.

Rows are keyed by content. An embedding is kept once per text and model
and never changed. A version is a list of passages; writing a new version
deletes nothing, so two versions live side by side, and a passage that is
not in a version's list cannot be found in it. A version is searched only
once it has been marked complete.

`IndexStore` is what the retriever, the updater and the ready check are
written against. `InMemoryStore` is the one tests and dry runs use. The
Postgres store (the other half of T-05) waits for the database `platform`
is to provide (contract C-011) and must pass the same tests.

Old versions are removed by the updater (R-047), which decides which ones.
The store lists its versions, keeps the day a version was last used by a
ready check, and removes the versions it is told to, with every passage
and embedding that no remaining version uses.
"""

import math
import re
import threading
from collections.abc import Iterable, Iterator, Mapping, Sequence
from contextlib import AbstractContextManager, contextmanager
from dataclasses import dataclass
from datetime import date, datetime
from typing import Protocol

from ask_boris.chunker import Passage

_WORD = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


class UpdateInProgress(RuntimeError):
    """Another update holds this store; one update runs at a time."""


@dataclass(frozen=True)
class Hit:
    """A passage found by a vector search, with its distance: 0 is the same direction."""

    passage: Passage
    distance: float


@dataclass(frozen=True)
class VersionRecord:
    """What the store holds about one version, without its passages."""

    version: str
    completed_at: datetime | None
    last_used: date | None


class IndexStore(Protocol):
    """What every index store offers. A search raises `LookupError` for a
    version that is not complete and `ValueError` for a limit below 1. A
    version with no passages cannot be completed."""

    def version_is_complete(self, version: str) -> bool: ...

    def search_by_vector(
        self, version: str, vector: Sequence[float], *, limit: int
    ) -> list[Hit]: ...

    def search_by_text(self, version: str, query: str, *, limit: int) -> list[Passage]: ...

    def text_hashes_without_embedding(self, model: str, text_hashes: Iterable[str]) -> set[str]: ...

    def add_embeddings(self, model: str, vectors: Mapping[str, Sequence[float]]) -> None: ...

    def write_version(self, version: str, model: str, passages: Iterable[Passage]) -> None: ...

    def complete_version(self, version: str, *, units: float, at: datetime) -> None: ...

    def versions(self) -> list[VersionRecord]:
        """Every version the store holds, complete or not."""
        ...

    def record_use(self, version: str, day: date) -> None:
        """Note the day a ready check used a complete version (R-047). The
        day never moves back, and nothing else in the index changes.
        `LookupError` for a version that is not complete."""
        ...

    def remove_versions(self, versions: Iterable[str]) -> None:
        """Remove these versions: each one's list and record, then every
        passage and embedding that no remaining version uses (R-047).
        Removing no version removes nothing."""
        ...

    def exclusive(self) -> AbstractContextManager[None]:
        """Held by an update for as long as it writes. A second update that
        asks for it meanwhile gets `UpdateInProgress`; it does not wait."""
        ...


@dataclass
class _Version:
    model: str
    passage_hashes: tuple[str, ...]
    completed_at: datetime | None = None
    units: float | None = None
    last_used: date | None = None


class InMemoryStore:
    """An index store that lives in the process, for tests and dry runs.

    Its vector search is exact, as the Postgres store's is to be. Its text
    search counts how many different words of the query a passage holds,
    which stands in for the database's own text search.
    """

    def __init__(self) -> None:
        self._embeddings: dict[tuple[str, str], tuple[float, ...]] = {}
        self._passages: dict[str, Passage] = {}
        self._versions: dict[str, _Version] = {}
        self._update_lock = threading.Lock()

    # --- reading -------------------------------------------------------------

    def version_is_complete(self, version: str) -> bool:
        held = self._versions.get(version)
        return held is not None and held.completed_at is not None

    def search_by_vector(self, version: str, vector: Sequence[float], *, limit: int) -> list[Hit]:
        _check_limit(limit)
        held = self._complete(version)
        query = tuple(float(x) for x in vector)
        hits = []
        for passage_hash in held.passage_hashes:
            passage = self._passages[passage_hash]
            stored = self._embeddings[(held.model, passage.text_hash)]
            if len(stored) != len(query):
                raise ValueError("the vector has another length than the stored embeddings")
            hits.append(Hit(passage=passage, distance=_cosine_distance(query, stored)))
        hits.sort(key=lambda hit: (hit.distance, hit.passage.passage_hash))
        return hits[:limit]

    def search_by_text(self, version: str, query: str, *, limit: int) -> list[Passage]:
        _check_limit(limit)
        held = self._complete(version)
        words = set(_WORD.findall(query.lower()))
        if not words:
            return []
        scored = []
        for passage_hash in held.passage_hashes:
            passage = self._passages[passage_hash]
            found = len(words & set(_WORD.findall(passage.embedded_text.lower())))
            if found:
                scored.append((-found, passage_hash, passage))
        scored.sort(key=lambda entry: entry[:2])
        return [passage for _, _, passage in scored[:limit]]

    # --- writing -------------------------------------------------------------

    def text_hashes_without_embedding(self, model: str, text_hashes: Iterable[str]) -> set[str]:
        return {h for h in text_hashes if (model, h) not in self._embeddings}

    def add_embeddings(self, model: str, vectors: Mapping[str, Sequence[float]]) -> None:
        known_length = next((len(v) for (m, _), v in self._embeddings.items() if m == model), None)
        new = {text_hash: tuple(float(x) for x in vector) for text_hash, vector in vectors.items()}
        for text_hash, vector in new.items():
            if known_length is not None and len(vector) != known_length:
                raise ValueError("the vector has another length than the stored embeddings")
            known_length = len(vector)
            stored = self._embeddings.get((model, text_hash))
            if stored is not None and stored != vector:
                raise ValueError("an embedding, once written, is never changed")
        for text_hash, vector in new.items():
            self._embeddings[(model, text_hash)] = vector

    def write_version(self, version: str, model: str, passages: Iterable[Passage]) -> None:
        passages = list(passages)
        hashes = tuple(sorted(p.passage_hash for p in passages))
        held = self._versions.get(version)
        if held is not None and held.completed_at is not None:
            if held.passage_hashes != hashes or held.model != model:
                raise ValueError("a complete version cannot be given other passages")
            return
        for passage in passages:
            self._passages[passage.passage_hash] = passage
        self._versions[version] = _Version(model=model, passage_hashes=hashes)

    def complete_version(self, version: str, *, units: float, at: datetime) -> None:
        held = self._versions.get(version)
        if held is None:
            raise LookupError(f"no such version: {version!r}")
        if not held.passage_hashes:
            # An empty index would look ready and find nothing for anything.
            raise ValueError("a version with no passages cannot be completed")
        for passage_hash in held.passage_hashes:
            passage = self._passages[passage_hash]
            if (held.model, passage.text_hash) not in self._embeddings:
                raise ValueError("a passage of this version has no embedding yet")
        if held.completed_at is None:
            held.completed_at = at
            held.units = units

    def versions(self) -> list[VersionRecord]:
        return [
            VersionRecord(version=name, completed_at=held.completed_at, last_used=held.last_used)
            for name, held in sorted(self._versions.items())
        ]

    def record_use(self, version: str, day: date) -> None:
        held = self._complete(version)
        if held.last_used is None or day > held.last_used:
            held.last_used = day

    def remove_versions(self, versions: Iterable[str]) -> None:
        removed = [self._versions.pop(v) for v in set(versions) if v in self._versions]
        if not removed:
            return
        used_passages = {h for held in self._versions.values() for h in held.passage_hashes}
        used_embeddings = {
            (held.model, self._passages[h].text_hash)
            for held in self._versions.values()
            for h in held.passage_hashes
        }
        self._passages = {h: p for h, p in self._passages.items() if h in used_passages}
        self._embeddings = {k: v for k, v in self._embeddings.items() if k in used_embeddings}

    @contextmanager
    def exclusive(self) -> Iterator[None]:
        if not self._update_lock.acquire(blocking=False):
            raise UpdateInProgress("another update of this index is running")
        try:
            yield
        finally:
            self._update_lock.release()

    def _complete(self, version: str) -> _Version:
        held = self._versions.get(version)
        if held is None or held.completed_at is None:
            raise LookupError(f"the index holds no complete version {version!r}")
        return held


def _check_limit(limit: int) -> None:
    if limit < 1:
        raise ValueError("a search's limit is at least 1")


def _cosine_distance(a: Sequence[float], b: Sequence[float]) -> float:
    norm = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    if norm == 0:
        return 1.0
    return 1.0 - sum(x * y for x, y in zip(a, b, strict=True)) / norm
