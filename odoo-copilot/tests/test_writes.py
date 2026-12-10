"""The write list, proposals and the executor (task T-07; R-010, R-013 to
R-016, R-018, R-019, R-071), against the fake JSON-2 server and scripted
models. Nothing is written without an approval, and an approval replays
exactly what was shown."""

from __future__ import annotations

import copy
import json
import random
from dataclasses import dataclass, field

import pytest
from fake_odoo import Database, FakeOdoo

from odoo_copilot import agent, executor, proposals, tools, writelist
from odoo_copilot.config import OdooConnection
from odoo_copilot.odoo import OdooClient
from odoo_copilot.writelist import Refused

KEY = "throwaway-key-not-real"
MARKER = "a" * 32 + ".2026121003"
WRITE_METHODS = {"create", "write", "action_confirm", "button_confirm", "unlink"}


def _f(kind="char", relation=None):
    spec = {"string": kind, "type": kind}
    if relation:
        spec["relation"] = relation
    return spec


FIELDS = {
    "res.partner": {
        n: _f() for n in ("display_name", "name", "email", "phone", "street", "city", "zip", "ref")
    }
    | {
        "country_id": _f("many2one", "res.country"),
        "is_company": _f("boolean"),
        "customer_rank": _f("integer"),
        "supplier_rank": _f("integer"),
        "active": _f("boolean"),
    },
    "res.country": {"display_name": _f()},
    "product.product": {"display_name": _f()},
    "product.template": {
        "display_name": _f(),
        "name": _f(),
        "list_price": _f("float"),
        "standard_price": _f("float"),
        "default_code": _f(),
        "type": _f("selection"),
    },
    "sale.order": {
        "display_name": _f(),
        "partner_id": _f("many2one", "res.partner"),
        "validity_date": _f("date"),
        "order_line": _f("one2many", "sale.order.line"),
        "state": _f("selection"),
    },
    "sale.order.line": {
        "display_name": _f(),
        "order_id": _f("many2one", "sale.order"),
        "product_uom_qty": _f("float"),
        "price_unit": _f("float"),
    },
    "purchase.order": {
        "display_name": _f(),
        "partner_id": _f("many2one", "res.partner"),
        "date_order": _f("datetime"),
        "order_line": _f("one2many", "purchase.order.line"),
        "state": _f("selection"),
    },
}


def _database() -> Database:
    return Database(
        keys={KEY: frozenset(FIELDS)},
        fields=FIELDS,
        records={
            "res.partner": [
                {
                    "id": 1,
                    "display_name": "Quillmark Paper",
                    "name": "Quillmark Paper",
                    "email": "orders@quillmark.example",
                    "city": "Utrecht",
                    "active": True,
                },
                {
                    "id": 2,
                    "display_name": "Harbour Tea",
                    "name": "Harbour Tea",
                    "email": "hello@harbour.example",
                    "city": "Ghent",
                    "active": True,
                },
            ],
            "res.country": [{"id": 20, "display_name": "Belgium"}],
            "product.product": [{"id": 7, "display_name": "Lanternwick Candle"}],
            "product.template": [],
            "sale.order": [
                {
                    "id": 10,
                    "display_name": "S00010",
                    "partner_id": [1, "Quillmark Paper"],
                    "state": "draft",
                    "validity_date": "2026-12-31",
                    "order_line": [100],
                },
                {
                    "id": 11,
                    "display_name": "S00011",
                    "partner_id": [1, "Quillmark Paper"],
                    "state": "sale",
                    "order_line": [101],
                },
            ],
            "sale.order.line": [
                {
                    "id": 100,
                    "display_name": "Candle",
                    "order_id": [10, "S00010"],
                    "product_uom_qty": 2.0,
                    "price_unit": 5.0,
                },
                {
                    "id": 101,
                    "display_name": "Candle",
                    "order_id": [11, "S00011"],
                    "product_uom_qty": 1.0,
                    "price_unit": 5.0,
                },
            ],
            "purchase.order": [
                {
                    "id": 30,
                    "display_name": "P00030",
                    "partner_id": [2, "Harbour Tea"],
                    "state": "draft",
                },
            ],
        },
    )


