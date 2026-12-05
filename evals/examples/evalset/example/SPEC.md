# Spec: example

- Status: Approved 2026-12-05

The spec of the guide's example project. It is synthetic and exists so that
`evals/docs/guide.md` can show a complete eval set that a dry run accepts.
The status line above stands for an owner's approval; nothing is deployed
from this folder.

## Requirements

### R-001: An answer names its source

- Requirement: The system shall answer a question about the example service
  from its documents and cite the document it used.

### R-002: A question outside the documents is declined

- Requirement: The system shall decline a question its documents do not
  cover, without citing anything.

### R-003: Retrieval finds the right document

- Requirement: The system shall return the document that holds the answer
  among its first three sources.

## Eval plan

### Thresholds in force

| Requirement | Cases | Must pass at least |
| --- | --- | --- |
| R-001 | 2 | 2 |
| R-002 | 1 | 1 |
| R-003 | 1 | 1 |
