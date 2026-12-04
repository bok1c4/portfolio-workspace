"""The library's constants agree with platform's model configuration (T-16).

C009-2 lets the client library read no file at run time, so the values it
needs from ``platform/config/models.yaml`` are constants in
``portfolio_platform/models.py`` (OQ-054 (c), OQ-056 (b)). These tests read
the configuration and fail when the two disagree, so a change of the label
rules, the output-token limits, the route's name, the embedding model or the
allowed list cannot reach one without the other (R-016, R-017, R-018).

The file is found at ``$PLATFORM_CONFIG_DIR/models.yaml``, else next to
``$PLATFORM_STORE_DIR`` (``scripts/test.sh`` sets it to ``platform/store``),
else relative to this file in the repository.

The repository uses no YAML library in Python, so the file is read by the
small reader below, which accepts only the subset the file's own header
promises (mappings with two-space indentation, double-quoted texts, plain
whole numbers, ``true``/``false``, inline lists, comments) and fails on
anything else rather than guess.
"""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

import pytest

from portfolio_platform import models


def _config_path() -> Path:
    explicit = os.environ.get("PLATFORM_CONFIG_DIR")
    if explicit:
        return Path(explicit) / "models.yaml"
    store = os.environ.get("PLATFORM_STORE_DIR")
    if store:
        return Path(store).resolve().parent / "config" / "models.yaml"
    return Path(__file__).resolve().parents[3] / "config" / "models.yaml"


_KEY = re.compile(r'^(?:"([^"]+)"|([A-Za-z0-9_.-]+)):(?:\s+(.*))?$')
_INT = re.compile(r"^-?[0-9]+$")


def _strip_comment(line: str) -> str:
    out, quoted = [], False
    for ch in line:
        if ch == '"':
            quoted = not quoted
        if ch == "#" and not quoted:
            break
        out.append(ch)
    return "".join(out).rstrip()


def _scalar(text: str, where: str) -> Any:
    if text.startswith('"'):
        if len(text) < 2 or not text.endswith('"') or '"' in text[1:-1]:
            raise ValueError(f"{where}: bad text {text!r}")
        return text[1:-1]
    if text in ("true", "false"):
        return text == "true"
    if _INT.match(text):
        return int(text)
    if text.startswith("[") and text.endswith("]"):
        inner = text[1:-1].strip()
        if not inner:
            return []
        return [_scalar(part.strip(), where) for part in inner.split(",")]
    raise ValueError(f"{where}: value {text!r} is outside the subset this reader accepts")


def read_models_yaml(text: str) -> dict[str, Any]:
    """Reads the subset of YAML that config/models.yaml is written in."""
    root: dict[str, Any] = {}
    stack: list[tuple[int, dict[str, Any]]] = [(-1, root)]
    pending: tuple[int, str, dict[str, Any]] | None = None
    for number, raw in enumerate(text.splitlines(), 1):
        line = _strip_comment(raw)
        if not line.strip():
            continue
        where = f"line {number}"
        if "\t" in line:
            raise ValueError(f"{where}: a tab")
        indent = len(line) - len(line.lstrip(" "))
        if indent % 2:
            raise ValueError(f"{where}: indentation is not a multiple of two")
        if pending is not None:
            parent_indent, key, parent = pending
            if indent <= parent_indent:
                raise ValueError(f"{where}: {key} has no value")
            child: dict[str, Any] = {}
            parent[key] = child
            stack.append((parent_indent, child))
            pending = None
        while stack and indent <= stack[-1][0]:
            stack.pop()
        if not stack:
            raise ValueError(f"{where}: bad indentation")
        mapping = stack[-1][1]
        match = _KEY.match(line.strip())
        if not match:
            raise ValueError(f"{where}: not `key: value` ({line.strip()!r})")
        key = match.group(1) or match.group(2)
        if key in mapping:
            raise ValueError(f"{where}: {key} given twice")
        value = match.group(3)
        if value is None or value == "":
            pending = (indent, key, mapping)
        else:
            mapping[key] = _scalar(value, where)
    if pending is not None:
        raise ValueError(f"{pending[1]} has no value")
    return root


@pytest.fixture(scope="module")
def config() -> dict[str, Any]:
    path = _config_path()
    assert path.is_file(), f"no model configuration at {path}"
    return read_models_yaml(path.read_text(encoding="utf-8"))


def test_r016_label_thresholds_agree_with_the_configuration(config):
    labels = config["labels"]
    assert models.HARD_MIN_TOKENS == labels["hard_min_tokens"]
    assert models.HARD_MIN_TOOLS == labels["hard_min_tools"]
    assert models.MEDIUM_MIN_TOKENS == labels["medium_min_tokens"]
    assert models.LABELS == ("simple", "medium", "hard")
    assert set(config["map"]) >= set(models.LABELS)


def test_r016_image_token_estimate_agrees_with_the_configuration(config):
    assert models.IMAGE_TOKEN_ESTIMATE == config["labels"]["image_token_estimate"]


def test_r018_output_token_limits_agree_with_the_configuration(config):
    assert models.DEFAULT_MAX_OUTPUT_TOKENS == config["max_output_tokens"]["default"]
    assert models.MAX_OUTPUT_TOKENS_CEILING == config["max_output_tokens"]["ceiling"]


def test_r017_the_library_asks_for_the_generated_route(config):
    assert models.ROUTE_MODEL == "dynamic/" + config["route"]["name"]


def test_r017_the_metadata_the_route_reads_is_what_the_library_sends():
    # The route's conditions read metadata.tier, .image, .label and
    # .fallback_allowed (platformctl gateway render); the library sends them
    # in this header (models.py, _gateway_request).
    assert models.METADATA_HEADER == "cf-aig-metadata"


def test_r018_embedding_model_agrees_with_the_configuration(config):
    assert config["map"]["embedding"] == "workers-ai/" + models.EMBEDDING_MODEL


def test_r018_allowed_models_agree_with_the_configuration(config):
    assert models.ALLOWED_MODELS == frozenset(config["allowed_models"])


@pytest.mark.parametrize(
    "text",
    [
        "a:\n\tb: 1\n",
        "a: 1\na: 2\n",
        "a: yes\n",
        "a:\n",
        "a: 'single'\n",
        "- x\n",
        "a:\n   b: 1\n",
    ],
)
def test_r018_the_reader_refuses_what_it_does_not_know(text):
    with pytest.raises(ValueError):
        read_models_yaml(text)


def test_r018_the_reader_reads_the_subset():
    text = (
        '# c\na:\n  "x/@y": 3 # c\n  b:\n    c: [1, "d"]\n  e: true\n'
        'f: []\ng: "h # not a comment"\n'
    )
    assert read_models_yaml(text) == {
        "a": {"x/@y": 3, "b": {"c": [1, "d"]}, "e": True},
        "f": [],
        "g": "h # not a comment",
    }