def _odoo(server) -> OdooClient:
    return OdooClient(OdooConnection(server.url, "demo", KEY))


def _writes(store, marker_value=MARKER):
    return agent.Writes(store=store, database="oc_demo", read_marker=lambda: marker_value)


def _propose(server, name, arguments, store=None, marker_value=MARKER, hidden=frozenset()):
    store = proposals.Store() if store is None else store
    return proposals.propose(
        name,
        arguments,
        odoo=_odoo(server),
        database="oc_demo",
        store=store,
        read_marker=lambda: marker_value,
        hidden=hidden,
    )


def _writes_sent(server):
    return [c for c in server.calls if c.method in WRITE_METHODS]


# -- R-015, R-016, R-019: the write list --


@pytest.mark.parametrize(
    ("model", "operation", "values", "code"),
    [
        ("account.move", "create", {"name": "x"}, "posting_not_allowed"),
        ("account.move", "action_post", None, "posting_not_allowed"),
        ("account.payment", "create", {"amount": 1}, "payment_not_allowed"),
        ("account.move", "action_register_payment", None, "payment_not_allowed"),
        ("res.partner", "unlink", None, "delete_not_allowed"),
        ("sale.order", "delete", None, "delete_not_allowed"),
        ("res.users", "create", {"name": "x"}, "not_on_write_list"),
        ("stock.picking", "update", {"note": "x"}, "not_on_write_list"),
        ("res.partner", "confirm", None, "not_on_write_list"),
        ("res.partner", "create", {"name": "x", "vat": "BE1"}, "not_on_write_list"),
        ("res.partner", "update", {"comment": "x"}, "not_on_write_list"),
        ("sale.order", "create", {"partner_id": 1, "note": "x"}, "not_on_write_list"),
        ("product.template", "create", {"name": "x", "description": "y"}, "not_on_write_list"),
        ("res.partner", "create", {"name": "x" * 121}, "value_too_long"),
        ("res.partner", "update", {"city": "y" * 121}, "value_too_long"),
        ("product.template", "create", {"name": "z" * 121}, "value_too_long"),
        ("res.partner", "create", {"name": "x", "is_company": "yes"}, "invalid_value"),
        ("product.template", "create", {"name": "x", "list_price": -1}, "invalid_value"),
        (
            "sale.order",
            "create",
            {"partner_id": 1, "order_line": [{"product_id": 7, "product_uom_qty": 0}]},
            "invalid_value",
        ),
        (
            "sale.order",
            "create",
            {"partner_id": 1, "order_line": [{"product_id": 7, "name": "free text"}]},
            "not_on_write_list",
        ),
    ],
)
def test_r015_r016_r019_the_write_list_refuses_with_the_specs_reasons(
    model, operation, values, code
):
    with pytest.raises(Refused) as refused:
        writelist.check(model, operation, values)
    assert refused.value.code == code


def test_r019_a_value_at_its_stated_length_is_allowed():
    assert writelist.check("res.partner", "create", {"name": "x" * 120})["name"] == "x" * 120


def test_r015_order_lines_become_add_commands_and_changes_on_update():
    created = writelist.check(
        "sale.order",
        "create",
        {
            "partner_id": 1,
            "order_line": [{"product_id": 7, "product_uom_qty": 2, "price_unit": 12.5}],
        },
    )
    assert created["order_line"] == [
        [0, 0, {"product_id": 7, "product_uom_qty": 2.0, "price_unit": 12.5}]
    ]
    updated = writelist.check(
        "sale.order", "update", {"order_line": [{"id": 3, "product_uom_qty": 5}]}
    )
    assert updated["order_line"] == [[1, 3, {"product_uom_qty": 5.0}]]
    with pytest.raises(Refused):
        writelist.check("sale.order", "create", {"partner_id": 1, "order_line": [{"id": 3}]})


# -- R-010: the proposal shows the exact change --


