"""C-007's five tools for ``doc-intake``, and their fake (task T-10; R-080
to R-097; contracts/c-007-draft-record-creation.md).

Most tests run on both sides of the contract: the backend's service over
the fake JSON-2 server's ``di_demo`` with its keys in a throwaway Postgres,
and the fake of C-007 that ``doc-intake`` builds against (R-089)."""

from __future__ import annotations

import ast
import copy
import threading
import time
import zlib
from datetime import UTC, datetime, timedelta
from pathlib import Path

import c007_odoo
import pytest
from fake_odoo import FakeOdoo
from test_audit import conn  # noqa: F401  (the throwaway oc_app fixture)

from odoo_copilot import audit
from odoo_copilot.c007 import checks, fake, keys, service
from odoo_copilot.c007.odoo_side import OdooBackend
from odoo_copilot.config import OdooConnection
from odoo_copilot.odoo import OdooClient, OdooError

T0 = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)

# C-007's examples, as the contract writes them.
LOOKUP = {"vat": "XX123456789"}
LOOKED_UP = {
    "ok": True,
    "vendors": [{"id": 7, "name": "Example Supplies Ltd", "vat": "XX123456789"}],
}
REQUEST = {
    "idempotency_key": "rev-000184",
    "acceptance": {
        "role": "demo_visitor",
        "review_item": "rev-000184",
        "accepted_at": "2026-12-09T14:02:11Z",
    },
    "source_document": "doc-invoice-0012",
    "vendor_id": 7,
    "bill_reference": "INV-5531",
    "bill_date": "2026-11-28",
    "currency": "EUR",
    "lines": [
        {"description": "Paper cups, 1,000", "quantity": "2", "unit_price": "40.00", "tax_ids": [3]}
    ],
    "stated_totals": {"untaxed": "80.00", "tax": "16.00", "total": "96.00"},
}
BILL = {
    "id": 123,
    "state": "draft",
    "vendor_id": 7,
    "vendor_name": "Example Supplies Ltd",
    "bill_reference": "INV-5531",
    "bill_date": "2026-11-28",
    "due_date": "2026-12-28",
    "currency": "EUR",
    "source_document": "doc-invoice-0012",
    "lines": [
        {
            "description": "Paper cups, 1,000",
            "quantity": "2",
            "unit_price": "40.00",
            "tax_ids": [3],
            "subtotal": "80.00",
        }
    ],
    "computed_totals": {"untaxed": "80.00", "tax": "16.00", "total": "96.00"},
    "totals_match": True,
}


def request(**changes):
    sent = copy.deepcopy(REQUEST)
    if "key" in changes:
        key = changes.pop("key")
        sent["idempotency_key"] = key
        sent["acceptance"]["review_item"] = key
    sent.update(changes)
    return sent


class Side:
    """One side of the contract: ``call`` and what it wrote."""

    def __init__(self, svc, bills, db=None):
        self.svc, self._bills, self.db = svc, bills, db

    def call(self, tool, arguments=None):
        return self.svc.call(tool, {} if arguments is None else arguments)

    def bills(self):
        return self._bills()


@pytest.fixture
def odoo_side(conn):  # noqa: F811
    db = c007_odoo.database()
    with FakeOdoo({"di_demo": db}) as server:
        keys.migrate(conn)
        client = OdooClient(OdooConnection(server.url, "di_demo", c007_odoo.KEY))
        svc = service.Service(OdooBackend(client), keys.PostgresKeys(conn), clock=lambda: T0)
        side = Side(svc, lambda: c007_odoo.bills(db), db)
        side.server = server
        yield side
        svc.close()


@pytest.fixture
def fake_side():
    svc = fake.fake(clock=lambda: T0)
    yield Side(svc, lambda: list(svc._backend.bills))
    svc.close()


@pytest.fixture(params=["odoo", "fake"])
def side(request):
    return request.getfixturevalue(f"{request.param}_side")


# -- R-089: the contract's examples on both sides --


