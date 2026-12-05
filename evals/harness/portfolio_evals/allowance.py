"""What a run has used of its allowance (R-020, R-021, R-045; D-061).

A `Meter` adds up the model calls a feature reports (C005-6): Workers AI
units and OpenRouter requests. A run has one for its cases and judge calls,
and a second for its preparation, which is measured apart (R-045).

A call whose usage was not reported is counted as the largest usage any call
of the same meter has reported, worked out again each time it is asked, so an
early unreported call is counted by the largest of the whole run. A fallback
call is one request whether or not its usage was reported.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

UNIT = "workers_ai.unit"
REQUEST = "openrouter.request"
MEASURES = frozenset({UNIT, REQUEST})

# D-061; owner, OQ-026.
RUN_UNITS = 1000
RUN_REQUESTS = 5


class Meter:
    """Units and requests used so far, against two limits."""

    def __init__(self, limit_units: float, limit_requests: int | None = None) -> None:
        self.limit_units = limit_units
        self.limit_requests = limit_requests
        self._reported_units = 0.0
        self._largest_units: float | None = None
        self._unreported_unit_calls = 0
        self._requests = 0.0
        self._unreported_requests = 0

    def add(self, calls: Iterable[Mapping[str, Any]]) -> None:
        for call in calls:
            amount, measure = call["allowance_amount"], call["allowance_measure"]
            if measure == UNIT:
                if amount is None:
                    self._unreported_unit_calls += 1
                else:
                    self._reported_units += amount
                    if self._largest_units is None or amount > self._largest_units:
                        self._largest_units = amount
            elif measure == REQUEST:
                if amount is None:
                    self._unreported_requests += 1
                    self._requests += 1
                else:
                    self._requests += max(amount, 1)
            else:
                raise ValueError("a call names a measure the allowance does not have")

    @property
    def units(self) -> float:
        return self._reported_units + self._unreported_unit_calls * (self._largest_units or 0.0)

    @property
    def requests(self) -> float:
        return self._requests

    @property
    def estimated(self) -> bool:
        """At least one call did not report its usage and was counted high."""
        return bool(self._unreported_unit_calls or self._unreported_requests)

    @property
    def unknown(self) -> bool:
        """Units were used and no call reported any, so there is no estimate."""
        return bool(self._unreported_unit_calls) and self._largest_units is None

    @property
    def used_up(self) -> bool:
        """Nothing more may start: a limit is reached."""
        return self.units >= self.limit_units or (
            self.limit_requests is not None and self.requests >= self.limit_requests
        )

    @property
    def over(self) -> bool:
        """More than a limit was used: the run gets no verdict."""
        return self.units > self.limit_units or (
            self.limit_requests is not None and self.requests > self.limit_requests
        )


def remaining_units() -> float | None:
    """What is left today of the development share, or None when unknown.

    Platform's library offers no such figure yet (its OQ-061 (b)), so this
    answers unknown, and the check of R-021 is skipped and reported.
    """
    return None


def enough_to_start(
    remaining: float | None, *, prepare_max_units: float, run_units: float = RUN_UNITS
) -> bool | None:
    """Whether a run may start with `remaining` units left (R-021).

    None when what is left is unknown.
    """
    if remaining is None:
        return None
    return remaining >= run_units + prepare_max_units
