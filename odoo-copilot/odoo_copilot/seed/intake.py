"""``doc-intake``'s data file for ``di_demo`` (R-092, R-093; C-008, C008-9a).

The file lives in ``doc-intake``'s folder, ``doc-intake/data/odoo-seed.yaml``,
and is ``doc-intake``'s to write. It does not exist yet (C-008's pending
point (c)); until it does, ``di_demo`` holds the template only. Its form:

.. code-block:: yaml

    vendors:    [{key: str, name: str, vat: str, country: str}]
    taxes:      [{key: str, name: str, rate: "21.00"}]
    currencies: ["EUR", "USD"]

``key`` is ``doc-intake``'s stable name for an entry, and becomes the
record's external id, so an entry whose key stays keeps its id across
resets (R-093). A file that breaks the form is refused whole, with the
entry named, and nothing is written.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

import yaml

from .plan import xml_id

_KEY = re.compile(r"[a-z0-9_]{1,40}")
_COUNTRY = re.compile(r"[A-Z]{2}")
_CURRENCY = re.compile(r"[A-Z]{3}")
_RATE = re.compile(r"\d{1,3}\.\d{2}")


class IntakeFileError(ValueError):
    """The file breaks C008-9a's form. The message names the entry."""


@dataclass(frozen=True)
class Vendor:
    xml_id: str
    name: str
    vat: str
    country_code: str


@dataclass(frozen=True)
class Tax:
    xml_id: str
    name: str
    rate: Decimal  # percent, purchase, not included in price (C008-9)


@dataclass(frozen=True)
class Intake:
    vendors: tuple[Vendor, ...]
    taxes: tuple[Tax, ...]
    currencies: tuple[str, ...]


def _text(entry: dict[str, Any], field: str, where: str) -> str:
    value = entry.get(field)
    if not isinstance(value, str) or not value.strip():
        raise IntakeFileError(f"{where}: `{field}` must be non-empty text")
    return value.strip()


def _entries(data: dict[str, Any], section: str, fields: set[str]) -> list[dict[str, Any]]:
    entries = data.get(section, [])
    if not isinstance(entries, list):
        raise IntakeFileError(f"`{section}` must be a list")
    seen: set[str] = set()
    for number, entry in enumerate(entries, start=1):
        where = f"{section}[{number}]"
        if not isinstance(entry, dict) or set(entry) != fields:
            raise IntakeFileError(f"{where}: must have exactly {', '.join(sorted(fields))}")
        key = entry.get("key")
        if not isinstance(key, str) or not _KEY.fullmatch(key):
            raise IntakeFileError(f"{where}: `key` must be lower-case letters, digits or _")
        if key in seen:
            raise IntakeFileError(f"{where}: `key` {key} is repeated")
        seen.add(key)
    return entries


def parse(data: Any) -> Intake:
    """Check the parsed file against C008-9a and return its records."""
    if not isinstance(data, dict) or not set(data) <= {"vendors", "taxes", "currencies"}:
        raise IntakeFileError("the file must be a mapping of vendors, taxes and currencies")
    vendors = []
    for number, e in enumerate(
        _entries(data, "vendors", {"key", "name", "vat", "country"}), start=1
    ):
        where = f"vendors[{number}]"
        country = _text(e, "country", where)
        if not _COUNTRY.fullmatch(country):
            raise IntakeFileError(f"{where}: `country` must be a two-letter code")
        vendors.append(
            Vendor(
                xml_id=xml_id(f"di_vendor_{e['key']}"),
                name=_text(e, "name", where),
                vat=_text(e, "vat", where),
                country_code=country,
            )
        )
    taxes = []
    for number, e in enumerate(_entries(data, "taxes", {"key", "name", "rate"}), start=1):
        where = f"taxes[{number}]"
        rate = e.get("rate")
        if not isinstance(rate, str) or not _RATE.fullmatch(rate):
            raise IntakeFileError(f'{where}: `rate` must be text like "21.00"')
        try:
            value = Decimal(rate)
        except InvalidOperation:
            raise IntakeFileError(f"{where}: `rate` is not a number") from None
        if value > 100:
            raise IntakeFileError(f"{where}: `rate` is above 100")
        taxes.append(
            Tax(xml_id=xml_id(f"di_tax_{e['key']}"), name=_text(e, "name", where), rate=value)
        )
    currencies = data.get("currencies", [])
    if not isinstance(currencies, list) or not all(
        isinstance(c, str) and _CURRENCY.fullmatch(c) for c in currencies
    ):
        raise IntakeFileError("`currencies` must be a list of three-letter codes")
    if len(set(currencies)) != len(currencies):
        raise IntakeFileError("`currencies` repeats a code")
    return Intake(vendors=tuple(vendors), taxes=tuple(taxes), currencies=tuple(currencies))


def load(path: Path) -> Intake | None:
    """The file's records, or None when the file does not exist yet."""
    if not path.is_file():
        return None
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError:
        raise IntakeFileError("the file is not valid YAML") from None
    return parse(data)
