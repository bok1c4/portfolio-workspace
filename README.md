# eval-results

Published eval results of this workspace (D-060). This branch shares no
history with `main` and holds nothing but results.

- `<project>/runs/<id>.json`: one result of contract C-010 per eval run
  on `main`, never changed or removed once written.
- `<project>/index.json`: the list of that project's results, rebuilt
  from the files on every publish.

Only the gate workflow's `publish` job writes here, with the harness's
`publish` command (platform ADR-0007, evals ADR-0002). A repository rule
refuses forced pushes and deletion of this branch. Do not commit here by
hand.
