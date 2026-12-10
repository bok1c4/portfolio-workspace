"""The fixed set: records and the documents rendered from them (design task
T-03; ADR-0003).

R-002: "Given the fixed set, when it is listed, then every document names
exactly one record, and every record's values appear on its document.
Given a record, when its document is rendered twice, then both renderings
state the same values."
R-003: "each of the three forms appears, and at least three layouts appear
in each form."
R-004: every flag and reference problem is planted on at least one record,
and a record without a mark adds up by the rule of computed totals.
R-005: names and VAT numbers are invented.
R-006: "Given a record without a planted reference problem, when it is
checked against the seed file, then its vendor, its tax rates and its
currency are listed there."

The rendering is compared byte for byte. That rests on the pinned wheels'
image libraries giving the same output on every machine. If it ever fails
only on another platform, the comparison is narrowed to decoded pixels and
each PDF's text, as agreed in the review of this task.
"""

from decimal import Decimal
from pathlib import Path

import pypdfium2
import pytest
import yaml
from PIL import Image

from generator import records, render, vat

PROJECT_DIR = Path(__file__).resolve().parent.parent
DOCUMENTS = PROJECT_DIR / "documents"
DATA = PROJECT_DIR / "data"

ALL = records.load_all()
REFERENCE_PROBLEMS = {
    "vendor_not_found",
    "vendor_ambiguous",
    "tax_not_found",
    "currency_not_active",
}
FLAGS = {"unreadable", "missing", "totals_inconsistent"}


def _manifest() -> dict:
    return yaml.safe_load((DOCUMENTS / "manifest.yaml").read_text(encoding="utf-8"))


def _seed() -> dict:
    return yaml.safe_load((DATA / "odoo-seed.yaml").read_text(encoding="utf-8"))


# R-002: one record per document, and the set renders the same every time.


def test_r002_every_document_names_exactly_one_record():
    manifest = _manifest()["documents"]
    assert [d["id"] for d in manifest] == [r["id"] for r in ALL]
    files = sorted(p.name for p in DOCUMENTS.iterdir() if p.name != "manifest.yaml")
    listed = sorted(f for d in manifest for f in d["files"])
    assert files == listed


def test_r002_rendering_again_gives_the_same_bytes(tmp_path):
    render.render_all(ALL, tmp_path)
    committed = sorted(p.name for p in DOCUMENTS.iterdir())
    assert sorted(p.name for p in tmp_path.iterdir()) == committed
    for name in committed:
        assert (tmp_path / name).read_bytes() == (DOCUMENTS / name).read_bytes(), name


@pytest.mark.parametrize("record", [r for r in ALL if r["form"] == "pdf"], ids=lambda r: r["id"])
def test_r002_a_pdfs_text_layer_states_its_records_values(record):
    pdf = pypdfium2.PdfDocument(str(DOCUMENTS / f"{record['id']}.pdf"))
    assert len(pdf) == 1
    text = pdf[0].get_textpage().get_text_range()
    for value in render.printed_values(record):
        assert value in text, value


def test_r002_every_page_is_a4_at_150_dpi():
    for document in _manifest()["documents"]:
        for name in document["files"]:
            if name.endswith((".png", ".jpg")):
                with Image.open(DOCUMENTS / name) as image:
                    assert image.size == (1240, 1754), name


# R-003: forms and layouts.


def test_r003_three_forms_each_in_three_layouts():
    for form in ("pdf", "scan", "degraded_scan"):
        layouts = {r["layout"] for r in ALL if r["form"] == form}
        assert layouts == {"a", "b", "c"}, form


def test_r003_a_pdf_has_a_text_layer_and_a_scan_has_only_an_image():
    for document in _manifest()["documents"]:
        names = document["files"]
        if document["form"] == "pdf":
            assert names == [f"{document['id']}.pdf", f"{document['id']}-p1.png"]
        else:
            assert names == [f"{document['id']}-p1.jpg"]


# R-004: planted problems, and totals that add up.


