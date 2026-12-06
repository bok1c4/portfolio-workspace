"""Embeddings, images and the named model of ``portfolio_platform.models``
(task T-14; requirements R-024, R-054 and R-055) against the fake gateway and
the fake count store Worker, through ``ModelAccessFakes``. Each test names the
requirement it proves; C-009 rules are named in the docstrings.

What the fakes stand for is unconfirmed against the live gateway (T-01): the
address and body of an embeddings request, how an image request is routed to a
model that reads images, how a named model is addressed. The tests prove the
library's side of each: what it sends, what it refuses before sending, what it
makes of the answers.

Images are tiny synthetic PNGs made in the test; the key strings are made up.
"""

from __future__ import annotations

import base64
import re
import struct
import zlib

import pytest
from conftest import MARKER_ADDRESS

from portfolio_platform import models
from portfolio_platform_fakes.gateway import Step
from portfolio_platform_fakes.model_access import EMBEDDING_MODEL, ModelAccessFakes

HELLO = [{"role": "user", "content": "hello"}]
TOOL = {"type": "function", "function": {"name": "look_up", "parameters": {"type": "object"}}}
NAMED = "workers-ai/@cf/example/named"
NAMED_OPENROUTER = "openrouter/example/judge"
IMAGE_MODEL = "@cf/example/vision"
MARKER_TEXT = "marker text 31c8a0d5"
UUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
BIG_SHARES = {"share.workers-ai": 100_000, "share.openrouter": 0}


def tiny_png() -> str:
    """A 1x1 PNG, made here, as a data address."""

    def chunk(kind: bytes, data: bytes) -> bytes:
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(b"\x00\xff\x00\x00"))
        + chunk(b"IEND", b"")
    )
    return "data:image/png;base64," + base64.b64encode(png).decode()


def image_part(url: str | None = None) -> dict:
    return {"type": "image_url", "image_url": {"url": url or tiny_png()}}


def with_image(text: str = "what is this?", url: str | None = None) -> list[dict]:
    return [{"role": "user", "content": [{"type": "text", "text": text}, image_part(url)]}]


@pytest.fixture
def fakes():
    with ModelAccessFakes() as f:
        yield f


@pytest.fixture
def prod():
    with ModelAccessFakes("production", limits=BIG_SHARES) as f:
        yield f


@pytest.fixture
def store_calls(monkeypatch):
    """Every call the library makes to the count store: (call, body)."""
    seen: list[tuple[str, dict]] = []
    real = models._store

    def spy(config, call, body, seconds):
        seen.append((call, dict(body)))
        return real(config, call, body, seconds)

    monkeypatch.setattr(models, "_store", spy)
    return seen


def reserves(store_calls) -> list[dict]:
    return [b for c, b in store_calls if c == "reserve"]


def settles(store_calls) -> list[dict]:
    models._wait_for_give_backs()
    return [b for c, b in store_calls if c == "settle"]


def nothing_sent(f: ModelAccessFakes, store_calls) -> None:
    assert f.gateway.requests == []  # not even the token check
    assert store_calls == []


def usage(f: ModelAccessFakes) -> dict:
    models._wait_for_give_backs()
    return f.usage()


# -- the names are exported


def test_r024_the_new_names_are_exported():
    for name in ("embed", "Embeddings"):
        assert name in models.__all__
        assert hasattr(models, name)


# -- R-024: embeddings use one model


@pytest.mark.parametrize("environment", ["development", "production"])
def test_r024_an_embedding_is_answered_and_names_bge_m3(environment):
    """C009-8, C009-12 and the conformance row: one vector per text, in the
    order given, the model naming bge-m3, in either environment."""
    with ModelAccessFakes(environment, limits=BIG_SHARES):
        result = models.embed(["alpha", "beta", "alpha"])
    assert isinstance(result, models.Embeddings)
    assert len(result.vectors) == 3
    assert result.vectors[0] == result.vectors[2] != result.vectors[1]
    assert all(isinstance(v, tuple) and v for v in result.vectors)
    assert all(isinstance(x, float) for v in result.vectors for x in v)
    assert "bge-m3" in result.model
    assert result.provider == "workers-ai"


def test_r024_the_answer_holds_every_field_of_c009_12(fakes):
    result = models.embed(["alpha"])
    assert UUID.match(result.call_id)
    assert result.gateway_log_id
    # The gateway reports 0 tokens for an embedding, so the usage holds the
    # library's own estimate: `["alpha"]` is 9 characters, 3 tokens.
    assert result.usage.input_tokens == 3
    assert result.usage.output_tokens == 0
    assert result.usage.allowance_measure == "workers_ai.unit"
    assert result.usage.allowance_amount == 1.0  # 3 tokens at the fake's rate, rounded up