def test_r089_the_contracts_examples_get_the_contracts_answers(side):
    assert side.call("lookup_vendors", LOOKUP) == LOOKED_UP
    first = side.call("create_draft_vendor_bill", REQUEST)
    assert first["ok"] and first["created"] is True
    assert first["bill"] == BILL
    again = side.call("create_draft_vendor_bill", REQUEST)
    assert again["created"] is False and again["bill"] == BILL
    assert len(side.bills()) == 1


def test_r089_a_refusal_has_the_contracts_shape(side):
    refused = side.call("create_draft_vendor_bill", request(vendor_id=99))
    assert refused == {
        "ok": False,
        "code": "vendor_unknown",
        "message": "No vendor with id 99 in this database.",
    }


DOCUMENTED = [
    ("vendor_unknown", lambda: request(vendor_id=99)),
    ("tax_unknown", lambda: request(lines=[{**REQUEST["lines"][0], "tax_ids": [5]}])),
    ("currency_inactive", lambda: request(currency="GBP", stated_totals=None)),
    ("validation_error", lambda: request(bill_reference=fake.VALIDATION_ERROR)),
    ("period_limit", lambda: request(bill_reference=fake.PERIOD_FULL)),
    ("not_approved", lambda: {k: v for k, v in REQUEST.items() if k != "acceptance"}),
    ("timeout", lambda: request(bill_reference=fake.TIMEOUT)),
    ("odoo_unreachable", lambda: request(bill_reference=fake.UNREACHABLE)),
    ("invalid_request", lambda: request(lines=[])),
]


@pytest.mark.parametrize(("code", "make"), DOCUMENTED, ids=[c for c, _ in DOCUMENTED])
def test_r089_the_fake_gives_each_refusal_for_its_documented_input(fake_side, code, make):
    sent = make()
    if sent.get("stated_totals") is None:
        sent.pop("stated_totals", None)
    assert fake_side.call("create_draft_vendor_bill", sent)["code"] == code


def test_r089_the_fake_gives_duplicate_key_and_settles_a_timeout_on_retry(fake_side):
    fake_side.call("create_draft_vendor_bill", REQUEST)
    other = request(bill_reference="INV-5532")
    assert fake_side.call("create_draft_vendor_bill", other)["code"] == "duplicate_key"
    lost = request(key="rev-lost", bill_reference=fake.TIMEOUT)
    assert fake_side.call("create_draft_vendor_bill", lost)["code"] == "timeout"
    retry = fake_side.call("create_draft_vendor_bill", lost)
    assert retry["ok"] and retry["created"] is False
    assert sum(1 for b in fake_side.bills()) == 2  # the first request's, and the lost one


def test_r089_every_code_of_the_contract_is_documented_in_the_fake():
    doc = fake.__doc__
    assert all(f"``{code}``" in doc for code in checks.CODES)


# -- R-080: lookups --


def test_r080_lookups_list_only_the_intake_databases_own_records(side):
    vendors = side.call("lookup_vendors")["vendors"]
    assert [v["id"] for v in vendors] == [7, 8]  # not Odoo's own supplier
    taxes = side.call("lookup_purchase_taxes")
    assert taxes == {
        "ok": True,
        "taxes": [
            {"id": 3, "name": "Purchase 20%", "rate": "20.00", "price_include": False},
            {"id": 4, "name": "Purchase 9%", "rate": "9.00", "price_include": False},
        ],
    }
    currencies = side.call("lookup_currencies")
    assert currencies == {
        "ok": True,
        "currencies": [{"code": "EUR", "decimals": 2}, {"code": "USD", "decimals": 2}],
    }


@pytest.mark.parametrize(
    ("arguments", "ids"),
    [
        ({"vat": "XX123456789"}, [7]),
        ({"vat": "xx123456789"}, []),  # exactly
        ({"name": "example supplies ltd"}, [7]),  # whole name, ignoring case
        ({"name": "Example"}, []),
        ({"name": "Example Supplies Ltd", "vat": "XX987654321"}, []),
        ({}, [7, 8]),
    ],
)
def test_r080_lookup_vendors_matches_vat_exactly_and_the_whole_name(side, arguments, ids):
    assert [v["id"] for v in side.call("lookup_vendors", arguments)["vendors"]] == ids


