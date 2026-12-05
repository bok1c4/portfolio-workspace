"""Cuts a source into passages, marks each, and computes the index version.

Design task T-04 (docs/design.md, "Data" and "Updating the index").
SPEC.md R-004 (a citation opens its source), R-008 (undecided things are
marked), R-018 (the index states its version), R-019 (only what changed is
embedded; an update has a maximum).

Nothing here needs a key or reaches anything: it works on text it is given.
Reading the pinned sources is the source reader's (task T-03), and the
reader for the site's pages does not exist yet (task T-18).

Only headings written with `#` are read as headings. A document that
underlines its headings instead is cut as if it had none.
"""

import hashlib
import json
import math
import re
import unicodedata
import urllib.parse
from collections.abc import Iterable
from dataclasses import dataclass

# A passage's text is at most this long, unless one paragraph, code block,
# list item or table row is longer on its own: about 350 estimated tokens at
# four characters a token (docs/design.md, "Passages").
PASSAGE_CHARS = 1400

# SPEC.md R-019: the factor, the step and the ceiling of an update's maximum.
_MAXIMUM_FACTOR = 1.5
_MAXIMUM_STEP = 50
_MAXIMUM_CEILING = 750

# The kinds of source a citation can point into (contract C-006, C006-9).
_KINDS = ("repository", "site", "profile", "other_repository")

_HEADING = re.compile(r"^(#{1,6})[ \t]+(.*?)[ \t]*#*[ \t]*$")
_FENCE = re.compile(r"^[ ]{0,3}(`{3,}|~{3,})")
# A code block closes only on a fence that stands alone on its line.
_CLOSING_FENCE = re.compile(r"^[ ]{0,3}(`{3,}|~{3,})[ \t]*$")
_TABLE_RULE = re.compile(r"^\|?[ \t]*:?-{3,}:?[ \t]*(\|[ \t]*:?-{3,}:?[ \t]*)*\|?[ \t]*$")
_STATUS_LINE = re.compile(r"\bStatus\b[^:\n]*:(.*)$")
_NOT_DECIDED = re.compile(r"\b(Draft|Not started|Proposed)\b")
_ITEM_START = re.compile(r"^(?:[-*]|\d+[.)])[ \t]+")
_ITEM_ID = re.compile(r"^[-*][ \t]+\*\*([^*]+)\*\*")
_COMMIT = re.compile(r"^[0-9a-f]{40}$")
_STATUS_LINES_READ = 25


class MaximumAboveCeiling(ValueError):
    """An update's maximum would pass the ceiling of SPEC.md R-019."""


@dataclass(frozen=True)
class Source:
    """One document of the source material, at the version it is read at."""

    kind: str
    repository: str | None
    commit: str | None
    path: str
    text: str
    synthetic: bool = False


@dataclass(frozen=True)
class Passage:
    """A part of a source, with what is needed to cite it and to version it."""

    kind: str
    repository: str
    commit: str
    path: str
    title: str
    trail: tuple[str, ...]
    section: str | None
    url: str
    text: str
    status: str | None
    synthetic: bool

    @property
    def embedded_text(self) -> str:
        """What is embedded: the passage under its heading trail."""
        if not self.trail:
            return self.text
        return " > ".join(self.trail) + "\n\n" + self.text

    @property
    def text_hash(self) -> str:
        """Identifies the embedded text. An embedding is kept per text hash (R-019)."""
        return _sha256(self.embedded_text)

    @property
    def passage_hash(self) -> str:
        """Identifies the passage with its source, link and mark (R-018)."""
        return _sha256(
            json.dumps(
                [
                    self.kind,
                    self.repository,
                    self.commit,
                    self.path,
                    self.title,
                    list(self.trail),
                    self.section,
                    self.url,
                    self.text,
                    self.status,
                ],
                ensure_ascii=False,
                separators=(",", ":"),
            )
        )


