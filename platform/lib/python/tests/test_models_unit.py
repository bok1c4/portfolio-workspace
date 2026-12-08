"""Unit tests of ``portfolio_platform.models`` (T-12) that need no fake: the
label rules, the token estimate, the checks made before anything is sent,
the configuration, the exception family, and the library's copy of the key
record. Each test names the requirement it proves; C-009 rules are named in
the docstrings.
"""

from __future__ import annotations

import dataclasses
import inspect
import json
import math
import re
from pathlib import Path

import pytest

from portfolio_platform import models
from portfolio_platform_fakes.count_store import store_dir

GOOD_ENV = {
    "PLATFORM_ENVIRONMENT": "development",
    "PLATFORM_GATEWAY_URL": "http://127.0.0.1:9/v1/fake-account/fake-gateway",
    "CLOUDFLARE_GATEWAY_TOKEN": "fake-gateway-token-dev-0001",
    "PLATFORM_COUNT_STORE_URL": "http://127.0.0.1:9",
    "COUNT_STORE_SECRET": "fake-count-store-secret",
}
HELLO = [{"role": "user", "content": "hello"}]
TOOL = {"type": "function", "function": {"name": "look_up", "parameters": {"type": "object"}}}


@pytest.fixture
def configured(monkeypatch):
    for name, value in GOOD_ENV.items():
        monkeypatch.setenv(name, value)


@pytest.fixture
def no_network(monkeypatch):
    """Fails the test if the library tries to send anything."""
    sent = []

    def refuse(*args, **kwargs):
        sent.append(args[:2])
        raise AssertionError("the library sent a request")

    monkeypatch.setattr(models, "_http", refuse)
    return sent


def _request(messages=HELLO, tools=None, response_format=None):
    return models._check_request(messages, tools, response_format, None)


def _with_estimate(target: int) -> list[dict]:
    """A one-message request whose token estimate is exactly ``target``."""
    for n in range(target * 4, 0, -1):
        msgs = [{"role": "user", "content": "x" * n}]
        if models._estimate_input_tokens(_request(msgs)) == target:
            return msgs
    raise AssertionError(f"no request found with estimate {target}")


# -- labels (R-016; C009-10)


def test_r016_a_short_request_with_no_tool_or_format_is_simple():
    assert models._label(_request())[0] == "simple"


def test_r016_any_tool_or_a_requested_format_makes_a_request_medium():
    assert models._label(_request(tools=[TOOL]))[0] == "medium"
    assert models._label(_request(response_format={"type": "json_object"}))[0] == "medium"
    assert models._label(_request(tools=[TOOL] * 3))[0] == "medium"


def test_r016_four_or_more_tools_make_a_request_hard():
    assert models._label(_request(tools=[TOOL] * 4))[0] == "hard"


@pytest.mark.parametrize(
    ("tokens", "label"),
    [(1_499, "simple"), (1_500, "medium"), (5_999, "medium"), (6_000, "hard")],
)
def test_r016_the_estimated_input_sets_the_label_at_its_thresholds(tokens, label):
    request = _request(_with_estimate(tokens))
    assert models._label(request) == (label, tokens)


def test_r016_tokens_are_estimated_as_characters_divided_by_four():
    request = _request([{"role": "user", "content": "é" * 41}], tools=[TOOL])
    chars = len(json.dumps(request.messages, ensure_ascii=False, separators=(",", ":")))
    chars += len(json.dumps(request.tools, ensure_ascii=False, separators=(",", ":")))
    assert models._estimate_input_tokens(request) == math.ceil(chars / 4)


def test_r016_the_same_request_gets_the_same_label_every_time():
    a = [{"role": "user", "content": "q" * 7_000, "name": "n"}]
    b = [{"name": "n", "content": "q" * 7_000, "role": "user"}]  # same request, keys reordered
    labels = {models._label(_request(m, tools=[TOOL])) for m in (a, a, b)}
    assert len(labels) == 1