def test_r024_the_request_names_bge_m3_on_workers_ai_with_no_label(fakes, store_calls):
    models.embed(["alpha", "beta"])
    (sent,) = fakes.gateway.embed_requests()
    assert sent.path == "/v1/fake-account/fake-gateway/compat/embeddings"
    assert sent.authorized
    assert sent.body == {"model": EMBEDDING_MODEL, "input": ["alpha", "beta"]}
    assert sent.metadata is None  # no label, no tier, nothing for a route
    assert fakes.gateway.chat_requests() == []


def test_r016_an_embedding_request_carries_no_label_and_no_visitor(prod, store_calls):
    """R-016 (embeddings carry no label), C009-8: the reserve body names the
    kind and nothing about a label, a model, a visitor or a question, in
    production too."""
    models.embed(["alpha"])
    (body,) = reserves(store_calls)
    assert body["kind"] == "embed"
    assert body["image"] is False
    assert body["tokens_out_max"] == 0
    assert body["tokens_in_estimate"] >= 1
    assert set(body) == {"id", "kind", "image", "tokens_in_estimate", "tokens_out_max"}
    (settled,) = settles(store_calls)
    assert settled["outcome"] == "answered"
    assert settled["provider"] == "workers-ai"
    assert settled["model"] == EMBEDDING_MODEL
    assert settled["tokens_out"] == 0


def test_r024_the_units_are_reserved_and_counted_against_the_workers_ai_share(fakes):
    result = models.embed(["x" * 400])
    spent = usage(fakes)
    assert spent["workers-ai"] == {"reserved": 0, "used": result.usage.allowance_amount}
    assert spent["workers-ai"]["used"] > 0
    assert spent["openrouter"] == {"reserved": 0, "used": 0}


def test_r024_the_estimate_is_the_texts_characters_divided_by_four(fakes, store_calls):
    models.embed(["x" * 398])  # 398 characters and the two quotes of the JSON text
    (body,) = reserves(store_calls)
    assert body["tokens_in_estimate"] == 101  # ceil((398 + 2 + 2) / 4)


def test_r024_with_the_share_spent_the_call_is_limit_reached_and_nothing_is_sent(
    fakes, store_calls
):
    """Second criterion: refused as in R-020, never by another embedding
    model. OpenRouter has room, and an embedding cannot use it."""
    fakes.set_limits({"share.workers-ai": 0, "share.openrouter": 5})
    with pytest.raises(models.LimitReached) as caught:
        models.embed(["alpha"])
    assert caught.value.limit == "daily"
    assert fakes.gateway.embed_requests() == []
    assert fakes.gateway.chat_requests() == []
    assert usage(fakes).get("openrouter", {"reserved": 0, "used": 0}) == {"reserved": 0, "used": 0}


@pytest.mark.parametrize("refusal", [Step(kind="quota"), Step(kind="quota_code", status=400)])
def test_r024_a_provider_refusal_is_no_capacity_and_no_other_model_answers(
    fakes, store_calls, refusal
):
    fakes.gateway.workers_ai = refusal
    with pytest.raises(models.NoCapacity) as caught:
        models.embed(["alpha"])
    assert not isinstance(caught.value, models.ModelFault | models.LimitReached)
    assert len(fakes.gateway.embed_requests()) == 1  # no second attempt
    assert fakes.gateway.chat_requests() == []  # the OpenRouter fallback is never asked
    assert usage(fakes)["workers-ai"] == {"reserved": 0, "used": 0}  # given back


def test_r024_an_answer_from_another_embedding_model_is_a_fault_not_a_result(fakes):
    fakes.gateway.workers_ai = Step(model="@cf/example/other-embedder")
    with pytest.raises(models.ModelFault) as caught:
        models.embed(["alpha"])
    assert not isinstance(caught.value, models.InvalidCall)
    assert usage(fakes)["workers-ai"]["reserved"] > 0  # a model ran: the reservation stands


def test_r024_the_model_is_what_the_provider_reports(fakes):
    fakes.gateway.workers_ai = Step(model="workers-ai/@cf/baai/bge-m3")
    assert models.embed(["alpha"]).model == "workers-ai/@cf/baai/bge-m3"


def test_r024_an_embedding_is_not_counted_for_a_visitor_or_refused_by_the_limit(prod, store_calls):
    """C009-9 row `embed()`, C009-23: embeddings are not counted. A visitor at
    ten questions still has the embedding answered, and the embedding adds no
    question or visitor row."""
    for _ in range(10):
        with models.question(MARKER_ADDRESS) as q:
            q.generate(HELLO, max_output_tokens=16)
    models._wait_for_give_backs()
    before = prod.store.store.dump()["visitor_counts"]
    with models.question(MARKER_ADDRESS) as q:
        with pytest.raises(models.LimitReached) as caught:
            q.generate(HELLO, max_output_tokens=16)
        assert caught.value.limit == "per_visitor"
        result = models.embed(["alpha"])
    assert len(result.vectors) == 1
    assert prod.store.store.dump()["visitor_counts"] == before


