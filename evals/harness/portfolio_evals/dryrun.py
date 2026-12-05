"""A dry run (R-009; C005-16): the eval set is checked as in a real run and
every entry point is called once for every case, against platform's fakes.

It needs no key, makes no real model call, scores nothing and writes no
result. What it can find is a fault of the eval set, which refuses it, and
a fault of an entry point: one that raises, or returns an output that does
not meet C005-6. A wrong answer is not a fault here: the fakes' answers are
canned, so no check is scored against them.
"""

from __future__ import annotations

import sys
from typing import TextIO

from portfolio_evals import allowance, ending, result, runner
from portfolio_evals.evalset_file import Loaded
from portfolio_evals.status import ExitStatus

NO_QUALITY = (
    "No quality was measured: the models were platform's fakes, no check was "
    "scored and no result was written."
)


def run(loaded: Loaded, deadline: ending.Deadline, *, out: TextIO | None = None) -> ExitStatus:
    """Dry-run a loaded eval set and say what was found."""
    # Imported here: only a dry run needs platform's fakes.
    from portfolio_platform_fakes.model_access import ModelAccessFakes  # noqa: PLC0415

    out = out or sys.stdout
    eval_set = loaded.eval_set
    refusals = ending.library_refusals()
    meter = allowance.Meter(allowance.RUN_UNITS, allowance.RUN_REQUESTS)
    with ModelAccessFakes():
        try:
            runner.prepare(eval_set)
            results = runner.run_cases(
                eval_set, stop_on=ending.stop_on(refusals), meter=meter, deadline=deadline
            )
        except Exception as error:  # noqa: BLE001 - told apart just below
            reason = ending.reason_for(error, refusals)
            if reason is None:
                raise
            print(f"The dry run did not finish: {result.REASONS[reason]}", file=out)
            if isinstance(error, runner.PreparationFailed):
                # The message is the runner's own and names a kind only (R-042).
                print(f"  - {error}", file=out)
            print(NO_QUALITY, file=out)
            return ExitStatus.DID_NOT_FINISH

    faulty = [outcome for outcome in results if outcome.error is not None]
    cases = len(results)
    print(f"The eval set is well formed: {cases} cases, each given to its entry point.", file=out)
    if faulty:
        print(f"{len(faulty)} of them found a fault of the entry point:", file=out)
        for outcome in faulty:
            if outcome.error == runner.MALFORMED:
                print(f"  - {outcome.case.id}: the {outcome.error}", file=out)
            else:
                print(f"  - {outcome.case.id}: it raised {outcome.error}", file=out)
    print(NO_QUALITY, file=out)
    return ExitStatus.FAILED if faulty else ExitStatus.PASSED
