"""A fake of Odoo 20.0's JSON-2 API, for unit tests (docs/design.md, "Test
strategy"; task T-01).

It listens on the loopback address and answers ``POST /json/2/<model>/<method>``
for the databases it is given, each with its own users' API keys, access
rights and records. Every call is recorded, without its key, for tests to
check what was asked.

**Behaviour read from Odoo's source,** ``addons/rpc/controllers/json2.py``
at 20.0, read on 2026-12-09. This is a description of how Odoo answers,
written anew for this fake; no Odoo code is copied here:

- the route is POST only; any other request under ``/json/2`` is 404 with
  "Did you mean POST /json/2/<model>/<method>?";
- the body is a JSON object of named arguments, with ``ids`` and
  ``context`` taken out; there are no positional arguments;
- the method's return value is the whole response body, and a recordset is
  returned as its ids;
- an unknown model is 404, "the model '<name>' does not exist"; a method
  that is not public is 404; ``ids`` given to a model-level method is 422,
  "cannot call <model>.<method> with ids"; arguments that do not bind are
  422;
- an error body has ``name``, ``message``, ``arguments``, ``context`` and
  ``debug`` (Odoo's external API documentation for 20.0).

**Assumed until task T-02's integration test checks them against a real
Odoo 20.0** (design, "Test strategy"):

- the key is sent as ``Authorization: bearer <key>``, and a missing or
  wrong key is 401 (the documentation's example);
- the database is chosen by the ``X-Odoo-Database`` header; this fake
  requires it, and a missing or unknown database is 404;
- an access error is 403 and a missing record 404, with the exception's
  class in ``name``;
- the exact ``name`` strings, the content of ``debug``, and the response's
  content type.

As Odoo does, an empty field is ``false``, never ``null``: sample data
uses ``False`` for an empty value, and a record without a field reads it as
``False``.

Only the methods the tasks need are faked: ``search_read``, ``search``,
``search_count``, ``read`` and ``fields_get``. A task that needs another
adds it here with a test. All data is synthetic (rule 6).
"""

from __future__ import annotations

import copy
import json
import re
import threading
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

# A user's rights in the fake: which models it may read. Writing arrives with
# the tasks that write (T-07, T-10).
# As on Odoo 20.0, ir.model.data is not among them: it is closed to every
# user outside the system group (OQ-040).
READER = frozenset({"res.partner", "res.currency", "account.tax", "ir.model", "ir.model.fields"})

_ROUTE = re.compile(r"^/json/2/(?P<model>[^/]+)/(?P<method>[^/]+)$")
_NOT_POST = "Did you mean POST /json/2/<model>/<method>?"


@dataclass(frozen=True)
class Call:
    """One request the fake received. The key is never kept."""

    database: str | None
    model: str
    method: str
    arguments: dict[str, Any]
    status: int


@dataclass
class Database:
    """One database: its users' keys and rights, its fields and records."""

    # API key -> the models that key's user may read.
    keys: dict[str, frozenset[str]]
    # model -> field name -> attributes, as fields_get returns them.
    fields: dict[str, dict[str, dict[str, Any]]]
    # model -> records, each with an integer "id".
    records: dict[str, list[dict[str, Any]]] = field(default_factory=dict)
    # model -> what its ``create`` does instead of storing the values as
    # given: takes the database and ``vals_list``, returns the new ids. For a
    # model whose create computes values, such as a bill's totals (T-10).
    creates: dict[str, Callable[[Database, list[dict[str, Any]]], list[int]]] = field(
        default_factory=dict
    )


