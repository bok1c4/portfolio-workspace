"""Publishing a result (design tasks T-18 and T-24; R-033 to R-037, R-049;
contract C-010, C010-2 to C010-7).

`publish` adds one result file to the results place and rebuilds the
project's list of results from the files that are there. It never writes
over a result and never removes one (R-034). It holds no token and pushes
nothing: the command ends in one commit in the checkout it was given, and
a later step of the job, which runs git alone, pushes it.

The job's result file is not trusted (R-049). It was written by the process
that also ran the project's code, so who the run is comes from the
workflow, as an `Identity`, never from the file. A file that says anything
else is not published; a did-not-finish result with the reason
`result_refused` is published in its place, under the workflow's values.

A file that is not a result of C-010 at all is refused in the same way: it
does not match its job either (owner, OQ-067).

A job that left no file gets a did-not-finish result with the reason
`no_result`, with the usage the run last recorded (T-25; R-027, R-030):
always when its command failed or was cut off, and for a project's eval
job also when its command ended with status zero (S-20).
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from portfolio_evals import result, schema, usagefile
from portfolio_evals.result import Identity

INDEX = "index.json"
RUNS = "runs"
# The project whose job measures judges; every other project's job runs
# its eval set (R-049, C010-3).
JUDGE_PROJECT = "evals"
KINDS = ("eval", "judge_agreement")
_PROJECT = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")
# What a result says of itself that the workflow says too (R-049).
_HELD = ("project", "kind", "commit", "ran_at", "id")
NOT_A_RESULT = "format"


class PublishFailed(Exception):
    """The result was not published. The message says so and repeats
    nothing a file held (R-042)."""


@dataclass(frozen=True)
class Published:
    """What was placed. `refused` names what the job's file said otherwise
    than the workflow; it is empty when the job's own file was published."""

    path: Path
    refused: tuple[str, ...]
    # True when the job left no file and a `no_result` result was placed.
    no_result: bool = False


def kind_for(project: str) -> str:
    """The one kind of result a project's job may publish (R-049)."""
    return "judge_agreement" if project == JUDGE_PROJECT else "eval"


def _says(identity: Identity) -> dict[str, str]:
    return {
        "project": identity.project,
        "kind": identity.kind,
        "commit": identity.commit,
        "ran_at": f"{identity.ran_at:%Y-%m-%dT%H:%M:%SZ}",
        "id": result.run_id(identity),
    }


def _result_in(content: bytes) -> dict[str, Any] | None:
    """The result `content` holds, or None when it holds none of C-010."""
    try:
        document = json.loads(content.decode("utf-8"))
    except (UnicodeError, ValueError, RecursionError):
        return None
    if not isinstance(document, dict) or document.get("document") != "result":
        return None
    if schema.faults(document):
        return None
    return document


def _write_new(path: Path, content: bytes) -> None:
    """Write a file that must not exist yet: whole or not at all."""
    handle, name = tempfile.mkstemp(dir=path.parent, prefix=".new-", suffix=".tmp")
    partial = Path(name)
    try:
        with os.fdopen(handle, "wb") as file:
            file.write(content)
            file.flush()
            os.fsync(file.fileno())
        os.link(partial, path)  # fails when the name exists (R-034)
    finally:
        partial.unlink(missing_ok=True)


def _write_over(path: Path, content: bytes) -> None:
    handle, name = tempfile.mkstemp(dir=path.parent, prefix=".new-", suffix=".tmp")
    partial = Path(name)
    try:
        with os.fdopen(handle, "wb") as file:
            file.write(content)
            file.flush()
            os.fsync(file.fileno())
        os.replace(partial, path)
    finally:
        partial.unlink(missing_ok=True)


