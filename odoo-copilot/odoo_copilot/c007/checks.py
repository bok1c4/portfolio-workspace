"""The shapes of C-007's requests, checked before anything reaches Odoo
(C007-9, C007-10, C007-14; R-086, R-091 as amended by S-1).

A request that breaks a shape is refused with ``invalid_request``; one whose
``acceptance`` is missing or incomplete with ``not_approved``. Neither
reaches Odoo. A message names the field, never echoes the value.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Any

TOOLS = (
    "lookup_vendors",
    "lookup_purchase_taxes",
    "lookup_currencies",
    "intake_status",
    "create_draft_vendor_bill",
)

# C007-14, in its order.
CODES = frozenset(
    {
        "vendor_unknown",
        "tax_unknown",
        "currency_inactive",
        "validation_error",
        "period_limit",
        "not_approved",
        "duplicate_key",
        "timeout",
        "odoo_unreachable",
        "invalid_request",
    }
)

MAX_LINES = 50
_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
_TIME = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")
_CURRENCY = re.compile(r"[A-Z]{3}")
# A quantity or unit price: at most 2 places (C-008's settings). An amount:
# any places here, checked against the currency's once it is known.
_TWO_PLACES = re.compile(r"-?\d{1,12}(?:\.\d{1,2})?")
_AMOUNT = re.compile(r"-?\d{1,15}(?:\.\d{1,6})?")

_BILL_FIELDS = {
    "idempotency_key",
    "acceptance",
    "source_document",
    "vendor_id",
    "bill_reference",
    "bill_date",
    "due_date",
    "currency",
    "lines",
    "stated_totals",
}
_REQUIRED = _BILL_FIELDS - {"due_date", "stated_totals"}
_LINE_FIELDS = {"description", "quantity", "unit_price", "tax_ids"}
_TOTALS = ("untaxed", "tax", "total")


class Refusal(Exception):
    """A C-007 refusal: ``{"ok": false, "code": ..., "message": ...}``."""

    def __init__(self, code: str, message: str) -> None:
        assert code in CODES, code
        super().__init__(code)
        self.code = code
        self.message = message

    def result(self) -> dict[str, Any]:
        return {"ok": False, "code": self.code, "message": self.message}


def _invalid(message: str) -> Refusal:
    return Refusal("invalid_request", message)


@dataclass(frozen=True)
class Line:
    description: str
    quantity: Decimal
    unit_price: Decimal
    tax_ids: tuple[int, ...]


@dataclass(frozen=True)
class Bill:
    """A checked ``create_draft_vendor_bill`` request."""

    idempotency_key: str
    review_item: str
    source_document: str
    vendor_id: int
    bill_reference: str
    bill_date: date
    due_date: date | None
    currency: str
    lines: tuple[Line, ...]
    stated_totals: dict[str, str] | None
    content_hash: str

    @property
    def tax_ids(self) -> set[int]:
        return {t for line in self.lines for t in line.tax_ids}


def _text(value: Any, name: str, longest: int) -> str:
    if not isinstance(value, str) or not value.strip():
        raise _invalid(f"`{name}` must be non-empty text.")
    if len(value) > longest:
        raise _invalid(f"`{name}` is longer than {longest} characters.")
    return value


def _date(value: Any, name: str) -> date:
    if not isinstance(value, str) or not _DATE.fullmatch(value):
        raise _invalid(f"`{name}` must be a date, YYYY-MM-DD.")
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise _invalid(f"`{name}` is not a date in the calendar.") from None


def _id(value: Any, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise _invalid(f"`{name}` must be a positive whole number.")
    return value


def _decimal(value: Any, name: str, pattern: re.Pattern[str], what: str) -> Decimal:
    if not isinstance(value, str) or not pattern.fullmatch(value):
        raise _invalid(f"`{name}` must be {what}, written as a string.")
    return Decimal(value)


def _accepted(arguments: Mapping[str, Any]) -> str:
    """C007-10: the reviewer's acceptance, as a role, the review item and
    the time. Anything less is ``not_approved``."""
    acceptance = arguments.get("acceptance")
    refused = Refusal(
        "not_approved",
        "The request carries no complete acceptance: a role, the review item and the time.",
    )
    if not isinstance(acceptance, Mapping) or set(acceptance) != {
        "role",
        "review_item",
        "accepted_at",
    }:
        raise refused
    if acceptance["role"] != "demo_visitor":
        raise refused
    item = acceptance["review_item"]
    if not isinstance(item, str) or not item.strip():
        raise refused
    at = acceptance["accepted_at"]
    if not isinstance(at, str) or not _TIME.fullmatch(at):
        raise refused
    try:
        datetime.strptime(at, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        raise refused from None
    return item


def content_hash(arguments: Mapping[str, Any]) -> str:
    """C007-15: "same content" is every argument but ``accepted_at``."""
    content = {k: v for k, v in arguments.items() if k != "acceptance"}
    acceptance = arguments.get("acceptance")
    if isinstance(acceptance, Mapping):
        content["acceptance"] = {k: v for k, v in acceptance.items() if k != "accepted_at"}
    text = json.dumps(content, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(text.encode()).hexdigest()


def bill(arguments: Any) -> Bill:
    """Check a ``create_draft_vendor_bill`` request. Raises ``Refusal``."""
    if not isinstance(arguments, Mapping):
        raise _invalid("The arguments must be an object.")
    review_item = _accepted(arguments)
    unknown = set(arguments) - _BILL_FIELDS
    if unknown:
        raise _invalid(f"Unknown argument `{sorted(unknown)[0]}`.")
    missing = _REQUIRED - set(arguments)
    if missing:
        raise _invalid(f"`{sorted(missing)[0]}` is missing.")
    key = _text(arguments["idempotency_key"], "idempotency_key", 64)
    if key != review_item:
        raise _invalid("`idempotency_key` must equal `acceptance.review_item`.")
    currency = arguments["currency"]
    if not isinstance(currency, str) or not _CURRENCY.fullmatch(currency):
        raise _invalid("`currency` must be a three-letter ISO 4217 code.")
    lines = arguments["lines"]
    if not isinstance(lines, list) or not 1 <= len(lines) <= MAX_LINES:
        raise _invalid(f"`lines` must be a list of 1 to {MAX_LINES} lines.")
    checked = []
    for number, line in enumerate(lines, start=1):
        where = f"lines[{number}]"
        if not isinstance(line, Mapping) or set(line) != _LINE_FIELDS:
            raise _invalid(f"`{where}` must have exactly {', '.join(sorted(_LINE_FIELDS))}.")
        taxes = line["tax_ids"]
        if not isinstance(taxes, list):
            raise _invalid(f"`{where}.tax_ids` must be a list of tax ids.")
        checked.append(
            Line(
                description=_text(line["description"], f"{where}.description", 200),
                quantity=_decimal(line["quantity"], f"{where}.quantity", _TWO_PLACES, "a quantity"),
                unit_price=_decimal(
                    line["unit_price"], f"{where}.unit_price", _TWO_PLACES, "a unit price"
                ),
                tax_ids=tuple(dict.fromkeys(_id(t, f"{where}.tax_ids") for t in taxes)),
            )
        )
    stated = arguments.get("stated_totals")
    if stated is not None:
        if not isinstance(stated, Mapping) or set(stated) != set(_TOTALS):
            raise _invalid("`stated_totals` must have exactly untaxed, tax and total.")
        for name in _TOTALS:
            _decimal(stated[name], f"stated_totals.{name}", _AMOUNT, "an amount")
        stated = {name: stated[name] for name in _TOTALS}
    due = arguments.get("due_date")
    return Bill(
        idempotency_key=key,
        review_item=review_item,
        source_document=_text(arguments["source_document"], "source_document", 64),
        vendor_id=_id(arguments["vendor_id"], "vendor_id"),
        bill_reference=_text(arguments["bill_reference"], "bill_reference", 64),
        bill_date=_date(arguments["bill_date"], "bill_date"),
        due_date=None if due is None else _date(due, "due_date"),
        currency=currency,
        lines=tuple(checked),
        stated_totals=stated,
        content_hash=content_hash(arguments),
    )


def places_match(bill_: Bill, decimals: int) -> None:
    """An amount has as many places as the currency uses (C-007, "Amount")."""
    for name, value in (bill_.stated_totals or {}).items():
        places = len(value.partition(".")[2])
        if places != decimals:
            raise _invalid(
                f"`stated_totals.{name}` must have {decimals} decimal places for {bill_.currency}."
            )


def lookup_vendors(arguments: Any) -> tuple[str | None, str | None]:
    """C007-5's optional ``vat`` and ``name``."""
    if not isinstance(arguments, Mapping) or not set(arguments) <= {"vat", "name"}:
        raise _invalid("`lookup_vendors` takes only `vat` and `name`.")
    found = []
    for name in ("vat", "name"):
        value = arguments.get(name)
        if value is not None:
            _text(value, name, 200)
        found.append(value)
    return found[0], found[1]


def no_arguments(tool: str, arguments: Any) -> None:
    """C007-6 to C007-8 take none. No argument can name another database
    (C007-4)."""
    if arguments not in (None, {}) and not (isinstance(arguments, Mapping) and not arguments):
        raise _invalid(f"`{tool}` takes no arguments.")
