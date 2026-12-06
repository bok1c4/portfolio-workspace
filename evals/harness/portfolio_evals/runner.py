"""Running the cases of an eval set (R-005 to R-008, R-010 to R-012, R-020,
R-022, R-023, R-040, R-045;
contract C-005, rules C005-5, C005-6 and C005-14).

Each case is run exactly once, in the order of the file. Its entry point is
called in this process with a copy of the case's input and nothing else of
the case. A feature that raises an ordinary error, tries to end the process
(`sys.exit`), or returns an output that does not meet C005-6, fails that
case and the run goes on. An error of the
kinds in `stop_on`, which are the client library's refusals and faults, is
not caught here: it reaches the caller, which ends the run.

The fixed checks of a case are scored here. Its judged checks are given to
the judge the run hands in, one call for each, unless a fixed check already
failed (R-012). With no judge they are left waiting, and the case has no
score.
"""

from __future__ import annotations

import contextlib
import copy
import dataclasses
import importlib
import math
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from portfolio_evals.allowance import MEASURES, Meter
from portfolio_evals.checks import fixed
from portfolio_evals.checks.judged import JudgeAnswerUnreadable, Judgement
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
    # The judged checks the judge scored, in the order of the case's checks.
    judgements: tuple[Judgement, ...] = ()


def _is_count_or_none(value: Any) -> bool:
    return value is None or (isinstance(value, int) and not isinstance(value, bool) and value >= 0)


def _is_amount_or_none(value: Any) -> bool:
    if value is None:
        return True
    # Not infinite and not undefined: such a total would compare false with
    # every limit (R-020).
    return (
        isinstance(value, int | float)
        and not isinstance(value, bool)
        and math.isfinite(value)
        and value >= 0
    )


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
        and call["allowance_measure"] in MEASURES
    )


def _well_formed_calls(output: Any) -> tuple[Mapping[str, Any], ...]:
    """The calls of an output that does not meet C005-6, when its list of
    calls does; otherwise none."""
    if not isinstance(output, Mapping):
        return ()
    calls = output.get("calls")
    if not isinstance(calls, list) or not all(_call_meets_contract(c) for c in calls):
        return ()
    return tuple(calls)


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
        except (Exception, SystemExit) as error:  # noqa: BLE001 - importing runs the project's code
            faults.append(f"entry point {name}: cannot be found ({type(error).__name__})")
            continue
        if not callable(target):
            faults.append(f"entry point {name}: what it names cannot be called")
            continue
        found[name] = target
    if eval_set.prepare is not None:
        try:
            _find_prepare(eval_set)
        except _NotFound as error:
            faults.append(f"prepare: {error}")
    if faults:
        raise EvalSetRefused(faults)
    return found


class _NotFound(Exception):
    pass


def _find_prepare(eval_set: EvalSet) -> Callable[[], Any]:
    module_name, _, function_name = eval_set.prepare.callable.partition(":")
    try:
        target = getattr(importlib.import_module(module_name), function_name)
    except (Exception, SystemExit) as error:  # noqa: BLE001 - importing runs the project's code
        raise _NotFound(f"cannot be found ({type(error).__name__})") from None
    if not callable(target):
        raise _NotFound("what it names cannot be called")
    return target


class PreparationFailed(Exception):
    """The preparation did not do what R-045 asks; no case is run."""


class TimeLimit(Exception):
    """The deadline passed before the cases were done (R-023)."""

    def __init__(self) -> None:
        super().__init__("the run reached its time limit")


class AllowanceUsed(Exception):
    """A limit of the run was reached with cases left (R-020)."""

    def __init__(self, results: list[CaseResult]) -> None:
        self.results = results
        super().__init__("the run's allowance is used up")


def prepare(eval_set: EvalSet) -> Meter | None:
    """Run the eval set's preparation once and measure it (R-045).

    Returns what it used, or None when the eval set names none. Any error it
    raises, a return that is not its calls, or more use than `max_units`
    raises `PreparationFailed`, which names the kind of fault only (R-042).
    """
    if eval_set.prepare is None:
        return None
    try:
        target = _find_prepare(eval_set)
    except _NotFound as error:
        raise PreparationFailed(f"the preparation {error}") from None
    try:
        returned = target()
    except (Exception, SystemExit) as error:  # noqa: BLE001 - R-045: a refusal or any error
        raise PreparationFailed(f"the preparation raised {type(error).__name__}") from None
    if (
        not isinstance(returned, Mapping)
        or set(returned) != {"calls"}
        or not isinstance(returned["calls"], list)
        or not all(_call_meets_contract(c) for c in returned["calls"])
    ):
        raise PreparationFailed("what the preparation returned does not meet C-005")
    meter = Meter(eval_set.prepare.max_units)
    meter.add(returned["calls"])
    if meter.unknown:
        raise PreparationFailed("no call of the preparation reported what it used")
    if meter.over:
        raise PreparationFailed("the preparation used more than its max_units")
    return meter


