"""One answer case of the eval set, run against the development database
and real models, with what each step saw printed (OPEN_QUESTIONS.md,
OQ-076; docs/design.md, "An eval run", S-58).

    python -m ask_boris.case_look e2-07

Run from this folder, in the environment the eval harness installs
(`evals/bin/install.sh ask-boris`). It runs the case as the eval's `answer`
entry point does, with no visitor, through the same pipeline, retriever
and cut-off, and prints:

- the scope call's raw output (the rewrite, or a decline);
- the query retrieval used (S-57);
- the passages chosen, in order, each as its link and its first 120
  characters;
- the answering call's raw reply;
- the result, its citations, and the units the calls used.

It reads the development database as the serving role (`DATABASE_URL`)
and writes nothing to it: the day a version was used, which a question's
retrieval would record (S-31), is not recorded. It refuses unless
`PLATFORM_ENVIRONMENT` is `development`. It prints no key, no connection
string and no address; an error is printed as its kind only.

The index version searched is the recorded one, `sources/index-version`,
which an eval run's preparation has completed in the development database.
"""

import argparse
import os
import sys
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

import yaml
from portfolio_platform import models

from ask_boris import evals, pipeline, request, retriever
from ask_boris.store import PostgresStore

# Relative to the working folder, `ask-boris/`: the harness's environment
# holds a copy of this package, away from its folder (as in OQ-070 (a)).
EVAL_SET = Path("evals") / "eval-set.yaml"
VERSION_FILE = Path("sources") / "index-version"
# Platform's library (C-009, rule C009-2) and the serving role's key
# (C-011, rule C011-8). Never the writer's.
NEEDED = (
    "PLATFORM_ENVIRONMENT",
    "PLATFORM_GATEWAY_URL",
    "CLOUDFLARE_GATEWAY_TOKEN",
    "PLATFORM_COUNT_STORE_URL",
    "COUNT_STORE_SECRET",
    "DATABASE_URL",
)
_QUERY_SECONDS = 5.0


class _NoDayRecorded:
    """A store that answers every question but records no day (S-31)."""

    def __init__(self, inner):
        self._inner = inner

    @contextmanager
    def opened(self):
        with self._inner.opened() as index:
            yield _NoDayRecorded(index)

    def record_use(self, version, day) -> None:
        return None

    def __getattr__(self, name):
        return getattr(self._inner, name)


class _Recorded:
    """Opens a question as platform's library does, and keeps each reply."""

    def __init__(self):
        self.replies: list[str] = []

    def question(self, address):
        recorded = self
        inner = models.question(address)

        class Asking:
            def __enter__(self):
                self.asking = inner.__enter__()
                return self

            def __exit__(self, *exc):
                return inner.__exit__(*exc)

            def generate(self, *args, **kwargs):
                reply = self.asking.generate(*args, **kwargs)
                recorded.replies.append(reply.text or "")
                return reply

            def __getattr__(self, name):
                return getattr(self.asking, name)

        return Asking()


def _short(url: str) -> str:
    """A link without its host, owner and commit, which say nothing here."""
    parts = url.split("/blob/", 1)
    if len(parts) != 2:
        return url
    repository = parts[0].rsplit("/", 1)[-1]
    return f"{repository}: {parts[1].split('/', 1)[-1]}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m ask_boris.case_look",
        description="Run one answer case against the development database and print each step.",
    )
    parser.add_argument("case", nargs="?", default="e2-07")
    parser.add_argument("--eval-set", type=Path, default=EVAL_SET)
    parser.add_argument("--index-version", type=Path, default=VERSION_FILE)
    args = parser.parse_args(argv)

    missing = [name for name in NEEDED if not os.environ.get(name)]
    if missing:
        print("case look: not set: " + ", ".join(missing), file=sys.stderr)
        return 2
    if os.environ["PLATFORM_ENVIRONMENT"] != "development":
        print("case look: runs in development only (PLATFORM_ENVIRONMENT)", file=sys.stderr)
        return 2

    cases = {c["id"]: c for c in yaml.safe_load(args.eval_set.read_text(encoding="utf-8"))["cases"]}
    case = cases.get(args.case)
    if case is None or case.get("entry_point") != "answer":
        print(f"case look: {args.case} is not an answer case of the eval set", file=sys.stderr)
        return 2
    version = args.index_version.read_text(encoding="utf-8").strip()

    store = _NoDayRecorded(
        PostgresStore(os.environ["DATABASE_URL"], statement_seconds=_QUERY_SECONDS)
    )
    search = retriever.retriever(store, version, cutoff=evals.CUTOFF)
    seen: dict = {"query": None, "passages": ()}

    def retrieve(query):
        seen["query"] = query
        found = search(query)
        seen["passages"] = found.passages
        return found

    recorded = _Recorded()
    turns = tuple(
        request.Turn(role=turn["role"], text=turn["text"])
        for turn in case["input"].get("earlier_turns", [])
    )
    try:
        outcome = pipeline.handle(
            case["input"]["question"],
            turns,
            visitor_address=models.NOT_A_VISITOR,
            retrieve=retrieve,
            suggestion=evals.SUGGESTION,
            now=datetime.now(UTC),
            open_question=recorded.question,
        )
    except Exception as failure:  # noqa: BLE001 - its text may hold an address
        print(f"case look: stopped: {type(failure).__name__}", file=sys.stderr)
        return 1

    result = outcome.result
    print(f"case: {args.case}")
    print(f"question: {case['input']['question']}")
    for turn in turns:
        print(f"earlier turn ({turn.role}): {turn.text}")
    print("scope call, raw output:")
    print("  " + (recorded.replies[0] if recorded.replies else "(no call)"))
    print(f"retrieval query: {seen['query'] if seen['query'] is not None else '(none)'}")
    print("passages chosen:")
    for number, passage in enumerate(seen["passages"], start=1):
        text = " ".join(passage.text.split())[:120]
        print(f"  [{number}] {_short(passage.url)} | {text}")
    print("answering call, raw reply:")
    print("  " + (recorded.replies[-1] if len(recorded.replies) > 1 else "(no call)"))
    print(f"outcome: {result.kind}")
    print(f"text: {result.text}")
    for citation in result.citations:
        print(f"  cites: {_short(citation.url)}")
    units = sum(call.get("allowance_amount") or 0 for call in outcome.calls)
    print(f"calls: {len(outcome.calls)}, units: {units:g}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
