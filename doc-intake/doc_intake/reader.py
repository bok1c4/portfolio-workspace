"""One read of a document: its page images to the image model, its answer
to an extraction (SPEC.md R-010 to R-018, R-055, R-065; ADR-0001).

A read is one question of the visitor (R-017): one `question()` of
platform's library, with at most two counted calls, the second only when
the first answer is not in the expected form and enough of the read's two
minutes is left. The model only reads. Its answer gives, for every field,
the text as printed and whether it was `read`, `unreadable` or `missing`;
turning that text into values, and the flags, is `normalise` and `checks`
(design task T-05).

Every read ends in one outcome of `OUTCOMES` (R-016). An eval run asks for
the library's refusals to be passed on instead (C-005, C005-14).
"""

import json
import re
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from portfolio_platform import models

from doc_intake import documents

OUTCOMES = ("read", "limit_reached", "no_capacity", "read_failed")
HEADER_FIELDS = (
    "vendor_name",
    "vendor_vat",
    "bill_reference",
    "bill_date",
    "due_date",
    "currency",
    "untaxed",
    "tax",
    "total",
)
LINE_FIELDS = ("description", "quantity", "unit_price", "tax_rate")
STATES = ("read", "unreadable", "missing")
MAX_OUTPUT_TOKENS = 1_500
MAX_LINES = 50
DEADLINE_SECONDS = 120.0
# A call can take up to about 64 seconds (C009-26), so a second one is
# started only while it can still end within the deadline.
LAST_START_SECONDS = DEADLINE_SECONDS - 65.0

_VALUE = {
    "type": "object",
    "properties": {
        "text": {"type": ["string", "null"]},
        "state": {"type": "string", "enum": list(STATES)},
    },
    "required": ["text", "state"],
    "additionalProperties": False,
}
RESPONSE_FORMAT = {
    "type": "json_schema",
    "json_schema": {
        "name": "invoice",
        "schema": {
            "type": "object",
            "properties": {
                "fields": {
                    "type": "object",
                    "properties": {name: _VALUE for name in HEADER_FIELDS},
                    "required": list(HEADER_FIELDS),
                    "additionalProperties": False,
                },
                "lines": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {name: _VALUE for name in LINE_FIELDS},
                        "required": list(LINE_FIELDS),
                        "additionalProperties": False,
                    },
                },
            },
            "required": ["fields", "lines"],
            "additionalProperties": False,
        },
    },
}
INSTRUCTIONS = """\
You read one supplier invoice from its page images and report what it states.

For every field give {"text": ..., "state": ...}:
- "read": the invoice states the value and you can read it. "text" is the
  value exactly as printed, without changing its format.
- "unreadable": the invoice shows the value but it cannot be read. "text" is
  null. Never guess.
- "missing": the invoice does not state it. "text" is null.

Header fields: vendor_name (the supplier, not the customer), vendor_vat (the
supplier's VAT number), bill_reference (the invoice number), bill_date (the
invoice date), due_date, currency (the ISO code, such as EUR), untaxed (the
total before tax), tax (the total tax), total (the total including tax).

lines: one entry per invoice line, in the order printed, each with
description, quantity, unit_price (the price of one unit before tax) and
tax_rate (the percentage, such as 21, written as a number of percent).

Answer with the JSON object only."""


@dataclass(frozen=True)
class Value:
    text: str | None
    state: str


@dataclass(frozen=True)
class Extraction:
    document: str
    fields: dict[str, Value]
    lines: tuple[dict[str, Value], ...]


@dataclass(frozen=True)
class Read:
    outcome: str
    extraction: Extraction | None = None
    limit: str | None = None
    calls: list[dict[str, Any]] = field(default_factory=list)


class _NotInForm(ValueError):
    pass


