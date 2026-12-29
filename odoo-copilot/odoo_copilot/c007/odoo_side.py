"""C-007's backend over Odoo 20.0's JSON-2 API, in ``di_demo`` (R-080,
R-081, R-084, R-085; C-008, C008-9).

- **Only the data file's records.** ``di_demo`` is a copy of the template,
  which holds Odoo's sample data, so its vendors and purchase taxes include
  Odoo's own. The lookups keep only the records the seed made from
  ``doc-intake``'s data file, known by their external ids
  (``__odoo_copilot__.di_vendor_<key>``, ``__odoo_copilot__.di_tax_<key>``;
  seed/intake.py). Those ids stay across resets (R-093, C007-19).
- **A draft vendor bill** is ``account.move`` with ``move_type``
  ``in_invoice``. The source document is stored in ``invoice_origin``
  (R-085); the supplier's invoice number in ``ref``. A given due date sets
  ``invoice_date_due`` and clears the payment terms, which would otherwise
  compute it.
- **Values as Odoo holds them** (R-084): the bill is read back after the
  create, and its totals are Odoo's own computed amounts.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from .. import marker
from ..odoo import OdooClient
from ..seed.plan import NAMESPACE
from .checks import Bill
from .service import money, quantity

VENDOR_PREFIX = f"{NAMESPACE}.di_vendor_"
TAX_PREFIX = f"{NAMESPACE}.di_tax_"
# A bill found again after a lost answer was made at most this long before
# the key's first try was stored (clocks of the backend and Odoo).
_CLOCK_SLACK = timedelta(minutes=2)


def _ours(client: OdooClient, model: str, ids: list[int], prefix: str) -> set[int]:
    if not ids:
        return set()
    external = client.call(model, "get_external_id", ids=ids)
    return {i for i in ids if str(external.get(str(i), "")).startswith(prefix)}


def _many2one(value: Any) -> tuple[int | None, str | None]:
    if isinstance(value, list) and len(value) == 2:
        return value[0], value[1]
    return None, None


def _date(value: Any) -> str | None:
    return value if isinstance(value, str) and value else None


class OdooBackend:
    def __init__(self, client: OdooClient) -> None:
        self._client = client
        self._marker_id: int | None = None

    def marker(self) -> str | None:
        if self._marker_id is None:
            self._marker_id = marker.find(self._client)
        return marker.read(self._client, self._marker_id)

    def vendors(self) -> list[dict[str, Any]]:
        rows = self._client.call(
            "res.partner",
            "search_read",
            domain=[["supplier_rank", ">", 0]],
            fields=["name", "vat"],
            order="id",
        )
        ours = _ours(self._client, "res.partner", [r["id"] for r in rows], VENDOR_PREFIX)
        return [
            {"id": r["id"], "name": r["name"], "vat": r["vat"] or None}
            for r in rows
            if r["id"] in ours
        ]

    def taxes(self) -> list[dict[str, Any]]:
        rows = self._client.call(
            "account.tax",
            "search_read",
            domain=[["type_tax_use", "=", "purchase"], ["amount_type", "=", "percent"]],
            fields=["name", "amount", "price_include"],
            order="id",
        )
        ours = _ours(self._client, "account.tax", [r["id"] for r in rows], TAX_PREFIX)
        return [
            {
                "id": r["id"],
                "name": r["name"],
                "rate": r["amount"],
                "price_include": bool(r["price_include"]),
            }
            for r in rows
            if r["id"] in ours
        ]

    def currencies(self) -> list[dict[str, Any]]:
        rows = self._client.call(
            "res.currency",
            "search_read",
            domain=[],
            fields=["name", "decimal_places"],
            order="name",
        )
        return [{"id": r["id"], "code": r["name"], "decimals": r["decimal_places"]} for r in rows]

    def create_bill(self, bill: Bill, currency_id: int) -> int:
        values: dict[str, Any] = {
            "move_type": "in_invoice",
            "partner_id": bill.vendor_id,
            "ref": bill.bill_reference,
            "invoice_date": bill.bill_date.isoformat(),
            "currency_id": currency_id,
            "invoice_origin": bill.source_document,
            "invoice_line_ids": [
                [
                    0,
                    0,
                    {
                        "name": line.description,
                        "quantity": float(line.quantity),
                        "price_unit": float(line.unit_price),
                        "tax_ids": [[6, 0, list(line.tax_ids)]],
                    },
                ]
                for line in bill.lines
            ],
        }
        if bill.due_date is not None:
            values["invoice_payment_term_id"] = False
            values["invoice_date_due"] = bill.due_date.isoformat()
        made = self._client.call("account.move", "create", vals_list=[values])
        return made[0]

    def read_bill(self, bill_id: int, decimals: int) -> dict[str, Any]:
        [move] = self._client.call(
            "account.move",
            "read",
            ids=[bill_id],
            fields=[
                "state",
                "partner_id",
                "ref",
                "invoice_date",
                "invoice_date_due",
                "currency_id",
                "invoice_origin",
                "amount_untaxed",
                "amount_tax",
                "amount_total",
                "invoice_line_ids",
            ],
        )
        lines = self._client.call(
            "account.move.line",
            "read",
            ids=move["invoice_line_ids"],
            fields=["name", "quantity", "price_unit", "tax_ids", "price_subtotal", "display_type"],
        )
        vendor_id, vendor_name = _many2one(move["partner_id"])
        _, currency = _many2one(move["currency_id"])
        return {
            "id": move["id"],
            "state": move["state"],
            "vendor_id": vendor_id,
            "vendor_name": vendor_name,
            "bill_reference": move["ref"] or None,
            "bill_date": _date(move["invoice_date"]),
            "due_date": _date(move["invoice_date_due"]),
            "currency": currency,
            "source_document": move["invoice_origin"] or None,
            "lines": [
                {
                    "description": line["name"] or "",
                    "quantity": quantity(line["quantity"]),
                    "unit_price": money(line["price_unit"], 2),
                    "tax_ids": sorted(line["tax_ids"]),
                    "subtotal": money(line["price_subtotal"], decimals),
                }
                for line in sorted(lines, key=lambda x: x["id"])
                if line.get("display_type") in (None, False, "product")
            ],
            "computed_totals": {
                "untaxed": money(move["amount_untaxed"], decimals),
                "tax": money(move["amount_tax"], decimals),
                "total": money(move["amount_total"], decimals),
            },
        }

    def find_unclaimed(self, bill: Bill, since: datetime, claimed: set[int]) -> int | None:
        """A bill of exactly this request, made since ``since``, not held by
        another key: the one a lost answer made."""
        after = (since - _CLOCK_SLACK).astimezone(UTC).strftime("%Y-%m-%d %H:%M:%S")
        ids = self._client.call(
            "account.move",
            "search",
            domain=[
                ["move_type", "=", "in_invoice"],
                ["partner_id", "=", bill.vendor_id],
                ["ref", "=", bill.bill_reference],
                ["invoice_origin", "=", bill.source_document],
                ["invoice_date", "=", bill.bill_date.isoformat()],
                ["create_date", ">=", after],
            ],
            order="id",
        )
        for bill_id in ids:
            if bill_id not in claimed and self._same_lines(bill, bill_id):
                return bill_id
        return None

    def _same_lines(self, bill: Bill, bill_id: int) -> bool:
        [move] = self._client.call(
            "account.move", "read", ids=[bill_id], fields=["invoice_line_ids"]
        )
        lines = self._client.call(
            "account.move.line",
            "read",
            ids=move["invoice_line_ids"],
            fields=["name", "quantity", "price_unit", "tax_ids", "display_type"],
        )
        found = sorted(
            (
                line["name"],
                quantity(line["quantity"]),
                money(line["price_unit"], 2),
                tuple(sorted(line["tax_ids"])),
            )
            for line in lines
            if line.get("display_type") in (None, False, "product")
        )
        asked = sorted(
            (
                line.description,
                quantity(line.quantity),
                money(line.unit_price, 2),
                tuple(sorted(line.tax_ids)),
            )
            for line in bill.lines
        )
        return found == asked
