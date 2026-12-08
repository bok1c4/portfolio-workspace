"""The day's numbers: what one question adds, and what a day's rows give.

Design task T-11 (docs/design.md, "Data": `daily_numbers` and "The day's
numbers"; S-32, S-41). SPEC.md R-034, R-022 and R-043. Arithmetic only:
nothing here reads a store or a clock.
"""

from datetime import date

import pytest

from ask_boris import day_numbers, results

DAY = date(2026, 12, 8)


def _text(units=5.0, fell_back=False):
    return {
        "kind": "text",
        "provider": "openrouter" if fell_back else "workers-ai",
        "fell_back": fell_back,
        "allowance_amount": 1.0 if fell_back else units,
        "allowance_measure": "openrouter.request" if fell_back else "workers_ai.unit",
    }


def _embedding(units=1.0):
    return {
        "kind": "embedding",
        "fell_back": False,
        "allowance_amount": units,
        "allowance_measure": "workers_ai.unit",
    }


# --- R-034: what one question adds --------------------------------------------


def test_r034_s32_a_question_with_no_answered_call_adds_nothing():
    assert day_numbers.question(DAY, "unavailable", [], seconds=1.0) is None


def test_r034_invalid_request_is_never_written():
    assert "invalid_request" not in day_numbers.WRITTEN_KINDS
    assert set(day_numbers.WRITTEN_KINDS) == set(results.KINDS) - {"invalid_request"}
    assert day_numbers.question(DAY, "invalid_request", [_text()], seconds=1.0) is None


def test_r034_a_question_adds_its_counted_calls_units_and_fallback_answers():
    calls = [_text(units=4.0), _embedding(units=1.0), _text(fell_back=True)]
    added = day_numbers.question(DAY, "answered", calls, seconds=6.0)
    assert added.day == DAY and added.kind == "answered"
    # Counted calls are text calls (R-020); units are Workers AI units.
    assert added.counted_calls == 2
    assert added.units == pytest.approx(5.0)
    assert added.fallback_answers == 1
    assert added.time_range == day_numbers.time_range(6.0)
    assert added.start_range is None


def test_r043_a_start_time_is_added_in_its_own_range():
    added = day_numbers.question(DAY, "declined", [_text()], seconds=2.0, start_seconds=12.0)
    assert added.start_range == day_numbers.time_range(12.0)


# --- R-022: the time ranges -------------------------------------------------------


def test_r022_there_are_12_time_ranges_with_10_and_30_seconds_as_bounds():
    assert len(day_numbers.TIME_RANGES) == 11  # upper bounds; the 12th is above
    assert 10.0 in day_numbers.TIME_RANGES and 30.0 in day_numbers.TIME_RANGES
    assert list(day_numbers.TIME_RANGES) == sorted(day_numbers.TIME_RANGES)


@pytest.mark.parametrize(
    ("seconds", "expected"),
    [(0.0, 0), (1.0, 0), (1.01, 1), (10.0, 5), (10.5, 6), (30.0, 8), (55.0, 11), (999.0, 11)],
)
def test_r022_a_time_falls_in_the_first_range_whose_bound_holds_it(seconds, expected):
    assert day_numbers.time_range(seconds) == expected


# --- R-034: what a day's rows give -------------------------------------------------


def _row(kind, count, *, calls=0, units=0.0, fallback=0, ranges=None, starts=None):
    return day_numbers.Row(
        day=DAY,
        kind=kind,
        count=count,
        counted_calls=calls,
        units=units,
        fallback_answers=fallback,
        time_ranges=tuple(ranges or [0] * 12),
        start_ranges=tuple(starts or [0] * 12),
    )


def _ranges(**at):
    ranges = [0] * 12
    for index, count in at.items():
        ranges[int(index[1:])] = count
    return ranges


def test_r034_a_day_gives_every_number_the_spec_names():
    rows = [
        _row("answered", 3, calls=6, units=60.0, fallback=1, ranges=_ranges(r3=2, r6=1)),
        _row("declined", 1, calls=1, units=2.0, ranges=_ranges(r0=1), starts=_ranges(r6=1)),
        *(
            _row(kind, 0)
            for kind in day_numbers.WRITTEN_KINDS
            if kind not in ("answered", "declined")
        ),
    ]
    (day,) = day_numbers.summarise(rows)
    assert day.day == DAY
    assert day.counts["answered"] == 3 and day.counts["declined"] == 1
    assert day.counts["unavailable"] == 0
    assert day.questions == 4
    assert day.units == pytest.approx(62.0)
    assert day.units_per_question == pytest.approx(15.5)
    assert day.counted_calls_per_question == pytest.approx(7 / 4)
    assert day.fallback_answers == 1
    # Ranges are upper bounds: of four times, the second lies in range 3.
    assert day.median_seconds == day_numbers.TIME_RANGES[3]
    assert day.p95_seconds == day_numbers.TIME_RANGES[6]
    assert day.wake_p95_seconds == day_numbers.TIME_RANGES[6]


def test_r034_a_day_with_no_questions_has_counts_of_zero_and_no_times():
    rows = [_row(kind, 0) for kind in day_numbers.WRITTEN_KINDS]
    (day,) = day_numbers.summarise(rows)
    assert day.questions == 0
    assert all(count == 0 for count in day.counts.values())
    assert day.units == 0 and day.units_per_question is None
    assert day.median_seconds is None and day.p95_seconds is None
    assert day.wake_p95_seconds is None


def test_r034_a_time_above_the_last_bound_reads_as_the_60_seconds_of_r042():
    rows = [_row("unavailable", 1, calls=1, ranges=_ranges(r11=1))]
    (day,) = day_numbers.summarise(rows)
    assert day.median_seconds == day_numbers.LAST_BOUND == 60.0


def test_r034_days_come_back_in_order_one_each():
    later = date(2026, 12, 9)
    rows = [_row("answered", 1, ranges=_ranges(r0=1)), _row("declined", 0)]
    rows += [
        day_numbers.Row(
            day=later,
            kind="answered",
            count=0,
            counted_calls=0,
            units=0.0,
            fallback_answers=0,
            time_ranges=(0,) * 12,
            start_ranges=(0,) * 12,
        )
    ]
    assert [d.day for d in day_numbers.summarise(reversed(rows))] == [DAY, later]