def test_r016_labelling_calls_no_model_and_nothing_else(no_network):
    for tools in (None, [TOOL], [TOOL] * 5):
        assert models._label(_request(tools=tools))[0] in models.LABELS
    assert no_network == []


# -- checks before anything is sent (C009-2, C009-5, C009-9, C009-17)


@pytest.mark.parametrize("value", [None, "", "dev", "Development", "staging", "prod"])
def test_r039_a_missing_or_unknown_environment_is_invalid_and_nothing_is_sent(
    configured, no_network, monkeypatch, value
):
    if value is None:
        monkeypatch.delenv("PLATFORM_ENVIRONMENT")
    else:
        monkeypatch.setenv("PLATFORM_ENVIRONMENT", value)
    with pytest.raises(models.InvalidCall) as caught:
        models.generate(HELLO)
    assert caught.value.call_id is None
    assert no_network == []


@pytest.mark.parametrize("name", list(GOOD_ENV)[1:])
def test_r015_a_missing_variable_is_invalid_and_nothing_is_sent(
    configured, no_network, monkeypatch, name
):
    monkeypatch.delenv(name)
    with pytest.raises(models.InvalidCall) as caught:
        models.generate(HELLO)
    assert name in str(caught.value)
    assert no_network == []


@pytest.mark.parametrize("value", ["ftp://127.0.0.1/x", "127.0.0.1:9", "http://", "http://h/?a=b"])
def test_r015_an_address_that_is_not_http_is_invalid(configured, no_network, monkeypatch, value):
    monkeypatch.setenv("PLATFORM_GATEWAY_URL", value)
    with pytest.raises(models.InvalidCall):
        models.generate(HELLO)


def test_r015_production_needs_https_addresses(configured, monkeypatch):
    monkeypatch.setenv("PLATFORM_ENVIRONMENT", "production")
    with pytest.raises(models.InvalidCall, match="https"):
        models._read_config()
    monkeypatch.setenv("PLATFORM_GATEWAY_URL", "https://gateway.example.test/v1/a/g")
    monkeypatch.setenv("PLATFORM_COUNT_STORE_URL", "https://counts.example.test")
    assert models._read_config().environment == "production"


@pytest.mark.parametrize(
    ("args", "kwargs"),
    [
        (([],), {}),
        (("hello",), {}),
        (({"role": "user", "content": "hello"},), {}),
        (([{"role": "robot", "content": "hi"}],), {}),
        (([{"role": "user"}],), {}),
        (([{"role": "user", "content": 7}],), {}),
        (([{"role": "user", "content": [{"type": "audio"}]}],), {}),
        (([{"role": "user", "content": "hi", "extra": object()}],), {}),
        ((HELLO, "not tools"), {}),
        ((HELLO, [1, 2]), {}),
        ((HELLO, None, "json"), {}),
        ((HELLO,), {"max_output_tokens": 0}),
        ((HELLO,), {"max_output_tokens": True}),
        ((HELLO,), {"max_output_tokens": 1.5}),
        ((HELLO,), {"max_output_tokens": models.MAX_OUTPUT_TOKENS_CEILING + 1}),
    ],
)
def test_r015_a_malformed_request_is_invalid_and_nothing_is_sent(
    configured, no_network, args, kwargs
):
    with pytest.raises(models.InvalidCall) as caught:
        models.generate(*args, **kwargs)
    assert caught.value.call_id is None
    assert no_network == []


def test_r015_the_error_message_holds_no_request_text(configured, no_network):
    marker = "MARKER-PROMPT-4d1e"
    with pytest.raises(models.InvalidCall) as caught:
        models.generate([{"role": "robot", "content": marker}])
    assert marker not in str(caught.value)


def test_r023_max_output_tokens_defaults_to_1024_and_stops_at_the_ceiling():
    assert _request().max_output_tokens == 1_024
    top = models._check_request(HELLO, None, None, models.MAX_OUTPUT_TOKENS_CEILING)
    assert top.max_output_tokens == 4_096


