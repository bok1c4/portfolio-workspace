"""The five tools of C-007, for ``doc-intake``'s key, against ``di_demo``
only (task T-10; R-080 to R-097; docs/design.md, module ``c007``).

``Service.call(tool, arguments)`` returns the tool's structured result: a
C-007 result, or a refusal ``{"ok": false, "code", "message"}``, never an
exception. Where Odoo and the remembered keys live is the service's
``backend`` and ``keys``: ``odoo_side.OdooBackend`` and ``keys.PostgresKeys``
in the backend, the in-memory ones in ``fake`` (R-089). The checks, the
order of the steps and the answers are this module's, the same for both.

- **No model** is called on this path (R-088, C007-18): nothing here imports
  the agent, retrieval or platform's library.
- **The approval** is the acceptance in the request (C007-10, R-086). It is
  recorded in the audit log as the approval, before the write.
- **Within 30 seconds** (C007-17, R-096). Each call runs on a worker thread,
  and the caller waits at most ``DEADLINE_SECONDS``. A call still running
  then is answered ``timeout``; the worker goes on, and records its result
  under the key, so a retry returns it.
- **One bill per key** (C007-15, R-083). A key is held by a lock while its
  call runs. Before the create, the key is stored as unsettled; the bill's
  id and the result settle it. A create whose outcome is unknown (Odoo's
  answer timed out, or the connection dropped) leaves the key unsettled.
  The retry then looks in Odoo for a bill of exactly this request made
  since the key's first try, and not claimed by another key, and takes it
  rather than create a second. Bills of the same content are alike to
  ``doc-intake``, so whichever is found is the right one.
- **Bound to the reset period** (C007-16, R-083). Keys are kept with the
  reset marker read in the same request; a key of another reset is
  forgotten. During a reset, every tool but ``intake_status`` answers
  ``odoo_unreachable`` (S-1).
- **Claimed at once.** A bill is tied to its key as soon as it is made or
  found, before it is read back, and only one key can hold a bill. Finding
  and claiming happen under one lock, so two keys whose creates were both
  lost never take the same bill and leave the other in Odoo.
- **One replica.** The key locks and the claim lock are this process's
  (``threading``). That is correct only because the backend runs as one
  replica (docs/design.md, "Backend modules"; R-122). A second replica
  needs them moved to Postgres advisory locks first.
- **A ceiling** of 300 bills a reset period (C007-22, R-097), counted from
  the keys, unsettled ones included.
- **Every call is logged** (C007-23, R-050, R-051) with the code it was
  answered with, as the named consumer.
"""

from __future__ import annotations

import concurrent.futures
import threading
import zlib
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, time, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Any, Protocol

from .. import marker as reset_marker
from ..audit import Event
from ..odoo import OdooError
from . import checks
from .checks import Bill, Refusal

DEADLINE_SECONDS = 25  # under C007-17's 30, for the transport on both sides
PERIOD_LIMIT = 300  # R-097, C007-22
NIGHTLY_RESET = time(3, 0)  # C008-10, UTC
_STRIPES = 64

# OdooError codes that say Odoo cannot be used now. The client's internal
# codes are mapped onto R-091's here (odoo.py's docstring). A refusal on
# rights or a wrong key is the backend's configuration, so for
# ``doc-intake`` Odoo cannot be used now either.
_UNREACHABLE = frozenset(
    {"odoo_unreachable", "authentication_failed", "access_denied", "invalid_response", "not_found"}
)
# A create whose answer was lost: Odoo may have made the bill.
_UNSETTLED = frozenset({"timeout", "odoo_unreachable", "invalid_response"})


@dataclass(frozen=True)
class Stored:
    """A remembered key: what was asked, and the first result once known."""

    content_hash: str
    started_at: datetime
    bill_id: int | None = None
    result: dict[str, Any] | None = None


class Backend(Protocol):
    def marker(self) -> str | None: ...
    def vendors(self) -> list[dict[str, Any]]: ...  # id, name, vat
    def taxes(self) -> list[dict[str, Any]]: ...  # id, name, rate, price_include
    def currencies(self) -> list[dict[str, Any]]: ...  # id, code, decimals
    def create_bill(self, bill: Bill, currency_id: int) -> int: ...
    def read_bill(self, bill_id: int, decimals: int) -> dict[str, Any]: ...
    def find_unclaimed(self, bill: Bill, since: datetime, claimed: set[int]) -> int | None: ...


