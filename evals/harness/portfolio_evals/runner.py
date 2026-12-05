"""Running the cases of an eval set (R-005 to R-008, R-010, R-012, R-022;
contract C-005, rules C005-5, C005-6 and C005-14).

Each case is run exactly once, in the order of the file. Its entry point is
called in this process with a copy of the case's input and nothing else of
the case. A feature that raises an ordinary error, or returns an output that
does not meet C005-6, fails that case and the run goes on. An error of the
kinds in `stop_on`, which are the client library's refusals and faults, is
not caught here: it reaches the caller, which ends the run.

The fixed checks of a case are scored here. Its judged checks are left for
the judge, unless a fixed check already failed (R-012).
"""

from __future__ import annotations

import copy
import importlib
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from portfolio_evals.checks import fixed
from portfolio_evals.evalset import JUDGED_CHECKS, Case, EvalSet, EvalSetRefused

MALFORMED = "output does not meet C-005"

_CALL_KINDS = frozenset({"text", "embedding"})
_CALL_KEYS = frozenset(
    {
        "kind",
        "provider",
        "model",
        "fell_back",
        "input_tokens",
        "output_tokens",
        "allowance_amount",
        "allowance_measure",
    }
)


@dataclass(frozen=True)
class CaseResult:
    case: Case
    # What the feature returned; None when it raised or the output was malformed.
    output: Mapping[str, Any] | None
    # The kind of error, never its text (R-042); None when there was none.
    error: str | None
    # The fixed checks that were scored.
    check_scores: Mapping[str, bool]
    # Judged checks still to be scored by a judge.
    judged_pending: tuple[str, ...]
    # Judged checks that will not be judged, because a fixed check failed.
    not_judged: tuple[str, ...]
    # The model calls the feature reported for this case.
    calls: tuple[Mapping[str, Any], ...]
    # True or False once known; None while a judged check is pending.
    passed: bool | None


def _is_count_or_none(value: Any) -> bool:
    return value is None or (isinstance(value, int) and not isinstance(value, bool) and value >= 0)


def _is_amount_or_none(value: Any) -> bool:
    if value is None:
        return True
    return isinstance(value, int | float) and not isinstance(value, bool) and value >= 0


def _call_meets_contract(call: Any) -> bool:
    return (
        isinstance(call, Mapping)
        and set(call) == _CALL_KEYS
        and isinstance(call["kind"], str)
        and call["kind"] in _CALL_KINDS
        and isinstance(call["provider"], str)
        and isinstance(call["model"], str)
        and isinstance(call["fell_back"], bool)
        and _is_count_or_none(call["input_tokens"])
        and _is_count_or_none(call["output_tokens"])
        and _is_amount_or_none(call["allowance_amount"])
        and isinstance(call["allowance_measure"], str)
    )


def output_meets_contract(output: Any, kind: str) -> bool:
    """Whether an entry point's output has the shape C005-6 gives its kind."""
    if not isinstance(output, Mapping):
        return False
    calls = output.get("calls")
    if not isinstance(calls, list) or not all(_call_meets_contract(c) for c in calls):
        return False
    if kind == "answer":
        if set(output) != {"outcome", "text", "citations", "calls"}:
            return False
        citations = output["citations"]
        return (
            isinstance(output["outcome"], str)
            and bool(output["outcome"])
            and isinstance(output["text"], str)
            and isinstance(citations, list)
            and all(
                isinstance(c, Mapping)
                and set(c) == {"source", "text"}
                and isinstance(c["source"], str)
                and isinstance(c["text"], str)
                for c in citations
            )
        )
    if kind == "retrieval":
        sources = output.get("sources")
        return (
            set(output) == {"sources", "calls"}
            and isinstance(sources, list)
            and all(isinstance(s, str) for s in sources)
        )
    return False


def load_entry_points(eval_set: EvalSet) -> dict[str, Callable[[Mapping[str, Any]], Any]]:
    """The eval set's entry points as callables, or `EvalSetRefused`.

    All of them are found before any case runs (R-003).
    """
    found, faults = {}, []
    for name, point in eval_set.entry_points.items():
        module_name, _, function_name = point.callable.partition(":")
        try:
            target = getattr(importlib.import_module(module_name), function_name)
        except Exception as error:  # noqa: BLE001 - importing runs the project's code
            faults.append(f"entry point {name}: cannot be found ({type(error).__name__})")
            continue
        if not callable(target):
            faults.append(f"entry point {name}: what it names cannot be called")
            continue
        found[name] = target
    if faults:
        raise EvalSetRefused(faults)
    return found


def _score(case: Case, output: Mapping[str, Any] | None, error: str | None) -> CaseResult:
    judged = tuple(c for c in case.checks if c in JUDGED_CHECKS)
    if output is None:
        return CaseResult(case, None, error, {}, (), judged, (), False)
    scores = {
        name: fixed.FIXED_CHECKS[name](case.expected, output)
        for name in case.checks
        if name in fixed.FIXED_CHECKS
    }
    calls = tuple(output["calls"])
    if not all(scores.values()):
        # R-012: the judge could not change the case's score.
        return CaseResult(case, output, None, scores, (), judged, calls, False)
    if judged:
        return CaseResult(case, output, None, scores, judged, (), calls, None)
    return CaseResult(case, output, None, scores, (), (), calls, True)


def run_cases(
    eval_set: EvalSet, *, stop_on: tuple[type[BaseException], ...] = ()
) -> list[CaseResult]:
    """Run every case once, in order, and score its fixed checks."""
    entry_points = load_entry_points(eval_set)
    results = []
    for case in eval_set.cases:
        entry_point = entry_points[case.entry_point]
        kind = eval_set.entry_points[case.entry_point].kind
        try:
            # R-006: only the input, and a copy, so the case cannot be changed.
            output = entry_point(copy.deepcopy(dict(case.input)))
        except stop_on:
            raise
        except Exception as error:  # noqa: BLE001 - R-007: any ordinary error fails the case
            results.append(_score(case, None, type(error).__name__))
            continue
        if not output_meets_contract(output, kind):
            results.append(_score(case, None, MALFORMED))
            continue
        results.append(_score(case, output, None))
    return results
