"""Checks a document against the schema of C-010 (R-028, R-030, R-036).

The schema is the contract's own file, `contracts/c-010-eval-result.schema.json`,
carried in this package as a copy that a test holds identical. The checker
below knows exactly the keywords that schema uses and raises on any other,
so a keyword added to the schema cannot be passed over in silence. A fault
names the place in the document and the rule, never a value (R-042).
"""

from __future__ import annotations

import datetime
import json
import re
from functools import cache
from pathlib import Path
from typing import Any

_ANNOTATIONS = frozenset({"$schema", "$id", "$defs", "title", "description"})
_TYPES = {
    "object": lambda v: isinstance(v, dict),
    "array": lambda v: isinstance(v, list),
    "string": lambda v: isinstance(v, str),
    "boolean": lambda v: isinstance(v, bool),
    "null": lambda v: v is None,
    "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "integer": lambda v: (isinstance(v, int) and not isinstance(v, bool))
    or (isinstance(v, float) and v.is_integer()),
}
_DATE_TIME = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:\d{2})")


class UnknownKeyword(Exception):
    """The schema uses a keyword this checker does not know."""


def _equal(a: Any, b: Any) -> bool:
    # In JSON, true is not 1.
    if isinstance(a, bool) != isinstance(b, bool):
        return False
    return a == b


def _is_number(value: Any) -> bool:
    return _TYPES["number"](value)


def _is_date_time(value: str) -> bool:
    if not _DATE_TIME.fullmatch(value):
        return False
    try:
        datetime.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return True


def check(value: Any, rule: Any, definitions: dict, where: str = "the document") -> list[str]:
    """The faults of `value` against `rule`; empty when there are none."""
    if rule is True:
        return []
    if rule is False:
        return [f"{where}: must not be there"]
    faults: list[str] = []

    def sub(inner_value: Any, inner_rule: Any, inner_where: str = where) -> list[str]:
        return check(inner_value, inner_rule, definitions, inner_where)

    for keyword, wanted in rule.items():
        if keyword in _ANNOTATIONS or keyword in ("then", "else"):
            continue
        if keyword == "$ref":
            faults += sub(value, definitions[wanted.removeprefix("#/$defs/")])
        elif keyword == "type":
            if not _TYPES[wanted](value):
                faults.append(f"{where}: is not of the type {wanted}")
        elif keyword == "const":
            if not _equal(value, wanted):
                faults.append(f"{where}: is not the one value allowed")
        elif keyword == "enum":
            if not any(_equal(value, one) for one in wanted):
                faults.append(f"{where}: is not one of the values allowed")
        elif keyword == "minimum":
            if _is_number(value) and value < wanted:
                faults.append(f"{where}: is less than {wanted}")
        elif keyword == "maximum":
            if _is_number(value) and value > wanted:
                faults.append(f"{where}: is more than {wanted}")
        elif keyword == "minLength":
            if isinstance(value, str) and len(value) < wanted:
                faults.append(f"{where}: is shorter than {wanted}")
        elif keyword == "pattern":
            if isinstance(value, str) and not re.search(wanted, value):
                faults.append(f"{where}: does not have the form asked")
        elif keyword == "format":
            if wanted != "date-time":
                raise UnknownKeyword(f"format {wanted}")
            if isinstance(value, str) and not _is_date_time(value):
                faults.append(f"{where}: is not a date and time")
        elif keyword == "required":
            if isinstance(value, dict):
                faults += [f"{where}: {name} is missing" for name in wanted if name not in value]
        elif keyword == "properties":
            if isinstance(value, dict):
                for name, inner in wanted.items():
                    if name in value:
                        faults += sub(value[name], inner, f"{where}.{name}")
        elif keyword == "additionalProperties":
            if isinstance(value, dict):
                known = rule.get("properties", {})
                extra = sum(1 for name in value if name not in known)
                if wanted is False and extra:
                    faults.append(f"{where}: has {extra} field(s) the format does not have")
                elif wanted is not False:
                    for name in value:
                        if name not in known:
                            faults += sub(value[name], wanted, f"{where}: an added field")
        elif keyword == "items":
            if isinstance(value, list):
                for number, item in enumerate(value):
                    faults += sub(item, wanted, f"{where}[{number}]")
        elif keyword == "minItems":
            if isinstance(value, list) and len(value) < wanted:
                faults.append(f"{where}: has fewer than {wanted} entries")
        elif keyword == "maxItems":
            if isinstance(value, list) and len(value) > wanted:
                faults.append(f"{where}: has more than {wanted} entries")
        elif keyword == "contains":
            if isinstance(value, list) and not any(not sub(item, wanted) for item in value):
                faults.append(f"{where}: has no entry of the kind asked")
        elif keyword == "allOf":
            for inner in wanted:
                faults += sub(value, inner)
        elif keyword == "anyOf":
            if all(sub(value, inner) for inner in wanted):
                faults.append(f"{where}: fits none of the forms allowed")
        elif keyword == "oneOf":
            fitting = sum(1 for inner in wanted if not sub(value, inner))
            if fitting != 1:
                faults.append(f"{where}: fits {fitting} of the forms allowed, not exactly one")
        elif keyword == "if":
            branch = "else" if sub(value, wanted) else "then"
            if branch in rule:
                faults += sub(value, rule[branch])
        else:
            raise UnknownKeyword(keyword)
    return faults


@cache
def _schema() -> dict:
    path = Path(__file__).with_name("c-010-eval-result.schema.json")
    return json.loads(path.read_text(encoding="utf-8"))


def faults(document: Any) -> list[str]:
    """The faults of a result or a list of results against C-010."""
    definitions = _schema()["$defs"]
    whole = check(document, _schema(), definitions)
    if not whole:
        return []
    # The schema is "a result or a list"; say what is wrong with the one meant.
    if isinstance(document, dict) and document.get("document") in ("result", "index"):
        return check(document, definitions[document["document"]], definitions) or whole
    return whole