class Keys(Protocol):
    def forget_other(self, reset_id: str) -> None: ...
    def get(self, key: str, reset_id: str) -> Stored | None: ...
    def begin(self, key: str, reset_id: str, content_hash: str, now: datetime) -> None: ...
    def claim(self, key: str, reset_id: str, bill_id: int) -> bool: ...
    def settle(self, key: str, reset_id: str, bill_id: int, result: dict[str, Any]) -> None: ...
    def drop(self, key: str, reset_id: str) -> None: ...
    def count(self, reset_id: str) -> int: ...
    def claimed(self, reset_id: str) -> set[int]: ...


def nightly(now: datetime) -> tuple[datetime, bool]:
    """The next nightly reset, and no early one (T-14 brings early resets)."""
    today = datetime.combine(now.date(), NIGHTLY_RESET, tzinfo=UTC)
    return (today if today > now else today + timedelta(days=1)), False


def money(value: Any, decimals: int) -> str:
    """An amount as C-007 writes it: a string with the currency's places."""
    step = Decimal(1).scaleb(-decimals)
    return str(Decimal(str(value)).quantize(step, rounding=ROUND_HALF_UP))


def quantity(value: Any) -> str:
    """A quantity with at most 2 places, and no trailing zeros: ``"2"``."""
    text = str(Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
    return text.rstrip("0").rstrip(".") if "." in text else text


def _when(moment: datetime) -> str:
    return moment.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


class Service:
    def __init__(
        self,
        backend: Backend,
        keys: Keys,
        *,
        audit: Callable[[Event], int | None] | None = None,
        on_marker: Callable[[str], None] | None = None,
        next_reset: Callable[[datetime], tuple[datetime, bool]] = nightly,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
        deadline_seconds: float = DEADLINE_SECONDS,
        workers: int = 8,
    ) -> None:
        """``audit`` records one event and returns its entry's id.
        ``on_marker`` is given each marker value read before a write, so the
        audit log's reset period is current when the write is recorded
        (``audit.observe``)."""
        self._backend = backend
        self._keys = keys
        self._audit = audit
        self._on_marker = on_marker
        self._next_reset = next_reset
        self._clock = clock
        self._deadline = deadline_seconds
        self._pool = concurrent.futures.ThreadPoolExecutor(workers, "c007")
        self._stripes = [threading.Lock() for _ in range(_STRIPES)]
        self._limit = threading.Lock()
        self._audit_lock = threading.Lock()

    def close(self) -> None:
        self._pool.shutdown(wait=True)

    # -- the entry point --

    def call(self, tool: str, arguments: Any) -> dict[str, Any]:
        if tool not in checks.TOOLS:
            refusal = Refusal("invalid_request", "This key reaches only C-007's tools.")
            self._record(Event("unknown_tool", code=refusal.code))
            return refusal.result()
        future = self._pool.submit(self._run, tool, arguments)
        try:
            result = future.result(timeout=self._deadline)
        except concurrent.futures.TimeoutError:
            result = (
                {"ok": True, "odoo_reachable": False, **self._schedule()}
                if tool == "intake_status"
                else Refusal(
                    "timeout", "The call could not finish in time. Retry with the same key."
                ).result()
            )
        self._record(
            Event(
                tool,
                model=_MODELS[tool],
                record_id=(result.get("bill") or {}).get("id"),
                code=None if result.get("ok") else result["code"],
            )
        )
        return result

    def _run(self, tool: str, arguments: Any) -> dict[str, Any]:
        try:
            if tool == "intake_status":
                checks.no_arguments(tool, arguments)
                return self._status()
            if tool == "create_draft_vendor_bill":
                return self._create(checks.bill(arguments))
            if tool == "lookup_vendors":
                vat, name = checks.lookup_vendors(arguments)
            else:
                checks.no_arguments(tool, arguments)
            self._usable()
            if tool == "lookup_vendors":
                return {
                    "ok": True,
                    "vendors": _vendors(self._odoo(self._backend.vendors), vat, name),
                }
            if tool == "lookup_purchase_taxes":
                return {"ok": True, "taxes": _taxes(self._odoo(self._backend.taxes))}
            return {
                "ok": True,
                "currencies": [
                    {"code": c["code"], "decimals": c["decimals"]}
                    for c in self._odoo(self._backend.currencies)
                ],
            }
        except Refusal as refusal:
            return refusal.result()

    # -- the steps --

    def _odoo(self, step: Callable[..., Any], *args: Any) -> Any:
        """One call to Odoo, its failure mapped onto R-091's codes."""
        try:
            return step(*args)
        except OdooError as error:
            raise _refusal(error) from None

    def _usable(self) -> str:
        """The reset marker's value, or ``odoo_unreachable`` while the
        database is being reset or has no marker (S-1)."""
        value = self._odoo(self._backend.marker)
        if value is None or value == reset_marker.RESETTING:
            raise Refusal("odoo_unreachable", "The intake database is being reset. Retry later.")
        return value

    def _schedule(self) -> dict[str, Any]:
        at, early = self._next_reset(self._clock())
        return {"next_reset": _when(at), "early_reset_due": early}

    def _status(self) -> dict[str, Any]:
        """C007-8: Odoo reachable means the intake database answers and is
        not being reset. No index and no model is used (R-094)."""
        try:
            self._usable()
            reachable = True
        except Refusal:
            reachable = False
        return {"ok": True, "odoo_reachable": reachable, **self._schedule()}

    def _create(self, bill: Bill) -> dict[str, Any]:
        stripe = self._stripes[zlib.crc32(bill.idempotency_key.encode()) % _STRIPES]
        with stripe:
            reset_id = self._usable()
            if self._on_marker:
                self._on_marker(reset_id)
            self._keys.forget_other(reset_id)
            stored = self._keys.get(bill.idempotency_key, reset_id)
            if stored is not None and stored.content_hash != bill.content_hash:
                raise Refusal(
                    "duplicate_key", "This idempotency key was used before with other content."
                )
            if stored is not None and stored.result is not None:
                return {**stored.result, "created": False}

            vendors = {v["id"]: v for v in self._odoo(self._backend.vendors)}
            if bill.vendor_id not in vendors:
                raise Refusal(
                    "vendor_unknown", f"No vendor with id {bill.vendor_id} in this database."
                )
            currencies = {c["code"]: c for c in self._odoo(self._backend.currencies)}
            currency = currencies.get(bill.currency)
            if currency is None:
                raise Refusal(
                    "currency_inactive", f"{bill.currency} is not an active currency here."
                )
            usable = {t["id"] for t in _taxes(self._odoo(self._backend.taxes))}
            unknown = sorted(bill.tax_ids - usable)
            if unknown:
                raise Refusal(
                    "tax_unknown",
                    f"Tax id {unknown[0]} is not a purchase tax listed for this database.",
                )
            checks.places_match(bill, currency["decimals"])

            bill_id = None
            if stored is not None and stored.bill_id is not None:
                bill_id = stored.bill_id  # made and claimed; its read was lost
            elif stored is not None:  # an earlier try's outcome is unknown
                with self._limit:
                    bill_id = self._find(bill, reset_id, stored.started_at)
            else:
                with self._limit:
                    if self._period_full(bill, reset_id):
                        raise Refusal(
                            "period_limit",
                            f"{PERIOD_LIMIT} bills were made since the last reset. "
                            "Nothing was written; retry after the next reset.",
                        )
                    self._keys.begin(
                        bill.idempotency_key, reset_id, bill.content_hash, self._clock()
                    )
            return self._write(bill, bill_id, currency, reset_id)

    def _period_full(self, bill: Bill, reset_id: str) -> bool:
        return self._keys.count(reset_id) >= PERIOD_LIMIT

    def _find(self, bill: Bill, reset_id: str, since: datetime) -> int | None:
        """A bill of this content no key holds, claimed for this key at once.
        Called under ``_limit``, so two keys never take the same bill."""
        found = self._odoo(self._backend.find_unclaimed, bill, since, self._keys.claimed(reset_id))
        if found is not None and self._keys.claim(bill.idempotency_key, reset_id, found):
            return found
        return None

    def _claim_made(self, bill: Bill, reset_id: str, made: int) -> int:
        """Claim the bill this call made. If another key's retry took it in
        the moment between Odoo making it and this claim, that key's own
        lost bill, of the same content, is still unclaimed: take that one."""
        with self._limit:
            if self._keys.claim(bill.idempotency_key, reset_id, made):
                return made
            stored = self._keys.get(bill.idempotency_key, reset_id)
            since = stored.started_at if stored else self._clock()
            other = self._find(bill, reset_id, since - timedelta(hours=1))
            if other is None:
                # Neither could be claimed: leave the key unsettled, so the
                # retry finds the bill this call made (never an exception).
                raise Refusal(
                    "timeout", "The bill could not be settled in time. Retry with the same key."
                )
            return other

    def _write(
        self, bill: Bill, bill_id: int | None, currency: Mapping[str, Any], reset_id: str
    ) -> dict[str, Any]:
        # A bill found again after a lost answer was not made by this call.
        # Its approval was recorded by the try that made it, and its write is
        # recorded now, once: one approval and one write per bill.
        created = bill_id is None
        if bill_id is None:
            self._record(Event("approval", "account.move", None, _WRITTEN_FIELDS, "approved"))
            try:
                made = self._backend.create_bill(bill, currency["id"])
            except OdooError as error:
                # Odoo refused: nothing was made, and the key is free again.
                # A lost answer is neither: the retry settles it, and records
                # the write if there was one.
                if error.code not in _UNSETTLED:
                    self._keys.drop(bill.idempotency_key, reset_id)
                    self._record(Event("not_written", "account.move", None, _WRITTEN_FIELDS))
                raise _refusal(error) from None
            bill_id = self._claim_made(bill, reset_id, made)
        read = self._odoo(self._backend.read_bill, bill_id, currency["decimals"])
        entry = self._record(
            Event(
                "written",
                "account.move",
                bill_id,
                _WRITTEN_FIELDS,
                written_values=_written(read),
            )
        )
        result = {
            "ok": True,
            "created": created,
            "bill": {**read, "totals_match": _totals_match(bill, read)},
            "audit_entry": str(entry) if entry is not None else None,
        }
        self._keys.settle(bill.idempotency_key, reset_id, bill_id, result)
        return result

    def _record(self, event: Event) -> int | None:
        if self._audit is None:
            return None
        with self._audit_lock:
            return self._audit(event)


_MODELS = {
    "lookup_vendors": "res.partner",
    "lookup_purchase_taxes": "account.tax",
    "lookup_currencies": "res.currency",
    "intake_status": None,
    "create_draft_vendor_bill": "account.move",
}
_WRITTEN_FIELDS = (
    "partner_id",
    "ref",
    "invoice_date",
    "invoice_date_due",
    "currency_id",
    "invoice_origin",
    "invoice_line_ids",
)


def _refusal(error: OdooError) -> Refusal:
    if error.code == "timeout":
        return Refusal("timeout", "Odoo did not answer in time. Retry with the same key.")
    if error.code == "validation_error":
        return Refusal("validation_error", error.detail or "Odoo refused the record.")
    if error.code == "invalid_request":
        return Refusal("invalid_request", "Odoo could not take the request in this form.")
    assert error.code in _UNREACHABLE, error.code
    return Refusal("odoo_unreachable", "Odoo cannot be reached now. Retry later.")


def _vendors(rows: list[dict[str, Any]], vat: str | None, name: str | None) -> list[dict]:
    """C007-5: ``vat`` matched exactly, ``name`` as the whole name, ignoring
    case."""
    return [
        {"id": v["id"], "name": v["name"], "vat": v["vat"] or None}
        for v in rows
        if (vat is None or v["vat"] == vat)
        and (name is None or v["name"].casefold() == name.casefold())
    ]


def _taxes(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """C007-6: only taxes not included in price."""
    return [
        {"id": t["id"], "name": t["name"], "rate": money(t["rate"], 2), "price_include": False}
        for t in rows
        if not t["price_include"]
    ]


def _totals_match(bill: Bill, read: Mapping[str, Any]) -> bool | None:
    """R-084: ``null`` without stated totals; ``true`` only when all three
    are equal as amounts."""
    if bill.stated_totals is None:
        return None
    computed = read["computed_totals"]
    return all(Decimal(bill.stated_totals[k]) == Decimal(computed[k]) for k in computed)


def _written(read: Mapping[str, Any]) -> dict[str, Any]:
    """The values written, for the audit log (R-051). The vendor and the
    lines by what Odoo holds; no free text from the request is added."""
    return {
        "partner_id": read["vendor_id"],
        "ref": read["bill_reference"],
        "invoice_date": read["bill_date"],
        "invoice_date_due": read["due_date"],
        "currency_id": read["currency"],
        "invoice_origin": read["source_document"],
        "invoice_line_ids": [
            {k: line[k] for k in ("description", "quantity", "unit_price", "tax_ids")}
            for line in read["lines"]
        ],
    }
