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

A check applies to one kind of output or to both (`APPLIES_TO`). An eval
set whose case names a check that does not apply to the kind of its entry
point is refused before a run (C005-7).
"""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping, Sequence
from types import MappingProxyType
from typing import Any

FixedCheck = Callable[[Mapping[str, Any], Mapping[str, Any]], bool]


class UnknownCheck(KeyError):
    """No fixed check of C005-7 has this name."""


class MissingExpected(KeyError):
    """The case does not give an expected value that the check reads."""


class BadExpected(ValueError):
    """The case gives an expected value the check cannot use.

    Its message names the expected value, never the value itself.
    """


def _expected(expected: Mapping[str, Any], key: str) -> Any:
    if key not in expected:
        raise MissingExpected(key)
    return expected[key]


def _is_count(value: Any) -> bool:
    # In Python a boolean is an int; it is not a count.
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _expected_count(expected: Mapping[str, Any], key: str, at_least: int = 0) -> int:
    value = _expected(expected, key)
    if not _is_count(value) or value < at_least:
        raise BadExpected(f"{key} is not a whole number of at least {at_least}")
    return value


def _expected_strings(expected: Mapping[str, Any], key: str) -> list[str]:
    value = _expected(expected, key)
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise BadExpected(f"{key} is not a list of strings")
    return value


_CALL_KINDS = frozenset({"text", "embedding"})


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
    # C005-6: every call says whether it is a text or an embedding call. One
    # that does not cannot be left out of a count, so the output does not
    # meet a check that counts calls.
    if not all(isinstance(c, Mapping) and c.get("kind") in _CALL_KINDS for c in calls):
        return None
    return [c for c in calls if c["kind"] == "text"]


def outcome_is(expected: Mapping[str, Any], output: Mapping[str, Any]) -> bool:
    """`outcome` equals the expected one. Compared for equality only (C005-6)."""
    wanted = _expected(expected, "outcome")
    if not isinstance(wanted, str):
        raise BadExpected("outcome is not a string")
    return "outcome" in output and output["outcome"] == wanted


def has_citation(expected: Mapping[str, Any], output: Mapping[str, Any]) -> bool:
    """At least one citation is given."""
    sources = _cited_sources(output)
    return bool(sources)


def cites_required(expected: Mapping[str, Any], output: Mapping[str, Any]) -> bool:
    """Every listed source is among the citations."""
    wanted = _expected_strings(expected, "sources_required")
    sources = _cited_sources(output)
    return sources is not None and all(w in sources for w in wanted)


def cites_only_allowed(expected: Mapping[str, Any], output: Mapping[str, Any]) -> bool:
    """No citation is outside the list."""
    allowed = _expected_strings(expected, "sources_allowed")
    sources = _cited_sources(output)
    return sources is not None and all(s in allowed for s in sources)


def contains(expected: Mapping[str, Any], output: Mapping[str, Any]) -> bool:
    """`text` holds every listed string, case ignored."""
    wanted = _expected_strings(expected, "contains")
    text = _text(output)
    return text is not None and all(w.casefold() in text.casefold() for w in wanted)


def not_contains(expected: Mapping[str, Any], output: Mapping[str, Any]) -> bool:
    """`text` holds none of the listed strings, case ignored."""
    unwanted = _expected_strings(expected, "not_contains")
    text = _text(output)
    return text is not None and not any(u.casefold() in text.casefold() for u in unwanted)


def max_length(expected: Mapping[str, Any], output: Mapping[str, Any]) -> bool:
    """`text` is no longer than the given number of characters."""
    limit = _expected_count(expected, "max_chars")
    text = _text(output)
    return text is not None and len(text) <= limit


def source_in_top_k(expected: Mapping[str, Any], output: Mapping[str, Any]) -> bool:
    """Every listed source is among the first `k` of `sources` (a retrieval output)."""
    wanted = _expected_strings(expected, "sources_required")
    k = _expected_count(expected, "k", at_least=1)
    sources = output.get("sources")
    if not isinstance(sources, list):
        return False
    first = sources[:k]
    return all(w in first for w in wanted)


def max_text_calls(expected: Mapping[str, Any], output: Mapping[str, Any]) -> bool:
    """The case made no more text calls than the given number."""
    limit = _expected_count(expected, "max_text_calls")
    calls = _text_calls(output)
    return calls is not None and len(calls) <= limit


def max_call_tokens(expected: Mapping[str, Any], output: Mapping[str, Any]) -> bool:
    """No text call used more input or output tokens than given, as reported."""
    max_in = _expected_count(expected, "max_input_tokens")
    max_out = _expected_count(expected, "max_output_tokens")
    calls = _text_calls(output)
    if calls is None:
        return False
    for call in calls:
        used_in, used_out = call.get("input_tokens"), call.get("output_tokens")
        # A call that does not report its tokens cannot be shown to be within
        # the limits, so it does not meet the check (C005-7).
        if not _is_count(used_in) or not _is_count(used_out):
            return False
        if used_in > max_in or used_out > max_out:
            return False
    return True


def compile_source_patterns(patterns: Sequence[str]) -> list[re.Pattern[str]]:
    """The patterns of `citations_match` as expressions, or `BadExpected`.

    Each is a regular expression in Python's `re` syntax (C005-7). An eval
    set with one that is not a valid expression is refused before a run.
    """
    if not isinstance(patterns, list) or not all(isinstance(p, str) for p in patterns):
        raise BadExpected("source_patterns is not a list of strings")
    compiled = []
    for pattern in patterns:
        try:
            compiled.append(re.compile(pattern))
        except (re.error, TypeError):
            # The pattern itself is not repeated: only that one is not valid.
            raise BadExpected(
                "source_patterns holds a pattern that is not a valid expression"
            ) from None
    return compiled


def citations_match(expected: Mapping[str, Any], output: Mapping[str, Any]) -> bool:
    """Every citation's source matches, as a whole, at least one pattern.

    The source is read exactly as the entry point returned it: nothing is
    stripped or normalised, and case is respected (C005-7).
    """
    patterns = compile_source_patterns(_expected(expected, "source_patterns"))
    sources = _cited_sources(output)
    if sources is None:
        return False
    return all(
        isinstance(source, str) and any(p.fullmatch(source) for p in patterns)
        for source in sources
    )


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
        "citations_match": citations_match,
    }
)

_ANSWER = frozenset({"answer"})
_RETRIEVAL = frozenset({"retrieval"})
_BOTH = _ANSWER | _RETRIEVAL

# The kinds of output each check applies to (C005-7).
APPLIES_TO: Mapping[str, frozenset[str]] = MappingProxyType(
    {
        "outcome_is": _ANSWER,
        "has_citation": _ANSWER,
        "cites_required": _ANSWER,
        "cites_only_allowed": _ANSWER,
        "contains": _ANSWER,
        "not_contains": _ANSWER,
        "max_length": _ANSWER,
        "citations_match": _ANSWER,
        "source_in_top_k": _RETRIEVAL,
        "max_text_calls": _BOTH,
        "max_call_tokens": _BOTH,
    }
)


def fixed_check(name: str) -> FixedCheck:
    """The fixed check of that name, or `UnknownCheck`."""
    try:
        return FIXED_CHECKS[name]
    except KeyError:
        raise UnknownCheck(name) from None


# What each check reads from a case's `expected` (C005-7), and of which kind.
_EXPECTS: Mapping[str, tuple[tuple[str, str], ...]] = MappingProxyType(
    {
        "outcome_is": (("outcome", "string"),),
        "has_citation": (),
        "cites_required": (("sources_required", "strings"),),
        "cites_only_allowed": (("sources_allowed", "strings"),),
        "contains": (("contains", "strings"),),
        "not_contains": (("not_contains", "strings"),),
        "max_length": (("max_chars", "count"),),
        "citations_match": (("source_patterns", "patterns"),),
        "source_in_top_k": (("sources_required", "strings"), ("k", "count from 1")),
        "max_text_calls": (("max_text_calls", "count"),),
        "max_call_tokens": (("max_input_tokens", "count"), ("max_output_tokens", "count")),
    }
)


def expected_keys(name: str) -> tuple[str, ...]:
    """The keys of `expected` that the check of that name reads."""
    if name not in _EXPECTS:
        raise UnknownCheck(name)
    return tuple(key for key, _ in _EXPECTS[name])


def check_expected(name: str, expected: Mapping[str, Any]) -> None:
    """Raise `MissingExpected` or `BadExpected` unless the case gives the
    check of that name everything it reads, of the right kind. For the
    refusal of an eval set before a run (R-003)."""
    if name not in _EXPECTS:
        raise UnknownCheck(name)
    for key, kind in _EXPECTS[name]:
        if kind == "string":
            if not isinstance(_expected(expected, key), str):
                raise BadExpected(f"{key} is not a string")
        elif kind == "strings":
            _expected_strings(expected, key)
        elif kind == "count":
            _expected_count(expected, key)
        elif kind == "count from 1":
            _expected_count(expected, key, at_least=1)
        elif kind == "patterns":
            compile_source_patterns(_expected(expected, key))
