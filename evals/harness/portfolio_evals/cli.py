"""The command and its options (R-001, R-024, R-025; design, component `cli`).

Every option is declared in the one table `OPTIONS`, and every environment
variable the harness itself reads in `VARIABLES_READ`, so that tests can
walk them: no option and no variable may relax a run (R-025) or repeat a
case (R-008).
"""

from __future__ import annotations

import argparse
import contextlib
import datetime
import os
import re
import sys
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from portfolio_evals.status import ExitStatus


@dataclass(frozen=True)
class Option:
    command: str
    flag: str
    help: str
    # False for a switch; True for an option that takes a value and is required.
    value: bool = False


OPTIONS: tuple[Option, ...] = (
    Option(
        "run",
        "--dry",
        "run against platform's fakes, with no key; measures no quality, writes no result",
    ),
    Option(
        "publish",
        "--command-failed",
        "the job's command ended non-zero or was cut off; with no result file, "
        "a no_result result is published and the status is 0 (R-027)",
    ),
    Option("publish", "--results", "the checkout of the results place", value=True),
    Option("publish", "--project", "the project, as the workflow gives it (R-049)", value=True),
    Option("publish", "--kind", "eval or judge_agreement, as the workflow gives it", value=True),
    Option("publish", "--commit", "the commit that was run, 40 hexadecimal characters",
           value=True),
    Option("publish", "--ran-at", "the start of the job attempt, as 2026-12-10T10:15:00Z",
           value=True),
    Option("measure", "--judge",
           "the one judge to measure, as <provider>/<model> on the list of judges (R-046)",
           value=True),
)

# Environment variables the harness itself reads; `_workflow_variables` is
# the one place that reads them. None is a key.
# - GITHUB_ACTIONS and GITHUB_REF, set by GitHub, say whether this is a run
#   on `main` in CI. They can only refuse: a dry run there (R-025), and a
#   publish anywhere else (R-037).
# - On `main` in CI, the others say who the run is and where its one result
#   file goes (R-027, R-049): the commit and the run's address from GitHub,
#   and the four EVALS_ values the gate's eval job sets in a step with no
#   secret (OQ-066). A value missing or malformed there ends the command with
#   status 4 before anything runs; none of them can make a run pass.
# - PLATFORM_ENVIRONMENT says whether a real run may start (R-026). It is
#   the one variable of C009-2 a consumer may read (C-009 version 0.5,
#   platform OQ-073), and only to refuse work in the wrong environment.
VARIABLES_READ: tuple[str, ...] = (
    "GITHUB_ACTIONS",
    "GITHUB_REF",
    "GITHUB_SHA",
    "GITHUB_SERVER_URL",
    "GITHUB_REPOSITORY",
    "GITHUB_RUN_ID",
    "EVALS_PROJECT",
    "EVALS_KIND",
    "EVALS_RAN_AT",
    "EVALS_RESULT_DIR",
    "EVALS_RESULTS_ROOT",
    "PLATFORM_ENVIRONMENT",
)
# The two values C009-2 knows; anything else is neither.
_ENVIRONMENTS = ("development", "production")


def _workflow_variables() -> dict[str, str]:
    return {name: os.environ[name] for name in VARIABLES_READ if name in os.environ}


# The variable a dry run sets for the project's code, and a real run removes
# (amendment S-22; C005-16). The harness never acts on its value.
DRY_RUN_VARIABLE = "EVALS_DRY_RUN"


@contextlib.contextmanager
def _dry_run_variable() -> Iterator[None]:
    """`EVALS_DRY_RUN` is `1` inside; afterwards it is as it was, however
    the dry run ends."""
    before = os.environ.get(DRY_RUN_VARIABLE)
    os.environ[DRY_RUN_VARIABLE] = "1"
    try:
        yield
    finally:
        if before is None:
            os.environ.pop(DRY_RUN_VARIABLE, None)
        else:
            os.environ[DRY_RUN_VARIABLE] = before


def _no_dry_run_variable() -> None:
    """A real run never shows the project's code `EVALS_DRY_RUN`."""
    os.environ.pop(DRY_RUN_VARIABLE, None)


class _UsageError(Exception):
    """The command line was not understood."""


class _Parser(argparse.ArgumentParser):
    # argparse ends the process with status 2 on a usage error, which in
    # C005-11 means "did not finish". A command line that was not understood
    # is the harness not having been started properly: status 4.
    def error(self, message: str) -> None:  # type: ignore[override]
        raise _UsageError(message)


