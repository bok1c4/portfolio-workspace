"""The passages the build puts in the image.

Design task T-14, its later part (docs/design.md, "Deployment and
operations": "Image", and "Data": "In the image"). SPEC.md R-017 and
R-018.

    python -m ask_boris.image [--pin-file sources/sources.yaml] [--out build/passages.json]

Run from this folder, as the build does. It reads the pinned sources as
production does, so no synthetic source, cuts them into passages, and
writes them, with their hashes, to `build/passages.json`. The service's
start-up checks read that file (T-12), and nothing is contacted at
start. No key is read; GitHub is read as the source reader reads it. No
embedding is written: the index's embeddings live in the database.

The Dockerfile (`Dockerfile`, S-67) runs this after checking the recorded
version, with the repository's root as build context.
"""

import argparse
import dataclasses
import json
import sys
from collections.abc import Iterable
from pathlib import Path

from ask_boris import chunker, sources
from ask_boris.chunker import Passage

# Relative to the project's folder, the build's and the service's working folder.
PASSAGES = Path("build") / "passages.json"
PIN_FILE = Path("sources") / "sources.yaml"


def write(passages: Iterable[Passage], path: Path) -> None:
    """Write the passages, every field of each, in order."""
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = [dataclasses.asdict(passage) for passage in passages]
    path.write_text(json.dumps(rows, ensure_ascii=False) + "\n", encoding="utf-8")


def read(path: Path) -> list[Passage]:
    """The passages as they were written. `OSError` or `ValueError` when
    the file cannot be read or is not that form."""
    rows = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(rows, list):
        raise ValueError("the image's passages are not a list")
    try:
        return [Passage(**{**row, "trail": tuple(row["trail"])}) for row in rows]
    except (TypeError, KeyError):
        raise ValueError("the image's passages are not in the form written") from None


def main(argv: list[str] | None = None, *, github: sources.GitHub | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m ask_boris.image",
        description="Write the pinned passages the image holds (docs/design.md, T-14).",
    )
    parser.add_argument("--pin-file", type=Path, default=PIN_FILE)
    parser.add_argument("--out", type=Path, default=PASSAGES)
    args = parser.parse_args(argv)
    try:
        pins = sources.load(args.pin_file.read_text(encoding="utf-8"))
        read_sources = sources.read(
            pins, github if github is not None else sources.PublicGitHub(), development=False
        )
    except (
        OSError,
        sources.PinFileInvalid,
        sources.SourcesInvalid,
        sources.SourceUnreadable,
    ) as failure:
        print(f"image: {failure}", file=sys.stderr)
        return 1
    passages = [passage for source in read_sources for passage in chunker.chunk(source)]
    write(passages, args.out)
    print(f"image: {len(passages)} passages written to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
