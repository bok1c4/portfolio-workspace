"""Why a run ends before its cases are done, and the clock (R-022, R-023).

`reason_for` gives the reason of C010-10 for an error that ends a run. The
client library's errors come in as a table of classes and reasons, so the
rest of the harness never imports platform's library to tell them apart;
`library_refusals` builds that table from the library itself.

A `Deadline` is 25 minutes from when it was made. The runner looks at it
between cases. A `Watchdog` is for the moment the runner cannot look: when
the main thread is still inside a call at the deadline, it writes the
did-not-finish result and ends the process.
"""

from __future__ import annotations

import os
import threading
import time
from collections.abc import Callable

from portfolio_evals import judges, runner
from portfolio_evals.checks.judged import JudgeAnswerUnreadable
from portfolio_evals.status import ExitStatus

TIME_LIMIT_SECONDS = 25 * 60

Refusals = tuple[tuple[type[BaseException], str], ...]


def library_refusals() -> Refusals:
    """The client library's errors and their reasons (C009-14), most
    particular first. Every other `ModelAccessError` is a fault."""
    from portfolio_platform import models  # noqa: PLC0415 - only a real run needs it

    return (
        (models.LimitReached, "limit_reached"),
        (models.NoCapacity, "no_capacity"),
        (models.ModelAccessError, "model_fault"),
    )


def stop_on(refusals: Refusals) -> tuple[type[BaseException], ...]:
    """The classes the runner must let through instead of failing a case."""
    return tuple(error for error, _ in refusals)


def reason_for(error: BaseException, refusals: Refusals) -> str | None:
    """The did-not-finish reason for `error`, or None when it ends no run."""
    if isinstance(error, runner.AllowanceUsed):
        return "run_allowance_used"
    if isinstance(error, runner.TimeLimit):
        return "time_limit"
    if isinstance(error, runner.PreparationFailed):
        return "preparation_failed"
    if isinstance(error, JudgeAnswerUnreadable):
        return "judge_answer_unreadable"
    if isinstance(error, judges.NoJudgeOfOtherFamily):
        return "no_judge_of_other_family"
    if isinstance(error, judges.UnknownModelFamily):
        return "unknown_model_family"
    for kind, reason in refusals:
        if isinstance(error, kind):
            return reason
    return None


class Deadline:
    """A moment `seconds` after this was made."""

    def __init__(
        self, seconds: float = TIME_LIMIT_SECONDS, *, clock: Callable[[], float] = time.monotonic
    ) -> None:
        self._clock = clock
        self._at = clock() + seconds

    @property
    def left(self) -> float:
        return max(0.0, self._at - self._clock())

    @property
    def passed(self) -> bool:
        return self._clock() >= self._at


class Watchdog(threading.Thread):
    """Ends the process at the deadline if the run has not ended itself.

    `write_result` writes the did-not-finish result with the reason
    `time_limit`. Exactly one of the watchdog and the run writes a result:
    the run calls `finish()` first and writes its own only when that
    returns True. When it returns False the watchdog has taken over: the
    run then calls `wait_for_the_end()` and does nothing else, so the
    watchdog's write is not cut short and the exit status is the
    watchdog's.

    `leave` is given the number of the status, as `os._exit` wants it.
    """

    def __init__(
        self,
        deadline: Deadline,
        write_result: Callable[[], None],
        *,
        leave: Callable[[int], None] = os._exit,
    ) -> None:
        super().__init__(name="evals-watchdog", daemon=True)
        self._deadline = deadline
        self._write_result = write_result
        self._leave = leave
        self._lock = threading.Lock()
        self._finished = threading.Event()
        self._fired = False

    def run(self) -> None:
        while not self._deadline.passed:
            if self._finished.wait(self._deadline.left):
                return
        with self._lock:
            if self._finished.is_set():
                return
            self._fired = True
        try:
            self._write_result()
        except Exception:  # noqa: BLE001 - the process must end whatever happens
            self._leave(ExitStatus.HARNESS_FAILED.value)
            return
        self._leave(ExitStatus.DID_NOT_FINISH.value)

    def finish(self) -> bool:
        """The run has ended. False when the watchdog already took over."""
        with self._lock:
            if self._fired:
                return False
            self._finished.set()
            return True

    def wait_for_the_end(self) -> None:
        """Wait while the watchdog writes its result and ends the process.

        Returns only when `leave` does not end the process, as in a test.
        """
        self.join()
