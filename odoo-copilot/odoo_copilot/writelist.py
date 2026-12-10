"""The write list of SPEC.md as data, and the checks every proposal passes
(task T-07; R-015, R-016, R-019; "The write list", confirmed by the owner on
2026-12-09).

A proposal names a model, an operation and values. ``check`` either returns
the values in the exact form the executor will send, or raises ``Refused``
with the reason code the spec names:

- ``not_on_write_list``: a model, operation or field not on the list, or an
  update or confirmation of an order that is no longer a quotation (R-015);
- ``delete_not_allowed``, ``posting_not_allowed``, ``payment_not_allowed``
  (R-016);
- ``value_too_long``: text over the length the list states (R-019);
- ``invalid_value``: a value of the wrong kind.

Text lengths: the list states 120 for contacts' text and products' names.
For a product's internal reference, which it does not state, the same 120
is used. Orders take no free text (length 0).
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

MAX_LINES = 20
MAX_QUANTITY = 1_000_000
MAX_AMOUNT = 100_000_000


class Refused(Exception):
    def __init__(self, code: str, detail: str = "") -> None:
        super().__init__(code)
        self.code = code
        self.detail = detail


@dataclass(frozen=True)
class Field:
    kind: str  # char, bool, rank, amount, date, many2one, selection, lines
    length: int = 0
    relation: str = ""
    choices: frozenset[str] = frozenset()


@dataclass(frozen=True)
class Model:
    operations: frozenset[str]
    fields: dict[str, Field]
    # update and confirm only while the record is in one of these states
    open_states: frozenset[str] = frozenset()
    confirm_method: str = ""
    line_model: str = ""
    line_fields: dict[str, Field] = field(default_factory=dict)


_TEXT = 120

WRITE_LIST: dict[str, Model] = {
    "res.partner": Model(
        operations=frozenset({"create", "update"}),
        fields={
            "name": Field("char", _TEXT),
            "email": Field("char", _TEXT),
            "phone": Field("char", _TEXT),
            "street": Field("char", _TEXT),
            "city": Field("char", _TEXT),
            "zip": Field("char", _TEXT),
            "country_id": Field("many2one", relation="res.country"),
            "is_company": Field("bool"),
            "customer_rank": Field("rank"),
            "supplier_rank": Field("rank"),
        },
    ),
    "product.template": Model(
        operations=frozenset({"create", "update"}),
        fields={
            "name": Field("char", _TEXT),
            "list_price": Field("amount"),
            "standard_price": Field("amount"),
            "default_code": Field("char", _TEXT),
            "type": Field("selection", choices=frozenset({"consu", "service"})),
        },
    ),
    "sale.order": Model(
        operations=frozenset({"create", "update", "confirm"}),
        fields={
            "partner_id": Field("many2one", relation="res.partner"),
            "validity_date": Field("date"),
            "order_line": Field("lines"),
        },
        open_states=frozenset({"draft", "sent"}),
        confirm_method="action_confirm",
        line_model="sale.order.line",
        line_fields={
            "product_id": Field("many2one", relation="product.product"),
            "product_uom_qty": Field("amount"),
            "price_unit": Field("amount"),
        },
    ),
    "purchase.order": Model(
        operations=frozenset({"create", "update", "confirm"}),
        fields={
            "partner_id": Field("many2one", relation="res.partner"),
            "date_order": Field("date"),  # "Order Deadline" in Odoo
            "order_line": Field("lines"),
        },
        open_states=frozenset({"draft", "sent"}),
        confirm_method="button_confirm",
        line_model="purchase.order.line",
        line_fields={
            "product_id": Field("many2one", relation="product.product"),
            "product_qty": Field("amount"),
            "price_unit": Field("amount"),
        },
    ),
}

# The import list (R-020), for T-12.
IMPORT_MODELS = frozenset({"res.partner", "product.template"})

# R-016: what is refused with its own reason, whatever the model.
_DELETE = frozenset({"delete", "unlink", "remove", "archive", "action_archive"})
_POSTING_MODELS = frozenset({"account.move", "account.move.line"})
_POSTING = frozenset({"post", "action_post", "button_post", "_post"})
_PAYMENT_MODELS = frozenset(
    {"account.payment", "account.payment.register", "account.batch.payment"}
)
_PAYMENT = frozenset(
    {"pay", "payment", "register_payment", "action_register_payment", "action_create_payments"}
)

_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def refusal_for(model: str, operation: str) -> str | None:
    """The R-016 reason for a request, before the write list is consulted."""
    if operation in _DELETE:
        return "delete_not_allowed"
    if operation in _PAYMENT or model in _PAYMENT_MODELS:
        return "payment_not_allowed"
    if operation in _POSTING or (model in _POSTING_MODELS and operation != "read"):
        return "posting_not_allowed"
    return None


def _value(name: str, spec: Field, value: Any) -> Any:
    if spec.kind == "char":
        if not isinstance(value, str):
            raise Refused("invalid_value", name)
        if len(value) > spec.length:
            raise Refused("value_too_long", name)
        if any(ord(c) < 32 for c in value):
            raise Refused("invalid_value", name)
        return value
    if spec.kind == "bool":
        if not isinstance(value, bool):
            raise Refused("invalid_value", name)
        return value
    if spec.kind == "rank":
        if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 1_000:
            raise Refused("invalid_value", name)
        return value
    if spec.kind == "amount":
        if isinstance(value, bool) or not isinstance(value, int | float):
            raise Refused("invalid_value", name)
        if not 0 <= value <= MAX_AMOUNT or value != value:  # NaN
            raise Refused("invalid_value", name)
        return round(float(value), 2)
    if spec.kind == "date":
        if not isinstance(value, str) or not _DATE.match(value):
            raise Refused("invalid_value", name)
        return value
    if spec.kind == "many2one":
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            raise Refused("invalid_value", name)
        return value
    if spec.kind == "selection":
        if value not in spec.choices:
            raise Refused("invalid_value", name)
        return value
    raise Refused("not_on_write_list", name)


def _lines(model: Model, value: Any, *, updating: bool) -> list:
    """Order lines as Odoo's commands: ``(0, 0, vals)`` adds a line, and on
    an update ``(1, id, vals)`` changes one. Removing a line is a delete."""
    if not isinstance(value, list) or not 0 < len(value) <= MAX_LINES:
        raise Refused("invalid_value", "order_line")
    commands = []
    for line in value:
        if not isinstance(line, Mapping):
            raise Refused("invalid_value", "order_line")
        line = dict(line)
        line_id = line.pop("id", None)
        unknown = set(line) - set(model.line_fields)
        if unknown:
            raise Refused("not_on_write_list", f"order_line.{sorted(unknown)[0]}")
        vals = {k: _value(f"order_line.{k}", model.line_fields[k], v) for k, v in line.items()}
        for k, v in vals.items():
            if model.line_fields[k].kind == "amount" and k != "price_unit":
                if not 0 < v <= MAX_QUANTITY:
                    raise Refused("invalid_value", f"order_line.{k}")
        if line_id is None:
            if "product_id" not in vals:
                raise Refused("invalid_value", "order_line.product_id")
            commands.append([0, 0, vals])
        elif updating and isinstance(line_id, int) and not isinstance(line_id, bool):
            if not vals:
                raise Refused("invalid_value", "order_line")
            commands.append([1, line_id, vals])
        else:
            raise Refused("invalid_value", "order_line.id")
    return commands


def check(model_name: str, operation: str, values: Any) -> dict[str, Any]:
    """The values to send for this model and operation, or ``Refused``.
    ``confirm`` takes no values."""
    reason = refusal_for(model_name, operation)
    if reason:
        raise Refused(reason)
    model = WRITE_LIST.get(model_name)
    if model is None or operation not in model.operations:
        raise Refused("not_on_write_list", f"{model_name} {operation}")
    if operation == "confirm":
        if values:
            raise Refused("invalid_value", "confirm takes no values")
        return {}
    if not isinstance(values, Mapping) or not values:
        raise Refused("invalid_value", "values")
    unknown = set(values) - set(model.fields)
    if unknown:
        raise Refused("not_on_write_list", sorted(unknown)[0])
    out: dict[str, Any] = {}
    for name, value in values.items():
        spec = model.fields[name]
        if spec.kind == "lines":
            out[name] = _lines(model, value, updating=operation == "update")
        else:
            out[name] = _value(name, spec, value)
    if operation == "create" and model_name in ("sale.order", "purchase.order"):
        if "partner_id" not in out:
            raise Refused("invalid_value", "partner_id")
    if operation == "create" and model_name in ("res.partner", "product.template"):
        if not out.get("name"):
            raise Refused("invalid_value", "name")
    return out
