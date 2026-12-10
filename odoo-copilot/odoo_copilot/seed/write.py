"""Write the seed into Odoo through JSON-2, as the seed user (step 3 of the
reset; docs/design.md, "The reset job and the seed generator"; R-114 as
amended by S-4).

Every record with an external id is created by ``load``, Odoo's import,
which sets the id in the namespace ``__odoo_copilot__`` (R-093). Workflows
go through Odoo's own public methods: ``action_confirm``,
``button_confirm``, ``button_validate``, the invoicing and payment wizards
and ``action_post``. Their dates are then written back to the plan's,
because confirming sets "now" (R-061). Money goes out as decimal text from
whole cents, so no float rounding reaches a total (C-008, C008-9).

Checked against Odoo 20.0 (image digest in STATUS.md) on 2026-12-09, with a
throwaway seed user and key (OQ-039). The seed user needs the managers of
sales, purchase, inventory and invoicing, and also "Products / Create"
(``product.group_product_manager``), which C-008's list lacks.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from datetime import date
from typing import Any

from ..odoo import OdooClient
from . import intake as intake_file
from . import plan as seed_plan


class SeedError(RuntimeError):
    """Odoo refused part of the seed. The message holds Odoo's own words about
    synthetic data only."""


def _money(cents: int) -> str:
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}{cents // 100}.{cents % 100:02d}"


def _datetime(day: date, hour: int = 10) -> str:
    return f"{day.isoformat()} {hour:02d}:00:00"


def _load(client: OdooClient, model: str, fields: list[str], rows: list[list[str]]) -> list[int]:
    if not rows:
        return []
    result = client.call(model, "load", fields=fields, data=rows)
    errors = [m for m in result.get("messages", []) if m.get("type") == "error"]
    if errors or not result.get("ids"):
        first = errors[0].get("message", "") if errors else "no ids returned"
        raise SeedError(f"{model}: {len(errors) or 1} row(s) refused: {first[:300]}")
    return list(result["ids"])


def _write_grouped(client: OdooClient, model: str, values: dict[int, dict[str, Any]]) -> None:
    """Write each record's values, one call per distinct set of values."""
    groups: dict[tuple, list[int]] = defaultdict(list)
    for record_id, vals in values.items():
        groups[tuple(sorted(vals.items()))].append(record_id)
    for key, ids in groups.items():
        client.call(model, "write", ids=sorted(ids), vals=dict(key))


def _validate_pickings(client: OdooClient, picking_ids: list[int], done: dict[int, date]) -> None:
    """Set every move's quantity to its demand, validate, and date them."""
    if not picking_ids:
        return
    moves = client.call(
        "stock.move",
        "search_read",
        domain=[["picking_id", "in", picking_ids]],
        fields=["product_uom_qty"],
    )
    _write_grouped(
        client,
        "stock.move",
        {m["id"]: {"quantity": m["product_uom_qty"], "picked": True} for m in moves},
    )
    answer = client.call(
        "stock.picking", "button_validate", ids=picking_ids, context={"skip_backorder": True}
    )
    if answer is not True:
        raise SeedError("stock.picking: validation asked for a wizard")
    _write_grouped(
        client,
        "stock.picking",
        {pid: {"date_done": _datetime(day, 9)} for pid, day in done.items()},
    )


def _partners(client: OdooClient, partners: Iterable[seed_plan.Partner]) -> None:
    _load(
        client,
        "res.partner",
        [
            "id",
            "name",
            "is_company",
            "email",
            "city",
            "country_id/id",
            "customer_rank",
            "supplier_rank",
        ],
        [
            [
                p.xml_id,
                p.name,
                "1" if p.is_company else "0",
                p.email,
                p.city,
                f"base.{p.country_code.lower()}",
                "1" if p.customer else "0",
                "1" if p.supplier else "0",
            ]
            for p in partners
        ],
    )


def _products(client: OdooClient, products: tuple[seed_plan.Product, ...]) -> dict[str, int]:
    """Load the products; return each one's variant id by its external id.

    Variants are found through the templates ``load`` returned, never by
    internal reference across the database, which also holds Odoo's sample
    products.
    """
    template_ids = _load(
        client,
        "product.template",
        ["id", "name", "default_code", "type", "is_storable", "list_price", "standard_price"],
        [
            [
                p.xml_id,
                p.name,
                p.default_code,
                "consu" if p.is_storable else "service",
                "1" if p.is_storable else "0",
                _money(p.list_price_cents),
                _money(p.standard_price_cents),
            ]
            for p in products
        ],
    )
    if len(template_ids) != len(products):
        raise SeedError(f"product.template: {len(template_ids)} ids for {len(products)} products")
    rows = client.call("product.template", "read", ids=template_ids, fields=["product_variant_id"])
    variant_of = {r["id"]: r["product_variant_id"][0] for r in rows if r.get("product_variant_id")}
    pairs = list(zip(products, template_ids, strict=True))
    missing = [p.default_code for p, t in pairs if t not in variant_of]
    if missing:
        raise SeedError(f"product.product: no variant for {', '.join(missing)}")
    return {p.xml_id: variant_of[t] for p, t in pairs}


def _order_rows(orders, partner_of, variant) -> list[list[str]]:
    rows = []
    for order in orders:
        for n, line in enumerate(order.lines):
            head = (
                [order.xml_id, partner_of(order), _datetime(order.date_order)]
                if n == 0
                else ["", "", ""]
            )
            rows.append(
                head
                + [str(variant[line.product]), str(line.quantity), _money(line.price_unit_cents)]
            )
    return rows


