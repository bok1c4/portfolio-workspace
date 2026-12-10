"""``di_demo`` in the fake JSON-2 server, for C-007's tests (task T-10).

It holds what the seed makes from ``doc-intake``'s data file, with the
same ids as the fake of C-007 (``odoo_copilot.c007.fake``), so the
contract's examples get the same answers from both. Next to them are
records of Odoo's own sample data, which the lookups must leave out:

- a supplier with no external id of the data file, "Altiplano Green Coffee
  Co.";
- a purchase tax of the chart of accounts, "15% (chart)";
- a tax of the data file's form that is included in price.

``account.move``'s create computes what Odoo does for a vendor bill, as far
as C-007 reads it: state draft, the due date from 30-day terms, each line's
subtotal and per-line rounded tax (C008-9). All names are invented.
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from http import HTTPStatus
from typing import Any

from fake_odoo import Database, _Error

from odoo_copilot import marker

KEY = "di-key"
MARKER = "c" * 32 + ".2026121003"
RIGHTS = frozenset(
    {"res.partner", "account.tax", "res.currency", "account.move", "account.move.line"}
)
# Set on a database to make the next create behave so: "validation" (Odoo
# refuses), "lost" (Odoo makes the bill, the answer is a 502).
FAIL = "__fail__"

_F = {
    "char": {"type": "char"},
    "int": {"type": "integer"},
    "float": {"type": "float"},
    "bool": {"type": "boolean"},
    "date": {"type": "date"},
    "datetime": {"type": "datetime"},
    "m2o": {"type": "many2one"},
    "x2m": {"type": "one2many"},
}


def _fields(**kinds: str) -> dict[str, dict[str, Any]]:
    return {name: dict(_F[kind]) for name, kind in kinds.items()}


FIELDS = {
    "res.partner": _fields(
        name="char", vat="char", supplier_rank="int", active="bool", ref="char", is_company="bool"
    ),
    "account.tax": _fields(
        name="char",
        amount="float",
        amount_type="char",
        type_tax_use="char",
        price_include="bool",
        active="bool",
    ),
    "res.currency": _fields(name="char", decimal_places="int", active="bool"),
    "account.move": _fields(
        move_type="char",
        state="char",
        partner_id="m2o",
        ref="char",
        invoice_date="date",
        invoice_date_due="date",
        invoice_payment_term_id="m2o",
        currency_id="m2o",
        invoice_origin="char",
        amount_untaxed="float",
        amount_tax="float",
        amount_total="float",
        invoice_line_ids="x2m",
        create_date="datetime",
    ),
    "account.move.line": _fields(
        name="char",
        quantity="float",
        price_unit="float",
        tax_ids="x2m",
        price_subtotal="float",
        display_type="char",
        move_id="m2o",
    ),
    "ir.model.data": _fields(module="char", name="char", model="char", res_id="int"),
}


def _external(model: str, res_id: int, name: str, module: str = "__odoo_copilot__") -> dict:
    return {"module": module, "name": name, "model": model, "res_id": res_id}


def _round(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _create_bills(database: Database, vals_list: list[dict[str, Any]]) -> list[int]:
    fail = database.records.get(FAIL)
    if fail == ["validation"]:
        database.records[FAIL] = []
        raise _Error(
            HTTPStatus.UNPROCESSABLE_ENTITY,
            "odoo.exceptions.ValidationError",
            "The due date is before the bill date. (http://10.43.0.12:8069, key di-key)",
        )
    moves = database.records.setdefault("account.move", [])
    lines = database.records.setdefault("account.move.line", [])
    partners = {p["id"]: p for p in database.records["res.partner"]}
    currencies = {c["id"]: c for c in database.records["res.currency"]}
    rates = {t["id"]: Decimal(str(t["amount"])) for t in database.records["account.tax"]}
    made = []
    for vals in vals_list:
        move_id = max((m["id"] for m in moves), default=122) + 1
        line_ids, untaxed, tax = [], Decimal(0), Decimal(0)
        for command in vals["invoice_line_ids"]:
            assert command[:2] == [0, 0], command
            line = command[2]
            [[six, _, tax_ids]] = line["tax_ids"]
            assert six == 6
            subtotal = _round(Decimal(str(line["quantity"])) * Decimal(str(line["price_unit"])))
            untaxed += subtotal
            tax += sum((_round(subtotal * rates[t] / 100) for t in tax_ids), Decimal(0))
            line_id = max((x["id"] for x in lines), default=1000) + 1
            lines.append(
                {
                    "id": line_id,
                    "name": line["name"],
                    "quantity": line["quantity"],
                    "price_unit": line["price_unit"],
                    "tax_ids": list(tax_ids),
                    "price_subtotal": float(subtotal),
                    "display_type": "product",
                    "move_id": [move_id, "Draft"],
                }
            )
            line_ids.append(line_id)
        bill_date = date.fromisoformat(vals["invoice_date"])
        partner = partners[vals["partner_id"]]
        currency = currencies[vals["currency_id"]]
        moves.append(
            {
                "id": move_id,
                "move_type": vals["move_type"],
                "state": "draft",
                "partner_id": [partner["id"], partner["name"]],
                "ref": vals["ref"],
                "invoice_date": vals["invoice_date"],
                "invoice_date_due": vals.get("invoice_date_due")
                or (bill_date + timedelta(days=30)).isoformat(),
                "currency_id": [currency["id"], currency["name"]],
                "invoice_origin": vals["invoice_origin"],
                "amount_untaxed": float(untaxed),
                "amount_tax": float(tax),
                "amount_total": float(untaxed + tax),
                "invoice_line_ids": line_ids,
                "create_date": "2026-12-10 12:00:00",
            }
        )
        made.append(move_id)
    if fail == ["lost"]:
        database.records[FAIL] = []
        raise _Error(HTTPStatus.BAD_GATEWAY, "werkzeug.exceptions.BadGateway", "lost")
    return made


def database(marker_value: str | None = MARKER) -> Database:
    partners = [
        {"id": 1, "name": "Altiplano Green Coffee Co.", "vat": "XX555", "supplier_rank": 3},
        {"id": 7, "name": "Example Supplies Ltd", "vat": "XX123456789", "supplier_rank": 1},
        {"id": 8, "name": "Sample Office Goods BV", "vat": "XX987654321", "supplier_rank": 1},
        {"id": 9, "name": "Reset marker", "vat": False, "supplier_rank": 0, "active": False},
    ]
    for p in partners:
        p.setdefault("active", True)
        p.setdefault("is_company", True)
        p["ref"] = marker_value if p["id"] == 9 else False
    taxes = [
        {"id": 2, "name": "15% (chart)", "amount": 15.0},
        {"id": 3, "name": "Purchase 20%", "amount": 20.0},
        {"id": 4, "name": "Purchase 9%", "amount": 9.0},
        {"id": 5, "name": "Purchase 21% incl.", "amount": 21.0, "price_include": True},
    ]
    for t in taxes:
        t.update(amount_type="percent", type_tax_use="purchase", active=True)
        t.setdefault("price_include", False)
    model_data = [
        _external("res.partner", 7, "di_vendor_example_supplies"),
        _external("res.partner", 8, "di_vendor_sample_office"),
        _external("res.partner", 1, "res_partner_altiplano", module="base"),
        _external("account.tax", 2, "purchase_tax_15", module="account"),
        _external("account.tax", 3, "di_tax_purchase_20"),
        _external("account.tax", 4, "di_tax_purchase_9"),
        _external("account.tax", 5, "di_tax_purchase_21_incl"),
    ]
    if marker_value is not None:
        model_data.append(_external("res.partner", 9, marker.NAME, module=marker.MODULE))
    for number, row in enumerate(model_data, start=1):
        row["id"] = number
    return Database(
        keys={KEY: RIGHTS},
        fields=FIELDS,
        records={
            "res.partner": partners,
            "account.tax": taxes,
            "res.currency": [
                {"id": 1, "name": "EUR", "decimal_places": 2, "active": True},
                {"id": 2, "name": "USD", "decimal_places": 2, "active": True},
                {"id": 3, "name": "GBP", "decimal_places": 2, "active": False},
            ],
            "ir.model.data": model_data,
            FAIL: [],
        },
        creates={"account.move": _create_bills},
    )


def set_marker(db: Database, value: str) -> None:
    for p in db.records["res.partner"]:
        if p["id"] == 9:
            p["ref"] = value


def bills(db: Database) -> list[dict[str, Any]]:
    return db.records.get("account.move", [])