@pytest.mark.parametrize("environment", ["development", "production"])
def test_r054_a_named_model_is_refused_when_the_allowed_list_holds_none(
    configured, no_network, monkeypatch, environment
):
    """C009-7: always refused in production; in development only a name on
    the allowed list, which the library holds empty until T-16 (the accepted
    cases are in test_models_embed_images.py)."""
    monkeypatch.setenv("PLATFORM_ENVIRONMENT", environment)
    if environment == "production":
        monkeypatch.setenv("PLATFORM_GATEWAY_URL", "https://gateway.example.test/v1/a/g")
        monkeypatch.setenv("PLATFORM_COUNT_STORE_URL", "https://counts.example.test")
    with pytest.raises(models.InvalidCall):
        models.generate(HELLO, model="workers-ai/@cf/example/named")
    assert no_network == []


@pytest.mark.parametrize("address", ["203.0.113.7", "2001:db8::1", "", 5])
def test_r022_a_visitors_address_passed_to_generate_is_refused(configured, no_network, address):
    """C009-9, C009-21: a visitor's calls are made in a question. The full
    set of cases, in both environments, is in test_models_visitors.py."""
    with pytest.raises(models.InvalidCall):
        models.generate(HELLO, visitor_address=address)
    assert no_network == []


def test_r015_a_production_call_with_no_visitor_is_invalid_and_nothing_is_sent(
    configured, no_network, monkeypatch
):
    """C009-9 and C009-21: in production, generate() with neither a visitor's
    question nor NOT_A_VISITOR is InvalidCall."""
    monkeypatch.setenv("PLATFORM_ENVIRONMENT", "production")
    monkeypatch.setenv("PLATFORM_GATEWAY_URL", "https://gateway.example.test/v1/a/g")
    monkeypatch.setenv("PLATFORM_COUNT_STORE_URL", "https://counts.example.test")
    with pytest.raises(models.InvalidCall):
        models.generate(HELLO)
    assert no_network == []


# -- the configuration (R-015, second criterion; C009-2)


class _RecordingEnviron(dict):
    def __init__(self, values):
        super().__init__(values)
        self.read: list[str] = []

    def get(self, key, default=None):
        self.read.append(key)
        return super().get(key, default)

    def __getitem__(self, key):
        self.read.append(key)
        return super().__getitem__(key)


def test_r015_the_configuration_holds_its_gateway_and_no_provider_address(monkeypatch):
    fields = [f.name for f in dataclasses.fields(models._Config)]
    assert fields == ["environment", "gateway_url", "gateway_token", "store_url", "store_secret"]
    source = inspect.getsource(models)
    for provider_address in ("openrouter.ai", "/ai/run", "/ai/v1", "/accounts/"):
        assert provider_address not in source
    # The library reads exactly the five variables of C009-2, and only
    # through _read_config.
    environ = _RecordingEnviron({**GOOD_ENV, "OPENROUTER_API_KEY": "sk-or-fake-not-a-key"})
    monkeypatch.setattr(models.os, "environ", environ)
    config = models._read_config()
    assert sorted(set(environ.read)) == sorted(GOOD_ENV)
    assert config.gateway_url == GOOD_ENV["PLATFORM_GATEWAY_URL"]
    assert source.count("os.environ") == 2


def test_r015_keys_are_kept_out_of_the_configurations_text(configured):
    shown = repr(models._read_config())
    assert GOOD_ENV["CLOUDFLARE_GATEWAY_TOKEN"] not in shown
    assert GOOD_ENV["COUNT_STORE_SECRET"] not in shown


# -- the outcomes (R-020; C009-14)


def test_r020_no_capacity_is_told_apart_from_a_fault_and_from_limit_reached():
    assert issubclass(models.NoCapacity, models.ModelAccessError)
    assert not issubclass(models.NoCapacity, models.ModelFault)
    assert not issubclass(models.NoCapacity, models.LimitReached)
    assert not issubclass(models.LimitReached, models.ModelFault)
    assert issubclass(models.InvalidCall, models.ModelFault)
    fault = models.ModelFault("x", status=410, call_id="c")
    limit = models.LimitReached("x", limit="daily", call_id="c")
    assert (fault.status, fault.call_id, limit.limit) == (410, "c", "daily")