def build_parser() -> argparse.ArgumentParser:
    parser = _Parser(
        prog="python -m portfolio_evals",
        description="Run a project's eval set and end with the verdict as the exit status.",
    )
    commands = parser.add_subparsers(dest="command", parser_class=_Parser)
    run = commands.add_parser("run", help="run one project's eval set (R-001)")
    run.add_argument("eval_set", type=Path, help="the project's eval set file (C-005)")
    publish = commands.add_parser(
        "publish", help="add a job's result to the results place and commit it (R-033)"
    )
    publish.add_argument("result_file", type=Path, help="the result file the eval job left")
    measure = commands.add_parser(
        "measure", help="measure one judge on one judged check against the owner's labels (R-015)"
    )
    measure.add_argument("label_set", type=Path, help="the label set file of the check")
    for option in OPTIONS:
        sub = {"run": run, "publish": publish, "measure": measure}[option.command]
        if option.command == "measure":
            # Collected, so that a second judge is refused, not silently kept (R-046).
            sub.add_argument(option.flag, required=True, action="append", help=option.help)
        elif option.value:
            sub.add_argument(option.flag, required=True, help=option.help)
        else:
            sub.add_argument(option.flag, action="store_true", help=option.help)
    return parser


def subparsers_of(parser: argparse.ArgumentParser) -> dict[str, argparse.ArgumentParser]:
    """The sub-commands of `parser`, by name."""
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            return dict(action.choices)
    return {}


class _DryOnMain(Exception):
    """`--dry` was given to a run on `main` in CI."""


class _WorkflowValueWrong(Exception):
    """On `main` in CI, a value the workflow must give is missing or malformed.
    The message names the variable, never its value."""


_COMMIT = re.compile(r"^[0-9a-f]{40}$")
_PROJECT = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")
_RAN_AT = "%Y-%m-%dT%H:%M:%SZ"


def _environment() -> str | None:
    """The environment this run was started in (R-026): `development`,
    `production`, or None for a missing, empty or other value, taken only
    in its exact form as C009-2 asks. A real run starts only in
    `development`; anything else ends it as `wrong_environment` before any
    call."""
    value = _workflow_variables().get("PLATFORM_ENVIRONMENT")
    return value if value in _ENVIRONMENTS else None


def _run_on_main(
    workflow: Mapping[str, str], *, kind: str = "eval", only_project: str | None = None
) -> tuple[Any, Path]:
    """Who a run on `main` in CI is and where its result goes, as the
    workflow gives them (R-049). `run` makes runs of the kind `eval`;
    `measure` makes measurements, of the kind `judge_agreement`, of the
    project `evals` only."""
    from portfolio_evals import result

    def value(name: str, valid: Callable[[str], bool]) -> str:
        given = workflow.get(name, "")
        if not given or not valid(given):
            raise _WorkflowValueWrong(name)
        return given

    commit = value("GITHUB_SHA", lambda v: bool(_COMMIT.match(v)))
    project = value("EVALS_PROJECT",
                    lambda v: bool(_PROJECT.match(v)) and only_project in (None, v))
    # `run` runs an eval set; a measurement of a judge is `measure`'s.
    kind = value("EVALS_KIND", lambda v: v == kind)
    ran_at_text = value("EVALS_RAN_AT", _is_ran_at)
    folder = Path(value("EVALS_RESULT_DIR", lambda v: True))
    ran_at = datetime.datetime.strptime(ran_at_text, _RAN_AT).replace(tzinfo=datetime.UTC)
    server = workflow.get("GITHUB_SERVER_URL", "")
    repository = workflow.get("GITHUB_REPOSITORY", "")
    run_number = workflow.get("GITHUB_RUN_ID", "")
    address = None
    if server.startswith("https://") and repository and run_number.isdigit():
        address = f"{server}/{repository}/actions/runs/{run_number}"
    identity = result.Identity(
        project=project, kind=kind, commit=commit, ran_at=ran_at, ci_run_url=address
    )
    return identity, folder


def _results_root(workflow: Mapping[str, str]) -> Path | None:
    """The checkout of the published results the gate's eval job names, where
    the judges' measurements are read (R-014; P-010 (2), agreed with
    platform). Unset or empty, there is none, and no judge is verified."""
    given = workflow.get("EVALS_RESULTS_ROOT", "")
    return Path(given) if given else None


def _is_ran_at(text: str) -> bool:
    try:
        datetime.datetime.strptime(text, _RAN_AT)
    except ValueError:
        return False
    return True


def run_eval_set(*, eval_set: Path, dry: bool) -> ExitStatus:
    """Run one eval set and return its verdict, with `EVALS_DRY_RUN` set
    for a dry run and removed for a real run before any of the project's
    code is imported or called (S-22; C005-16)."""
    if not dry:
        _no_dry_run_variable()
        return _run_eval_set(eval_set=eval_set, dry=False)
    with _dry_run_variable():
        return _run_eval_set(eval_set=eval_set, dry=True)


