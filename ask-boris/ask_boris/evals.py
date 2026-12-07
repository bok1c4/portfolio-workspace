"""The eval entry points: what the shared harness calls (contract C-005).

Design task T-13 (docs/design.md, "An eval run"; S-35, S-37). SPEC.md
R-029, R-035 and R-036.

    prepare:  ask_boris.evals:prepare
    retrieve: ask_boris.evals:retrieve   (kind: retrieval)
    answer:   ask_boris.evals:answer     (kind: answer)

The harness calls `prepare` once, then `retrieve` or `answer` once per
case, in one process. They call the same retriever and pipeline as the
service, with no visitor (`NOT_A_VISITOR`).

Which index they use (S-37): only when `EVALS_DRY_RUN` is exactly `1`,
which a dry run of the harness sets while it calls them (C005-16), does
`prepare` build the in-memory store over the made-up fixture below,
embedded through platform's library, which a dry run points at platform's
fakes. With any other value or none, they use the development database
of contract C-011: `prepare` reads the pinned sources from GitHub without
a key, synthetic files included (development), brings the tables up to
date and updates the index as the writer role (`DATABASE_WRITER_URL`,
C011-8, C011-17), within the maximum R-019's rule gives at the rate in
platform's configuration; the cases search it as the serving role
(`DATABASE_URL`), each query within 5 seconds. Without both keys
`prepare` fails before anything is called, so a real run is never
measured on the fixture. The pin file and platform's configuration are
read from the project's folder, the run's working folder (C-001), since
the harness installs a copy of this package.

A refusal or fault of platform's library is never turned into a result
here: the first one met during a case is raised again once the pipeline
has returned (C005-14), even where the service would show "no capacity" or
"unavailable".

What is printed is in the eval job's public log (C005-19). `prepare` and
`retrieve` print nothing. `answer` prints each case's steps once the case
has returned (S-60): the question, the scope call's raw output, the query
retrieval used, the passages chosen, the answering call's raw reply and
the result. All of it is public already: the eval set, passages of public
sources and the models' output. A case that a refusal or fault ends
prints nothing, so an error's text never reaches the log.
"""

import os
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from portfolio_platform import models

from ask_boris import chunker, pipeline, request, retriever, sources, updater, version_file
from ask_boris.store import IndexStore, InMemoryStore, PostgresStore

# OPEN_QUESTIONS.md, OQ-058 (c): the starting cut-off, given by the owner on
# 2026-12-06 until the first eval runs measure it (OQ-033).
CUTOFF = 0.5
# The example question a declined result shows. Until the example questions
# file exists (C-006, rule C006-14; T-13), a fixed one.
SUGGESTION = "What is ask-boris?"
DRY_RUN_VARIABLE = "EVALS_DRY_RUN"
# Contract C-011, rule C011-8: the eval run is given both keys.
SERVING_KEY = "DATABASE_URL"
WRITER_KEY = "DATABASE_WRITER_URL"
# docs/design.md, "Limits on the database": every query within 5 seconds.
_QUERY_SECONDS = 5.0
# A dry run's preparation embeds only the fixture, a few hundred tokens.
# Platform's fakes report every call's usage; for one they did not, the
# rate of bge-m3 in platform's config/models.yaml is counted.
_DRY_RUN_MAXIMUM_UNITS = 50
_DRY_RUN_RATE = 1075

# The fixture: made-up documents of a made-up repository, never part of a
# real index (S-37). Each has a word no other one has, so text search can
# find it.
_FIXTURE_REPOSITORY = "example-owner/dry-run-fixture"
_FIXTURE_COMMIT = "0" * 40
_FIXTURE = {
    "docs/plants.md": (
        "# Plants\n\n"
        "## Quillwort\n\n"
        "A quillwort is a made-up plant of this fixture. It grows in shallow "
        "water and has no flowers.\n"
    ),
    "docs/tools.md": (
        "# Tools\n\n"
        "## The marlinspike\n\n"
        "A marlinspike is a made-up tool of this fixture, used to open knots.\n"
    ),
    "docs/places.md": (
        "# Places\n\n"
        "## Brackwater\n\n"
        "Brackwater is a made-up town of this fixture, on a river mouth.\n"
    ),
}


# The fields of a call in C-005, rule C005-6. The pipeline's own record of a
# text call also holds the label its call was given, which C-005 does not
# take; only these are passed on.
CALL_FIELDS = (
    "kind",
    "provider",
    "model",
    "fell_back",
    "input_tokens",
    "output_tokens",
    "allowance_amount",
    "allowance_measure",
)


class NoDatabase(RuntimeError):
    """A run that is not a dry run needs the development database, which
    does not exist yet."""


