# ADR-0001: Two model calls per question, not an agent loop

- Status: Proposed
- Date: 2026-12-05
- Related: R-001, R-006, R-009, R-020, R-021, R-030, D-047, D-061

## Context

A question may cause at most 6 counted calls (D-047), the spec allows 3
(R-020), and an eval run of 55 cases must fit 1,000 units (D-061). The
label rules of platform's library send a call with 4 or more tools, or
6,000 estimated tokens or more, to the hard model, which costs about three
times the medium one (C-009, rule C009-10; platform's rates). A follow-up
question cannot be searched for as typed ("and how is that tested?").

## Decision

One question is two text calls in fixed order: a small call that decides
scope and rewrites the question to stand alone, then one answering call
over retrieved passages. One failed call may be made once more: one retry
for the whole request, which is the third call R-020 allows. Code, not a
model, decides the order, what is retrieved and what a result looks like.

## Alternatives considered

- **One call.** Retrieve on the question as typed and answer in one call,
  about 38 units. Cheaper, but a follow-up retrieves badly, and a question
  that should be declined costs a full answering call and relies on the
  answering model alone to refuse.
- **An agent with a search tool.** The model decides when and what to
  search, over several calls. It suits questions that need several
  searches, but the number of calls is not ours to bound except by
  refusal, each call carries the whole conversation, and tools push a call
  toward the hard model. At about 42 units for two calls the eval set
  already fills most of a run; a loop of four calls would not fit.
- **A structured answer for call 1.** Asking for JSON makes platform's
  rules label the call medium instead of simple, about 15 units instead of
  3. A single line of plain text is enough to parse.

## Consequences

- A question that needs facts from two unrelated searches is answered
  less well; the eval set will show how often that matters.
- Cost and time per question are nearly constant, so the allowance
  arithmetic of the spec holds.
- The third call R-020 allows is the retry. A second retrieval, or any
  loop, would need the spec changed first.