def _run_eval_set(*, eval_set: Path, dry: bool) -> ExitStatus:
    """Run one eval set and return its verdict.

    The eval set is read, held to C-005 and to the project's spec, and its
    entry points are found; a fault in any of these is a refusal (R-003).
    With `dry`, the cases are then given to their entry points on platform's
    fakes (R-009). Otherwise the run is made to its verdict (`realrun`). On
    `main` in CI, who the run is and where its one result goes come from the
    workflow, and every end leaves that result, a refused eval set included
    (R-027, R-049).
    """
    # Imported here: reading an eval set needs the built environment, and the
    # command's own handling of a misused command line must not.
    from portfolio_evals import ending, evalset_file, runner
    from portfolio_evals.evalset import EvalSetRefused
    from portfolio_evals.result import on_main_in_ci

    # R-023: the 25 minutes count from when the command started.
    deadline = ending.Deadline()
    workflow = _workflow_variables()
    on_main = on_main_in_ci(workflow, dry=False)
    if dry and on_main:
        # A dry run measures nothing, so on `main` it must never stand in
        # for the run that gates a deploy (R-025).
        raise _DryOnMain
    identity, folder = _run_on_main(workflow) if on_main else (None, None)

    try:
        loaded = evalset_file.load(eval_set)
        runner.load_entry_points(loaded.eval_set)
    except EvalSetRefused as refused:
        print("portfolio_evals: the eval set is refused; nothing was run", file=sys.stderr)
        for fault in refused.faults:
            print(f"  - {fault}", file=sys.stderr)
        if identity is not None and folder is not None:
            # R-027: a run on `main` leaves a result whatever its end.
            from portfolio_evals import allowance, result

            meter = allowance.Meter(allowance.RUN_UNITS, allowance.RUN_REQUESTS)
            result.write(result.did_not_finish(identity, "invalid_eval_set", meter=meter), folder)
        return ExitStatus.REFUSED
    if dry:
        from portfolio_evals import dryrun

        return dryrun.run(loaded, deadline)
    from portfolio_evals import realrun

    return realrun.run(
        loaded,
        deadline,
        environment=_environment(),
        identity=identity,
        folder=folder,
        # Only the gate's eval job on `main` names it (R-037).
        results_root=_results_root(workflow) if on_main else None,
    )


_COMMIT = re.compile(r"^[0-9a-f]{40}$")


def measure_judge(*, label_set: Path, judges_named: Sequence[str]) -> ExitStatus:
    """Measure one judge on one judged check against the owner's labels
    (R-015, R-046) and return how it ended.

    Exactly one judge is named, and it is on the harness's list of judges.
    On `main` in CI the workflow must say this is a measurement of the
    project `evals`, and every end leaves one result (R-027, R-049).
    """
    from portfolio_evals import ending, judges

    if len(judges_named) != 1:
        raise _UsageError("measure takes exactly one judge (R-046)")
    [judge] = judges_named
    if judge not in judges.load():
        raise _UsageError("--judge names no judge on the list of judges, config/judges.yaml")
    from portfolio_evals import labels, labels_file, measure
    from portfolio_evals.result import on_main_in_ci

    deadline = ending.Deadline()
    workflow = _workflow_variables()
    on_main = on_main_in_ci(workflow, dry=False)
    identity, folder = (
        _run_on_main(workflow, kind=judges.KIND, only_project=judges.PROJECT)
        if on_main else (None, None)
    )
    try:
        loaded = labels_file.load(label_set)
    except labels.LabelSetRefused as refused:
        print("portfolio_evals: the label set is refused; nothing was measured", file=sys.stderr)
        for fault in refused.faults:
            print(f"  - {fault}", file=sys.stderr)
        if identity is not None and folder is not None:
            # R-027: a measurement on `main` leaves a result whatever its end.
            from portfolio_evals import allowance, result

            meter = allowance.Meter(result.MEASUREMENT_UNITS, result.MEASUREMENT_REQUESTS)
            result.write(result.did_not_finish(identity, "invalid_eval_set", meter=meter),
                         folder)
        return ExitStatus.REFUSED
    return measure.run(loaded, judge, deadline, environment=_environment(),
                       identity=identity, folder=folder)


