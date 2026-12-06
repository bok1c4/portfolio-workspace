"""Tests of how a run is ended before its cases are done (design task T-10;
R-022, R-023). Standard library only: the client library's errors are stood
in for by classes of the same shape, and the clock is a number the test
moves.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

from portfolio_evals import allowance, ending, judges, runner
from portfolio_evals.checks import judged
from portfolio_evals.status import ExitStatus
from tests.fake_project import entry
from tests.test_runner import case, eval_set


class Access(Exception):
    pass


class Limit(Access):
    pass


class Capacity(Access):
    pass


class Fault(Access):
    pass


class Invalid(Fault):
    pass


REFUSALS = ((Limit, "limit_reached"), (Capacity, "no_capacity"), (Access, "model_fault"))


class Clock:
    def __init__(self) -> None:
        self.now = 100.0

    def __call__(self) -> float:
        return self.now


class Reasons(unittest.TestCase):
    def test_r022_each_refusal_has_its_own_reason(self) -> None:
        for error, reason in ((Limit(), "limit_reached"), (Capacity(), "no_capacity"),
                              (Fault(), "model_fault"), (Invalid(), "model_fault"),
                              (Access(), "model_fault")):
            with self.subTest(error=type(error).__name__):
                self.assertEqual(ending.reason_for(error, REFUSALS), reason)

    def test_r022_r020_r023_r045_the_runners_own_endings_have_reasons(self) -> None:
        self.assertEqual(ending.reason_for(runner.AllowanceUsed([]), REFUSALS),
                         "run_allowance_used")
        self.assertEqual(ending.reason_for(runner.TimeLimit(), REFUSALS), "time_limit")
        self.assertEqual(ending.reason_for(runner.PreparationFailed("x"), REFUSALS),
                         "preparation_failed")

    def test_r013_no_judge_of_another_family_and_an_unknown_family_have_reasons(self) -> None:
        self.assertEqual(ending.reason_for(judges.NoJudgeOfOtherFamily(), REFUSALS),
                         "no_judge_of_other_family")
        self.assertEqual(ending.reason_for(judges.UnknownModelFamily(), REFUSALS),
                         "unknown_model_family")

    def test_r011_an_unreadable_judge_answer_ends_the_run_with_its_reason(self) -> None:
        unreadable = judged.JudgeAnswerUnreadable({"model": "example/judge"})
        self.assertEqual(ending.reason_for(unreadable, REFUSALS), "judge_answer_unreadable")

    def test_r022_an_ordinary_error_is_no_reason_to_end_a_run(self) -> None:
        self.assertIsNone(ending.reason_for(RuntimeError("x"), REFUSALS))

    def test_r022_what_ends_a_run_is_every_class_of_the_table(self) -> None:
        self.assertEqual(ending.stop_on(REFUSALS), (Limit, Capacity, Access))


class ARefusalEndsTheRun(unittest.TestCase):
    def test_r022_a_refusal_in_the_fourth_case_ends_the_run_there(self) -> None:
        entry.RECEIVED.clear()
        cases = eval_set(case("a", "one?"), case("b", "two?"), case("c", "three?"),
                         case("d", "refused?"), case("e", "five?"))
        with self.assertRaises(entry.FakeRefusal) as raised:
            runner.run_cases(cases, stop_on=(entry.FakeRefusal,))
        self.assertEqual(len(entry.RECEIVED), 4)  # the fifth case made no call
        table = ((entry.FakeRefusal, "limit_reached"),)
        self.assertEqual(ending.reason_for(raised.exception, table), "limit_reached")

    def test_r022_a_refusal_is_never_scored_as_a_failed_case(self) -> None:
        cases = eval_set(case("a", "refused?"))
        with self.assertRaises(entry.FakeRefusal):
            runner.run_cases(cases, stop_on=ending.stop_on(((entry.FakeRefusal, "no_capacity"),)))


class TheDeadline(unittest.TestCase):
    def test_r023_the_limit_is_25_minutes(self) -> None:
        self.assertEqual(ending.TIME_LIMIT_SECONDS, 25 * 60)

    def test_r023_it_counts_from_when_it_was_made(self) -> None:
        clock = Clock()
        deadline = ending.Deadline(clock=clock)
        clock.now += 25 * 60 - 1
        self.assertFalse(deadline.passed)
        self.assertEqual(deadline.left, 1)
        clock.now += 1
        self.assertTrue(deadline.passed)
        self.assertEqual(deadline.left, 0)

    def test_r023_no_case_starts_after_the_limit(self) -> None:
        clock = Clock()
        deadline = ending.Deadline(clock=clock)
        entry.RECEIVED.clear()

        def slow(input):  # noqa: A002
            clock.now += 10 * 60
            return entry.answer(input)

        entry.slow = slow
        self.addCleanup(delattr, entry, "slow")
        point = {"slow": {"callable": "tests.fake_project.entry:slow", "kind": "answer"}}
        cases = eval_set(*(case(n, f"{n}?", entry_point="slow") for n in "abcd"),
                         entry_points=point)
        with self.assertRaises(runner.TimeLimit):
            runner.run_cases(cases, deadline=deadline)
        self.assertEqual(len(entry.RECEIVED), 3)  # 30 minutes gone; the fourth never starts

    def test_r023_a_last_case_that_ends_after_the_limit_gives_no_verdict(self) -> None:
        clock = Clock()
        deadline = ending.Deadline(clock=clock)

        def slow(input):  # noqa: A002
            clock.now += 26 * 60
            return entry.answer(input)

        entry.slow = slow
        self.addCleanup(delattr, entry, "slow")
        point = {"slow": {"callable": "tests.fake_project.entry:slow", "kind": "answer"}}
        with self.assertRaises(runner.TimeLimit):
            runner.run_cases(eval_set(case("a", "a?", entry_point="slow"), entry_points=point),
                             deadline=deadline)

    def test_r023_time_spent_before_the_cases_counts(self) -> None:
        clock = Clock()
        deadline = ending.Deadline(clock=clock)
        clock.now += 25 * 60  # preparation took it all
        entry.RECEIVED.clear()
        with self.assertRaises(runner.TimeLimit):
            runner.run_cases(eval_set(case("a", "a?")), deadline=deadline)
        self.assertEqual(entry.RECEIVED, [])

    def test_r023_a_run_inside_the_limit_is_not_ended(self) -> None:
        deadline = ending.Deadline(clock=Clock())
        self.assertEqual(len(runner.run_cases(eval_set(case("a", "a?")), deadline=deadline)), 1)


class TheWatchdog(unittest.TestCase):
    """The main thread may be stuck inside a call when the limit comes."""

    def watchdog(self, seconds, write=None):
        self.written, self.exits = [], []
        self.fired = threading.Event()

        def write_result():
            self.written.append("time_limit")
            if write is not None:
                write()

        def leave(status):
            self.exits.append(status)
            self.fired.set()

        return ending.Watchdog(ending.Deadline(seconds=seconds), write_result, leave=leave)

    def test_r023_at_the_limit_it_writes_the_result_and_ends_the_process(self) -> None:
        dog = self.watchdog(0.05)
        dog.start()
        self.assertTrue(self.fired.wait(5))
        self.assertEqual(self.written, ["time_limit"])
        self.assertEqual(self.exits, [2])  # the number, as os._exit wants it

    def test_r023_a_run_that_ended_in_time_is_left_alone(self) -> None:
        dog = self.watchdog(0.2)
        dog.start()
        self.assertTrue(dog.finish())  # the run ended first: it may write its own result
        self.assertFalse(self.fired.wait(0.5))
        self.assertEqual((self.written, self.exits), ([], []))

    def test_r023_a_run_ending_after_the_watchdog_writes_nothing_more(self) -> None:
        dog = self.watchdog(0.05)
        dog.start()
        self.assertTrue(self.fired.wait(5))
        self.assertFalse(dog.finish())  # only one of the two writes a result

    def test_r023_if_the_result_cannot_be_written_the_process_still_ends(self) -> None:
        def broken():
            raise OSError("MARKER-disk")

        dog = self.watchdog(0.05, write=broken)
        dog.start()
        self.assertTrue(self.fired.wait(5))
        self.assertEqual(self.exits, [4])

    def test_r023_it_does_not_keep_a_finished_process_alive(self) -> None:
        dog = self.watchdog(600)
        dog.start()
        self.assertTrue(dog.daemon)
        dog.finish()

    def test_r023_what_it_hands_to_leave_is_a_plain_number(self) -> None:
        dog = self.watchdog(0.05)
        dog.start()
        self.assertTrue(self.fired.wait(5))
        self.assertIs(type(self.exits[0]), int)


CHILD = """
import sys, time
from pathlib import Path
from portfolio_evals import ending

