"""The day's numbers: what one question adds to its day, and what a day's
rows give for publication.

Design task T-11 (docs/design.md, "Data": `daily_numbers`, and "The day's
numbers"; S-32, S-41). SPEC.md R-034, with the answer times of R-022 and
the start times of R-043. Arithmetic only: nothing here reads a store or
a clock.

Points the design leaves to the build, set here (OPEN_QUESTIONS.md,
OQ-083):

- The 12 time ranges have the upper bounds in `TIME_RANGES`, in seconds;
  the 12th holds every time above the last. R-022's 10 and 30 seconds and
  R-043's 30 are bounds, so a week's figures can be read against them.
  The same ranges hold the service's start times.
- A percentile read from the ranges is the upper bound of the range in
  which it falls, so it is never below the true figure. The 12th range
  reads as 60 seconds, R-042's limit.
- Units are Workers AI units (C-009). A call the fallback answered is
  counted as a fallback answer, which also says how many OpenRouter
  requests the day used.
"""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date

from ask_boris import results

# Upper bounds of the first 11 ranges, in seconds; the 12th is above them.
TIME_RANGES = (1.0, 2.0, 3.0, 5.0, 7.5, 10.0, 15.0, 20.0, 30.0, 40.0, 50.0)
RANGES = len(TIME_RANGES) + 1
# What a time in the 12th range reads as (R-042).
LAST_BOUND = 60.0
# R-034 (S-23): a request that ends in "invalid request" is counted in
# telemetry only.
WRITTEN_KINDS = tuple(kind for kind in results.KINDS if kind != "invalid_request")
_UNITS = "workers_ai.unit"


@dataclass(frozen=True)
class Question:
    """What one question adds to its day's row of its kind."""

    day: date
    kind: str
    counted_calls: int
    units: float
    fallback_answers: int
    time_range: int
    start_range: int | None


@dataclass(frozen=True)
class Row:
    """One day and kind, as the view gives it (zeros where nothing was written)."""

    day: date
    kind: str
    count: int
    counted_calls: int
    units: float
    fallback_answers: int
    time_ranges: tuple[int, ...]
    start_ranges: tuple[int, ...]


@dataclass(frozen=True)
class Day:
    """A day's numbers as R-034 names them."""

    day: date
    counts: Mapping[str, int]
    questions: int
    units: float
    units_per_question: float | None
    counted_calls_per_question: float | None
    fallback_answers: int
    median_seconds: float | None
    p95_seconds: float | None
    wake_median_seconds: float | None
    wake_p95_seconds: float | None


def time_range(seconds: float) -> int:
    """The range a time falls in: the first whose upper bound holds it."""
    for index, bound in enumerate(TIME_RANGES):
        if seconds <= bound:
            return index
    return RANGES - 1


def question(
    day: date,
    kind: str,
    calls: Sequence[Mapping],
    *,
    seconds: float,
    start_seconds: float | None = None,
) -> Question | None:
    """What a question adds, or None when it adds nothing: no model call
    was answered (S-32), or it ended in "invalid request" (S-23)."""
    if not calls or kind not in WRITTEN_KINDS:
        return None
    return Question(
        day=day,
        kind=kind,
        # R-020: the counted calls are the text calls.
        counted_calls=sum(1 for call in calls if call.get("kind") == "text"),
        units=sum(
            call.get("allowance_amount") or 0.0
            for call in calls
            if call.get("allowance_measure") == _UNITS
        ),
        fallback_answers=sum(1 for call in calls if call.get("fell_back")),
        time_range=time_range(seconds),
        start_range=None if start_seconds is None else time_range(start_seconds),
    )


def summarise(rows: Iterable[Row]) -> list[Day]:
    """Each day's numbers from its rows, in order of day."""
    by_day: dict[date, list[Row]] = {}
    for row in rows:
        by_day.setdefault(row.day, []).append(row)
    days = []
    for day in sorted(by_day):
        held = by_day[day]
        questions = sum(row.count for row in held)
        units = sum(row.units for row in held)
        calls = sum(row.counted_calls for row in held)
        answer_times = _added(row.time_ranges for row in held)
        start_times = _added(row.start_ranges for row in held)
        counts = {kind: 0 for kind in WRITTEN_KINDS}
        for row in held:
            counts[row.kind] = counts.get(row.kind, 0) + row.count
        days.append(
            Day(
                day=day,
                counts=counts,
                questions=questions,
                units=units,
                units_per_question=units / questions if questions else None,
                counted_calls_per_question=calls / questions if questions else None,
                fallback_answers=sum(row.fallback_answers for row in held),
                median_seconds=percentile(answer_times, 0.5),
                p95_seconds=percentile(answer_times, 0.95),
                wake_median_seconds=percentile(start_times, 0.5),
                wake_p95_seconds=percentile(start_times, 0.95),
            )
        )
    return days


def percentile(ranges: Sequence[int], fraction: float) -> float | None:
    """The upper bound of the range in which this share of the times is
    reached, or None when there are no times."""
    total = sum(ranges)
    if total == 0:
        return None
    reached = 0
    for index, count in enumerate(ranges):
        reached += count
        if reached >= fraction * total:
            return TIME_RANGES[index] if index < len(TIME_RANGES) else LAST_BOUND
    return LAST_BOUND


def _added(lists: Iterable[Sequence[int]]) -> list[int]:
    added = [0] * RANGES
    for counts in lists:
        for index, count in enumerate(counts):
            added[index] += count
    return added
