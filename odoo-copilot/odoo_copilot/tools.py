"""The read tools the agent offers a model (task T-05; R-001, R-002, R-017;
docs/design.md, ``tools``).

- ``search_records``: records of one model matching a domain.
- ``read_records``: named records of one model by id.
- ``aggregate``: counts and sums of one model, grouped.
- ``docs_search``: passages of the documentation.

Every tool reads; none can write. Each Odoo call is one of four read
methods (``READ_METHODS``), and the arguments a model gives are checked
before anything is sent: the model must be in the readable scope, fields and
domains are plain names and values, and the sizes are capped. A tool's
result is data, framed as untrusted by the agent (R-017). The proposal tools
come with the write list in T-07.

Three more limits, from the review of PR 375:

- **Hidden records.** ``hidden`` holds records no read tool may show, such
  as the reset marker (ADR-0005: its value is never shown to a visitor). A
  search and an aggregate leave them out by id, and reading one by id
  answers ``not_found``.
- **Odoo down is not "no data".** ``odoo_unreachable``, ``timeout``,
  ``authentication_failed`` and ``invalid_response`` are raised as
  ``OdooError``, never handed to the model, so a question cannot end "no
  matching data" when Odoo could not be asked (R-003).
- **Fields.** Every field Odoo lets the backend's user read is readable;
  the only field-level limit is Odoo's own access rights (OQ-042).
"""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from .odoo import OdooClient, OdooError

READ_METHODS = frozenset({"search_read", "read", "search_count", "formatted_read_group"})

MAX_ROWS = 50
MAX_FIELDS = 20
MAX_GROUPBY = 2
MAX_MEASURES = 4
MAX_DOMAIN_TERMS = 20
MAX_QUERY_CHARS = 300

# Plain names only, no dotted paths: a path such as ``user_ids.login`` would
# search a model outside the scope, and ``total`` would answer yes or no about
# it. Odoo's ``read`` takes no paths anyway.
_NAME = re.compile(r"^[a-z_][a-z0-9_]*$")
_GROUPBY = re.compile(r"^[a-z_][a-z0-9_]*(:(day|week|month|quarter|year))?$")
_MEASURE = re.compile(r"^[a-z_][a-z0-9_]*:(sum|avg|min|max)$")
_OPERATORS = frozenset(
    {"=", "!=", "<", ">", "<=", ">=", "in", "not in", "like", "ilike", "not ilike"}
)


# Odoo answers that mean it could not be asked; they end the question.
UNAVAILABLE = frozenset(
    {"odoo_unreachable", "timeout", "authentication_failed", "invalid_response"}
)


