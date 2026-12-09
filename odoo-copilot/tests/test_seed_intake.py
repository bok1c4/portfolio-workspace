"""doc-intake's data file for di_demo (R-092, R-093; C-008, C008-9a)."""

import re
from decimal import Decimal

import pytest
import yaml

from odoo_copilot.seed import intake

# Sequential example numbers in each country's form, with valid check digits;
# not any company's (rule 6).
GOOD = """
vendors:
  - {key: quill_paper, name: Quillmark Paper Supplies, vat: NL123456782B01, country: NL}
  - {key: harbour_tea, name: Harbour Tea Importers, vat: BE0123456749, country: BE}
taxes:
  - {key: vat21, name: "21% purchase", rate: "21.00"}
  - {key: vat9, name: "9% purchase", rate: "9.00"}
currencies: ["EUR", "USD"]
"""


def test_r092_every_vendor_tax_and_currency_in_the_file_is_read(tmp_path):
    path = tmp_path / "odoo-seed.yaml"
    path.write_text(GOOD, encoding="utf-8")
    data = intake.load(path)
    assert [v.name for v in data.vendors] == ["Quillmark Paper Supplies", "Harbour Tea Importers"]
    assert [v.vat for v in data.vendors] == ["NL123456782B01", "BE0123456749"]
    assert [t.rate for t in data.taxes] == [Decimal("21.00"), Decimal("9.00")]
    assert data.currencies == ("EUR", "USD")


def test_r093_a_key_becomes_a_fixed_external_id(tmp_path):
    path = tmp_path / "odoo-seed.yaml"
    path.write_text(GOOD, encoding="utf-8")
    data = intake.load(path)
    assert data.vendors[0].xml_id == "__odoo_copilot__.di_vendor_quill_paper"
    assert data.taxes[1].xml_id == "__odoo_copilot__.di_tax_vat9"
    # Order in the file does not change an entry's id.
    raw = yaml.safe_load(GOOD)
    raw["vendors"].reverse()
    assert {v.xml_id for v in intake.parse(raw).vendors} == {v.xml_id for v in data.vendors}


def test_r092_no_file_yet_means_the_template_only(tmp_path):
    # C-008's point (c): doc-intake has not written the file yet.
    assert intake.load(tmp_path / "missing.yaml") is None


@pytest.mark.parametrize(
    ("data", "named"),
    [
        ({"vendors": [{"key": "a", "name": "A", "vat": "X"}]}, "vendors[1]"),
        ({"vendors": [{"key": "Bad Key", "name": "A", "vat": "X", "country": "NL"}]}, "vendors[1]"),
        ({"vendors": [{"key": "a", "name": "A", "vat": "X", "country": "Netherlands"}]}, "country"),
        (
            {
                "vendors": [
                    {"key": "a", "name": "A", "vat": "X", "country": "NL"},
                    {"key": "a", "name": "B", "vat": "Y", "country": "NL"},
                ]
            },
            "repeated",
        ),
        ({"taxes": [{"key": "t", "name": "T", "rate": 21}]}, "rate"),
        ({"taxes": [{"key": "t", "name": "T", "rate": "21"}]}, "rate"),
        ({"taxes": [{"key": "t", "name": "T", "rate": "121.00"}]}, "above 100"),
        ({"taxes": [{"key": "t", "name": "", "rate": "21.00"}]}, "name"),
        ({"currencies": ["eur"]}, "currencies"),
        ({"currencies": ["EUR", "EUR"]}, "repeats"),
        ({"products": []}, "mapping"),
        (["vendors"], "mapping"),
    ],
)
def test_r092_a_file_that_breaks_the_form_is_refused_whole(data, named):
    with pytest.raises(intake.IntakeFileError, match=re.escape(named)):
        intake.parse(data)


def test_r092_a_file_that_is_not_yaml_is_refused(tmp_path):
    path = tmp_path / "odoo-seed.yaml"
    path.write_text("vendors: [unclosed\n", encoding="utf-8")
    with pytest.raises(intake.IntakeFileError, match="YAML"):
        intake.load(path)