def test_r024_the_address_of_a_visitor_never_reaches_an_embedding_call(prod, store_calls):
    with models.question(MARKER_ADDRESS):
        models.embed(["alpha"])
    assert MARKER_ADDRESS not in repr(store_calls)
    assert MARKER_ADDRESS not in repr(prod.gateway.requests)


@pytest.mark.parametrize("texts", [None, "one text", [], [""], [1], ["ok", None], b"bytes", 5])
def test_r024_texts_that_are_not_a_non_empty_list_of_texts_are_invalid_and_nothing_is_sent(
    fakes, store_calls, texts
):
    with pytest.raises(models.InvalidCall):
        models.embed(texts)
    nothing_sent(fakes, store_calls)


def test_r024_embed_without_the_environment_is_invalid_and_nothing_is_sent(monkeypatch):
    with ModelAccessFakes() as f:
        monkeypatch.delenv("PLATFORM_ENVIRONMENT")
        with pytest.raises(models.InvalidCall):
            models.embed(["alpha"])
        assert f.gateway.requests == []


def test_r024_exception_messages_hold_no_text_of_the_request(fakes):
    fakes.gateway.workers_ai = Step(kind="error", status=500)
    with pytest.raises(models.ModelFault) as caught:
        models.embed([MARKER_TEXT])
    assert MARKER_TEXT not in str(caught.value)
    with pytest.raises(models.InvalidCall) as invalid:
        models.embed([MARKER_TEXT, 5])
    assert MARKER_TEXT not in str(invalid.value)


def test_r024_a_count_store_that_cannot_be_reached_is_no_capacity_and_the_gateway_is_not_called():
    with ModelAccessFakes() as f:
        f.store.unreachable = True
        with pytest.raises(models.NoCapacity):
            models.embed(["alpha"])
        assert f.gateway.embed_requests() == []


@pytest.mark.parametrize("status", [500, 410])
def test_r024_a_gateway_fault_is_a_fault_and_is_given_back(fakes, status):
    fakes.gateway.workers_ai = Step(kind="error", status=status)
    with pytest.raises(models.ModelFault) as caught:
        models.embed(["alpha"])
    assert caught.value.status == status
    assert usage(fakes)["workers-ai"] == {"reserved": 0, "used": 0}


def test_r024_an_unreachable_gateway_is_a_fault(fakes):
    fakes.gateway.unreachable = True
    with pytest.raises(models.ModelFault):
        models.embed(["alpha"])


@pytest.mark.parametrize(
    "body",
    [
        {"not": "embeddings"},
        {"data": [], "model": "@cf/baai/bge-m3", "usage": {"prompt_tokens": 1}},
        {"data": [{"embedding": []}], "model": "@cf/baai/bge-m3", "usage": {"prompt_tokens": 1}},
        {"data": [{"embedding": ["x"]}], "model": "@cf/baai/bge-m3", "usage": {"prompt_tokens": 1}},
        {"data": [{"embedding": [1.0]}], "model": "@cf/baai/bge-m3", "usage": "many"},
        {
            "data": [{"embedding": [1.0]}],
            "model": "@cf/baai/bge-m3",
            "usage": {"prompt_tokens": -3},
        },
        {
            "data": [{"embedding": [1.0]}],
            "model": "@cf/baai/bge-m3",
            "usage": {"prompt_tokens": "9"},
        },
        {
            "data": [{"embedding": [1.0]}, {"embedding": [1.0, 2.0]}],
            "model": "@cf/baai/bge-m3",
            "usage": {"prompt_tokens": 1},
        },
    ],
)
def test_r024_an_answer_that_is_not_embeddings_for_the_texts_is_a_fault(fakes, body, monkeypatch):
    real = models._http

    def answer(method, url, headers, payload, seconds):
        if url.endswith("/compat/embeddings"):
            return models._Response(200, {"cf-aig-log-id": "x"}, body)
        return real(method, url, headers, payload, seconds)

    monkeypatch.setattr(models, "_http", answer)
    with pytest.raises(models.ModelFault):
        models.embed(["alpha", "beta"][: len(body.get("data", [1, 2])) or 2])


def test_r024_vectors_are_put_in_the_order_of_the_texts_by_their_index():
    body = {
        "data": [
            {"embedding": [3.0, 3.0], "index": 2},
            {"embedding": [1.0, 1.0], "index": 0},
            {"embedding": [2.0, 2.0], "index": 1},
        ],
        "model": "@cf/baai/bge-m3",
        "usage": {"prompt_tokens": 3},
    }
    vectors, model, tokens = models._read_embeddings(body, 3)
    assert vectors == [[1.0, 1.0], [2.0, 2.0], [3.0, 3.0]]
    assert (model, tokens) == ("@cf/baai/bge-m3", 3)
    body["data"][1]["index"] = 2  # an index used twice
    assert models._read_embeddings(body, 3) is None


