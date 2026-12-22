"""The index store: its interface, the store kept in memory, and the
Postgres store.

Design task T-05 (docs/design.md, "Data" and "Updating the index";
ADR-0002; S-38, S-40 to S-43). SPEC.md R-018, R-019, R-024, R-041, R-047.
Contract C-011 for the Postgres store.

Rows are keyed by content. An embedding is kept once per text and model
and never changed. A version is a list of passages; writing a new version
deletes nothing, so two versions live side by side, and a passage that is
not in a version's list cannot be found in it. A version is searched only
once it has been marked complete.

`IndexStore` is what the retriever and the updater are
written against. `InMemoryStore` is the one tests and dry runs use.
`PostgresStore` is the one the service, the eval run and the deploy's
update use, on the database `platform` provides (contract C-011); both
pass the same tests.

A store is used inside `opened()`. The Postgres store connects there, and
nowhere else, and closes the connection when the block ends: a retrieval
holds one connection for its questions to the index (S-30), an update one
for all of its work (R-024; C-011, rule C011-12).

Old versions are removed by the updater (R-047), which decides which ones.
The store lists its versions, keeps the day a version was last used to
answer a question, and removes the versions it is told to, with every passage
and embedding that no remaining version uses.
"""

import math
import re
import threading
import time
import uuid
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from contextlib import AbstractContextManager, contextmanager
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Protocol

import psycopg
from psycopg import errors

from ask_boris import day_numbers, migration, question_log
from ask_boris.chunker import Passage

_WORD = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")

# docs/design.md, "Retrieval" (S-47): words a text search leaves out. Common
# English words, which nearly every passage holds, so they say nothing about
# which passage answers a question (OQ-071).
STOP_WORDS = frozenset(
    """
    a about above after again against all am an and any are as at be because been
    before being below between both but by can could did do does doing down during
    each few for from further had has have having he her here hers herself him
    himself his how i if in into is it its itself just me more most my myself no nor
    not now of off on once only or other our ours ourselves out over own same she
    should so some such than that the their theirs them themselves then there these
    they this those through to too under until up very was we were what when where
    which while who whom why will with would you your yours yourself yourselves
    """.split()
)


def query_words(query: str) -> set[str]:
    """The words of a question a text search looks for (S-47)."""
    return set(_WORD.findall(query.lower())) - STOP_WORDS


def _weight(passages: int, holding: int) -> float:
    """How rare a word is among a version's passages (S-47): the natural
    logarithm of one more than their number over the number that hold it.
    A word every passage holds weighs least, never nothing, so a version of
    one passage can still be found by its words."""
    return math.log((passages + 1) / holding) if holding else 0.0


class UpdateInProgress(RuntimeError):
    """Another update holds this store; one update runs at a time."""


