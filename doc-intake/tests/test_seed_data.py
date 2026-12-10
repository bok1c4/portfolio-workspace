"""The invented vendors and the seed file (design task T-02).

R-005: "every vendor name comes from the list of invented names in this
folder, and every VAT number is made by this project's generator, none
copied from anywhere." The form of a number is a real country's, with a
valid checksum (OQ-026; docs/design.md, "VAT numbers").

R-006: the seed file has the form C-008's C008-9a gives, and no entry's
`key` names a different vendor or tax than it did. Its other criterion,
that every record without a planted reference problem uses only what the
seed lists, is proven with the records (design task T-03).
"""

import re
from pathlib import Path

import pytest
import yaml
from stdnum.be import vat as be_vat
from stdnum.nl import vat as nl_vat

from generator import seed, vat

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA = PROJECT_DIR / "data"


def _load(name: str) -> dict:
    return yaml.safe_load((DATA / name).read_text(encoding="utf-8"))


def _vendors() -> list[dict]:
    return _load("vendors.yaml")["vendors"]


def _all_vendors() -> list[dict]:
    """Seeded vendors and those left out of the seed on purpose."""
    data = _load("vendors.yaml")
    return data["vendors"] + data["not_seeded"]


# The generator's two forms, against the examples `odoo-copilot` saw Odoo
# 20.0 accept (OQ-026).


def test_r005_the_generator_makes_the_numbers_odoo_accepted():
    assert vat.nl(1) == "NL123456782B01"
    assert vat.be(1) == "BE0123456749"


@pytest.mark.parametrize("start", range(1, 10))
def test_r005_every_number_the_generator_makes_passes_an_independent_check(start):
    assert be_vat.is_valid(vat.be(start))
    try:
        number = vat.nl(start)
    except ValueError:
        return  # a run whose checksum would be 10 has no valid number
    assert nl_vat.is_valid(number)


# The vendors.


def test_r005_every_vendor_name_comes_from_the_invented_names():
    names = set(_load("names.yaml")["names"])
    for vendor in _all_vendors():
        assert vendor["name"] in names, vendor["key"]


def test_r005_every_vat_number_is_made_by_the_generator():
    made = {vat.nl(n) for n in vat.NL_RUNS} | {vat.be(n) for n in vat.BE_RUNS}
    for vendor in _vendors():
        assert vendor["vat"] in made, vendor["key"]
    made_any = {vat.nl(n) for n in range(1, 10)} | {vat.be(n) for n in range(1, 10)}
    for vendor in _load("vendors.yaml")["not_seeded"]:
        assert vendor["vat"] in made_any, vendor["key"]


def test_r005_every_vat_number_has_its_countrys_form_and_checksum():
    for vendor in _all_vendors():
        number = vendor["vat"]
        assert number.startswith(vendor["country"]), vendor["key"]
        check = {"NL": nl_vat, "BE": be_vat}[vendor["country"]]
        assert check.is_valid(number), vendor["key"]
        # Written compactly: the prefix and the digits, no spaces or dots.
        assert vendor["country"] + check.compact(number) == number, vendor["key"]


def test_r005_no_two_vendors_share_a_vat_number_or_a_key():
    vendors = _all_vendors()
    assert len({v["vat"] for v in vendors}) == len(vendors)
    assert len({v["key"] for v in vendors}) == len(vendors)


def test_r005_every_vendor_records_its_vies_check():
    # The owner checks each number once by hand on the EU's VIES page
    # (docs/design.md, "VAT numbers"). Until then each entry says so; after,
    # it holds the result in the owner's words, with where and when.
    for vendor in _all_vendors():
        check = vendor["vies"]
        assert set(check) == {"result", "given"}, vendor["key"]
        assert (check["result"] is None) == (check["given"] is None), vendor["key"]


def test_r004_two_vendors_share_a_name_and_differ_in_vat_number():
    # For the planted `vendor_ambiguous` (docs/design.md, "Vendors, taxes
    # and currencies").
    by_name: dict[str, list[str]] = {}
    for vendor in _vendors():
        by_name.setdefault(vendor["name"], []).append(vendor["vat"])
    shared = [vats for vats in by_name.values() if len(vats) > 1]
    assert len(shared) == 1
    assert len(shared[0]) == 2


def test_eight_vendors_four_in_each_country():
    countries = [v["country"] for v in _vendors()]
    assert len(countries) == 8
    assert countries.count("NL") == countries.count("BE") == 4


# The seed file.


def test_r006_the_seed_file_has_the_form_of_c008_9a():
    data = _load("odoo-seed.yaml")
    assert list(data) == ["vendors", "taxes", "currencies"]
    for entry in data["vendors"]:
        assert set(entry) == {"key", "name", "vat", "country"}
        assert all(isinstance(v, str) and v for v in entry.values())
        assert re.fullmatch(r"[A-Z]{2}", entry["country"])
    for entry in data["taxes"]:
        assert set(entry) == {"key", "name", "rate"}
        assert isinstance(entry["rate"], str)
        assert re.fullmatch(r"\d+\.\d{2}", entry["rate"])
    assert all(re.fullmatch(r"[A-Z]{3}", c) for c in data["currencies"])
    # `odoo-copilot`'s reader of this file turns a key into an external id
    # and takes only lower-case letters, digits and `_`, at most 40
    # (odoo_copilot/seed/intake.py); C008-9a's text says only `str`.
    for entry in data["vendors"] + data["taxes"]:
        assert re.fullmatch(r"[a-z0-9_]{1,40}", entry["key"]), entry["key"]
    assert len({e["key"] for e in data["vendors"] + data["taxes"]}) == len(
        data["vendors"] + data["taxes"]
    )


def test_r006_the_seed_file_is_written_from_the_vendors():
    committed = (DATA / "odoo-seed.yaml").read_text(encoding="utf-8")
    assert committed == seed.render(_vendors())


def test_r006_the_seed_holds_the_designs_taxes_and_currencies():
    data = _load("odoo-seed.yaml")
    assert [t["rate"] for t in data["taxes"]] == ["21.00", "9.00", "6.00"]
    assert data["currencies"] == ["EUR", "USD"]


def test_r006_a_key_keeps_its_meaning():
    # data/seed-keys.yaml records what every key has ever named: a vendor by
    # its VAT number, a tax by its rate. Entries are only ever added.
    ledger = _load("seed-keys.yaml")
    data = _load("odoo-seed.yaml")
    for entry in data["vendors"]:
        assert ledger["vendors"][entry["key"]] == entry["vat"], entry["key"]
    for entry in data["taxes"]:
        assert ledger["taxes"][entry["key"]] == entry["rate"], entry["key"]


def test_r006_a_vendor_left_out_of_the_seed_never_takes_a_seed_key():
    ledger = _load("seed-keys.yaml")
    for vendor in _load("vendors.yaml")["not_seeded"]:
        assert vendor["key"] not in ledger["vendors"], vendor["key"]
        assert vendor["vat"] not in ledger["vendors"].values(), vendor["key"]


def test_r006_the_ledger_never_gives_two_keys_one_meaning():
    ledger = _load("seed-keys.yaml")
    for kind in ("vendors", "taxes"):
        meanings = list(ledger[kind].values())
        assert len(set(meanings)) == len(meanings), kind
