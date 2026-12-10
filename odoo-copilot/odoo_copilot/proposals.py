"""Pending proposals and the proposal tools (task T-07; R-010, R-013, R-018,
R-019; ADR-0002; docs/design.md, ``proposals``).

A proposal tool never writes: it checks the request against the write list,
reads the values the change would replace, and stores the proposal in this
process's memory only, never in a database (D-049, R-111), for 30 minutes.

What is stored is exactly what will be sent: the model, the operation, the
record, the checked values, the values shown as before and after, the reset
marker read when it was made, and a hash over all of it. The approval token
is made here and goes only to the browser; only its hash is kept. A changed
request is a new proposal, with a new id and a new token (R-013).
"""

from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import threading
import time
import uuid
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any

from . import marker, writelist
from .odoo import OdooClient, OdooError
from .writelist import Refused

LIFETIME_SECONDS = 30 * 60

OPERATIONS = {"propose_create": "create", "propose_update": "update", "propose_action": "confirm"}


def _spec(name: str, description: str, properties: dict, required: list[str]) -> dict:
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": required,
                "additionalProperties": False,
            },
        },
    }


_MODEL = {"type": "string", "description": "Technical model name, e.g. res.partner"}
_VALUES = {"type": "object", "description": "Field values to set"}
_ID = {"type": "integer", "description": "The record's id"}

SPECS: dict[str, dict] = {
    "propose_create": _spec(
        "propose_create",
        "Propose a new record. A person must approve it before anything is written.",
        {"model": _MODEL, "values": _VALUES},
        ["model", "values"],
    ),
    "propose_update": _spec(
        "propose_update",
        "Propose a change to one record. A person must approve it first.",
        {"model": _MODEL, "id": _ID, "values": _VALUES},
        ["model", "id", "values"],
    ),
    "propose_action": _spec(
        "propose_action",
        "Propose confirming a quotation or request for quotation. A person must approve it.",
        {"model": _MODEL, "id": _ID, "action": {"type": "string", "enum": ["confirm"]}},
        ["model", "id", "action"],
    ),
}


@dataclass(frozen=True)
class Row:
    """One line of the proposal card: a field, its value now, its value after."""

    field: str
    before: Any
    after: Any


@dataclass(frozen=True)
class Proposal:
    id: str
    database: str
    model: str
    operation: str  # create, update, confirm
    record_id: int | None
    values: dict[str, Any]
    rows: tuple[Row, ...]
    before: dict[str, Any]  # raw values read, compared again just before the write
    marker: str
    created: float
    hash: str
    token_hash: str = field(repr=False)
    # The current values of the order lines a change touches, by line id:
    # shown as "before" and compared again just before the write (R-010,
    # R-013).
    before_lines: dict[int, dict[str, Any]] = field(default_factory=dict)

    def card(self) -> dict[str, Any]:
        """What the visitor is shown (R-010). Never holds the token."""
        return {
            "id": self.id,
            "model": self.model,
            "operation": self.operation,
            "record": self.record_id if self.record_id is not None else "new record",
            "fields": [{"field": r.field, "before": r.before, "after": r.after} for r in self.rows],
        }


