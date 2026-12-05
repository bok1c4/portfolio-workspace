"""The seven results of a question, and their wording.

Contract C-006, rules C006-8 and C006-9; SPEC.md R-010, R-013, R-014 and
R-040. Every question ends in exactly one `Result`. This module builds
them and words the ones that are not answers. It calls nothing and knows
nothing of HTTP beyond the status each kind carries.

The wording is this project's (C-006, rule C006-9: "worded by
`ask-boris`"). It is English only (R-010) and plain text on one line.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

# C006-8: the closed set, with the HTTP status of each kind.
_STATUS = {
    "answered": 200,
    "does_not_know": 200,
    "declined": 200,
    "limit_reached": 429,
    "no_capacity": 503,
    "unavailable": 503,
    "invalid_request": 400,
}
KINDS = tuple(_STATUS)

# C006-9: which kind of source material a citation points into.
CITATION_KINDS = ("repository", "site", "profile", "other_repository")

_DOES_NOT_KNOW = (
    "I do not know: the sources I have do not cover this. "
    "You can ask Boris directly through the contact page."
)
_DECLINED = {
    "out_of_scope": "I only answer questions about Boris's work and projects.",
    "not_english": "I can only answer in English, so please ask your question in English.",
}
# R-013: each limit names itself. The two that last until the day ends say
# when it starts again; the third says another question can be asked.
_LIMIT_REACHED = {
    "per_visitor": (
        "You have reached today's limit of questions for one visitor. It starts again at 00:00 UTC."
    ),
    "daily": (
        "Today's free allowance for all visitors has been used up. It starts again at 00:00 UTC."
    ),
    "per_question": (
        "This question needed more steps than one question may take. You can ask another question."
    ),
}
# R-014: promises no time.
_NO_CAPACITY = "No model has capacity right now. Please try again later."
# R-040: one fixed wording, so no detail of a failure can reach a visitor.
_UNAVAILABLE = "The service cannot answer right now. Please try again later."


@dataclass(frozen=True)
class Citation:
    """One cited source of an answered result (C006-9)."""

    number: int
    title: str
    section: str | None
    kind: str
    url: str

    def __post_init__(self) -> None:
        if self.number < 1:
            raise ValueError("a citation's number starts at 1")
        if self.kind not in CITATION_KINDS:
            raise ValueError(f"unknown kind of citation: {self.kind!r}")
        if not self.url.startswith("https://"):
            raise ValueError("a citation's link must be an https address")

    def to_json(self) -> dict:
        return {
            "number": self.number,
            "title": self.title,
            "section": self.section,
            "kind": self.kind,
            "url": self.url,
        }


@dataclass(frozen=True)
class Result:
    """One whole result, as C-006 gives it to the page."""

    kind: str
    text: str
    citations: tuple[Citation, ...] = ()
    suggestion: str | None = None
    point_to_contact: bool = False
    limit: str | None = None
    resets_at: str | None = None

    def __post_init__(self) -> None:
        # C006-8: which fields each kind carries. Checked here as well as in
        # the helper functions, so a result built directly cannot break it.
        if self.kind not in _STATUS:
            raise ValueError(f"unknown kind of result: {self.kind!r}")
        if not self.text.strip():
            raise ValueError("a result needs its text")
        if (self.kind == "answered") != bool(self.citations):
            raise ValueError("an answered result, and no other, carries citations")
        if (self.kind == "declined") != (self.suggestion is not None):
            raise ValueError("a declined result, and no other, carries a suggestion")
        if self.kind == "limit_reached":
            if self.limit not in _LIMIT_REACHED:
                raise ValueError(f"unknown limit: {self.limit!r}")
            if (self.limit == "per_question") != (self.resets_at is None):
                raise ValueError("only a question's own limit has no time to start again")
        elif self.limit is not None or self.resets_at is not None:
            raise ValueError("only a limit_reached result names a limit and a time")

    @property
    def http_status(self) -> int:
        return _STATUS[self.kind]

    def to_json(self) -> dict:
        return {
            "result": self.kind,
            "text": self.text,
            "citations": [citation.to_json() for citation in self.citations],
            "suggestion": self.suggestion,
            "point_to_contact": self.point_to_contact,
            "limit": self.limit,
            "resets_at": self.resets_at,
        }


def answered(text: str, citations: Sequence[Citation]) -> Result:
    """An answer from the source material. It needs at least one citation."""
    if not citations:
        raise ValueError("an answered result needs at least one citation (C006-8)")
    return Result(kind="answered", text=text, citations=tuple(citations))


def does_not_know() -> Result:
    """The source material does not cover the question."""
    return Result(kind="does_not_know", text=_DOES_NOT_KNOW, point_to_contact=True)


def declined(reason: str, *, suggestion: str) -> Result:
    """The question is out of scope (`out_of_scope`) or not in English (`not_english`)."""
    if reason not in _DECLINED:
        raise ValueError(f"unknown reason to decline: {reason!r}")
    return Result(kind="declined", text=_DECLINED[reason], suggestion=suggestion)


def limit_reached(limit: str, *, now: datetime) -> Result:
    """A limit refused the question (R-013). `now` must carry a time zone."""
    if limit not in _LIMIT_REACHED:
        raise ValueError(f"unknown limit: {limit!r}")
    if now.tzinfo is None:
        raise ValueError("`now` must carry a time zone")
    resets_at = None if limit == "per_question" else _next_midnight_utc(now)
    return Result(
        kind="limit_reached", text=_LIMIT_REACHED[limit], limit=limit, resets_at=resets_at
    )


def no_capacity() -> Result:
    """No model had capacity (R-014)."""
    return Result(kind="no_capacity", text=_NO_CAPACITY)


def unavailable() -> Result:
    """Any other failure (R-040). It takes no detail, on purpose."""
    return Result(kind="unavailable", text=_UNAVAILABLE)


def invalid_request(text: str) -> Result:
    """The request broke the contract; `text` says how, in the caller's words."""
    return Result(kind="invalid_request", text=text)


def _next_midnight_utc(now: datetime) -> str:
    """The next 00:00 UTC strictly after `now`, as C-006 writes a time."""
    day = now.astimezone(UTC).date() + timedelta(days=1)
    return f"{day.isoformat()}T00:00:00Z"