# -- R-081, R-082, R-085: the draft --


def test_r081_r085_a_valid_request_makes_one_draft_with_what_was_asked(odoo_side):
    sent = request(due_date="2027-01-15")
    result = odoo_side.call("create_draft_vendor_bill", sent)
    [move] = odoo_side.bills()
    assert result["bill"]["id"] == move["id"]
    assert move["move_type"] == "in_invoice" and move["state"] == "draft"
    assert move["partner_id"][0] == 7 and move["ref"] == "INV-5531"
    assert move["invoice_date"] == "2026-11-28" and move["invoice_date_due"] == "2027-01-15"
    assert move["currency_id"][0] == 1
    assert move["invoice_origin"] == "doc-invoice-0012"  # R-085
    assert result["bill"]["source_document"] == "doc-invoice-0012"
    [line] = odoo_side.db.records["account.move.line"]
    assert (line["name"], line["quantity"], line["price_unit"], line["tax_ids"]) == (
        "Paper cups, 1,000",
        2.0,
        40.0,
        [3],
    )
    # Nothing else in Odoo was made or changed: no vendor, tax or currency.
    writes = [c for c in odoo_side.server.calls if c.method in ("create", "write")]
    assert [(c.model, c.method) for c in writes] == [("account.move", "create")]


def test_r082_a_second_key_for_the_same_vendor_and_reference_makes_a_second_draft(side):
    side.call("create_draft_vendor_bill", REQUEST)
    second = side.call("create_draft_vendor_bill", request(key="rev-000185"))
    assert second["created"] is True
    assert len(side.bills()) == 2


# -- R-083: retries --


def test_r083_the_same_request_twice_makes_one_bill_and_both_results_name_it(side):
    first = side.call("create_draft_vendor_bill", REQUEST)
    later = copy.deepcopy(REQUEST)
    later["acceptance"]["accepted_at"] = "2026-12-09T15:00:00Z"  # not content
    again = side.call("create_draft_vendor_bill", later)
    assert len(side.bills()) == 1
    assert again["bill"]["id"] == first["bill"]["id"] and again["created"] is False


@pytest.mark.parametrize(
    "change",
    [
        {"bill_reference": "INV-5532"},
        {"stated_totals": {"untaxed": "80.00", "tax": "16.00", "total": "96.01"}},
        {"lines": [{**REQUEST["lines"][0], "quantity": "3"}]},
    ],
)
def test_r083_the_same_key_with_other_content_is_duplicate_key(side, change):
    side.call("create_draft_vendor_bill", REQUEST)
    refused = side.call("create_draft_vendor_bill", request(**change))
    assert refused["code"] == "duplicate_key"
    assert len(side.bills()) == 1


def test_r083_after_a_reset_the_same_key_makes_a_new_bill(odoo_side):
    odoo_side.call("create_draft_vendor_bill", REQUEST)
    c007_odoo.set_marker(odoo_side.db, "d" * 32 + ".2026121103")
    again = odoo_side.call("create_draft_vendor_bill", REQUEST)
    assert again["created"] is True and len(odoo_side.bills()) == 2


def test_r083_two_requests_with_one_key_at_once_make_one_bill(side):
    got, barrier = [], threading.Barrier(6)

    def send():
        barrier.wait()
        got.append(side.call("create_draft_vendor_bill", REQUEST))

    workers = [threading.Thread(target=send) for _ in range(6)]
    for w in workers:
        w.start()
    for w in workers:
        w.join()
    assert len(side.bills()) == 1
    assert sorted(r["created"] for r in got) == [False] * 5 + [True]


# -- R-084: totals --


def test_r084_a_stated_total_that_differs_is_reported_not_refused(side):
    stated = {"untaxed": "80.00", "tax": "16.01", "total": "96.01"}
    result = side.call("create_draft_vendor_bill", request(stated_totals=stated))
    assert result["created"] is True and result["bill"]["totals_match"] is False
    assert result["bill"]["computed_totals"] == BILL["computed_totals"]