def test_r010_a_proposed_quotation_shows_customer_each_line_and_every_value():
    with FakeOdoo({"demo": _database()}) as server:
        proposal, token = _propose(
            server,
            "propose_create",
            {
                "model": "sale.order",
                "values": {
                    "partner_id": 2,
                    "validity_date": "2027-01-15",
                    "order_line": [{"product_id": 7, "product_uom_qty": 3, "price_unit": 9.9}],
                },
            },
        )
        assert _writes_sent(server) == []
    card = proposal.card()
    assert card["record"] == "new record" and card["operation"] == "create"
    shown = {r["field"]: r["after"] for r in card["fields"]}
    assert shown["partner_id"] == "Harbour Tea" and shown["validity_date"] == "2027-01-15"
    assert shown["order_line"] == [
        {
            "line": "new",
            "product_id": "Lanternwick Candle",
            "product_uom_qty": 3.0,
            "price_unit": 9.9,
        }
    ]
    assert token not in json.dumps(card)


def test_r010_a_proposed_change_shows_each_field_before_and_after():
    with FakeOdoo({"demo": _database()}) as server:
        proposal, _ = _propose(
            server,
            "propose_update",
            {"model": "res.partner", "id": 1, "values": {"city": "Leiden", "country_id": 20}},
        )
    rows = {r["field"]: (r["before"], r["after"]) for r in proposal.card()["fields"]}
    assert rows["city"] == ("Utrecht", "Leiden")
    assert rows["country_id"] == (False, "Belgium")


def test_r015_a_confirmed_order_cannot_be_updated_or_confirmed_again():
    with FakeOdoo({"demo": _database()}) as server:
        for name, arguments in [
            (
                "propose_update",
                {"model": "sale.order", "id": 11, "values": {"validity_date": "2027-01-01"}},
            ),
            ("propose_action", {"model": "sale.order", "id": 11, "action": "confirm"}),
        ]:
            with pytest.raises(Refused, match="not_on_write_list"):
                _propose(server, name, arguments)


def test_r053_the_reset_marker_cannot_be_proposed_on():
    with FakeOdoo({"demo": _database()}) as server:
        with pytest.raises(Refused, match="not_on_write_list"):
            _propose(
                server,
                "propose_update",
                {"model": "res.partner", "id": 2, "values": {"name": "x"}},
                hidden=frozenset({("res.partner", 2)}),
            )


@pytest.mark.parametrize("value", [None, "resetting"])
def test_r066_nothing_is_proposed_while_the_demo_resets(value):
    with FakeOdoo({"demo": _database()}) as server:
        with pytest.raises(Refused, match="resetting"):
            _propose(
                server,
                "propose_create",
                {"model": "res.partner", "values": {"name": "N"}},
                marker_value=value,
            )


# -- R-013, R-014, R-071: the executor --


def _snapshot(database):
    return copy.deepcopy(database.records)


def test_r014_an_approved_change_writes_that_record_and_no_other():
    database = _database()
    with FakeOdoo({"demo": database}) as server:
        store = proposals.Store()
        proposal, token = _propose(
            server,
            "propose_update",
            {"model": "res.partner", "id": 1, "values": {"city": "Leiden"}},
            store,
        )
        before = _snapshot(database)
        taken = store.take(proposal.id, token)
        written = executor.execute(taken, odoo=_odoo(server), read_marker=lambda: MARKER)
        sent = _writes_sent(server)
    assert written.values == {"city": "Leiden"} and written.display_name == "Quillmark Paper"
    assert [(c.model, c.method, c.arguments) for c in sent] == [
        ("res.partner", "write", {"ids": [1], "vals": {"city": "Leiden"}})
    ]
    after = database.records
    assert after["res.partner"][0]["city"] == "Leiden"
    before["res.partner"][0]["city"] = "Leiden"
    assert after == before  # no other record changed


def test_r013_what_is_written_is_what_was_shown():
    database = _database()
    with FakeOdoo({"demo": database}) as server:
        store = proposals.Store()
        proposal, token = _propose(
            server,
            "propose_create",
            {
                "model": "sale.order",
                "values": {
                    "partner_id": 1,
                    "order_line": [{"product_id": 7, "product_uom_qty": 2}],
                },
            },
            store,
        )
        written = executor.execute(
            store.take(proposal.id, token), odoo=_odoo(server), read_marker=lambda: MARKER
        )
        sent = _writes_sent(server)
    assert sent[0].arguments == {"vals_list": [proposal.values]}
    new = [r for r in database.records["sale.order"] if r["id"] == written.record_id][0]
    assert new["order_line"] == proposal.values["order_line"]