mode, out = sys.argv[1], Path(sys.argv[2])

def write_result():
    time.sleep(0.3)  # a write that takes a while
    out.write_text("time_limit")

dog = ending.Watchdog(ending.Deadline(seconds=0.2), write_result)
dog.start()
if mode == "stuck":
    time.sleep(30)  # the main thread is inside a call at the deadline
elif mode == "ends-during-the-write":
    time.sleep(0.3)  # the run comes back while the watchdog is writing
    if not dog.finish():
        dog.wait_for_the_end()
    sys.exit(0)  # only reached if the watchdog did not end the process
"""


class TheWatchdogInARealProcess(unittest.TestCase):
    """With the real `os._exit`: the stand-in for `leave` above cannot show
    that the process ends, nor with which status."""

    def child(self, mode: str):
        harness = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "written"
            done = subprocess.run(
                [sys.executable, "-c", CHILD, mode, str(out)],
                env={**os.environ, "PYTHONPATH": str(harness)},
                capture_output=True, text=True, timeout=20, check=False,
            )
            return done, out.read_text() if out.exists() else None

    def test_r023_a_stuck_process_ends_at_the_deadline_as_did_not_finish(self) -> None:
        done, written = self.child("stuck")
        self.assertEqual(done.returncode, ExitStatus.DID_NOT_FINISH.value, done.stderr)
        self.assertEqual(written, "time_limit")
        self.assertNotIn("Traceback", done.stderr)

    def test_r023_a_run_that_ends_while_the_watchdog_writes_waits_for_it(self) -> None:
        done, written = self.child("ends-during-the-write")
        self.assertEqual(done.returncode, ExitStatus.DID_NOT_FINISH.value, done.stderr)
        self.assertEqual(written, "time_limit")  # the write was not cut short


if __name__ == "__main__":
    unittest.main()
