"""The shared request and answer examples of platform/store/examples, run
against the Python fake of the count store Worker. The Worker runs the same
files (platform/store/worker/test/examples.test.ts), so the two cannot drift
apart (design, "Testing without Cloudflare"). The format is described at the
top of that file. Each case's id starts with the requirement it proves.
"""

from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime

import pytest
from count_store_client import BASE_LIMITS, call, set_limits

from portfolio_platform_fakes.count_store import CountStoreFake, store_dir

EXAMPLES = sorted(p for p in (store_dir() / "examples").glob("*.json") if p.name != "limits.json")


def _substitute(value, ids: dict, day: str):
    if isinstance(value, str):
        if value == "$uuid":
            return str(uuid.uuid4())
        if value.startswith("$uuid:"):
            return ids.setdefault(value, str(uuid.uuid4()))
        if value == "$day":
            return day
        return value
    if isinstance(value, list):
        return [_substitute(v, ids, day) for v in value]
    if isinstance(value, dict):
        if "$base_limits" in value:
            limits = dict(BASE_LIMITS)
            for k, v in value["$base_limits"].items():
                if v is None:
                    limits.pop(k, None)
                else:
                    limits[k] = v
            return {"limits": limits}
        return {k: _substitute(v, ids, day) for k, v in value.items()}
    return value


def _matches(actual, wanted, path: str) -> None:
    if isinstance(wanted, list):
        assert isinstance(actual, list), f"{path} is a list"
        assert len(actual) == len(wanted), f"{path} length: {actual!r}"
        for i, w in enumerate(wanted):
            _matches(actual[i], w, f"{path}[{i}]")
    elif isinstance(wanted, dict):
        assert isinstance(actual, dict), f"{path} is an object"
        for k, w in wanted.items():
            assert k in actual, f"{path}.{k} is present in {actual!r}"
            _matches(actual[k], w, f"{path}.{k}")
    elif isinstance(wanted, bool) or wanted is None:
        assert actual is wanted, f"{path}: {actual!r} is not {wanted!r}"
    else:
        assert not isinstance(actual, bool) and actual == wanted, (
            f"{path}: {actual!r} != {wanted!r}"
        )


def _case_id(path) -> str:
    example = json.loads(path.read_text())
    return f"{example['requirement']}-{path.stem}"


def test_r056_the_examples_folder_holds_examples():
    assert len(EXAMPLES) > 10


@pytest.mark.parametrize("path", EXAMPLES, ids=_case_id)
def test_shared_example(path):
    """Each case proves the requirement its id names (the example's `requirement`)."""
    example = json.loads(path.read_text())
    assert example["requirement"].startswith("R-")
    secret = "fake-count-store-secret"
    with CountStoreFake(example["env"], secret) as fake:
        set_limits(fake, example.get("limits"))
        ids: dict = {}
        day = datetime.now(UTC).date().isoformat()
        for i, step in enumerate(example["steps"]):
            for n in range(step.get("repeat", 1)):
                status, body = call(
                    fake,
                    step["call"],
                    _substitute(step.get("body"), ids, day),
                    query=_substitute(step.get("query"), ids, day),
                    auth=step.get("auth", "good"),
                )
                where = f"step {i + 1} ({step['call']}), send {n + 1}"
                assert status == step["expect"]["status"], f"{where}: {body}"
                if "body" in step["expect"]:
                    _matches(body, _substitute(step["expect"]["body"], ids, day), where)