def _text(document: dict[str, Any]) -> bytes:
    return (json.dumps(document, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()


def build_index(root: Path, project: str) -> dict[str, Any]:
    """The project's list of results, from the files that are there
    (C010-6). A file that is not one of this project's results stops it:
    the list never leaves a file out in silence."""
    entries = []
    for path in sorted((root / project / RUNS).glob("*.json")):
        document = _result_in(path.read_bytes())
        if (
            document is None
            or document["id"] != path.stem
            or document["project"] != project
        ):
            raise PublishFailed(
                f"{project}/{RUNS}/{path.name} is not a result of this project; "
                "the list was not rebuilt and the result is not published"
            )
        entry = {
            "id": document["id"],
            "file": f"{RUNS}/{path.name}",
            "kind": document["kind"],
            "ran_at": document["ran_at"],
            "commit": document["commit"],
            "verdict": document["verdict"],
        }
        if document["verdict"] == "did_not_finish":
            entry["reason"] = document["reason"]
        elif document["kind"] == "eval":
            # C010-6: a finished run of an eval set carries its counts, so a
            # history can be shown from the list alone. Never a run that
            # did not finish (C010-16).
            entry["cases"] = len(document["cases"])
            entry["passed"] = sum(1 for case in document["cases"] if case["passed"])
        entries.append(entry)
    # Ids of one project sort by time (C010-7): newest first.
    entries.sort(key=lambda entry: entry["id"], reverse=True)
    passed = [e["id"] for e in entries if e["kind"] == "eval" and e["verdict"] == "passed"]
    index = {
        "format_version": result.FORMAT_VERSION,
        "document": "index",
        "project": project,
        "last_passed": passed[0] if passed else None,
        "runs": entries,
    }
    if schema.faults(index):
        raise PublishFailed("the list of results does not meet C-010; not published")
    return index


def publish(
    file: Path, *, root: Path, identity: Identity, command_failed: bool = False
) -> Published | None:
    """Place the job's result under `root` and rebuild its project's list.

    `identity` is what the workflow says the run is. `command_failed` says
    that the job's command ended with a non-zero status or was cut off:
    when it then left no file, a `no_result` result is placed, with the
    usage the run last recorded beside where its file would be (R-027,
    R-030). A project's eval job that left no file gets that result
    whatever its command's status, since a run of an eval set always
    leaves a result (S-20). A measurement whose command ended with zero
    and left no file had nothing to measure (R-015): nothing is placed and
    None is returned.

    Raises `PublishFailed` when something should have been published and
    was not.
    """
    if not _PROJECT.match(identity.project):
        raise PublishFailed("the project's name is not a folder name; not published")
    if identity.kind != kind_for(identity.project):
        raise PublishFailed(
            f"the job of the project {identity.project} publishes only the kind "
            f"{kind_for(identity.project)}; not published"
        )
    says = _says(identity)
    no_result = False
    try:
        content: bytes | None = file.read_bytes()
    except FileNotFoundError:
        content = None
    except OSError:
        raise PublishFailed("the job's result file cannot be read; not published") from None
    if content is None:
        if not command_failed and identity.kind == "judge_agreement":
            return None
        recorded = usagefile.read(file.parent / usagefile.FILE_NAME)
        made = (
            result.no_result(identity)
            if recorded is None
            else result.no_result(
                identity,
                units=recorded.workers_ai_units,
                requests=recorded.openrouter_requests,
                estimated=recorded.estimated,
                preparation_units=recorded.preparation_workers_ai_units,
            )
        )
        content, no_result = _text(made), True
        document = made
    else:
        document = _result_in(content)
    if document is None:
        # Not a result of C-010 at all, which is also what a file is that
        # names a kind its project may not publish: the schema holds a
        # project to its kind.
        refused: tuple[str, ...] = (NOT_A_RESULT,)
    else:
        refused = tuple(field for field in _HELD if document[field] != says[field])
    if refused:
        content = _text(result.refused(identity))

    folder = root / identity.project / RUNS
    path = folder / f"{says['id']}.json"
    try:
        folder.mkdir(parents=True, exist_ok=True)
        _write_new(path, content)
    except FileExistsError:
        raise PublishFailed(
            f"a result {says['id']} is already published and is never written over; "
            "not published"
        ) from None
    except OSError as error:
        raise PublishFailed(
            f"the results place refused the write ({type(error).__name__}); not published"
        ) from None
    try:
        _write_over(root / identity.project / INDEX, _text(build_index(root, identity.project)))
    except OSError as error:
        raise PublishFailed(
            f"the list of results could not be written ({type(error).__name__}); not published"
        ) from None
    return Published(path, refused, no_result)


def _git(root: Path, *args: str) -> str:
    done = subprocess.run(  # noqa: S603 - git, with arguments the harness made
        ["git", "-C", str(root), *args],  # noqa: S607
        capture_output=True, text=True, check=True,
    )
    return done.stdout


def check_checkout(root: Path) -> None:
    """`root` must be the top of a git checkout, so that the one commit
    made here holds the results place and nothing else."""
    try:
        top = Path(_git(root, "rev-parse", "--show-toplevel").strip())
        same = top.resolve() == root.resolve()
    except (OSError, subprocess.CalledProcessError):
        same = False
    if not same:
        raise PublishFailed("the results place is not the top of a git checkout; not published")


def commit(root: Path, identity: Identity) -> None:
    """One commit of the project's new result and its list. No push."""
    try:
        _git(root, "add", "--", identity.project)
        _git(root, "commit", "-q", "-m",
             f"eval({identity.project}): result {result.run_id(identity)}",
             "--", identity.project)
    except (OSError, subprocess.CalledProcessError) as error:
        raise PublishFailed(
            f"the result was placed but could not be committed ({type(error).__name__}); "
            "not published"
        ) from None
