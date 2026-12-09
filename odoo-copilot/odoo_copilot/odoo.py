"""The backend's JSON-2 transport for Odoo 20.0 (R-042, R-114).

Nothing else in the package talks to Odoo (docs/design.md, module `odoo`).
A call has a 20-second timeout, follows no redirect, and fails with an
:class:`OdooError` that carries only a code, never Odoo's message, address
or key (R-115).

The codes, and where each is defined:

- ``timeout``: no answer within 20 seconds. R-091, with R-096.
- ``odoo_unreachable``: no connection, or a 5xx answer. R-091 (S-1).
- ``invalid_request``: a model or method name not in Odoo's form, arguments
  that are not JSON, or a 400 or 422 answer. R-091 (S-1).
- ``validation_error``: Odoo's ``UserError`` or ``ValidationError``. R-091.
- ``authentication_failed``: a 401 answer, or ``AccessDenied``; the key is
  wrong, revoked or expired. This module.
- ``access_denied``: a 403 answer, or ``AccessError``; the user lacks the
  right (R-114). This module.
- ``not_found``: a 404 answer, or ``MissingError``. This module.
- ``invalid_response``: a 200 answer that is not JSON, a 3xx, or another
  answer the client does not expect. This module.

The last four are internal to the backend: the design's module table says
only that errors are "mapped to codes". Each caller maps them to what it
publishes. C-007's tools (task T-10) may refuse with R-091's codes only, so
T-10 maps these four onto them, with its tests.
"""

import json
import re
from http.client import HTTPConnection, HTTPException, HTTPSConnection
from typing import Any
from urllib.parse import urlsplit

from .config import OdooConnection

_TIMEOUT_SECONDS = 20
_MODEL = re.compile(r"[a-zA-Z_][a-zA-Z0-9_]*(?:\.[a-zA-Z_][a-zA-Z0-9_]*)*")
_METHOD = re.compile(r"[a-zA-Z][a-zA-Z0-9_]*")
_ERROR_CODES = {
    400: "invalid_request",
    401: "authentication_failed",
    403: "access_denied",
    404: "not_found",
    422: "invalid_request",
}
_EXCEPTION_CODES = {
    "odoo.exceptions.AccessDenied": "authentication_failed",
    "odoo.exceptions.AccessError": "access_denied",
    "odoo.exceptions.MissingError": "not_found",
    "odoo.exceptions.UserError": "validation_error",
    "odoo.exceptions.ValidationError": "validation_error",
}


class OdooError(RuntimeError):
    """A stable code safe for callers to report without upstream details."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


class OdooClient:
    """One configured origin, database and API key."""

    def __init__(self, connection: OdooConnection) -> None:
        self._connection = connection

    def call(self, model: str, method: str, /, **arguments: Any) -> Any:
        """Send one JSON-2 request and return Odoo's decoded method result."""
        if not _MODEL.fullmatch(model) or not _METHOD.fullmatch(method):
            raise OdooError("invalid_request")

        origin = urlsplit(self._connection.url)
        connect = HTTPSConnection if origin.scheme == "https" else HTTPConnection
        http = connect(origin.hostname, origin.port, timeout=_TIMEOUT_SECONDS)
        try:
            body = json.dumps(arguments, allow_nan=False).encode()
            http.request(
                "POST",
                f"/json/2/{model}/{method}",
                body=body,
                headers={
                    "Authorization": f"bearer {self._connection.api_key}",
                    "X-Odoo-Database": self._connection.database,
                    "Content-Type": "application/json; charset=utf-8",
                    "Accept": "application/json",
                    "User-Agent": "odoo-copilot",
                },
            )
            with http.getresponse() as response:
                status = response.status
                payload = response.read()
        except TimeoutError:
            raise OdooError("timeout") from None
        except (OSError, HTTPException):
            raise OdooError("odoo_unreachable") from None
        except (TypeError, ValueError):
            raise OdooError("invalid_request") from None
        finally:
            http.close()

        try:
            result = json.loads(payload)
        except ValueError:
            if status == 200:
                raise OdooError("invalid_response") from None
            result = None

        if status == 200:
            return result
        if 400 <= status < 500 and isinstance(result, dict):
            name = result.get("name")
            if isinstance(name, str) and name in _EXCEPTION_CODES:
                raise OdooError(_EXCEPTION_CODES[name])
        fallback = "odoo_unreachable" if status >= 500 else "invalid_response"
        raise OdooError(_ERROR_CODES.get(status, fallback))
