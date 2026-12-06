"""The family of every model that can answer or judge (design task T-14;
R-047, R-013).

Platform's library says which provider and model answered, not whose model
it is (C009-11), so the harness keeps its own list: `config/families.yaml`,
carried in this package as a copy that a test holds identical. A family is
the model's maker.

The file is read by the small reader below, which accepts exactly the form
the file's own header promises and refuses anything else, so the list can
be read where no YAML reader is installed. A test compares the list with
platform's model configuration and fails when a model named there is
missing here.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from functools import cache
from pathlib import Path
from typing import Any

PROVIDERS = ("workers-ai", "openrouter")
_ENTRY = re.compile(r'^  "((?:workers-ai|openrouter)/[^"\s]+)": "([a-z0-9][a-z0-9-]*)"$')
# What platform's configuration names a model for, when that model can
# answer a question. The embedding model answers none (design, "Families").
_ANSWERING = ("simple", "medium", "hard", "image", "fallback")


class ListInvalid(ValueError):
    """The list of families is not in the form its header promises."""


def read(text: str) -> dict[str, str]:
    """The list `text` holds: `<provider>/<model>` to family."""
    listed: dict[str, str] = {}
    opened = False
    for number, line in enumerate(text.splitlines(), start=1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if not opened:
            if line != "families:":
                raise ListInvalid(f"line {number}: the list starts with `families:`")
            opened = True
            continue
        entry = _ENTRY.match(line)
        if entry is None:
            raise ListInvalid(f"line {number}: not an entry of the list")
        if entry.group(1) in listed:
            raise ListInvalid(f"line {number}: a model is listed twice")
        listed[entry.group(1)] = entry.group(2)
    if not listed:
        raise ListInvalid("the list names no model")
    return listed


@cache
def _packaged() -> tuple[tuple[str, str], ...]:
    text = Path(__file__).with_name("families.yaml").read_text(encoding="utf-8")
    return tuple(read(text).items())


def load() -> dict[str, str]:
    """The list this harness carries."""
    return dict(_packaged())


def family_of(listed: Mapping[str, str], provider: str, model: str) -> str | None:
    """The family of the model a provider answered with, or None when the
    list does not have it."""
    return listed.get(f"{provider}/{model}")


def models_named(configuration: Mapping[str, Any]) -> list[str]:
    """The models platform's configuration names that can answer or judge:
    for a label, for images, as the fallback and on its allowed list
    (R-047). Each once, in that order. `ValueError` when the configuration
    does not hold them where they are expected: a comparison that silently
    found nothing would prove nothing."""
    by_use = configuration.get("map")
    allowed = configuration.get("allowed_models")
    if not isinstance(by_use, Mapping) or not isinstance(allowed, list):
        raise ValueError("the configuration holds no model map or no allowed list")
    named: list[str] = []
    for model in [by_use.get(use) for use in _ANSWERING] + allowed:
        if not isinstance(model, str) or not model.startswith(tuple(f"{p}/" for p in PROVIDERS)):
            raise ValueError("the configuration names a model in a form that is not known")
        if model not in named:
            named.append(model)
    return named


def missing(configuration: Mapping[str, Any], listed: Mapping[str, str]) -> list[str]:
    """The models platform names that the list gives no family for."""
    return [model for model in models_named(configuration) if model not in listed]
