"""A run reports itself as development telemetry (design task T-13; R-038;
contract C-002).

One unit of work for each case, and one for the preparation, through
platform's helper `portfolio_platform.telemetry`: the unit's span starts
when the case is given to its entry point and everything is flushed when
it comes back (C002-7, C002-9). The model spans platform's library makes
for the feature's calls are made in the same process and so belong to the
case's trace and carry the same names; that is a limit of running in
process.

Telemetry never changes a run. A helper that is not installed, a store
that is not configured, cannot be reached or refuses, and any error of the
helper itself all leave the run as it was: nothing here raises.

What it can cost a run is time, and that is not nothing. A unit ends with
one flush, and platform's helper gives a flush one budget of 1 second
(C002-10). A store that answers, or that refuses the connection, costs
almost nothing. A store that accepts the connection and never answers
costs the whole second for every unit: a run of 71 cases and a
preparation, the size of the first eval set, then spends 72 seconds of
its 25 minutes (R-023) waiting, about 5 percent. A run that would have
ended inside its last minute then ends as `time_limit` instead. A test
measures all three. Whether to stop reporting once telemetry has cost a
run more than a fixed time is open (OQ-068).

Nothing of an error's text is sent (R-042): a unit is always left as
ended, never with the error that passed through it.

The names: project `evals`, service `harness`, the evaluated project as
an attribute of each unit. They are the approved design's proposal and
platform has not yet confirmed them (OQ-032); they are in this one place.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from typing import Any

from portfolio_evals.evalset import Case

PROJECT = "evals"
SERVICE = "harness"
CASE_UNIT = "eval case"
PREPARATION_UNIT = "eval preparation"
EVALUATED_PROJECT = "evals.evaluated_project"
CASE = "evals.case"


class Reporter:
    """Reports units of work, or does nothing when telemetry is not there."""

    def __init__(self, helper: Any, kind: Any, evaluated_project: str) -> None:
        self._helper = helper
        self._kind = kind
        self._project = evaluated_project

    @contextmanager
    def _unit(self, name: str, attributes: Mapping[str, str]) -> Iterator[None]:
        block = None
        if self._helper is not None:
            try:
                block = self._helper.request(name, kind=self._kind, attributes=dict(attributes))
                block.__enter__()
            except Exception:  # noqa: BLE001 - telemetry never changes a run
                block = None
        try:
            yield
        finally:
            if block is not None:
                try:
                    # Always left as ended: an error that passes through
                    # is not recorded, so its text is never sent (R-042).
                    block.__exit__(None, None, None)
                except Exception:  # noqa: BLE001, S110 - telemetry never changes a run
                    pass

    def case(self, case: Case) -> Any:
        """One case: one unit of work (R-038)."""
        return self._unit(CASE_UNIT, {EVALUATED_PROJECT: self._project, CASE: case.id})

    def preparation(self) -> Any:
        """The preparation before the cases (R-045): a unit of its own."""
        return self._unit(PREPARATION_UNIT, {EVALUATED_PROJECT: self._project})

    def close(self) -> None:
        """Forget the configuration, so nothing after the run is sent as
        the run's."""
        helper, self._helper = self._helper, None
        if helper is not None:
            try:
                helper.shutdown()
            except Exception:  # noqa: BLE001, S110 - telemetry never changes a run
                pass


def start(evaluated_project: str) -> Reporter:
    """Set telemetry up for a run of `evaluated_project`'s eval set. When
    it cannot be set up, the reporter does nothing."""
    try:
        # Imported here: only a run needs platform's helper, and a run
        # must work without it.
        from opentelemetry.trace import SpanKind  # noqa: PLC0415
        from portfolio_platform import telemetry as helper  # noqa: PLC0415

        helper.setup(PROJECT, SERVICE)
    except Exception:  # noqa: BLE001 - telemetry never changes a run
        return Reporter(None, None, evaluated_project)
    return Reporter(helper, SpanKind.INTERNAL, evaluated_project)