def test_r021_the_answer_has_every_field_of_c009():
    assert [f.name for f in dataclasses.fields(models.Answer)] == [
        "text",
        "tool_calls",
        "finish_reason",
        "provider",
        "model",
        "label",
        "fell_back",
        "usage",
        "call_id",
        "gateway_log_id",
    ]
    assert [f.name for f in dataclasses.fields(models.Usage)] == [
        "input_tokens",
        "output_tokens",
        "allowance_amount",
        "allowance_measure",
    ]


def test_r021_the_public_names_are_those_of_c009():
    params = inspect.signature(models.generate).parameters
    assert list(params) == [
        "messages",
        "tools",
        "response_format",
        "visitor_address",
        "model",
        "max_output_tokens",
    ]
    assert params["max_output_tokens"].kind is inspect.Parameter.KEYWORD_ONLY


# -- who answered (R-021): the reading of the gateway's headers


@pytest.mark.parametrize(
    ("model", "header", "provider"),
    [
        # seen: a routed Workers AI answer, the model without a provider prefix
        ("@cf/ibm-granite/granite-4.0-h-micro", "workers-ai", "workers-ai"),
        ("particle-ai/particle-1", "openrouter", "openrouter"),
        (" @cf/example/simple", " Workers-AI ", "workers-ai"),
        # the provider prefix in the body's model name is the second source
        ("workers-ai/@cf/example/simple", None, "workers-ai"),
        ("openrouter/example/free", None, "openrouter"),
        ("openrouter/example/free", "", "openrouter"),
        # the header wins over the name; an unknown header falls to the name
        ("@cf/example/simple", "workers-ai", "workers-ai"),
        ("openrouter/example/free", "anthropic", "openrouter"),
        # neither says: not told
        ("@cf/example/simple", None, None),
        ("@cf/example/simple", "", None),
        ("particle-ai/particle-1", None, None),
        ("particle-ai/particle-1", "some-other-provider", None),
    ],
)
def test_r021_the_provider_is_read_from_the_header_then_the_model_name(model, header, provider):
    assert models._who_answered(model, header) == provider


def test_r021_cf_aig_step_and_the_bodys_provider_field_are_not_read():
    """`cf-aig-step` was 0 on every answer, so it says nothing, and the body's
    `provider` is OpenRouter's upstream (seen: "Particle AI"), not ours."""
    assert "step" not in inspect.signature(models._who_answered).parameters
    assert "cf-aig-step" not in inspect.getsource(models._call)
    assert models._who_answered("particle-ai/particle-1", "Particle AI") is None
    reply = models._read_reply(
        {
            "choices": [{"message": {"content": "x"}, "finish_reason": "stop"}],
            "model": "particle-ai/particle-1",
            "provider": "Particle AI",
            "usage": {"prompt_tokens": 1, "completion_tokens": 1},
        }
    )
    assert reply is not None and reply.model == "particle-ai/particle-1"


# -- error shapes (R-020)


@pytest.mark.parametrize(
    ("body", "codes"),
    [
        ({"errors": [{"code": 3036}]}, {"3036"}),
        ({"error": {"code": "2009"}}, {"2009"}),
        ({"error": [{"code": 7}, {"code": 8}]}, {"7", "8"}),
        # seen for a model that does not exist (HTTP 400)
        (
            {
                "name": "AiError",
                "internalCode": 5007,
                "httpCode": 400,
                "message": "m",
                "description": "d",
                "requestId": "r",
            },
            {"5007"},
        ),
        ({"internalCode": "3036"}, {"3036"}),
        ({"internalCode": True}, set()),
        ({"internalCode": None}, set()),
        ({"internalCode": [1]}, set()),
        ({"name": "AiError"}, set()),
        ("not a body", set()),
        (None, set()),
    ],
)
def test_r020_the_error_codes_are_read_from_every_shape_seen(body, codes):
    assert models._error_codes(body) == codes