# -- R-054: only development may name a model


def test_r054_a_named_model_on_the_list_answers_in_development(fakes):
    """First criterion; C009-7, C009-11: the call goes to that model and the
    answer reports it, with no label and no fallback."""
    fakes.gateway.workers_ai = Step(text="from the named model", model="@cf/example/named")
    answer = models.generate(HELLO, model=NAMED)
    assert answer.text == "from the named model"
    assert (answer.provider, answer.model) == ("workers-ai", "@cf/example/named")
    assert answer.label is None
    assert answer.fell_back is False
    (chat,) = fakes.gateway.chat_requests()
    assert chat.body["model"] == NAMED  # not the route
    assert chat.body["messages"] == HELLO


def test_r054_a_named_openrouter_model_answers_and_counts_one_request(fakes):
    fakes.gateway.openrouter = Step(text="judged", model="example/judge")
    answer = models.generate(HELLO, model=NAMED_OPENROUTER)
    assert (answer.provider, answer.label, answer.fell_back) == ("openrouter", None, False)
    assert answer.usage.allowance_measure == "openrouter.request"
    assert answer.usage.allowance_amount == 1.0
    spent = usage(fakes)
    assert spent["openrouter"] == {"reserved": 0, "used": 1}
    assert spent["workers-ai"] == {"reserved": 0, "used": 0}
    (chat,) = fakes.gateway.chat_requests()
    assert chat.body["model"] == NAMED_OPENROUTER


def test_r054_a_named_call_carries_no_label_and_r016_r017_do_not_apply(fakes, store_calls):
    """Fourth criterion: nothing about a label is sent to the store or to the
    gateway, even for a request the label rules would call hard."""
    models.generate(HELLO, tools=[TOOL] * 4, model=NAMED)
    (body,) = reserves(store_calls)
    assert "label" not in body
    assert body["model"] == NAMED
    assert body["kind"] == "generate"
    (chat,) = fakes.gateway.chat_requests()
    assert chat.metadata is None
    (settled,) = settles(store_calls)
    assert settled["model"] == NAMED and settled["provider"] == "workers-ai"


def test_r054_a_named_call_is_reserved_at_the_models_rate_against_its_providers_share(
    fakes, store_calls
):
    answer = models.generate(HELLO, model=NAMED, max_output_tokens=1_000)
    # The fake limits rate this model at 2000 per million tokens in and out.
    assert answer.usage.allowance_amount == 1.0  # 50 in and 20 out, rounded up
    assert usage(fakes)["workers-ai"]["used"] == 1


def test_r054_a_named_model_has_no_fallback(fakes):
    """C009-7: a refusal by the named model's provider is NoCapacity; the
    fallback model is never asked."""
    fakes.gateway.workers_ai = Step(kind="quota")
    with pytest.raises(models.NoCapacity):
        models.generate(HELLO, model=NAMED)
    assert len(fakes.gateway.chat_requests()) == 1
    assert usage(fakes)["openrouter"] == {"reserved": 0, "used": 0}


@pytest.mark.parametrize(
    ("name", "limits"),
    [
        (NAMED, {"share.workers-ai": 0, "share.openrouter": 5}),
        (NAMED_OPENROUTER, {"share.workers-ai": 100, "share.openrouter": 0}),
    ],
)
def test_r054_a_named_model_uses_only_its_providers_share(fakes, name, limits):
    """C009-25: with that provider's share spent the call is refused, though
    the other provider has room."""
    fakes.set_limits(limits)
    with pytest.raises(models.LimitReached) as caught:
        models.generate(HELLO, model=name)
    assert caught.value.limit == "daily"
    assert fakes.gateway.chat_requests() == []


@pytest.mark.parametrize(
    "name",
    [
        "workers-ai/@cf/example/not-on-the-list",
        "openrouter/example/not-on-the-list",
        "@cf/example/named",
        "",
        5,
        ["workers-ai/@cf/example/named"],
    ],
)
def test_r054_a_named_model_not_on_the_list_is_invalid_and_nothing_is_sent(
    fakes, store_calls, name
):
    """Second criterion: refused, and no model (and no store) is called."""
    with pytest.raises(models.InvalidCall):
        models.generate(HELLO, model=name)
    nothing_sent(fakes, store_calls)


