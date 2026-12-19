"""The fake of C-007 for ``doc-intake``'s build and CI (R-089, C007-20).

It needs no Odoo, no key and no network. It is the real ``Service``, with
its checks, keys, ceiling and answers, over an in-memory database instead
of Odoo, so the fake and the backend answer alike by construction; the
contract tests run C-007's examples against both.

Its database holds the contract's example records, and invented ones:

- vendors 7, "Example Supplies Ltd", VAT ``XX123456789``, and 8, "Sample
  Office Goods BV", VAT ``XX987654321``;
- purchase taxes 3, "Purchase 20%", and 4, "Purchase 9%", not included in
  price, and 5, "Purchase 21% incl.", included in price and so never
  listed (C007-6, C007-11);
- currencies EUR and USD, with 2 decimal places.

Tax is rounded per line, as in ``di_demo`` (C-008, C008-9).

Each refusal code for a documented input (C007-20):

| Code | Input |
| --- | --- |
| ``vendor_unknown`` | ``vendor_id`` other than 7 or 8 |
| ``tax_unknown`` | a tax id other than 3 or 4, such as 5 |
| ``currency_inactive`` | ``currency`` other than EUR or USD |
| ``validation_error`` | ``bill_reference`` ``FAKE-VALIDATION-ERROR`` |
| ``period_limit`` | ``bill_reference`` ``FAKE-PERIOD-LIMIT`` |
| ``not_approved`` | no ``acceptance``, or one missing a field |
| ``duplicate_key`` | a key sent again with other content |
| ``timeout`` | ``bill_reference`` ``FAKE-TIMEOUT`` (see below) |
| ``odoo_unreachable`` | ``bill_reference`` ``FAKE-ODOO-UNREACHABLE`` |
| ``invalid_request`` | any request that breaks C-007's shapes |

With ``FAKE-TIMEOUT`` the bill is made but the answer is ``timeout``; the
retry with the same key returns the bill, with ``created: false``.

``intake_status`` answers Odoo reachable, the next nightly reset at 03:00
UTC and no early reset. Keys live in memory until the process ends.

Served over MCP (task T-11), the way the backend serves ``/mcp``, on
loopback only and with no key::

    python -m odoo_copilot.c007.fake --port 8077

Its address is then ``http://127.0.0.1:8077/mcp``. In Python, ``fake()`` is
the service and ``app(fake())`` the ASGI app.
"""

from __future__ import annotations

import argparse
import copy
import threading
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from ..odoo import OdooError
from .checks import Bill
from .service import PERIOD_LIMIT, Service, Stored, money, quantity

MARKER = "f" * 32 + ".fake"
VALIDATION_ERROR = "FAKE-VALIDATION-ERROR"
PERIOD_FULL = "FAKE-PERIOD-LIMIT"
TIMEOUT = "FAKE-TIMEOUT"
UNREACHABLE = "FAKE-ODOO-UNREACHABLE"

VENDORS = (
    {"id": 7, "name": "Example Supplies Ltd", "vat": "XX123456789"},
    {"id": 8, "name": "Sample Office Goods BV", "vat": "XX987654321"},
)
TAXES = (
    {"id": 3, "name": "Purchase 20%", "rate": "20.00", "price_include": False},
    {"id": 4, "name": "Purchase 9%", "rate": "9.00", "price_include": False},
    {"id": 5, "name": "Purchase 21% incl.", "rate": "21.00", "price_include": True},
)
CURRENCIES = (
    {"id": 1, "code": "EUR", "decimals": 2},
    {"id": 2, "code": "USD", "decimals": 2},
)


def _round(value: Decimal, decimals: int) -> Decimal:
    return value.quantize(Decimal(1).scaleb(-decimals), rounding=ROUND_HALF_UP)


