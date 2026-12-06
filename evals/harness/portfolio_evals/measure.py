"""A measurement of one judge on one judged check against the owner's
labels (design task T-17; design, "Measuring a judge"; R-015, R-046;
C010-13).

Each labelled case is shown to the named judge exactly as a project's case
would show it, one call each, and the judge's score is compared with the
owner's. The measurement has its own limit of 2,000 Workers AI units and no
fallback request (R-046): no call starts once the units reach it, and one
that crosses it leaves no agreement. A measurement that did not finish
reports no agreement and says what it attempted (C010-10). It passes
exactly when its agreement meets R-032.

One check and one judge are given; measuring two in one run cannot be
asked (R-046). Which pair to measure when none is named, and the record of
an unfinished attempt, are the `evals` command's (T-26). A measurement on
`main` in CI writes its one result into the folder it is handed, whatever
its end (R-027); elsewhere it says its agreement and writes nothing
(R-037).
"""

from __future__ import annotations

import os
import sys
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any, TextIO

from portfolio_evals import allowance, ending, judges, result, usagefile
from portfolio_evals import families as family_list
from portfolio_evals.checks import judged
from portfolio_evals.labels import LabelSet
from portfolio_evals.status import ExitStatus

DEVELOPMENT = "development"
PROJECT = judges.PROJECT
NO_FILE = "No result file was written: this is not a measurement on main in CI."


def _judge_model(judge: str, families: Mapping[str, str]) -> dict[str, str]:
    provider, _, model = judge.partition("/")
    named = {"provider": provider, "model": model}
    family = families.get(judge)
    if family is not None:
        named["family"] = family
    return named


def run(  # noqa: PLR0913 - what a measurement is handed, each named
    label_set: LabelSet,
    judge: str,
    deadline: ending.Deadline,
    *,
    environment: str | None,
    identity: result.Identity | None = None,
    folder: Path | None = None,
    families: Mapping[str, str] | None = None,
    refusals: ending.Refusals | None = None,
    generate: Callable[..., Any] | None = None,
    out: TextIO | None = None,
    leave: Callable[[int], None] = os._exit,
) -> ExitStatus:
    """Measure `judge`, written `<provider>/<model>`, on the label set's
    check, and say how it ended.

    `identity` and `folder` are given together, for a measurement on `main`
    in CI; then the identity is of the project `evals` and the kind
    `judge_agreement`, and exactly one result file is written.
    """
    if (identity is None) != (folder is None):
        raise ValueError("who the run is and where its result goes are given together")
    if identity is not None and (identity.project != PROJECT
                                 or identity.kind != judges.KIND):
        raise ValueError("a measurement is a judge_agreement result of the project evals")
    out = out or sys.stdout
    listed = family_list.load() if families is None else families
    check = label_set.check
    version = judged.instructions(check).version
    named = _judge_model(judge, listed)
    attempted = {"check": check, "judge": named, "instructions_version": version,
                 "label_set_digest": label_set.digest}
    meter = allowance.Meter(result.MEASUREMENT_UNITS, result.MEASUREMENT_REQUESTS,
                            changed=lambda: leave_usage())

    def leave_usage() -> None:
        # R-020, R-027: the usage so far, for the result of a job cut off.
        if folder is not None:
            usagefile.write(folder, meter, None)

    leave_usage()

    def leave_result(document: Callable[[], dict[str, Any]]) -> None:
        if identity is None or folder is None:
            print(NO_FILE, file=out)
            return
        result.write(document(), folder)

    def unfinished(reason: str) -> Callable[[], dict[str, Any]]:
        return lambda: result.did_not_finish(
            identity, reason, meter=meter, attempted=attempted  # type: ignore[arg-type]
        )

    def at_the_deadline() -> None:
        print(f"The measurement did not finish: {result.REASONS['time_limit']}", file=out)
        leave_result(unfinished("time_limit"))

    watchdog = ending.Watchdog(deadline, at_the_deadline, leave=leave)
    watchdog.start()

    def end(reason: str) -> ExitStatus:
        if not watchdog.finish():
            watchdog.wait_for_the_end()
            return ExitStatus.DID_NOT_FINISH
        print(f"The measurement did not finish: {result.REASONS[reason]}", file=out)
        leave_result(unfinished(reason))
        return ExitStatus.DID_NOT_FINISH

    if environment != DEVELOPMENT:
        return end("wrong_environment")
    if refusals is None:
        refusals = ending.library_refusals()

    scored: list[dict[str, Any]] = []
    for labelled in label_set.cases:
        if deadline.passed:
            return end("time_limit")
        # R-046: no call once the units reach the limit, or once a request
        # the measurement may not make was made.
        if meter.units >= meter.limit_units or meter.over:
            return end("run_allowance_used")
        try:
            judgement = judged.judge_shown(check, labelled.shown, judge, generate=generate)
        except judged.JudgeAnswerUnreadable as unreadable:
            meter.add([unreadable.call])
            return end("judge_answer_unreadable")
        except Exception as error:  # noqa: BLE001 - told apart just below
            reason = ending.reason_for(error, refusals)
            if reason is None:
                watchdog.finish()
                raise
            return end(reason)
        meter.add([judgement.call])
        scored.append({
            "id": labelled.id,
            "material": labelled.material,
            "shown": dict(labelled.shown),
            "owner_label": "pass" if labelled.owner_passed else "fail",
            "judge_score": "pass" if judgement.passed else "fail",
            "reason": judgement.reason,
            "agreed": judgement.passed == labelled.owner_passed,
        })

    if meter.unknown:
        return end("usage_unknown")
    if meter.over:
        return end("run_allowance_used")
    if not watchdog.finish():
        watchdog.wait_for_the_end()
        return ExitStatus.DID_NOT_FINISH

    cases = len(scored)
    agreed = sum(1 for case in scored if case["agreed"])
    agreement = {
        "check": check,
        "judge": named,
        "cases": cases,
        "agreed": agreed,
        "share": round(agreed / cases, 4),
        "owner_fail_judge_pass": sum(
            1 for c in scored if c["owner_label"] == "fail" and c["judge_score"] == "pass"),
        "owner_pass_judge_fail": sum(
            1 for c in scored if c["owner_label"] == "pass" and c["judge_score"] == "fail"),
        "instructions_version": version,
        "label_set_digest": label_set.digest,
    }
    passed = cases >= judges.MIN_CASES and agreed * 10 >= cases * judges.MIN_SHARE_TENTHS
    word = "passed" if passed else "failed"
    print(f"The measurement {word}: the judge agreed with the owner on {agreed} of {cases} "
          f"labelled cases of {check}.", file=out)
    if identity is not None:
        agreement["measured_at"] = f"{identity.ran_at:%Y-%m-%dT%H:%M:%SZ}"
    leave_result(lambda: result.measured(
        identity,  # type: ignore[arg-type]
        eval_set={"schema_version": 1, "digest": label_set.digest, "cases": cases},
        agreement=agreement, labelled_cases=scored, passed=passed, meter=meter,
    ))
    return ExitStatus.PASSED if passed else ExitStatus.FAILED