class _Error(Exception):
    def __init__(self, status: HTTPStatus, name: str, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.name = name
        self.message = message


def _not_found(message: str) -> _Error:
    return _Error(HTTPStatus.NOT_FOUND, "werkzeug.exceptions.NotFound", message)


def _unprocessable(message: str) -> _Error:
    return _Error(
        HTTPStatus.UNPROCESSABLE_ENTITY, "werkzeug.exceptions.UnprocessableEntity", message
    )


# ---------------------------------------------------------------------------
# Domains: Odoo's prefix notation, with '&' implied between terms.


def _like(pattern: str, value: Any, *, insensitive: bool) -> bool:
    if value in (None, False):
        return False
    text, pattern = str(value), str(pattern)
    if insensitive:
        text, pattern = text.lower(), pattern.lower()
    return pattern in text


_OPERATORS: dict[str, Callable[[Any, Any], bool]] = {
    "=": lambda v, x: v == x,
    "!=": lambda v, x: v != x,
    "<": lambda v, x: v not in (None, False) and v < x,
    ">": lambda v, x: v not in (None, False) and v > x,
    "<=": lambda v, x: v not in (None, False) and v <= x,
    ">=": lambda v, x: v not in (None, False) and v >= x,
    "in": lambda v, x: v in x,
    "not in": lambda v, x: v not in x,
    "like": lambda v, x: _like(x, v, insensitive=False),
    "ilike": lambda v, x: _like(x, v, insensitive=True),
    "not ilike": lambda v, x: not _like(x, v, insensitive=True),
}


def _matches(record: dict[str, Any], domain: list[Any], fields: dict[str, Any]) -> bool:
    if not isinstance(domain, list):
        raise _unprocessable("domain must be a list")
    position = 0

    def term() -> bool:
        nonlocal position
        if position >= len(domain):
            raise _unprocessable("invalid domain")
        item = domain[position]
        position += 1
        if item == "!":
            return not term()
        if item in ("&", "|"):
            left, right = term(), term()
            return (left and right) if item == "&" else (left or right)
        if not (isinstance(item, list) and len(item) == 3):
            raise _unprocessable(f"invalid domain term {item!r}")
        name, operator, value = item
        if name != "id" and name not in fields:
            raise _unprocessable(f"invalid field {name!r} in domain")
        if operator not in _OPERATORS:
            raise _unprocessable(f"invalid operator {operator!r} in domain")
        stored = record.get(name, False)
        if fields.get(name, {}).get("type") == "many2one" and isinstance(stored, list):
            stored = stored[0]  # as Odoo, a many2one is compared by its id
        return _OPERATORS[operator](stored, value)

    result = True
    while position < len(domain):
        result = term() and result
    return result


def _names_active(domain: Any) -> bool:
    return isinstance(domain, list) and any(
        isinstance(term, list) and term[:1] == ["active"] for term in domain
    )


# ---------------------------------------------------------------------------
# Methods. Each takes the model's fields, its records, the ids and the named
# arguments, and is either model-level (no ids allowed) or record-level.


def _pick(record: dict[str, Any], names: Iterable[str] | None, fields: dict[str, Any]) -> dict:
    names = list(fields) if not names else list(names)
    for name in names:
        if name != "id" and name not in fields:
            raise _unprocessable(f"invalid field {name!r}")
    picked = {"id": record["id"]}
    for name in names:
        if name != "id":
            picked[name] = record.get(name, False)
    return picked


def _search(records, fields, domain, offset=0, limit=None, order=None):
    found = [r for r in records if _matches(r, domain, fields)]
    if order:
        for part in reversed([p.strip() for p in str(order).split(",") if p.strip()]):
            name, _, direction = part.partition(" ")
            if name != "id" and name not in fields:
                raise _unprocessable(f"invalid order {order!r}")
            found.sort(
                key=lambda r, n=name: (r.get(n) in (None, False), r.get(n) or 0),
                reverse=direction.strip().lower() == "desc",
            )
    end = None if limit in (None, 0, False) else offset + limit
    return found[offset:end]


def _m_search_read(
    records, fields, ids, *, domain=(), fields_=None, offset=0, limit=None, order=None
):
    rows = _search(records, fields, list(domain), offset, limit, order)
    return [_pick(r, fields_, fields) for r in rows]


def _m_search(records, fields, ids, *, domain=(), offset=0, limit=None, order=None):
    return [r["id"] for r in _search(records, fields, list(domain), offset, limit, order)]


def _m_search_count(records, fields, ids, *, domain=(), limit=None):
    return len(_search(records, fields, list(domain), 0, limit))


def _m_read(records, fields, ids, *, fields_=None, load="_classic_read"):
    by_id = {r["id"]: r for r in records}
    missing = [i for i in ids if i not in by_id]
    if missing:
        raise _Error(
            HTTPStatus.NOT_FOUND,
            "odoo.exceptions.MissingError",
            "Record does not exist or has been deleted.",
        )
    return [_pick(by_id[i], fields_, fields) for i in ids]


def _m_fields_get(records, fields, ids, *, allfields=None, attributes=None):
    names = allfields or list(fields)
    result = {}
    for name in names:
        if name not in fields:
            continue
        spec = fields[name]
        result[name] = {k: v for k, v in spec.items() if not attributes or k in attributes}
    return result


def _check_values(fields, vals):
    if not isinstance(vals, dict):
        raise _unprocessable("values must be a JSON object")
    for name in vals:
        if name not in fields:
            raise _unprocessable(f"invalid field {name!r}")


def _m_create(records, fields, ids, *, vals_list):
    """Writes for T-07's executor: ``order_line`` commands are kept as
    given, which is enough to read back what was sent."""
    made = []
    for vals in vals_list:
        _check_values(fields, vals)
        new_id = max((r["id"] for r in records), default=0) + 1
        records.append({"id": new_id, **copy.deepcopy(vals)})
        made.append(new_id)
    return made


def _m_write(records, fields, ids, *, vals):
    _check_values(fields, vals)
    by_id = {r["id"]: r for r in records}
    if any(i not in by_id for i in ids):
        raise _Error(HTTPStatus.NOT_FOUND, "odoo.exceptions.MissingError", "Record does not exist")
    for i in ids:
        by_id[i].update(copy.deepcopy(vals))
    return True


def _confirm(state):
    def method(records, fields, ids):
        by_id = {r["id"]: r for r in records}
        for i in ids:
            if by_id[i].get("state") not in ("draft", "sent"):
                raise _Error(
                    HTTPStatus.UNPROCESSABLE_ENTITY,
                    "odoo.exceptions.UserError",
                    "Only a quotation can be confirmed",
                )
            by_id[i]["state"] = state
        return True

    return method


def _m_formatted_read_group(
    records, fields, ids, *, domain=(), groupby=(), aggregates=(), limit=None, order=None
):
    """Odoo 20.0's ``web`` method: groups by plain field names, with
    ``__count`` and ``<field>:sum|min|max|avg``. Dates and many2one groups are
    returned as the stored value; enough for the agent's tests."""
    rows = _search(records, fields, list(domain))
    for name in list(groupby):
        if name not in fields:
            raise _unprocessable(f"invalid groupby {name!r}")
    groups: dict[tuple, list[dict]] = {}
    for row in rows:
        groups.setdefault(tuple(row.get(g, False) for g in groupby), []).append(row)
    result = []
    for key, members in groups.items():
        out = dict(zip(groupby, key, strict=True))
        for spec in aggregates:
            if spec == "__count":
                out[spec] = len(members)
                continue
            name, _, function = spec.partition(":")
            if name not in fields or function not in ("sum", "min", "max", "avg"):
                raise _unprocessable(f"invalid aggregate {spec!r}")
            values = [m.get(name) or 0 for m in members]
            out[spec] = {
                "sum": sum(values),
                "min": min(values),
                "max": max(values),
                "avg": sum(values) / len(values),
            }[function]
        result.append(out)
    return result[: limit or None]


def _m_get_external_id(records, fields, ids, *, external=None):
    by_id = {r["id"] for r in records}
    return {str(i): external.get(i, "") for i in ids if i in by_id}


_WRITES = frozenset({"create", "write", "action_confirm", "button_confirm"})

# name -> (function, model-level?, the JSON names it accepts)
_METHODS: dict[str, tuple[Callable[..., Any], bool, frozenset[str]]] = {
    "search_read": (
        _m_search_read,
        True,
        frozenset({"domain", "fields", "offset", "limit", "order"}),
    ),
    "search": (_m_search, True, frozenset({"domain", "offset", "limit", "order"})),
    "search_count": (_m_search_count, True, frozenset({"domain", "limit"})),
    "read": (_m_read, False, frozenset({"fields", "load"})),
    "fields_get": (_m_fields_get, True, frozenset({"allfields", "attributes"})),
    # Public on every model, and reads ir.model.data with Odoo's own rights,
    # so a user who may not read ir.model.data still gets the answer.
    "get_external_id": (_m_get_external_id, False, frozenset()),
    "create": (_m_create, True, frozenset({"vals_list"})),
    "write": (_m_write, False, frozenset({"vals"})),
    "action_confirm": (_confirm("sale"), False, frozenset()),
    "button_confirm": (_confirm("purchase"), False, frozenset()),
    "formatted_read_group": (
        _m_formatted_read_group,
        True,
        frozenset({"domain", "groupby", "aggregates", "limit", "order"}),
    ),
}


# ---------------------------------------------------------------------------
# The server.


class FakeOdoo:
    """A JSON-2 server for the given databases, on 127.0.0.1 and a free port.

    Use as a context manager; ``url`` is its address and ``calls`` what it
    received.
    """

    def __init__(self, databases: dict[str, Database]) -> None:
        self.databases = databases
        self.calls: list[Call] = []
        self._lock = threading.Lock()
        self._server: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None

    @property
    def url(self) -> str:
        assert self._server is not None, "the fake is not started"
        host, port = self._server.server_address[:2]
        return f"http://{host}:{port}"

    def __enter__(self) -> FakeOdoo:
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args: Any) -> None:  # quiet test output
                pass

            def do_POST(self) -> None:
                fake._handle(self)

            def _not_post(self) -> None:
                fake._send_error(self, _not_found(_NOT_POST))

            do_GET = do_PUT = do_DELETE = do_PATCH = _not_post

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self._server.daemon_threads = True
        self._thread = threading.Thread(
            target=self._server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True
        )
        self._thread.start()
        return self

    def __exit__(self, *exc: object) -> None:
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()
        if self._thread is not None:
            self._thread.join(timeout=5)

    # -- request handling ---------------------------------------------------

    def _record(self, call: Call) -> None:
        with self._lock:
            self.calls.append(call)

    def _send(self, handler: BaseHTTPRequestHandler, status: int, body: Any) -> None:
        data = json.dumps(body).encode()
        handler.send_response(status)
        handler.send_header("Content-Type", "application/json; charset=utf-8")
        handler.send_header("Content-Length", str(len(data)))
        handler.end_headers()
        handler.wfile.write(data)

    def _send_error(self, handler: BaseHTTPRequestHandler, error: _Error) -> None:
        self._send(
            handler,
            error.status,
            {
                "name": error.name,
                "message": error.message,
                "arguments": [error.message],
                "context": {},
                "debug": "",
            },
        )

    def _handle(self, handler: BaseHTTPRequestHandler) -> None:
        route = _ROUTE.match(handler.path.split("?", 1)[0])
        length = int(handler.headers.get("Content-Length") or 0)
        raw = handler.rfile.read(length) if length else b""
        if not route:
            self._send_error(handler, _not_found(_NOT_POST))
            return
        model, method = route["model"], route["method"]
        database_name = handler.headers.get("X-Odoo-Database")
        arguments: dict[str, Any] = {}
        status = HTTPStatus.OK
        # The call is recorded before the answer is sent: a test reading
        # `calls` right after its client returns must see it.
        try:
            arguments = self._arguments(handler, raw)
            result = self._dispatch(handler, database_name, model, method, arguments)
        except _Error as error:
            self._record(Call(database_name, model, method, arguments, int(error.status)))
            self._send_error(handler, error)
        else:
            self._record(Call(database_name, model, method, arguments, int(status)))
            self._send(handler, status, result)

    def _arguments(self, handler: BaseHTTPRequestHandler, raw: bytes) -> dict[str, Any]:
        content_type = (handler.headers.get("Content-Type") or "").split(";")[0].strip()
        if content_type != "application/json":
            raise _Error(
                HTTPStatus.UNSUPPORTED_MEDIA_TYPE,
                "werkzeug.exceptions.UnsupportedMediaType",
                "Content-Type must be application/json",
            )
        try:
            body = json.loads(raw or b"{}")
        except ValueError:
            raise _Error(
                HTTPStatus.BAD_REQUEST, "werkzeug.exceptions.BadRequest", "invalid JSON"
            ) from None
        if not isinstance(body, dict):
            raise _unprocessable("the body must be a JSON object of named arguments")
        return body

    def _dispatch(self, handler, database_name, model, method, arguments) -> Any:
        database = self.databases.get(database_name or "")
        if database is None:
            raise _not_found("database not found")
        authorization = handler.headers.get("Authorization") or ""
        scheme, _, key = authorization.partition(" ")
        if scheme.lower() != "bearer" or key not in database.keys:
            raise _Error(
                HTTPStatus.UNAUTHORIZED, "werkzeug.exceptions.Unauthorized", "Invalid apikey"
            )
        if model not in database.fields:
            raise _not_found(f"the model '{model}' does not exist")
        if method.startswith("_") or method not in _METHODS:
            raise _not_found(f"The method '{method}' does not exist on the model '{model}'")
        if model not in database.keys[key]:
            raise _Error(
                HTTPStatus.FORBIDDEN,
                "odoo.exceptions.AccessError",
                f"You are not allowed to access '{model}' records.",
            )
        function, model_level, accepted = _METHODS[method]
        arguments = dict(arguments)
        ids = arguments.pop("ids", [])
        context = arguments.pop("context", None) or {}
        if not isinstance(context, dict):
            raise _unprocessable("context must be a JSON object")
        if model_level and ids:
            raise _unprocessable(f"cannot call {model}.{method} with ids")
        if not isinstance(ids, list) or not all(isinstance(i, int) for i in ids):
            raise _unprocessable("ids must be a list of integers")
        unexpected = set(arguments) - accepted
        if unexpected:
            raise _unprocessable(f"unexpected arguments: {', '.join(sorted(unexpected))}")
        if "fields" in arguments:  # `fields` would shadow the model's fields below
            arguments["fields_"] = arguments.pop("fields")
        if method == "create" and model in database.creates:
            return database.creates[model](database, arguments["vals_list"])
        if method in _WRITES:
            stored = database.records.setdefault(model, [])
            return copy.deepcopy(function(stored, database.fields[model], ids, **arguments))
        records = database.records.get(model, [])
        # Odoo leaves archived records out of a search unless the domain names
        # `active` or the context sets active_test to false. Reading by ids
        # returns them.
        fields = database.fields[model]
        if (
            model_level
            and "active" in fields
            and context.get("active_test", True) is not False
            and not _names_active(arguments.get("domain", []))
        ):
            records = [r for r in records if r.get("active", True)]
        if method == "get_external_id":
            external = {
                d["res_id"]: f"{d['module']}.{d['name']}"
                for d in database.records.get("ir.model.data", [])
                if d["model"] == model
            }
            return function(records, database.fields[model], ids, external=external)
        return copy.deepcopy(function(records, database.fields[model], ids, **arguments))