def _digest(*parts: Any) -> str:
    text = json.dumps(parts, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(text.encode()).hexdigest()


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


class Store:
    """The pending proposals of this process. A restart loses them, which is
    harmless: nothing was written.

    One lock guards every change, so ``take`` is one-time even when two
    requests with the same token arrive at once on different threads."""

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._pending: dict[str, Proposal] = {}
        self._lock = threading.Lock()

    def __len__(self) -> int:
        with self._lock:
            self._expire()
            return len(self._pending)

    def _expire(self) -> None:
        now = self._clock()
        for key in [k for k, p in self._pending.items() if now - p.created > LIFETIME_SECONDS]:
            del self._pending[key]

    def add(self, **fields: Any) -> tuple[Proposal, str]:
        """Store a new proposal; return it and its one-time approval token."""
        token = secrets.token_urlsafe(32)
        created = self._clock()
        body = {k: fields[k] for k in ("database", "model", "operation", "record_id", "values")}
        proposal = Proposal(
            id=str(uuid.uuid4()),
            created=created,
            hash=_digest(body, fields["before"], fields.get("before_lines", {}), fields["marker"]),
            token_hash=_token_hash(token),
            **fields,
        )
        with self._lock:
            self._expire()
            self._pending[proposal.id] = proposal
        return proposal, token

    def take(self, proposal_id: str, token: str) -> Proposal | None:
        """The proposal, once, if the token is its own and it has not
        expired; it is removed either way when found (one-time)."""
        if not isinstance(token, str):
            return None
        with self._lock:
            self._expire()
            proposal = self._pending.get(proposal_id)
            if proposal is None:
                return None
            if not hmac.compare_digest(proposal.token_hash, _token_hash(token)):
                return None
            return self._pending.pop(proposal_id)


def _display(client: OdooClient, model: str, ids: list[int]) -> dict[int, str]:
    if not ids:
        return {}
    try:
        rows = client.call(model, "read", ids=sorted(set(ids)), fields=["display_name"])
    except OdooError as error:
        if error.code == "not_found":
            raise Refused("invalid_value", f"{model} record not found") from None
        raise
    return {r["id"]: r["display_name"] for r in rows}


def _shown(client: OdooClient, model: writelist.Model, values: dict[str, Any]) -> dict[str, Any]:
    """The values as a person reads them: a linked record by its name."""
    shown: dict[str, Any] = {}
    for name, value in values.items():
        spec = model.fields[name]
        if spec.kind == "many2one":
            shown[name] = _display(client, spec.relation, [value]).get(value)
        elif spec.kind == "lines":
            products = [c[2]["product_id"] for c in value if "product_id" in c[2]]
            names = _display(client, "product.product", products)
            shown[name] = [
                {
                    "line": "new" if c[0] == 0 else c[1],
                    **{k: (names.get(v) if k == "product_id" else v) for k, v in c[2].items()},
                }
                for c in value
            ]
        else:
            shown[name] = value
    return shown


def _flat(value: Any) -> Any:
    """A many2one as Odoo reads it, ``[id, name]``, shown by its name."""
    if isinstance(value, list) and len(value) == 2 and isinstance(value[0], int):
        return value[1]
    return value


def _refuse_hidden(
    model: writelist.Model, values: dict[str, Any], hidden: frozenset[tuple[str, int]]
) -> None:
    """A hidden record, such as the reset marker, is never a value either:
    its name would be shown on the card (ADR-0005)."""
    for name, value in values.items():
        spec = model.fields[name]
        if spec.kind == "many2one" and (spec.relation, value) in hidden:
            raise Refused("not_on_write_list", name)
        if spec.kind == "lines":
            for command in value:
                product = command[2].get("product_id")
                if product is not None and ("product.product", product) in hidden:
                    raise Refused("not_on_write_list", "order_line.product_id")


def _lines_before(
    odoo: OdooClient, model: writelist.Model, values: dict[str, Any], before: dict[str, Any]
) -> dict[int, dict[str, Any]]:
    """The current values of the lines an update changes. A line must be one
    of this order's own: Odoo's command ``(1, id, vals)`` writes the line by
    id whatever order it belongs to, which would reach a confirmed order or
    another customer's."""
    changed = [c for c in values.get("order_line", []) if c[0] == 1]
    if not changed:
        return {}
    own = set(before.get("order_line") or [])
    if any(c[1] not in own for c in changed):
        raise Refused("not_on_write_list", "a line of another order")
    fields = sorted({f for c in changed for f in c[2]})
    rows = odoo.call(model.line_model, "read", ids=sorted({c[1] for c in changed}), fields=fields)
    return {r["id"]: {f: r.get(f) for f in fields} for r in rows}


def propose(
    name: str,
    arguments: Mapping[str, Any],
    *,
    odoo: OdooClient,
    database: str,
    store: Store,
    read_marker: Callable[[], str | None],
    hidden: frozenset[tuple[str, int]] = frozenset(),
) -> tuple[Proposal, str]:
    """Check and store one proposal; return it and its approval token.
    Raises ``Refused`` with the spec's reason code."""
    if name not in OPERATIONS or not isinstance(arguments, Mapping):
        raise Refused("not_on_write_list", str(name))
    allowed = set(SPECS[name]["function"]["parameters"]["properties"])
    if set(arguments) - allowed:
        raise Refused("invalid_value", "arguments")
    model_name = arguments.get("model")
    if not isinstance(model_name, str):
        raise Refused("not_on_write_list", "model")
    operation = OPERATIONS[name]
    if name == "propose_action":
        action = arguments.get("action")
        reason = writelist.refusal_for(model_name, str(action))
        if reason:
            raise Refused(reason)
        if action != "confirm":
            raise Refused("not_on_write_list", f"action {action}")
    values = writelist.check(model_name, operation, arguments.get("values"))
    model = writelist.WRITE_LIST[model_name]
    _refuse_hidden(model, values, hidden)

    record_id = None
    before: dict[str, Any] = {}
    if operation in ("update", "confirm"):
        record_id = arguments.get("id")
        if isinstance(record_id, bool) or not isinstance(record_id, int) or record_id <= 0:
            raise Refused("invalid_value", "id")
        if (model_name, record_id) in hidden:
            raise Refused("not_on_write_list", "this record")
        read = [*values, "display_name", *(["state"] if model.open_states else [])]
        try:
            rows = odoo.call(model_name, "read", ids=[record_id], fields=sorted(set(read)))
        except OdooError as error:
            if error.code == "not_found":
                raise Refused("invalid_value", "record not found") from None
            raise
        before = dict(rows[0])
        if model.open_states and before.get("state") not in model.open_states:
            raise Refused("not_on_write_list", "no longer a quotation")
    before_lines = _lines_before(odoo, model, values, before)

    marker_value = read_marker()
    if marker_value is None or marker_value == marker.RESETTING:
        raise Refused("resetting")

    after = _shown(odoo, model, values)
    rows_shown = []
    for field_name in values:
        old = before.get(field_name) if operation == "update" else None
        if isinstance(old, list) and len(old) == 2 and isinstance(old[0], int):
            old = old[1]  # a many2one read as [id, name]
        if field_name == "order_line":
            old = [
                {"line": i, **{k: _flat(x) for k, x in v.items()}} for i, v in before_lines.items()
            ] or None
        rows_shown.append(Row(field_name, old, after[field_name]))
    if operation == "confirm":
        rows_shown.append(Row("state", before.get("state"), "confirmed"))
    return store.add(
        database=database,
        model=model_name,
        operation=operation,
        record_id=record_id,
        values=values,
        rows=tuple(rows_shown),
        before={k: v for k, v in before.items() if k != "display_name"},
        before_lines=before_lines,
        marker=marker_value,
    )
