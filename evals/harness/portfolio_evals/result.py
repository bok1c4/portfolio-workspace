"""Writes the result of a run in the format of C-010 (R-027 to R-031, R-036,
R-037, R-042).

A result is built here from what the run measured and is checked against the
schema of C-010 before it is written. Everything the harness authors in it
is a fixed word or sentence of this file or a number; the only text copied
in is the eval set's and the feature's own (R-042). Who the run is, its
project, kind, commit and start time, is given by the workflow and is not
chosen here (R-049).
"""

from __future__ import annotations

import datetime
import json
import os
import tempfile
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from portfolio_evals import __version__, schema, verdict
from portfolio_evals.allowance import REQUEST, RUN_REQUESTS, RUN_UNITS, UNIT, Meter
from portfolio_evals.checks import fixed
from portfolio_evals.checks.judged import Judgement
from portfolio_evals.evalset import EvalSet
from portfolio_evals.runner import CaseResult

FORMAT_VERSION = 1
EVAL_SET_SCHEMA_VERSION = 1
FILE_NAME = "result.json"

NO_SAMPLING = (
    "The model library offers no sampling setting, so a second run on the same "
    "commit may score differently."
)
NOT_MEASURED_VARIANCE = "How much scores vary between two runs on the same commit."
# What a measurement of a judge does not show (C010-13; evals OQ-033).
NOT_MEASURED_OWN_MATERIAL = "Agreement on any project's own material beyond this label set."
NOT_MEASURED_DAILY_SHARE = (
    "Whether enough of the day's free allowance was left before the run started: "
    "the model library does not yet say how much is left."
)

# The reasons of C010-10 the harness itself gives, each with its sentence.
REASONS: Mapping[str, str] = {
    "invalid_eval_set": "The eval set broke its contract; nothing was run.",
    "wrong_environment": "The run was not started in development; nothing was run.",
    "judge_not_verified": (
        "A judged check had no judge verified against the owner's labels; nothing was run."
    ),
    "no_judge_of_other_family": "A case was answered by models of every family that has a judge.",
    "daily_allowance_too_low": "Too little of the day's free allowance was left to start.",
    "limit_reached": "The day's free allowance ran out during the run.",
    "no_capacity": "The model providers refused for lack of capacity.",
    "model_fault": "A model call failed.",
    "run_allowance_used": (
        "The run reached its own limit of Workers AI units or of fallback requests."
    ),
    "time_limit": "The run reached its time limit.",
    "usage_unknown": (
        "No Workers AI call reported the units it used, so the run's usage could not "
        "even be estimated."
    ),
    "judge_answer_unreadable": "A judge's answer was neither a pass nor a fail.",
    "unknown_model_family": (
        "A model answered whose family the harness does not know, so no judge could be chosen."
    ),
    "preparation_failed": (
        "The project's preparation before the cases failed or used more than it stated."
    ),
    "no_result": (
        "The job ended without leaving a result: it was cut off, failed before it could "
        "write one, or its command ended without writing one."
    ),
    "result_refused": (
        "The job's result file did not match the job that produced it and was not published."
    ),
    "harness_error": "The harness itself failed.",
}
# The limits of a measurement of a judge (R-046; C010-13).
MEASUREMENT_UNITS = 2000
MEASUREMENT_REQUESTS = 0


class ResultInvalid(Exception):
    """The result does not meet C-010 and was not written."""

    def __init__(self, faults: Sequence[str]) -> None:
        self.faults = list(faults)
        super().__init__("; ".join(self.faults))


@dataclass(frozen=True)
class Identity:
    """Who a run is, as the workflow gives it (R-049)."""

    project: str
    kind: str
    commit: str
    ran_at: datetime.datetime
    ci_run_url: str | None = None

    def __post_init__(self) -> None:
        if self.ran_at.utcoffset() != datetime.timedelta(0):
            raise ValueError("the start time of a run is given in UTC")


def run_id(identity: Identity) -> str:
    """C010-7: the start time and the start of the commit."""
    return f"{identity.ran_at:%Y%m%dT%H%M%SZ}-{identity.commit[:7]}"