# ---------------------------------------------------------------------------
# Synthetic sample data (rule 6): invented names on reserved example domains.

PARTNER_FIELDS: dict[str, dict[str, Any]] = {
    "name": {"string": "Name", "type": "char"},
    "is_company": {"string": "Is a Company", "type": "boolean"},
    "email": {"string": "Email", "type": "char"},
    "supplier_rank": {"string": "Supplier Rank", "type": "integer"},
    "active": {"string": "Active", "type": "boolean"},
    "ref": {"string": "Reference", "type": "char"},
}

MODEL_DATA_FIELDS: dict[str, dict[str, Any]] = {
    "module": {"string": "Module", "type": "char"},
    "name": {"string": "External Identifier", "type": "char"},
    "model": {"string": "Model Name", "type": "char"},
    "res_id": {"string": "Record ID", "type": "many2one_reference"},
}


def sample_partners() -> list[dict[str, Any]]:
    """Contacts of the invented coffee roaster the design's seed describes."""
    return [
        {
            "name": "Copperline Roasters",
            "is_company": True,
            "email": "hello@copperline.example",
            "supplier_rank": 0,
        },
        {
            "name": "Altiplano Green Coffee Co.",
            "is_company": True,
            "email": "orders@altiplano.example",
            "supplier_rank": 3,
        },
        {
            "name": "Mara Ilic",
            "is_company": False,
            "email": "mara@copperline.example",
            "supplier_rank": 0,
        },
        {
            "name": "Northgate Packaging",
            "is_company": True,
            "email": "sales@northgate.example",
            "supplier_rank": 1,
        },
        {"name": "Tomas Varga", "is_company": False, "email": False, "supplier_rank": 0},
    ]