def test_r084_totals_match_is_null_without_stated_totals(side):
    sent = request()
    del sent["stated_totals"]
    assert side.call("create_draft_vendor_bill", sent)["bill"]["totals_match"] is None


def test_r084_tax_is_rounded_per_line(side):
    lines = [
        {"description": "A", "quantity": "1", "unit_price": "0.05", "tax_ids": [4]},
        {"description": "B", "quantity": "1", "unit_price": "0.05", "tax_ids": [4]},
    ]
    sent = request(lines=lines, stated_totals={"untaxed": "0.10", "tax": "0.00", "total": "0.10"})
    bill = side.call("create_draft_vendor_bill", sent)["bill"]
    # 9% of 0.05 is 0.0045, rounded per line to 0.00 twice; rounded globally
    # it would be 9% of 0.10, 0.01.
    assert bill["computed_totals"] == {"untaxed": "0.10", "tax": "0.00", "total": "0.10"}
    assert bill["totals_match"] is True


# -- R-086: the acceptance --


@pytest.mark.parametrize(
    "acceptance",
    [
        None,
        {},
        {"role": "demo_visitor", "review_item": "rev-000184"},
        {"role": "admin", "review_item": "rev-000184", "accepted_at": "2026-12-09T14:02:11Z"},
        {"role": "demo_visitor", "review_item": "", "accepted_at": "2026-12-09T14:02:11Z"},
        {"role": "demo_visitor", "review_item": "rev-000184", "accepted_at": "yesterday"},
        {
            "role": "demo_visitor",
            "review_item": "rev-000184",
            "accepted_at": "2026-13-09T14:02:11Z",
        },
        {
            "role": "demo_visitor",
            "review_item": "rev-000184",
            "accepted_at": "2026-12-09T14:02:11Z",
            "name": "A Person",
        },
    ],
)
def test_r086_no_complete_acceptance_is_not_approved_and_nothing_reaches_odoo(
    odoo_side, acceptance
):
    sent = request()
    if acceptance is None:
        del sent["acceptance"]
    else:
        sent["acceptance"] = acceptance
    assert odoo_side.call("create_draft_vendor_bill", sent)["code"] == "not_approved"
    assert odoo_side.server.calls == [] and odoo_side.bills() == []


# -- R-087: one database, these tools only --


@pytest.mark.parametrize(
    ("tool", "arguments"),
    [
        ("lookup_vendors", {"database": "oc_demo"}),
        ("lookup_purchase_taxes", {"database": "oc_demo"}),
        ("lookup_currencies", {"db": "oc_demo"}),
        ("intake_status", {"database": "oc_demo"}),
        ("create_draft_vendor_bill", {**REQUEST, "database": "oc_demo"}),
        ("search_records", {"model": "res.partner"}),
        ("propose_create", {"model": "res.partner", "values": {}}),
    ],
)
def test_r087_no_argument_names_another_database_and_no_other_tool_runs(odoo_side, tool, arguments):
    assert odoo_side.call(tool, arguments)["code"] == "invalid_request"
    assert odoo_side.server.calls == []


# -- R-088: no model --


def test_r088_nothing_on_the_c007_path_can_call_a_model():
    """No module of ``c007`` imports the agent, retrieval or platform's
    library, which is where every model call is made."""
    folder = Path(service.__file__).parent
    imported = set()
    for path in folder.glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.ImportFrom):
                base = {0: "", 1: "odoo_copilot.c007.", 2: "odoo_copilot."}[node.level]
                imported |= {f"{base}{node.module or ''}".rstrip(".")}
                imported |= {
                    f"{base}{node.module or ''}.{a.name}".replace("..", ".") for a in node.names
                }
            elif isinstance(node, ast.Import):
                imported |= {a.name for a in node.names}
    banned = (
        "odoo_copilot.agent",
        "odoo_copilot.retrieval",
        "odoo_copilot.tools",
        "portfolio_platform",
    )
    assert imported and not any(n.startswith(banned) for n in imported), sorted(imported)