def on_main_in_ci(workflow: Mapping[str, str], *, dry: bool) -> bool:
    """Whether this run writes a result file at all (R-037).

    `workflow` holds the variables GitHub sets for a workflow run. This
    function is handed them; reading them from the process is the command's,
    which declares every variable it reads (R-025).
    """
    return (
        not dry
        and workflow.get("GITHUB_ACTIONS") == "true"
        and workflow.get("GITHUB_REF") == "refs/heads/main"
    )


def _header(identity: Identity, verdict_word: str) -> dict[str, Any]:
    document: dict[str, Any] = {
        "format_version": FORMAT_VERSION,
        "document": "result",
        "id": run_id(identity),
        "project": identity.project,
        "kind": identity.kind,
        "commit": identity.commit,
        "ran_at": f"{identity.ran_at:%Y-%m-%dT%H:%M:%SZ}",
        "harness_version": __version__,
        "verdict": verdict_word,
    }
    if identity.ci_run_url is not None:
        document["ci_run_url"] = identity.ci_run_url
    return document


def _usage(meter: Meter, prepared: Meter | None) -> dict[str, Any]:
    usage: dict[str, Any] = {
        "workers_ai_units": meter.units,
        "openrouter_requests": int(meter.requests),
        "estimated": meter.estimated,
        "limit_workers_ai_units": meter.limit_units,
        "limit_openrouter_requests": meter.limit_requests,
    }
    if prepared is not None:
        usage["preparation_workers_ai_units"] = prepared.units
    return usage


