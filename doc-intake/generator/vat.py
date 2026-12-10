"""Invented VAT numbers in a real country's form (R-005; OQ-026).

Odoo 20.0 refuses a VAT number whose prefix no country uses when the vendor
has a country, so each number has its country's form and a valid checksum.
The digits are a plain ascending run, so that a number is plainly made up.
That none belongs to a real company is checked once by hand on the EU's
VIES page (docs/design.md, "VAT numbers").
"""

# The runs the vendors use. A run is named by its first digit.
NL_RUNS = (1, 2, 3, 4)
BE_RUNS = (1, 2, 3, 4)


def _run(start: int, length: int) -> str:
    return "".join(str((start + i) % 10) for i in range(length))


def nl(start: int) -> str:
    """`NL`, eight digits of a run, the mod-11 check digit, then `B01`.

    Raises ValueError for a run whose check would be 10: it has no number.
    """
    digits = _run(start, 8)
    check = sum(int(d) * w for d, w in zip(digits, range(9, 1, -1), strict=True)) % 11
    if check == 10:
        raise ValueError(f"no Dutch number for the run starting at {start}")
    return f"NL{digits}{check}B01"


def be(start: int) -> str:
    """`BE`, a zero and seven digits of a run, then 97 minus their value
    modulo 97, as two digits."""
    first = "0" + _run(start, 7)
    return f"BE{first}{97 - int(first) % 97:02d}"
