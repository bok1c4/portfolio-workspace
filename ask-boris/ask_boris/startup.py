"""The checks the service makes when it starts, before it serves.

Design task T-12 (docs/design.md, "Deployment and operations", "Start").
SPEC.md R-017, and R-039 as changed by S-66.

In production the service refuses to start when any passage in the image
is synthetic (R-017): synthetic sources exist in development only.

In development that does not apply, since the synthetic sources live
there. An environment that is neither is refused, so that a misspelt name
cannot pass for development and skip the check.

The eval set is not looked at. Since S-66 a version whose eval run passed
may go to production on the fixed checks alone (R-039); what those do not
measure is said in `evals/DISCLOSURES.md`, and a test holds that.

The checks read only what they are given and contact nothing. The
program that starts the server (design task T-14) reads the environment's
name and the passages in the image, and calls `check`.
"""

from collections.abc import Iterable

from ask_boris.chunker import Passage

ENVIRONMENTS = ("development", "production")


class RefusedToStart(Exception):
    """The service must not serve. The message names the reason and its
    requirement, and holds nothing else."""


def check(environment: str, passages: Iterable[Passage]) -> None:
    """Raise `RefusedToStart` when the service must not start; return
    otherwise."""
    if environment not in ENVIRONMENTS:
        raise RefusedToStart("the environment is neither development nor production")
    if environment == "development":
        return
    if any(passage.synthetic for passage in passages):
        raise RefusedToStart("a passage in the image is synthetic (R-017)")
