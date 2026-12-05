"""Reading an eval set from its file (R-002, R-003; contract C-005).

The file is YAML, in the project's folder. It is read as plain data only:
no object is ever built from it, and a key written twice in one mapping is
refused, since YAML would silently keep the last. The project's folder is
the nearest folder above the file that holds a `platform.yaml` (C-001); the
eval set's `project` must be that folder's name and the `project` its
description names (C005-2).

The eval set is then held to the project's `SPEC.md` in that folder: every
requirement a case names must be in it, and the thresholds must be exactly
the spec's (R-004, R-048).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from portfolio_evals import evalset, specreader
from portfolio_evals.evalset import EvalSet, EvalSetRefused

DESCRIPTION = "platform.yaml"
SPEC = "SPEC.md"


@dataclass(frozen=True)
class Loaded:
    """An eval set that met every rule, and what the result needs with it."""

    eval_set: EvalSet
    # Requirements of the project's spec that no case names (R-028).
    requirements_without_case: tuple[str, ...]


class _TwiceError(yaml.YAMLError):
    def __init__(self, key: str):
        self.key = key


class _Loader(yaml.SafeLoader):
    """Plain data only, and no key twice in one mapping."""

    def construct_mapping(self, node, deep=False):  # noqa: ANN001 - PyYAML's signature
        seen = set()
        for key_node, _ in node.value:
            key = self.construct_object(key_node, deep=True)
            if isinstance(key, str | int | float | bool) or key is None:
                if key in seen:
                    raise _TwiceError(str(key))
                seen.add(key)
        return super().construct_mapping(node, deep=deep)


def _read(path: Path, what: str) -> Any:
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        raise EvalSetRefused([f"{what} cannot be read"]) from None
    try:
        return yaml.load(text, Loader=_Loader)  # noqa: S506 - a SafeLoader subclass
    except _TwiceError as twice:
        key = twice.key if evalset._NAME.match(twice.key) else "a key"
        raise EvalSetRefused([f"{what}: {key} is written twice in one mapping"]) from None
    except yaml.YAMLError:
        # The parser's message quotes the file; it is not repeated (R-042).
        raise EvalSetRefused([f"{what} is not valid YAML holding plain data"]) from None


def project_folder(path: Path) -> Path | None:
    """The nearest folder above `path` that holds a project description."""
    for folder in path.resolve().parents:
        if (folder / DESCRIPTION).is_file():
            return folder
    return None


def load(path: Path) -> Loaded:
    """The eval set in `path`, checked against C-005 and against the
    project's spec, or `EvalSetRefused`."""
    path = Path(path)
    data = _read(path, "the eval set file")
    result = evalset.check(data)
    folder = project_folder(path)
    if folder is None:
        raise EvalSetRefused([f"the eval set is in no project: no {DESCRIPTION} above it"])
    faults = []
    if result.project != folder.name:
        faults.append("the eval set: project is not the name of the folder it is in")
    description = _read(folder / DESCRIPTION, DESCRIPTION)
    named = description.get("project") if isinstance(description, dict) else None
    if named != result.project:
        faults.append(f"the eval set: project is not the one {DESCRIPTION} names")
    if faults:
        raise EvalSetRefused(faults)
    try:
        spec_text = (folder / SPEC).read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        raise EvalSetRefused([f"the project's {SPEC} cannot be read"]) from None
    try:
        spec = specreader.read(spec_text)
    except specreader.SpecRefused as refused:
        raise EvalSetRefused([f"the project's {SPEC}: {refused}"]) from None
    without_case = specreader.compare(result, spec)
    return Loaded(eval_set=result, requirements_without_case=without_case)
