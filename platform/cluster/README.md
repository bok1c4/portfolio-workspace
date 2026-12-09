# platform/cluster: the declared state of the stage 2 cluster

What runs on the single-node k3s cluster on the home server is what this
folder says on `main` (R-064; design: ../docs/design-stage-2.md). Argo CD,
installed once from `bootstrap/`, applies it and keeps it so: a merged
change is applied within minutes, a change made by hand is undone, and a
thing removed here is removed there.

- `cluster.yaml`: the capacity limits (R-069), the public addresses
  (R-072) and the images the workspace builds (R-076).
- `bootstrap/`: what is done once by hand: `k3s.md` (the owner's install
  steps), `argocd/` (Argo CD, which then manages itself) and `root.yaml`
  (the one Application that points at `apps/`).
- `apps/`: one Application per file, each pointing at its own folder.

Every folder an Application points at is a kustomization. The gate renders
each one and runs `platformctl cluster check` on the result before a pull
request can be merged (R-065).

Nothing in this folder describes the home server itself (R-082). Keys
appear here only as sealed secrets (R-066).