class StoreUnreachable(RuntimeError):
    """The database cannot be reached, or did not answer in time (C-011,
    rule C011-13). Its text never holds the address."""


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
        """Note the day a question was answered from a complete version (R-047). The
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

    def opened(self) -> AbstractContextManager["IndexStore"]:
        """The store, ready to be used until the block ends. Everything
        else is asked of what this gives."""
        ...

    def add_question(self, question: day_numbers.Question) -> None:
        """Add one question's numbers to its day's row of its kind (R-034)."""
        ...

    def day_rows(self) -> list[day_numbers.Row]:
        """Every day from the day of the first row to today (UTC), each
        kind written, with zeros where nothing was written (S-41). None at
        all when no row was ever written."""
        ...

    def log_question(self, entry: question_log.Entry) -> None:
        """Add one entry to the question log, then purge it (R-048; S-71,
        S-72). The serving role may do this, and nothing else to the log."""
        ...

    def purge_question_log(self) -> int:
        """Remove every entry whose hour is 12 days old or more; how many."""
        ...

    def logged_questions(self, *, since: datetime) -> list[question_log.Logged]:
        """The entries asked at or after `since`, newest first. The writer
        role only."""
        ...

    def delete_logged_questions(self, ids: Iterable[str]) -> int:
        """Delete these entries; how many there were. The writer role only."""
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
    which stands in for the database's own text search. `now` is the clock
    its purge of the question log reads, so a test can hold it still.
    """

    def __init__(self, *, now: Callable[[], datetime] = lambda: datetime.now(UTC)) -> None:
        self._now = now
        self._embeddings: dict[tuple[str, str], tuple[float, ...]] = {}
        self._passages: dict[str, Passage] = {}
        self._versions: dict[str, _Version] = {}
        self._update_lock = threading.Lock()
        self._days: dict[tuple[date, str], day_numbers.Row] = {}
        self._question_log: list[question_log.Logged] = []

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
        words = query_words(query)
        if not words:
            return []
        held_words = {
            h: set(_WORD.findall(self._passages[h].embedded_text.lower()))
            for h in held.passage_hashes
        }
        count = len(held_words)
        weights = {
            word: _weight(count, sum(word in found for found in held_words.values()))
            for word in words
        }
        scored = []
        for passage_hash, found in held_words.items():
            score = round(sum(weights[w] for w in words & found), 9)
            if score > 0:
                scored.append((-score, passage_hash, self._passages[passage_hash]))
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
    def opened(self) -> Iterator["InMemoryStore"]:
        yield self

    # --- the day's numbers (T-11) --------------------------------------------

    def add_question(self, question: day_numbers.Question) -> None:
        held = self._days.get((question.day, question.kind)) or _empty_row(
            question.day, question.kind
        )
        self._days[(question.day, question.kind)] = day_numbers.Row(
            day=held.day,
            kind=held.kind,
            count=held.count + 1,
            counted_calls=held.counted_calls + question.counted_calls,
            units=held.units + question.units,
            fallback_answers=held.fallback_answers + question.fallback_answers,
            time_ranges=_one_more(held.time_ranges, question.time_range),
            start_ranges=_one_more(held.start_ranges, question.start_range),
        )

    def day_rows(self) -> list[day_numbers.Row]:
        if not self._days:
            return []
        day, today = min(d for d, _ in self._days), datetime.now(UTC).date()
        rows = []
        while day <= today:
            for kind in day_numbers.WRITTEN_KINDS:
                rows.append(self._days.get((day, kind)) or _empty_row(day, kind))
            day += timedelta(days=1)
        return rows

    # --- the question log (T-22) --------------------------------------------

    def log_question(self, entry: question_log.Entry) -> None:
        self._question_log.append(question_log.Logged(id=str(uuid.uuid4()), entry=entry))
        self.purge_question_log()

    def purge_question_log(self) -> int:
        now = self._now()
        kept = [
            logged
            for logged in self._question_log
            if not question_log.expired(logged.entry.asked_hour, now)
        ]
        removed = len(self._question_log) - len(kept)
        self._question_log = kept
        return removed

    def logged_questions(self, *, since: datetime) -> list[question_log.Logged]:
        found = [logged for logged in self._question_log if logged.entry.asked_hour >= since]
        return sorted(found, key=lambda logged: logged.entry.asked_hour, reverse=True)

    def delete_logged_questions(self, ids: Iterable[str]) -> int:
        wanted = set(ids)
        kept = [logged for logged in self._question_log if logged.id not in wanted]
        removed = len(self._question_log) - len(kept)
        self._question_log = kept
        return removed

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


def _empty_row(day: date, kind: str) -> day_numbers.Row:
    zeros = (0,) * day_numbers.RANGES
    return day_numbers.Row(day, kind, 0, 0, 0.0, 0, zeros, zeros)


def _one_more(ranges: tuple[int, ...], index: int | None) -> tuple[int, ...]:
    if index is None:
        return ranges
    return tuple(count + (1 if n == index else 0) for n, count in enumerate(ranges))


def _check_limit(limit: int) -> None:
    if limit < 1:
        raise ValueError("a search's limit is at least 1")


def _cosine_distance(a: Sequence[float], b: Sequence[float]) -> float:
    norm = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    if norm == 0:
        return 1.0
    return 1.0 - sum(x * y for x, y in zip(a, b, strict=True)) / norm


# --- the Postgres store -----------------------------------------------------------

# S-38 (C-011, rule C011-14): the process holds at most 5 connections at
# once. Every Postgres store of the process counts against this one number.
MAX_CONNECTIONS = 5
CONNECTIONS = threading.BoundedSemaphore(MAX_CONNECTIONS)
# C011-13: a connection attempt is allowed 5 seconds, a sleeping database
# being woken by it.
CONNECT_SECONDS = 5.0
# One update at a time (docs/design.md, "It can be stopped"): a lock of the
# writer role's session, which C011-11 allows on the direct address only.
_UPDATE_LOCK = "ask_boris.index_update"