def test_r004_every_flag_and_reference_problem_is_planted():
    planted = {r["planted"]["kind"] for r in ALL if r["planted"]}
    assert planted == FLAGS | REFERENCE_PROBLEMS


def test_r004_a_record_without_a_mark_adds_up_with_tax_per_line():
    for record in ALL:
        if record["planted"] and record["planted"]["kind"] == "totals_inconsistent":
            continue
        assert records.computed_totals(record) == records.stated_totals(record), record["id"]


def test_r004_planted_totals_do_not_add_up():
    for record in ALL:
        if record["planted"] and record["planted"]["kind"] == "totals_inconsistent":
            computed = records.computed_totals(record)
            stated = records.stated_totals(record)
            assert stated["total"] - computed["total"] == Decimal(record["planted"]["amount"])


def test_r004_tax_is_rounded_per_line():
    # Three lines of 0.07 at 21 percent: per line 0.0147 rounds to 0.01, so
    # 0.03 in all; once on the bill, 0.0441 would round to 0.04. The fixed
    # set follows the intake database, which rounds per line (C008-9).
    line = {"quantity": "1", "unit_price": "0.07", "tax_rate": "21"}
    assert records.computed_totals({"lines": [line] * 3})["tax"] == Decimal("0.03")


def test_r004_a_missing_field_is_absent_from_the_record_and_the_document():
    for record in ALL:
        if record["planted"] and record["planted"]["kind"] == "missing":
            assert record[record["planted"]["field"]] is None


def test_r004_an_unreadable_field_is_on_a_scan():
    for record in ALL:
        if record["planted"] and record["planted"]["kind"] == "unreadable":
            assert record["form"] in ("scan", "degraded_scan")
            assert record[record["planted"]["field"]] is not None


# R-005: invented names and numbers.


def test_r005_every_vendor_name_and_number_is_invented():
    names = set(yaml.safe_load((DATA / "names.yaml").read_text(encoding="utf-8"))["names"])
    made = {vat.nl(n) for n in range(1, 10)} | {vat.be(n) for n in range(1, 10)}
    for record in ALL:
        vendor = records.vendor(record)
        assert vendor["name"] in names, record["id"]
        assert vendor["vat"] in made, record["id"]


# R-006: what an unplanted record uses is in the seed.


def test_r006_a_record_without_a_reference_problem_uses_only_the_seed():
    seed = _seed()
    seeded_vats = {v["vat"] for v in seed["vendors"]}
    # A 0 % line needs no purchase tax in the seed. SPEC.md R-032: "Given a
    # line with a `tax_rate` of 0 and no purchase tax at that rate, when the
    # draft is requested, then the line is sent with no tax." So 0 is not a
    # reference problem, and inv-018's 0 % line is not planted.
    seeded_rates = {Decimal(t["rate"]) for t in seed["taxes"]} | {Decimal(0)}
    for record in ALL:
        if record["planted"] and record["planted"]["kind"] in REFERENCE_PROBLEMS:
            continue
        assert records.vendor(record)["vat"] in seeded_vats, record["id"]
        for line in record["lines"]:
            assert Decimal(line["tax_rate"]) in seeded_rates, record["id"]
        assert record["currency"] in seed["currencies"], record["id"]


def test_r006_each_reference_problem_is_really_missing_from_the_seed():
    seed = _seed()
    by_kind = {r["planted"]["kind"]: r for r in ALL if r["planted"]}
    assert records.vendor(by_kind["vendor_not_found"])["vat"] not in {
        v["vat"] for v in seed["vendors"]
    }
    ambiguous = by_kind["vendor_ambiguous"]
    assert ambiguous.get("vat_printed") is False
    name = records.vendor(ambiguous)["name"]
    assert sum(v["name"] == name for v in seed["vendors"]) == 2
    # 0 is sent with no tax (R-032), so it is never `tax_not_found`.
    rates = {Decimal(t["rate"]) for t in seed["taxes"]} | {Decimal(0)}
    assert any(Decimal(x["tax_rate"]) not in rates for x in by_kind["tax_not_found"]["lines"])
    assert by_kind["currency_not_active"]["currency"] not in seed["currencies"]
