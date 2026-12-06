"""The command and its options (R-001, R-024, R-025; design, component `cli`).

Every option is declared in the one table `OPTIONS`, and every environment
variable the harness itself reads in `VARIABLES_READ`, so that tests can
walk them: no option and no variable may relax a run (R-025) or repeat a
case (R-008).
"""

from __future__ import annotations

import argparse
import datetime
import os
import re
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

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
)

# Environment variables the harness itself reads: the two GitHub sets for a
# workflow run, which say whether this is a run on `main` in CI. They can
# only refuse: a dry run there (R-025), and a publish anywhere else (R-037).
# `_workflow_variables` is the one place that reads them.
VARIABLES_READ: tuple[str, ...] = ("GITHUB_ACTIONS", "GITHUB_REF")


def _workflow_variables() -> dict[str, str]:
    return {name: os.environ[name] for name in VARIABLES_READ if name in os.environ}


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
    for option in OPTIONS:
        sub = {"run": run, "publish": publish}[option.command]
        if option.value:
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


def run_eval_set(*, eval_set: Path, dry: bool) -> ExitStatus:
    """Run one eval set and return its verdict.

    The eval set is read, held to C-005 and to the project's spec, and its
    entry points are found; a fault in any of these is a refusal (R-003).
    With `dry`, the cases are then given to their entry points on platform's
    fakes (R-009). A real run to a verdict and a result is not built yet; it
    never returns a pass.
    """
    # Imported here: reading an eval set needs the built environment, and the
    # command's own handling of a misused command line must not.
    from portfolio_evals import ending, evalset_file, runner
    from portfolio_evals.evalset import EvalSetRefused
    from portfolio_evals.result import on_main_in_ci

    # R-023: the 25 minutes count from when the command started.
    deadline = ending.Deadline()
    if dry and on_main_in_ci(_workflow_variables(), dry=False):
        # A dry run measures nothing, so on `main` it must never stand in
        # for the run that gates a deploy (R-025).
        raise _DryOnMain

    try:
        loaded = evalset_file.load(eval_set)
        runner.load_entry_points(loaded.eval_set)
    except EvalSetRefused as refused:
        print("portfolio_evals: the eval set is refused; nothing was run", file=sys.stderr)
        for fault in refused.faults:
            print(f"  - {fault}", file=sys.stderr)
        return ExitStatus.REFUSED
    if dry:
        from portfolio_evals import dryrun

        return dryrun.run(loaded, deadline)
    raise NotImplementedError("running an eval set is not built yet")


_COMMIT = re.compile(r"^[0-9a-f]{40}$")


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
    except NotImplementedError:
        print("portfolio_evals: running an eval set is not built yet", file=sys.stderr)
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