def sample_database(
    *,
    keys: dict[str, frozenset[str]],
    partners: list[dict[str, Any]] | None = None,
    marker: str | None = None,
) -> Database:
    """A database holding ``partners`` (the sample ones by default), numbered
    from 1, and the fields of the models a reader may see.

    With ``marker``, it also holds the reset marker of ADR-0005: an archived
    contact after the others, whose ``ref`` is ``marker``, and its external
    id in ``ir.model.data``.
    """
    rows = sample_partners() if partners is None else partners
    numbered = [
        {"id": i, "active": True, "ref": False, **{k: v for k, v in row.items()}}
        for i, row in enumerate(copy.deepcopy(rows), start=1)
    ]
    model_data = []
    if marker is not None:
        marker_id = len(numbered) + 1
        numbered.append(
            {
                "id": marker_id,
                "name": "Reset marker",
                "is_company": False,
                "email": False,
                "supplier_rank": 0,
                "active": False,
                "ref": marker,
            }
        )
        model_data.append(
            {
                "id": 1,
                "module": "__odoo_copilot__",
                "name": "reset_marker",
                "model": "res.partner",
                "res_id": marker_id,
            }
        )
    return Database(
        keys=dict(keys),
        fields={
            "res.partner": PARTNER_FIELDS,
            "res.users": {"name": {"string": "Name", "type": "char"}},
            "ir.model.data": MODEL_DATA_FIELDS,
        },
        records={"res.partner": numbered, "ir.model.data": model_data},
    )