@pytest.mark.parametrize("name", [NAMED, NAMED_OPENROUTER, "workers-ai/@cf/example/not-listed"])
def test_r054_in_production_any_named_model_is_invalid_and_neither_fake_sees_a_request(
    prod, store_calls, name
):
    """Third criterion and the conformance row; C009-9."""
    with pytest.raises(models.InvalidCall):
        models.generate(HELLO, visitor_address=models.NOT_A_VISITOR, model=name)
    with pytest.raises(models.InvalidCall):
        models.generate(HELLO, model=name)
    nothing_sent(prod, store_calls)


def test_r054_the_library_holds_only_the_names_the_configuration_gives(monkeypatch):
    """Fail closed: without the fakes' helper only the names on the
    configuration's allowed list can be named (D-050; owner, 2026-12-06),
    none of the label models but the hard label's, and not the embedding."""
    assert models.ALLOWED_MODELS == frozenset({"workers-ai/@cf/openai/gpt-oss-120b"})
    assert "workers-ai/@cf/baai/bge-m3" not in models.ALLOWED_MODELS


def test_r054_an_eval_run_names_a_judge_and_reads_who_answered(fakes):
    """C009-30: development, no visitor passed; provider and model are read
    from the answer."""
    answer = models.generate(HELLO, model=NAMED, visitor_address=models.NOT_A_VISITOR)
    assert (answer.provider, answer.model) == ("workers-ai", "@cf/example/named")


def test_r054_a_question_in_development_answers_by_label_and_names_no_model(fakes):
    """C009-31: `Question.generate()` takes no `model`."""
    with models.question(MARKER_ADDRESS) as q, pytest.raises(TypeError):
        q.generate(HELLO, model=NAMED)
    assert fakes.gateway.requests == []


# -- R-055: a request with an image goes to a model that reads images


@pytest.mark.parametrize(
    ("label", "extra"),
    [
        ("simple", {}),
        ("medium", {"tools": [TOOL]}),
        ("hard", {"tools": [TOOL] * 4}),
    ],
)
def test_r055_an_image_request_of_any_label_is_answered_by_a_model_that_reads_images(
    fakes, store_calls, label, extra
):
    """First criterion; C009-6: image is true in the reserve body and in the
    gateway's metadata beside the label, and the answering model is one the
    map marks as reading images. S-9: the store allows no fallback
    for it, so the metadata says fallback_allowed false."""
    answer = models.generate(with_image(), **extra)
    assert answer.label == label
    assert f"{answer.provider}/{answer.model}" in fakes.gateway.image_readers
    assert answer.model == IMAGE_MODEL
    assert answer.fell_back is False
    (body,) = reserves(store_calls)
    assert body["image"] is True and body["label"] == label
    (chat,) = fakes.gateway.chat_requests()
    assert chat.metadata == {
        "label": label,
        "tier": "primary",
        "fallback_allowed": False,
        "image": True,
    }
    assert fakes.gateway.asked_with_image() == [f"workers-ai/{IMAGE_MODEL}"]
    assert chat.body["messages"] == with_image()  # the part reaches the gateway as given
    assert chat.body["model"] == models.ROUTE_MODEL


def test_r055_a_text_request_is_marked_without_an_image(fakes, store_calls):
    models.generate(HELLO)
    (body,) = reserves(store_calls)
    assert body["image"] is False
    (chat,) = fakes.gateway.chat_requests()
    assert chat.metadata["image"] is False


# S-9 (approved by the owner on 2026-12-04, OQ-060): the fallback,
# `recursive/flint-v1.1:free`, does not read images, so a request with an
# image has no fallback. Each case below runs for every label.

LABELS_EXTRA = [("simple", {}), ("medium", {"tools": [TOOL]}), ("hard", {"tools": [TOOL] * 4})]


def test_r055_r019_the_fallback_does_not_read_images(fakes):
    """The fake gateway's fallback refuses an image as OpenRouter did on
    2026-12-04 (HTTP 404), so a test that sent it one would fail."""
    assert f"openrouter/{fakes.gateway.fallback_model}" not in fakes.gateway.image_readers
    assert fakes.gateway.fallback_model == "recursive/flint-v1.1:free"


@pytest.mark.parametrize(("label", "extra"), LABELS_EXTRA)
def test_r055_r019_when_the_image_model_refuses_for_quota_the_call_is_no_capacity_and_the_fallback_is_not_asked(  # noqa: E501
    fakes, label, extra
):
    """R-055 second criterion as amended by S-9: the image model refuses and
    the gateway passes its quota refusal on (429): NoCapacity, as in R-020,
    and no other model is asked, though the OpenRouter share is free."""
    fakes.gateway.workers_ai = Step(kind="quota")
    with pytest.raises(models.NoCapacity):
        models.generate(with_image(), **extra)
    (chat,) = fakes.gateway.chat_requests()
    assert chat.metadata["image"] is True and chat.metadata["fallback_allowed"] is False
    assert fakes.gateway.asked == [(f"workers-ai/{IMAGE_MODEL}", True)]
    assert usage(fakes)["workers-ai"] == {"reserved": 0, "used": 0}
    assert usage(fakes)["openrouter"] == {"reserved": 0, "used": 0}


