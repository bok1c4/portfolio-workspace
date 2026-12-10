"""Carries out an approved proposal (task T-07; R-013, R-014, R-071;
ADR-0002, decision 3; ADR-0005).

It replays the stored payload exactly, and calls no model. In the
approval's own request, just before the write, it:

1. reads the reset marker; if it changed since the proposal, or reads
   ``resetting``, the write is refused: a proposal is never replayed onto a
   restored database;
2. reads the record again; if a value shown as "before" changed, its order
   lines changed, a changed line's values changed, or the order is no longer
   a quotation, the write is refused: what is written must be what was
   approved (R-013).

After the write it reads the record back and returns what Odoo holds for
the written fields (R-014).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from . import marker, writelist
from .odoo import OdooClient
from .proposals import Proposal


class NotCarriedOut(Exception):
    """The write was refused before anything was sent; ``code`` says why:
    ``reset_since_proposed``, ``resetting`` or ``record_changed``."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class Written:
    model: str
    record_id: int
    display_name: str
    values: dict[str, Any]


def execute(
    proposal: Proposal,
    *,
    odoo: OdooClient,
    read_marker: Callable[[], str | None],
) -> Written:
    now = read_marker()
    if now is None or now == marker.RESETTING:
        raise NotCarriedOut("resetting")
    if now != proposal.marker:
        raise NotCarriedOut("reset_since_proposed")

    model = writelist.WRITE_LIST[proposal.model]
    if proposal.record_id is not None:
        fields = sorted(proposal.before)
        current = odoo.call(proposal.model, "read", ids=[proposal.record_id], fields=fields)
        now_values = {k: v for k, v in dict(current[0]).items() if k in proposal.before}
        if now_values != proposal.before:
            raise NotCarriedOut("record_changed")
        # The changed lines: still this order's (its line ids were compared
        # above) and still holding the values shown as before.
        if proposal.before_lines:
            fields = sorted({f for v in proposal.before_lines.values() for f in v})
            lines = odoo.call(
                model.line_model, "read", ids=sorted(proposal.before_lines), fields=fields
            )
            now_lines = {r["id"]: {f: r.get(f) for f in fields} for r in lines}
            if now_lines != proposal.before_lines:
                raise NotCarriedOut("record_changed")

    if proposal.operation == "create":
        ids = odoo.call(proposal.model, "create", vals_list=[proposal.values])
        record_id = ids[0] if isinstance(ids, list) else ids
    elif proposal.operation == "update":
        odoo.call(proposal.model, "write", ids=[proposal.record_id], vals=proposal.values)
        record_id = proposal.record_id
    else:  # confirm
        odoo.call(proposal.model, model.confirm_method, ids=[proposal.record_id])
        record_id = proposal.record_id

    plain = [k for k in proposal.values if model.fields[k].kind != "lines"]
    fields = sorted(
        {*plain, "display_name", *(["state"] if proposal.operation == "confirm" else [])}
    )
    back = dict(odoo.call(proposal.model, "read", ids=[record_id], fields=fields)[0])
    return Written(
        model=proposal.model,
        record_id=record_id,
        display_name=str(back.pop("display_name", "")),
        values={k: v for k, v in back.items() if k != "id"},
    )
