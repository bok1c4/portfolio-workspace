# ADR-0003: The feature reports its model calls; a cross-check is not built

- Status: Accepted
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

The entry point returns the list of its calls, as C005-6 says, and the
harness takes that list as it is. Nothing checks it. A cross-check against
the model spans the library emits is not built.

## Alternatives considered

- **Cross-check the report against the library's model spans,** and end a
  run when the counts differ. Not chosen now: no requirement asks for it;
  whether a consumer can watch those spans is not known (OQ-045); what
  "the calls the library made" counts is not defined for retries, for
  preparation and for calls that raised; and it would end a whole run
  where R-007 fails a case. It can be proposed as a spec amendment once
  OQ-045 is answered.
- **Replace the library's functions while a case runs,** to record what
  passes through. Not chosen: it reaches into platform's code, breaks
  when a project imports the functions by name, and C009-2 already says a
  consumer keeps its hands off the library's inner workings.
- **Wait for platform to offer a record of calls.** Not chosen as the
  start: it is not designed (platform OQ-062 (i)) and the first slice
  should not wait for it. It stays the better long-term answer.

## Consequences

- Easier: no change to C-005, and nothing to wait for.
- Harder: a project that forgets a call stays under the limit on paper and
  may be given a judge of the wrong family, and nothing in the harness
  notices. Review of a project's entry points is the only guard.
- When platform offers a record of calls (P-006 (b)), `calls` can leave
  C005-6 by a contract change, and this record is superseded.