# -- R-091: refusals write nothing --


@pytest.mark.parametrize(
    ("change", "code"),
    [
        ({"vendor_id": 1}, "vendor_unknown"),  # Odoo's own supplier
        ({"vendor_id": 99}, "vendor_unknown"),
        ({"lines": [{**REQUEST["lines"][0], "tax_ids": [2]}]}, "tax_unknown"),  # the chart's
        ({"lines": [{**REQUEST["lines"][0], "tax_ids": [5]}]}, "tax_unknown"),  # in price
        ({"currency": "GBP"}, "currency_inactive"),
        ({"currency": "JPY"}, "currency_inactive"),
    ],
)
def test_r091_an_unknown_vendor_tax_or_currency_writes_nothing(side, change, code):
    assert side.call("create_draft_vendor_bill", request(**change))["code"] == code
    assert side.bills() == []


BAD_SHAPES = [
    {"lines": []},
    {"lines": [REQUEST["lines"][0]] * 51},
    {"lines": "one"},
    {"lines": [{**REQUEST["lines"][0], "quantity": "1.005"}]},
    {"lines": [{**REQUEST["lines"][0], "quantity": 2}]},
    {"lines": [{**REQUEST["lines"][0], "unit_price": "40,00"}]},
    {"lines": [{**REQUEST["lines"][0], "description": "x" * 201}]},
    {"lines": [{**REQUEST["lines"][0], "discount": "10"}]},
    {"lines": [{**REQUEST["lines"][0], "tax_ids": ["3"]}]},
    {"bill_date": "2026-02-30"},
    {"bill_date": "28/11/2026"},
    {"due_date": "2026-12"},
    {"vendor_id": "7"},
    {"vendor_id": True},
    {"currency": "eur"},
    {"bill_reference": "x" * 65},
    {"source_document": ""},
    {"stated_totals": {"untaxed": "80.00", "tax": "16.00"}},
    {"stated_totals": {"untaxed": 80, "tax": "16.00", "total": "96.00"}},
    {"idempotency_key": "rev-other"},
    {"idempotency_key": "x" * 65},
    {"extra": 1},
]


@pytest.mark.parametrize("change", BAD_SHAPES)
def test_r091_a_request_that_breaks_the_shapes_never_reaches_odoo(odoo_side, change):
    result = odoo_side.call("create_draft_vendor_bill", request(**change))
    assert result["code"] == "invalid_request" and result["message"]
    assert odoo_side.server.calls == []


def test_r091_a_request_missing_a_field_is_invalid_request(side):
    sent = request()
    del sent["bill_date"]
    assert side.call("create_draft_vendor_bill", sent)["code"] == "invalid_request"


def test_r091_an_amount_with_other_places_than_the_currencys_writes_nothing(side):
    stated = {"untaxed": "80.0", "tax": "16.00", "total": "96.00"}
    result = side.call("create_draft_vendor_bill", request(stated_totals=stated))
    assert result["code"] == "invalid_request" and side.bills() == []


def test_r091_r115_odoos_refusal_is_validation_error_with_its_message_scrubbed(odoo_side):
    odoo_side.db.records[c007_odoo.FAIL] = ["validation"]
    result = odoo_side.call("create_draft_vendor_bill", REQUEST)
    assert result["code"] == "validation_error"
    assert "due date is before the bill date" in result["message"]
    assert "10.43.0.12" not in result["message"] and c007_odoo.KEY not in result["message"]
    assert odoo_side.bills() == []
    # The key is free again: the corrected request is made.
    assert odoo_side.call("create_draft_vendor_bill", REQUEST)["created"] is True