def _score(
    case: Case,
    output: Mapping[str, Any] | None,
    error: str | None,
    counted: tuple[Mapping[str, Any], ...] = (),
) -> CaseResult:
    judged = tuple(c for c in case.checks if c in JUDGED_CHECKS)
    if output is None:
        return CaseResult(case, None, error, {}, (), judged, counted, False)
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


# What the run hands the runner to judge a case: the case, its output and
# the name of one judged check, to one judge call and its judgement.
Judge = Callable[[Case, Mapping[str, Any], str], Judgement]


def _judged(
    scored: CaseResult,
    judge: Judge,
    *,
    results: list[CaseResult],
    meter: Meter | None,
    deadline: Any,
) -> CaseResult:
    """The case with each of its waiting judged checks scored by one judge
    call (R-011). Before each call the clock and the totals are looked at
    (R-020, R-023). An unreadable answer is counted, then ends the run."""
    judgements = []
    for check in scored.judged_pending:
        if deadline is not None and deadline.passed:
            raise TimeLimit
        if meter is not None and meter.used_up:
            raise AllowanceUsed(results)
        try:
            judgement = judge(scored.case, scored.output, check)  # type: ignore[arg-type]
        except JudgeAnswerUnreadable as unreadable:
            if meter is not None:
                meter.add([unreadable.call])
            raise
        if meter is not None:
            meter.add([judgement.call])
        judgements.append(judgement)
    return dataclasses.replace(
        scored,
        judged_pending=(),
        judgements=tuple(judgements),
        passed=all(j.passed for j in judgements),
    )


def run_cases(
    eval_set: EvalSet,
    *,
    stop_on: tuple[type[BaseException], ...] = (),
    meter: Meter | None = None,
    deadline: Any = None,
    around: Callable[[Case], Any] | None = None,
    judge: Judge | None = None,
) -> list[CaseResult]:
    """Run every case once, in order, and score its fixed checks.

    With a `meter`, the calls of each case are added to it, and no case
    starts once a limit is reached: `AllowanceUsed` is raised instead, with
    the cases run so far (R-020).

    With a `deadline`, which is anything with a `passed`, no case starts
    once it has passed, and a run whose last case ends after it gets no
    result here either: `TimeLimit` is raised (R-023).

    With `around`, each case is given to its entry point inside the
    context manager `around(case)` returns: the case's unit of work in
    telemetry (R-038).

    With a `judge`, each judged check of a case whose fixed checks all
    passed is scored by one call to it (R-011, R-012). Its refusals reach
    the caller, as the feature's do (R-022).
    """
    entry_points = load_entry_points(eval_set)
    results: list[CaseResult] = []
    for case in eval_set.cases:
        if deadline is not None and deadline.passed:
            raise TimeLimit
        if meter is not None and meter.used_up:
            raise AllowanceUsed(results)
        entry_point = entry_points[case.entry_point]
        kind = eval_set.entry_points[case.entry_point].kind
        raised: BaseException | None = None
        with around(case) if around is not None else contextlib.nullcontext():
            try:
                # R-006: only the input, and a copy, so the case cannot be changed.
                output = entry_point(copy.deepcopy(dict(case.input)))
            except stop_on:
                raise
            except (Exception, SystemExit) as error:  # noqa: BLE001 - R-007: any error fails the case
                raised = error
        if raised is not None:
            if meter is not None:
                # S-19: the calls it made before failing are not known.
                meter.calls_may_be_missing()
            results.append(_score(case, None, type(raised).__name__))
            continue
        if not output_meets_contract(output, kind):
            # S-19: a wrong output's calls are counted when the list of
            # calls is itself well formed; either way some may be missing.
            counted = _well_formed_calls(output)
            if meter is not None:
                meter.add(counted)
                meter.calls_may_be_missing()
            results.append(_score(case, None, MALFORMED, counted))
            continue
        if meter is not None:
            meter.add(output["calls"])
        scored = _score(case, output, None)
        if judge is not None and scored.judged_pending:
            scored = _judged(scored, judge, results=results, meter=meter, deadline=deadline)
        results.append(scored)
    if deadline is not None and deadline.passed:
        raise TimeLimit
    return results