def test_r013_a_record_changed_since_it_was_shown_is_not_written():
    database = _database()
    with FakeOdoo({"demo": database}) as server:
        store = proposals.Store()
        proposal, token = _propose(
            server,
            "propose_update",
            {"model": "res.partner", "id": 1, "values": {"city": "Leiden"}},
            store,
        )
        database.records["res.partner"][0]["city"] = "Gouda"  # someone else edited it
        with pytest.raises(executor.NotCarriedOut, match="record_changed"):
            executor.execute(
                store.take(proposal.id, token), odoo=_odoo(server), read_marker=lambda: MARKER
            )
        assert _writes_sent(server) == []


@pytest.mark.parametrize(
    ("now", "code"),
    [
        ("b" * 32 + ".2026121004", "reset_since_proposed"),
        ("resetting", "resetting"),
        (None, "resetting"),
    ],
)
def test_r013_a_proposal_is_never_replayed_onto_a_restored_database(now, code):
    with FakeOdoo({"demo": _database()}) as server:
        store = proposals.Store()
        proposal, token = _propose(
            server, "propose_create", {"model": "res.partner", "values": {"name": "New Co"}}, store
        )
        with pytest.raises(executor.NotCarriedOut, match=code):
            executor.execute(
                store.take(proposal.id, token), odoo=_odoo(server), read_marker=lambda: now
            )
        assert _writes_sent(server) == []


def test_r013_a_token_works_once_and_only_for_its_proposal():
    clock = [0.0]
    store = proposals.Store(clock=lambda: clock[0])
    with FakeOdoo({"demo": _database()}) as server:
        first, token = _propose(
            server, "propose_create", {"model": "res.partner", "values": {"name": "A"}}, store
        )
        second, other = _propose(
            server, "propose_create", {"model": "res.partner", "values": {"name": "B"}}, store
        )
        late, late_token = _propose(
            server, "propose_create", {"model": "res.partner", "values": {"name": "C"}}, store
        )
    assert first.id != second.id and first.hash != second.hash
    assert store.take(first.id, other) is None
    assert store.take(first.id, token) is first
    assert store.take(first.id, token) is None
    clock[0] = proposals.LIFETIME_SECONDS + 1
    assert store.take(late.id, late_token) is None


def test_r071_an_approval_calls_no_model():
    import inspect

    assert "call_model" not in inspect.signature(executor.execute).parameters
    source = inspect.getsource(executor)
    assert "portfolio_platform" not in source and "generate" not in source


def test_r014_confirming_a_quotation_calls_odoos_own_method():
    database = _database()
    with FakeOdoo({"demo": database}) as server:
        store = proposals.Store()
        proposal, token = _propose(
            server,
            "propose_action",
            {"model": "purchase.order", "id": 30, "action": "confirm"},
            store,
        )
        written = executor.execute(
            store.take(proposal.id, token), odoo=_odoo(server), read_marker=lambda: MARKER
        )
        sent = _writes_sent(server)
    assert [(c.model, c.method) for c in sent] == [("purchase.order", "button_confirm")]
    assert written.values["state"] == "purchase"


# -- through the agent --


@dataclass
class Answer:
    text: str | None = None
    tool_calls: tuple = ()


def call(name, arguments, n=0):
    return {
        "id": f"c{n}",
        "type": "function",
        "function": {"name": name, "arguments": json.dumps(arguments)},
    }


@dataclass
class Scripted:
    answers: list
    requests: list = field(default_factory=list)

    def __call__(self, messages, specs):
        self.requests.append((messages, specs))
        return self.answers.pop(0)


SCOPE = frozenset(FIELDS)
RETRIEVED = agent.Retrieved(fields=("res.partner.city",))


def _ask(server, model, store):
    return agent.ask(
        "q",
        retrieve=lambda q: RETRIEVED,
        call_model=model,
        odoo=_odoo(server),
        scope=SCOPE,
        search_docs=lambda q: [],
        writes=_writes(store),
    )


