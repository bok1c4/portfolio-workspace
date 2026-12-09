"""Reading an eval set from its file (R-002, R-003; contract C-005).

The file is YAML, in the project's folder. It is read as plain data only:
no object is ever built from it, and a key written twice in one mapping is
refused, since YAML would silently keep the last. The project's folder is
the nearest folder above the file that holds a `platform.yaml`, or that
holds a `SPEC.md` and, in a folder directly inside it, at least one
`platform.yaml` (C-001; C005-1 since S-27). The eval set's `project` must
be that folder's name and the `project` every one of those descriptions
names (C005-2). An eval set inside a part is refused: it belongs beside
the project's `SPEC.md` (C005-10).

The eval set is then held to the project's `SPEC.md` in that folder: every
requirement a case names must be in it, and the thresholds must be exactly
the spec's (R-004, R-048).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from portfolio_evals import evalset, specreader
from portfolio_evals.evalset import EvalSetRefused, Loaded

DESCRIPTION = "platform.yaml"
SPEC = "SPEC.md"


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


def _parts(folder: Path) -> list[Path]:
    """The descriptions one folder down, in a stable order."""
    try:
        children = sorted(child for child in folder.iterdir() if child.is_dir())
    except OSError:
        return []
    return [child / DESCRIPTION for child in children if (child / DESCRIPTION).is_file()]


def descriptions(folder: Path) -> list[Path]:
    """The project's descriptions: its own, or one per part (C005-1)."""
    own = folder / DESCRIPTION
    if own.is_file():
        return [own]
    if (folder / SPEC).is_file():
        return _parts(folder)
    return []


def project_folder(path: Path) -> Path | None:
    """The nearest folder above `path` that holds a project description,
    or that holds the project's spec with descriptions one folder down."""
    for folder in path.resolve().parents:
        if descriptions(folder):
            return folder
    return None


def _inside_a_part(folder: Path) -> bool:
    """Whether `folder` is a part: a description with no spec of its own,
    in a folder that holds the project's spec.

    A one-description project that has lost its own SPEC.md, inside a
    folder that holds one, is read as such a part too: by C005-1 that
    outer folder, holding a spec and a description one folder down, is a
    project with parts. No folder in the repository is like that today."""
    return not (folder / SPEC).is_file() and (folder.parent / SPEC).is_file()


def load(path: Path) -> Loaded:
    """The eval set in `path`, checked against C-005 and against the
    project's spec, or `EvalSetRefused`."""
    path = Path(path)
    data = _read(path, "the eval set file")
    result = evalset.check(data)
    folder = project_folder(path)
    if folder is None:
        raise EvalSetRefused([f"the eval set is in no project: no {DESCRIPTION} above it"])
    if _inside_a_part(folder):
        raise EvalSetRefused([
            f"the eval set is inside a part of the project; it belongs in the project's "
            f"folder, beside its {SPEC} (C005-10)"
        ])
    faults = []
    if result.project != folder.name:
        faults.append("the eval set: project is not the name of the folder it is in")
    for found in descriptions(folder):
        where = found.relative_to(folder).as_posix()
        description = _read(found, where)
        named = description.get("project") if isinstance(description, dict) else None
        if named != result.project:
            faults.append(f"the eval set: project is not the one {where} names")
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
