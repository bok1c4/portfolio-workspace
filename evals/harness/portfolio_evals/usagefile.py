"""The usage file (design task T-25; R-020, R-027, R-030).

A run on `main` writes what it has used so far into its output folder when
it starts and each time it learns what a call used. If the job is then cut
off, or fails before it can write a result, `publish` reads this file and
publishes a did-not-finish result with that usage, marked as a lower bound.

The file is the harness's own, between `run` and `publish`; it is not part
of C-010. Like the result file it is written by the process that also runs
the project's code, so `publish` does not trust it: anything that is not
exactly a usage file records nothing, and the published numbers are then
zero, which is a lower bound of any usage.
"""

from __future__ import annotations

import json
import math
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from portfolio_evals.allowance import Meter

FILE_NAME = "usage.json"
VERSION = 1
_REQUIRED = frozenset(
    {"usage_file_version", "workers_ai_units", "openrouter_requests", "estimated"}
)
_PREPARATION = "preparation_workers_ai_units"


@dataclass(frozen=True)
class Recorded:
    """What a run had used when it last wrote."""

    workers_ai_units: float
    openrouter_requests: int
    estimated: bool
    preparation_workers_ai_units: float | None = None


def write(folder: Path, meter: Meter, prepared: Meter | None) -> Path:
    """Write the usage so far into `folder`, in place of what was there."""
    document: dict[str, Any] = {
        "usage_file_version": VERSION,
        "workers_ai_units": float(meter.units),
        "openrouter_requests": int(meter.requests),
        "estimated": meter.estimated,
    }
    if prepared is not None:
        document[_PREPARATION] = float(prepared.units)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / FILE_NAME
    handle, name = tempfile.mkstemp(dir=folder, prefix=".usage-", suffix=".tmp")
    partial = Path(name)
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as file:
            json.dump(document, file, allow_nan=False)
            file.write("\n")
        os.replace(partial, path)
    finally:
        partial.unlink(missing_ok=True)
    return path


def _amount(value: Any) -> bool:
    return (
        isinstance(value, int | float)
        and not isinstance(value, bool)
        and math.isfinite(value)
        and value >= 0
    )


def _refuse_constant(_: str) -> None:
    raise ValueError("not a number of JSON")


def read_text(text: str | None) -> Recorded | None:
    """What `text` records, or None when it is not exactly a usage file."""
    if text is None:
        return None
    try:
        document = json.loads(text, parse_constant=_refuse_constant)
    except (ValueError, RecursionError):
        return None
    if not isinstance(document, dict) or not _REQUIRED <= set(document) <= _REQUIRED | {
        _PREPARATION
    }:
        return None
    units, requests = document["workers_ai_units"], document["openrouter_requests"]
    preparation = document.get(_PREPARATION)
    if (
        document["usage_file_version"] != VERSION
        or isinstance(document["usage_file_version"], bool)
        or not _amount(units)
        or not _amount(requests)
        or float(requests) != int(requests)
        or not isinstance(document["estimated"], bool)
        or (preparation is not None and not _amount(preparation))
    ):
        return None
    return Recorded(
        workers_ai_units=float(units),
        openrouter_requests=int(requests),
        estimated=document["estimated"],
        preparation_workers_ai_units=None if preparation is None else float(preparation),
    )


def read(path: Path) -> Recorded | None:
    """What the file at `path` records, or None: missing, unreadable or
    not a usage file."""
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None
    return read_text(text)