_PASSAGE_COLUMNS = (
    "p.kind, p.repository, p.source_commit, p.path, p.title, p.trail, "
    "p.section, p.url, p.text, p.status, p.synthetic"
)


class PostgresStore:
    """The index in the database `platform` provides (contract C-011).

    `address` is a key of C011-8, read by whoever makes the store: the
    serving role's for the service and an eval run's cases, the writer
    role's for the migration and the update. It is used as it is, never
    built from parts, and never written anywhere.

    Nothing connects until `opened()`. The wait for one of the process's
    places (S-38) counts toward the `connect_seconds` allowed to connect.
    `statement_seconds`, when given, limits each query; it is set for the
    query's own transaction only (`SET LOCAL`), as the pooled address
    requires (C011-10). A failure to connect, or a query ended by its
    limit, is `StoreUnreachable`, without the driver's text.
    """

    def __init__(
        self,
        address: str,
        *,
        slots: threading.Semaphore = CONNECTIONS,
        connect_seconds: float = CONNECT_SECONDS,
        statement_seconds: float | None = None,
    ) -> None:
        self._address = address
        self.slots = slots
        self.connect_seconds = connect_seconds
        self.statement_seconds = statement_seconds
        self._connection: psycopg.Connection | None = None

    def __repr__(self) -> str:
        return "PostgresStore(<address withheld>)"

    # --- connecting ----------------------------------------------------------------

    @contextmanager
    def opened(self) -> Iterator["PostgresStore"]:
        if self._connection is not None:
            yield self
            return
        started = time.monotonic()
        if not self.slots.acquire(timeout=self.connect_seconds):
            raise StoreUnreachable(
                "the database cannot be reached: every connection of this process is in use"
            )
        try:
            left = self.connect_seconds - (time.monotonic() - started)
            connection = self._connect(left)
            store = PostgresStore(
                self._address,
                slots=self.slots,
                connect_seconds=self.connect_seconds,
                statement_seconds=self.statement_seconds,
            )
            store._connection = connection
            try:
                yield store
            finally:
                store._connection = None
                connection.close()
        finally:
            self.slots.release()

    def _connect(self, seconds: float) -> psycopg.Connection:
        if seconds <= 0:
            raise StoreUnreachable("the database cannot be reached in the time allowed")
        try:
            # libpq counts whole seconds, and no fewer than 2.
            return psycopg.connect(
                self._address, autocommit=True, connect_timeout=max(2, math.ceil(seconds))
            )
        except psycopg.Error:
            # The driver's text may hold the address (C011-8).
            raise StoreUnreachable("the database cannot be reached") from None

    def migrate(self) -> None:
        """Create or bring up to date this project's tables, as the writer
        role (C011-17, C011-18)."""
        with self.opened() as store, store._transaction() as cursor:
            for statement in migration.STATEMENTS:
                cursor.execute(statement)

    @contextmanager
    def _transaction(self) -> Iterator[psycopg.Cursor]:
        if self._connection is None:
            raise RuntimeError("a Postgres store is used inside opened() only")
        try:
            with self._connection.transaction(), self._connection.cursor() as cursor:
                if self.statement_seconds is not None:
                    cursor.execute(
                        "select set_config('statement_timeout', %s, true)",
                        (f"{max(1, round(self.statement_seconds * 1000))}ms",),
                    )
                yield cursor
        except errors.DataException as failure:
            raise ValueError(_vector_problem(failure)) from None
        except psycopg.OperationalError:
            # A query ended by its limit, or a connection that was lost.
            raise StoreUnreachable("the database did not answer in time") from None

    def _fetch(self, sql: str, params: Sequence = ()) -> list[tuple]:
        with self._transaction() as cursor:
            cursor.execute(sql, params)
            return cursor.fetchall() if cursor.description else []

    # --- reading -------------------------------------------------------------------

    def version_is_complete(self, version: str) -> bool:
        rows = self._fetch(
            "select 1 from index_state where version = %s and completed_at is not null",
            (version,),
        )
        return bool(rows)

    def search_by_vector(self, version: str, vector: Sequence[float], *, limit: int) -> list[Hit]:
        _check_limit(limit)
        with self._transaction() as cursor:
            model = self._complete_model(cursor, version)
            cursor.execute(
                f"""
                select {_PASSAGE_COLUMNS}, e.vector <=> %s::vector as distance
                from index_versions v
                join passages p on p.passage_hash = v.passage_hash
                join embeddings e on e.text_hash = p.text_hash and e.model = %s
                where v.version = %s
                order by distance, p.passage_hash
                limit %s
                """,
                (_vector(vector), model, version, limit),
            )
            return [Hit(passage=_passage(row[:11]), distance=float(row[11])) for row in cursor]

    def search_by_text(self, version: str, query: str, *, limit: int) -> list[Passage]:
        _check_limit(limit)
        # The same words and weights as the in-memory store (S-47), each
        # found by the database's own text search.
        words = sorted(query_words(query))
        with self._transaction() as cursor:
            self._complete_model(cursor, version)
            if not words:
                return []
            holds = ["(p.search @@ plainto_tsquery('simple', %s))::int"] * len(words)
            cursor.execute(
                f"""
                select count(*), {", ".join(f"sum({h})" for h in holds)}
                from index_versions v
                join passages p on p.passage_hash = v.passage_hash
                where v.version = %s
                """,
                (*words, version),
            )
            count, *holding = cursor.fetchone()
            weights = [_weight(count, int(h or 0)) for h in holding]
            score = " + ".join(f"{h} * %s" for h in holds)
            cursor.execute(
                f"""
                select {_PASSAGE_COLUMNS}, score from (
                    select p.*, round(({score})::numeric, 9) as score
                    from index_versions v
                    join passages p on p.passage_hash = v.passage_hash
                    where v.version = %s
                ) p
                where score > 0
                order by score desc, p.passage_hash
                limit %s
                """,
                (*[x for pair in zip(words, weights, strict=True) for x in pair], version, limit),
            )
            return [_passage(row[:11]) for row in cursor]

    def versions(self) -> list[VersionRecord]:
        rows = self._fetch(
            "select version, completed_at, last_used from index_state order by version"
        )
        return [
            VersionRecord(version=version, completed_at=completed_at, last_used=last_used)
            for version, completed_at, last_used in rows
        ]

    # --- writing -------------------------------------------------------------------

    def text_hashes_without_embedding(self, model: str, text_hashes: Iterable[str]) -> set[str]:
        wanted = set(text_hashes)
        if not wanted:
            return set()
        rows = self._fetch(
            "select text_hash from embeddings where model = %s and text_hash = any(%s)",
            (model, list(wanted)),
        )
        return wanted - {row[0] for row in rows}

    def add_embeddings(self, model: str, vectors: Mapping[str, Sequence[float]]) -> None:
        new = {text_hash: tuple(float(x) for x in vector) for text_hash, vector in vectors.items()}
        if not new:
            return
        with self._transaction() as cursor:
            cursor.execute(
                "select vector_dims(vector) from embeddings where model = %s limit 1", (model,)
            )
            row = cursor.fetchone()
            lengths = {len(vector) for vector in new.values()} | ({row[0]} if row else set())
            if len(lengths) > 1:
                raise ValueError("the vector has another length than the stored embeddings")
            hashes = list(new)
            texts = [_vector(new[h]) for h in hashes]
            cursor.execute(
                """
                select e.text_hash from embeddings e
                join unnest(%s::text[], %s::text[]) as n(text_hash, vector)
                    on n.text_hash = e.text_hash
                where e.model = %s and e.vector <> n.vector::vector
                """,
                (hashes, texts, model),
            )
            if cursor.fetchone():
                raise ValueError("an embedding, once written, is never changed")
            cursor.executemany(
                "insert into embeddings (model, text_hash, vector) values (%s, %s, %s::vector) "
                "on conflict do nothing",
                [(model, h, v) for h, v in zip(hashes, texts, strict=True)],
            )

    def write_version(self, version: str, model: str, passages: Iterable[Passage]) -> None:
        passages = list(passages)
        hashes = sorted(p.passage_hash for p in passages)
        with self._transaction() as cursor:
            cursor.execute(
                "select model, completed_at from index_state where version = %s for update",
                (version,),
            )
            row = cursor.fetchone()
            if row is not None and row[1] is not None:
                cursor.execute(
                    "select passage_hash from index_versions where version = %s "
                    "order by passage_hash",
                    (version,),
                )
                if row[0] != model or [r[0] for r in cursor] != hashes:
                    raise ValueError("a complete version cannot be given other passages")
                return
            cursor.executemany(
                """
                insert into passages (passage_hash, text_hash, kind, repository,
                    source_commit, path, title, trail, section, url, text, status,
                    synthetic, search)
                values (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                    to_tsvector('simple', %s))
                on conflict do nothing
                """,
                [
                    (
                        p.passage_hash,
                        p.text_hash,
                        p.kind,
                        p.repository,
                        p.commit,
                        p.path,
                        p.title,
                        list(p.trail),
                        p.section,
                        p.url,
                        p.text,
                        p.status,
                        p.synthetic,
                        p.embedded_text,
                    )
                    for p in passages
                ],
            )
            cursor.execute(
                "insert into index_state (version, model) values (%s, %s) "
                "on conflict (version) do update set model = excluded.model",
                (version, model),
            )
            cursor.execute("delete from index_versions where version = %s", (version,))
            cursor.executemany(
                "insert into index_versions (version, passage_hash, synthetic) "
                "values (%s, %s, %s) on conflict do nothing",
                [(version, p.passage_hash, p.synthetic) for p in passages],
            )

    def complete_version(self, version: str, *, units: float, at: datetime) -> None:
        with self._transaction() as cursor:
            cursor.execute(
                "select model, completed_at from index_state where version = %s for update",
                (version,),
            )
            row = cursor.fetchone()
            if row is None:
                raise LookupError(f"no such version: {version!r}")
            model, completed_at = row
            cursor.execute(
                """
                select count(*), count(e.text_hash)
                from index_versions v
                join passages p on p.passage_hash = v.passage_hash
                left join embeddings e on e.text_hash = p.text_hash and e.model = %s
                where v.version = %s
                """,
                (model, version),
            )
            passages, embedded = cursor.fetchone()
            if not passages:
                # An empty index would look ready and find nothing for anything.
                raise ValueError("a version with no passages cannot be completed")
            if embedded < passages:
                raise ValueError("a passage of this version has no embedding yet")
            if completed_at is None:
                cursor.execute(
                    "update index_state set completed_at = %s, units = %s where version = %s",
                    (at, units, version),
                )

    # --- the day's numbers (T-11) --------------------------------------------

    def add_question(self, question: day_numbers.Question) -> None:
        """One statement: the day's row of the kind is made, or added to.
        The serving role may do this (S-42)."""
        ranges = [0] * day_numbers.RANGES
        ranges[question.time_range] = 1
        starts = [0] * day_numbers.RANGES
        start = 0 if question.start_range is None else question.start_range
        started = 0 if question.start_range is None else 1
        starts[start] = started
        with self._transaction() as cursor:
            cursor.execute(
                """
                insert into daily_numbers as n (
                    day, kind, count, counted_calls, units, fallback_answers,
                    time_ranges, start_ranges
                )
                values (%s, %s, 1, %s, %s, %s, %s, %s)
                on conflict (day, kind) do update set
                    count = n.count + 1,
                    counted_calls = n.counted_calls + excluded.counted_calls,
                    units = n.units + excluded.units,
                    fallback_answers = n.fallback_answers + excluded.fallback_answers,
                    time_ranges[%s] = n.time_ranges[%s] + 1,
                    start_ranges[%s] = n.start_ranges[%s] + %s
                """,
                (
                    question.day,
                    question.kind,
                    question.counted_calls,
                    question.units,
                    question.fallback_answers,
                    ranges,
                    starts,
                    # Postgres counts an array's places from 1.
                    question.time_range + 1,
                    question.time_range + 1,
                    start + 1,
                    start + 1,
                    started,
                ),
            )

    def day_rows(self) -> list[day_numbers.Row]:
        """Read from the view, which the serving role may not read."""
        return [
            day_numbers.Row(
                day=day,
                kind=kind,
                count=count,
                counted_calls=calls,
                units=float(units),
                fallback_answers=fallback,
                time_ranges=tuple(ranges),
                start_ranges=tuple(starts),
            )
            for day, kind, count, calls, units, fallback, ranges, starts in self._fetch(
                """
                select day, kind, count, counted_calls, units, fallback_answers,
                    time_ranges, start_ranges
                from daily_numbers_by_day order by day, kind
                """
            )
        ]

    # --- the question log (T-22) --------------------------------------------

    def log_question(self, entry: question_log.Entry) -> None:
        """One transaction: the entry, then the purge (S-71, S-72). The
        serving role may insert and run the purge, and do nothing else."""
        with self._transaction() as cursor:
            cursor.execute(
                """
                insert into question_log (
                    asked_hour, question, rewritten, result_kind, result_text,
                    cited_links, earlier_turns, index_version
                )
                values (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    entry.asked_hour,
                    entry.question,
                    entry.rewritten,
                    entry.result_kind,
                    entry.result_text,
                    list(entry.cited_links),
                    entry.earlier_turns,
                    entry.index_version,
                ),
            )
            cursor.execute("select purge_question_log()")

    def purge_question_log(self) -> int:
        ((removed,),) = self._fetch("select purge_question_log()")
        return removed

    def logged_questions(self, *, since: datetime) -> list[question_log.Logged]:
        return [
            question_log.Logged(
                id=str(id_),
                entry=question_log.Entry(
                    asked_hour=asked_hour,
                    question=question,
                    rewritten=rewritten,
                    result_kind=kind,
                    result_text=text,
                    cited_links=tuple(links),
                    earlier_turns=turns,
                    index_version=version,
                ),
            )
            for id_, asked_hour, question, rewritten, kind, text, links, turns, version in (
                self._fetch(
                    """
                    select id, asked_hour, question, rewritten, result_kind, result_text,
                        cited_links, earlier_turns, index_version
                    from question_log where asked_hour >= %s
                    order by asked_hour desc, id
                    """,
                    (since,),
                )
            )
        ]

    def delete_logged_questions(self, ids: Iterable[str]) -> int:
        wanted = [str(uuid.UUID(i)) for i in ids]
        with self._transaction() as cursor:
            cursor.execute("delete from question_log where id = any(%s::uuid[])", (wanted,))
            return cursor.rowcount

    def record_use(self, version: str, day: date) -> None:
        with self._transaction() as cursor:
            cursor.execute(
                """
                update index_state set last_used = %s
                where version = %s and completed_at is not null
                    and (last_used is null or last_used < %s)
                """,
                (day, version, day),
            )
            if cursor.rowcount == 0:
                self._complete_model(cursor, version)

    def remove_versions(self, versions: Iterable[str]) -> None:
        names = sorted(set(versions))
        if not names:
            return
        with self._transaction() as cursor:
            # The list goes with its record (on delete cascade).
            cursor.execute("delete from index_state where version = any(%s)", (names,))
            if cursor.rowcount == 0:
                return
            cursor.execute(
                "delete from passages p where not exists "
                "(select 1 from index_versions v where v.passage_hash = p.passage_hash)"
            )
            cursor.execute(
                """
                delete from embeddings e where not exists (
                    select 1 from index_versions v
                    join index_state s on s.version = v.version
                    join passages p on p.passage_hash = v.passage_hash
                    where p.text_hash = e.text_hash and s.model = e.model
                )
                """
            )

    @contextmanager
    def exclusive(self) -> Iterator[None]:
        (held,) = self._fetch("select pg_try_advisory_lock(hashtext(%s))", (_UPDATE_LOCK,))[0]
        if not held:
            raise UpdateInProgress("another update of this index is running")
        try:
            yield
        finally:
            if self._connection is not None and not self._connection.closed:
                self._fetch("select pg_advisory_unlock(hashtext(%s))", (_UPDATE_LOCK,))

    def _complete_model(self, cursor: psycopg.Cursor, version: str) -> str:
        cursor.execute(
            "select model from index_state where version = %s and completed_at is not null",
            (version,),
        )
        row = cursor.fetchone()
        if row is None:
            raise LookupError(f"the index holds no complete version {version!r}")
        return row[0]


def _vector(values: Sequence[float]) -> str:
    return "[" + ",".join(repr(float(x)) for x in values) + "]"


def _vector_problem(failure: Exception) -> str:
    if "dimensions" in str(failure):
        return "the vector has another length than the stored embeddings"
    return "the database refused a value"


def _passage(row: Sequence) -> Passage:
    kind, repository, commit, path, title, trail, section, url, text, status, synthetic = row
    return Passage(
        kind=kind,
        repository=repository,
        commit=commit,
        path=path,
        title=title,
        trail=tuple(trail),
        section=section,
        url=url,
        text=text,
        status=status,
        synthetic=synthetic,
    )