def test_r091_during_a_reset_every_tool_but_the_status_is_odoo_unreachable(side):
    if side.db is not None:
        c007_odoo.set_marker(side.db, "resetting")
    else:
        side.svc._backend.marker = lambda: "resetting"
    for tool, arguments in [
        ("lookup_vendors", {}),
        ("lookup_purchase_taxes", {}),
        ("lookup_currencies", {}),
        ("create_draft_vendor_bill", REQUEST),
    ]:
        assert side.call(tool, arguments)["code"] == "odoo_unreachable", tool
    assert side.call("intake_status")["odoo_reachable"] is False
    assert side.bills() == []


def test_r091_odoo_down_is_odoo_unreachable(odoo_side):
    odoo_side.server.__exit__(None, None, None)
    assert odoo_side.call("lookup_vendors")["code"] == "odoo_unreachable"
    assert odoo_side.call("intake_status")["odoo_reachable"] is False


def test_r091_a_wrong_backend_key_is_odoo_unreachable_without_detail(conn):  # noqa: F811
    db = c007_odoo.database()
    with FakeOdoo({"di_demo": db}) as server:
        keys.migrate(conn)
        client = OdooClient(OdooConnection(server.url, "di_demo", "not-the-key"))
        svc = service.Service(OdooBackend(client), keys.PostgresKeys(conn))
        result = svc.call("lookup_vendors", {})
        svc.close()
    assert result["code"] == "odoo_unreachable" and "key" not in result["message"]


# -- R-094, R-095: the status --


def test_r094_the_status_answers_reachable_without_indexes_or_a_model(side):
    status = side.call("intake_status")
    assert status == {
        "ok": True,
        "odoo_reachable": True,
        "next_reset": "2026-12-11T03:00:00Z",
        "early_reset_due": False,
    }


def test_r095_the_status_states_an_early_reset_when_it_comes_first():
    early = T0 + timedelta(minutes=20)
    svc = fake.fake(clock=lambda: T0, next_reset=lambda now: (early, True))
    status = svc.call("intake_status", {})
    svc.close()
    assert status["next_reset"] == "2026-12-10T12:20:00Z" and status["early_reset_due"] is True


def test_r095_the_nightly_reset_is_the_next_three_oclock_utc():
    assert service.nightly(datetime(2026, 12, 10, 2, 59, tzinfo=UTC))[0] == datetime(
        2026, 12, 10, 3, 0, tzinfo=UTC
    )
    assert service.nightly(datetime(2026, 12, 10, 3, 0, tzinfo=UTC))[0] == datetime(
        2026, 12, 11, 3, 0, tzinfo=UTC
    )


# -- R-096: 30 seconds --


class Slow(fake.MemoryBackend):
    def __init__(self, seconds):
        super().__init__()
        self.seconds = seconds

    def create_bill(self, bill, currency_id):
        time.sleep(self.seconds)
        return super().create_bill(bill, currency_id)


def test_r096_a_call_held_past_the_deadline_is_timeout_and_the_retry_gets_the_bill():
    backend = Slow(0.6)
    svc = service.Service(backend, fake.MemoryKeys(), deadline_seconds=0.2)
    started = time.monotonic()
    first = svc.call("create_draft_vendor_bill", REQUEST)
    assert first["code"] == "timeout" and time.monotonic() - started < 0.5
    time.sleep(0.8)  # the worker finishes and records the bill under the key
    retry = svc.call("create_draft_vendor_bill", REQUEST)
    svc.close()
    assert retry["ok"] and retry["created"] is False and len(backend.bills) == 1


def test_r096_the_deadline_is_under_thirty_seconds():
    assert service.DEADLINE_SECONDS < 30


def test_r096_a_lost_answer_from_odoo_is_settled_by_the_retry(odoo_side):
    odoo_side.db.records[c007_odoo.FAIL] = ["lost"]  # Odoo makes it; the answer is a 502
    lost = odoo_side.call("create_draft_vendor_bill", REQUEST)
    assert lost["code"] == "odoo_unreachable" and len(odoo_side.bills()) == 1
    retry = odoo_side.call("create_draft_vendor_bill", REQUEST)
    assert retry["ok"] and retry["created"] is False
    assert retry["bill"]["id"] == odoo_side.bills()[0]["id"] and len(odoo_side.bills()) == 1
    # Another key with the same content does not take that bill: it is claimed.
    other = odoo_side.call("create_draft_vendor_bill", request(key="rev-000185"))
    assert other["created"] is True and len(odoo_side.bills()) == 2


