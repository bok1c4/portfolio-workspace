"""The docs index's source: Odoo 20.0's documentation, at a pinned commit,
for the apps in scope (R-032 to R-034, R-142).

The pages come from a checkout of ``odoo/documentation`` at ``COMMIT``;
fetching it is the index-build job's (T-15) and the eval preparation's
(T-06). Here a checkout's ``content/`` folder is read: each ``.rst`` page
under the folders in scope is cut into passages by section and length.

The documentation is licensed CC BY-SA 4.0, so every answer that uses it
links each page and names the licence (R-033; OQ-023).
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from pathlib import Path

from .sources import Entry


class DocsFolderMissing(RuntimeError):
    """A folder of ``FOLDERS`` is not in the checkout: the documentation was
    reorganised, and an app would drop out of the index silently."""


REPOSITORY = "https://github.com/odoo/documentation"
BRANCH = "20.0"
# The head of the 20.0 branch, read from GitHub on 2026-12-10.
COMMIT = "245d2f765c7a90c402c9c14e46c817b6f064f888"
SITE = "https://www.odoo.com/documentation/20.0"

LICENCE = "CC BY-SA 4.0"
LICENCE_URL = "https://creativecommons.org/licenses/by-sa/4.0/"

# The apps in scope (C-008, C008-4), as folders of ``content/``. Checked on
# the 20.0 branch on 2026-12-10.
FOLDERS = (
    "applications/essentials/contacts",
    "applications/essentials/export_import_data",
    "applications/sales/sales",
    "applications/inventory_and_mrp/purchase",
    "applications/inventory_and_mrp/inventory",
    "applications/finance/accounting/customer_invoices",
    "applications/finance/accounting/vendor_bills",
    "applications/finance/accounting/payments",
    "applications/finance/accounting/taxes",
)

PASSAGE_CHARS = 1_500

_UNDERLINE = re.compile(r"^([=\-~^\"'`#*+])\1{2,}\s*$")
_FIELD_LIST = re.compile(r"^:[\w-]+:")
_ROLE = re.compile(r":[\w-]+:`([^`<]*?)(?:\s*<[^>]*>)?`")


def _clean(lines: list[str]) -> list[str]:
    """Drop directives with their indented options, field lists and markup
    roles' targets; keep the prose."""
    kept: list[str] = []
    skipping = False
    for line in lines:
        if line.startswith(".. "):
            skipping = True
            continue
        if skipping:
            if not line.strip() or line[0] in " \t":
                continue
            skipping = False
        if _FIELD_LIST.match(line):
            continue
        kept.append(_ROLE.sub(r"\1", line).replace("**", "").replace("``", ""))
    return kept


def _sections(lines: list[str]) -> Iterable[tuple[str, list[str]]]:
    """(heading, body lines) for each section; overlines are dropped."""
    heading = ""
    body: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        nxt = lines[i + 1] if i + 1 < len(lines) else ""
        if line.strip() and not _UNDERLINE.match(line) and _UNDERLINE.match(nxt):
            if body:
                yield heading, body
            heading, body = line.strip(), []
            i += 2
            continue
        if not _UNDERLINE.match(line):
            body.append(line)
        i += 1
    if body:
        yield heading, body


def _pieces(text: str) -> list[str]:
    """Cut a section's text at paragraphs into pieces of at most
    ``PASSAGE_CHARS``; a single longer paragraph is cut at words."""
    pieces: list[str] = []
    current = ""
    for paragraph in (p.strip() for p in re.split(r"\n\s*\n", text)):
        if not paragraph:
            continue
        paragraph = " ".join(paragraph.split())
        while len(paragraph) > PASSAGE_CHARS:
            cut = paragraph.rfind(" ", 0, PASSAGE_CHARS)
            cut = cut if cut > 0 else PASSAGE_CHARS
            if current:
                pieces.append(current)
                current = ""
            pieces.append(paragraph[:cut])
            paragraph = paragraph[cut:].strip()
        if current and len(current) + 2 + len(paragraph) > PASSAGE_CHARS:
            pieces.append(current)
            current = ""
        current = f"{current}\n\n{paragraph}" if current else paragraph
    if current:
        pieces.append(current)
    return pieces


def page_url(relative: str) -> str:
    """The published address of a page, from its path under ``content/``."""
    return f"{SITE}/{relative.removesuffix('.rst')}.html"


def passages(root: Path) -> list[Entry]:
    """The docs index's entries from a checkout at ``root``, in a stable
    order. Each passage is tagged with its page's address and title."""
    content = root / "content"
    found: list[Entry] = []
    for folder in FOLDERS:
        if not (content / folder).is_dir():
            raise DocsFolderMissing(f"content/{folder} is not in the checkout")
        for path in sorted((content / folder).rglob("*.rst")):
            relative = path.relative_to(content).as_posix()
            lines = _clean(path.read_text(encoding="utf-8").splitlines())
            sections = list(_sections(lines))
            title = next((h for h, _ in sections if h), path.stem.replace("_", " "))
            url = page_url(relative)
            for heading, body in sections:
                prefix = f"{heading}\n\n" if heading and heading != title else ""
                budget = PASSAGE_CHARS - len(prefix)
                for piece in _pieces("\n".join(body)):
                    text = (prefix + piece) if len(piece) <= budget else piece
                    found.append(Entry("page", url, title, text))
    return found


def attribution(references: Iterable[str]) -> dict:
    """What an answer that used the docs index shows: each page once, in the
    order used, and the licence (R-033)."""
    pages = list(dict.fromkeys(references))
    return {"pages": pages, "licence": LICENCE, "licence_url": LICENCE_URL}
