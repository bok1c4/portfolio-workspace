# ADR-0004: The first judge is the model of the hard label

- Status: Accepted
- Date: 2026-12-05
- Related: R-013, R-032, R-046, OQ-016, OQ-037, D-043, D-050, D-062

## Context

A judge must be of another family than every model that answered a case
(R-013), on platform's allowed list (D-050), and at 90 percent agreement
with the owner's labels (R-032). No model has been measured. The first
user, `ask-boris`, answers with the simple and the medium label's models
and plans no call to the hard one; the fallback may answer too. One
measurement may use 2,000 units (R-046).

## Decision

The first candidate judge is the model platform's configuration names for
the hard label. `config/judges.yaml` lists candidates; any candidate can be
measured, and only a candidate whose published measurement reaches the bar
is ever chosen to judge a case. Platform is asked to put this one on the
allowed list (P-011).

## Alternatives considered

- **A cheaper model of the same maker,** named in SQ-009 at about half the
  cost. Not chosen first: it has no rate in platform's configuration and
  has never been called through the gateway, so it needs platform work
  before it can even be measured. It is the next candidate if cost
  becomes the limit.
- **A model of a fourth maker,** named in SQ-009. Not chosen first: by the
  figures there a measurement would cost about 1,950 units, at the edge of
  the 2,000, and a judged case about a third more. It is the candidate for
  a project whose cases the hard model answers.
- **The medium label's model,** the cheapest with a rate. Not possible: it
  answers `ask-boris`'s cases, so it is the same family.

## Consequences

- Easier: the model is already configured, priced and reachable; its
  maker differs from those of the simple and medium models, and, going by
  the fallback model's name, from the fallback's, which is not verified
  until its provider's page has been read (OQ-040);
  `ask-boris`'s budget and the arithmetic of OQ-037 already assume its
  cost (about 74 units a call, 1,480 for 20 labelled cases, estimates).
- Harder: a case the hard model answered has no judge, and such a run does
  not finish. A second judge of another maker is needed before any
  project judges such cases.
- If it does not reach 90 percent, the next candidate is measured, and
  projects with judged checks wait.
