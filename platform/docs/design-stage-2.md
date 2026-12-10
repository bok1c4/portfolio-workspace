# Design: stage 2, the cluster on the home server (platform, G-8, G-9, G-11)

- Status: Approved 2026-12-08 by the owner in chat ("Approve design"),
  with the nine decisions of "What the owner decides" as proposed. It is
  an addition to design.md, kept in this file, as design-databases.md is.
- Spec: R-063 to R-082 of ../SPEC.md (amendment S-14, approved 2026-12-08)
- Contracts: C-013, reachability signal, provided here, no file yet
  (written by task T-36); C-008, Odoo demo definition, consumed, no file
  yet (odoo-copilot's)
- Written: 2026-12-08, after the owner approved S-14 in chat
- Open points: ../OPEN_QUESTIONS.md, OQ-080 to OQ-082
- Amended: 2026-12-10, after T-43 (OQ-091): the owner decided where the
  node runs; that stays in chat (R-082). `bootstrap/k3s.md` says what
  the node needs.
- Addition 2026-12-10: "Addition: reachability from a Cloudflare Worker"
  below, replacing decision (h) for OQ-097, written at the owner's word
  in chat ("Yes, draft it") and approved by the owner in chat the same
  day ("Approve, build it"), with the three choices as proposed.

This file says how the cluster is built and run. Like every file in this
repository it says nothing about the home server itself: no hardware, no
addresses on the home network, and not how the machine is administered or
reached for administration (R-082). Steps that need the machine's own
console say only that they need the owner's hands.

Versions are not fixed here. Each component's version is read from its
own release page when task T-33 writes the files, pinned exactly in the
files, and recorded in CHANGELOG.md. Statements about a tool's behaviour
below come from its documentation and are confirmed during setup; what is
found different changes this design through OPEN_QUESTIONS.md.

## Summary

k3s runs on the home server as a single node, without its bundled ingress
and load balancer, because nothing enters the cluster except through the
tunnel. Argo CD, installed once by hand, then manages everything,
itself included, from the folder `platform/cluster/` on `main` of this
public repository, which it reads without a key. Keys reach the cluster
only as sealed secrets committed to that folder; the owner keeps a backup
of the sealing key. cloudflared runs in the cluster with its routes
declared in the same folder, so the public addresses are exactly what the
repository says. Grafana Alloy sends a small, chosen set of metrics, the
workloads' logs and the services' traces to the Grafana Cloud account of
stage 1. Two small Go services run first: `health`, the address the site
checks, and the existing sample service `probe`. Their images are built by
GitHub Actions after the tests pass and named by the hash of their source
folder, so the folder's files say exactly which image runs. A scheduled
GitHub Actions job checks the health address every 15 minutes. The Odoo
demo is added the same way once C-008 exists.

Nothing on the cluster costs money, nothing in CI reaches into the
cluster, and the cluster reaches out only to GitHub, the image registry,
Cloudflare and Grafana.

## What the owner decides

Decided by the owner on 2026-12-08 as proposed, all nine (OQ-082).

| | Decision | Decided, as proposed |
| --- | --- | --- |
| (a) | Where the declared state lives | `platform/cluster/` on `main` of this repository. Argo CD reads it over HTTPS as a public repository, with no key. No second repository |
| (b) | How a new image reaches the declared state | Images are named by the git tree hash of their source folder (`tree-<hash>`). The pull request that changes the source also changes the tag, and the gate refuses a tag that does not match the source (R-065). On `main`, the build workflow builds and pushes that tag after the tests pass. No tool writes to the repository, and no extra component runs on the cluster. See "An image from commit to cluster" |
| (c) | Where images are kept | GitHub's container registry, as public packages of the owner's account: free for public images, and the cluster pulls them with no key. The owner makes each package public once, the first time it is pushed |
| (d) | How the tunnel is configured | A locally managed tunnel: its routes are a file in `platform/cluster/`, so the routes running are the routes in the repository (R-072), and its credentials are one sealed secret. The other choice, a tunnel managed in Cloudflare's dashboard, keeps the routes outside the repository |
| (e) | Public addresses | `health.bok1c4.com` (R-074) and `probe.bok1c4.com` (R-076). One level under the domain, because Cloudflare's free certificate covers `*.bok1c4.com` and not deeper names. Odoo's address comes with C-008 |
| (f) | The sealing key's renewal | Turned off: one key for the life of the cluster, so one backup stays good. The key is replaced at go-live, when every sealed key is replaced anyway (R-081) |
| (g) | Which Grafana key the cluster uses before go-live | The existing development token that already writes telemetry (R-081: development until go-live), so no new key is made now. It is listed in the key record as also held by the cluster |
| (h) | How reachability is recorded and the owner told | Replaced on 2026-12-10 by "Addition: reachability from a Cloudflare Worker" (OQ-097), because GitHub did not run the schedule. As first decided: a scheduled GitHub Actions workflow, as D-032 already does for Railway. Each run checks once and, if that fails, again 2 minutes later; the run fails only when both fail, and GitHub's own e-mail for a failed scheduled run tells the owner. A run's result is its record: the month's reachability is the share of successful runs, read from GitHub's API by the monthly record. This reads "two checks in a row" of R-075 as a check and its retry 2 minutes later, so an outage is reported within about 17 minutes instead of 30 |
| (i) | The domain's mail after the move | Cloudflare Email Routing, free, forwarding to the same destination the registrar forwards to today; set up before the nameservers change (R-073). The owner knows the destination; it is never written here |

## Components

| Component | What it is | Where it is declared | Memory limit |
| --- | --- | --- | --- |
| k3s | The single-node cluster; started at boot by the system | installed once (T-43); flags in `platform/cluster/bootstrap/k3s.md` | outside the limits; covered by the system allowance |
| k3s's own workloads | CoreDNS, metrics-server, local-path storage | bundled with k3s; Traefik and ServiceLB turned off | in the system allowance |
| Argo CD | GitOps controller, server, repo server, Redis; Dex, notifications and ApplicationSet turned off | `bootstrap/argocd/` (installed by hand once), then `apps/argocd.yaml` (manages itself) | 1 GiB in total |
| Sealed Secrets | The controller that turns sealed secrets into keys | `apps/sealed-secrets.yaml` (upstream chart, pinned) | 64 MiB |
| cloudflared | The tunnel; two replicas are not needed on one node, so one | `apps/cloudflared/` (Deployment, ConfigMap of routes, sealed credentials) | 128 MiB |
| Grafana Alloy | Collects metrics, logs and traces and sends them to the store | `apps/alloy/` (upstream chart, pinned, with our configuration) | 256 MiB |
| `health` | Go service: the health address | `platform/cmd/health/`, `apps/health/` | 32 MiB |
| `probe` | Go service of stage 1, the sample service | `platform/examples/probe/`, `apps/probe/` | 64 MiB |
| `platformctl cluster check` | Checks the declared state in the gate | `platform/cmd/platformctl`, `platform/internal/clustercheck` | CI only |
| `images` workflow | Builds and pushes images on `main` after tests | `.github/workflows/images.yml` | CI only |
| `reachability` workflow | Checks the health address every 15 minutes | `.github/workflows/reachability.yml` | CI only |
| Reserved: Odoo and its Postgres | Added with C-008 (R-077 to R-079) | later | 3 GiB reserved |
| Reserved: Chaos Mesh | Added with G-10 | later | 512 MiB reserved |

### Capacity (R-069)

| | Memory limits |
| --- | --- |
| System allowance (k3s itself and its bundled workloads) | 1.5 GiB, a starting figure, corrected in `cluster.yaml` from the cluster's own use measured at T-50 (T-53) |
| Argo CD | 1 GiB |
| Sealed Secrets, cloudflared, Alloy, health, probe | 0.6 GiB |
| Reserved for Odoo with Postgres, and for Chaos Mesh | 3.5 GiB |
| Total | 6.6 GiB of the 10 GiB first allowed. R-069 is 8 GiB since S-17 (OQ-091), and odoo-copilot now declares about 2 GiB with Odoo threaded, so the reserve shrinks with it; the sum is redone when C-008 exists |

`platform/cluster/cluster.yaml` holds the two limits of R-069 (8 GiB since S-17,
100 GiB) and the system allowance. `platformctl cluster check` adds the
system allowance to the limits of every container it renders and fails
above 8 GiB. Disk: container logs are capped by kubelet flags at 10 MiB
times 3 files per container (well under R-070's 2 GiB); images and
local storage are measured weekly by Alloy and compared with 100 GiB.

## Layout of `platform/cluster/`

```
platform/cluster/
├── cluster.yaml                  limits of R-069, system allowance, public addresses
├── sealed-secrets-cert.pem       the sealing key's public half (not a secret)
├── bootstrap/
│   ├── k3s.md                    the install command's flags and version
│   ├── argocd/                   kustomization of the pinned upstream install, with limits
│   └── root.yaml                 the one Application that points at apps/
└── apps/
    ├── argocd.yaml               Argo CD managing itself
    ├── sealed-secrets.yaml
    ├── cloudflared/              Deployment, routes, sealed credentials
    ├── alloy/                    chart values, sealed Grafana token
    ├── health/                   Deployment, Service, list of demos
    └── probe/                    Deployment, Service
```

Every Application syncs automatically with pruning and self-healing on.
Argo CD polls the repository every 3 minutes, its default; no webhook is
used, because nothing may reach into the cluster. R-064's 10 minutes
leaves room for one missed poll.

## Main flows

### A change to the declared state (R-064, R-065)

1. A pull request changes files under `platform/cluster/`.
2. The gate runs `platformctl cluster check`: it renders every
   Application (charts with their pinned values, kustomizations as they
   are), validates the result against the Kubernetes schemas of the
   pinned k3s version and the charts' own resource definitions, and fails
   on a container without a memory request and limit, an image without a
   fixed tag or with `latest`, a `tree-` tag that does not match its
   source folder, a sum of limits above R-069's, or a public address in
   the cloudflared routes that `cluster.yaml` does not list.
3. The pull request is merged only with the gate passed (D-033).
4. Within 3 minutes Argo CD sees the new commit on `main` and applies it;
   anything removed from the folder is removed from the cluster; anything
   changed by hand is put back.

### An image from commit to cluster (R-076, decision (b))

1. A pull request changes `platform/examples/probe/` and, in the same
   pull request, the tag in `apps/probe/` to `tree-<hash>`, where the hash
   covers the git object ids of every source path `cluster.yaml` lists for
   the image (for the probe: its folder, `lib/go`, `go.mod` and `go.sum`,
   because the image is built from all of them), as `platformctl cluster
   tag probe` prints it. The check prints the expected tag when it is
   wrong. (Refined at T-37 on 2026-12-09: the design first named the
   service's folder alone, which would have kept the tag when only the
   shared library changed.)
2. The gate runs the service's tests and the cluster check.
3. On `main`, the `images` workflow runs the tests again, then builds the
   image and pushes `ghcr.io/<owner>/portfolio-probe:tree-<hash>`. A tag
   that already exists is not pushed again.
4. Argo CD applies the new tag at the same time. Until the image exists,
   the new pod cannot start and the old one keeps serving, because the
   rollout replaces a pod only when its successor is ready. Kubernetes
   keeps retrying the pull, and the new version serves within a few
   minutes of the push; R-076 allows 30.
5. If the tests fail on `main`, no image is pushed and the old version
   keeps serving; Argo CD shows the application as degraded, and the
   owner sees the failed workflow.

### Pinning: what runs cannot change under a name (R-065)

Added at the coordinating session's review on 2026-12-09.

- Another party's image is named by its digest, with its version beside
  it for the reader (`cloudflared:2026.12.0@sha256:...`), or through the
  kustomization's `images:` list where an upstream manifest names it.
  `platformctl cluster check` refuses another party's image without a
  digest. The workspace's own images keep their `tree-` tags (R-076).
- The two upstream manifests, Argo CD's `install.yaml` and Sealed
  Secrets' `controller.yaml`, are kept in the repository beside the
  kustomization that uses them (`upstream/`), downloaded and checked by
  `scripts/cluster-vendor.sh` against a SHA-256 recorded there. The check
  compares them with `platform/cluster/vendor.sha256` on every pull
  request. Neither the gate nor Argo CD fetches code by a tag.
- Redis, which Argo CD's manifest takes from Amazon's public registry, is
  taken from Docker Hub's official image of the same version, by digest.

### A key on the cluster (R-066, R-067, R-081)

1. The sealing key's public half is committed as
   `sealed-secrets-cert.pem`, so a key can be sealed on any machine
   without access to the cluster.
2. The owner seals a key with `kubeseal --cert sealed-secrets-cert.pem`,
   typing or pasting the value into the command themself. A session never
   sees the value; it commits only the sealed output, through a pull
   request.
3. The owner backs up the sealing key once, after the controller first
   starts, with the command the setup notes give, and keeps it outside
   the cluster and the repository. The key record names where, in words
   only the owner understands, never the key.
4. At go-live the cluster's keys are replaced by production keys with the
   rest (key-rotation.md gains a section for the cluster), and the sealing
   key is replaced with them.

### A visitor reaching a demo (R-071, R-072)

The visitor asks for `probe.bok1c4.com`. Cloudflare answers with its
certificate and passes the request through the tunnel to cloudflared in
the cluster, which sends it to the Service the route names. The routes
file lists only `health` and `probe`, and ends with a rule that answers
404 to every other name. The cluster's API and Argo CD's interface have no
route and no Service of a type that opens a port; the owner reaches Argo
CD's interface by forwarding a port with `kubectl` from a machine that can
already administer the cluster.

### The health address (R-074, C-013)

`health` is a Go service with the standard library only. Every 15 seconds
it asks each demo listed in its ConfigMap for that demo's own readiness
address inside the cluster, with a 1-second timeout, and keeps the
answers. A request to `https://health.bok1c4.com/` gets the kept answers
at once, as JSON in the form C-013 will fix, at present proposed as:

```json
{ "version": 1, "checked_at": "2026-12-09T10:00:00Z",
  "demos": { "probe": "ready" } }
```

with `ready` or `not_ready` for each demo, and nothing else. It answers
cross-origin requests from `https://bok1c4.com` only, the site's one
origin as C-006 names it; another consumer's origin is added by
configuration when C-013 names it. When the server or the tunnel is down, Cloudflare answers with an
error of its own, or the request times out; C-013 tells the site to treat
any answer that is not this JSON within 5 seconds as offline.

### Reachability (R-075, decision (h))

`reachability.yml` runs every 15 minutes, behind the switch
`PLATFORM_REACHABILITY_ENABLED` (off until the tunnel works). It requests
the health address with a 5-second limit; if that fails, it waits 2
minutes and tries again; it fails only if both fail. It wakes no Railway
service. The monthly record (R-030) gains the month's share of successful
runs, read from GitHub's API. GitHub may delay scheduled runs at busy
times; a delayed run is still one check.

### Telemetry (R-070)

Alloy runs as one pod with three parts:

- **Metrics**: the kubelet's container metrics and Alloy's own node
  exporter, filtered to an allow-list (memory working set, CPU, restarts,
  disk used by images and local storage, node memory and disk), sent every
  60 seconds. Estimated below 1,000 active series, against R-038's 5,000
  for the whole workspace.
- **Logs**: every pod's logs through the Kubernetes API, labelled with
  namespace, pod and container.
- **Traces**: an OTLP receiver inside the cluster; `health` and `probe`
  send to it, and it forwards to the store's OTLP address.

Alloy's rights are read-only and narrow: it lists nodes, pods and
namespaces, reads `nodes/metrics` and `pods/log`, and scrapes the kubelet
directly. It never has `nodes/proxy`, which would also open the
kubelet's exec and run endpoints to it. kube-system's logs are left out,
because the system components log the node's name and addresses.

Every series, log line and span carries `environment=development` until
go-live and `cluster=home` (R-012). A store that cannot be reached
makes Alloy buffer and drop; the services' own sends follow R-014, as in
stage 1.

### The DNS move (R-073, decision (i))

1. Before: the setup session reads and saves, to a file outside the
   repository, every record of the domain it can find: apex A and AAAA,
   `www`, MX, TXT (SPF), the Vercel verification records, CAA, and any
   name the owner knows of.
2. **Owner**: adds `bok1c4.com` to Cloudflare on the free plan. Cloudflare
   imports the records it finds.
3. The session compares Cloudflare's records with the saved list; the
   owner adds any missing one. Vercel's records are set to "DNS only",
   not proxied, as Vercel asks.
4. **Owner**: turns on Email Routing for the domain with a rule to the
   same destination as today, and verifies the destination address.
5. **Owner**: turns off DNSSEC at the registrar if it is on, then changes
   the nameservers at the registrar to the two Cloudflare names.
6. When Cloudflare shows the domain active, the session checks the site,
   `www`, and the records against the saved list, and the owner sends a
   test message to the domain's address and confirms it arrived.
7. Only then are the tunnel's names added.

The site's uptime check (D-032) runs throughout and should record no
outage.

## Task breakdown

Part A can be done today or tomorrow from any machine, through pull
requests, because it needs neither the cluster nor any key. Part B needs
the owner on dashboards. Part C runs on the home server in the setup
session. **Owner** marks a step that needs the owner's own hands: an
account, a key, a registrar setting, or a command that needs the
machine's administrator rights. The session shows each such command and
the owner runs it.

### Part A: in the repository

| Task | What | Proves | Depends on |
| --- | --- | --- | --- |
| T-33 | `platform/cluster/` as laid out above, every version read from its release page and pinned; `bootstrap/k3s.md`; limits on every container | R-064, R-069 | none |
| T-34 | `platformctl cluster check` and its tests; the gate runs it on pull requests that touch `platform/cluster/` or a source folder with an image | R-065, R-069 | T-33 |
| T-35 | The private-address scan in the gate: added lines only, every changed file, skipping test files and lines marked `private-address-ok`; its tests | R-082 | none |
| T-36 | `health` with its tests; C-013 version 0.1 at `platform/contracts/c-013-reachability.md`, sent to `site` through the coordinating session (P-024) | R-074 | none |
| T-37 | The `images` workflow, the `tree-` tag check, Dockerfiles for `health` and `probe` | R-076, R-065 | T-34, T-36 |
| T-38 | The `reachability` workflow, off behind its switch; the reachability figure in the monthly record | R-075 | T-36 |
| T-39 | The key record: the cluster's keys as development, and where the sealing key's backup is kept; a cluster section in key-rotation.md; the owner's checklist gains Group 11, stage 2 | R-081, R-067 | none |

### Part B: the owner, on dashboards

| Task | What | Who |
| --- | --- | --- |
| T-40 | The DNS move, steps 1 to 7 above | **Owner** for steps 2, 4, 5 and the test message; the session reads and compares |
| T-41 | Cloudflare Zero Trust onboarding: a team name, the free plan. If a card is asked for, stop and decide (R-080) | **Owner** |
| T-42 | Make the first image of `health` and `probe` public in GitHub's registry, after T-37's first run | **Owner** |

### Part C: on the home server, in the setup session

| Task | What | Proves | Who |
| --- | --- | --- | --- |
| T-43 | Check free memory and disk against `cluster.yaml` and record only whether each fits: "fits" or "short" (R-069). The measured figures stay in the chat, never in a file, commit or pull request (R-082). Stop if either is short | R-069, R-082 | session |
| T-44 | Install k3s at the pinned version with the flags of `bootstrap/k3s.md`; make the cluster's admin file readable by the owner's user; check one node, ready | R-063 | **Owner** runs the install command; session checks |
| T-45 | Install Argo CD from `bootstrap/argocd/` and apply `bootstrap/root.yaml`; wait for every Application to be synced and healthy, except those waiting for keys | R-064 | session |
| T-46 | Fetch the sealing key's public half into `sealed-secrets-cert.pem` (pull request); check that key renewal is off, as T-33's chart values set it | R-066 | session |
| T-47 | Back up the sealing key | R-067 | **Owner**, with the command the session shows |
| T-48 | Create the tunnel with `cloudflared tunnel login` and `cloudflared tunnel create`, which writes a credentials file; seal it, and seal the Grafana development token; route `health` and `probe` to the tunnel in Cloudflare's DNS | R-071, R-070 | **Owner** runs the commands and seals; session commits the sealed files and the tunnel's ID (not a secret) through a pull request |
| T-49 | After the merge: both public addresses answer; with cloudflared scaled to 0 they do not; the cluster's API and Argo CD have no public address | R-071, R-072, R-074, R-076 | session |
| T-50 | Telemetry in the store within 5 minutes, labelled; count of active series; a change to `probe` merged and served within 30 minutes | R-070, R-076 | session |
| T-51 | Drills: restart the server and time the return to ready (R-063); change a workload by hand and see it undone (R-064); wipe the cluster, reinstall, restore the sealing key, re-bootstrap, time it (R-067, R-068). Each recorded in CHANGELOG.md | R-063, R-064, R-067, R-068 | **Owner** for the restart and the reinstall commands; session checks and times |
| T-52 | Turn `PLATFORM_REACHABILITY_ENABLED` on; see one failed run e-mailed by stopping cloudflared for 20 minutes | R-075 | **Owner** sets the variable; session checks |
| T-53 | Correct the system allowance in `cluster.yaml` from what T-50 measured; traceability table; STATUS.md | R-069 | session |

Later, not part of this setup: T-54, the Odoo demo with a database per
project from C-008 (R-077 to R-079), designed as an addition to this file
once C-008 exists.

## How each requirement is met

| Requirement | Met by |
| --- | --- |
| R-063 | k3s started at boot; every workload a Deployment; drill T-51 |
| R-064 | Argo CD with automatic sync, pruning and self-healing; root Application; T-45, T-51 |
| R-065 | `platformctl cluster check` in the gate, T-34 |
| R-066 | Sealed Secrets; the key scans of R-040 already run on every pull request |
| R-067 | Backup by the owner, T-47; restore in drill T-51; key record T-39 |
| R-068 | `bootstrap/` and the owner steps marked here; drill T-51 |
| R-069 | `cluster.yaml`, the sum in the check, T-43 (fits or short only), weekly figures of the cluster's own use from Alloy |
| R-070 | Alloy, T-50; kubelet log flags; R-038 in the monthly record |
| R-071, R-072 | cloudflared with routes in the repository and a final 404 rule; no Service that opens a port; T-49 |
| R-073 | The DNS move, T-40 |
| R-074 | `health`, C-013, T-36, T-49 |
| R-075 | `reachability` workflow, T-38, T-52 |
| R-076 | `probe`, the `images` workflow, tree-hash tags, T-37, T-50 |
| R-077 to R-079 | T-54, after C-008 |
| R-080 | Cloudflare free plan, GitHub's registry for public images, Grafana's free plan; the monthly record lists each at 0 |
| R-081 | Development keys only, listed in the key record; the go-live section of key-rotation.md |
| R-082 | The private-address scan, T-35; the health answer's fixed fields; this file's rule on what it says |

## Test strategy

- Go unit tests for `health` (answers, timeouts, cross-origin rule, no
  field beyond C-013) and for `cluster check` (each refusal, on small
  fixture folders), named after the requirement as platform's tests are.
- The scan of T-35 tested on fixture diffs.
- What only the real cluster can show is checked by the session in Part C
  and recorded: R-063, R-064, R-067, R-068, R-071 to R-073, R-076.

## Risks

| Risk | What is done about it |
| --- | --- |
| A key typed into a session by mistake | The session never asks for a value; sealing is the owner's step with the public half of the key, offline |
| The sealing key lost | Backup at T-47, restore shown at T-51; worst case, the owner seals every key again |
| The home server off for a long time | The site shows the offline state (D-036); the owner is e-mailed; nothing else depends on the cluster |
| Telemetry over the free plan after the trial ends on 2026-12-17 | Metrics allow-list; series counted at T-50 and monthly |
| Mail lost during the DNS move | Email Routing set up before the nameservers change; test message at step 6 |
| A component's upstream manifest changes memory needs | Limits are ours, set in our values; the check refuses a container without them |
| Scheduled GitHub runs delayed or skipped | Accepted; a missing run is not counted as a check |
| GitHub stops scheduled workflows in a repository with no activity for 60 days | Not expected while work goes on; noted in the owner's checklist |


## Addition: reachability from a Cloudflare Worker (R-075, OQ-097)

Approved 2026-12-10 by the owner in chat ("Approve, build it"), with the three choices of "What the owner decides" as proposed. R-075 is unchanged. Refined at review before merge, the same day: one try per check and the alert at the second failed check in a row, instead of a retry inside the run (see "What it is").

### Why

Decision (h) chose a scheduled GitHub Actions workflow. At T-52 its alert
worked when started by hand, but GitHub did not run the schedule: one
scheduled start in the 40 hours after the workflow reached `main`, and
none in the hours after the switch was turned on (OQ-097). R-075 asks for
a check every 15 minutes and an alert the same hour, "by a means that
needs no new account", which rules out an outside monitor. Cloudflare's
cron triggers run on time, on the account already in use, at no cost.

### What it is

One Worker, `reachability`, in `platform/reachability/` (TypeScript, as
the count store Worker), with:

- **A cron trigger every 15 minutes.** Each run asks
  `https://health.bok1c4.com/` once, with a 5-second limit, and checks
  C-013's JSON (`version` 1, `demos` an object). One run is one check; no
  run waits. R-075's "two checks in a row" is read literally: the owner is
  told when two consecutive checks fail, so at most about 30 minutes after
  an outage begins, within the hour. (Decision (h)'s try and retry 2
  minutes later worked around GitHub's schedule and is not needed here;
  it would also have made each run wait, which a scheduled Worker on the
  free plan should not rely on.)
- **A D1 database, `reachability`,** with two tables: one row per check
  (the time, reachable or not, the HTTP status or the error kind), about
  3,000 rows a month, far inside D1's free plan; and one row of state:
  what the owner was last told, since when, and how many checks in a row
  have failed.
- **Mail through Email Routing.** The Worker's `send_email` binding sends
  from `reachability@bok1c4.com` to the owner's verified address. The
  address is a Worker secret (`ALERT_TO`) that the owner sets, so it is
  never written in the repository (R-082): the binding is declared in
  `wrangler.toml` with no destination address, and a test fails if that
  file names any address but the sender. One mail at the second failed
  check in a row while the state was "up", and one when it is reachable
  again; nothing in between, so a long outage sends two mails,
  not one every 15 minutes. The mail says only the time, the state and
  how long it lasted: nothing about the home server.
- **A read address for the record,** `GET /month?m=YYYY-MM`, answering
  the month's count of checks and of reachable ones as JSON. It is
  read-only, answers counts only, and is cached for 5 minutes, so it
  cannot be used to load the database; it holds no secret and nothing
  about the server; the monthly record (R-030) reads
  it to compute the month's share, and G-6 may publish it.
- **The switch.** The Worker checks and records always, but mails only
  while its variable `ALERTS` is `on`, set in `wrangler.toml` (so turning
  it on or off is a pull request).

It wakes no Railway service (R-026): it calls only the health address.

### Deploy and keys

- Deployed by a new `gate` job, `cloudflare-reachability`, on a push to
  `main` that changes `platform/reachability/`, with the same Cloudflare
  deploy token as `cloudflare-dev` (the development key, R-081), and run
  only behind `PLATFORM_REACHABILITY_ENABLED`, which is on already. It
  creates the tables from `platform/reachability/schema.sql`, as the
  count store's job does. Whether that token may also create the D1
  database and use Email Routing's binding is checked when it is built;
  if not, the owner creates the database by hand (one step) or widens the
  token, the owner's decision at the time.
- The job is one of the needs of `gate`, which accepts each need as
  succeeded or skipped: on pull requests and on pushes that do not touch
  `platform/reachability/` it is skipped and `gate` passes. On a push to
  `main` that does touch it, a failed Worker deploy fails `gate` for that
  commit, which also holds back a deploy waiting on the same commit's
  checks. That is accepted: such commits are platform's own.
- The only secret is `ALERT_TO`, set once by the owner in Cloudflare's
  dashboard (typed by the owner, never seen by a session).

### What happens to the GitHub workflow

`reachability.yml` keeps only `workflow_dispatch`: a check anyone with
access can start by hand. Its schedule is removed, so a delayed or missing
GitHub run never looks like a check. The monthly record reads the Worker,
not GitHub's runs.

### Tasks

| Task | What | Proves | Who |
| --- | --- | --- | --- |
| T-56 | The Worker, its schema and its tests (`TestR075...` in vitest): each check is one try, recorded; one failure alone sends no mail; one mail at the second failure in a row and one when it answers again, none while the state holds; no mail while `ALERTS` is not `on`; `/month` counts; nothing but the health address is requested | R-075, R-026, R-082 | session |
| T-57 | The `cloudflare-reachability` job in `gate`, its test in `internal/gateworkflow`, and `reachability.yml` reduced to `workflow_dispatch` | R-075 | session |
| T-58 | The owner sets `ALERT_TO`; the D1 database exists; the key record notes the Worker uses the development deploy token | R-075, R-081 | **Owner** for the secret (and the database, if the token cannot) |
| T-59 | Drill: stop cloudflared through a pull request, receive one "down" mail within the hour and one "up" mail after the restore, and no others; checks recorded every 15 minutes | R-075 | **Owner** confirms the mails; session checks the records |
| T-60 | The monthly record reads `/month` | R-075, R-030 | session |

### What the owner decides

1. Approve this addition in place of decision (h), or keep (h).
2. The sender name `reachability@bok1c4.com` (any name on the domain
   works with Email Routing).
3. Keep `reachability.yml` for checks by hand (proposed), or remove it.

## Open questions

OQ-082 in ../OPEN_QUESTIONS.md: the nine decisions above, until approved;
whether the drills of T-51 run on the first day or after the Odoo demo;
C-013's form, to be agreed with `site`.
