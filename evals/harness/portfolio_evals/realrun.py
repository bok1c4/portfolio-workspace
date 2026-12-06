"""A real run, from a loaded eval set to its verdict, its exit status and,
on `main` in CI, its one result file (design, "A run"; R-024, R-027).

The order is the design's. First the checks that spend nothing: the
environment (R-026), then verified judges (R-014). Then the preparation
(R-045), the cases, each once (R-008), and the end: the totals once more
(R-020), the requirements, the verdict, the result and the status.

Who the run is and where its file goes are handed in, never read here; the
command reads them from the workflow (R-049). A run that is not on `main`
in CI is given neither: it gets its verdict and writes no file (R-037). So
is the environment, which the command does not know yet (OQ-066 (a)): until
it does, every real run ends as `wrong_environment` before any call.

What is not built here yet: judged checks (T-15, T-16), so an eval set
that names one ends as "judge not verified", which is also true, since no
judge has been measured; and what is left of the day's allowance (R-021,
T-20).
"""

from __future__ import annotations

import os
import sys
from contextlib import nullcontext
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any, TextIO

from portfolio_evals import allowance, ending, result, runner, usagefile, verdict
from portfolio_evals import families as family_list
from portfolio_evals import telemetry as run_telemetry
from portfolio_evals.evalset import Loaded
from portfolio_evals.status import ExitStatus

DEVELOPMENT = "development"
NO_FILE = "No result file was written: this is not a run on main in CI."


def _scores(results: list[runner.CaseResult]) -> list[verdict.CaseScore]:
    return [
        verdict.CaseScore(o.case.id, o.case.requirements, bool(o.passed), o.case.must_pass)
        for o in results
    ]


def _say_failed_cases(results: list[runner.CaseResult], out: TextIO) -> None:
    for outcome in results:
        if outcome.passed:
            continue
        if outcome.error == runner.MALFORMED:
            why = f"the {outcome.error}"
        elif outcome.error is not None:
            # R-042: the kind of the error, never its text.
            why = f"it raised {outcome.error}"
        else:
            why = "failed " + ", ".join(verdict.failed_checks(outcome.check_scores))
        print(f"  - {outcome.case.id}: {why}", file=out)


def run(  # noqa: PLR0913 - what a run is handed, each named
    loaded: Loaded,
    deadline: ending.Deadline,
    *,
    environment: str | None,
    identity: result.Identity | None = None,
    folder: Path | None = None,
    families: Mapping[str, str] | None = None,
    refusals: ending.Refusals | None = None,
    telemetry: run_telemetry.Reporter | None = None,
    out: TextIO | None = None,
    leave: Callable[[int], None] = os._exit,
) -> ExitStatus:
    """Run a loaded eval set to its end and say how it ended.

    `identity` and `folder` are given together, for a run on `main` in CI,
    and then exactly one result file is written into `folder`, whatever the
    end (R-027). `environment` is the environment the run was started in.
    """
    if (identity is None) != (folder is None):
        raise ValueError("who the run is and where its result goes are given together")
    out = out or sys.stdout
    eval_set = loaded.eval_set
    prepared: list[allowance.Meter | None] = [None]

    def leave_usage() -> None:
        # R-020: on `main` the usage so far is kept in the output folder,
        # for the result of a job that is cut off (R-027, R-030).
        if folder is not None:
            usagefile.write(folder, meter, prepared[0])

    meter = allowance.Meter(allowance.RUN_UNITS, allowance.RUN_REQUESTS, changed=leave_usage)
    leave_usage()

    def leave_result(document: Callable[[], dict[str, Any]]) -> None:
        if identity is None or folder is None:
            print(NO_FILE, file=out)
            return
        result.write(document(), folder)

    def unfinished(reason: str) -> Callable[[], dict[str, Any]]:
        return lambda: result.did_not_finish(
            identity, reason, meter=meter, prepared=prepared[0]  # type: ignore[arg-type]
        )

    def at_the_deadline() -> None:
        print(f"The run did not finish: {result.REASONS['time_limit']}", file=out)
        leave_result(unfinished("time_limit"))

    # R-023: from here the process ends at the deadline even when the main
    # thread is stuck inside a call.
    watchdog = ending.Watchdog(deadline, at_the_deadline, leave=leave)
    watchdog.start()

    def end(reason: str, detail: str | None = None) -> ExitStatus:
        if not watchdog.finish():
            # The watchdog took over: its result is the run's one result.
            watchdog.wait_for_the_end()
            return ExitStatus.DID_NOT_FINISH
        print(f"The run did not finish: {result.REASONS[reason]}", file=out)
        if detail:
            print(f"  - {detail}", file=out)
        leave_result(unfinished(reason))
        return ExitStatus.DID_NOT_FINISH

    # Checks that spend nothing.
    if environment != DEVELOPMENT:
        return end("wrong_environment")
    if eval_set.judged_checks():
        return end("judge_not_verified")

    if refusals is None:
        refusals = ending.library_refusals()
    # R-038: the preparation and each case are a unit of work in telemetry.
    # A reporter that cannot be set up does nothing.
    reporter = run_telemetry.start(eval_set.project) if telemetry is None else telemetry
    try:
        with reporter.preparation() if eval_set.prepare is not None else nullcontext():
            prepared[0] = runner.prepare(eval_set)
        leave_usage()
        results = runner.run_cases(
            eval_set,
            stop_on=ending.stop_on(refusals),
            meter=meter,
            deadline=deadline,
            around=reporter.case,
        )
    except Exception as error:  # noqa: BLE001 - told apart just below
        reason = ending.reason_for(error, refusals)
        if reason is None:
            watchdog.finish()
            raise
        # The runner's own message names a kind only (R-042).
        failed_preparation = isinstance(error, runner.PreparationFailed)
        return end(reason, str(error) if failed_preparation else None)
    finally:
        reporter.close()

    # R-020: the totals once more, so a last case that crossed a limit, or
    # usage nobody reported, gets no verdict.
    if meter.unknown:
        return end("usage_unknown")
    if meter.over:
        return end("run_allowance_used")

    requirements = verdict.score_requirements(_scores(results), eval_set.thresholds)
    run_verdict = verdict.finished_run_verdict(requirements)
    if not watchdog.finish():
        watchdog.wait_for_the_end()
        return ExitStatus.DID_NOT_FINISH
    cases = len(results)
    passed = sum(1 for outcome in results if outcome.passed)
    print(f"The run {run_verdict.value}: {passed} of {cases} cases passed.", file=out)
    unmet = verdict.unmet(requirements)
    if unmet:
        print(f"Requirements not met: {', '.join(unmet)}", file=out)
    _say_failed_cases(results, out)
    leave_result(
        lambda: result.finished(
            identity,  # type: ignore[arg-type]
            eval_set,
            results,
            requirements_without_case=loaded.requirements_without_case,
            meter=meter,
            prepared=prepared[0],
            families=family_list.load() if families is None else families,
        )
    )
    return verdict.exit_status(run_verdict)