class ToolError(Exception):
    """A tool refused its arguments; the code goes back to the model."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class Page:
    reference: str
    title: str
    text: str


SearchDocs = Callable[[str], Sequence[Page]]


def _spec(name: str, description: str, properties: dict, required: list[str]) -> dict:
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": required,
                "additionalProperties": False,
            },
        },
    }


_MODEL = {"type": "string", "description": "Technical model name, e.g. sale.order"}
_DOMAIN = {
    "type": "array",
    "description": "Odoo domain: terms [field, operator, value], with '&', '|', '!'",
}
_FIELDS = {"type": "array", "items": {"type": "string"}, "description": "Field names"}

SPECS: dict[str, dict] = {
    "search_records": _spec(
        "search_records",
        "Find records of one model matching a domain. Returns their fields.",
        {
            "model": _MODEL,
            "domain": _DOMAIN,
            "fields": _FIELDS,
            "limit": {"type": "integer", "minimum": 1, "maximum": MAX_ROWS},
        },
        ["model"],
    ),
    "read_records": _spec(
        "read_records",
        "Read records of one model by id.",
        {
            "model": _MODEL,
            "ids": {"type": "array", "items": {"type": "integer"}},
            "fields": _FIELDS,
        },
        ["model", "ids"],
    ),
    "aggregate": _spec(
        "aggregate",
        "Count or sum records of one model, optionally grouped.",
        {
            "model": _MODEL,
            "domain": _DOMAIN,
            "groupby": {"type": "array", "items": {"type": "string"}},
            "measures": {
                "type": "array",
                "items": {"type": "string"},
                "description": "'__count' or 'field:sum|avg|min|max'",
            },
        },
        ["model"],
    ),
    "docs_search": _spec(
        "docs_search",
        "Search Odoo 20.0's documentation for how to do something.",
        {"query": {"type": "string"}},
        ["query"],
    ),
}


def _names(value: Any, *, limit: int, pattern: re.Pattern = _NAME) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, list) or len(value) > limit:
        raise ToolError("invalid_fields")
    if not all(isinstance(v, str) and pattern.match(v) for v in value):
        raise ToolError("invalid_fields")
    return list(value)


def _scalar(value: Any) -> bool:
    return value is None or isinstance(value, bool | int | float | str)


def _domain(value: Any) -> list:
    if value is None:
        return []
    if not isinstance(value, list) or len(value) > MAX_DOMAIN_TERMS:
        raise ToolError("invalid_domain")
    for term in value:
        if term in ("&", "|", "!"):
            continue
        if not (isinstance(term, list) and len(term) == 3):
            raise ToolError("invalid_domain")
        name, operator, operand = term
        if not (isinstance(name, str) and _NAME.match(name)) or operator not in _OPERATORS:
            raise ToolError("invalid_domain")
        if isinstance(operand, list):
            if len(operand) > MAX_ROWS or not all(_scalar(v) for v in operand):
                raise ToolError("invalid_domain")
        elif not _scalar(operand):
            raise ToolError("invalid_domain")
    _complete(value)
    return list(value)


def _complete(domain: list) -> None:
    """Each operator has its operands, so the domain is whole expressions
    joined by an implied '&'. Only then does a term appended after it narrow
    the whole: ``["|", A]`` followed by ``B`` would read as ``A or B``."""

    def expression(position: int) -> int:
        if position >= len(domain):
            raise ToolError("invalid_domain")
        item = domain[position]
        if item == "!":
            return expression(position + 1)
        if item in ("&", "|"):
            return expression(expression(position + 1))
        return position + 1

    position = 0
    while position < len(domain):
        position = expression(position)


def _model(arguments: Mapping[str, Any], scope: frozenset[str]) -> str:
    model = arguments.get("model")
    if not isinstance(model, str) or model not in scope:
        raise ToolError("model_not_readable")
    return model


def _without(domain: list, ids: list[int]) -> list:
    """The domain, and also not one of ``ids``. Odoo's domains join their
    top-level terms with '&', so one more term narrows the whole."""
    return [*domain, ["id", "not in", ids]] if ids else domain


def _with_names(fields: list[str]) -> list[str]:
    return ["display_name", *[f for f in fields if f != "display_name"]]


def run(
    name: str,
    arguments: Mapping[str, Any],
    *,
    odoo: OdooClient,
    scope: frozenset[str],
    search_docs: SearchDocs,
    hidden: frozenset[tuple[str, int]] = frozenset(),
) -> dict[str, Any]:
    """Run one read tool. Returns ``{"rows": [...], ...}`` or
    ``{"pages": [...]}``; raises ``ToolError`` for arguments it refuses and
    for Odoo's refusals of the request (``access_denied``, ``not_found``,
    ``invalid_request``, ``validation_error``), and ``OdooError`` when Odoo
    could not be asked (``UNAVAILABLE``)."""
    if not isinstance(arguments, Mapping):
        raise ToolError("invalid_arguments")
    allowed = set(SPECS[name]["function"]["parameters"]["properties"]) if name in SPECS else set()
    if name not in SPECS:
        raise ToolError("unknown_tool")
    if set(arguments) - allowed:
        raise ToolError("invalid_arguments")
    try:
        if name == "docs_search":
            query = arguments.get("query")
            if not isinstance(query, str) or not query.strip() or len(query) > MAX_QUERY_CHARS:
                raise ToolError("invalid_query")
            found = search_docs(query)
            return {
                "pages": [
                    {"reference": p.reference, "title": p.title, "text": p.text} for p in found
                ]
            }
        model = _model(arguments, scope)
        hide = sorted(i for m, i in hidden if m == model)
        if name == "search_records":
            domain = _without(_domain(arguments.get("domain")), hide)
            fields = _with_names(_names(arguments.get("fields"), limit=MAX_FIELDS))
            limit = arguments.get("limit", 20)
            if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= MAX_ROWS:
                raise ToolError("invalid_limit")
            rows = odoo.call(model, "search_read", domain=domain, fields=fields, limit=limit)
            total = odoo.call(model, "search_count", domain=domain)
            return {"model": model, "rows": rows, "total": total}
        if name == "read_records":
            ids = arguments.get("ids")
            if (
                not isinstance(ids, list)
                or not 0 < len(ids) <= MAX_ROWS
                or not all(isinstance(i, int) and not isinstance(i, bool) for i in ids)
            ):
                raise ToolError("invalid_ids")
            if set(ids) & set(hide):
                raise ToolError("not_found")
            fields = _with_names(_names(arguments.get("fields"), limit=MAX_FIELDS))
            rows = odoo.call(model, "read", ids=ids, fields=fields)
            return {"model": model, "rows": rows, "total": len(rows)}
        # aggregate
        domain = _without(_domain(arguments.get("domain")), hide)
        groupby = _names(arguments.get("groupby"), limit=MAX_GROUPBY, pattern=_GROUPBY)
        measures = arguments.get("measures") or ["__count"]
        if (
            not isinstance(measures, list)
            or len(measures) > MAX_MEASURES
            or not all(
                isinstance(m, str) and (m == "__count" or _MEASURE.match(m)) for m in measures
            )
        ):
            raise ToolError("invalid_measures")
        rows = odoo.call(
            model,
            "formatted_read_group",
            domain=domain,
            groupby=groupby,
            aggregates=measures,
            limit=MAX_ROWS,
        )
        return {"model": model, "groups": rows}
    except OdooError as error:
        if error.code in UNAVAILABLE:
            raise
        raise ToolError(error.code) from None
