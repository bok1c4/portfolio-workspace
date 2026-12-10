"""The structure index's source: the fields of the models in scope, read
from the connected Odoo through ``fields_get`` (R-030, R-031; OQ-043).

On Odoo 20.0, ``ir.model`` and ``ir.model.fields`` are closed to the
backend's least-rights users (R-114), so the models are a fixed list, and
each model's fields come from its own ``fields_get``, which any user who may
read the model can call. An extra field of a company's Odoo on a listed
model is therefore indexed (R-031).

Measured on a throwaway Odoo 20.0 on 2026-12-10 (OQ-043): about 1,960
fields over these 25 models, about 77 units of the embedding model.
"""

from __future__ import annotations

from typing import Any

from ..odoo import OdooClient, OdooError
from .sources import Entry


class StructureMissing(RuntimeError):
    """The Odoo answered for none of the core models: it does not serve the
    database yet, or the key reaches the wrong one. An index built from that
    would be empty, so the build stops and the previous index stays."""


# The models in scope, with a plain label for the model's own entry, which
# ``fields_get`` does not give. Approved as OQ-043.
MODELS: dict[str, str] = {
    "res.partner": "Contact: a person or a company, customer or vendor",
    "res.partner.category": "Contact tag",
    "res.country": "Country",
    "res.currency": "Currency",
    "res.company": "Company",
    "product.template": "Product",
    "product.product": "Product variant",
    "product.category": "Product category",
    "uom.uom": "Unit of measure",
    "sale.order": "Sales order or quotation",
    "sale.order.line": "Sales order line",
    "purchase.order": "Purchase order or request for quotation",
    "purchase.order.line": "Purchase order line",
    "stock.picking": "Transfer: a receipt, delivery or internal transfer",
    "stock.picking.type": "Operation type",
    "stock.move": "Stock move",
    "stock.quant": "Stock on hand at a location",
    "stock.location": "Stock location",
    "stock.warehouse": "Warehouse",
    "account.move": "Journal entry, customer invoice or vendor bill",
    "account.move.line": "Journal item or invoice line",
    "account.payment": "Payment",
    "account.tax": "Tax",
    "account.journal": "Journal",
    "account.payment.term": "Payment terms",
}

CORE = "res.partner"

ATTRIBUTES = ["string", "help", "type", "relation", "selection"]

# Fields every business model inherits from Odoo's mail and activity mixins.
# They describe the chatter, not the business, and would crowd the index.
SKIP_PREFIXES = (
    "message_",
    "activity_",
    "my_activity",
    "has_message",
    "website_message",
    "rating_",
    "access_",
)


def _field_text(model: str, name: str, spec: dict[str, Any]) -> str:
    parts = [f"{model}.{name}: {spec.get('string') or name}"]
    kind = spec.get("type") or "unknown"
    relation = spec.get("relation")
    parts.append(f"({kind}, to {relation})" if relation else f"({kind})")
    help_text = (spec.get("help") or "").strip()
    if help_text:
        parts.append(help_text)
    selection = spec.get("selection")
    if isinstance(selection, list):
        pairs = [p for p in selection if isinstance(p, list | tuple) and len(p) == 2]
        if pairs:
            values = ", ".join(f"{v} = {label}" for v, label in pairs)
            parts.append(f"Values: {values}.")
    return " ".join(parts)


def entries(client: OdooClient) -> list[Entry]:
    """The structure index's entries: one per model in scope that the Odoo
    has, and one per field of it.

    A model the Odoo does not have (its module not installed) is skipped. Any
    other refusal stops the build: the backend's user must be able to read
    every model in scope (R-114). If ``res.partner`` itself is not found,
    the Odoo is not serving the database (it answers 404 to every call while
    it does not, seen in T-03), and ``StructureMissing`` is raised.
    """
    found: list[Entry] = []
    for model, label in MODELS.items():
        try:
            fields = client.call(model, "fields_get", attributes=ATTRIBUTES)
        except OdooError as error:
            if error.code == "not_found":
                continue
            raise
        found.append(Entry("model", model, label, f"{model}: {label}"))
        for name in sorted(fields):
            if name.startswith(SKIP_PREFIXES):
                continue
            spec = fields[name] if isinstance(fields[name], dict) else {}
            found.append(
                Entry(
                    "field",
                    f"{model}.{name}",
                    str(spec.get("string") or name),
                    _field_text(model, name, spec),
                )
            )
    if not any(e.kind == "model" and e.reference == CORE for e in found):
        raise StructureMissing(f"{CORE} was not found")
    return found
