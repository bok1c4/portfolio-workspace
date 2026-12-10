"""What both sources produce: one retrievable text and where it comes from."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

Kind = Literal["model", "field", "page"]


@dataclass(frozen=True)
class Entry:
    """One retrievable text.

    ``reference`` is ``model`` or ``model.field`` for the structure index
    (R-030), and the page's address for the docs index (R-033).
    """

    kind: Kind
    reference: str
    title: str
    text: str