@pytest.mark.parametrize(("label", "extra"), LABELS_EXTRA)
def test_r055_r019_a_quota_code_from_the_image_model_is_no_capacity(fakes, label, extra):
    fakes.gateway.workers_ai = Step(kind="quota_code", status=400, code=3036)
    with pytest.raises(models.NoCapacity):
        models.generate(with_image(), **extra)
    assert fakes.gateway.asked_with_image() == [f"workers-ai/{IMAGE_MODEL}"]


@pytest.mark.parametrize(("label", "extra"), LABELS_EXTRA)
def test_r055_r019_a_route_terminated_without_an_answer_is_a_fault_and_the_fallback_is_not_asked(
    fakes, label, extra
):
    """When the image model fails, its fallback output leads to the end; the
    real gateway answered such an end HTTP 500 with internalCode 2028 on
    2026-12-04. That says nothing about why the model failed, so it is a
    fault, never NoCapacity (design, "The two refusals and faults"), and the
    reservation is given back."""
    fakes.gateway.workers_ai = Step(kind="quota")
    fakes.gateway.route_end = "terminated"
    with pytest.raises(models.ModelFault) as caught:
        models.generate(with_image(), **extra)
    assert not isinstance(caught.value, models.NoCapacity)
    assert caught.value.status == 500
    assert fakes.gateway.asked == [(f"workers-ai/{IMAGE_MODEL}", True)]
    assert usage(fakes)["workers-ai"] == {"reserved": 0, "used": 0}


@pytest.mark.parametrize(("label", "extra"), LABELS_EXTRA)
def test_r055_r019_with_the_workers_ai_share_spent_an_image_request_is_limit_reached_and_nothing_is_sent(  # noqa: E501
    fakes, store_calls, label, extra
):
    """The OpenRouter share is free, but an image request is never reserved
    there: the store refuses it daily and the gateway is not called."""
    fakes.set_limits({"share.workers-ai": 1})
    with pytest.raises(models.LimitReached) as caught:
        models.generate(with_image(), **extra)
    assert caught.value.limit == "daily"
    assert fakes.gateway.chat_requests() == []
    (body,) = reserves(store_calls)
    assert body["image"] is True
    assert usage(fakes) == {}
    # A text request of the same label still falls back.
    answer = models.generate(HELLO, **extra)
    assert answer.fell_back is True


def _store_answering(monkeypatch, **changes):
    """Makes the count store's reserve answer say something else."""
    real = models._store

    def changed(config, call, body, seconds):
        response = real(config, call, body, seconds)
        if call == "reserve" and isinstance(response.body, dict) and response.status == 200:
            response.body.update(changes)
        return response

    monkeypatch.setattr(models, "_store", changed)


def test_r055_r019_a_store_answering_tier_fallback_for_an_image_is_a_fault_and_no_model_is_asked(
    fakes, monkeypatch
):
    """Belt and braces: the store never answers tier fallback for an image
    (S-9); if it ever does, the gateway is not called, the reservation is
    given back and the call is a fault."""
    _store_answering(monkeypatch, tier="fallback", fallback_allowed=False)
    with pytest.raises(models.ModelFault) as caught:
        models.generate(with_image())
    assert not isinstance(caught.value, models.NoCapacity | models.LimitReached)
    assert fakes.gateway.chat_requests() == []
    assert fakes.gateway.asked == []
    assert usage(fakes)["workers-ai"] == {"reserved": 0, "used": 0}


def test_r055_r019_a_store_allowing_a_fallback_for_an_image_is_sent_as_not_allowed(
    fakes, monkeypatch
):
    _store_answering(monkeypatch, fallback_allowed=True)
    fakes.gateway.workers_ai = Step(kind="quota")
    with pytest.raises(models.NoCapacity):
        models.generate(with_image())
    (chat,) = fakes.gateway.chat_requests()
    assert chat.metadata["fallback_allowed"] is False
    assert fakes.gateway.asked_with_image() == [f"workers-ai/{IMAGE_MODEL}"]


def test_r019_a_text_request_still_falls_back_when_its_model_refuses(fakes):
    fakes.gateway.workers_ai = Step(kind="quota")
    answer = models.generate(HELLO)
    assert (answer.provider, answer.model, answer.fell_back) == (
        "openrouter",
        "recursive/flint-v1.1:free",
        True,
    )
    assert fakes.gateway.asked_with_image() == []


