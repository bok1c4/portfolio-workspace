"""The seed generator's business for a reset day (R-060 to R-063, R-093)."""

import ast
import hashlib
import json
from dataclasses import asdict
from datetime import date, timedelta
from pathlib import Path

import pytest

from odoo_copilot.seed import names, plan

DAY = date(2026, 12, 9)
SEED_DIR = Path(plan.__file__).resolve().parent


def test_r060_the_same_reset_day_gives_the_same_records():
    assert plan.generate(DAY) == plan.generate(DAY)
    assert asdict(plan.generate(DAY)) == asdict(plan.generate(DAY))


def test_r060_r062_the_generator_imports_no_model_client_and_reads_nothing():
    # The plan and its names use the standard library and each other only:
    # no network, no file, no model (R-060, R-062).
    allowed = {"__future__", "random", "dataclasses", "datetime"}
    for module in ("plan.py", "names.py"):
        tree = ast.parse((SEED_DIR / module).read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                assert {a.name.split(".")[0] for a in node.names} <= allowed, module
            elif isinstance(node, ast.ImportFrom) and node.level == 0:
                assert node.module.split(".")[0] in allowed, module
            elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                assert node.func.id not in {"open", "__import__", "eval", "exec"}, module


@pytest.mark.parametrize(
    "other",
    [DAY + timedelta(days=30), DAY + timedelta(days=31), date(2027, 3, 1), date(2028, 2, 29)],
)
def test_r061_the_same_invoices_are_overdue_by_the_same_days(other):
    first, second = plan.generate(DAY), plan.generate(other)
    late = _overdue_by_order(first)
    later = _overdue_by_order(second)
    assert late and late == later


def _overdue_by_order(business):
    return {
        o.xml_id: (business.reset_day - o.invoice.invoice_date_due).days
        for o in business.sale_orders
        if o.invoice in business.overdue()
    }


def test_r061_every_date_is_within_the_year_before_the_reset_day():
    business = plan.generate(DAY)
    start = DAY - timedelta(days=plan.DAYS)
    dates = []
    for order in business.sale_orders:
        dates += [order.date_order, order.delivered_on]
        if order.invoice:
            dates += [order.invoice.invoice_date, order.invoice.paid_on]
    for order in business.purchase_orders:
        dates += [order.date_order, order.received_on]
    dates = [d for d in dates if d is not None]
    assert all(start <= d < DAY for d in dates)
    # Due dates may fall after the reset day: those invoices are not yet due.
    assert any(i.invoice_date_due >= DAY for i in business.invoices)


def _months(dates):
    return {(DAY - d).days // 30 for d in dates}


def test_r063_each_kind_of_record_is_present_across_the_twelve_months():
    business = plan.generate(DAY)
    assert len(business.customers) >= 20
    assert len(business.suppliers) >= 5
    assert len(business.products) >= 10
    quotations = [o for o in business.sale_orders if not o.confirmed]
    confirmed = [o for o in business.sale_orders if o.confirmed]
    assert quotations and confirmed
    twelve = set(range(12))
    assert _months(o.date_order for o in business.sale_orders) == twelve
    assert _months(o.date_order for o in business.purchase_orders) == twelve
    assert _months(i.invoice_date for i in business.invoices) == twelve
    assert business.overdue()
    assert any(i.paid_on for i in business.invoices)
    assert business.stock_moves() > 0
    assert _months(o.delivered_on for o in confirmed) == twelve
    received = [o.received_on for o in business.purchase_orders if o.received_on]
    assert _months(received) == twelve


def test_r063_overdue_invoices_are_a_minority():
    business = plan.generate(DAY)
    assert 0 < len(business.overdue()) < len(business.invoices) // 4


def test_r063_amounts_are_whole_cents_and_quantities_whole_units():
    # C-008, C008-9: at most 2 decimals. No float reaches a total; the JSON-2
    # writer formats cents at the boundary.
    business = plan.generate(DAY)
    lines = [line for o in business.sale_orders + business.purchase_orders for line in o.lines]
    for line in lines:
        assert type(line.quantity) is int and line.quantity > 0
        assert type(line.price_unit_cents) is int and line.price_unit_cents >= 0
    for product in business.products:
        assert type(product.list_price_cents) is int
        assert type(product.standard_price_cents) is int


def _digest(business: plan.Business) -> str:
    text = json.dumps(asdict(business), default=str, sort_keys=True)
    return hashlib.sha256(text.encode()).hexdigest()


# The business for 2026-12-09, recorded when the plan was written. A change
# to the plan, the names or Python's random() must change this value on
# purpose, in the same change, with the reason (R-060).
# Changed on purpose with T-03's last part: an invoice no longer carries an
# external id of its own (Odoo's load cannot give one to a record it did not
# create); the records and dates are unchanged.
PINNED = "65fcd91ba168bc5d23f08d4c393e95c9356575bac3e50830908d9adcabf95c37"


def test_r060_the_business_for_a_fixed_day_is_pinned():
    assert _digest(plan.generate(DAY)) == PINNED


def test_r060_draws_use_random_only():
    # randint, choice and sample are not promised to keep their sequences
    # across Python versions; random() is.
    tree = ast.parse((SEED_DIR / "plan.py").read_text(encoding="utf-8"))
    calls = {
        node.func.attr
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and isinstance(node.func.value, ast.Attribute)
        and node.func.value.attr == "_rng"
    }
    assert calls == {"random"}


def test_r093_every_record_has_a_unique_fixed_external_id():
    business = plan.generate(DAY)
    ids = [p.xml_id for p in business.partners] + [p.xml_id for p in business.products]
    ids += [o.xml_id for o in business.sale_orders] + [o.xml_id for o in business.purchase_orders]
    assert len(ids) == len(set(ids))
    assert all(i.startswith("__odoo_copilot__.") for i in ids)
    # The same ids after a reset on another day.
    other = plan.generate(DAY + timedelta(days=45))
    assert [p.xml_id for p in other.partners] == [p.xml_id for p in business.partners]
    assert {o.xml_id for o in other.sale_orders} == {o.xml_id for o in business.sale_orders}


def test_r093_the_marker_is_not_one_of_the_plans_records():
    from odoo_copilot import marker

    business = plan.generate(DAY)
    assert f"{marker.MODULE}.{marker.NAME}" not in {p.xml_id for p in business.partners}


def test_r062_names_are_invented_and_addresses_unreachable():
    # This checks that every name comes from names.py and that no address
    # can reach anyone. Whether a name in names.py resembles a real brand or
    # place a test cannot tell: that is reviewed with each change to it.
    business = plan.generate(DAY)
    for partner in business.partners:
        assert partner.email.endswith(".example")
    words = set(names.CUSTOMER_WORDS)
    for customer in business.customers:
        assert customer.name.split()[0] in words
    assert {s.name for s in business.suppliers} == {name for name, _ in names.SUPPLIERS}
    assert {p.default_code for p in business.products} == {c for _, c, _, _ in names.PRODUCTS}
