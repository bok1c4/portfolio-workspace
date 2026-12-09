"""The release command: the production index update.

Design task T-21 (docs/design.md, "Updating the index": "The release
command"; S-68; ADR-0004). SPEC.md R-017, R-018, R-019, R-024, R-041 and
R-047.

    sh scripts/release.sh          (platform.yaml, `release`)
    python -m ask_boris.release    (what the script runs)

Platform's release job runs it from this folder, in production, after
this version's eval run passed and before it serves (platform R-083,
ADR-0010). It never runs in the serving process, which never holds the
writer's key.

In this order, stopping at the first failure:

1. Settings: `PLATFORM_ENVIRONMENT`, which must be `production`, and
   `DATABASE_WRITER_URL`, the writer role's key (C011-8). Nothing else of
   its own; never `DATABASE_URL`, the serving role's. Model calls go
   through platform's library, which reads its own settings.
2. Sources: the pin file and the pinned sources from GitHub, without a
   key, as production reads them: no synthetic source (R-017).
3. Version: the computed index version against `sources/index-version`;
   a difference stops it before any call or connection (R-018).
4. Maximum: platform's rate at the same commit, and R-019's rule.
5. Migration, as the writer role: it may run again and only adds.
6. Update: the index updater, which embeds only what is missing,
   completes the version and removes old versions (R-019, R-047).
7. Question log: the purge, as the writer role, so a deploy removes
   entries 12 days old or more even when no question came (R-048; S-71,
   S-72, S-73). It reads no entry. A failed purge is reported, by its
   kind only, and does not fail the release: the version is complete, and
   the daily purge and each entry's own purge keep the 14 days (S-74).
8. Report: one line per step. Never a setting's value, an address or a
   passage's text.

Exit status: 0 when the version is complete, nothing to do included; 1
when the update failed; 2 when it did not start.
"""

import os
import sys
from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import TextIO

from portfolio_platform import models

from ask_boris import chunker, sources, updater, version_file
from ask_boris.store import PostgresStore, StoreUnreachable

ENVIRONMENT = "production"
WRITER_KEY = "DATABASE_WRITER_URL"
PIN_FILE = Path("sources") / "sources.yaml"
VERSION_FILE = Path("sources") / "index-version"
PLATFORM_CONFIG = Path("platform") / "config" / "models.yaml"

DONE, FAILED, NOT_STARTED = 0, 1, 2


def main(
    *,
    root: Path = Path("."),
    environ: Mapping[str, str] = os.environ,
    github: sources.GitHub | None = None,
    open_store: Callable[[str], PostgresStore] = PostgresStore,
    embed: Callable = models.embed,
    now: Callable[[], datetime] = lambda: datetime.now(UTC),
    out: TextIO = sys.stdout,
    err: TextIO = sys.stderr,
) -> int:
    """Bring the production index to this commit's recorded version."""

    def say(line: str) -> None:
        print(f"release: {line}", file=out, flush=True)

    def not_started(reason: str) -> int:
        print(f"release: not started: {reason}", file=err, flush=True)
        return NOT_STARTED

    def failed(reason: str) -> int:
        print(f"release: failed: {reason}", file=err, flush=True)
        return FAILED

    # 1. Settings.
    if environ.get("PLATFORM_ENVIRONMENT") != ENVIRONMENT:
        return not_started(f"PLATFORM_ENVIRONMENT is not {ENVIRONMENT}")
    address = environ.get(WRITER_KEY)
    if not address:
        return not_started(f"not set: {WRITER_KEY}")

    # 2. Sources, 3. version, 4. maximum: no key, no connection, no call.
    root = Path(root).resolve()
    try:
        pins = sources.load((root / PIN_FILE).read_text(encoding="utf-8"))
        read = sources.read(
            pins, github if github is not None else sources.PublicGitHub(), development=False
        )
        passages = [passage for source in read for passage in chunker.chunk(source)]
        recorded = (root / VERSION_FILE).read_text(encoding="utf-8").strip()
        rate = version_file.embedding_rate(
            (root.parent / PLATFORM_CONFIG).read_text(encoding="utf-8")
        )
        estimate = chunker.estimate_units(passages, units_per_million_tokens=rate)
        maximum = chunker.update_maximum(estimate)
    except (
        OSError,
        sources.PinFileInvalid,
        sources.SourcesInvalid,
        sources.SourceUnreadable,
        version_file.ConfigurationInvalid,
        chunker.MaximumAboveCeiling,
    ) as failure:
        return not_started(str(failure))

    version = chunker.index_version(passages, models.EMBEDDING_MODEL)
    if version != recorded:
        return not_started(
            f"the pinned sources give the index version {version}, and {VERSION_FILE} "
            f"records {recorded}"
        )
    say(f"index version: {version}")
    say(f"passages: {len(passages)}")
    say(f"maximum: {maximum} units (estimate {estimate:.1f}, by the rule of R-019)")

    # 5. Migration, 6. update: the writer's store, the only connection.
    try:
        store = open_store(address)
        store.migrate()
        say("migration: done")
        report = updater.update_index(
            store,
            passages,
            maximum_units=maximum,
            units_per_million_tokens=rate,
            now=now(),
            allow_synthetic=False,
            embed=embed,
        )
    except updater.MaximumReached as failure:
        return failed(f"maximum of R-019 reached: {failure}")
    except (updater.UpdateInProgress, StoreUnreachable) as failure:
        return failed(str(failure))
    except models.ModelAccessError as failure:
        # The library's message holds no request text, address or key (C-009).
        return failed(f"{type(failure).__name__}: {failure}")
    except Exception as failure:  # noqa: BLE001 - its text may hold an address
        return failed(f"{type(failure).__name__}")

    # 7. The question log's purge: a count, never an entry. A failure is
    # reported and does not hold the complete version back (S-74).
    try:
        with store.opened() as opened:
            purged = f"question log entries purged: {opened.purge_question_log()}"
    except Exception as failure:  # noqa: BLE001 - its text may hold an address
        purged = f"question log purge failed: {type(failure).__name__}"

    # 8. Report.
    if not report.calls:
        say(f"index version {version}: already complete; nothing embedded")
    else:
        say(f"texts embedded: {report.embedded}")
        say(f"units used: {report.units_used:.1f}")
    say(f"versions removed: {len(report.removed)}")
    say(purged)
    say(f"index version {version}: complete")
    return DONE


if __name__ == "__main__":
    sys.exit(main())