def test_r055_with_every_share_spent_the_image_request_is_limit_reached_and_nothing_is_sent(
    fakes,
):
    fakes.set_limits({"share.workers-ai": 0, "share.openrouter": 0})
    with pytest.raises(models.LimitReached) as caught:
        models.generate(with_image())
    assert caught.value.limit == "daily"
    assert fakes.gateway.chat_requests() == []


def test_r055_no_answer_to_an_image_request_came_from_a_model_that_cannot_read_images(fakes):
    """The fake gateway answers an image request 404 from a model outside its
    image readers (as OpenRouter did, 2026-12-04). If the library or the
    fake's route ever sent one to a model of the label map or to the
    fallback, this call would fail instead of being answered."""
    for label_extra in ({}, {"tools": [TOOL]}, {"tools": [TOOL] * 4}):
        models.generate(with_image(), **label_extra)
    for chat in fakes.gateway.chat_requests():
        assert chat.metadata["image"] is True
    assert set(fakes.gateway.asked_with_image()) == {f"workers-ai/{IMAGE_MODEL}"}
    fakes.gateway.image_readers.clear()
    with pytest.raises(models.ModelFault) as caught:
        models.generate(with_image())
    assert caught.value.status == 404  # the fake refuses what the library cannot prevent


@pytest.mark.parametrize(
    "url",
    [
        tiny_png(),
        "data:image/jpeg;base64,/9j/4AAQ",
        "https://images.example.test/page-1.png",
    ],
)
def test_r055_the_two_address_forms_of_c009_6_are_accepted(fakes, url):
    assert models.generate(with_image(url=url)).text == "fake answer"


@pytest.mark.parametrize(
    "part",
    [
        {"type": "image_url"},
        {"type": "image_url", "image_url": "https://images.example.test/a.png"},
        {"type": "image_url", "image_url": {}},
        {"type": "image_url", "image_url": {"url": ""}},
        {"type": "image_url", "image_url": {"url": 5}},
        {"type": "image_url", "image_url": {"url": "http://images.example.test/a.png"}},
        {"type": "image_url", "image_url": {"url": "file:///tmp/a.png"}},
        {"type": "image_url", "image_url": {"url": "data:text/plain;base64,AAAA"}},
        {"type": "image_url", "image_url": {"url": "data:image/png,AAAA"}},
        {"type": "image_url", "image_url": {"url": "data:image/png;base64,"}},
        {"type": "image_url", "image_url": {"url": "https://"}},
        {"type": "input_audio", "input_audio": {}},
    ],
)
def test_r055_an_image_part_that_is_not_one_of_the_two_forms_is_invalid_and_nothing_is_sent(
    fakes, store_calls, part
):
    with pytest.raises(models.InvalidCall):
        models.generate([{"role": "user", "content": [{"type": "text", "text": "a"}, part]}])
    nothing_sent(fakes, store_calls)


def test_r055_a_refused_image_address_is_not_quoted_in_the_error(fakes):
    url = "http://images.example.test/" + MARKER_TEXT
    with pytest.raises(models.InvalidCall) as caught:
        models.generate(with_image(url=url))
    assert MARKER_TEXT not in str(caught.value)


def test_r055_an_image_adds_a_fixed_estimate_and_its_address_adds_no_characters():
    def estimate(messages) -> int:
        return models._estimate_input_tokens(models._check_request(messages, None, None, None))

    plain = estimate([{"role": "user", "content": [{"type": "text", "text": "what is this?"}]}])
    small = estimate(with_image())
    huge = estimate(with_image(url="data:image/png;base64," + "A" * 400_000))
    two = estimate(
        [
            {
                "role": "user",
                "content": [{"type": "text", "text": "what is this?"}, image_part(), image_part()],
            }
        ]
    )
    assert huge == small  # the address is no text
    assert small - plain >= models.IMAGE_TOKEN_ESTIMATE
    # a second image adds its estimate and the few characters of its part
    assert 0 <= two - small - models.IMAGE_TOKEN_ESTIMATE <= 10
    # a large page image is not swamped into the "hard" label by its base64
    huge_request = models._check_request(
        with_image(url="data:image/png;base64," + "A" * 400_000), None, None, None
    )
    assert models._label(huge_request)[0] == "simple"


def test_r055_the_estimate_reserved_for_an_image_request_includes_the_image(fakes, store_calls):
    models.generate(with_image(), max_output_tokens=16)
    (body,) = reserves(store_calls)
    assert body["tokens_in_estimate"] >= models.IMAGE_TOKEN_ESTIMATE
    assert body["tokens_out_max"] == 16