# -- the key record (R-039; C009-4)


def _record_entries(text: str) -> list[dict[str, str]]:
    entries: list[dict[str, str]] = []
    for line in text.splitlines():
        found = re.match(r"^  (- |  )(\w+): (.*)$", line)
        if not found:
            continue
        if found.group(1) == "- ":
            entries.append({})
        entries[-1][found.group(2)] = found.group(3).strip().strip('"')
    return entries


def test_r039_the_token_identifiers_are_the_key_records():
    """The library holds the `provider_id` of the live gateway token entries,
    per environment; an entry with no `provider_id` (production: its id has
    not been read) is absent from the library."""
    record = Path(store_dir()).parent / "keys" / "record.yaml"
    live = {
        e["environment"]: e["provider_id"]
        for e in _record_entries(record.read_text())
        if e.get("name") == "CLOUDFLARE_GATEWAY_TOKEN"
        and "replaced" not in e
        and "provider_id" in e
    }
    assert live == models.GATEWAY_TOKEN_IDENTIFIERS
    assert live == {
        "development": "d64d636d84520dc1b6ce36d646114a22",
        "production": "da4f800d3d64081fdaf700495784cfd3",
    }
    assert all(re.fullmatch(r"[0-9a-f]{32}", v) for v in models.GATEWAY_TOKEN_IDENTIFIERS.values())


def test_r039_the_library_holds_no_name_in_place_of_an_id():
    """The record's `identifier` is the token's name; Cloudflare's check
    returns an id, so a name would match nothing (OQ-054 (b))."""
    record = Path(store_dir()).parent / "keys" / "record.yaml"
    names = {e["identifier"] for e in _record_entries(record.read_text()) if "identifier" in e}
    assert not set(models.GATEWAY_TOKEN_IDENTIFIERS.values()) & names


def test_r039_an_environment_with_no_known_id_fails_closed_before_anything_is_sent(
    configured, no_network, monkeypatch
):
    monkeypatch.setattr(models, "GATEWAY_TOKEN_IDENTIFIERS", {})
    config = models._read_config()
    with pytest.raises(models.ModelFault) as caught:
        models._check_gateway_key(config, "call-1")
    assert type(caught.value) is models.ModelFault
    assert GOOD_ENV["CLOUDFLARE_GATEWAY_TOKEN"] not in str(caught.value)
    assert caught.value.call_id == "call-1"


# -- embeddings read (R-024)


def _embedding_body(**changes):
    body = {
        "object": "list",
        "data": [{"object": "embedding", "index": 0, "embedding": [0.5, 0.25]}],
        "model": "@cf/baai/bge-m3",
        "usage": {"prompt_tokens": 0, "total_tokens": 0},
    }
    body.update(changes)
    return body


@pytest.mark.parametrize(
    ("changes", "tokens"),
    [
        ({}, 0),  # seen: the compat answer reports 0
        ({"usage": None}, 0),  # seen: the REST form
        ({"usage": {"prompt_tokens": None}}, 0),
        ({"usage": {}}, 0),
        ({"usage": {"prompt_tokens": 7}}, 7),
    ],
)
def test_r024_an_embedding_answer_that_reports_no_tokens_is_read(changes, tokens):
    read = models._read_embeddings(_embedding_body(**changes), 1)
    assert read == ([[0.5, 0.25]], "@cf/baai/bge-m3", tokens)


def test_r024_an_embedding_answer_with_no_usage_key_is_read():
    body = _embedding_body()
    del body["usage"]
    assert models._read_embeddings(body, 1) == ([[0.5, 0.25]], "@cf/baai/bge-m3", 0)


@pytest.mark.parametrize(
    "usage",
    [
        {"prompt_tokens": -1},
        {"prompt_tokens": True},
        {"prompt_tokens": "3"},
        {"prompt_tokens": 1.5},
        5,
        "x",
        [],
    ],
)
def test_r024_an_embedding_answer_with_unreadable_usage_is_still_refused(usage):
    assert models._read_embeddings(_embedding_body(usage=usage), 1) is None