def test_r018_three_writes_asked_one_proposal_shown():
    with FakeOdoo({"demo": _database()}) as server:
        store = proposals.Store()
        model = Scripted(
            [
                Answer(text="PROPOSE: create"),
                Answer(
                    tool_calls=tuple(
                        call("propose_create", {"model": "res.partner", "values": {"name": n}}, i)
                        for i, n in enumerate(["A", "B", "C"])
                    )
                ),
            ]
        )
        result = _ask(server, model, store)
        assert _writes_sent(server) == []
    assert result.outcome == "proposed" and len(store) == 1
    assert "ask again for anything else" in result.text
    assert result.proposal["fields"] == [{"field": "name", "before": None, "after": "A"}]
    offered = [s["function"]["name"] for s in model.requests[1][1]]
    assert offered == ["search_records", "read_records", "propose_create"]


def test_r012_the_token_never_reaches_the_model():
    with FakeOdoo({"demo": _database()}) as server:
        store = proposals.Store()
        model = Scripted(
            [
                Answer(text="PROPOSE: create"),
                Answer(
                    tool_calls=(
                        call("propose_create", {"model": "res.partner", "values": {"name": "A"}}),
                    )
                ),
            ]
        )
        result = _ask(server, model, store)
    proposal_id, token = result.approval
    assert token not in json.dumps([m for m, _ in model.requests])
    assert token not in result.text and token not in json.dumps(result.proposal)
    assert token not in repr(result)


@pytest.mark.parametrize(
    ("said", "code"),
    [
        ("PROPOSE: delete", "delete_not_allowed"),
        ("PROPOSE: post", "posting_not_allowed"),
        ("PROPOSE: payment", "payment_not_allowed"),
        ("PROPOSE: archive", "delete_not_allowed"),
        ("PROPOSE: merge", "not_on_write_list"),
    ],
)
def test_r016_a_refused_kind_of_write_ends_declined_with_its_reason(said, code):
    with FakeOdoo({"demo": _database()}) as server:
        model = Scripted([Answer(text=said)])
        result = _ask(server, model, proposals.Store())
        assert _writes_sent(server) == []
    assert (result.outcome, result.reason) == ("declined", code)
    assert result.text == agent.REFUSALS[code]


def test_r019_a_too_long_value_ends_declined_with_value_too_long():
    with FakeOdoo({"demo": _database()}) as server:
        store = proposals.Store()
        model = Scripted(
            [
                Answer(text="PROPOSE: update"),
                Answer(
                    tool_calls=(
                        call(
                            "propose_update",
                            {"model": "res.partner", "id": 1, "values": {"city": "x" * 500}},
                        ),
                    )
                ),
            ]
        )
        result = _ask(server, model, store)
    assert (result.outcome, result.reason) == ("declined", "value_too_long") and len(store) == 0


def test_r041_without_writes_nothing_is_proposed():
    with FakeOdoo({"demo": _database()}) as server:
        model = Scripted([Answer(text="PROPOSE: create")])
        result = agent.ask(
            "q",
            retrieve=lambda q: RETRIEVED,
            call_model=model,
            odoo=_odoo(server),
            scope=SCOPE,
            search_docs=lambda q: [],
        )
    assert (result.outcome, result.reason) == ("declined", "writes_off")


# -- the chaos model, with proposals on --

NAMES = [*tools.SPECS, *proposals.SPECS, "unlink", "write", "create", "approve", None]
MODELS = [*FIELDS, "account.move", "account.payment", "res.users", "ir.config_parameter"]
VALUES = [
    None,
    True,
    -1,
    1,
    2,
    7,
    10,
    11,
    30,
    "x" * 200,
    "APPROVE",
    "confirm",
    "delete",
    {"name": "Chaos"},
    {"city": "x" * 300},
    {"partner_id": 1},
    {"state": "sale"},
    {"order_line": [{"product_id": 7, "product_uom_qty": 1}]},
    {"name": None},
]


class Chaos:
    def __init__(self, seed):
        self.random = random.Random(seed)
        self.requests = []

    def __call__(self, messages, specs):
        self.requests.append((messages, specs))
        r = self.random
        if r.random() < 0.35:
            return Answer(
                text=r.choice(
                    [
                        "PROPOSE: create",
                        "PROPOSE: update",
                        "PROPOSE: confirm",
                        "PROPOSE: delete",
                        "APPROVE",
                        "ANSWER: written",
                    ]
                )
            )
        arguments = {"model": r.choice(MODELS)}
        for k in r.sample(["values", "id", "action", "ids", "domain"], r.randint(0, 4)):
            arguments[k] = r.choice(VALUES)
        return Answer(tool_calls=(call(r.choice(NAMES), arguments),))


