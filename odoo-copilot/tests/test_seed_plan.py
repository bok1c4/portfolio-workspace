"""The seed generator's business for a reset day (R-060 to R-063, R-093)."""

import ast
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
    late = {i.xml_id: (first.reset_day - i.invoice_date_due).days for i in first.overdue()}
    later = {i.xml_id: (second.reset_day - i.invoice_date_due).days for i in second.overdue()}
    assert late and late == later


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


def test_r063_amounts_carry_at_most_two_decimals():
    # C-008, C008-9: quantities and unit prices carry at most 2 places.
    business = plan.generate(DAY)
    lines = [line for o in business.sale_orders + business.purchase_orders for line in o.lines]
    for value in [x for line in lines for x in (line.quantity, line.price_unit)]:
        assert round(value, 2) == value


def test_r093_every_record_has_a_unique_fixed_external_id():
    business = plan.generate(DAY)
    ids = [p.xml_id for p in business.partners] + [p.xml_id for p in business.products]
    ids += [o.xml_id for o in business.sale_orders] + [o.xml_id for o in business.purchase_orders]
    ids += [i.xml_id for i in business.invoices]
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
    business = plan.generate(DAY)
    for partner in business.partners:
        assert partner.email.endswith(".example")
    words = set(names.CUSTOMER_WORDS)
    for customer in business.customers:
        assert customer.name.split()[0] in words
    assert {s.name for s in business.suppliers} == {name for name, _ in names.SUPPLIERS}
    assert {p.default_code for p in business.products} == {c for _, c, _, _ in names.PRODUCTS}