def did_not_finish(
    identity: Identity,
    reason: str,
    *,
    meter: Meter,
    prepared: Meter | None = None,
    attempted: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """The result of a run that did not finish: a reason, what it used, and
    no score of any kind (R-030). A measurement of a judge also says what it
    attempted: the check, the judge, the instructions version and the label
    set digest (C010-10)."""
    if reason not in REASONS:
        raise ValueError("not a reason the harness gives")
    document = _header(identity, verdict.Verdict.DID_NOT_FINISH.value)
    document["reason"] = reason
    document["reason_detail"] = REASONS[reason]
    document["usage"] = _usage(meter, prepared)
    if reason == "usage_unknown":
        # The units given are the least the run used (C010-8).
        document["usage"]["lower_bound"] = True
    if attempted is not None:
        document["attempted"] = dict(attempted)
    return document


def measured(
    identity: Identity,
    *,
    eval_set: Mapping[str, Any],
    agreement: Mapping[str, Any],
    labelled_cases: Sequence[Mapping[str, Any]],
    passed: bool,
    meter: Meter,
) -> dict[str, Any]:
    """The result of a finished measurement of one judge on one judged
    check (C010-13): its label set, its one agreement and every labelled
    case. It passed exactly when the agreement meets R-032."""
    if identity.kind != "judge_agreement":
        raise ValueError("a measurement is a result of the kind judge_agreement")
    if meter.over or meter.unknown:
        raise ValueError("a measurement over its allowance or of unknown usage has no agreement")
    word = verdict.Verdict.PASSED if passed else verdict.Verdict.FAILED
    document = _header(identity, word.value)
    document["eval_set"] = dict(eval_set)
    document["usage"] = _usage(meter, None)
    document["agreements"] = [dict(agreement)]
    document["labelled_cases"] = [dict(case) for case in labelled_cases]
    document["sampling"] = {"settings": None, "note": NO_SAMPLING}
    document["not_measured"] = [NOT_MEASURED_OWN_MATERIAL, NOT_MEASURED_VARIANCE]
    return document


def _limits(identity: Identity) -> tuple[int, int]:
    if identity.kind == "judge_agreement":
        return MEASUREMENT_UNITS, MEASUREMENT_REQUESTS
    return RUN_UNITS, RUN_REQUESTS


def no_result(
    identity: Identity,
    *,
    units: float = 0.0,
    requests: int = 0,
    estimated: bool = False,
    preparation_units: float | None = None,
) -> dict[str, Any]:
    """The result published for a job that left none (R-027, R-030): what
    the harness last recorded of its usage, as a lower bound; zero when
    nothing was recorded."""
    limit_units, limit_requests = _limits(identity)
    document = _header(identity, verdict.Verdict.DID_NOT_FINISH.value)
    document["reason"] = "no_result"
    document["reason_detail"] = REASONS["no_result"]
    document["usage"] = {
        "workers_ai_units": units,
        "openrouter_requests": requests,
        "estimated": estimated,
        "limit_workers_ai_units": limit_units,
        "limit_openrouter_requests": limit_requests,
    }
    if preparation_units is not None:
        document["usage"]["preparation_workers_ai_units"] = preparation_units
    document["usage"]["lower_bound"] = True
    return document


def refused(identity: Identity) -> dict[str, Any]:
    """The result published in place of a file that did not match its job
    (R-049): zero usage, marked as a lower bound, since the refused file's
    numbers are not trusted either."""
    meter = Meter(*_limits(identity))
    document = did_not_finish(identity, "result_refused", meter=meter)
    document["usage"]["lower_bound"] = True
    return document


def _case_calls(calls: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    # A case's units are those its calls reported. A call that reported none
    # is counted high in the run's total only, which `estimated` says.
    return {
        "text_calls": sum(1 for c in calls if c["kind"] == "text"),
        "embedding_calls": sum(1 for c in calls if c["kind"] == "embedding"),
        "workers_ai_units": sum(
            c["allowance_amount"] or 0 for c in calls if c["allowance_measure"] == UNIT
        ),
        "openrouter_requests": sum(1 for c in calls if c["allowance_measure"] == REQUEST),
    }


def _answered_by(
    calls: Sequence[Mapping[str, Any]], families: Mapping[str, str]
) -> list[dict[str, Any]]:
    # Embedding calls do not answer a question (design, "Families").
    models: list[dict[str, Any]] = []
    for call in calls:
        if call["kind"] != "text":
            continue
        model: dict[str, Any] = {"provider": call["provider"], "model": call["model"]}
        # R-047: the list is keyed by provider and model.
        family = families.get(f"{call['provider']}/{call['model']}")
        if family is not None:
            model["family"] = family
        model["fell_back"] = call["fell_back"]
        if model not in models:
            models.append(model)
    return models


def _case(outcome: CaseResult, families: Mapping[str, str]) -> dict[str, Any]:
    case = outcome.case
    shown: dict[str, Any] = {
        "id": case.id,
        "requirements": list(case.requirements),
        "material": case.material,
        "must_pass": case.must_pass,
        "entry_point": case.entry_point,
        "input": json.loads(json.dumps(case.input)),
        "expected": json.loads(json.dumps(case.expected)),
    }
    if outcome.output is not None:
        shown["output"] = {k: v for k, v in outcome.output.items() if k != "calls"}
    if outcome.error is not None:
        shown["error"] = outcome.error
    shown["passed"] = outcome.passed
    judgements = {j.check: j for j in outcome.judgements}
    checks = []
    for name in case.checks:
        if name in fixed.FIXED_CHECKS:
            # A fixed check of a case whose feature raised was never scored: it failed.
            checks.append(
                {"name": name, "kind": "fixed", "passed": outcome.check_scores.get(name, False)}
            )
        elif name in judgements:
            # R-028, C010-11: the judge's score, who gave it, and its sentence.
            judgement = judgements[name]
            checks.append({"name": name, "kind": "judged", "passed": judgement.passed,
                           "judged_by": _judge(judgement, families),
                           "reason": judgement.reason})
        else:
            checks.append({"name": name, "kind": "judged", "passed": False, "not_judged": True})
    shown["checks"] = checks
    shown["answered_by"] = _answered_by(outcome.calls, families)
    shown["calls"] = _case_calls(outcome.calls)
    judge_calls = [j.call for j in outcome.judgements]
    shown["judge_calls"] = {
        "calls": len(judge_calls),
        "workers_ai_units": _case_calls(judge_calls)["workers_ai_units"],
    }
    return shown


def _judge(judgement: Judgement, families: Mapping[str, str]) -> dict[str, Any]:
    judge = dict(judgement.judged_by)
    family = families.get(f"{judge['provider']}/{judge['model']}")
    if family is not None:
        judge["family"] = family
    return judge


def _check_totals(cases: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    totals: dict[str, dict[str, Any]] = {}
    for case in cases:
        for check in case["checks"]:
            total = totals.setdefault(
                check["name"],
                {"name": check["name"], "kind": check["kind"], "cases": 0, "passed": 0},
            )
            total["cases"] += 1
            total["passed"] += 1 if check["passed"] else 0
            if check["kind"] == "judged":
                total["not_judged"] = total.get("not_judged", 0) + (
                    1 if check.get("not_judged") else 0
                )
    return list(totals.values())


def finished(
    identity: Identity,
    eval_set: EvalSet,
    results: Sequence[CaseResult],
    *,
    requirements_without_case: Sequence[str],
    meter: Meter,
    prepared: Meter | None,
    families: Mapping[str, str],
    judges: Sequence[Mapping[str, Any]] = (),
) -> dict[str, Any]:
    """The result of a run whose every case has its score.

    `judges` holds the agreement of each judged check and judge the run
    used, with the measurement's run id (C010-12).

    Refuses, with `ValueError`, a run that may get no verdict: one over its
    allowance or whose usage is unknown (R-020), and one with a case still
    waiting for a judge. Those end as did not finish, or are not done.
    """
    if meter.over or meter.unknown:
        raise ValueError("a run over its allowance or of unknown usage gets no verdict")
    if any(outcome.passed is None for outcome in results):
        raise ValueError("a case is still waiting for a judge")
    if len(results) != len(eval_set.cases):
        raise ValueError("not every case of the eval set was run")
    scores = [
        verdict.CaseScore(o.case.id, o.case.requirements, bool(o.passed), o.case.must_pass)
        for o in results
    ]
    requirements = verdict.score_requirements(scores, eval_set.thresholds)
    cases = [_case(outcome, families) for outcome in results]
    document = _header(identity, verdict.finished_run_verdict(requirements).value)
    document["eval_set"] = {
        "schema_version": EVAL_SET_SCHEMA_VERSION,
        "digest": eval_set.digest,
        "cases": len(eval_set.cases),
    }
    document["usage"] = _usage(meter, prepared)
    document["requirements"] = [
        {
            "id": r.id,
            "cases": r.cases,
            "passed": r.passed,
            "min_passed": r.min_passed,
            "must_pass_failed": r.must_pass_failed,
            "met": r.met,
        }
        for r in requirements
    ]
    document["requirements_without_case"] = list(requirements_without_case)
    document["checks"] = _check_totals(cases)
    document["cases"] = cases
    document["judges"] = [dict(agreement) for agreement in judges]
    document["sampling"] = {"settings": None, "note": NO_SAMPLING}
    document["not_measured"] = [NOT_MEASURED_VARIANCE, NOT_MEASURED_DAILY_SHARE]
    return document


def write(document: Mapping[str, Any], folder: Path) -> Path:
    """Write the result into `folder` as its one result file.

    A document the schema of C-010 refuses is not written (R-036), a
    result already there is never written over, and the file is there
    whole or not at all.
    """
    faults = schema.faults(document)
    if faults:
        raise ResultInvalid(faults)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / FILE_NAME
    # Written under another name first and given its name only when whole,
    # so a process ended in the middle leaves no partial result. The link
    # fails when a result is already there: it is never written over.
    handle, name = tempfile.mkstemp(dir=folder, prefix=".result-", suffix=".tmp")
    partial = Path(name)
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as file:
            # allow_nan=False: a number that is not finite is not JSON.
            json.dump(document, file, ensure_ascii=False, indent=2, allow_nan=False)
            file.write("\n")
            file.flush()
            os.fsync(file.fileno())
        os.link(partial, path)
    finally:
        partial.unlink(missing_ok=True)
    return path