class MemoryBackend:
    """``di_demo`` in memory: the records above and the bills made."""

    def __init__(self, first_bill_id: int = 123) -> None:
        self.bills: dict[int, dict[str, Any]] = {}
        self._next = first_bill_id
        self._lock = threading.Lock()

    def marker(self) -> str | None:
        return MARKER

    def vendors(self) -> list[dict[str, Any]]:
        return [dict(v) for v in VENDORS]

    def taxes(self) -> list[dict[str, Any]]:
        return [dict(t) for t in TAXES]

    def currencies(self) -> list[dict[str, Any]]:
        return [dict(c) for c in CURRENCIES]

    def create_bill(self, bill: Bill, currency_id: int) -> int:
        if bill.bill_reference == VALIDATION_ERROR:
            raise OdooError("validation_error", "The bill date must not be after the due date.")
        if bill.bill_reference == UNREACHABLE:
            raise OdooError("odoo_unreachable")
        with self._lock:
            bill_id = self._next
            self._next += 1
            self.bills[bill_id] = {"bill": bill, "currency_id": currency_id}
        if (
            bill.bill_reference == TIMEOUT
            and len(
                [
                    b
                    for b in self.bills.values()
                    if b["bill"].idempotency_key == bill.idempotency_key
                ]
            )
            == 1
        ):
            raise OdooError("timeout")  # made, but the answer was lost
        return bill_id

    def read_bill(self, bill_id: int, decimals: int) -> dict[str, Any]:
        made = self.bills[bill_id]
        bill: Bill = made["bill"]
        rates = {t["id"]: Decimal(t["rate"]) for t in TAXES}
        lines, untaxed, tax = [], Decimal(0), Decimal(0)
        for line in bill.lines:
            subtotal = _round(line.quantity * line.unit_price, decimals)
            untaxed += subtotal
            tax += sum(
                (_round(subtotal * rates[t] / 100, decimals) for t in line.tax_ids), Decimal(0)
            )
            lines.append(
                {
                    "description": line.description,
                    "quantity": quantity(line.quantity),
                    "unit_price": money(line.unit_price, 2),
                    "tax_ids": sorted(line.tax_ids),
                    "subtotal": money(subtotal, decimals),
                }
            )
        vendor = next(v for v in VENDORS if v["id"] == bill.vendor_id)
        currency = next(c for c in CURRENCIES if c["id"] == made["currency_id"])
        return {
            "id": bill_id,
            "state": "draft",
            "vendor_id": vendor["id"],
            "vendor_name": vendor["name"],
            "bill_reference": bill.bill_reference,
            "bill_date": bill.bill_date.isoformat(),
            # Without a due date, the vendor's terms: 30 days in the fake.
            "due_date": (
                bill.due_date or bill.bill_date.fromordinal(bill.bill_date.toordinal() + 30)
            ).isoformat(),
            "currency": currency["code"],
            "source_document": bill.source_document,
            "lines": lines,
            "computed_totals": {
                "untaxed": money(untaxed, decimals),
                "tax": money(tax, decimals),
                "total": money(untaxed + tax, decimals),
            },
        }

    def find_unclaimed(self, bill: Bill, since: datetime, claimed: set[int]) -> int | None:
        for bill_id, made in sorted(self.bills.items()):
            other: Bill = made["bill"]
            if bill_id not in claimed and other.content_hash == bill.content_hash:
                return bill_id
        return None


class MemoryKeys:
    """C007-15's keys in memory, by reset."""

    def __init__(self) -> None:
        self._keys: dict[tuple[str, str], Stored] = {}
        self._lock = threading.Lock()

    def forget_other(self, reset_id: str) -> None:
        with self._lock:
            for k in [k for k in self._keys if k[0] != reset_id]:
                del self._keys[k]

    def get(self, key: str, reset_id: str) -> Stored | None:
        with self._lock:
            return copy.deepcopy(self._keys.get((reset_id, key)))

    def begin(self, key: str, reset_id: str, content_hash: str, now: datetime) -> None:
        with self._lock:
            self._keys[(reset_id, key)] = Stored(content_hash, now)

    def claim(self, key: str, reset_id: str, bill_id: int) -> bool:
        with self._lock:
            held = any(s.bill_id == bill_id for k, s in self._keys.items() if k[0] == reset_id)
            old = self._keys.get((reset_id, key))
            if old is None or (held and old.bill_id != bill_id):
                return False
            self._keys[(reset_id, key)] = Stored(old.content_hash, old.started_at, bill_id)
            return True

    def settle(self, key: str, reset_id: str, bill_id: int, result: dict[str, Any]) -> None:
        with self._lock:
            old = self._keys[(reset_id, key)]
            self._keys[(reset_id, key)] = Stored(
                old.content_hash, old.started_at, bill_id, copy.deepcopy(result)
            )

    def drop(self, key: str, reset_id: str) -> None:
        with self._lock:
            self._keys.pop((reset_id, key), None)

    def count(self, reset_id: str) -> int:
        with self._lock:
            return sum(1 for k in self._keys if k[0] == reset_id)

    def claimed(self, reset_id: str) -> set[int]:
        with self._lock:
            return {
                s.bill_id
                for k, s in self._keys.items()
                if k[0] == reset_id and s.bill_id is not None
            }


class FakeService(Service):
    def _period_full(self, bill: Bill, reset_id: str) -> bool:
        return bill.bill_reference == PERIOD_FULL or super()._period_full(bill, reset_id)


def fake(**options: Any) -> FakeService:
    """The fake: ``fake().call(tool, arguments)`` answers as C-007 says."""
    options.setdefault("clock", lambda: datetime.now(UTC))
    return FakeService(MemoryBackend(), MemoryKeys(), **options)


def app(service: Service):
    """The fake served at ``/mcp`` with no key, every call as ``doc-intake``
    (C007-20)."""
    from .. import http, mcpserver
    from ..keys import INTAKE, Consumer

    return http.app(mcpserver.build(intake=service), keys=None, open_as=Consumer(INTAKE))


def parse_arguments(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="python -m odoo_copilot.c007.fake",
        description="C-007's fake MCP server, on 127.0.0.1, with no key (C007-20).",
    )
    parser.add_argument("--host", default="127.0.0.1", choices=["127.0.0.1"])
    parser.add_argument("--port", type=int, default=8077)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    import uvicorn

    options = parse_arguments(argv)
    service = fake()
    try:
        uvicorn.run(app(service), host=options.host, port=options.port, log_level="warning")
    finally:
        service.close()


__all__ = ["PERIOD_LIMIT", "app", "fake", "FakeService", "MemoryBackend", "MemoryKeys", "main"]


if __name__ == "__main__":
    main()
