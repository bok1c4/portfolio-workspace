"""A minimal HTTP client for the count store fake's tests. Not the `models`
library (task T-12); only enough to send one call and read the answer."""

from __future__ import annotations

import http.client
import json
import uuid
from urllib.parse import urlencode

from portfolio_platform_fakes.count_store import CountStoreFake, store_dir

GETS = {"usage", "month", "health"}

BASE_LIMITS: dict = json.loads((store_dir() / "examples" / "limits.json").read_text())["limits"]


def call(
    fake: CountStoreFake,
    name: str,
    body=None,
    *,
    query: dict | None = None,
    auth: str = "good",
    method: str | None = None,
    raw_body: bytes | None = None,
    timeout: float = 10,
) -> tuple[int, dict]:
    method = method or ("GET" if name in GETS else "POST")
    path = f"/v1/{name}" + (f"?{urlencode(query)}" if query else "")
    headers = {"Content-Type": "application/json"}
    if auth == "good":
        headers["Authorization"] = f"Bearer {fake.secret}"
    elif auth == "wrong":
        headers["Authorization"] = "Bearer not-the-secret"
    elif auth != "none":
        headers["Authorization"] = auth
    data = None
    if method != "GET":
        data = raw_body if raw_body is not None else json.dumps(body or {}).encode()
    conn = http.client.HTTPConnection("127.0.0.1", fake.port, timeout=timeout)
    try:
        conn.request(method, path, body=data, headers=headers)
        response = conn.getresponse()
        return response.status, json.loads(response.read())
    finally:
        conn.close()


def set_limits(fake: CountStoreFake, overrides: dict | None = None) -> None:
    limits = dict(BASE_LIMITS)
    for k, v in (overrides or {}).items():
        if v is None:
            limits.pop(k, None)
        else:
            limits[k] = v
    status, body = call(fake, "limits", {"limits": limits})
    assert status == 200, body


def simple(**extra) -> dict:
    return {
        "id": str(uuid.uuid4()),
        "kind": "generate",
        "label": "simple",
        "tokens_in_estimate": 1000,
        "tokens_out_max": 1000,
        **extra,
    }


def ask(visitor: str, question: str, **extra) -> dict:
    """A production visitor's text call of one question (S-8): 1 unit at the
    limits of limits.json."""
    return simple(
        visitor=visitor, question=question, tokens_in_estimate=100, tokens_out_max=100, **extra
    )
