"""The question log: its entry, its switch, and the owner's command.

Design task T-22 (docs/design.md, "A question": "The question log";
"Data"; "Deployment and operations": "Settings", "The owner's command for
the log", "The daily purge"; S-70, S-71, S-72). SPEC.md R-026, R-044 and
R-048; contract C-006, rules C006-12 and C006-15.

An entry holds what R-048 lists and nothing else: the hour asked (cut
down to the hour, UTC), the question as typed, the rewritten query (none
for a declined question), the result's kind and text, the cited links, the
number of earlier turns and the index version. Never an address, a hash
of one, an earlier turn's text, or anything that identifies the visitor.

The log is on only when `QUESTION_LOG` is exactly `on` and
`PLATFORM_ENVIRONMENT` is `production` (`is_on`). The service writes an
entry with the day's counts (ask_boris.service); every write, the release
and the daily purge remove entries whose hour is 12 days old or more, so
none outlives 14 days, even when one daily run is a day late or dropped
(S-73).

    python -m ask_boris.question_log list [--days N]
    python -m ask_boris.question_log delete --id ID
    python -m ask_boris.question_log delete --matching TEXT --day YYYY-MM-DD [--yes]
    python -m ask_boris.question_log purge

Run as the writer role, with its address in `DATABASE_WRITER_URL`, in
production only. `list` and `delete` print visitors' words, so they refuse
to run in CI, whose logs are public; they are for the owner's machine.
`purge` prints only the number removed, and is what platform's daily job
runs. Nothing prints an address or a key; an unexpected error is named by
its kind only.

Exit status: 0 done; 1 failed (the database, or an unexpected fault); 2
not started (a setting missing or wrong, or CI).
"""

import argparse
import os
import sys
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from typing import TextIO

ENVIRONMENT = "production"
SWITCH = "QUESTION_LOG"
WRITER_KEY = "DATABASE_WRITER_URL"
# S-72, S-73: every purge removes an entry whose hour is 12 days old or
# more. The hour is cut down, so a daily purge removes every entry at most
# 13 days after it was written, and one run a day late or dropped still
# keeps it under 14 (C-011, rule C011-23).
PURGE_AFTER = timedelta(days=12)
CI_VARIABLES = ("CI", "GITHUB_ACTIONS")
DONE, FAILED, NOT_STARTED = 0, 1, 2


@dataclass(frozen=True)
class Entry:
    """One question's entry in the log, exactly the fields of R-048."""

    asked_hour: datetime
    question: str
    rewritten: str | None
    result_kind: str
    result_text: str
    cited_links: tuple[str, ...]
    earlier_turns: int
    index_version: str


@dataclass(frozen=True)
class Logged:
    """An entry as the log holds it, with the id the database gave it."""

    id: str
    entry: Entry


def entry(
    *,
    at: datetime,
    question: str,
    rewritten: str | None,
    result_kind: str,
    result_text: str,
    cited_links: Iterable[str],
    earlier_turns: int,
    index_version: str,
) -> Entry:
    """The entry for a question asked at `at`, its hour cut down."""
    return Entry(
        asked_hour=at.astimezone(UTC).replace(minute=0, second=0, microsecond=0),
        question=question,
        rewritten=rewritten,
        result_kind=result_kind,
        result_text=result_text,
        cited_links=tuple(cited_links),
        earlier_turns=earlier_turns,
        index_version=index_version,
    )


def is_on(environ: Mapping[str, str]) -> bool:
    """Whether the service writes the log: exactly `on`, in production."""
    return environ.get(SWITCH) == "on" and environ.get("PLATFORM_ENVIRONMENT") == ENVIRONMENT


def expired(asked_hour: datetime, now: datetime) -> bool:
    """Whether a purge at `now` removes an entry of this hour (S-72)."""
    return asked_hour <= now - PURGE_AFTER


# --- the owner's command -----------------------------------------------------------


