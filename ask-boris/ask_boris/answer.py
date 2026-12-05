"""Builds one checked result from what the answering call wrote.

Design task T-09 (docs/design.md, "Verification, in code, line by line").
SPEC.md R-001 (third criterion), R-002, R-003, R-004, R-005, R-012, R-037.

The model is asked for one statement to a line, each ending with marks
`[n]` for the passages it rests on, or the single word `UNKNOWN`, with an
optional line `NOT COVERED`. Nothing it writes is trusted: this module
keeps a line only if it ends with marks for passages that were really
sent, and builds the citation list from those passages, never from the
model's words.

What that guarantees: every line shown ends with a mark for a passage that
was sent. What it cannot tell: whether that passage supports the line.
That is what the judged eval cases measure.

It errs toward dropping. A dropped line gives a shorter answer or "does
not know", never an uncited statement.
"""

import re
from collections.abc import Sequence

from ask_boris import results
from ask_boris.chunker import Passage
from ask_boris.results import Citation, Result

# SPEC.md R-037.
MAX_CHARS = 1200

# Appended by code when the model marks a gap (SPEC.md R-001, amendment
# S-22). It names no part: naming it would mean showing uncited model text.
NOT_COVERED_SENTENCE = "My sources do not cover the rest of this question."

_LIST_PREFIX = r"(?:(?:[-*]|[0-9]+[.)])[ \t]+)?"
# A control line: the word in capitals exactly as written, after an optional
# list prefix, followed by the end of the line or a character that is not a
# letter. Applied first; it wins over every other rule.
_CONTROL = re.compile(rf"^{_LIST_PREFIX}(UNKNOWN|NOT COVERED)(?![A-Za-z])")
# A mark group: square brackets holding only whole numbers, commas, spaces.
# The digits are ASCII digits; a digit of another script is not a mark.
_MARK_GROUP = r"\[[ \t]*[0-9]+(?:[ \t]*,[ \t]*[0-9]+)*[ \t]*\]"
_BRACKET = re.compile(r"\[([^\[\]]*)\]")
# A statement line: list prefix, text, one or more mark groups, optionally
# one closing mark of punctuation. The text may be empty here; a line of
# marks alone is a statement line that is never kept.
_STATEMENT = re.compile(
    rf"^{_LIST_PREFIX}(?P<text>.*?)[ \t]*(?P<marks>(?:{_MARK_GROUP}[ \t]*)+)[.;,:!?]?$"
)
_STARTS_LIST_ITEM = re.compile(r"^(?:[-*]|[0-9]+[.)])[ \t]+")
_CLOSING = ".;,:!?"


def build(model_output: str, passages: Sequence[Passage]) -> Result:
    """One result from the answering call's output and the passages it was sent.

    `passages` are in the order they were numbered for the model: the first
    is passage 1.
    """
    lines = [line.strip() for line in model_output.splitlines() if line.strip()]

    not_covered = False
    ordinary = []
    for line in lines:
        control = _CONTROL.match(line)
        if control is None:
            ordinary.append(line)
        elif control.group(1) == "UNKNOWN":
            return results.does_not_know()
        else:
            not_covered = True

    kept = _kept_statements(ordinary, len(passages))
    if not kept:
        return results.does_not_know()

    budget = MAX_CHARS
    if not_covered:
        budget -= len(NOT_COVERED_SENTENCE) + 1

    shown: list[str] = []
    renumbered: dict[int, int] = {}
    length = 0
    for text, numbers in kept:
        numbering = dict(renumbered)
        for number in numbers:
            numbering.setdefault(number, len(numbering) + 1)
        marks = "".join(f"[{n}]" for n in sorted({numbering[number] for number in numbers}))
        line = f"{text} {marks}."
        if length + len(line) + (1 if shown else 0) > budget:
            break
        length += len(line) + (1 if shown else 0)
        shown.append(line)
        renumbered = numbering

    if not shown:
        # Not even the first statement fits (R-037). Nothing of it is shown.
        return results.unavailable()

    if not_covered:
        shown.append(NOT_COVERED_SENTENCE)

    citations = [
        Citation(
            number=new,
            title=passages[old - 1].title,
            section=passages[old - 1].section,
            kind=passages[old - 1].kind,
            url=passages[old - 1].url,
        )
        for old, new in sorted(renumbered.items(), key=lambda pair: pair[1])
    ]
    return results.answered(" ".join(shown), citations)


def _kept_statements(lines: list[str], passage_count: int) -> list[tuple[str, list[int]]]:
    """The statement lines that are kept, as their text and the passages they mark."""
    kept: list[tuple[str, list[int]]] = []
    index = 0
    while index < len(lines):
        line = lines[index]
        index += 1
        statement = _STATEMENT.match(line)
        if statement:
            parsed = _checked(statement, passage_count)
            if parsed:
                kept.append(parsed)
            continue
        # A line with no marks at its end. What it takes with it depends on
        # how it ends.
        if line.endswith((".", "!", "?")):
            continue  # a sentence: dropped alone
        if line.endswith(":"):
            # A lead-in to a list: the list items directly after it go too,
            # or an item could be shown with its meaning turned round.
            while index < len(lines) and _STARTS_LIST_ITEM.match(lines[index]):
                index += 1
            continue
        # The first part of a statement broken over lines: dropped up to and
        # including the line that ends it, so its tail is never shown alone.
        while index < len(lines):
            tail = lines[index]
            index += 1
            if _STATEMENT.match(tail) or tail.endswith((".", "!", "?")):
                break
    return kept


def _citation_like(inside: str) -> bool:
    """True for what stands in a bracket that holds at least one digit and
    otherwise only digits, spaces, commas, hyphens (amendment S-28).

    A digit of any script counts here, so that a bracket written with other
    digits is not shown as if it were ordinary text. `[]` and `[ ]` hold no
    digit and are ordinary text.
    """
    return any(c.isdecimal() for c in inside) and all(c.isdecimal() or c in " \t,-" for c in inside)


def _checked(statement: re.Match, passage_count: int) -> tuple[str, list[int]] | None:
    """A statement line's text and marks, or None when it must be dropped."""
    text = statement.group("text").strip().rstrip(_CLOSING).rstrip()
    if not text:
        return None  # marks alone
    if any(_citation_like(inside) for inside in _BRACKET.findall(text)):
        return None  # a bracket that reads like a mark, outside the trailing marks
    numbers = [int(n) for n in re.findall(r"[0-9]+", statement.group("marks"))]
    if any(n < 1 or n > passage_count for n in numbers):
        return None  # a mark for a passage that was not sent
    return text, numbers