# -- R-097: the ceiling --


def test_r097_after_300_bills_in_a_period_the_next_is_period_limit(odoo_side, conn):  # noqa: F811
    for n in range(service.PERIOD_LIMIT):
        conn.execute(
            "INSERT INTO c007_key (key, reset_id, content_hash, started_at, bill_id)"
            " VALUES (%s, %s, 'h', %s, %s)",
            [f"rev-{n}", c007_odoo.MARKER, T0, 10_000 + n],
        )
    result = odoo_side.call("create_draft_vendor_bill", REQUEST)
    assert result["code"] == "period_limit" and odoo_side.bills() == []
    # A reset starts the count again.
    c007_odoo.set_marker(odoo_side.db, "e" * 32 + ".2026121103")
    assert odoo_side.call("create_draft_vendor_bill", REQUEST)["created"] is True


def test_r097_the_299th_and_300th_are_made_and_the_301st_is_not():
    svc = fake.fake()
    made = [
        svc.call("create_draft_vendor_bill", request(key=f"rev-{n}"))
        for n in range(service.PERIOD_LIMIT + 1)
    ]
    svc.close()
    assert all(r["created"] for r in made[:300])
    assert made[300]["code"] == "period_limit"


# -- C007-23 with R-050, R-051: the audit log --


def test_r050_c007_23_every_call_is_audited_with_its_code(odoo_side, conn):  # noqa: F811
    audit.migrate(conn)
    audit.observe(conn, "di_demo", c007_odoo.MARKER, T0)
    recorder = audit.Recorder(
        conn, database="di_demo", actor_kind="consumer", consumer="doc-intake", clock=lambda: T0
    )
    odoo_side.svc._audit = recorder.event
    odoo_side.call("lookup_vendors", LOOKUP)
    made = odoo_side.call("create_draft_vendor_bill", REQUEST)
    odoo_side.call("create_draft_vendor_bill", request(bill_reference="INV-5532"))
    odoo_side.call("create_draft_vendor_bill", request(key="rev-2", vendor_id=99))
    rows = audit.entries(conn, "di_demo")
    assert [(r["action"], r["decision"], r["code"]) for r in rows] == [
        ("lookup_vendors", None, None),
        ("approval", "approved", None),  # the acceptance (C007-10, R-086)
        ("written", None, None),
        ("create_draft_vendor_bill", None, None),
        ("create_draft_vendor_bill", None, "duplicate_key"),
        ("create_draft_vendor_bill", None, "vendor_unknown"),
    ]
    assert all(r["actor_kind"] == "consumer" and r["consumer"] == "doc-intake" for r in rows)
    written = rows[2]
    assert made["audit_entry"] == str(written["id"])
    assert written["record_id"] == made["bill"]["id"]
    assert written["written_values"]["invoice_origin"] == "doc-invoice-0012"
    # R-052: no request id, acceptance time or role in any entry.
    text = repr(rows)
    assert "rev-000184" not in text and "14:02:11" not in text and "demo_visitor" not in text