def test_r055_a_visitors_question_may_hold_an_image_call(prod, store_calls):
    """C009-9 has no refusal for an image in a question: it is a counted text
    call of the question, with the visitor's address and the question sent."""
    with models.question(MARKER_ADDRESS) as q:
        answer = q.generate(with_image(), max_output_tokens=16)
    assert answer.model == IMAGE_MODEL
    (body,) = reserves(store_calls)
    assert body["image"] is True
    assert body["visitor"] == MARKER_ADDRESS and body["question"]
    (chat,) = prod.gateway.chat_requests()
    assert chat.metadata["image"] is True
    assert MARKER_ADDRESS not in repr(chat.body) and MARKER_ADDRESS not in repr(chat.metadata)


def test_r055_an_image_call_in_development_through_a_question_is_answered(fakes, store_calls):
    with models.question(MARKER_ADDRESS) as q:
        q.generate(with_image(), max_output_tokens=16)
    (body,) = reserves(store_calls)
    assert body["image"] is True and "visitor" not in body and "question" not in body


def test_r055_an_image_call_with_not_a_visitor_in_production_is_answered(prod, store_calls):
    models.generate(with_image(), visitor_address=models.NOT_A_VISITOR)
    (body,) = reserves(store_calls)
    assert body["image"] is True and body["visitor"] == models.NOT_A_VISITOR


# -- OQ-052 (a), undecided by the owner: a named model with an image


def test_oq052a_a_named_model_with_an_image_is_refused_and_nothing_is_sent(fakes, store_calls):
    """The most conservative reading, until the owner answers: InvalidCall
    before anything is sent (C009-9 row, `generate(model=...)` with an
    image). The decision is the constant `NAMED_MODEL_WITH_IMAGE_ALLOWED`."""
    assert models.NAMED_MODEL_WITH_IMAGE_ALLOWED is False
    with pytest.raises(models.InvalidCall):
        models.generate(with_image(), model=NAMED)
    nothing_sent(fakes, store_calls)


def test_oq052a_in_production_a_named_model_with_an_image_is_invalid_and_nothing_is_sent(
    prod, store_calls
):
    with pytest.raises(models.InvalidCall):
        models.generate(with_image(), visitor_address=models.NOT_A_VISITOR, model=NAMED)
    nothing_sent(prod, store_calls)


def test_oq052a_flipping_the_one_constant_gives_the_proposed_reading(
    fakes, store_calls, monkeypatch
):
    """Shows only that the decision is one line: with the constant True the
    call is accepted in development and sent to the named model, which here
    reads images. It is not a decision."""
    monkeypatch.setattr(models, "NAMED_MODEL_WITH_IMAGE_ALLOWED", True)
    fakes.gateway.image_readers.add(NAMED)
    answer = models.generate(with_image(), model=NAMED)
    assert (answer.provider, answer.label) == ("workers-ai", None)
    (chat,) = fakes.gateway.chat_requests()
    assert chat.body["model"] == NAMED
    assert chat.body["messages"] == with_image()
    (body,) = reserves(store_calls)
    assert body["model"] == NAMED and body["image"] is True


# -- R-024: an embedding is counted with the library's own estimate


def test_r024_the_default_answer_names_bge_m3_as_the_real_one_does(fakes):
    """Seen: the real answer's `model` is `@cf/baai/bge-m3` with no provider
    prefix, and its `usage.prompt_tokens` is 0 (the fake's default)."""
    result = models.embed(["alpha"])
    assert result.model == "@cf/baai/bge-m3"


def test_r024_an_embedding_is_settled_with_the_estimate_when_the_answer_reports_none(
    fakes, store_calls
):
    result = models.embed(["x" * 398])
    (reserved,) = reserves(store_calls)
    (settled,) = settles(store_calls)
    assert reserved["tokens_in_estimate"] == 101
    assert settled["tokens_in"] == 101 and settled["tokens_out"] == 0
    assert result.usage.input_tokens == 101
    spent = usage(fakes)["workers-ai"]
    assert spent["reserved"] == 0 and spent["used"] == result.usage.allowance_amount > 0


@pytest.mark.parametrize("shape", ["zero", "null", "missing"])
def test_r024_zero_null_and_missing_usage_all_settle_with_the_estimate(fakes, store_calls, shape):
    fakes.gateway.workers_ai = Step(embed_usage=shape)
    result = models.embed(["alpha", "beta"])

    estimate = -(-len('["alpha","beta"]') // 4)
    assert result.usage.input_tokens == estimate
    (settled,) = settles(store_calls)
    assert settled["tokens_in"] == estimate
    assert usage(fakes)["workers-ai"]["used"] > 0  # the store counts units for it


def test_r024_tokens_the_answer_does_report_are_used_instead_of_the_estimate(fakes, store_calls):
    fakes.gateway.workers_ai = Step(embed_usage="reported", tokens_in=50)
    result = models.embed(["alpha"])
    assert result.usage.input_tokens == 50
    (settled,) = settles(store_calls)
    assert settled["tokens_in"] == 50