def chunk(source: Source) -> list[Passage]:
    """Cut one source into its passages, in the order of the document."""
    if source.kind not in _KINDS:
        raise ValueError(f"unknown kind of source: {source.kind!r}")
    if source.kind == "site":
        raise NotImplementedError("the site's pages have no reader yet (design task T-18)")
    if not source.repository or not source.commit or not _COMMIT.match(source.commit):
        raise ValueError("a source needs its repository and the full commit it is read at")

    text = _normalise(source.text)
    lines = text.split("\n")
    document_status = _document_status(lines, source.path)
    escaped_path = urllib.parse.quote(source.path, safe="/")
    base = f"https://github.com/{source.repository}/blob/{source.commit}/{escaped_path}"
    name = source.path.rsplit("/", 1)[-1]
    per_item = name == "OPEN_QUESTIONS.md"

    sections = _sections(lines)
    title = next((s.trail[0] for s in sections if s.trail), name)

    passages = []
    for section in sections:
        heading = section.trail[-1] if section.trail else None
        url = f"{base}#{section.anchor}" if section.anchor else base
        for piece_text, row_label in _pieces(section.blocks, per_item):
            label = heading
            if row_label and heading:
                label = f"{heading}, {row_label}"
            status = _piece_status(source.path, section.trail, piece_text, document_status)
            passages.append(
                Passage(
                    kind=source.kind,
                    repository=source.repository,
                    commit=source.commit,
                    path=source.path,
                    title=title,
                    trail=section.trail,
                    section=label,
                    url=url,
                    text=piece_text,
                    status=status,
                    synthetic=source.synthetic,
                )
            )
    return passages


def index_version(passages: Iterable[Passage], embedding_model: str) -> str:
    """The version of an index that holds exactly these passages (R-018).

    Synthetic passages exist only in development and are left out, so
    development and production compute the same version from one commit.
    """
    hashes = sorted(p.passage_hash for p in passages if not p.synthetic)
    return _sha256("\n".join(hashes) + "\n" + embedding_model)


def estimate_units(passages: Iterable[Passage], *, units_per_million_tokens: float) -> float:
    """The estimated units to embed all of these passages once (R-019)."""
    characters = sum(len(p.embedded_text) for p in passages)
    return characters / 4 * units_per_million_tokens / 1_000_000


def update_maximum(estimated_units: float) -> int:
    """The most units an index update may use, by the rule of R-019."""
    maximum = math.ceil(estimated_units * _MAXIMUM_FACTOR / _MAXIMUM_STEP) * _MAXIMUM_STEP
    if maximum > _MAXIMUM_CEILING:
        raise MaximumAboveCeiling(
            f"the rule gives {maximum} units, above the ceiling of {_MAXIMUM_CEILING}; "
            "raising the ceiling is a change to SPEC.md R-019"
        )
    return maximum


def github_anchor(heading: str) -> str:
    """The anchor GitHub gives a heading, before any number for a repeat."""
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", heading)  # a link keeps its words
    text = re.sub(r"[`*]", "", text).strip().lower()
    text = "".join(c for c in text if c.isalnum() or c in " -_")
    return text.replace(" ", "-")


# --- the document's structure -----------------------------------------------


@dataclass
class _Section:
    trail: tuple[str, ...]
    anchor: str | None
    blocks: list[list[str]]


def _normalise(text: str) -> str:
    """One Unicode form and plain line ends, so a hash does not depend on either."""
    text = unicodedata.normalize("NFC", text)
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _plain(heading: str) -> str:
    """A heading's words, without the marks around code and emphasis."""
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", heading)
    return re.sub(r"[`*]", "", text).strip()


def _sections(lines: list[str]) -> list[_Section]:
    """The document as sections, each with its blocks of lines."""
    sections = [_Section(trail=(), anchor=None, blocks=[])]
    stack: list[tuple[int, str]] = []
    seen: dict[str, int] = {}
    block: list[str] = []
    fence: str | None = None

    def close_block() -> None:
        nonlocal block
        if block:
            sections[-1].blocks.append(block)
            block = []

    for line in lines:
        if fence is not None:
            block.append(line)
            closing = _CLOSING_FENCE.match(line)
            if closing and closing.group(1).startswith(fence):
                fence = None
                close_block()
            continue
        fence_match = _FENCE.match(line)
        if fence_match:
            # A code block is one block, blank lines and all, on its own.
            close_block()
            fence = fence_match.group(1)
            block.append(line)
            continue
        heading = _HEADING.match(line)
        if heading:
            close_block()
            level = len(heading.group(1))
            while stack and stack[-1][0] >= level:
                stack.pop()
            stack.append((level, _plain(heading.group(2))))
            slug = github_anchor(heading.group(2))
            count = seen.get(slug, 0)
            seen[slug] = count + 1
            anchor = slug if count == 0 else f"{slug}-{count}"
            sections.append(_Section(trail=tuple(t for _, t in stack), anchor=anchor, blocks=[]))
            continue
        if not line.strip():
            close_block()
            continue
        block.append(line)
    close_block()
    return [s for s in sections if s.blocks]