class NotPrepared(RuntimeError):
    """A case was called before `prepare` built its index."""


@dataclass
class _Prepared:
    store: IndexStore
    version: str


_state: dict[str, _Prepared] = {}


def reset() -> None:
    """Forget what `prepare` built. For tests."""
    _state.clear()


def fixture_sources() -> list[chunker.Source]:
    """The made-up documents a dry run indexes, marked synthetic."""
    return [
        chunker.Source(
            kind="repository",
            repository=_FIXTURE_REPOSITORY,
            commit=_FIXTURE_COMMIT,
            path=path,
            text=text,
            synthetic=True,
        )
        for path, text in sorted(_FIXTURE.items())
    ]


def prepare() -> dict:
    """Build the index the cases search. Returns `{"calls": [...]}` (C005-17)."""
    reset()
    if os.environ.get(DRY_RUN_VARIABLE) != "1":
        return _prepare_in_the_database()
    store = InMemoryStore()
    passages = [p for source in fixture_sources() for p in chunker.chunk(source)]
    report = updater.update_index(
        store,
        passages,
        maximum_units=_DRY_RUN_MAXIMUM_UNITS,
        units_per_million_tokens=_DRY_RUN_RATE,
        now=datetime.now(UTC),
        allow_synthetic=True,
    )
    _state["index"] = _Prepared(store, report.version)
    return {"calls": [_call(c) for c in report.calls]}


def _project_folder() -> Path:
    """The project's folder: the working folder of an eval run (C-001)."""
    return Path.cwd()


def _github() -> sources.GitHub:
    return sources.PublicGitHub()


def _prepare_in_the_database() -> dict:
    """A real run's preparation, on the development database (S-37; C-011)."""
    missing = [key for key in (WRITER_KEY, SERVING_KEY) if not os.environ.get(key)]
    if missing:
        raise NoDatabase(
            "a real run needs the development database; not set: "
            + ", ".join(missing)
            + " (contract C-011, rule C011-8)"
        )
    folder = _project_folder()
    pins = sources.load((folder / "sources" / "sources.yaml").read_text(encoding="utf-8"))
    rate = version_file.embedding_rate(
        (folder.parent / "platform" / "config" / "models.yaml").read_text(encoding="utf-8")
    )
    read = sources.read(pins, _github(), development=True)
    passages = [passage for source in read for passage in chunker.chunk(source)]
    # R-019's maximum is of what production embeds; the margin covers the
    # few synthetic passages a development update adds (OQ-065 (b)).
    estimate = chunker.estimate_units(
        [p for p in passages if not p.synthetic], units_per_million_tokens=rate
    )
    writer = PostgresStore(os.environ[WRITER_KEY])
    writer.migrate()
    report = updater.update_index(
        writer,
        passages,
        maximum_units=chunker.update_maximum(estimate),
        units_per_million_tokens=rate,
        now=datetime.now(UTC),
        allow_synthetic=True,
    )
    serving = PostgresStore(os.environ[SERVING_KEY], statement_seconds=_QUERY_SECONDS)
    _state["index"] = _Prepared(serving, report.version)
    return {"calls": [_call(c) for c in report.calls]}


def retrieve(case_input: dict) -> dict:
    """The sources retrieval finds for the question as asked, best first,
    each document once (R-036; S-35, S-53), and its one embedding call."""
    prepared = _prepared()
    # The library's refusals leave the retriever unchanged (C005-14).
    retrieved = retriever.retriever(
        prepared.store, prepared.version, cutoff=CUTOFF, embed=_Refusals().embed
    )(case_input["question"])
    # A retrieval case's source is a document: the file at the pinned
    # commit, each once, best first (S-53).
    sources: list[str] = []
    for passage in retrieved.passages:
        document = passage.url.split("#", 1)[0]
        if document not in sources:
            sources.append(document)
    return {"sources": sources, "calls": [_call(c) for c in retrieved.calls]}


