# ADR-0003: The feature reports its model calls and the harness cross-checks the count

- Status: Proposed
- Date: 2026-12-05
- Related: R-013, R-020, C005-6, OQ-031, OQ-045

## Context

The harness must know every model call a feature made for a case: to
choose a judge of another family (R-013) and to keep the run inside its
allowance (R-020). The calls are made by the project's code, in process,
through platform's library; only that code sees each answer. Platform's
library offers no record of the calls made between two points (platform
OQ-062 (i)). It does emit one model span per call (C009-27).

## Decision

The entry point returns the list of its calls, as C005-6 says. The harness
also counts the model spans emitted while the case ran and compares the
two counts. No requirement says yet what a difference does, so until the
owner approves one the harness only writes it to the job's log; the design
asks for an amendment (S-13) under which such a run does not finish. If
counting spans from a consumer proves not possible (OQ-045), the harness
trusts the report until platform offers a record of calls.

## Alternatives considered

- **Trust the report alone.** Not chosen as the end state: a project that
  forgets a call stays under the limit on paper, and nobody notices.
- **Replace the library's functions while a case runs,** to record what
  passes through. Not chosen: it reaches into platform's code, breaks
  when a project imports the functions by name, and C009-2 already says a
  consumer keeps its hands off the library's inner workings.
- **Wait for platform to offer a record of calls.** Not chosen as the
  start: it is not designed (platform OQ-062 (i)) and the first slice
  should not wait for it. It stays the better long-term answer.

## Consequences

- Easier: no change to C-005, and nothing to wait for.
- Harder: the cross-check rests on a property of the library's telemetry
  that this design has not tried; task T-19 tries it before relying on it.
- When platform offers a record of calls, `calls` can leave C005-6 by a
  contract change, and this record is superseded.
