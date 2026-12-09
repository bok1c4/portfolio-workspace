"""How the backend finds and reads the reset marker (ADR-0005).

The marker is an archived contact (``res.partner``) whose ``ref`` holds the
marker's value: ``resetting`` from the restore until the reset job's last
step, then a new random id. The backend finds it by its fixed external id,
``__odoo_copilot__.reset_marker``, never by a numeric id: an external id is
what the seed and the templates keep fixed, and what the import checks
refuse (docs/design.md, "An import repair").

Finding it takes two JSON-2 calls as the backend's least-rights user:
``ir.model.data`` for the record's id, then ``res.partner`` for its ``ref``.
The contact is archived, so it is read by id: archived contacts stay out of
the agent's searches. Whether the least-rights user may read both models on
a real Odoo 20.0 is what task T-02's probe shows (R-114).
"""

from __future__ import annotations

from .odoo import OdooClient

MODULE = "__odoo_copilot__"
NAME = "reset_marker"
RESETTING = "resetting"


def find(client: OdooClient) -> int | None:
    """The marker contact's id, or None when the database has no marker."""
    rows = client.call(
        "ir.model.data",
        "search_read",
        domain=[["module", "=", MODULE], ["name", "=", NAME], ["model", "=", "res.partner"]],
        fields=["res_id"],
        limit=1,
    )
    if not rows:
        return None
    return int(rows[0]["res_id"])


def read(client: OdooClient) -> str | None:
    """The marker's value, or None when the database has no marker."""
    marker_id = find(client)
    if marker_id is None:
        return None
    rows = client.call("res.partner", "read", ids=[marker_id], fields=["ref"])
    return rows[0]["ref"] or None