def publish_result(args: argparse.Namespace) -> ExitStatus:
    """Publish one job's result (R-033 to R-037, R-049)."""
    from portfolio_evals import publish, result

    if args.kind not in publish.KINDS:
        raise _UsageError("--kind is eval or judge_agreement")
    if not _COMMIT.match(args.commit):
        raise _UsageError("--commit is 40 hexadecimal characters")
    try:
        ran_at = datetime.datetime.strptime(args.ran_at, "%Y-%m-%dT%H:%M:%SZ").replace(
            tzinfo=datetime.UTC
        )
    except ValueError:
        raise _UsageError("--ran-at is a time in UTC, as 2026-12-10T10:15:00Z") from None
    if not result.on_main_in_ci(_workflow_variables(), dry=False):
        # R-037: only a run on `main` in CI is published.
        print(
            "portfolio_evals: publish does nothing outside a run on main in CI; "
            "the result was not published",
            file=sys.stderr,
        )
        return ExitStatus.HARNESS_FAILED
    identity = result.Identity(
        project=args.project, kind=args.kind, commit=args.commit, ran_at=ran_at
    )
    try:
        publish.check_checkout(args.results)
        done = publish.publish(
            args.result_file,
            root=args.results,
            identity=identity,
            command_failed=args.command_failed,
        )
        if done is None:
            # R-015, R-027: a measurement whose command ended with zero and
            # left no result had nothing to measure.
            print("The job left no result and did not fail: nothing to publish.")
            return ExitStatus.PASSED
        publish.commit(args.results, identity)
    except publish.PublishFailed as failed:
        # The message is the harness's own and repeats nothing a file held.
        print(f"portfolio_evals: {failed}", file=sys.stderr)
        return ExitStatus.HARNESS_FAILED
    name = f"{identity.project}/{publish.RUNS}/{done.path.name}"
    if done.refused:
        print(
            "portfolio_evals: the job's result file was refused: its "
            f"{', '.join(done.refused)} is not what the workflow gave or C-010 asks. "
            "A did-not-finish "
            f"result was committed in its place as {name}",
            file=sys.stderr,
        )
        return ExitStatus.DID_NOT_FINISH
    if done.no_result and not args.command_failed:
        # S-20: a run of an eval set always leaves a result, so this is a
        # failure although the command's status was zero.
        print(
            "portfolio_evals: the eval command ended with status zero and left no result. "
            f"A did-not-finish result with the reason no_result was committed as {name}",
            file=sys.stderr,
        )
        return ExitStatus.DID_NOT_FINISH
    if done.no_result:
        print(
            "The job left no result. A did-not-finish result with the reason no_result "
            f"was committed as {name}. Nothing was pushed."
        )
        return ExitStatus.PASSED
    print(f"Committed {name} and the project's list of results. Nothing was pushed.")
    return ExitStatus.PASSED


def main(argv: Sequence[str]) -> int:
    """Run the command; return its exit status (R-024)."""
    try:
        args = build_parser().parse_args(list(argv))
        if args.command is None:
            raise _UsageError("a command is needed: run <eval set file>")
        if args.command == "run":
            try:
                return run_eval_set(eval_set=args.eval_set, dry=args.dry).value
            except SystemExit:
                # The project's code runs in this process. If it ends the
                # process, the status it chose must never be read as a
                # verdict (R-024): `sys.exit(0)` is not a pass.
                print(
                    "portfolio_evals: the harness failed (SystemExit while running)",
                    file=sys.stderr,
                )
                return ExitStatus.HARNESS_FAILED.value
        if args.command == "publish":
            args.results = Path(args.results)
            return publish_result(args).value
        if args.command == "measure":
            return measure_judge(label_set=args.label_set, judges_named=args.judge).value
        raise _UsageError(f"unknown command {args.command}")
    except _UsageError as error:
        # The message is the parser's own, about the command line.
        print(f"portfolio_evals: {_usage_text(error)}", file=sys.stderr)
        return ExitStatus.HARNESS_FAILED.value
    except _DryOnMain:
        print(
            "portfolio_evals: --dry is refused on main in CI; a dry run measures nothing",
            file=sys.stderr,
        )
        return ExitStatus.HARNESS_FAILED.value
    except _WorkflowValueWrong as wrong:
        print(
            f"portfolio_evals: a run on main in CI needs {wrong} from the workflow, and it is "
            "missing or not in its form; nothing was run",
            file=sys.stderr,
        )
        return ExitStatus.HARNESS_FAILED.value
    except Exception as error:  # noqa: BLE001 - the last line of defence (R-024)
        # R-042: an error is reported by its kind, never by its text.
        print(f"portfolio_evals: the harness failed ({type(error).__name__})", file=sys.stderr)
        return ExitStatus.HARNESS_FAILED.value


def _usage_text(error: _UsageError) -> str:
    text = str(error)
    if "eval_set" in text:
        text = text.replace("eval_set", "eval set file")
    return text
