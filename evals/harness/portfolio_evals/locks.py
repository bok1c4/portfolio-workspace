"""Comparing a project's `requirements.lock` with the harness's (contract
C-005, rule C005-10).

A project may repeat a package the harness's file pins, at the same version
and with hashes the harness's file lists, and nothing else. A package only
the project's file lists is the project's own: the installer checks it
against the project's own hashes, and this comparison says nothing about it.

Without this, the installer checks only the hashes of the file named first
for a package in both, and ignores the other entry without a word.

Run before anything is installed, with any Python 3.11 or newer:

    python -m portfolio_evals.locks <harness lock> <project lock>

Standard library only: no environment exists yet when it runs.
"""

from __future__ import annotations

import re
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path


class LockRefused(ValueError):
    """A lock file is not in the pinned form, or two lock files disagree."""


@dataclass(frozen=True)
class Pin:
    name: str
    version: str
    hashes: frozenset[str]


_PIN = re.compile(r"^([A-Za-z0-9][A-Za-z0-9._-]*)==([A-Za-z0-9][A-Za-z0-9._+!-]*)$")
_HASH = re.compile(r"^--hash=sha256:([0-9a-f]{64})$")


def _normal(name: str) -> str:
    # How the package index compares names.
    return re.sub(r"[-_.]+", "-", name).lower()


def parse(text: str) -> dict[str, Pin]:
    """The pins of a lock file: each an exact version with sha256 hashes."""
    # Join continued lines, drop comments and blank lines.
    logical, current, continuing = [], "", False
    for raw in text.splitlines():
        line = raw.strip()
        if not continuing and (not line or line.startswith("#")):
            continue
        if line.endswith("\\"):
            current += line[:-1].strip() + " "
            continuing = True
            continue
        joined = (current + line).strip()
        if not joined:
            raise LockRefused("a continued line has nothing on it")
        logical.append(joined)
        current, continuing = "", False
    if continuing:
        raise LockRefused("the file ends in a continued line")

    pins: dict[str, Pin] = {}
    for number, line in enumerate(logical, start=1):
        parts = line.split()
        found = _PIN.match(parts[0])
        if not found:
            # The line is not repeated: it may hold an address with a token.
            raise LockRefused(f"entry {number} is not a pin of the form name==version")
        name = _normal(found.group(1))
        hashes = []
        for part in parts[1:]:
            hash_found = _HASH.match(part)
            if not hash_found:
                raise LockRefused(f"{name}: only --hash=sha256:... may follow a pin")
            hashes.append(hash_found.group(1))
        if not hashes:
            raise LockRefused(f"{name}: a pin needs at least one hash")
        if name in pins:
            raise LockRefused(f"{name}: listed twice in one file")
        pins[name] = Pin(name=name, version=found.group(2), hashes=frozenset(hashes))
    return pins


def compare(harness: Mapping[str, Pin], project: Mapping[str, Pin]) -> None:
    """Raise `LockRefused`, naming every package the two files disagree on."""
    problems = []
    for name in sorted(set(harness) & set(project)):
        ours, theirs = harness[name], project[name]
        if theirs.version != ours.version:
            problems.append(
                f"{name} is pinned at {ours.version} by the harness and at "
                f"{theirs.version} by the project"
            )
        elif not theirs.hashes <= ours.hashes:
            extra = len(theirs.hashes - ours.hashes)
            problems.append(
                f"{name} is pinned by the harness, and the project lists {extra} "
                f"hash(es) for it that the harness's file does not"
            )
    if problems:
        raise LockRefused("; ".join(problems))


def main(argv: Sequence[str]) -> int:
    if len(argv) != 2:
        print("locks: two files are needed: the harness's lock, the project's", file=sys.stderr)
        return 4
    try:
        harness = parse(Path(argv[0]).read_text())
        project = parse(Path(argv[1]).read_text())
        compare(harness, project)
    except OSError as error:
        print(f"locks: a lock file cannot be read ({type(error).__name__})", file=sys.stderr)
        return 4
    except LockRefused as refused:
        print(f"locks: refused: {refused}", file=sys.stderr)
        return 3
    except Exception as error:  # noqa: BLE001 - never a traceback, never a pass
        # R-042: an error is reported by its kind, never by its text.
        print(f"locks: the comparison failed ({type(error).__name__})", file=sys.stderr)
        return 4
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
