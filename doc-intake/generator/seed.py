"""Writes data/odoo-seed.yaml, the seed file of C-008 (C008-9a; R-006).

The vendors come from data/vendors.yaml. The purchase taxes and the
currencies are the design's (docs/design.md, "Vendors, taxes and
currencies"). Run from this project's folder:

    python -m generator.seed
"""

from pathlib import Path

import yaml

TAXES = (
    {"key": "purchase_21", "name": "21% purchase", "rate": "21.00"},
    {"key": "purchase_9", "name": "9% purchase", "rate": "9.00"},
    {"key": "purchase_6", "name": "6% purchase", "rate": "6.00"},
)
CURRENCIES = ("EUR", "USD")

HEADER = """\
# doc-intake's seed file for its Odoo database (C-008, C008-9a; SPEC.md
# R-006). Written by generator/seed.py from data/vendors.yaml: do not edit
# by hand. Every name and number is invented (R-005).
"""

DATA = Path(__file__).resolve().parent.parent / "data"


def render(vendors: list[dict]) -> str:
    data = {
        "vendors": [
            {"key": v["key"], "name": v["name"], "vat": v["vat"], "country": v["country"]}
            for v in vendors
        ],
        "taxes": [dict(t) for t in TAXES],
        "currencies": list(CURRENCIES),
    }
    return HEADER + yaml.safe_dump(data, sort_keys=False, allow_unicode=True)


def main() -> None:
    vendors = yaml.safe_load((DATA / "vendors.yaml").read_text(encoding="utf-8"))["vendors"]
    (DATA / "odoo-seed.yaml").write_text(render(vendors), encoding="utf-8")


if __name__ == "__main__":
    main()