def main(
    argv: list[str] | None = None,
    *,
    environ: Mapping[str, str] = os.environ,
    open_store: Callable | None = None,
    now: Callable[[], datetime] = lambda: datetime.now(UTC),
    out: TextIO = sys.stdout,
    err: TextIO = sys.stderr,
) -> int:
    from ask_boris.store import PostgresStore, StoreUnreachable

    arguments = _parser().parse_args(argv)

    def say(line: str) -> None:
        print(line, file=out, flush=True)

    def not_started(reason: str) -> int:
        print(f"question_log: not started: {reason}", file=err, flush=True)
        return NOT_STARTED

    if environ.get("PLATFORM_ENVIRONMENT") != ENVIRONMENT:
        return not_started(f"PLATFORM_ENVIRONMENT is not {ENVIRONMENT}")
    if arguments.command != "purge" and any(environ.get(name) for name in CI_VARIABLES):
        return not_started(
            f"{arguments.command} prints visitors' words and does not run in CI, "
            "whose logs are public"
        )
    address = environ.get(WRITER_KEY)
    if not address:
        return not_started(f"not set: {WRITER_KEY}")
    if (
        arguments.command == "delete"
        and not arguments.id
        and not (arguments.matching and arguments.day)
    ):
        return not_started("delete needs --id, or --matching with --day")

    try:
        store = (open_store or PostgresStore)(address)
        with store.opened() as opened:
            if arguments.command == "purge":
                say(f"question_log purge: {opened.purge_question_log()} removed")
            elif arguments.command == "list":
                since = now() - timedelta(days=arguments.days)
                for logged in opened.logged_questions(since=since):
                    say(_shown(logged))
            elif arguments.id:
                say(f"deleted: {opened.delete_logged_questions([arguments.id])}")
            else:
                found = _matching(opened, arguments.matching, arguments.day)
                for logged in found:
                    say(_shown(logged))
                if arguments.yes:
                    say(f"deleted: {opened.delete_logged_questions([f.id for f in found])}")
                else:
                    say(f"would delete: {len(found)} (run again with --yes to delete)")
    except StoreUnreachable as failure:
        print(f"question_log: failed: {failure}", file=err, flush=True)
        return FAILED
    except Exception as failure:  # noqa: BLE001 - its text may hold an address
        print(f"question_log: failed: {type(failure).__name__}", file=err, flush=True)
        return FAILED
    return DONE


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m ask_boris.question_log")
    commands = parser.add_subparsers(dest="command", required=True)
    listing = commands.add_parser("list", help="print the last days' entries, newest first")
    listing.add_argument("--days", type=int, default=7)
    deleting = commands.add_parser("delete", help="delete entries a visitor asked to delete")
    deleting.add_argument("--id")
    deleting.add_argument("--matching", help="text the entry holds")
    deleting.add_argument("--day", type=date.fromisoformat, help="YYYY-MM-DD, the day asked")
    deleting.add_argument("--yes", action="store_true", help="delete what --matching shows")
    commands.add_parser("purge", help="remove entries 12 days old or more; print the count")
    return parser


def _matching(store, text: str, day: date) -> list[Logged]:
    start = datetime.combine(day, time(0), tzinfo=UTC)
    end = start + timedelta(days=1)
    wanted = text.casefold()
    return [
        logged
        for logged in store.logged_questions(since=start)
        if logged.entry.asked_hour < end
        and any(
            wanted in (field or "").casefold()
            for field in (logged.entry.question, logged.entry.rewritten, logged.entry.result_text)
        )
    ]


def _shown(logged: Logged) -> str:
    e = logged.entry
    lines = [
        f"{e.asked_hour.astimezone(UTC):%Y-%m-%d %H:00} UTC  {e.result_kind}  id={logged.id}",
        f"  question: {e.question}",
        f"  rewritten: {e.rewritten if e.rewritten is not None else '-'}",
        f"  answer: {e.result_text}",
        f"  links: {', '.join(e.cited_links) or '-'}",
        f"  earlier turns: {e.earlier_turns}; index version: {e.index_version}",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    sys.exit(main())