def _is_table(block: list[str]) -> bool:
    return (
        len(block) >= 3
        and block[0].lstrip().startswith("|")
        and bool(_TABLE_RULE.match(block[1].strip()))
    )


def _is_list(block: list[str]) -> bool:
    """True when any line of the block begins a top-level list item."""
    return any(_ITEM_START.match(line) for line in block)


def _items(block: list[str]) -> list[list[str]]:
    """A list's top-level items, each with the lines that continue it.

    Lines before the first item, as after a code block inside a list, are a
    piece of their own.
    """
    items: list[list[str]] = []
    for line in block:
        if _ITEM_START.match(line) or not items:
            items.append([line])
        else:
            items[-1].append(line)
    return items


def _first_cell(row: str) -> str | None:
    cells = [c.strip() for c in row.strip().strip("|").split("|")]
    return cells[0] if cells and cells[0] else None


def _pieces(blocks: list[list[str]], per_item: bool) -> list[tuple[str, str | None]]:
    """A section's blocks as passage texts, each with a row or item label if it has one."""
    pieces: list[tuple[str, str | None]] = []
    held: list[str] = []

    def flush() -> None:
        nonlocal held
        if held:
            pieces.append(("\n\n".join(held), None))
            held = []

    def add(text: str) -> None:
        if held and len("\n\n".join([*held, text])) > PASSAGE_CHARS:
            flush()
        held.append(text)

    for block in blocks:
        text = "\n".join(line.rstrip() for line in block).strip()
        if _is_table(block) and len(text) > PASSAGE_CHARS:
            # A long table is cut by row; every row keeps the table's header.
            flush()
            header = "\n".join(line.rstrip() for line in block[:2])
            for row in block[2:]:
                pieces.append((f"{header}\n{row.rstrip()}", _first_cell(row)))
        elif _is_list(block) and (per_item or len(text) > PASSAGE_CHARS):
            flush()
            group: list[str] = []
            for item in _items(block):
                item_text = "\n".join(line.rstrip() for line in item)
                if per_item:
                    match = _ITEM_ID.match(item_text)
                    pieces.append((item_text, match.group(1) if match else None))
                    continue
                if group and len("\n".join([*group, item_text])) > PASSAGE_CHARS:
                    pieces.append(("\n".join(group).strip(), None))
                    group = []
                group.append(item_text)
            if group:
                pieces.append(("\n".join(group).strip(), None))
        else:
            add(text)
    flush()
    return pieces


# --- status marks (R-008) ----------------------------------------------------


def _document_status(lines: list[str], path: str) -> str | None:
    """`proposed` or `draft` when the document's own status line says so."""
    for line in lines[:_STATUS_LINES_READ]:
        match = _STATUS_LINE.search(line)
        if not match:
            continue
        if not _NOT_DECIDED.search(match.group(1)):
            return None
        said_proposed = "Proposed" in match.group(1)
        return "proposed" if said_proposed and "/contracts/" in f"/{path}" else "draft"
    return None


def _piece_status(
    path: str, trail: tuple[str, ...], text: str, document_status: str | None
) -> str | None:
    name = path.rsplit("/", 1)[-1]
    if name == "OPEN_QUESTIONS.md":
        if "Open" in trail:
            return "open question"
        if "Proposed changes to shared/" in trail and re.search(
            r"^\s*Status:\s*Proposed\b", text, flags=re.MULTILINE
        ):
            return "proposal"
    if path == "shared/DECISIONS.md" and "Undecided" in trail:
        return "undecided"
    if path == "shared/CONTRACTS.md" and _has_proposed_row(text):
        return "proposed"
    return document_status


def _has_proposed_row(text: str) -> bool:
    lines = text.split("\n")
    if len(lines) < 3 or not _TABLE_RULE.match(lines[1].strip()):
        return False
    for row in lines[2:]:
        cells = [c.strip() for c in row.strip().strip("|").split("|")]
        if "Proposed" in cells:
            return True
    return False


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
