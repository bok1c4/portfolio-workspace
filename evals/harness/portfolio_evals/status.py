"""The exit statuses of the command (R-024; contract C-005, rule C005-11).

Zero only for a run that finished with every requirement met. The gate
treats every other value alike; the different values are for a person
reading the run.
"""

from __future__ import annotations

from enum import Enum


class ExitStatus(Enum):
    PASSED = 0
    FAILED = 1
    DID_NOT_FINISH = 2
    REFUSED = 3
    HARNESS_FAILED = 4
