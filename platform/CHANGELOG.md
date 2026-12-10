# Changelog: platform

Newest first. Format is described in ../shared/CONVENTIONS.md.

## 2026-12-10

- Added: T-56 and T-57, the reachability Worker (design-stage-2.md,
  "Addition: reachability from a Cloudflare Worker", R-075, OQ-097).
  `platform/reachability/`: a Worker on a 15-minute cron trigger that
  checks the health address once per run, records each check in its own
  D1 database, mails the owner at the second failed check in a row and
  once when it answers again, while `ALERTS` is on (refined at review
  from a retry inside the run, which a scheduled Worker should not wait
  for), and answers `GET /month` for
  the monthly record; 10 tests (`TestR075...`, `TestR026...`,
  `TestR082...`) in Cloudflare's local runtime, run by
  `scripts/test.sh`. The `cloudflare-reachability` job of `gate` deploys
  it with the development deploy token (`deploy-reachability.sh`), and
  deploys nothing while the database id is the placeholder; its checks
  are `TestR075ReachabilityWorkerJob` and
  `TestR075ReachabilityWorkflowIsByHandOnly`. `reachability.yml` keeps
  only checks started by hand. Not deployed yet: the database and the
  owner's address come with T-58, the owner's.
- Proposed: a design addition for OQ-097, in design-stage-2.md,
  "Addition: reachability from a Cloudflare Worker": a Worker on a
  15-minute cron trigger checks the health address, records each check
  in its own D1 database, mails the owner through Email Routing once on
  going down and once on coming back, and answers each month's counts
  for the monthly record; `reachability.yml` keeps only checks started
  by hand. Tasks T-56 to T-60.
  Decided: the owner, in chat on 2026-12-10 ("Yes, draft it"; then
  "Approve, build it", with the sender `reachability@bok1c4.com` and
  `reachability.yml` kept for checks by hand, as proposed).
- Done: T-53. `cluster.yaml`'s system allowance goes from the starting
  1,536 MiB to 2 GiB: the node's working set less the declared workloads
  peaked at 1,726 MiB in the first hours of metrics, a rebuild included
  (R-069). The traceability table now shows stage 2's requirements as
  met, or partly met with what is left: R-063 (a whole-server restart),
  R-064 (OQ-096), R-069 (the weekly figures) and R-075 (OQ-097).
  OQ-097 gains how rarely GitHub ran the schedule.
  Decided: the owner, in chat on 2026-12-10 ("Yes, do T-53").