def _value(raw: Any) -> Value:
    if not isinstance(raw, dict) or set(raw) != {"text", "state"}:
        raise _NotInForm("a value is not {text, state}")
    state, text = raw["state"], raw["text"]
    if state not in STATES:
        raise _NotInForm("unknown state")
    if state != "read":
        return Value(None, state)
    if not isinstance(text, str) or not text.strip():
        raise _NotInForm("a value read with no text")
    return Value(text.strip(), "read")


def _record(raw: Any, names: tuple[str, ...]) -> dict[str, Value]:
    if not isinstance(raw, dict) or set(raw) != set(names):
        raise _NotInForm("fields are not the expected ones")
    return {name: _value(raw[name]) for name in names}


_FENCE = re.compile(r"^```(?:json)?\s*\n(.*)\n```\s*$", re.DOTALL)


def parse(document: str, text: str | None) -> Extraction:
    """The extraction an answer gives, or `_NotInForm`."""
    if not text:
        raise _NotInForm("no answer")
    stripped = text.strip()
    fenced = _FENCE.match(stripped)
    try:
        data = json.loads(fenced.group(1) if fenced else stripped)
    except json.JSONDecodeError:
        raise _NotInForm("not JSON") from None
    if not isinstance(data, dict) or set(data) != {"fields", "lines"}:
        raise _NotInForm("not {fields, lines}")
    lines = data["lines"]
    if not isinstance(lines, list) or not 1 <= len(lines) <= MAX_LINES:
        raise _NotInForm("no lines, or too many")
    return Extraction(
        document=document,
        fields=_record(data["fields"], HEADER_FIELDS),
        lines=tuple(_record(line, LINE_FIELDS) for line in lines),
    )


def _call(answer: models.Answer) -> dict[str, Any]:
    """A call as C-005 asks an entry point to report it (C005-6)."""
    return {
        "kind": "text",
        "provider": answer.provider,
        "model": answer.model,
        "fell_back": answer.fell_back,
        "input_tokens": answer.usage.input_tokens,
        "output_tokens": answer.usage.output_tokens,
        "allowance_amount": answer.usage.allowance_amount,
        "allowance_measure": answer.usage.allowance_measure,
    }


def _messages(document: documents.Document) -> list[dict[str, Any]]:
    pages = [{"type": "image_url", "image_url": {"url": a}} for a in document.page_addresses()]
    return [
        {"role": "system", "content": INSTRUCTIONS},
        {"role": "user", "content": [{"type": "text", "text": "The invoice:"}, *pages]},
    ]


def read(
    document_id: str,
    visitor_address: str,
    *,
    open_question: Callable[[str], Any] = models.question,
    clock: Callable[[], float] = time.monotonic,
    pass_refusals: bool = False,
) -> Read:
    """Reads one document of the fixed set for one visitor.

    An id outside the fixed set raises `documents.UnknownDocument` before
    anything is sent (R-001).
    """
    document = documents.get(document_id)
    started = clock()
    calls: list[dict[str, Any]] = []
    try:
        with open_question(visitor_address) as question:
            for attempt in (1, 2):
                if attempt == 2 and clock() - started > LAST_START_SECONDS:
                    break
                answer = question.generate(
                    _messages(document),
                    response_format=RESPONSE_FORMAT,
                    max_output_tokens=MAX_OUTPUT_TOKENS,
                )
                calls.append(_call(answer))
                if clock() - started > DEADLINE_SECONDS:
                    break
                try:
                    extraction = parse(document.id, answer.text)
                except _NotInForm:
                    continue
                return Read("read", extraction=extraction, calls=calls)
    except models.LimitReached as refused:
        if pass_refusals:
            raise
        if refused.limit == "per_question":
            return Read("read_failed", calls=calls)
        return Read("limit_reached", limit=refused.limit, calls=calls)
    except models.NoCapacity:
        if pass_refusals:
            raise
        return Read("no_capacity", calls=calls)
    except models.ModelFault:
        if pass_refusals:
            raise
        return Read("read_failed", calls=calls)
    return Read("read_failed", calls=calls)