def answer(case_input: dict) -> dict:
    """The whole pipeline for one question, with no visitor (C005-6)."""
    prepared = _prepared()
    noted = _Refusals()
    seen: list[chunker.Passage] = []
    search = retriever.retriever(prepared.store, prepared.version, cutoff=CUTOFF, embed=noted.embed)

    queries: list[str] = []
    chosen: list[chunker.Passage] = []

    def retrieve_noting(query: str) -> pipeline.Retrieved:
        found = search(query)
        seen.extend(found.passages)
        queries.append(query)
        chosen[:] = found.passages
        return found

    turns = tuple(
        request.Turn(role=turn["role"], text=turn["text"])
        for turn in case_input.get("earlier_turns", [])
    )
    outcome = pipeline.handle(
        case_input["question"],
        turns,
        visitor_address=models.NOT_A_VISITOR,
        retrieve=retrieve_noting,
        suggestion=SUGGESTION,
        now=datetime.now(UTC),
        open_question=noted.question,
    )
    if noted.first is not None:
        raise noted.first

    result = outcome.result
    print(
        "\n".join(
            ["ask-boris answer case (S-60):"]
            + trace_lines(
                case_input["question"],
                turns,
                noted.replies,
                queries[-1] if queries else None,
                chosen,
                result,
                outcome.calls,
            )
        ),
        flush=True,
    )
    return {
        "outcome": result.kind,
        "text": result.text,
        "citations": [
            # In the eval set a source is a document (S-54); the judge is
            # shown the passage the answer relied on.
            {"source": citation.url.split("#", 1)[0], "text": _passage_text(citation, seen)}
            for citation in result.citations
        ],
        "calls": [_call(c) for c in outcome.calls],
    }


def short_link(url: str) -> str:
    """A link without its host, owner and commit, which say nothing here."""
    parts = url.split("/blob/", 1)
    if len(parts) != 2:
        return url
    repository = parts[0].rsplit("/", 1)[-1]
    return f"{repository}: {parts[1].split('/', 1)[-1]}"


def trace_lines(question, turns, replies, query, passages, result, calls) -> list[str]:
    """The steps of one answer case, as S-58's command and S-60 print them.
    Only public text: the case, passages of public sources, the models'
    output. The first reply is the scope call's, a second the answering
    call's."""

    def indented(text: str) -> list[str]:
        return ["  " + line for line in (text.splitlines() or [""])]

    lines = [f"question: {question}"]
    lines += [f"earlier turn ({turn.role}): {turn.text}" for turn in turns]
    lines.append("scope call, raw output:")
    lines += indented(replies[0]) if replies else ["  (no call)"]
    lines.append(f"retrieval query: {query if query is not None else '(none)'}")
    lines.append("passages chosen:")
    for number, passage in enumerate(passages, start=1):
        text = " ".join(passage.text.split())[:120]
        lines.append(f"  [{number}] {short_link(passage.url)} | {text}")
    lines.append("answering call, raw reply:")
    lines += indented(replies[-1]) if len(replies) > 1 else ["  (no call)"]
    lines.append(f"outcome: {result.kind}")
    lines.append(f"text: {result.text}")
    lines += [f"  cites: {short_link(citation.url)}" for citation in result.citations]
    units = sum(call.get("allowance_amount") or 0 for call in calls)
    lines.append(f"calls: {len(calls)}, units: {units:g}")
    return lines


def _call(record: dict) -> dict:
    return {name: record[name] for name in CALL_FIELDS}


def _prepared() -> _Prepared:
    if "index" not in _state:
        raise NotPrepared("no index: the eval set's preparation did not run")
    return _state["index"]


def _passage_text(citation, seen: list[chunker.Passage]) -> str:
    """The text of the retrieved passage a citation names. Parts of one cut
    unit share a link and a section, so each such part is given."""
    parts = []
    for passage in seen:
        same = (passage.url, passage.section, passage.title) == (
            citation.url,
            citation.section,
            citation.title,
        )
        if same and passage.text not in parts:
            parts.append(passage.text)
    return "\n\n".join(parts)


class _Refusals:
    """Notes the first refusal or fault of platform's library during a case,
    so that it can be raised again after the pipeline returns (C005-14)."""

    def __init__(self) -> None:
        self.first: models.ModelAccessError | None = None
        # Each text call's raw reply, in order, for the case's steps (S-60).
        self.replies: list[str] = []

    def note(self, error: models.ModelAccessError) -> None:
        if self.first is None:
            self.first = error

    def embed(self, texts):
        try:
            return models.embed(texts)
        except models.ModelAccessError as error:
            self.note(error)
            raise

    def question(self, address: str):
        return _NotedQuestion(self, address)


class _NotedQuestion:
    def __init__(self, refusals: _Refusals, address: str) -> None:
        self.refusals = refusals
        self.inner = models.question(address)
        self.asking = None

    def __enter__(self):
        try:
            self.asking = self.inner.__enter__()
        except models.ModelAccessError as error:
            self.refusals.note(error)
            raise
        return self

    def __exit__(self, *exc):
        return self.inner.__exit__(*exc)

    def generate(self, *args, **kwargs):
        try:
            reply = self.asking.generate(*args, **kwargs)
        except models.ModelAccessError as error:
            self.refusals.note(error)
            raise
        self.refusals.replies.append(reply.text or "")
        return reply

    def __getattr__(self, name):
        return getattr(self.asking, name)
