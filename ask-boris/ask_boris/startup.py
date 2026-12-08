"""The checks the service makes when it starts, before it serves.

Design task T-12 (docs/design.md, "Deployment and operations", "Start").
SPEC.md R-039 and R-017.

In production the service refuses to start:

- when the eval set in the image holds no judged check for R-001 (R-039):
  a case that names R-001 and lists a judged check of contract C-005,
  rule C005-8. An eval set that cannot be read holds none;
- when any passage in the image is synthetic (R-017): synthetic sources
  exist in development only.

In development neither applies: stage A runs there, and so do the
synthetic sources. An environment that is neither is refused, so that a
misspelt name cannot pass for development and skip the checks.

The checks read only what they are given and contact nothing. The
program that starts the server (design task T-14) reads the environment's
name, the eval set and the passages in the image, and calls `check`.
"""

from collections.abc import Iterable

import yaml

from ask_boris.chunker import Passage

ENVIRONMENTS = ("development", "production")
# Contract C-005, rule C005-8: the checks a judge decides.
JUDGED_CHECKS = frozenset({"supported_by_sources", "states_reference_points"})


class RefusedToStart(Exception):
    """The service must not serve. The message names each reason and its
    requirement, and holds nothing else."""


def check(environment: str, eval_set: str, passages: Iterable[Passage]) -> None:
    """Raise `RefusedToStart` when the service must not start; return
    otherwise."""
    if environment not in ENVIRONMENTS:
        raise RefusedToStart("the environment is neither development nor production")
    if environment == "development":
        return
    reasons = []
    if not _judges_r001(eval_set):
        reasons.append("the eval set holds no judged check for R-001 (R-039)")
    if any(passage.synthetic for passage in passages):
        reasons.append("a passage in the image is synthetic (R-017)")
    if reasons:
        raise RefusedToStart("; ".join(reasons))


def _judges_r001(eval_set: str) -> bool:
    """Whether a case names R-001 and lists a judged check."""
    try:
        cases = (yaml.safe_load(eval_set) or {}).get("cases")
    except (yaml.YAMLError, AttributeError):
        return False
    if not isinstance(cases, list):
        return False
    for case in cases:
        if not isinstance(case, dict):
            continue
        requirements = case.get("requirements") or []
        checks = case.get("checks") or []
        if not isinstance(requirements, list) or not isinstance(checks, list):
            continue
        if "R-001" in requirements and JUDGED_CHECKS.intersection(
            c for c in checks if isinstance(c, str)
        ):
            return True
    return False
