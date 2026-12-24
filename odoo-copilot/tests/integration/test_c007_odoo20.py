"""C-007's backend against a throwaway Odoo 20.0 (task T-10; R-080 to
R-085, R-091, R-093, R-114).

Opt in with ``ODOO_COPILOT_ODOO20=1 sh scripts/test.sh``, as for T-03's
test, whose fixture this one uses: ``di_demo`` is reset with a data file,
then C-007's service runs as an internal user with Invoicing's "Billing"
rights only, the least C-007 needs (R-114). It checks what the unit tests'
fake JSON-2 server assumes: the field names, the draft, the per-line tax
rounding, the read-back totals, and finding a bill again after a lost
answer. Every key here is throwaway and held in memory only.
"""

from __future__ import annotations

import os
from datetime import UTC, datetime, timedelta

import pytest
from test_reset_odoo20 import NOON, intake_file, odoo20  # noqa: F401  (fixtures)

from odoo_copilot.c007 import checks, fake, service
from odoo_copilot.c007.odoo_side import OdooBackend

pytestmark = pytest.mark.skipif(
    os.environ.get("ODOO_COPILOT_ODOO20") != "1",
    reason="set ODOO_COPILOT_ODOO20=1 to build a throwaway Odoo 20.0 with Docker",
)


def _request(key: str, vendor_id: int, tax_id: int, **changes):
    sent = {
        "idempotency_key": key,
        "acceptance": {
            "role": "demo_visitor",
            "review_item": key,
            "accepted_at": "2026-12-09T14:02:11Z",
        },
        "source_document": "doc-invoice-0012",
        "vendor_id": vendor_id,
        "bill_reference": "INV-5531",
        "bill_date": "2026-11-28",
        "currency": "EUR",
        "lines": [
            {
                "description": "Ledger paper",
                "quantity": "1",
                "unit_price": "0.02",
                "tax_ids": [tax_id],
            }
        ]
        * 3,
    }
    sent.update(changes)
    return sent


@pytest.fixture(scope="module")
def c007(odoo20, intake_file):  # noqa: F811
    assert odoo20.reset("di_demo", NOON, intake_file) is True
    client = odoo20.client("di_demo", odoo20.billing_key)
    svc = service.Service(OdooBackend(client), fake.MemoryKeys())
    yield svc, client
    svc.close()


def test_r080_r114_the_lookups_run_as_billing_and_list_the_files_records(c007):
    svc, _ = c007
    vendors = svc.call("lookup_vendors", {})["vendors"]
    assert [v["name"] for v in vendors] == ["Quillmark Paper Supplies", "Harbour Tea Importers"]
    assert svc.call("lookup_vendors", {"vat": "BE0123456749"})["vendors"][0]["name"] == (
        "Harbour Tea Importers"
    )
    taxes = svc.call("lookup_purchase_taxes", {})["taxes"]
    assert [(t["name"], t["rate"], t["price_include"]) for t in taxes] == [
        ("21% purchase (seed)", "21.00", False)
    ]
    codes = [c["code"] for c in svc.call("lookup_currencies", {})["currencies"]]
    assert {"EUR", "USD"} <= set(codes)
    assert svc.call("intake_status", {})["odoo_reachable"] is True


def test_r081_r084_r085_a_draft_bill_with_per_line_tax_as_odoo_holds_it(c007):
    svc, client = c007
    vendor = svc.call("lookup_vendors", {"vat": "NL123456782B01"})["vendors"][0]["id"]
    tax = svc.call("lookup_purchase_taxes", {})["taxes"][0]["id"]
    stated = {"untaxed": "0.06", "tax": "0.00", "total": "0.06"}
    sent = _request("rev-int-1", vendor, tax, stated_totals=stated, due_date="2027-01-15")
    result = svc.call("create_draft_vendor_bill", sent)
    assert result["ok"] and result["created"], result
    bill = result["bill"]
    assert bill["state"] == "draft" and bill["vendor_id"] == vendor
    assert bill["bill_reference"] == "INV-5531" and bill["source_document"] == "doc-invoice-0012"
    assert bill["bill_date"] == "2026-11-28" and bill["due_date"] == "2027-01-15"
    assert bill["currency"] == "EUR"
    assert [line["subtotal"] for line in bill["lines"]] == ["0.02"] * 3
    # 21% of 0.02 is 0.0042, rounded per line to 0.00 three times; rounded
    # globally it would be 21% of 0.06, 0.01 (C008-9).
    assert bill["computed_totals"] == stated and bill["totals_match"] is True
    [move] = client.call("account.move", "read", ids=[bill["id"]], fields=["move_type"])
    assert move["move_type"] == "in_invoice"
    again = svc.call("create_draft_vendor_bill", sent)
    assert again["created"] is False and again["bill"]["id"] == bill["id"]


def test_r091_odoos_own_supplier_and_tax_are_refused(c007):
    svc, client = c007
    own = client.call(
        "res.partner", "search", domain=[["supplier_rank", ">", 0]], order="id", limit=50
    )
    listed = {v["id"] for v in svc.call("lookup_vendors", {})["vendors"]}
    others = [i for i in own if i not in listed]
    assert others, "the template's sample data has suppliers of its own"
    tax = svc.call("lookup_purchase_taxes", {})["taxes"][0]["id"]
    refused = svc.call("create_draft_vendor_bill", _request("rev-int-2", others[0], tax))
    assert refused["code"] == "vendor_unknown"


def test_r096_a_bill_made_without_an_answer_is_found_again(c007):
    svc, _ = c007
    backend: OdooBackend = svc._backend
    vendor = svc.call("lookup_vendors", {"vat": "BE0123456749"})["vendors"][0]["id"]
    tax = svc.call("lookup_purchase_taxes", {})["taxes"][0]["id"]
    bill = checks.bill(_request("rev-int-3", vendor, tax, bill_reference="INV-LOST"))
    eur = next(c for c in backend.currencies() if c["code"] == "EUR")
    since = datetime.now(UTC) - timedelta(seconds=5)
    made = backend.create_bill(bill, eur["id"])
    assert backend.find_unclaimed(bill, since, set()) == made
    assert backend.find_unclaimed(bill, since, {made}) is None