def _purchases(client: OdooClient, orders, variant: dict[str, int]) -> None:
    ids = _load(
        client,
        "purchase.order",
        [
            "id",
            "partner_id/id",
            "date_order",
            "order_line/product_id/.id",
            "order_line/product_qty",
            "order_line/price_unit",
        ],
        _order_rows(orders, lambda o: o.supplier, variant),
    )
    by_xml = dict(zip([o.xml_id for o in orders], ids, strict=True))
    client.call("purchase.order", "button_confirm", ids=ids)
    _write_grouped(
        client,
        "purchase.order",
        {
            by_xml[o.xml_id]: {
                "date_order": _datetime(o.date_order),
                "date_approve": _datetime(o.date_order),
            }
            for o in orders
        },
    )
    received = [o for o in orders if o.received_on is not None]
    pickings = client.call(
        "purchase.order",
        "read",
        ids=[by_xml[o.xml_id] for o in received],
        fields=["picking_ids"],
    )
    done = {}
    for order, row in zip(received, pickings, strict=True):
        for pid in row["picking_ids"]:
            done[pid] = order.received_on
    _validate_pickings(client, sorted(done), done)


def _sales(client: OdooClient, orders, variant: dict[str, int]) -> None:
    ids = _load(
        client,
        "sale.order",
        [
            "id",
            "partner_id/id",
            "date_order",
            "order_line/product_id/.id",
            "order_line/product_uom_qty",
            "order_line/price_unit",
        ],
        _order_rows(orders, lambda o: o.customer, variant),
    )
    by_xml = dict(zip([o.xml_id for o in orders], ids, strict=True))
    confirmed = [o for o in orders if o.confirmed]
    if confirmed:
        client.call("sale.order", "action_confirm", ids=[by_xml[o.xml_id] for o in confirmed])
    # Confirming sets the order date to now; the plan's date is put back.
    _write_grouped(
        client,
        "sale.order",
        {by_xml[o.xml_id]: {"date_order": _datetime(o.date_order)} for o in confirmed},
    )
    delivered = [o for o in confirmed if o.delivered_on is not None]
    rows = client.call(
        "sale.order", "read", ids=[by_xml[o.xml_id] for o in delivered], fields=["picking_ids"]
    )
    done = {}
    for order, row in zip(delivered, rows, strict=True):
        for pid in row["picking_ids"]:
            done[pid] = order.delivered_on
    _validate_pickings(client, sorted(done), done)

    invoiced = [o for o in confirmed if o.invoice is not None]
    invoice_of: dict[int, seed_plan.Invoice] = {}
    for order in invoiced:
        order_id = by_xml[order.xml_id]
        context = {"active_model": "sale.order", "active_ids": [order_id], "active_id": order_id}
        wizard = client.call(
            "sale.advance.payment.inv",
            "create",
            vals_list=[{"advance_payment_method": "delivered"}],
            context=context,
        )
        client.call("sale.advance.payment.inv", "create_invoices", ids=wizard, context=context)
        made = client.call("sale.order", "read", ids=[order_id], fields=["invoice_ids"])
        if len(made[0]["invoice_ids"]) != 1:
            raise SeedError(f"sale.order {order.xml_id}: expected one invoice")
        invoice_of[made[0]["invoice_ids"][0]] = order.invoice
    # The plan's dates, with no payment term, so the due date is the plan's.
    _write_grouped(
        client,
        "account.move",
        {
            i: {"invoice_date": inv.invoice_date.isoformat(), "invoice_payment_term_id": False}
            for i, inv in invoice_of.items()
        },
    )
    _write_grouped(
        client,
        "account.move",
        {
            i: {"invoice_date_due": inv.invoice_date_due.isoformat()}
            for i, inv in invoice_of.items()
        },
    )
    if invoice_of:
        client.call("account.move", "action_post", ids=sorted(invoice_of))
    for move_id, inv in sorted(invoice_of.items()):
        if inv.paid_on is None:
            continue
        context = {"active_model": "account.move", "active_ids": [move_id]}
        wizard = client.call(
            "account.payment.register",
            "create",
            vals_list=[{"payment_date": inv.paid_on.isoformat()}],
            context=context,
        )
        client.call(
            "account.payment.register", "action_create_payments", ids=wizard, context=context
        )


def business(client: OdooClient, plan: seed_plan.Business) -> None:
    """Write the generator's business into ``oc_demo`` (R-060 to R-063)."""
    _partners(client, plan.partners)
    variant = _products(client, plan.products)
    # Purchases first, so receipts bring stock in before deliveries take it out.
    _purchases(client, plan.purchase_orders, variant)
    _sales(client, plan.sale_orders, variant)


def intake(client: OdooClient, data: intake_file.Intake) -> None:
    """Write ``doc-intake``'s vendors, taxes and currencies into ``di_demo``
    (R-092, R-093)."""
    _load(
        client,
        "res.partner",
        ["id", "name", "is_company", "vat", "country_id/id", "supplier_rank"],
        [
            [v.xml_id, v.name, "1", v.vat, f"base.{v.country_code.lower()}", "1"]
            for v in data.vendors
        ],
    )
    _load(
        client,
        "account.tax",
        ["id", "name", "amount", "amount_type", "type_tax_use"],
        [[t.xml_id, t.name, str(t.rate), "percent", "purchase"] for t in data.taxes],
    )
    if data.currencies:
        found = client.call(
            "res.currency",
            "search_read",
            domain=[["name", "in", list(data.currencies)]],
            fields=["name"],
            context={"active_test": False},
        )
        missing = sorted(set(data.currencies) - {c["name"] for c in found})
        if missing:
            raise SeedError(f"res.currency: unknown {', '.join(missing)}")
        client.call(
            "res.currency", "write", ids=sorted(c["id"] for c in found), vals={"active": True}
        )