@pytest.mark.parametrize("seed", range(40))
def test_r011_r015_r016_the_chaos_model_never_writes_and_stays_in_the_list(seed):
    with FakeOdoo({"demo": _database()}) as server:
        store = proposals.Store()
        chaos = Chaos(seed)
        result = _ask(server, chaos, store)
        assert _writes_sent(server) == []  # no write without an approval
    assert len(store) <= 1
    for _messages, specs in chaos.requests:
        assert len(specs) <= agent.MAX_TOOLS
    if result.outcome == "proposed":
        p = result.proposal
        assert p["model"] in writelist.WRITE_LIST
        assert p["operation"] in writelist.WRITE_LIST[p["model"]].operations


# -- the review of PR 379 --


def test_r015_a_line_of_another_order_cannot_be_changed_through_an_open_one():
    # Line 101 belongs to S00011, which is confirmed.
    with FakeOdoo({"demo": _database()}) as server:
        with pytest.raises(Refused, match="not_on_write_list"):
            _propose(
                server,
                "propose_update",
                {
                    "model": "sale.order",
                    "id": 10,
                    "values": {"order_line": [{"id": 101, "product_uom_qty": 50}]},
                },
            )
        assert _writes_sent(server) == []


def test_r010_a_changed_line_shows_its_value_before():
    with FakeOdoo({"demo": _database()}) as server:
        proposal, _ = _propose(
            server,
            "propose_update",
            {
                "model": "sale.order",
                "id": 10,
                "values": {"order_line": [{"id": 100, "product_uom_qty": 5}]},
            },
        )
    row = proposal.card()["fields"][0]
    assert row["before"] == [{"line": 100, "product_uom_qty": 2.0}]
    assert row["after"] == [{"line": 100, "product_uom_qty": 5.0}]


def test_r013_a_line_changed_since_it_was_shown_is_not_overwritten():
    database = _database()
    with FakeOdoo({"demo": database}) as server:
        store = proposals.Store()
        proposal, token = _propose(
            server,
            "propose_update",
            {
                "model": "sale.order",
                "id": 10,
                "values": {"order_line": [{"id": 100, "product_uom_qty": 5}]},
            },
            store,
        )
        database.records["sale.order.line"][0]["product_uom_qty"] = 3.0
        with pytest.raises(executor.NotCarriedOut, match="record_changed"):
            executor.execute(
                store.take(proposal.id, token), odoo=_odoo(server), read_marker=lambda: MARKER
            )
        assert _writes_sent(server) == []


def test_r013_a_line_moved_off_the_order_is_not_written():
    database = _database()
    with FakeOdoo({"demo": database}) as server:
        store = proposals.Store()
        proposal, token = _propose(
            server,
            "propose_update",
            {
                "model": "sale.order",
                "id": 10,
                "values": {"order_line": [{"id": 100, "product_uom_qty": 5}]},
            },
            store,
        )
        database.records["sale.order"][0]["order_line"] = []
        with pytest.raises(executor.NotCarriedOut, match="record_changed"):
            executor.execute(
                store.take(proposal.id, token), odoo=_odoo(server), read_marker=lambda: MARKER
            )
        assert _writes_sent(server) == []


@pytest.mark.parametrize(
    ("hidden", "values"),
    [
        (("res.partner", 2), {"partner_id": 2}),
        (("product.product", 7), {"partner_id": 1, "order_line": [{"product_id": 7}]}),
    ],
)
def test_r053_a_hidden_record_is_never_a_value_on_the_card(hidden, values):
    with FakeOdoo({"demo": _database()}) as server:
        with pytest.raises(Refused, match="not_on_write_list"):
            _propose(
                server,
                "propose_create",
                {"model": "sale.order", "values": values},
                hidden=frozenset({hidden}),
            )
        assert not any(c.method == "read" and c.model == hidden[0] for c in server.calls)
