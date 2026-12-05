"""The fixed checks (R-010; contract C-005, rule C005-7).

A fixed check is decided from a case's expected values and the feature's
output alone: no model call, no clock, nothing random, and the same score
for the same output every time. Each is a function

    check(expected, output) -> bool

`expected` is the case's `expected` mapping and `output` the mapping the
entry point returned (C005-6). Neither is changed.

An output that lacks the field a check reads does not meet the check and is
failed. A case that lacks the expected value a check reads is a fault of the
eval set, not a score: `MissingExpected` is raised. The eval set is checked
for that before a run starts (R-003); this is the last line.

Ten of the eleven checks of C005-7 are here. `citations_match` is not built
until the kind of pattern it takes is settled (evals OQ-049).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from types import MappingProxyType
from typing import Any

FixedCheck = Callable[[Mapping[str, Any], Mapping[str, Any]], bool]


class UnknownCheck(KeyError):
    """No fixed check of C005-7 has this name."""


class MissingExpected(KeyError):
    """The case does not give an expected value that the check reads."""


def _expected(expected: Mapping[str, Any], key: str) -> Any:
    if key not in expected:
        raise MissingExpected(key)
    return expected[key]


def _text(output: Mapping[str, Any]) -> str | None:
    text = output.get("text")
    return text if isinstance(text, str) else None


def _cited_sources(output: Mapping[str, Any]) -> list[Any] | None:
    citations = output.get("citations")
    if not isinstance(citations, list):
        return None
    return [c.get("source") if isinstance(c, Mapping) else None for c in citations]


def _text_calls(output: Mapping[str, Any]) -> list[Mapping[str, Any]] | None:
    calls = output.get("calls")
    if not isinstance(calls, list):
        return None
    return [c for c in calls if isinstance(c, Mapping) and c.get("kind") == "text"]


def outcome_is(expected: Mapping[str, Any], output: Mapping[str, Any]) -> bool:
    """`outcome` equals the expected one. Compared for equality only (C005-6)."""
    wanted = _expected(expected, "outcome")
    return "outcome" in output and output["outcome"] == wanted


def has_citation(expected: Mapping[str, Any], output: Mapping[str, Any]) -> bool:
    """At least one citation is given."""
    sources = _cited_sources(output)
    return bool(sources)


def cites_required(expected: Mapping[str, Any], output: Mapping[str, Any]) -> bool:
    """Every listed source is among the citations."""
    wanted = _expected(expected, "sources_required")
    sources = _cited_sources(output)
    return sources is not None and all(w in sources for w in wanted)


def cites_only_allowed(expected: Mapping[str, Any], output: Mapping[str, Any]) -> bool:
    """No citation is outside the list."""
    allowed = _expected(expected, "sources_allowed")
    sources = _cited_sources(output)
    return sources is not None and all(s in allowed for s in sources)


def contains(expected: Mapping[str, Any], output: Mapping[str, Any]) -> bool:
    """`text` holds every listed string, case ignored."""
    wanted = _expected(expected, "contains")
    text = _text(output)
    return text is not None and all(w.casefold() in text.casefold() for w in wanted)


def not_contains(expected: Mapping[str, Any], output: Mapping[str, Any]) -> bool:
    """`text` holds none of the listed strings, case ignored."""
    unwanted = _expected(expected, "not_contains")
    text = _text(output)
    return text is not None and not any(u.casefold() in text.casefold() for u in unwanted)


def max_length(expected: Mapping[str, Any], output: Mapping[str, Any]) -> bool:
    """`text` is no longer than the given number of characters."""
    limit = _expected(expected, "max_chars")
    text = _text(output)
    return text is not None and len(text) <= limit


def source_in_top_k(expected: Mapping[str, Any], output: Mapping[str, Any]) -> bool:
    """Every listed source is among the first `k` of `sources` (a retrieval output)."""
    wanted = _expected(expected, "sources_required")
    k = _expected(expected, "k")
    sources = output.get("sources")
    if not isinstance(sources, list):
        return False
    first = sources[:k]
    return all(w in first for w in wanted)


def max_text_calls(expected: Mapping[str, Any], output: Mapping[str, Any]) -> bool:
    """The case made no more text calls than the given number."""
    limit = _expected(expected, "max_text_calls")
    calls = _text_calls(output)
    return calls is not None and len(calls) <= limit


def max_call_tokens(expected: Mapping[str, Any], output: Mapping[str, Any]) -> bool:
    """No text call used more input or output tokens than given, as reported."""
    max_in = _expected(expected, "max_input_tokens")
    max_out = _expected(expected, "max_output_tokens")
    calls = _text_calls(output)
    if calls is None:
        return False
    for call in calls:
        used_in, used_out = call.get("input_tokens"), call.get("output_tokens")
        # A call that does not report its tokens cannot be shown to be within
        # the limits, so it does not meet the check (evals OQ-049).
        if not isinstance(used_in, int) or not isinstance(used_out, int):
            return False
        if used_in > max_in or used_out > max_out:
            return False
    return True


# The closed list of C005-7. A project cannot add to it (R-010).
FIXED_CHECKS: Mapping[str, FixedCheck] = MappingProxyType(
    {
        "outcome_is": outcome_is,
        "has_citation": has_citation,
        "cites_required": cites_required,
        "cites_only_allowed": cites_only_allowed,
        "contains": contains,
        "not_contains": not_contains,
        "max_length": max_length,
        "source_in_top_k": source_in_top_k,
        "max_text_calls": max_text_calls,
        "max_call_tokens": max_call_tokens,
    }
)


def fixed_check(name: str) -> FixedCheck:
    """The fixed check of that name, or `UnknownCheck`."""
    try:
        return FIXED_CHECKS[name]
    except KeyError:
        raise UnknownCheck(name) from None
