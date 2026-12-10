"""The two sources of the indexes: Odoo's fields through ``fields_get``
(R-030, R-031; OQ-043) and the documentation's pages (R-032, R-033)."""

from pathlib import Path

import pytest
from fake_odoo import PARTNER_FIELDS, Database, FakeOdoo

from odoo_copilot.config import OdooConnection
from odoo_copilot.odoo import OdooClient, OdooError
from odoo_copilot.retrieval import docs, structure

KEY = "throwaway-key-not-real"


def _client(server: FakeOdoo) -> OdooClient:
    return OdooClient(OdooConnection(server.url, "demo", KEY))


def _database(extra: dict | None = None, readable=None) -> Database:
    partner = dict(PARTNER_FIELDS)
    partner["message_ids"] = {"string": "Messages", "type": "one2many", "relation": "mail.message"}
    partner["activity_state"] = {"string": "Activity State", "type": "selection"}
    partner.update(extra or {})
    fields = {
        "res.partner": partner,
        "sale.order": {
            "partner_id": {
                "string": "Customer",
                "type": "many2one",
                "relation": "res.partner",
                "help": "The customer the quotation is for.",
            },
            "state": {
                "string": "Status",
                "type": "selection",
                "selection": [["draft", "Quotation"], ["sale", "Sales Order"]],
            },
        },
    }
    rights = frozenset(fields) if readable is None else frozenset(readable)
    return Database(keys={KEY: rights}, fields=fields)


def _by_reference(entries):
    return {e.reference: e for e in entries}


def test_r030_fields_and_models_are_named_as_the_spec_writes_them():
    with FakeOdoo({"demo": _database()}) as server:
        found = _by_reference(structure.entries(_client(server)))
    assert found["sale.order.partner_id"].kind == "field"
    assert found["sale.order"].kind == "model"
    text = found["sale.order.partner_id"].text
    assert "Customer" in text and "res.partner" in text and "quotation is for" in text
    assert "draft = Quotation" in found["sale.order.state"].text


def test_r031_an_extra_field_of_the_connected_odoo_is_indexed():
    extra = {"x_loyalty_tier": {"string": "Loyalty Tier", "type": "char", "help": "Bronze to gold"}}
    with FakeOdoo({"demo": _database(extra)}) as server:
        found = _by_reference(structure.entries(_client(server)))
    assert "Loyalty Tier" in found["res.partner.x_loyalty_tier"].text


def test_r031_the_message_and_activity_mixins_are_left_out():
    with FakeOdoo({"demo": _database()}) as server:
        found = _by_reference(structure.entries(_client(server)))
    assert "res.partner.message_ids" not in found
    assert "res.partner.activity_state" not in found
    assert "res.partner.name" in found


def test_r031_a_model_the_odoo_does_not_have_is_skipped():
    # The fake holds two of the listed models; the others answer not_found,
    # as a module that is not installed does.
    with FakeOdoo({"demo": _database()}) as server:
        found = structure.entries(_client(server))
    assert {e.reference for e in found if e.kind == "model"} == {"res.partner", "sale.order"}


def test_r031_a_refused_model_stops_the_build():
    # A refusal is a rights problem to fix, not a model to skip silently.
    with FakeOdoo({"demo": _database(readable={"res.partner"})}) as server:
        with pytest.raises(OdooError, match="^access_denied$"):
            structure.entries(_client(server))


def test_r031_the_list_is_the_one_oq043_approved():
    assert len(structure.MODELS) == 25
    assert {"res.partner", "product.template", "sale.order", "purchase.order"} <= set(
        structure.MODELS
    )
    assert {"account.move", "stock.picking", "uom.uom"} <= set(structure.MODELS)


def _page(root: Path, path: str, body: str) -> None:
    for folder in docs.FOLDERS:
        (root / "content" / folder).mkdir(parents=True, exist_ok=True)
    file = root / "content" / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(body, encoding="utf-8")


PAGE = """\
:show-content:

=====================
Create a quotation
=====================

.. image:: quotation/form.png
   :alt: The quotation form.

Open the Sales app and click **New**. Choose the customer.

Send it
=======

Click *Send by Email* to send the quotation to the customer.
"""


def test_r032_pages_in_scope_become_passages_with_their_address(tmp_path):
    _page(tmp_path, "applications/sales/sales/sales_quotations/create_quotations.rst", PAGE)
    _page(tmp_path, "applications/websites/website/pages.rst", "Pages\n=====\n\nOut of scope.\n")
    passages = docs.passages(tmp_path)
    url = (
        "https://www.odoo.com/documentation/20.0/applications/sales/sales/"
        "sales_quotations/create_quotations.html"
    )
    assert {p.reference for p in passages} == {url}
    texts = " ".join(p.text for p in passages)
    assert "Choose the customer" in texts and "Send by Email" in texts
    assert "image::" not in texts and ":alt:" not in texts and ":show-content:" not in texts
    assert all(p.title == "Create a quotation" for p in passages)
    assert all(p.kind == "page" for p in passages)


def test_r032_a_long_page_is_cut_into_passages_of_bounded_size(tmp_path):
    body = "Big page\n========\n\n" + "\n\n".join(
        f"Paragraph {i} " + "word " * 80 for i in range(40)
    )
    _page(tmp_path, "applications/inventory_and_mrp/inventory/big.rst", body)
    passages = docs.passages(tmp_path)
    assert len(passages) > 1
    assert all(len(p.text) <= docs.PASSAGE_CHARS for p in passages)


def test_r033_answers_from_pages_link_each_page_and_name_the_licence():
    shown = docs.attribution(
        ["https://www.odoo.com/documentation/20.0/a.html"] * 2
        + ["https://www.odoo.com/documentation/20.0/b.html"]
    )
    assert shown["pages"] == [
        "https://www.odoo.com/documentation/20.0/a.html",
        "https://www.odoo.com/documentation/20.0/b.html",
    ]
    assert shown["licence"] == "CC BY-SA 4.0"
    assert shown["licence_url"] == "https://creativecommons.org/licenses/by-sa/4.0/"


def test_r032_a_folder_missing_from_the_checkout_stops_the_build(tmp_path):
    _page(tmp_path, "applications/sales/sales/a.rst", "A\n=\n\nText.\n")
    (tmp_path / "content" / "applications/inventory_and_mrp/purchase").rmdir()
    with pytest.raises(docs.DocsFolderMissing, match="inventory_and_mrp/purchase"):
        docs.passages(tmp_path)


def test_r031_an_odoo_that_serves_none_of_the_models_stops_the_build():
    # Odoo answers 404 to every call while it does not serve the database
    # yet (T-03); an empty structure index must not be built and served.
    empty = Database(keys={KEY: frozenset({"sale.order"})}, fields={"sale.order": {}})
    with FakeOdoo({"demo": empty}) as server:
        with pytest.raises(structure.StructureMissing, match="res.partner"):
            structure.entries(_client(server))


def test_r031_an_odd_selection_entry_is_skipped_not_fatal():
    text = structure._field_text(
        "sale.order",
        "state",
        {
            "string": "Status",
            "type": "selection",
            "selection": [["draft", "Quotation"], "odd", ["a", "b", "c"]],
        },
    )
    assert "draft = Quotation" in text and "odd" not in text


def test_r034_the_documentation_is_pinned_to_one_commit_of_the_20_0_branch():
    assert len(docs.COMMIT) == 40 and int(docs.COMMIT, 16) >= 0
    assert docs.BRANCH == "20.0"
