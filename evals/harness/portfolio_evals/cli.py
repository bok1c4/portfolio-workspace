"""The command and its options (R-001, R-024, R-025; design, component `cli`).

Every option is declared in the one table `OPTIONS`, and every environment
variable the harness itself reads in `VARIABLES_READ`, so that tests can
walk them: no option and no variable may relax a run (R-025) or repeat a
case (R-008).
"""

from __future__ import annotations

import argparse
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


OPTIONS: tuple[Option, ...] = (
    Option(
        "run",
        "--dry",
        "run against platform's fakes, with no key; measures no quality, writes no result",
    ),
)

# Environment variables the harness itself reads. None yet.
VARIABLES_READ: tuple[str, ...] = ()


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
    for option in OPTIONS:
        sub = {"run": run}[option.command]
        sub.add_argument(option.flag, action="store_true", help=option.help)
    return parser


def subparsers_of(parser: argparse.ArgumentParser) -> dict[str, argparse.ArgumentParser]:
    """The sub-commands of `parser`, by name."""
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            return dict(action.choices)
    return {}


def run_eval_set(*, eval_set: Path, dry: bool) -> ExitStatus:
    """Run one eval set and return its verdict.

    The eval set is read, held to C-005 and to the project's spec, and its
    entry points are found; a fault in any of these is a refusal (R-003).
    Running the cases to a verdict and a result is not built yet (design
    tasks T-09 to T-11). Until then this never returns a pass.
    """
    # Imported here: reading an eval set needs the built environment, and the
    # command's own handling of a misused command line must not.
    from portfolio_evals import evalset_file, runner
    from portfolio_evals.evalset import EvalSetRefused

    try:
        loaded = evalset_file.load(eval_set)
        runner.load_entry_points(loaded.eval_set)
    except EvalSetRefused as refused:
        print("portfolio_evals: the eval set is refused; nothing was run", file=sys.stderr)
        for fault in refused.faults:
            print(f"  - {fault}", file=sys.stderr)
        return ExitStatus.REFUSED
    raise NotImplementedError("running an eval set is not built yet")


def main(argv: Sequence[str]) -> int:
    """Run the command; return its exit status (R-024)."""
    try:
        args = build_parser().parse_args(list(argv))
        if args.command is None:
            raise _UsageError("a command is needed: run <eval set file>")
        if args.command == "run":
            return run_eval_set(eval_set=args.eval_set, dry=args.dry).value
        raise _UsageError(f"unknown command {args.command}")
    except _UsageError as error:
        # The message is the parser's own, about the command line.
        print(f"portfolio_evals: {_usage_text(error)}", file=sys.stderr)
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
