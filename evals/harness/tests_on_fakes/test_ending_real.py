"""R-022 with platform's own error classes (design task T-10; C009-14,
C005-14). The errors are made here, not by the fake gateway: what is tested
is that each class of the library ends a run with its own reason.
"""

from __future__ import annotations

import unittest

from portfolio_platform import models

from portfolio_evals import ending, evalset, runner

RAISES: list = []


def refuses(input):  # noqa: A002 - the contract's word
    raise RAISES[0]


def one_case():
    return evalset.check({
        "schema_version": 1,
        "project": "example",
        "entry_points": {"answer": {"callable": f"{__name__}:refuses", "kind": "answer"}},
        "thresholds": {"R-001": {"min_passed": 1, "of": 1}},
        "cases": [{"id": "a", "requirements": ["R-001"], "entry_point": "answer",
                   "material": "synthetic", "input": {"question": "q?"},
                   "expected": {"outcome": "answered"}, "checks": ["outcome_is"]}],
    })


class TheLibrarysRefusals(unittest.TestCase):
    def test_r022_each_error_of_the_library_ends_the_run_with_its_reason(self) -> None:
        errors = (
            (models.LimitReached("refused", limit="daily"), "limit_reached"),
            (models.NoCapacity("refused"), "no_capacity"),
            (models.ModelFault("failed", status=500), "model_fault"),
            (models.InvalidCall("wrong"), "model_fault"),
            (models.ModelAccessError("other"), "model_fault"),
        )
        table = ending.library_refusals()
        for error, reason in errors:
            with self.subTest(error=type(error).__name__):
                RAISES[:] = [error]
                with self.assertRaises(models.ModelAccessError) as raised:
                    runner.run_cases(one_case(), stop_on=ending.stop_on(table))
                self.assertIs(raised.exception, error)
                self.assertEqual(ending.reason_for(raised.exception, table), reason)

    def test_r007_an_ordinary_error_still_fails_only_its_case(self) -> None:
        RAISES[:] = [ValueError("x")]
        results = runner.run_cases(one_case(), stop_on=ending.stop_on(ending.library_refusals()))
        self.assertIs(results[0].passed, False)


if __name__ == "__main__":
    unittest.main()
