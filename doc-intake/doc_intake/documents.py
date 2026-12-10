"""The fixed set as the backend reads it (SPEC.md R-001; docs/design.md,
"Components"; ADR-0003).

Only a document of the manifest can be read. Each is read from its page
images, a PDF included (ADR-0001), sent as `data:` addresses because the
gateway refuses an image by its `https` address (OQ-011).
"""

import base64
from dataclasses import dataclass
from functools import cache
from pathlib import Path

import yaml

FOLDER = Path(__file__).resolve().parent.parent / "documents"
_TYPES = {".png": "image/png", ".jpg": "image/jpeg"}


class UnknownDocument(LookupError):
    """The id names no document of the fixed set (R-001)."""


@dataclass(frozen=True)
class Document:
    id: str
    form: str
    layout: str
    pages: tuple[Path, ...]

    def page_addresses(self) -> list[str]:
        """Each page image as a `data:` address, in page order."""
        return [
            f"data:{_TYPES[page.suffix]};base64,"
            + base64.b64encode(page.read_bytes()).decode("ascii")
            for page in self.pages
        ]


@cache
def _manifest() -> dict[str, Document]:
    data = yaml.safe_load((FOLDER / "manifest.yaml").read_text(encoding="utf-8"))
    found = {}
    for entry in data["documents"]:
        pages = tuple(FOLDER / name for name in entry["files"] if Path(name).suffix in _TYPES)
        found[entry["id"]] = Document(entry["id"], entry["form"], entry["layout"], pages)
    return found


def ids() -> list[str]:
    return list(_manifest())


def get(document_id: str) -> Document:
    """The document with this id; any other id is refused (R-001)."""
    try:
        return _manifest()[document_id]
    except (KeyError, TypeError):
        raise UnknownDocument("no document of the fixed set has this id") from None
