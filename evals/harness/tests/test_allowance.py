"""Tests of the allowance (design task T-09; R-020, R-021, R-045). Standard
library only.
"""

from __future__ import annotations

import unittest

from portfolio_evals import allowance
from portfolio_evals.allowance import Meter
from tests.fake_project.entry import call_using

UNIT, REQUEST = "workers_ai.unit", "openrouter.request"


def run_meter() -> Meter:
    return Meter(allowance.RUN_UNITS, allowance.RUN_REQUESTS)


class TheLimits(unittest.TestCase):
    def test_r020_a_run_has_1000_units_and_5_requests(self) -> None:
        self.assertEqual((allowance.RUN_UNITS, allowance.RUN_REQUESTS), (1000, 5))

    def test_r020_units_of_text_and_embedding_calls_are_counted(self) -> None:
        meter = run_meter()
        meter.add([call_using(300), call_using(12.5, kind="embedding")])
        meter.add([call_using(0.5)])
        self.assertEqual(meter.units, 313.0)
        self.assertEqual(meter.requests, 0)
        self.assertFalse(meter.estimated)

    def test_r020_a_fallback_call_is_a_request_and_no_unit(self) -> None:
        meter = run_meter()
        meter.add([call_using(1, REQUEST), call_using(1, REQUEST), call_using(40)])
        self.assertEqual((meter.units, meter.requests), (40, 2))

    def test_r020_nothing_more_starts_once_1000_units_are_used(self) -> None:
        meter = run_meter()
        meter.add([call_using(999.5)])
        self.assertFalse(meter.used_up)
        meter.add([call_using(0.5)])
        self.assertTrue(meter.used_up)

    def test_r020_exactly_the_limit_is_not_over_it(self) -> None:
        meter = run_meter()
        meter.add([call_using(1000)] + [call_using(1, REQUEST)] * 5)
        self.assertTrue(meter.used_up)
        self.assertFalse(meter.over)

    def test_r020_1040_units_are_over_the_limit(self) -> None:
        meter = run_meter()
        meter.add([call_using(1040)])
        self.assertTrue(meter.over)

    def test_r020_nothing_more_starts_after_five_fallback_requests(self) -> None:
        meter = run_meter()
        meter.add([call_using(1, REQUEST)] * 4)
        self.assertFalse(meter.used_up)
        meter.add([call_using(1, REQUEST)])
        self.assertTrue(meter.used_up)
        self.assertFalse(meter.over)
        meter.add([call_using(1, REQUEST)])
        self.assertTrue(meter.over)


class UsageThatIsNotReported(unittest.TestCase):
    def test_r020_an_unreported_call_counts_as_the_largest_reported(self) -> None:
        meter = run_meter()
        meter.add([call_using(20), call_using(None), call_using(70, kind="embedding")])
        self.assertEqual(meter.units, 20 + 70 + 70)
        self.assertTrue(meter.estimated)
        self.assertFalse(meter.unknown)

    def test_r020_an_early_unreported_call_counts_as_the_runs_largest(self) -> None:
        meter = run_meter()
        meter.add([call_using(None), call_using(10)])
        self.assertEqual(meter.units, 20)
        meter.add([call_using(300)])
        self.assertEqual(meter.units, 610)

    def test_r020_calls_made_and_none_reported_is_usage_unknown(self) -> None:
        meter = run_meter()
        self.assertFalse(meter.unknown)  # no call at all is not unknown
        meter.add([call_using(None), call_using(None, kind="embedding")])
        self.assertTrue(meter.unknown)
        self.assertTrue(meter.estimated)

    def test_r020_an_unreported_fallback_call_is_still_one_request(self) -> None:
        meter = run_meter()
        meter.add([call_using(None, REQUEST), call_using(30)])
        self.assertEqual((meter.units, meter.requests), (30, 1))
        self.assertTrue(meter.estimated)
        self.assertFalse(meter.unknown)

    def test_r020_a_reported_request_does_not_stand_in_for_unreported_units(self) -> None:
        meter = run_meter()
        meter.add([call_using(1, REQUEST), call_using(None)])
        self.assertTrue(meter.unknown)


class WhatIsLeftOfTheDay(unittest.TestCase):
    def test_r021_what_is_left_is_unknown_until_platform_offers_it(self) -> None:
        self.assertIsNone(allowance.remaining_units())

    def test_r021_400_units_left_is_too_little(self) -> None:
        self.assertIs(allowance.enough_to_start(400, prepare_max_units=0), False)

    def test_r021_preparation_is_counted_in_what_must_be_left(self) -> None:
        self.assertIs(allowance.enough_to_start(1100, prepare_max_units=200), False)
        self.assertIs(allowance.enough_to_start(1200, prepare_max_units=200), True)

    def test_r021_unknown_is_neither_enough_nor_too_little(self) -> None:
        self.assertIsNone(allowance.enough_to_start(None, prepare_max_units=200))


class AmountsTheMeterRefuses(unittest.TestCase):
    """A total that is not a number compares false with every limit, which
    would switch the limits off. The meter never takes one in."""

    def test_r020_an_amount_that_is_not_a_finite_number_is_refused(self) -> None:
        for amount in (float("inf"), float("-inf"), float("nan"), -1, True, "3"):
            for measure in (UNIT, REQUEST):
                with self.subTest(amount=amount, measure=measure):
                    meter = run_meter()
                    with self.assertRaises(ValueError):
                        meter.add([call_using(amount, measure)])
                    self.assertEqual((meter.units, meter.requests), (0, 0))

    def test_r020_a_refused_call_leaves_the_earlier_ones_of_its_list_uncounted(self) -> None:
        meter = run_meter()
        with self.assertRaises(ValueError):
            meter.add([call_using(10), call_using(float("inf"))])
        self.assertEqual(meter.units, 0)  # all of a list or none of it

    def test_r020_the_total_is_always_a_number(self) -> None:
        meter = run_meter()
        meter.add([call_using(1e308), call_using(1e308)])  # the sum overflows
        self.assertTrue(meter.over)
        self.assertTrue(meter.used_up)


class ATotalThatMayBeIncomplete(unittest.TestCase):
    def test_r020_a_meter_told_calls_may_be_missing_is_estimated(self) -> None:
        meter = run_meter()
        meter.add([call_using(10)])
        self.assertFalse(meter.estimated)
        meter.calls_may_be_missing()
        self.assertTrue(meter.estimated)
        self.assertEqual(meter.units, 10)
        self.assertFalse(meter.unknown)


if __name__ == "__main__":
    unittest.main()