- Done in part: T-52. `PLATFORM_REACHABILITY_ENABLED` is on (18:14 UTC),
  and a run started by hand passed. To see the alert, cloudflared was
  stopped through the repository (PR 400; a stop by hand is undone by
  Argo CD within a second): the health address went down at about 18:28,
  a run started by hand at 19:08 failed twice 2 minutes apart, GitHub's
  failure e-mail reached the owner, and cloudflared was restored (PR
  401), the address answering again at 19:15. The outage lasted about 47
  minutes, longer than planned, because GitHub started no scheduled run
  at all (OQ-097), so R-075 is not met yet.
  Decided: the owner, in chat on 2026-12-10 ("Yes, start T-52"; "Yes, run
  the test").
- Done: T-51, the drills (times UTC).
  - R-064, a hand change undone: a declared field of `probe`
    (`PLATFORM_ENVIRONMENT`) changed by hand at 17:54:15 was put back by
    Argo CD's self-heal within about 1 s, `probe.bok1c4.com` answering
    throughout. A setting added by hand that the repository never names
    is not removed (OQ-096).
  - R-063, a restart: the cluster's node was restarted at 17:57:41,
    booted at 17:57:47, and with nothing started by hand every pod was
    ready at 17:58:26 and the health address reported ready at
    17:58:21: about 40 s against 10 minutes. A restart of the whole
    home server, which also starts the node, is not yet drilled (the
    owner's choice); it is done at the next restart the server needs.
  - R-067 and R-068, a wipe and rebuild: from the uninstall at 18:02:15,
    k3s reinstalled with `bootstrap/k3s.md`'s steps, the sealing key
    restored from the owner's backup before anything else, Argo CD and
    `root.yaml` applied; every Application synced and healthy and the
    health address ready at 18:04:53, 2 min 38 s. The sealed secrets
    opened with the restored key (cloudflared and alloy running, no 401),
    and no new key was made. `k3s.md`'s rebuilding section now lists the
    steps in the order used, with how the backup reaches the node.
  The owner asked in chat for the steps marked Owner to be run for them.
  Decided: the owner, in chat on 2026-12-10 ("Yes, start T-51"; "Yes, do
  that"; "Yes, start drill C").
- Added: OQ-096, for the owner: T-51's first drill found that Argo CD
  undoes a hand change to a field the repository declares, but not a
  setting added by hand that it never names (an extra environment
  variable on `probe` stayed 12 minutes, the Application still Synced).
  Proposed: R-064's second criterion narrowed to declared fields, the
  limit written down. Nothing in SPEC.md changed. The added setting was
  removed by hand, and the drill is re-run on a declared field.
  Decided: the owner, in chat on 2026-12-10 ("Yes, do that").
- Done: T-50. The cluster's telemetry reaches the store, labelled
  cluster "home" and development: the workloads' logs (with namespace
  and pod), the traces of `health` and `probe`, and, after the fix to
  `instance` above, the use metrics of the node and of every pod and
  container. Active series: 124, against R-038's 5,000 for the whole
  workspace and the design's estimate of under 1,000. A change to
  `probe` (PR 396, a README line moving its image tag) went from merge
  at 17:23:02 to the new pod serving at 17:27:34 UTC: about 4.5 minutes,
  against R-076's 30. Of that, the `images` workflow took 1 min 49 s
  (tests, build and push, done 17:24:51), Argo CD picked up the commit
  at 17:27:30, and the handover took 5 s, with `probe.bok1c4.com`
  answering 200 at every check (R-070, R-076).
  Decided: the owner, in chat on 2026-12-10 ("Yes, run it"; "Yes, merge
  396").
- Fixed: the cluster's use metrics never reached the store. alloy's
  allow-list dropped the `instance` label, and its converter to OTLP
  refuses every sample without it, so each kubelet scrape was marked
  down. `instance` is now set to the fixed value `kubelet` instead, so
  the node's address still never leaves the cluster (R-070, R-082).
  Found at T-50, where logs and the services' traces were already
  arriving, labelled cluster "home" and development.
- Fixed: alloy's sealed Grafana key. The first sealing held the
  authorization in a form Grafana refused (HTTP 401 on every export). It
  was sealed again from the owner's own header line, parsed on the
  cluster's node, and sealed only after a test request was accepted (HTTP
  204). No value was shown to a session.
- Added: alloy's key, the sealed secret `alloy-grafana`
  (`apps/alloy/sealed-grafana.yaml`), holding a new Grafana Cloud
  development write token, `portfolio-dev-otlp-cluster`, in the key
  record. The existing development token could not be read again, so
  design decision (g)'s reuse became a token of the cluster's own; the
  owner made it and typed it only at the sealing prompt. GitHub's
  development token is unchanged.
  Decided: the owner, in chat on 2026-12-10 (making a new token and
  saving it; "what now?").
- Done: T-49. `health.bok1c4.com` and `probe.bok1c4.com` answer through the
  tunnel (200; health reports probe ready). With cloudflared scaled to 0
  both stopped answering (502, then Cloudflare's 530), and Argo CD's
  self-heal brought it back: both answered 200 again 2.7 s after the
  scale-down (R-071, R-072, R-074, R-076; a first look at R-064's drill).
  Nothing else is public: every Service is ClusterIP, there is no
  ingress or gateway, and no other name under the domain resolves.
  Decided: the owner, in chat on 2026-12-10 ("Yes, finish T-49").
- Done: T-40, the DNS move. `bok1c4.com` is on Cloudflare's Free plan
  with the registrar's records imported unchanged (the site's two records
  "DNS only"), and the nameservers changed at the registrar; Cloudflare
  shows the domain active and the site answered throughout. The
  registrar forwarded no mail (no forwarder was set), so Email Routing
  forwards the domain's mail to the owner's own address (decision (i) as
  the owner chose it); the registrar's unused mail records were replaced
  by Cloudflare's. A test message reached Email Routing and was
  forwarded.
  Decided: the owner, in chat on 2026-12-10 ("Yes, start T-40"; the
  forwarding address chosen in chat; "Yes, switch them").
- Skipped: T-41, Cloudflare Zero Trust. Its Free plan asked for a payment
  method, so it stopped there (R-080). The tunnel did not need it: T-48's
  login, tunnel creation and routes all worked without a Zero Trust team.
  Decided: the owner, in chat on 2026-12-10 ("Yes, skip it").
- Added: T-48, the locally managed tunnel `portfolio-home`
  (9997cc24-b508-4910-b7b0-c0db5924654a) with `health.bok1c4.com` and
  `probe.bok1c4.com` routed to it, created with cloudflared 2026.12.0;
  its credentials sealed with kubeseal 0.41.2 as
  `apps/cloudflared/sealed-credentials.yaml`, and its ID in
  `apps/cloudflared/config.yaml`. The Grafana development token was not
  sealed: it is not kept anywhere the owner can read it again, so alloy
  waits for a new token, the owner's decision.
- Done: T-47, the sealing key backed up on 2026-12-10, outside the
  cluster and the repository; the cluster keeps no copy. The key record
  says only that and the date (R-067, OQ-089); where it is kept is not
  written. The steps were run at the owner's request in chat.
  Decided: the owner, in chat on 2026-12-10 ("Yes, start T-47"; "Yes, I
  allowed it").
- Fixed on the cluster: the argocd Application's sync from before PR 387
  kept retrying client-side and failing on the ApplicationSet CRD's
  annotation; it was ended once by hand (terminated, as `argocd app
  terminate-op` does). The argocd Application is synced and healthy at
  b766489 with `ServerSideApply=true`. A server-side sync of that CRD is
  not proven yet: none has run, because nothing has changed since.
  Decided: the owner, in chat on 2026-12-10 ("Yes, end it").
- Done: T-43 again, after room was freed: memory "fits", disk "fits"
  (OQ-091). The figures stay in chat (R-082).
- Done: T-44, k3s v1.37.3+k3s1 installed with `bootstrap/k3s.md`'s
  configuration, the installer's SHA-256 checked first: one node, Ready;
  traefik and servicelb absent; secrets encryption on; the admin file
  readable by the owner's user only. The steps marked Owner were run at
  the owner's request in chat on 2026-12-10.
  Decided: the owner, in chat on 2026-12-10 ("Yes, start T-44").
- Done: T-45, Argo CD v3.6.4 from `bootstrap/argocd/` (vendored files
  checked against `vendor.sha256`) and `bootstrap/root.yaml`, from main at
  82de503. root, argocd, sealed-secrets, health and probe are synced and
  healthy; alloy and cloudflared are synced and wait for their sealed keys
  (T-48). Memory "fits".
  Decided: the owner, in chat on 2026-12-10 ("Yes, start T-45").
- Fixed: `bootstrap/argocd/kustomization.yaml` says to install with
  `kubectl apply -k --server-side --force-conflicts`: a client-side apply
  is refused, because the ApplicationSet CRD is too large for the
  last-applied annotation (seen in T-45). `apps/argocd.yaml` gains
  `ServerSideApply=true`, so Argo CD's own syncs of that CRD are not
  refused the same way when it changes.
- Added: T-46, `cluster/sealed-secrets-cert.pem`, the sealing key's public
  half, read from the controller's own `/v1/cert.pem` without reading any
  Secret (SHA-256 fingerprint 3A:CA:DE:BE:...:B1:34:3F:EC, valid to
  2036-12-07). Key renewal is off (`--key-renew-period=0`) and the cluster
  has one sealing key (R-066). T-47, its backup, is the owner's.
  Decided: the owner, in chat on 2026-12-10 ("yes").
- Changed: `bootstrap/k3s.md` gains "Where it runs": what the
  cluster's node needs (starts on boot, a stable address, outbound
  internet, nothing inbound), after the owner decided where it runs, in
  chat (OQ-091). Nothing about the machine is written (R-082).
  Decided: the owner, in chat on 2026-12-10 ("yes").
- Confirmed: a JSON-schema answer with an image, inside a question:
  the invoice page came back as plain JSON with every field right, for
  16 units (OQ-094, C009-6, confirm run 48444196362).
- Checked: T-43 for 8 GiB, read-only on the home server: memory "short"
  as the machine runs today, disk "fits" (OQ-091). Nothing installed;
  T-44 waits for the owner.

## 2026-12-09

- Added: OQ-095 and ADR-0011: a project with two services keeps one
  C-001 description per service, for `doc-intake`'s review app and
  backend. Nothing changed in C-001 or the tool yet.
  Decided: the owner, in chat on 2026-12-09 ("Accept ADR-0011").
- Changed: spec amendment S-21, R-001: one project description per
  service (ADR-0011, OQ-095). In effect once every C-001 consumer agrees
  and `evals` changes C-005; nothing built.
  Decided: the owner, in chat on 2026-12-09 ("Approve S-21").
- Confirmed: a full A4 invoice page is read through the library in
  development as a `data:` address (PNG and a degraded JPEG, 16 and 17
  units each); an `https` address is refused with HTTP 400 (OQ-094,
  C009-6, confirm run 48400943053).
- Added: OQ-093, for the owner: a Railway service can serve code whose
  eval run failed and whose release did not run (`api` serves 849fd38
  with d92de7b's `ask-boris` change), with a proposed fix: a project
  counts as touched since its last verified commit, not only since the
  push's `before`. Nothing changed in production. Then, at the owner's
  word ("Yes, draft it"), spec amendment S-19 (new R-085): a version is
  verified for all it carries, and a sentence in R-004, R-005 and R-083.
  Decided: the owner, in chat on 2026-12-09 ("Approve S-19").
- Added: OQ-094 and the `image-check` job of `confirm.yml` with
  `scripts/live_image_check.py` and a synthetic A4 invoice in two forms:
  whether a full scanned page is read through the library (R-055,
  C009-6), for `doc-intake`'s OQ-011 (a). Not run yet.
- Added: design addition "The daily purge (R-084)" in
  docs/design-databases.md and task T-55: the job, its two switches, the
  one key on the one step, 10 and 5 minutes (OQ-092 (f); the install took
  6 to 11 seconds on three runs).
  Decided: the owner, in chat on 2026-12-09 ("Approve, build it").
- Added: task T-55, the job `question-log-purge` in `daily.yml` and
  `TestR084DailyPurgeRunsTheAgreedCommandWithOneKey`; the scheduled
  workflows' check now allows a step to hand its one secret over under
  another name. Off: `PLATFORM_QUESTION_LOG_PURGE_ENABLED` is unset until
  the owner turns it on.
- Changed: spec amendment S-18, new requirement R-084: a daily job runs a
  project's agreed purge command in production with its writer key,
  first `ask-boris`'s question log (its S-72), so that what it promises
  to delete is deleted on a day with no traffic (OQ-092). C-011 version
  1.1: C011-12 and C011-19 allow the daily purge, and the new C011-23
  states the command's settings, exit statuses and output, and asks a
  consumer to set its threshold so that a run up to a day late keeps its
  promise; `ask-boris` agreed to the purge rules and is asked for a
  12-day threshold. Nothing built; the switch stays off until
  `ask-boris`'s purge is on `main` and its release has run.
  Decided: the owner, in chat on 2026-12-09 ("Approve, ask for 12 days").
- Changed: the gate's `evals` job allows 60 minutes and its keyed eval step
  45, up from 40 and 28, for every project. A project's eval command may now
  start what its eval set needs before it runs the harness (evals S-24;
  `odoo-copilot` starts Odoo, up to about 13 minutes cold), and the
  harness's 25 minutes count from its own start (evals R-023), so a cold
  start comes on top of them. A project that starts nothing first still
  stops at the harness's 25. The judge job keeps 40 and 28. Test
  `TestR005EvalStepAllowsAStartBeforeTheHarness` added. Asked for by
  `odoo-copilot` (its OQ-030) through the coordinating session.
  Decided: the owner, in chat on 2026-12-09 ("Yes, raise them").
- Fixed: the count store deploy's last check, that `health` refuses a call
  without the secret or with a wrong one, now asks again while a new Worker
  answers 404 or not at all, as the check with the secret already did. On
  2026-12-08 a new production Worker answered 404 there right after
  answering 200 with the secret, which failed the deploy until a re-run.
  Any other answer, 200 above all, still fails at once (R-006). Two tests
  added.
  Decided: the owner, in chat on 2026-12-09 ("Yes, do it").
- Changed: the brief gains goal G-13, a project's service on the cluster
  when the owner decides so for that project; the first is
  `odoo-copilot`'s backend, with its audit log and index in the cluster's
  Postgres (OQ-090). The non-goal on other projects' backends now needs
  the owner's decision per project; the non-goal on backups covers a
  project's data on the cluster, which a rebuild loses.
  Decided: the owner, in chat on 2026-12-09 ("Approve G-13").
- Changed: spec amendment S-17. R-069's memory limit is 8 GiB, not 10
  GiB: the home server's capacity check answered "short" for 10 GiB, and
  the owner chose to lower the limit and to free room on the home server
  for the cluster (OQ-091). R-067: the key record says only that the
  sealing key's backup exists and its date (OQ-089).
  Decided: the owner, in chat on 2026-12-09 (the recommended option, to
  lower the limit to 8 GiB; "Date only").
- Confirmed: S-14's capacity check records only "fits" or "short", never
  the figures measured on the home server (narrowed at the coordinating
  session's review on 2026-12-08).
  Decided: the owner, in chat on 2026-12-09 ("Yes, fine").
- Added: stage 2's tasks T-38 and T-39 (docs/design-stage-2.md). The
  `reachability` workflow asks `health.bok1c4.com` every 15 minutes, and
  again 2 minutes later if needed, and fails only when both fail (R-075);
  it is off behind `PLATFORM_REACHABILITY_ENABLED` until the tunnel works
  (T-52). The owner's checklist gains Group 13, stage 2, with the owner's
  own steps of Parts B and C (the design called it Group 11, which the
  Neon databases had taken). key-rotation.md gains the cluster's section
  for go-live. Not done yet: the month's reachability in the monthly
  record (R-030), and the cluster's keys in the key record, which are
  listed when the owner creates them at T-47 and T-48. At the coordinating
  session's review: the checklist says the key record records only that
  the sealing key's backup exists and its date (OQ-089, a spec change to
  R-067 proposed); OQ-088 asks how the cluster will wait for a project's
  eval run before deploying it.
- Added: the first part of stage 2's build, Part A of
  `docs/design-stage-2.md` (T-33 to T-37). `cluster/`, the cluster's
  declared state: `cluster.yaml` (capacity, public addresses, images),
  `bootstrap/` (the owner's k3s steps at v1.37.3+k3s1, Argo CD v3.6.4
  without Dex, notifications and ApplicationSet, the root Application)
  and `apps/` (Sealed Secrets v0.41.2 with key renewal off, cloudflared
  2026.12.0 with its routes, Alloy v1.22.0 with a metrics allow-list,
  `health` and `probe`), 1,504 MiB of memory limits in all.
  `cmd/health`, the health address (R-074), and C-013 version 0.1, a
  draft (P-024). `platformctl cluster check`, `cluster tag` and `cluster
  images`, and `platformctl addresses scan`, both run in the gate's
  `checks` job (R-065, R-069, R-072, R-076, R-082), with kubectl and
  kubeconform installed from pinned, checksummed releases. The `images`
  workflow builds and pushes an image when its sources' tag is new
  (R-076). An image's tag covers every source path it is built from, not
  only its own folder (design, "An image from commit to cluster", refined).
  Nothing runs on a cluster yet; the tunnel's ID and the sealed keys come
  at T-48.
- Changed, at the coordinating session's review of that pull request:
  `health` asks the demos with a context that does not end with the
  request, so a client that disconnects cannot mark every demo offline for
  15 seconds (a test proves it); every other party's image is named by
  digest, and `cluster check` refuses one without; Argo CD's and Sealed
  Secrets' manifests are kept in the repository (`upstream/`, checked
  against `cluster/vendor.sha256` by `scripts/cluster-vendor.sh` and the
  check), so nothing is fetched by a tag; Alloy reads the kubelet's
  metrics directly with `nodes/metrics`, never `nodes/proxy`, and leaves
  kube-system's logs out; `health` allows only `https://bok1c4.com`, the
  site's one origin in C-006, and C-013 asks `odoo-copilot` and
  `doc-intake` whether they read it too.

- Changed: `ask-boris`'s Railway service `api` is limited to 500 MB of
  memory and 0.5 vCPU, as the probe is (Railway's lowest steps), down from
  Railway's default of 8 GB and 8 vCPU, so a service that runs away spends
  slowly. Its description budgets 256 MB.
  Decided: the owner, in chat on 2026-12-09 ("lower the api limits like the
  probe").
- Added: `ask-boris`'s Railway service `api` is connected to `main` and
  serves at `https://api-production-88869665.up.railway.app`; its ready
  check answered 200 at 03:17 UTC, from the deploy of 937470a after the
  gate's release had passed. It builds from root folder `/` with
  `/ask-boris/Dockerfile` and the four watch paths, with Wait for CI and
  sleeping on; the daily `railway verify`, started by hand (run
  48219791733), found it matches its plan, which confirms OQ-084's last open
  point. Five settings that are not keys were added beside its four keys
  (`PLATFORM_ENVIRONMENT`, the gateway, count store and telemetry
  addresses, and the telemetry protocol): the list of what to put on
  Railway had named the keys only, so the first deploy crashed at start
  ("the environment is neither development nor production") until they
  were there. The owner's checklist, group 9, now names them.
  Decided: the owner, in chat on 2026-12-09 ("Yes, connect it").
- Added: Railway service `api` in project `optimistic-grace`, production,
  made empty (no repository connected, so nothing deploys) for ask-boris's
  go-live, and its keys: `DATABASE_URL` (ask-boris's production serving
  address), `CLOUDFLARE_GATEWAY_TOKEN`, `COUNT_STORE_SECRET` and
  `OTEL_EXPORTER_OTLP_HEADERS`. The production writer address
  `ASK_BORIS_DATABASE_WRITER_URL_PROD` is in the GitHub production
  environment only; it was on `api` for some minutes before any deploy and
  was deleted there. The database roles were made by `database-setup.sh`,
  run by the owner. Neon leaves `production_pending_providers`.
  Decided: the owner, in chat on 2026-12-09 ("Yes, create it").
- Changed: three production keys of 2026-12-08 got new values, because each
  had been shown once and pasted only into GitHub, so Railway could not get
  the same value. The gateway token was rolled at Cloudflare (same token and
  id, no library change); the Grafana write token is now
  `portfolio-prod-otlp-3` and the count store secret `counts-prod-secret-2`.
  The owner pasted each into GitHub production and Railway `api`. This
  change touches `platform/store/README.md` so `cloudflare-prod` runs on its
  merge and gives the production Worker the new count store secret.
  Decided: the owner, in chat on 2026-12-09 ("yes open them").
- Changed (OQ-087): a change under `.github/` touches `platform`
  alone instead of every project, so a workflow-only merge runs platform's
  tests and the workflow checks, and starts no other project's tests, eval
  run or release. Asked by `ask-boris` at the owner's word: 7 of its 17 eval
  runs on 2026-12-08 came from workflow-only merges and used up
  development's daily share.
  Decided: the owner, in chat on 2026-12-09 ("Accept and merge"), with no
  exception for the eval or release jobs.
- Changed: OQ-086, how `keys check` reads Railway's names and which count as
  keys, accepted as written.
  Decided: the owner, in chat on 2026-12-09 ("Yes, accept and merge").
- Added: `keys check` reads the key names on Railway (design "Keys on the
  hosts", the reader left to T-18; R-006, R-041; OQ-086). `--railway-project`
  and `--railway-environment` with `RAILWAY_API_TOKEN` read each service's
  variable names through Railway's API, values discarded unread; the gate's
  `keys` job uses them on its one keyed step. A name counts as a key when
  the description requires it or the record knows it; the record gains an
  optional `host_name` (the production `GRAFANA_OTLP_TOKEN` is held as
  `OTEL_EXPORTER_OTLP_HEADERS`). Only services that list keys are read, so
  nothing is read until `ask-boris` names its keys. Not yet run on GitHub.
  Decided: the owner, in chat on 2026-12-09 ("Yes, build it").
- Added: the Neon production project `portfolio-prod` (id
  `billowing-night-14234532`): Frankfurt, Postgres 18, database
  `portfolio`, Postgres only, compute fixed at 0.25 CU, made like
  `portfolio-dev` by the platform session in the owner's browser. Its roles
  and keys are made by the setup script when the Railway service `api` is
  created, so the serving address goes straight to Railway.
  Decided: the owner, in chat on 2026-12-09 ("setup neon production and
  everything else that we need").
- Changed: the owner deleted the old Grafana tokens `portfolio-prod-otlp` and
  `portfolio-read` (in chat, "deleted."), the last keys of 2026-12-03 left at
  a provider; the handbook's two Grafana rows are ticked. Not read back by
  the platform session: Grafana's policy list would not load in its browser.
- Changed: go-live switches. The production count store `counts-prod` was
  deployed and verified by `cloudflare-prod` (gate run 48186357822, after
  the development share reset at 00:00 UTC; its first attempt saw a 404 from
  the brand-new Worker on the wrong-secret check and passed when re-run).
  `PLATFORM_MONTHLY_ENABLED` is set to `true`, so the monthly record first
  runs on 2027-01-07 and needs December's figures in `costs/manual.yaml`.
  Decided: the owner, in chat on 2026-12-09 ("run it now"; "Yes, turn it
  on").
- Fixed: `cloudflare-prod` never ran. Its condition used `success()`, which
  GitHub makes false when any job further up the chain was skipped, and
  `evals` hangs below `judge`, skipped until `evals` names its command
  (ADR-0008); the first push after the switch was turned on skipped it (gate
  run 48184285805). The condition now names each need and asks that it
  succeeded; a new workflow check fails any job below `judge` that uses
  `success()`. This change touches `platform/store/`, so its merge runs the
  first production count store deploy.
- Changed: `PLATFORM_STORE_PROD_ENABLED` set to `true`, so the first
  production count store deploy (`cloudflare-prod`, Worker `counts-prod`,
  its tables, limits and gateway route) runs on the merge of this change,
  which touches `platform/store/`. Its daily `purge` reads production too.
  Decided: the owner, in chat on 2026-12-09 ("Yes, set it up").
- Changed: the go-live rotation, the rest. At the owner's word the old
  production keys were deleted at Cloudflare (`portfolio-prod-gateway`,
  `portfolio-prod-edit`, `portfolio-prod-d1`), OpenRouter (`portfolio-prod`)
  and Railway (`portfolio-platform`), with the unused development
  `portfolio-dev-d1` and its GitHub secret; the key record marks the
  development `CLOUDFLARE_D1_TOKEN` replaced with no successor. The two old
  Grafana tokens are left for the owner, whose policy page would not load
  during Grafana's outage. The development keys are not rotated: the
  handbook's go-live list says so, with the one risk named (the development
  Cloudflare edit token covers the whole account).
  Decided: the owner, in chat on 2026-12-09 ("you can delete the unused old
  ones you have my permission"; "we don't need the development ...";
  "skip").

## 2026-12-08

- Changed: the go-live rotation, production set. The owner made six new
  production keys and the first production `COUNT_STORE_SECRET`, from forms
  the platform session filled in, and pasted each straight into the GitHub
  `production` environment (the OpenRouter key into the `portfolio-prod`
  gateway): `portfolio-prod-gateway-2` (AI Gateway Run only),
  `portfolio-prod-edit-2` (now with Workers Scripts Edit),
  `portfolio-prod-2`, `portfolio-prod-otlp-2`, `portfolio-read-2`,
  `portfolio-platform-2`. The production `CLOUDFLARE_D1_TOKEN` secret is
  deleted with no successor. `confirm` run 48178823368 read the new
  gateway token's id (active) and saw the new Railway token answer. The key
  record lists the new keys and marks the old ones replaced; the library's
  `GATEWAY_TOKEN_IDENTIFIERS` gains the production id, so production model
  calls no longer fail closed for want of it. Still to do: deleting the
  old production keys at the providers, the development set, and the
  production count store deploy.
  Decided: the owner, in chat on 2026-12-08 ("start the key rotation
  walk-through"; "Yes, run it" for the confirm run).
- Added: ADR-0010's decision 9, the newest release of a project wins.
  Just before its keyed step, a release (the gate's job and `release.yml`)
  runs `scripts/release-newest.sh`, which fetches `main` with no credential
  and refuses when a newer commit on `main` touches the same project, when
  its commit is not in `main`'s history, or when `main` cannot be fetched
  or compared; both jobs now check out the whole history. Raised in the
  review of pull request 287.
  Decided: the owner, in chat on 2026-12-08 ("Yes, as a follow-up").
- Added: the release step of R-083, built to ADR-0010. C-001's optional
  field `release` (schema, `validate` refuses it on Vercel and with target
  none, example `invalid-vercel-release.yaml`, `valid-railway.yaml` names
  one); `platformctl run release`, which refuses a project that names none;
  `changed` counts a project's `build_paths` as its own paths and the
  `changed` job gives `release_projects`; the gate job `release
  (<project>)` in `production` after `keys`, `evals`, `publish` and the
  count stores, with the production keys and the writer address only, run
  through `scripts/release-step.sh`; `gate` and `deploy` need it, and on a
  push to main `gate` fails when a touched project names `release` and the
  job did not succeed; the hand start `release.yml`, which refuses a commit
  whose `gate` did not pass. The workflow check holds both files to the
  gate's rules and runs the gate's release check on each outcome. The list of
  projects to release is built by `scripts/release-projects.sh`, which
  fails closed; found in review by the coordinating session: the first
  version built it in a pipeline that, under GitHub's `bash -e` without
  pipefail, gave `[]` and passed when a description could not be asked. Not yet
  run on GitHub; no project names `release` yet. The field takes effect
  once `evals`, `ask-boris` and `site` agree.
  Decided: the owner, in chat on 2026-12-08 ("Accept ADR-0010").
- Changed: ADR-0010 accepted: the release job of R-083 (OQ-085). The
  C-001 field `release` takes effect once `evals`, `ask-boris` and `site`
  agree.
  Decided: the owner, in chat on 2026-12-08 ("Accept ADR-0010").
- Added: ADR-0010, Proposed: the design of R-083. A gate job
  `release (<project>)` in `production` runs a project's release command
  after its eval run and the key check passed, with the production keys and
  its writer address; `gate` fails when a touched project names `release`
  and the job did not succeed, so Railway holds the version back; a hand
  start `release.yml` for a first deploy; `changed` counts `build_paths`;
  C-001 gains the optional field `release`. For the owner's acceptance.
- Changed: SPEC.md, amendment S-16: new requirement R-083, a project's
  release command runs once per version after its tests and eval run
  passed and before it serves, and the version is not deployed unless it
  succeeded; its model calls count in production's share, each project
  capping its own run (OQ-085 (b), option 1). Traceability row added.
  Decided: the owner, in chat on 2026-12-08 ("Approve S-16, option 1").
- Added: OQ-085, proposed spec amendment S-16 (new R-083): a project's
  release command, its production migration and index update, runs once
  per version after its tests and eval run passed and before it serves, and
  the version is not deployed unless it succeeded. With it, a proposed
  optional C-001 field `release` and a question for the owner on whether
  its model calls may use production's share. Answers OQ-064 (l) and
  `ask-boris` OQ-043. Drafted at the owner's word ("Yes, start both");
  nothing is built until the owner approves S-16.
- Changed: the `confirm` workflow no longer reads `CLOUDFLARE_D1_TOKEN`,
  so both D1 tokens can be deleted at go-live without a replacement
  (ADR-0006; docs/key-rotation.md). `confirm.sh`'s D1 checks and
  `confirm-usage.sh`'s analytics questions use the edit token, which holds
  D1 Edit. Added the input `production_token_id` and its job
  `production-token-id` (`scripts/confirm-token-id.sh`): one read-only
  token-verify call with the production gateway token alone, printing the
  token's id for the key record and the library. It reads a production key,
  so it is started only at the owner's word. Not yet run on GitHub.
  Decided: the owner, in chat on 2026-12-08 ("Yes, start both"), on the
  go-live walk-through.
- Removed: the gate's stand-in job `tests (evals harness)`, as ADR-0008
  item 7 says, now that `evals/platform.yaml` is on `main` and the `tests`
  matrix runs `evals`' tests. Its row in the design's job table goes too;
  the workflow check now holds that no job runs the harness's tests by
  itself.
- Added: the optional C-001 field `build_paths` (ADR-0009; OQ-084), for a
  Railway service built from the repository's root. `platformctl validate`
  accepts it on Railway only, refuses `.` and `..` parts, and checks that
  each path and `<project>/Dockerfile` exist; `railway plan` gives such a
  service root folder `/`, Dockerfile path `<project>/Dockerfile` and watch
  paths its folder and `build_paths`; `railway verify` reads Railway's
  `dockerfilePath` and compares it where the plan knows it. Examples
  `invalid-vercel-build-paths.yaml` and `invalid-build-paths-absolute.yaml`.
  `schema_version` stays 1; agreed by `evals`, `ask-boris` and `site` by
  message on 2026-12-08.
  Decided: the owner, in chat on 2026-12-08 ("Accept ADR-0009").
- Added: OQ-084 and ADR-0009, accepted: a Railway service may be built from the repository's root, declared by a new optional C-001 field `build_paths`, for `ask-boris`'s image (its S-67).
  Decided: the owner, in chat on 2026-12-08 ("Accept ADR-0009").
- Added: the gate's jobs `judge (evals)` and `publish (judge)`, built to
  ADR-0008: the `evals` project's judge measurement
  (`EVALS_KIND=judge_agreement`, the harness installed alone, no database,
  its own concurrency group) and its publication with `--kind
  judge_agreement` run before the other projects' eval jobs; `changed`
  gives `eval_projects`, the projects without `evals`, which the `evals`
  and `publish` matrices take; the `evals` matrix needs both and runs when
  each succeeded or was skipped; `gate` and `deploy` need both. The
  workflow check holds both jobs to the eval and publish jobs' rules and
  checks the order. `judge` is skipped until `evals` has a description that
  names an `evals` command (its T-02 and T-26). Not yet run on GitHub.
- Added: ADR-0008, accepted: a job `judge (evals)` and its `publish (judge)` run the `evals` project's judge measurement before every other project's eval job on the same commit (evals P-010 (5); OQ-083).
  Decided: the owner, in chat on 2026-12-08 ("Accept ADR-0008").
- Changed: the target `none` in C-001, for a project that is tested and
  evaluated in the gate and never deployed (spec amendment S-15 to R-003;
  OQ-083; `evals` P-006 (a)). The schema accepts it; `platformctl validate`
  refuses with it `always_on`, `volumes`, `database`, a memory budget and
  keys; `railway plan` and the deploy leave it out, as they leave out
  every target but Railway. Examples `valid-none.yaml` and
  `invalid-none-memory-budget.yaml`. The gate's `tests (evals)` job is
  renamed `tests (evals harness)` and stands aside once
  `evals/platform.yaml` exists. `schema_version` stays 1; agreed by
  `evals`, `ask-boris` and `site` by message on 2026-12-08.
  Decided: the owner, in chat on 2026-12-08 ("Approve both").
- Added: OQ-083, platform's proposals for two requests of `evals`: `target: none` in C-001 for a project that deploys nothing (spec amendment S-15 to R-003), and a gate job that measures the judge before the other projects' eval runs (design amendment ADR-0008, to be written). Nothing built.
- Added: the design for stage 2, `docs/design-stage-2.md` (OQ-082): k3s
  without its ingress and load balancer; Argo CD managing itself and
  everything else from `platform/cluster/`; sealed secrets with the
  sealing key backed up by the owner and its renewal off; a locally
  managed tunnel with its routes in the repository, at
  `health.bok1c4.com` and `probe.bok1c4.com`; Alloy with a metrics
  allow-list; images in GitHub's registry named by their source folder's
  tree hash; reachability as a scheduled workflow; Email Routing for the
  domain's mail. Tasks T-33 to T-53: in the repository, on dashboards
  and on the home server, with the owner's own steps marked.
  Decided: the owner, in chat on 2026-12-08 ("Approve design"), with the
  nine decisions as proposed.
- Changed: spec amendment S-14 brings stage 2's goals G-8, G-9 and G-11
  into scope with R-063 to R-082 (OQ-081): one cluster that recovers on
  its own; what runs is what `main` says, checked in the gate before it
  is merged; keys sealed in the repository, the sealing key backed up and
  a restore and a rebuild shown once; capacity of 10 GiB of memory limits
  and 100 GiB of disk; telemetry to the one store; reached only through
  the tunnel, with nothing for administration published; the DNS move
  keeping the site and the mail; a health address for the site (C-013)
  and reachability checked every 15 minutes; a sample service end to
  end; the Odoo demo, a database per project and no backup, once C-008
  exists; no cost; development keys on the cluster until go-live; nothing
  about the home server published. Glossary, "Environment" (the cluster
  is development until go-live), scope, interfaces and out of scope
  changed with it. At the coordinating session's review, before merge,
  R-069 and R-082 were narrowed: the capacity check records only "fits"
  or "short", never the figures measured on the home server.
  Decided: the owner, in chat on 2026-12-08 ("Approve S-14").
- Changed: the brief brings stage 2 forward (OQ-080). The home server's
  cluster is set up from 2026-12-09, before `odoo-copilot` is built
  (D-024 to be amended, P-022). G-8 to G-11 reworded: GitOps with sealed
  secrets and the key backed up, telemetry to the stage 1 store, the
  tunnel with the domain's DNS moved to Cloudflare by the owner, one Odoo
  instance with a database per project once C-008 exists, cluster faults
  when `incident-agent` needs them, a server meant to run all the time
  with the offline state for outages. New non-goals: carrying out the DNS
  move, backups of the Odoo data, other projects' backends on the
  cluster (SQ-016), describing the home server. Electricity is outside
  the budget. The memory figure leaves the brief; capacity becomes a
  requirement of the spec.
  Decided: the owner, in chat on 2026-12-08 ("Approve brief").

## 2026-12-07

- Changed: a labelled model call is sent at temperature 0 (spec amendment
  S-13 to R-017; OQ-079, asked for by `ask-boris`). `portfolio_platform.models`
  adds `temperature: 0` beside S-12's switch, and no seed; a named-model
  call is unchanged. Implements C-009 version 1.2, which also warns that
  the hard model may still vary; agreed by `ask-boris` and `evals` by
  message on 2026-12-07. Seen on the real gateway in `confirm` run 47786293268.
  Decided: the owner, in chat on 2026-12-07 ("Approve, build it").
- Changed: `confirm`'s `reasoning_check` input also checks a temperature
  of 0 (OQ-079, asked by `ask-boris`): three answers per model at 0, with
  a seed for granite and gemma, and through the route, each with a short
  hash; the settled reasoning probes of OQ-078 shrink to one call per label
  through the route. Not run yet.
- Changed: a labelled model call asks its model not to reason (spec
  amendment S-12 to R-017; OQ-078). `portfolio_platform.models` sends
  `chat_template_kwargs: {enable_thinking: false}` on every labelled call,
  never OpenRouter's `reasoning` object, which the fallback refuses; a
  named-model call is unchanged. Implements C-009 version 1.1, which says
  so and warns that the fallback still reasons; agreed by `ask-boris` and
  `evals` by message on 2026-12-07. Seen working on the real gateway in
  `confirm` runs 47769283061 and 47770844088.
  Decided: the owner, in chat on 2026-12-07 ("Approve, build it").
- Confirmed (OQ-078, `confirm` run 47769283061): gemma answers a whole
  400-token JSON object with `chat_template_kwargs.enable_thinking` false,
  directly and through the route, at a fifth of the units; granite and
  gpt-oss are unaffected by the switch; flint refuses any `reasoning`
  switch with HTTP 400 and answers whole at 400 tokens as is. The check is
  narrowed to what is left: flint and the route's fallback tier with
  `chat_template_kwargs` alone, every label through the route, flint at 64
  tokens.
  Decided: the owner, in chat on 2026-12-07 ("Yes, merge and run"), for
  the merge and the run.
- Added: the `confirm` input `reasoning_check` (OQ-078): each model of the
  map and the fallback, with a 400-token JSON answer, as is and with
  reasoning turned off (`chat_template_kwargs.enable_thinking` false,
  `reasoning.effort` none), directly and through the route. Not run yet.
  OQ-078 lays out the owner's options for the medium model and the
  fallback spending their output on reasoning.
- Changed: C-009's version line reads 1.0, Active since 2026-12-05,
  instead of "0.6 (draft)": its own "Versioning" makes an Active contract
  `1.0`, as C-011 is. The text of version 0.6 becomes 1.0 with no rule
  changed. Asked for by the coordinating session at the owner's word
  ("Yes, do all three").
- Changed: C-002's version line reads 1.0 instead of "0.2 (draft)", for
  the same reason; the text of version 0.2 becomes 1.0 with no rule
  changed.
  Decided: the owner, in chat on 2026-12-07 ("Yes, add and merge").
- Changed: C-009 version 0.6, agreed by `ask-boris` and `evals` by
  message on 2026-12-07. A named model with an image is refused in both environments
  (C009-7, C009-9; OQ-052 (a), resolved); the library's switch constant
  `NAMED_MODEL_WITH_IMAGE_ALLOWED` and the test that flipped it are
  removed, and the refusal is unchanged. C009-29 allows, in development,
  material the owner has already published beside synthetic data, as
  D-049 does (OQ-061 (h)); R-046's note follows.
  Decided: the owner, in chat on 2026-12-07 ("yea we can reject images,
  why would we process images there is no need. Go with recommended
  options.").
- Changed: the owner's answers to the open list of 2026-12-07. The brief's
  G-6 names each Railway service's highest memory against its budget among
  the published numbers (OQ-029). The gateway token's expected ids stay
  constants in the library (OQ-054 (a)). No sentence added to R-004 now
  (OQ-065 (a)). The monthly and production-store switches go on at
  go-live, and go-live waits until `ask-boris` has a verified judge (D-068)
  and its eval plan reaches stage B (OQ-074; checklist Group 10).
  Decided: the owner, in chat on 2026-12-07 ("Go with recommended
  options").
- Added: the key guide's gaps found by the site session (site P-015, at the owner's request that every key be in the guide). `VERCEL_TOKEN` (`prtf-github-actions`, production, kept in the site's repository `bok1c4/prtf`) in `keys/record.yaml` and in `docs/key-rotation.md`; the Neon development keys `ASK_BORIS_DATABASE_URL_DEV`, `ASK_BORIS_DATABASE_WRITER_URL_DEV` and `NEON_API_KEY` in the handbook's go-live list, its "Where each key lives" and its steps; every switch in its switch table, with its state; and the environment `optimistic-grace / production`, which Railway's GitHub integration made and which holds nothing. With a key recorded, Vercel counts as a provider in use, so the monthly record (`platformctl record`) now asks for its figure too, typed into `costs/manual.yaml` like the others. `platform/.gitignore` added, ignoring Python's bytecode caches.
- Changed: STATUS.md brought up to date (it described the code of 2026-12-04): gates, contracts, what is built, the switches, and what waits on the owner. Documents only.
- Confirmed (T-04): Cloudflare's analytics give Workers AI units, D1,
  Worker and gateway figures per day to the development edit token, and
  refuse the D1 token; GitHub bills no Actions time for this public
  repository (`confirm` run 47735895586; OQ-077). Grafana's usage is
  still to be asked.
  Decided: the owner, in chat on 2026-12-07 ("Yes, both"), for the run.
- Confirmed: the weekly sleep test passes on the real account: the probe
  slept 6 minutes after one request and woke in 1.17 seconds (R-026;
  OQ-074).
- Changed: `PLATFORM_DAILY_ENABLED` and `PLATFORM_WEEKLY_ENABLED` set to
  `true`; the first `daily` run passed on the real accounts (OQ-074).
  Decided: the owner, in chat on 2026-12-07 ("okay lets go with these
  three").
- Added: `scripts/confirm-usage.sh` and the `confirm` job `usage-figures`
  (T-04): read-only questions to Cloudflare's analytics and GitHub about
  how usage can be read by a program. Not run yet (OQ-077).
- Fixed: `platformctl railway sleep-test` read Railway's newest deployment,
  which is often one Railway skipped for a commit outside the probe's watch
  paths; the first weekly run failed on it. It now reads the active
  deployments (OQ-074).
- Changed: C-011 to version 1.0, Active, registered at its location. No
  rule changed; its header and "Pending questions" no longer call settled
  points pending.
  Decided: the owner, in the coordinating session on 2026-12-07 ("Yes,
  approve C-011"), as that session relayed it; `ask-boris` agreed to
  every rule the same day.
- Changed: the gate's `evals` job runs one eval set per project at a time
  (concurrency group `evals-dev-<project>`), so a project's preparation
  never holds two writer connections to the development database
  (C011-14; asked by `ask-boris`).
- Added: the job `database-usage` of `daily.yml` (T-30; R-061): the Neon
  development project's month read through Neon's API every day, with
  development's `NEON_API_KEY`, behind `PLATFORM_DAILY_ENABLED`. The
  scheduled-workflow check now holds each key to the environment it lives
  in.
- Added: eval runs in the gate send telemetry to the Grafana Cloud stack.
  The keyed eval step gets the endpoint, the instance ID and the write
  token, and `scripts/eval-step.sh` builds the Basic header Grafana
  expects, masks it, and drops the raw token before the eval command runs
  (C-002; OQ-072 (a)). Not yet seen sending: no project names an eval
  command.
- Fixed: a test of the Go telemetry library that failed now and then. A
  background flush left by one test could reach the next test's fake
  store; every test now waits for those flushes before it starts and
  before it ends (OQ-076). Tests only; the library is unchanged.
  Decided: the owner, in chat on 2026-12-07 ("Yes, both").
- Confirmed: with Railway's "Wait for CI" on, a failing check on `main`
  stops the deploy and the previous version keeps serving; a later
  successful re-run of the same commit does not deploy it (OQ-076,
  T-03). Seen when `TestR014ShutdownSendsNothing` of the Go telemetry
  library failed once on GitHub's runners; it is recorded as a test that
  fails now and then, not yet fixed.

## 2026-12-06

- Confirmed: `platformctl database usage` reads the Neon development
  project's month through Neon's API on the free plan: 0.06 of 100
  compute-hours, 0.0 MB, within every limit (`confirm` run 47713194709;
  OQ-070).
  Decided: the owner, in chat on 2026-12-06 ("Yes, both"), for the run.
- Added: the Neon API key `portfolio-dev-usage`, scoped to the project
  `portfolio-dev`, created by the platform session in the owner's browser
  and stored by the owner in `development` as `NEON_API_KEY`; listed in
  the key record. A job `neon-usage` of the `confirm` workflow reads the
  project's month with it through `platformctl database usage` (T-26,
  T-30).
  Decided: the owner, in chat on 2026-12-06 ("do it for neon api key ...
  Set that up for me").
- Changed: `config/models.yaml` and the library's `ALLOWED_MODELS` name
  one model development may call by name: `workers-ai/@cf/openai/gpt-oss-120b`,
  the hard label's model, so that `evals` can measure it as its first judge
  (R-054, D-050; evals P-011 (a)). Production still names none. Four tests
  that edited the empty list now edit the list as it is.
  Decided: the owner, in chat on 2026-12-06 ("Yes, add it").
- Added: the `publish` job of `gate.yml` and `scripts/push-eval-results.sh`
  (ADR-0007): one result per eval run on `main` is published to
  `eval-results` by the one job that may write repository contents, with
  no secret, nothing of the project run, and who the run was read from
  GitHub. The `evals` job reads its start time the same way and checks the
  results out read-only as `EVALS_RESULTS_ROOT`. `gate` and `deploy` need
  `publish`. Not yet run on GitHub (OQ-075).
- Decided: ADR-0007: one job of the gate, `publish`, may write the branch
  `eval-results`, with the safeguards the owner allowed in the coordinating
  session (D-073); it supersedes `gate.yml` rule 2 and ADR-0005 for that
  job alone. The branch `eval-results` was created with no shared
  history and one README, and a repository ruleset refuses forced pushes
  and deletion of it; both refusals were tried and seen (OQ-075).
  Decided: the owner, in chat on 2026-12-06 ("Approve, create both").
- Added: `platformctl record`, `internal/monthlyrecord` and
  `costs/manual.yaml` (T-19, second part; R-030, R-032 to R-034, R-049):
  the monthly cost record from the figures the owner types, with
  "not measured" for a missing one, checked against the cost limits, and
  written once to the production count store. Added
  `.github/workflows/monthly.yml`, on the 7th, behind a new switch
  `PLATFORM_MONTHLY_ENABLED` and the production store's switch (OQ-074).
  `platformctl collect` waits for T-04.
- Added: `platformctl purge` (T-19, first part; R-053): the production
  count store's salts, visitor rows and reservations of earlier days are
  deleted through the Worker's `purge` call, and an answer for the wrong
  environment fails. A second job of `daily.yml` runs it, behind the daily
  switch and the production store's switch, so not before go-live
  (OQ-074).
- Agreed: `EVALS_RESULTS_ROOT` names the gate eval job's read-only
  checkout of the results branch, as `evals` proposed (its P-010 (2);
  OQ-072). Only the name; the checkout waits for the results branch and
  the publish job (SQ-019).
- Added: `platformctl railway sleep-test` (T-18, second part; R-026): one
  request to the service, then Railway is read once a minute until the
  service's deployment is `SLEEPING`, at most 12 minutes; a second request
  measures the wake. `.github/workflows/weekly.yml` runs it on Mondays
  behind a new switch `PLATFORM_WEEKLY_ENABLED`, unset (OQ-074). Tested
  with a fake clock and a fake Railway only.
- Added: `platformctl railway verify` and `internal/railwayverify` (T-18,
  first part; R-026, R-027, R-031, R-052): reads the Railway project's
  services, volumes, deploy triggers and usage limits with read-only
  queries and fails on any difference from `railway plan`. Added
  `.github/workflows/daily.yml`, which runs it at 00:05 UTC behind the new
  switch `PLATFORM_DAILY_ENABLED`, unset until the owner turns it on; a
  check in `internal/gateworkflow` holds it to one secret on one step.
  Tested on recorded answers; not yet run on the account (OQ-074).
- Added: `platformctl database usage` and `internal/neonusage` (T-30,
  the part that needs no key; R-061): reads a Neon project's
  compute-hours and storage through Neon's API without connecting to the
  database, and warns on the month's pace, on more than half of a limit,
  and on a compute allowed to grow past 0.25 CU. Tested on recorded
  answers only; the daily job waits for the owner's Neon API key (OQ-070).
- Changed: C-009 to version 0.5. A consumer may read `PLATFORM_ENVIRONMENT`
  to refuse work in the wrong environment, and still none of the library's
  other four variables (C009-2; OQ-073). Asked for by `evals`; `ask-boris`
  agreed by message the same day.
  Decided: the owner, in chat on 2026-12-06 ("Yes, allow reading it").
- Changed: the draft of C-011 to version 0.2, with what the Neon
  development database showed and the design's decisions: two Neon
  projects, Postgres 18 and `vector` 0.8.7, role rights confirmed, where
  each key is kept, the plan's figures at the fixed size, the test
  database's spelling, and protocol-level prepared statements allowed on
  the pooled address (unconfirmed). Still a draft; no name changed
  (OQ-068).
- Changed: the `evals` job of `gate.yml`. It asks whether the project
  names an eval command (`platformctl run evals PROJECT --has-command`,
  new), installs with no key on Python 3.12, and only then runs the
  command in the one step that reads secrets: the library's variables and,
  for `ask-boris`, its two development database addresses under the names
  it reads. The result folder is kept as an artifact. No project names an
  eval command yet, so the keyed step has not run (OQ-072; R-005, R-006).
  Decided: the owner, in chat on 2026-12-06 ("Yes, build it").
- Changed: R-039 by spec amendment S-11. A provider nothing of which
  runs in production yet has development keys only until its production
  keys are made; the key record names it under
  `production_pending_providers`, and no project that needs its key is
  deployed to production until then. `platformctl keys check` and the
  record's schema follow. The record lists the two Neon development keys
  of `ask-boris` (OQ-071).
  Decided: the owner, in chat on 2026-12-06 ("Approve it").
- Changed: a database secret's name in GitHub ends in the environment:
  `ASK_BORIS_DATABASE_URL_DEV`, `ASK_BORIS_DATABASE_WRITER_URL_DEV`. The
  setup script writes those names; the design and the checklist follow.
  The two development secrets exist under those names (OQ-071).
  Decided: the owner, in chat on 2026-12-06 ("Keep the _DEV names").
- Confirmed on Neon: the fixed setup ran for `ask-boris` in development;
  the serving role connects through the pooled address and the writer
  role through the direct one, on Postgres 18.7 with `vector` 0.8.7, and
  every refusal R-058 asks for holds there (OQ-070). The two addresses
  are in the owner's git-ignored secrets file, in no GitHub environment
  yet.
- Fixed: `scripts/database-setup.sql` failed on Neon, where the
  administrator is not a superuser ("must be able to SET ROLE"). It now
  grants itself the right to act as the writer role and changes the
  schema's rights as that role. The tests run as a non-superuser
  administrator and cover a run that stopped half way (OQ-070).
- Added: the Neon development project `portfolio-dev` (Frankfurt,
  Postgres 18, database `portfolio`), with its compute fixed at 0.25 CU,
  made by the platform session in the owner's browser; the owner already
  had a Neon account. Confirmed: the free plan lets the size be fixed
  (OQ-070). The owner's checklist gains Group 11. No role, schema or key
  exists yet.
  Decided: the owner, in chat on 2026-12-06 ("you can use chrome browser
  and manage all of that").
- Added: `scripts/test-database.sh` (T-28; R-060): a Postgres 18 with
  `vector` 0.8.7 from an image named by digest, alive for one command,
  with no key.
- Added: `scripts/database-setup.sh`, `database_setup.py` and
  `database-setup.sql` (T-27, the part that needs no Neon account; R-057,
  R-058, R-059): one project's schema and two roles, safe to run again,
  `--rotate` for new passwords; the addresses go only to the git-ignored
  `keys/LOCAL-SECRETS.txt`. 33 cases in `scripts/database-setup_test.sh`
  run in platform's test command on the throwaway database. Not tried on
  Neon: no account exists (T-26).
- Added: `keys/.gitignore`, so `LOCAL-SECRETS.txt` is ignored in every
  clone and not only in this one.
- Decided: the design for the databases, `docs/design-databases.md`, is
  approved with its six proposals: two Neon projects; development now and
  production at go-live; Frankfurt; a Neon API key scoped to one project
  in each GitHub environment; the production writer key held by the
  index-update job on `main`, built at go-live; no backups (OQ-070).
  Decided: the owner, in chat on 2026-12-06 ("Approve as proposed").
- Added: `docs/design-databases.md`, a draft design for R-057 to R-062:
  two Neon projects, a setup script the owner runs, a throwaway Postgres
  for tests, a daily reading of hours and storage, tasks T-26 to T-32.
  Not approved; nothing is built. The owner's six decisions and what must
  first be tried on Neon are in OQ-070.
  Decided: the owner, in chat on 2026-12-06 ("Yes, start design"), for
  the drafting only.
- Added: OQ-069, two notes for work not started: the publish job must run
  only for a project that names an `evals` command, and a new model in
  `config/models.yaml` fails the gate until `evals` lists its family.
- Corrected: SPEC.md said the database provider was "open again". Neon
  stands, by the owner's word of 2026-12-06 in the coordinating session
  ("Neon stands, merge"), as that session relayed it. No requirement
  changed.
- Changed: the draft of C-011, rule C011-22, worded with `ask-boris` (its
  OQ-061): a deployed service connects for a visitor's request only after
  a model call of that request was answered through C-009, and never when
  a process starts. Still a draft (OQ-068 (k)).
- Changed: SPEC.md gains spec amendment S-10: goal G-12 in scope and
  requirements R-057 to R-062 (a database in each environment, two roles,
  connection details as keys, a real database for tests without a key,
  cost 0 with use measured, a database does not keep a service awake).
  `docs/s-10-databases-draft.md` is removed. Nothing is designed or built.
  Decided: the owner, in chat on 2026-12-06 ("Approve S-10").
- Changed: the drafts of S-10 and C-011, after the coordinating session's
  review: a stranger who asks a public ready check every few minutes can
  use up a Neon database's month. C-011 gains rule C011-22 (no connection
  for a request anyone can repeat without limit) and R-061 gains a daily
  reading and a warning. Still drafts; OQ-068 (k) holds what is left and
  what it asks of `ask-boris` and the owner.
- Added: two drafts for the database, neither approved and nothing built
  against them: `docs/s-10-databases-draft.md`, spec amendment S-10 with
  requirements R-057 to R-062 for goal G-12, and
  `contracts/c-011-database-access.md`, version 0.1 of C-011. SPEC.md is
  unchanged. Open points in OQ-068; P-021 asks for the contract's
  location to be registered and the draft put to `ask-boris`.
  Decided: the owner, in chat on 2026-12-06 ("Yes, draft both"), for the
  drafting only.
- Changed: BRIEF.md gains goal G-12, databases: a project that needs
  Postgres with vector search gets one in development and one in
  production, at a cost of 0, with its connection details as keys named in
  its description (OQ-067 (a), OQ-025). No requirement covers it yet.
  Decided: the owner, in chat on 2026-12-06 ("Approve G-12").
- Decided: the database provider for `ask-boris` and later projects
  (C-011) is Neon, not Supabase (OQ-067; P-020 asks the coordinating
  session to amend D-002 and D-054). Nothing is created at Neon, no
  contract is written and nothing is built: platform's brief has no goal
  for databases yet.
  Decided: the owner, in chat on 2026-12-06 ("Neon, go with it").
- Added: the job `harness-tests` in `gate.yml`, shown as "tests (evals)".
  It runs `sh evals/bin/test.sh` on every pull request and every push to
  `main`, with no key and Python 3.12; the eval, deploy and count store
  jobs and `gate` need it. Until now nothing ran the tests of `evals`,
  which has no project description (OQ-066; R-004, R-005).
  Decided: the owner, in the coordinating session on 2026-12-06 ("Yes,
  tell it"), as relayed by that session.
- Changed: a change to `evals/harness/requirements.lock` counts as
  touching every project with a description, since a project's test
  command may install from it (ask-boris OQ-052; R-004).

## 2026-12-05

- Added: OQ-065, what `ask-boris`'s first project description means for
  the gate and for `platformctl railway plan`: the plan lists its service
  and cannot mark it "not to be created yet", and a project with no
  `evals` line passes the `evals` job. Nothing is changed or built.
- Added: OQ-064, the requests to platform from the approved designs of
  `evals` and `ask-boris`, as reported by the coordinating session. None
  is decided or built; the entry says which need the owner.
- Changed: the status lines of C-001, C-002 and C-009 say Active, as D-069
  decided, and C-009's "Conformance" table says what exists (the library,
  the fake gateway and the test helper). No rule of a contract changed.
- Changed: the probe's CPU limit on Railway, from the plan's default of
  8 vCPU to 0.5 vCPU, the lowest step Railway offers. Set by the platform
  session in the owner's browser; the service redeployed and answers
  (OQ-063 (l)).
  Decided: the owner, in chat on 2026-12-05 ("Yes, lowest step").
- Changed: the probe's memory limit on Railway, from the plan's default
  of 8 GB to 500 MB, the lowest step Railway offers and the nearest to
  the 512 MB of R-027. Set by the platform session in the owner's
  browser; the service redeployed and answers (OQ-063 (l)).
  Decided: the owner, in chat on 2026-12-05 ("Yes, 512 MB").
- Confirmed: Railway's API lets the repository's key read every setting
  T-03 asks about (`confirm` run 47470202186): sleeping, watch paths, root
  folder, Dockerfile path, "Wait for CI", volumes, the usage alert (5 USD)
  and hard limit (10 USD), the service's memory limit (8 GB) and its usage.
  The values read back match `platformctl railway plan`. The `builder`
  field reads `RAILPACK` although the Dockerfile is used (OQ-063 (h)).
  Decided: the owner, in chat on 2026-12-05 ("Yes, start it"), for the run.
- Added: `scripts/confirm-railway.sh` and the job `railway` of the
  `confirm` workflow (T-03), off unless asked for and started by hand from
  `main`. It reads, with read-only queries, what Railway's API shows the
  repository's key: sleeping, watch paths, the memory limit, "Wait for
  CI", volumes, the usage alert and hard limit, usage. It is the one job
  of that workflow that enters `production`, because the Railway key
  exists only there, and it is given that key alone. Not run yet.
- Measured: the probe wakes from sleep in about 1.2 seconds (four wakes),
  against 0.11 to 0.18 seconds when awake, and is asleep after 8 minutes
  20 seconds without a request. Railway's schema, read without a key,
  lists a field for every setting T-03 asks about (OQ-063 (h), (j)).
- Removed: the throwaway `whoami` service used for the header check of
  T-03, deleted from the Railway project at the owner's word. Railway
  showed `probe` as sleeping when idle (OQ-063 (j), (m)).

## 2026-12-04

- Changed: `address_from_headers` reads `X-Real-Ip` for `railway`, the
  header T-03 saw Railway set and overwrite (OQ-063 (e)), and C-009 names
  it (version 0.4, C009-22). A production call for a visitor of a service
  on Railway no longer fails closed for want of a header. Vercel's header
  is still not known; there the helper finds no address. Not seen: a
  caller on IPv6.
  Decided: the owner, in chat on 2026-12-04 ("Yes, write it").
- Added: the first Railway deploy. The sample service `probe` runs in
  the Railway project `optimistic-grace`, region EU West, set as
  `platformctl railway plan` prints, and answers at
  `https://probe-production-f23fc0bd.up.railway.app`. Part of T-03 is
  confirmed with it: "Wait for CI" does not block on a skipped job, and
  Railway sets `X-Real-Ip` to the caller's address and overwrites one a
  caller sends. What was seen and what is still open is OQ-063.
- Added: OQ-062, the further requests to platform from the approved specs
  of `ask-boris` and `evals` (the five points of C-011, a memory budget on
  Railway, the path of daily numbers to the site, what starts an index
  update, the order of the judge's measurement, a failing result-file step
  failing the gate, a project description without a target, a record of
  the model calls of a stretch of work, a limit per run in the library,
  the fake gateway for other projects). None is decided or built.
- Added: OQ-061, the requests to platform from the approved briefs of
  `evals` and `ask-boris` (a judge on the allowed list, the remaining
  share, sampling settings, re-running eval sets, writing a result file,
  a database, the visitor's address header, published material in
  development, a cap per eval run). None is decided or built.
- Changed: proposal P-019 marked Applied. The coordinating session amended
  D-052 in `shared/DECISIONS.md` to name `recursive/flint-v1.1:free`, with
  the rule that only free OpenRouter models are used and that a request
  with an image has no fallback.
- Deployed in development: the fallback `recursive/flint-v1.1:free` and
  the rule that a request with an image has no fallback (S-9). Seen live:
  flint answers through the gateway, and the library's live check passes
  unchanged (OQ-058). Not seen: flint answering through the route.
- Changed: the fallback is `recursive/flint-v1.1:free`, chosen by the owner
  in chat ("Use flint"; OQ-058). It is free, passes the account's
  no-training setting, and does not read images, so a request with an image
  has no fallback: `config/models.yaml` says `fallback_reads_images: false`
  (required by `platformctl validate`); the generated route reads `image`
  first and ends after the image model; the count store Worker and its
  Python fake reserve no OpenRouter request for an image and answer
  `refused: daily` when the Workers AI share cannot cover it; the library
  raises a fault without calling the gateway if a store ever answers tier
  `fallback` for an image; the fake gateway's fallback refuses images.
  `confirm.sh` calls the new model and sends it no image. Built on branch
  `feat/platform-flint-fallback`, not merged.
- Decided: spec amendment S-9 approved by the owner on 2026-12-04 (OQ-060):
  R-019, R-055's second criterion, R-023's first criterion and note and
  the glossary say that the fallback is `recursive/flint-v1.1:free`, a
  free model that does not train on prompts, that it answers only requests
  without an image, and that a request with an image has no fallback: it
  is refused and never sent to a model that cannot read images. The owner
  approved the wording as written ("Approve S-9"). The design and C-009
  (version 0.3: C009-6, C009-11, C009-13, C009-14 and "Conformance";
  `fell_back` is never true for a request with an image) follow it. OQ-060
  quotes the text it replaces. P-019 rewritten to name the new fallback in
  D-052; it is for the coordinating session to apply.
- Found: two free OpenRouter models pass the account's privacy settings
  and return tool calls and JSON-schema answers at a cost of 0:
  `baidu/ernie-5.5-flash-preview:free` and `recursive/flint-v1.1:free`.
  Neither reads images. Which becomes the fallback is the owner's choice
  (OQ-058).
- Fixed: the `confirm` checks cut the OpenRouter account's user id out of
  what they print.
- Found: OpenRouter refuses the free fallback, `particle-ai/particle-1:free`
  (HTTP 404). Its only endpoint trains on request data, which the account's
  privacy setting forbids, as R-045 requires. The fallback path does not
  answer until the owner chooses between another free model, no fallback,
  or allowing such endpoints (OQ-058).
- Changed: the fallback is OpenRouter's free variant,
  `particle-ai/particle-1:free`. The id without the suffix is billed, which
  is why its answers reported a cost (OQ-058 (a)). `platformctl validate`
  now refuses any OpenRouter model whose id does not end in `:free`
  (R-033), so a billed model cannot be configured, rendered or deployed.
- Decided: no model call a visitor or a project causes may cost money; only
  free models are used (the owner in chat, 2026-12-04; OQ-058 (a); P-019
  proposes the wording of D-052).
- Added: a hand-started live check of the model library (`confirm`, input
  `library_check`). Its first run made six calls through the library on the
  real development gateway and count store, and all behaved as specified:
  a text call, a tool call, an image (answered by the image model), an
  embedding, a call inside a question, and a named model refused (OQ-027).
  Not yet seen live: the fallback path and a quota refusal.
- Fixed: the deploy reads a route's elements from `result.version.data`,
  where Cloudflare holds them. The second run of `cloudflare-dev` created,
  versioned and deployed the route `portfolio` on `portfolio-dev` and then
  failed reading it back. Seen with the route live: each label is answered
  by its own model, a request with no metadata is refused (HTTP 500, no
  model), and the image model answers about an image (OQ-027).
- Fixed: the rendered route gives the fallback model node a fallback
  output, leading to the end. Cloudflare refused the route without one on
  the first run of `cloudflare-dev` (HTTP 400, "Required"). The same run
  read the gateway's settings back and wrote the 18 limits into the
  development count store.
- Added: the model configuration and its application (T-16).
  `config/models.yaml` holds the label rules, the model map of D-043 with
  D-052's fallback and D-028's embedding model, the empty allowed list, the
  Workers AI rates from Cloudflare's price list, the shares of D-048, the
  per-visitor limits of S-8, the quota codes, the output-token limits and
  the route's name `portfolio`, each with its source. `platformctl gateway
  render route|limits|gateway dev|prod` renders from it the dynamic route,
  the Worker's `limits` body and the gateway settings to check, byte for
  byte the same each time; `platformctl validate` now checks the file
  (blocked lists, providers in use, rates; the part of T-06 moved here).
  Step 4 of `scripts/deploy-count-store.sh` reads the gateway's settings
  back (authentication on; on production, log collection off), writes the
  limits through the Worker and creates or updates, deploys and reads back
  the route `portfolio`, never touching `by-label`; a second run changes
  nothing. The `cloudflare-*` jobs build platformctl first, and a change to
  the configuration or its rendering code runs them. A Python test keeps
  the library's constants equal to the file. Not yet run against
  Cloudflare; what was interpreted is OQ-059.
- Changed: the model library follows the gateway facts of the second part of
  T-01 (OQ-058 (b), (d), (g); OQ-054 (b)). Who answered is read from the
  header `cf-aig-provider` (when it names a known provider), then from a
  provider prefix in the model name; `cf-aig-step` is no longer read, and an
  answer neither says anything about stays a `ModelFault` with the reservation
  standing. An embedding answer with `usage` missing, null or 0 is accepted
  and settled with the library's own input estimate, which `Embeddings.usage`
  then holds. The key record's entries gain the optional `provider_id` (32
  lowercase hexadecimal characters for a Cloudflare key; schema, Go check and
  tests); the development gateway token's is recorded, the production one's
  has not been read; the library's `GATEWAY_TOKEN_IDENTIFIERS` holds the
  `provider_id` per environment, and a call in an environment with none fails
  closed before anything is sent. `_error_codes` also reads `internalCode`.
  The fake gateway sends `cf-aig-provider` and `cf-aig-model` on routed
  answers only, `cf-aig-step` `0` always, answers embeddings as the real
  gateway does (`prompt_tokens` 0) and can answer in the AI error shape.
  `docs/key-rotation.md` says to read a new gateway token's id with `confirm`.
- Added: the second part of T-01 to the `confirm` checks, and its findings
  (OQ-027, OQ-054, new OQ-058). Seen on the development gateway: the dynamic
  route answers a live request and names who answered in `cf-aig-provider`
  and `cf-aig-model`; embeddings work at `/compat/embeddings`; every model
  of the map and the fallback returns tool calls and JSON-schema answers;
  Workers AI reports `neurons` per answer; Cloudflare's token check returns
  an id, not the token's name. Not seen: branching on our metadata, a
  condition on a fallback output, a quota refusal, an image answer from the
  image model. Found: the fallback model's answers report a cost above zero
  (OQ-058 (a)).
- Added: LLM spans in `portfolio_platform.models` (T-15; C-002 version 0.2, C009-27): every `generate()`, `Question.generate()` and `embed()` call opens one `CLIENT` span in the request's trace through the telemetry helper, on every exit path (answered, fell back, `LimitReached` of each kind, `NoCapacity`, fault, `InvalidCall`), with the attributes of C002-13 and no other. No prompt or answer text, no address or hash, no key, no exception message or event is ever put in a span, in either environment; with telemetry not set up or failing the call is unchanged. Tests in `test_models_spans.py`. The points T-15 had to interpret are OQ-057.
- Added: embeddings, images and the named model in
  `portfolio_platform.models` (T-14; C-009 version 0.2): `embed()` and
  `Embeddings` (always `bge-m3`, no fallback, no label, no visitor, units
  against the Workers AI share), image parts in messages (`image` true in
  `reserve` and in the gateway's metadata, a fixed token estimate per image,
  only `data:image` and `https` addresses), and `generate(model=...)` in
  development for a name on the library's allowed list, refused in
  production. A named model with an image is refused until the owner
  answers OQ-052 (a). The fake gateway answers embeddings and image
  requests. The points T-14 had to
  interpret are OQ-056.
- Added: visitors and questions in `portfolio_platform.models` (T-13; C-009
  version 0.2): `models.question()` and its `Question` (an identifier made
  by the library, calls refused outside the `with` block, `LimitReached`
  with `per_question`, a question's pending give-backs sent before its next
  `reserve`), `NOT_A_VISITOR`, `address_from_headers` (it names no header
  until T-03, so it finds no address), the IPv6 cut to 64 bits, and the
  `visitor` and `question` fields of `reserve`. Production calls now work:
  with neither a question nor `NOT_A_VISITOR` a production call is
  `InvalidCall`, and a visitor's address passed to `generate()` is
  `InvalidCall` in both environments. The fakes' helper may point a
  production configuration at a loopback address over http while the fakes
  run. Named models, images and embeddings (T-14) and LLM spans (T-15) are
  still refused or not built.
- Added: the core of the model library `portfolio_platform.models` (T-12;
  C-009 version 0.2, development calls only): `generate()` with the label
  rules, `reserve` and its tiers, one gateway request through the label
  route, `settle`, `LimitReached`, `NoCapacity` and `ModelFault` with
  `InvalidCall`, failing closed when the count store cannot be reached, the
  `Answer` object, the gateway token's identifier checked against the key
  record, and the count store's environment checked on every answer. Added
  with it: the fake gateway (`portfolio_platform_fakes.gateway`) and the
  helper that starts both fakes for the library (`portfolio_platform_fakes.model_access`).
  Visitors and every production call (T-13), named models, images and
  embeddings (T-14) and LLM spans (T-15) are refused with `InvalidCall`
  until built. The gateway facts it rests on are unconfirmed until T-01.
- Changed: proposal P-018 marked Applied. The coordinating session
  registered C-009 in `shared/CONTRACTS.md` and amended D-047 to the
  questions limit of S-8. T-25 is merged and `counts-dev` runs schema
  version 2; STATUS.md corrected to say so.
- Changed: the count store counts questions (T-25, S-8): schema version 2
  with the table `questions`, `reserve` and `settle` changed, the Python
  fake and the shared examples follow, and the deploy script migrates a
  version 1 database. Merging this deploys it to development.
- Changed: the development count store is deployed. The owner turned on
  `PLATFORM_STORE_DEV_ENABLED`, and the `cloudflare-dev` job of the run on
  `main` for commit 661574b applied the tables, deployed `counts-dev`, set
  its secret and verified it (health 200 for `dev`, schema 1; 401 without
  the secret and with a wrong one). Production is not deployed.
- Decided: the owner approved amendment S-8 to R-022 (with the glossary,
  the note to R-023 and R-056's first and fourth criteria) on 2026-12-04
  (OQ-053): the per-visitor limit counts questions, 10 a day across every
  demo, at most 6 counted calls per question. The owner accepted that one
  visitor can then cause up to about 60 counted calls a day with the
  daily shares still capping everyone. The design (new task T-25 for the
  Worker) and C-009 (`models.question`,
  `LimitReached(limit="per_question")`, rules C009-31 and C009-32) follow
  it. Nothing built is changed.
- Decided: the owner's answers to the points contract C-009 left pending
  (OQ-048 to OQ-051, OQ-052 (b) and (c)), each as proposed. The library
  reads `PLATFORM_GATEWAY_URL`, `PLATFORM_COUNT_STORE_URL` and
  `PLATFORM_ENVIRONMENT`, and with the environment missing or wrong every
  call raises `InvalidCall` and sends nothing (OQ-048);
  `max_output_tokens` defaults to 1,024 with a ceiling of 4,096 in
  configuration, `InvalidCall` above it (OQ-049); the gateway request has
  60 seconds and `settle` 2 seconds (OQ-050); the library never retries,
  and a consumer retries at most once per incoming request after
  `NoCapacity` or a fault, never in a loop, never after `LimitReached` or
  `InvalidCall` (OQ-051); a `visitor_address` that is not an IPv4 or IPv6
  address is `InvalidCall` (OQ-052 (b)); T-01 gains a tool call and a
  JSON-schema answer for each model of the map and the fallback
  (OQ-052 (c)). C-009 is now version 0.2. OQ-052 (a), a named model with
  an image, stays open.
- Added: contract C-009, model access (`platform/contracts/c-009-model-access.md`), proposed for registration (P-018). It is not an interface until the coordinating session registers it.
- Added: the development `COUNT_STORE_SECRET`, in the key record. At the
  owner's word the platform session made it and piped it into the GitHub
  secret without displaying it. `docs/key-rotation.md` gains "Everything to
  replace at go-live", the complete list of keys to delete and make again
  then, this one included. `platform/store/README.md` added.
- Added: the `cloudflare-dev` and `cloudflare-prod` jobs of `gate` and `platform/scripts/deploy-count-store.sh` (T-11, second part). Both are off until the owner sets `PLATFORM_STORE_DEV_ENABLED` or `PLATFORM_STORE_PROD_ENABLED`; nothing is deployed yet.
- Added: the count store Worker (T-11, first part): `platform/store/schema.sql`, the TypeScript Worker and its tests, the Python fake and the shared examples. Not deployed; the deploy jobs and the secret are the second part.
- Decided: the count store is built on the measured Worker timing
  (OQ-047), with Cloudflare's placement setting on and the Railway service
  in a European region; the time from Railway is measured at first deploy.
- Changed: the Worker timing ran (OQ-047). One call with one D1 statement
  took a median of 0.188 seconds from a GitHub runner, above the 0.15 the
  design set and well below the REST API's figures. The account's
  `workers.dev` subdomain is `bok1c4`. The timing script now reads from the
  Worker's address whether its deletion worked.
- Added: the Worker timing of T-02's first step. `confirm` gains an opt-in
  job that deploys a throwaway Worker (`platform/store/measure`) bound to
  the development database, times 20 calls and deletes it
  (`platform/scripts/measure-worker.sh`). Tried locally in Cloudflare's
  runtime; not yet run against Cloudflare. The Worker is named
  `counts-dev-measure`, not `counts-dev` as the design says, so the real
  name is never used by a throwaway.
- Decided: the owner approved the design rewrite for the count-store
  Worker (ADR-0006) on 2026-12-04, including that the Worker computes the
  visitor hash and that a call is refused when the Worker cannot be
  reached.
- Changed: docs/design.md rewritten for ADR-0006 wherever it describes the
  count store or depends on how it is reached: the Worker's calls, two
  Worker calls per model call, atomic batches, its secret, the deploy jobs,
  testing without Cloudflare, free-plan limits, key changes, risks and
  tasks T-02, T-11 to T-13, T-16, T-19 and T-20. No spec change is needed.
  No Worker code exists yet.
- Decided: the current keys are used as they are until go-live; at go-live
  both sets are rotated once (owner). Narrowing the gateway token (OQ-027c)
  moves to that rotation.
- Changed: both telemetry helpers send metrics as running totals (cumulative
  temporality) and a `service.instance.id` per process, as S-7 and C002-10
  require.
- Decided: the owner approved amendment S-7 to R-014 (OQ-040). Metrics are
  sent as running totals, because Grafana Cloud refuses increments; a send
  that fails is still never retried. C-002 rule C002-10 changed to match.
- Decided: the count store is reached through a Worker, one per
  environment (ADR-0006, OQ-046). The first `confirm` run measured a
  quarter to half a second per statement over the REST API and found that
  a D1 token reaches both databases.
- Decided: the gateway token is narrowed to "AI Gateway Run" and tested
  (OQ-027c). The owner replaces the development token first.
- Changed: OQ-045 resolved. Workers AI and OpenRouter both answer through
  `portfolio-dev` by the gateway's compat address with the one gateway
  token.

## 2026-12-03

- Added: the `confirm` workflow and `platform/scripts/confirm.sh`, the first
  part of design tasks T-01, T-02 and T-04. Started by hand, on `main`
  only, with the development keys only; it sends a handful of small
  requests to Cloudflare and Grafana and prints what came back. Not run
  yet. Also: the repository variable `PLATFORM_DEPLOY_ENABLED` is `true`,
  so `keys`, `evals` and `deploy` run on `main`; they are still
  placeholders and read no key.
- Added: both sets of keys. Five development keys and seven production
  keys are stored as GitHub environment secrets, with one OpenRouter key in
  each gateway under the alias `default`. `platform/keys/record.yaml` lists
  their names; `platform/docs/key-rotation.md` is the rotation handbook,
  with the steps click by click. No Vercel token yet.
- Decided: the production keys stay marked as not used in the key record,
  each with a note that its value passed through a chat when it was made and
  that it is replaced before the first production deploy. The owner chose a
  note over marking them used, which would have failed every pull request.
- Changed: the repository is public. The owner made the switch; `main` is
  protected with `gate` as the required check and no bypass, the
  `development` and `production` environments exist and are restricted to
  `main`, secret scanning with push protection is on, workflows from outside
  contributors need approval, and the workflow token is read-only. A direct
  push to `main` was tested and refused.
- Changed: proposals P-015, P-016 and P-017 marked Applied; the
  coordinating session recorded the contract locations and both
  recreations of the repository in shared/. No proposal is open.
- Changed: the repository was recreated a second time, at the owner's word,
  with the home server details replaced by their trimmed wording in every
  commit (OQ-044). The previous repository is
  `bok1c4/portfolio-workspace-archive-2`, private. Every commit identifier
  changed again; pull request numbers start again at 1.
- Added: proposal P-017.
- Decided: the owner approved shortening one constraint in the approved
  BRIEF.md: the description of the laptop keeps its memory and disk and
  drops how it is connected (OQ-043).
- Decided: the owner answered OQ-043: the home equipment details in
  `shared/` are trimmed before going public. Passed to the coordinating
  session. The owner also answered OQ-044: the history is cleaned of them too,
  as the last step before going public. Not done yet.
- Added: build tasks T-17 (in part) and T-08 on a branch: the `gate`
  workflow with its key scan, a weekly scan of every branch and tag,
  `platformctl changed` and `run tests|evals`, and the sample service
  `examples/probe` with platform's own project description. The jobs that
  need keys are present but switched off.
- Fixed: the masking tests no longer use a real public address.
- Decided: the owner answered OQ-042: the personal email address is taken
  out of the history by moving to a new repository.
- Changed: the repository was recreated. The original is now
  `bok1c4/portfolio-workspace-archive`, private; the new
  `bok1c4/portfolio-workspace` holds the same history with the owner's
  GitHub no-reply address on every commit. Every commit identifier
  changed. Pull requests 1 to 21 exist only in the archive.
- Added: OQ-043 (home equipment details in `shared/`) and proposal P-016.
- Added: docs/public-readiness-report.md (task T-00): every branch, tag and
  pull-request ref scanned before the repository goes public. No key or
  secret found. The owner's email address is in the metadata of 112
  commits; OQ-042 puts the choice to the owner.
- Changed: proposals P-002 to P-014 marked Applied, after the coordinating
  session's pull request 10 was merged at the owner's word. Platform may
  now write in `.github/` (D-055).
- Added: facts read from Grafana Cloud's own pages into the owner's
  checklist: the plan is Cloud Free with no card on file, in a trial with
  unlimited usage until 2026-12-17; the stack's instance ID and OTLP
  endpoint. Nothing was changed there and no token was created.
- Added: Grafana Cloud and OpenRouter accounts, created through the owner's
  GitHub sign-in in the owner's browser at the owner's instruction; the
  owner agreed to both providers' terms in chat first.
- Changed: on OpenRouter, "Allow free endpoints that train on request data"
  turned off (D-043, R-045) and the Google switch turned on so that AI
  Studio endpoints are disabled (OQ-024), both at the owner's instruction.
- Added: on Cloudflare, the production gateway `portfolio-prod` with logging
  off and the D1 databases `counts-dev` and `counts-prod`, created in the
  owner's browser at the owner's instruction. Their identifiers are in
  docs/owner-checklist.md. No token or key was created.
- Decided: the owner answered OQ-041: Cloudflare's "Unified Billing for
  third-party providers", on by default, is turned off on both gateways.
  Done and read back the same day.
- Decided: the owner approved amendment S-6 to R-039 (OQ-039): a provider
  whose services exist only in production has production keys only and is
  named so in the key record.
- Changed: Railway's compute usage alert set to 5 USD and hard limit to 10
  USD, in the owner's browser at the owner's instruction. The owner first
  asked for 4.50 and 5; Railway refuses an alert below 5 USD, and the owner
  then chose 5 and 10, as in OQ-017.
- Changed: STATUS.md and the traceability table brought up to date after
  pull requests 11 to 15 were merged.
- Added: build tasks T-06 (`platformctl validate` and `railway plan`), T-07
  (key record and `platformctl keys check`), T-09 (Python telemetry helper
  and fake OTLP receiver) and T-10 (Go telemetry helper), each on its own
  branch, not yet merged.
- Fixed: eleven defects an independent review found in the Python telemetry
  helper before it was proposed for merging, among them metrics sent again
  after being dropped, the one second limit not holding for async services
  under load, and packets sent after a request when a name lookup was slow.
  The Go helper was built with the same corrections.
- Fixed: defects an independent review found in the Go telemetry helper
  before merging, among them every response waiting for the telemetry
  flush, a proxy setting that could receive the store's token, and visitor
  addresses escaping in another spelling or when flushes overlapped. Six of
  them existed in the Python helper too and are fixed there.
- Added: OQ-039 (wording of R-039 for providers with production keys only)
  and OQ-040 (whether Grafana Cloud stores delta metrics; unconfirmed).
- Changed: STATUS.md and the traceability table brought up to date after
  pull requests 5 to 9 were merged.
- Decided: the owner answered OQ-036 (confirmation tasks run in CI with the
  development environment's secrets, after the repository is public),
  OQ-037 (Railway-only settings are refused on Vercel too; a memory budget
  there is ignored) and OQ-038 (a fourth outcome, failed, in R-051).
- Changed: SPEC.md amended with S-4 (R-051) and S-5 (R-003), approved by
  the owner. docs/design.md: T-01 to T-04 wait for T-00, the environments
  and P-007.
- Added: build tasks T-24 (owner's setup checklist), T-21 (data register
  and its check, R-047), T-05a (schema of C-001 with examples) and T-05b
  (telemetry contract C-002), each on its own branch, not yet merged.
- Added: OQ-036 to OQ-038, raised by those tasks, and proposal P-015.
- Changed: docs/design.md: T-08, T-22 and T-24 moved from Haiku to Sonnet
  with the owner's agreement; protecting `main` is two steps, the required
  check being added after T-17.
- Decided: docs/design.md approved by the owner in chat, together with
  ADR-0001 to ADR-0005, now Accepted, and the consistency edits to SPEC.md
  that came with amendments S-1 to S-3. The phase moves to Build.
- Changed: docs/design.md and the ADRs corrected after two independent
  reviews. The larger changes: one `gate` workflow on pull requests and on
  `main`, with evals only on `main`; no secret in any pull-request job;
  usage reserved before a model call and settled after; one time budget
  for telemetry and one deadline for refusals; a Go telemetry helper;
  tasks T-00 and T-24 added.
- Fixed: SPEC.md glossary and R-046 brought in line with the approved
  amendments S-1 to S-3; "no capacity" in the glossary now covers an
  unreachable count store, as R-056 already said.
- Decided: the owner approved three changes to the approved spec, S-1 to
  S-3 (OQ-035): one gateway per environment (R-015); the count store may
  also hold salts, the limits in force and collected figures (R-056);
  telemetry not accepted within 1 second of a request's end is dropped
  (R-013, R-014).
- Decided: the owner answered OQ-032 (make the repository public), OQ-033
  (manual verification is acceptable where a provider has no API) and
  OQ-034 (the per-visitor limit stays in the client library).
- Changed: SPEC.md amended with S-1 to S-3. docs/design.md and ADR-0005
  brought in line: CI keys in two GitHub environments, `main` protected,
  task T-00 added. Proposal P-014 added.
- Added: docs/design.md drafted for the minimal platform, with ADR-0001 to
  ADR-0005 (all Proposed). Draft, not approved.
- Added: OQ-032 to OQ-035, raised by the design, and proposals P-011 to
  P-013.
- Decided: SPEC.md approved by the owner in chat, for goals G-1 to G-4:
  requirements R-001 to R-056, including the points marked "proposed here"
  and the starting values. OQ-002, OQ-009 and OQ-027 stay open.
- Decided: the owner answered OQ-030 (one small free store outside Railway
  for counts and monthly records) and OQ-031 (the per-visitor limit counts
  only generating calls, across every demo).
- Changed: SPEC.md: R-022 reworded to match, R-056 added, 56 requirements in
  all. Proposal P-010 added.
- Changed: SPEC.md corrected after a second independent review: fallback and
  the two refusal results defined against each environment's share, image
  requests reconciled with the model map, missing dependencies added.
- Added: OQ-030 (where counts and monthly records are kept) and OQ-031
  (what the per-visitor limit counts).
- Decided: the owner accepted seven starting values in chat: telemetry
  readable within 5 minutes; sent within 30 seconds of a request; at most 1
  second added when the store is unreachable; "no capacity" within 5
  seconds; a 0.5 GB ceiling on summed Railway memory budgets; our usage
  count within 5 percent of the provider's; calendar month and UTC day as
  the periods.
- Decided: the owner answered OQ-011, OQ-013 to OQ-026, OQ-028 and OQ-029
  in chat; each answer is recorded under Resolved in OPEN_QUESTIONS.md. The
  spec itself is still not approved.
- Changed: SPEC.md brought in line with those answers: limits and shares
  given their values, R-052 to R-055 added, 55 requirements in all.
- Added: proposals P-007 to P-009 for shared/ and the root rules.
- Added: SPEC.md drafted for goals G-1 to G-4, the minimal platform:
  requirements R-001 to R-051, interfaces C-001, C-002 and C-009, and a
  traceability table with no cases written yet. Draft, not approved.
- Added: OQ-015 to OQ-029, raised by the spec, and proposals P-002 to P-006
  for shared/.
- Changed: OQ-002 annotated: it cannot be answered with measured numbers
  before anything runs.
- Decided: BRIEF.md approved by the owner, including its non-goals, the
  ownership of the gateway configuration and shared client library, and the
  order of delivery.
- Changed: BRIEF.md rewritten as a full draft: purpose, goals G-1 to G-11,
  proposed non-goals, constraints and order of delivery. Not approved.
- Added: OQ-011 to OQ-013, and proposal P-001 for a model access contract.
- Decided: cross-project decisions D-001, D-003 and D-022 to D-041 recorded in
  ../shared/DECISIONS.md; OQ-003 and OQ-010 are resolved by them.
- Added: repository initialized with CLAUDE.md, BRIEF.md (draft), STATUS.md,
  CHANGELOG.md, OPEN_QUESTIONS.md and docs/adr/.
- Added: SPEC.md (not started), and the spec gate between brief and design
  (D-019).
- Decided: cross-project decisions D-004 to D-019 recorded in
  ../shared/DECISIONS.md; the ones that bind this project are listed in
  CLAUDE.md and BRIEF.md, and the open questions they answer are resolved.
- Decided: hosting is staged, managed free tiers first and k3s later (D-002),
  within a budget of 0 to 5 USD a month (D-020).
