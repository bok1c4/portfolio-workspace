"""Tests of the fake gateway (T-12) itself, spoken to with plain HTTP rather
than the library, so that what the library's tests rely on is pinned: the
call form, the token check, the route's tiers and the scripted failures.
"""

from __future__ import annotations

import http.client
import json
import subprocess
import sys

import pytest

from portfolio_platform_fakes.gateway import GATEWAY_PATH, VERIFY_PATH, GatewayFake, Step

TOKEN = "fake-gateway-token-test-0001"
TOKEN_ID = "f" * 32  # synthetic, in the form of a Cloudflare token id


@pytest.fixture
def gw():
    with GatewayFake(TOKEN, token_ids={TOKEN: TOKEN_ID}) as g:
        yield g


def send(gw, body, *, token=TOKEN, metadata=None, path=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["cf-aig-authorization"] = f"Bearer {token}"
    if metadata is not None:
        headers["cf-aig-metadata"] = json.dumps(metadata)
    conn = http.client.HTTPConnection("127.0.0.1", gw.port, timeout=5)
    try:
        conn.request(
            "POST",
            path or f"{GATEWAY_PATH}/compat/chat/completions",
            body=json.dumps(body),
            headers=headers,
        )
        r = conn.getresponse()
        return r.status, {k.lower(): v for k, v in r.getheaders()}, json.loads(r.read())
    finally:
        conn.close()


def routed(label="simple", tier="primary", fallback_allowed=True):
    return {"label": label, "tier": tier, "fallback_allowed": fallback_allowed, "image": False}


CHAT = {"model": "dynamic/portfolio", "messages": [{"role": "user", "content": "hi"}]}


def test_r015_the_fake_refuses_a_call_without_the_gateway_token(gw):
    for token in (None, "fake-wrong-token"):
        status, _, _ = send(gw, CHAT, token=token, metadata=routed())
        assert status == 401
    assert all(not r.authorized for r in gw.requests)
    assert all("cf-aig-authorization" not in r.headers for r in gw.requests)


def test_r017_the_fake_route_answers_with_the_model_of_the_label(gw):
    for label, model in gw.model_map.items():
        status, headers, body = send(gw, CHAT, metadata=routed(label))
        assert status == 200 and body["model"] == model
        assert headers["cf-aig-step"] == "0" and len(headers["cf-aig-log-id"]) == 32
        # seen: a routed answer names its provider and its model
        assert headers["cf-aig-provider"] == "workers-ai"
        assert headers["cf-aig-model"] == model


def test_r017_the_fake_route_refuses_an_unknown_label(gw):
    status, _, _ = send(gw, CHAT, metadata=routed("enormous"))
    assert status == 400


def test_r019_the_fake_route_falls_back_only_when_allowed(gw):
    gw.workers_ai = Step(kind="quota")
    status, headers, body = send(gw, CHAT, metadata=routed())
    assert (status, body["model"]) == (200, gw.fallback_model)
    assert headers["cf-aig-step"] == "0"  # says nothing: 0 on every answer, as seen
    assert (headers["cf-aig-provider"], headers["cf-aig-model"]) == (
        "openrouter",
        gw.fallback_model,
    )
    assert body["provider"] == "Recursive"  # OpenRouter's upstream, not ours
    status, _, _ = send(gw, CHAT, metadata=routed(fallback_allowed=False))
    assert status == 429
    status, headers, body = send(gw, CHAT, metadata=routed(tier="fallback", fallback_allowed=False))
    assert (status, headers["cf-aig-step"], body["model"]) == (200, "0", gw.fallback_model)


IMAGE_CHAT = {
    "model": "dynamic/portfolio",
    "messages": [
        {
            "role": "user",
            "content": [
                {"type": "text", "text": "what is this?"},
                {"type": "image_url", "image_url": {"url": "data:image/png;base64,AAAA"}},
            ],
        }
    ],
}


def with_image(label="simple", tier="primary", fallback_allowed=True):
    return {**routed(label, tier, fallback_allowed), "image": True}


@pytest.mark.parametrize("label", ["simple", "medium", "hard"])
def test_r055_r019_the_fake_route_never_sends_an_image_to_the_fallback(gw, label):
    """S-9 (proposed): with an image, tier primary asks the image model only,
    even when it refuses and fallback_allowed is true; any other tier ends
    with no model asked."""
    status, _, body = send(gw, IMAGE_CHAT, metadata=with_image(label))
    assert (status, body["model"]) == (200, gw.image_model)
    gw.workers_ai = Step(kind="quota")
    status, _, _ = send(gw, IMAGE_CHAT, metadata=with_image(label))
    assert status == 429  # the image model's own refusal, passed on
    gw.route_end = "terminated"
    status, _, body = send(gw, IMAGE_CHAT, metadata=with_image(label))
    assert (status, body["internalCode"]) == (500, 2028)
    for tier in ("fallback", "secondary"):
        status, _, _ = send(gw, IMAGE_CHAT, metadata=with_image(label, tier, False))
        assert status == 400
    assert {m for m, _ in gw.asked} == {f"workers-ai/{gw.image_model}"}


def test_r055_the_fake_fallback_refuses_an_image_as_openrouter_did(gw):
    """Seen on 2026-12-04 (OQ-058): HTTP 404, "No endpoints found that
    support image input"."""
    status, _, body = send(gw, {**IMAGE_CHAT, "model": f"openrouter/{gw.fallback_model}"})
    assert status == 404
    assert body["error"]["message"] == "No endpoints found that support image input"
    assert gw.asked_with_image() == [f"openrouter/{gw.fallback_model}"]


def test_r020_the_fake_scripts_quota_codes_errors_and_retired_models(gw):
    gw.workers_ai = Step(kind="quota_code", status=400, code=3036)
    status, _, body = send(gw, CHAT, metadata=routed(fallback_allowed=False))
    assert status == 400 and body["errors"][0]["code"] == 3036
    gw.workers_ai = Step(kind="error", status=503)
    assert send(gw, CHAT, metadata=routed(fallback_allowed=False))[0] == 503
    gw.workers_ai = Step()
    gw.retired.add("workers-ai/@cf/example/simple")
    assert send(gw, CHAT, metadata=routed(fallback_allowed=False))[0] == 410


def test_r021_the_fake_answers_a_named_model_directly(gw):
    status, headers, body = send(gw, {**CHAT, "model": "workers-ai/@cf/example/named"})
    assert status == 200 and body["model"] == "@cf/example/named"
    assert "cf-aig-provider" not in headers and "cf-aig-model" not in headers
    assert headers["cf-aig-step"] == "0"
    status, headers, body = send(gw, {**CHAT, "model": "openrouter/example/free"})
    assert status == 200 and body["model"] == "example/free"
    assert "cf-aig-provider" not in headers and "cf-aig-model" not in headers


def test_r021_the_fake_headers_of_a_routed_answer_can_be_scripted(gw):
    gw.workers_ai = Step(routed_provider="", routed_model="")
    _, headers, _ = send(gw, CHAT, metadata=routed())
    assert "cf-aig-provider" not in headers and "cf-aig-model" not in headers
    gw.workers_ai = Step(routed_provider="elsewhere", routed_model="m")
    _, headers, _ = send(gw, CHAT, metadata=routed())
    assert (headers["cf-aig-provider"], headers["cf-aig-model"]) == ("elsewhere", "m")


def test_r020_the_fake_answers_in_the_ai_error_shape_seen_for_a_missing_model(gw):
    gw.workers_ai = Step(kind="ai_error", status=400, code=5007)
    status, _, body = send(gw, CHAT, metadata=routed(fallback_allowed=False))
    assert status == 400
    assert set(body) == {"name", "internalCode", "httpCode", "message", "description", "requestId"}
    assert (body["name"], body["internalCode"], body["httpCode"]) == ("AiError", 5007, 400)


def _embed(gw, texts):
    conn = http.client.HTTPConnection("127.0.0.1", gw.port, timeout=5)
    try:
        conn.request(
            "POST",
            f"{GATEWAY_PATH}/compat/embeddings",
            body=json.dumps({"model": "workers-ai/@cf/baai/bge-m3", "input": texts}),
            headers={"cf-aig-authorization": f"Bearer {TOKEN}"},
        )
        r = conn.getresponse()
        return r.status, json.loads(r.read())
    finally:
        conn.close()


def test_r024_the_fake_embedding_answer_looks_like_the_real_one(gw):
    status, body = _embed(gw, ["a", "b"])
    assert status == 200 and body["model"] == "@cf/baai/bge-m3"
    assert body["usage"]["prompt_tokens"] == 0
    assert [d["index"] for d in body["data"]] == [0, 1]
    gw.workers_ai = Step(embed_usage="null")
    assert _embed(gw, ["a"])[1]["usage"] is None
    gw.workers_ai = Step(embed_usage="missing")
    assert "usage" not in _embed(gw, ["a"])[1]
    gw.workers_ai = Step(embed_usage="reported", tokens_in=9)
    assert _embed(gw, ["a"])[1]["usage"]["prompt_tokens"] == 9


def test_r039_the_fake_token_check_returns_the_identifier_of_a_known_token(gw):
    def verify(token):
        conn = http.client.HTTPConnection("127.0.0.1", gw.port, timeout=5)
        try:
            conn.request("GET", VERIFY_PATH, headers={"Authorization": f"Bearer {token}"})
            r = conn.getresponse()
            return r.status, json.loads(r.read())
        finally:
            conn.close()

    status, body = verify(TOKEN)
    assert status == 200 and body["result"] == {"id": TOKEN_ID, "status": "active"}
    assert verify("fake-unknown-token")[0] == 401


def test_r015_the_fake_gateway_runs_as_its_own_process():
    proc = subprocess.Popen(
        [sys.executable, "-m", "portfolio_platform_fakes.gateway", "--port", "0", "--token", TOKEN],
        stdout=subprocess.PIPE,
        text=True,
    )
    try:
        port = int(proc.stdout.readline().split()[-1])
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
        conn.request(
            "POST",
            f"{GATEWAY_PATH}/compat/chat/completions",
            body=json.dumps(CHAT),
            headers={
                "cf-aig-authorization": f"Bearer {TOKEN}",
                "cf-aig-metadata": json.dumps(routed()),
            },
        )
        assert conn.getresponse().status == 200
        conn.close()
    finally:
        proc.terminate()
        proc.wait(5)
