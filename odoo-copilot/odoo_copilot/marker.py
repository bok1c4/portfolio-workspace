"""How the backend finds and reads the reset marker (ADR-0005, as amended
for OQ-040).

The marker is an archived contact (``res.partner``) whose ``ref`` holds the
marker's value: ``resetting`` from the restore until the reset job's last
step, then a new random id. Its external id is fixed here,
``__odoo_copilot__.reset_marker``; the seed generator and the templates use
``MODULE`` and ``NAME`` from this module.

Odoo 20.0 closes ``ir.model.data`` to every user outside its system group,
so the external id is checked through ``res.partner``'s public method
``get_external_id`` instead:

- ``find`` lists the archived contacts and keeps the one that carries the
  external id. It reads no field a visitor can write, such as the name.
- ``read`` reads the marker's value. Given the id ``find`` returned before
  (it is the same after every restore, each database being a copy of its
  template), it first confirms that the id still carries the external id,
  and searches again if not.

A plain internal user can make all three calls on Odoo 20.0 (OQ-040).
"""

from __future__ import annotations

import secrets
from datetime import UTC, datetime

from .odoo import OdooClient, OdooError

MODULE = "__odoo_copilot__"
NAME = "reset_marker"
RESETTING = "resetting"


def _carries(client: OdooClient, ids: list[int]) -> int | None:
    if not ids:
        return None
    external = client.call("res.partner", "get_external_id", ids=ids)
    wanted = f"{MODULE}.{NAME}"
    for record_id in ids:
        if external.get(str(record_id)) == wanted:
            return record_id
    return None


def find(client: OdooClient) -> int | None:
    """The marker contact's id, or None when the database has no marker."""
    archived = client.call("res.partner", "search", domain=[["active", "=", False]], order="id")
    return _carries(client, list(archived))


def read(client: OdooClient, known_id: int | None = None) -> str | None:
    """The marker's value: ``resetting`` or the reset's random id.

    ``known_id`` is the id an earlier ``find`` returned; it is confirmed
    before use, and the marker is searched again if it no longer matches.

    None means the database has no marker at all, as in a company's own Odoo
    (G-5). In the demo every database has one, so a caller deciding whether
    a write may go ahead treats None as "do not write", never as "no reset
    in progress" (ADR-0005, the read before every write; tasks T-07, T-09).

    A marker whose ``ref`` is empty or not text is a broken database, not a
    missing marker: it raises ``OdooError("invalid_response")``, which also
    stops the write.
    """
    marker_id = None
    if known_id is not None:
        try:
            marker_id = _carries(client, [known_id])
        except OdooError as error:
            # An id that no longer exists may be refused as missing rather
            # than answered empty; either way the marker is searched again.
            if error.code != "not_found":
                raise
    if marker_id is None:
        marker_id = find(client)
    if marker_id is None:
        return None
    rows = client.call(
        "res.partner", "read", ids=[marker_id], fields=["ref"], context={"active_test": False}
    )
    value = rows[0].get("ref") if rows and isinstance(rows[0], dict) else None
    if not isinstance(value, str) or not value.strip():
        raise OdooError("invalid_response")
    return value


def new_value(now: datetime) -> str:
    """A new marker value for a reset finished at ``now`` (UTC).

    128 random bits, so no visitor can guess it (ADR-0005), and the reset's
    UTC hour after a dot, so the reset command can tell that a database was
    already reset in this hour (C-008, C008-10). Readers treat the whole
    value as opaque.
    """
    return f"{secrets.token_hex(16)}.{hour_tag(now)}"


def hour_tag(now: datetime) -> str:
    return now.astimezone(UTC).strftime("%Y%m%d%H")


def reset_this_hour(value: str | None, now: datetime) -> bool:
    """Whether a marker value shows a reset finished in ``now``'s UTC hour."""
    return value is not None and value.endswith(f".{hour_tag(now)}")


def write(client: OdooClient, value: str) -> None:
    """Set the marker as the seed user, creating it if missing.

    It goes through ``res.partner``'s ``load``, which creates or updates the
    record by its external id, archived either way.
    """
    result = client.call(
        "res.partner",
        "load",
        fields=["id", "name", "active", "ref"],
        data=[[f"{MODULE}.{NAME}", "Reset marker", "0", value]],
    )
    if not result.get("ids") or any(m.get("type") == "error" for m in result.get("messages", [])):
        raise OdooError("invalid_response")
