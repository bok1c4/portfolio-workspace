"""The records of the fixed set, data/records/*.yaml (R-002; docs/design.md,
"Records"). A record is the ground truth of its document.
"""

from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import yaml

DATA = Path(__file__).resolve().parent.parent / "data"
CENT = Decimal("0.01")


def load_all() -> list[dict]:
    """Every record, in the order of their ids."""
    paths = sorted((DATA / "records").glob("inv-*.yaml"))
    return [yaml.safe_load(p.read_text(encoding="utf-8")) for p in paths]


def _vendors() -> dict[str, dict]:
    data = yaml.safe_load((DATA / "vendors.yaml").read_text(encoding="utf-8"))
    return {v["key"]: v for v in data["vendors"]}


def vendor(record: dict) -> dict:
    """The vendor a record names: a key of vendors.yaml, or, for a vendor
    the seed leaves out on purpose, the vendor itself."""
    if isinstance(record["vendor"], dict):
        return record["vendor"]
    return _vendors()[record["vendor"]]


def _cents(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def computed_totals(record: dict) -> dict[str, Decimal]:
    """Untaxed amount, tax and total from the lines, with tax rounded per
    line, as the intake database does (C-008, C008-9; R-014)."""
    untaxed = tax = Decimal(0)
    for line in record["lines"]:
        amount = _cents(Decimal(line["quantity"]) * Decimal(line["unit_price"]))
        untaxed += amount
        tax += _cents(amount * Decimal(line["tax_rate"]) / 100)
    return {"untaxed": untaxed, "tax": tax, "total": untaxed + tax}


def stated_totals(record: dict) -> dict[str, Decimal]:
    return {k: Decimal(v) for k, v in record["stated_totals"].items()}
