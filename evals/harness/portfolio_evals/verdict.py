"""Case, requirement and run verdicts (R-018, R-019, R-024; C005-11, C005-12).

A case passes only when every check it names passed. A requirement is met
only when at least `min_passed` of its cases passed and none of its "must
pass" cases failed. A finished run passed only when every requirement with
cases was met. Whether a run finished at all is decided where it stops;
this module scores a run that did.

Faults of the eval set (a case without a check, a requirement without a
threshold, a threshold whose count is not the number of its cases) are
refused before a run starts (R-003). Here they raise `ValueError`, so that
such a run can never be given a verdict by mistake.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from enum import Enum

from portfolio_evals.status import ExitStatus


class Verdict(Enum):
    """The three verdicts of a run, as C-010 writes them."""

    PASSED = "passed"
    FAILED = "failed"
    DID_NOT_FINISH = "did_not_finish"


@dataclass(frozen=True)
class Threshold:
    """At least `min_passed` of a requirement's `of` cases must pass (C005-2)."""

    min_passed: int
    of: int

    def __post_init__(self) -> None:
        if self.of < 1 or not 0 <= self.min_passed <= self.of:
            raise ValueError("a threshold asks for between 0 and all of its cases, of at least one")


@dataclass(frozen=True)
class CaseScore:
    """What the verdict needs to know of one scored case."""

    id: str
    requirements: tuple[str, ...]
    passed: bool
    must_pass: bool = False


@dataclass(frozen=True)
class RequirementResult:
    """One requirement's line in a result (C010-9)."""

    id: str
    cases: int
    passed: int
    min_passed: int
    must_pass_failed: int
    met: bool


def case_passed(check_scores: Mapping[str, bool]) -> bool:
    """R-018: a case passes only when every check it names passed."""
    if not check_scores:
        raise ValueError("a case names at least one check")
    return all(check_scores.values())


def failed_checks(check_scores: Mapping[str, bool]) -> tuple[str, ...]:
    """The checks of a case that failed, in the order the case names them."""
    return tuple(name for name, passed in check_scores.items() if not passed)


def score_requirements(
    cases: Iterable[CaseScore], thresholds: Mapping[str, Threshold]
) -> list[RequirementResult]:
    """R-019: each requirement against its threshold, in the order of the ids."""
    counted: dict[str, list[CaseScore]] = {}
    for case in cases:
        for requirement in case.requirements:
            counted.setdefault(requirement, []).append(case)
    without_threshold = sorted(set(counted) - set(thresholds))
    if without_threshold:
        raise ValueError(f"no threshold for {', '.join(without_threshold)}")
    without_case = sorted(set(thresholds) - set(counted))
    if without_case:
        raise ValueError(f"no case names {', '.join(without_case)}")
    results = []
    for requirement in sorted(counted):
        its_cases, threshold = counted[requirement], thresholds[requirement]
        if threshold.of != len(its_cases):
            raise ValueError(
                f"the threshold of {requirement} counts {threshold.of} cases, "
                f"and {len(its_cases)} name it"
            )
        passed = sum(1 for c in its_cases if c.passed)
        must_pass_failed = sum(1 for c in its_cases if c.must_pass and not c.passed)
        results.append(
            RequirementResult(
                id=requirement,
                cases=len(its_cases),
                passed=passed,
                min_passed=threshold.min_passed,
                must_pass_failed=must_pass_failed,
                met=passed >= threshold.min_passed and must_pass_failed == 0,
            )
        )
    return results


def unmet(requirements: Sequence[RequirementResult]) -> tuple[str, ...]:
    """The requirements that were not met, for the line a person reads (R-024)."""
    return tuple(r.id for r in requirements if not r.met)


def finished_run_verdict(requirements: Sequence[RequirementResult]) -> Verdict:
    """R-024: a finished run passed only when every requirement was met."""
    if not requirements:
        raise ValueError("a run with no requirement scored has no verdict")
    return Verdict.PASSED if not unmet(requirements) else Verdict.FAILED


_EXIT = {
    Verdict.PASSED: ExitStatus.PASSED,
    Verdict.FAILED: ExitStatus.FAILED,
    Verdict.DID_NOT_FINISH: ExitStatus.DID_NOT_FINISH,
}


def exit_status(verdict: Verdict) -> ExitStatus:
    """R-024: the exit status is the verdict; zero only for passed."""
    return _EXIT[verdict]
