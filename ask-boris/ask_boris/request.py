"""The checks on a request, made before anything else is done with it.

A first part of design task T-10 (docs/design.md, the HTTP layer).
SPEC.md R-011 (bounded input) and R-038 (a request from elsewhere is
refused before any model call); contract C-006, rules C006-2 and C006-5.

These are plain functions that call nothing: no model, no count, no store.
A request they refuse has therefore cost nothing and counted nothing. The
service is to call `check_where_from` and then `parse` before it does
anything else; the fake of the service calls the same two, so a page that
passes its tests against the fake sends what the real service accepts.

A refusal says which rule was broken and repeats nothing that was sent.
"""

import json
from collections.abc import Collection
from dataclasses import dataclass

from ask_boris import results
from ask_boris.results import Result

# SPEC.md R-011, starting values; contract C-006, rule C006-5.
MAX_QUESTION_CHARS = 500
MAX_TURNS = 6
MAX_TURNS_CHARS = 4000

_ROLES = ("visitor", "assistant")
_FIELDS = {"question", "earlier_turns"}
_TURN_FIELDS = {"role", "text"}


class InvalidRequest(Exception):
    """The request broke C006-2 or C006-5. `text` is what the visitor is shown."""

    def __init__(self, text: str):
        super().__init__(text)
        self.text = text

    def result(self) -> Result:
        return results.invalid_request(self.text)


@dataclass(frozen=True)
class Turn:
    """One earlier turn of the same visit, as the page sent it. Untrusted text."""

    role: str
    text: str


@dataclass(frozen=True)
class Question:
    """A request that passed the checks: the question as typed, and the earlier turns."""

    question: str
    earlier_turns: tuple[Turn, ...] = ()


def check_where_from(
    origin: str | None, content_type: str | None, allowed_origins: Collection[str]
) -> None:
    """Refuse a question that is not from a page of the site, sent as JSON (R-038).

    `origin` and `content_type` are the request's `Origin` and `Content-Type`
    headers, or None where a header is absent. An origin is compared whole:
    another scheme, host or port is another origin.
    """
    if origin is None or origin not in allowed_origins:
        raise InvalidRequest("Questions are accepted only from the pages of the site.")
    media_type = (content_type or "").split(";", 1)[0].strip().lower()
    if media_type != "application/json":
        raise InvalidRequest("A question must be sent as application/json.")


def parse(body: bytes) -> Question:
    """The question and earlier turns of a request body, or `InvalidRequest` (R-011)."""
    try:
        sent = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, ValueError, RecursionError):
        # RecursionError: a body nested too deeply for Python's JSON reader.
        raise InvalidRequest("The request body is not JSON.") from None
    if not isinstance(sent, dict):
        raise InvalidRequest("The request body must be a JSON object.")
    if not set(sent) <= _FIELDS:
        raise InvalidRequest("The request holds a field that is not known.")

    question = sent.get("question")
    if not isinstance(question, str):
        raise InvalidRequest("The request must hold a question, as text.")
    if not question.strip():
        raise InvalidRequest("The question is empty.")
    if len(question) > MAX_QUESTION_CHARS:
        raise InvalidRequest(f"A question may be at most {MAX_QUESTION_CHARS} characters long.")

    return Question(question=question, earlier_turns=_turns(sent.get("earlier_turns", [])))


def _turns(sent: object) -> tuple[Turn, ...]:
    if not isinstance(sent, list):
        raise InvalidRequest("The earlier turns must be a list.")
    if len(sent) > MAX_TURNS:
        raise InvalidRequest(f"A request may hold at most {MAX_TURNS} earlier turns.")
    turns = []
    for turn in sent:
        if not isinstance(turn, dict) or set(turn) != _TURN_FIELDS:
            raise InvalidRequest("An earlier turn must hold a role and a text, and nothing else.")
        role, text = turn["role"], turn["text"]
        if role not in _ROLES or not isinstance(role, str):
            raise InvalidRequest('The role of an earlier turn is "visitor" or "assistant".')
        if not isinstance(text, str):
            raise InvalidRequest("The text of an earlier turn must be text.")
        turns.append(Turn(role=role, text=text))
    if sum(len(turn.text) for turn in turns) > MAX_TURNS_CHARS:
        raise InvalidRequest(
            f"The earlier turns may be at most {MAX_TURNS_CHARS:,} characters long together."
        )
    return tuple(turns)