def test_r083_r096_two_keys_whose_creates_were_lost_each_take_their_own_bill(odoo_side):
    """The same document reviewed twice, as two review items, and both
    creates' answers lost: retried at once, each key takes a different bill
    and none is left behind (PR 386 review, point 1)."""
    a, b = request(key="rev-a"), request(key="rev-b")
    stripes = service._STRIPES
    assert zlib.crc32(b"rev-a") % stripes != zlib.crc32(b"rev-b") % stripes
    for sent in (a, b):
        odoo_side.db.records[c007_odoo.FAIL] = ["lost"]
        assert odoo_side.call("create_draft_vendor_bill", sent)["code"] == "odoo_unreachable"
    assert len(odoo_side.bills()) == 2
    backend = odoo_side.svc._backend
    read = backend.read_bill

    def slow_read(bill_id, decimals):  # widens the window between find and settle
        time.sleep(0.3)
        return read(bill_id, decimals)

    backend.read_bill = slow_read
    got, barrier = {}, threading.Barrier(2)

    def retry(sent):
        barrier.wait()
        got[sent["idempotency_key"]] = odoo_side.call("create_draft_vendor_bill", sent)

    workers = [threading.Thread(target=retry, args=(sent,)) for sent in (a, b)]
    for w in workers:
        w.start()
    for w in workers:
        w.join()
    ids = {k: r["bill"]["id"] for k, r in got.items()}
    assert sorted(ids.values()) == sorted(m["id"] for m in odoo_side.bills())
    assert len(odoo_side.bills()) == 2


def test_r083_a_made_bill_whose_read_was_lost_is_not_made_again(odoo_side):
    backend = odoo_side.svc._backend
    read = backend.read_bill
    calls = []

    def flaky_read(bill_id, decimals):
        calls.append(bill_id)
        if len(calls) == 1:
            raise OdooError("timeout")
        return read(bill_id, decimals)

    backend.read_bill = flaky_read
    assert odoo_side.call("create_draft_vendor_bill", REQUEST)["code"] == "timeout"
    retry = odoo_side.call("create_draft_vendor_bill", REQUEST)
    assert retry["ok"] and retry["created"] is False and len(odoo_side.bills()) == 1


class Unclaimable(fake.MemoryKeys):
    def __init__(self):
        super().__init__()
        self.refuse = True

    def claim(self, key, reset_id, bill_id):
        return False if self.refuse else super().claim(key, reset_id, bill_id)


def test_r083_a_bill_that_cannot_be_claimed_is_timeout_and_the_retry_takes_it():
    keys_ = Unclaimable()
    svc = service.Service(fake.MemoryBackend(), keys_)
    first = svc.call("create_draft_vendor_bill", REQUEST)
    assert first["code"] == "timeout"
    keys_.refuse = False
    retry = svc.call("create_draft_vendor_bill", REQUEST)
    svc.close()
    assert retry["ok"] and retry["created"] is False and len(svc._backend.bills) == 1


def test_r050_a_lost_answer_is_not_recorded_as_not_written(odoo_side, conn):  # noqa: F811
    audit.observe(conn, "di_demo", c007_odoo.MARKER, T0)
    recorder = audit.Recorder(
        conn, database="di_demo", actor_kind="consumer", consumer="doc-intake"
    )
    odoo_side.svc._audit = recorder.event
    odoo_side.db.records[c007_odoo.FAIL] = ["lost"]
    odoo_side.call("create_draft_vendor_bill", REQUEST)
    odoo_side.call("create_draft_vendor_bill", REQUEST)
    odoo_side.db.records[c007_odoo.FAIL] = ["validation"]
    odoo_side.call("create_draft_vendor_bill", request(key="rev-2"))
    # One approval and one write for the one bill (PR 386 review, note 3).
    assert [(r["action"], r["code"]) for r in audit.entries(conn, "di_demo")] == [
        ("approval", None),
        ("create_draft_vendor_bill", "odoo_unreachable"),
        ("written", None),
        ("create_draft_vendor_bill", None),
        ("approval", None),
        ("not_written", None),
        ("create_draft_vendor_bill", "validation_error"),
    ]


def test_r050_on_marker_opens_the_period_before_the_write_is_recorded(odoo_side, conn):  # noqa: F811
    audit.migrate(conn)
    recorder = audit.Recorder(
        conn, database="di_demo", actor_kind="consumer", consumer="doc-intake"
    )
    odoo_side.svc._audit = recorder.event
    odoo_side.svc._on_marker = lambda value: audit.observe(conn, "di_demo", value, T0)
    result = odoo_side.call("create_draft_vendor_bill", REQUEST)
    assert result["created"] is True
    assert [r["action"] for r in audit.entries(conn, "di_demo")][:2] == ["approval", "written"]
