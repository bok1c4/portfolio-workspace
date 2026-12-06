# Status: platform

- Last updated: 2026-12-06
- Phase: Build

| Gate | State |
| --- | --- |
| Brief | Approved 2026-12-03 |
| Spec | Approved 2026-12-03 (G-1 to G-4 only); amended the same day, S-1 to S-6, and on 2026-12-04, S-7, S-8 (the per-visitor limit counts questions) and S-9 (the fallback `recursive/flint-v1.1:free`, which does not read images; no fallback for a request with an image; approved by the owner on 2026-12-04, OQ-060) |
| Design document | Approved 2026-12-03; count-store sections rewritten for ADR-0006 (Worker in front of D1) and approved 2026-12-04 |
| Code | In progress: `platformctl` (validate, railway plan, keys check; gateway render on a branch, T-16), telemetry helpers in Python and Go, the count store Worker, and the model library's core (T-12), its visitors and questions (T-13), both merged, its embeddings, images and named model (T-14), all merged, and its LLM spans (T-15, on a branch) |
| Eval set and published result | None |
| Live deployment | The sample service `probe` on Railway since 2026-12-04 (EU West), `https://probe-production-f23fc0bd.up.railway.app`; it uses no key and calls no model (OQ-063). Nothing else is live |

## Now

The build is under way. Merged into `main`:

| Task | What |
| --- | --- |
| T-24 | The owner's setup checklist, `docs/owner-checklist.md` |
| T-21 | Data register and its check (R-047) |
| T-05a, T-05b | Schema of C-001 and contract C-002 |
| T-06 | `platformctl validate` and `railway plan` |
| T-07 | Key record and `platformctl keys check` |
| T-09, T-10 | Telemetry helpers in Python and Go, with a fake OTLP receiver |
| T-00 | History scan before going public; the repository recreated without the owner's email address and without the home server details |
| T-17 (part), T-08 | The `gate` workflow with its key scan, the weekly scan, the sample service |

All of it runs against fakes on localhost. Nothing has been tried against a
real provider yet; the keys exist since 2026-12-03 but no workflow has used
them. Both telemetry helpers were reviewed
independently and corrected before merging. One point cannot be settled
without a real account: whether Grafana Cloud stores metrics sent as
increments (OQ-040).

Two parts of these tasks are deferred, with the reason:

- T-06: checking the blocked model lists (R-044, R-045) is done by T-16
  (on a branch), which introduces the model configuration file.
- T-07: reading key names from Railway and Vercel waits for T-03, which
  finds out what their APIs expose.

Done on the providers on 2026-12-03, by the platform session in the
owner's browser at the owner's instruction:

- Railway: compute usage alert at 5 USD and hard limit at 10 USD
  (checklist Group 5).
- Cloudflare: gateway `portfolio-prod` created with logging off, beside
  `portfolio-dev` with logging on; D1 databases `counts-dev` and
  `counts-prod` created, empty; "Unified Billing for third-party
  providers" turned off on both gateways (checklist Group 2). No token or
  key was created.
- Grafana Cloud and OpenRouter: accounts created through the owner's
  GitHub sign-in, the owner having agreed to both providers' terms in
  chat. On OpenRouter, routing to providers that train on prompts and to
  Google AI Studio is turned off; it has 0.00 USD of credits and no
  payment method (checklist Groups 1 and 3). No key was created.
- Grafana Cloud, read only: the plan is Cloud Free with no card on file,
  in a trial with unlimited usage until 2026-12-17; the OTLP endpoint and
  instance ID are in the checklist (Group 4).

## Next

- The repository is public since 2026-12-03, with `main` protected by the
  `gate` check, two environments restricted to `main`, and secret scanning
  with push protection (checklist Group 7). Both earlier copies are private
  archives.
- Done on 2026-12-03: both sets of keys exist and are stored in the two
  environments and the two gateways (checklist Group 6;
  `docs/key-rotation.md`). Their values passed through a chat, so the
  production keys are replaced before the first production deploy. Entering
  values on the hosts (Group 8) waits for the first deployed service.
- Then the repository variable `PLATFORM_DEPLOY_ENABLED` is set to `true`,
  which switches on the `keys`, `evals` and `deploy` jobs, and the
  confirmation tasks T-01 to T-04 run as workflows the owner starts.

Not built yet from T-17: the Vercel deploy step (no project targets Vercel).
The Docker image of the sample service was built and deployed to Railway on
2026-12-04 (OQ-063).

The brief gained goal G-12, databases, on 2026-12-06 (OQ-067, OQ-025),
and the spec R-057 to R-062 for it (S-10, approved 2026-12-06). Their
design, `docs/design-databases.md`, is a draft awaiting the owner
(OQ-070); C-011 is a draft. One earlier answer of the owner
still calls for a change to the approved brief, whose wording the owner
must confirm: memory figures added to what G-6 publishes (OQ-029).

## Blocked on

- The count store is built and deployed in development: `counts-dev`,
  schema version 2, counting questions (T-11, T-25; S-8). Production's is
  deployed at go-live. The development store holds no limits yet, so
  `reserve` answers 500 there, failing closed, until T-16 writes them.
- Contracts C-001, C-002 and C-009 are Active since 2026-12-05 (D-069);
  a change to one is agreed with every consumer whose approved spec refers
  to it. C-009 is written
  (T-05c, `contracts/c-009-model-access.md`) and registered in
  `shared/CONTRACTS.md` (P-018, applied 2026-12-04), with one point pending the owner (OQ-052 (a)) and its gateway
  facts unconfirmed until T-01. The per-visitor limit counted in questions
  (spec amendment S-8, OQ-053) was approved on 2026-12-04 and is written
  into it.
- T-12, the core of the model library, is merged: development calls
  against the fake gateway and the fake count store. It rests on gateway
  facts not yet confirmed (T-01): the label route's `dynamic/<route>` name
  and metadata header, what `cf-aig-step` holds for a routed answer, where a
  quota error code sits in an error body, and that the key record's
  identifier is the one Cloudflare's token check returns (T-04). Until the
  record holds that identifier, a live call fails closed.
- T-01, second part, ran on 2026-12-04 (`confirm` runs 47359271901 and
  47359493101). Confirmed on the development gateway: the `dynamic/<route>`
  form with a live request, the headers `cf-aig-provider` and `cf-aig-model`
  on a routed answer, embeddings at `/compat/embeddings`, the model ids of
  the map, tool calls and JSON-schema answers from every model, `neurons`
  in a Workers AI answer, and that the token check returns an id, not the
  token's name. Still unconfirmed: branching on our metadata, a condition
  on a fallback output, a quota refusal, an image answer from the image
  model. What this changes in the library and the design is OQ-058; the
  first point there, that the fallback model's answers report a cost above
  zero, needs the owner.
- On branch `fix/platform-models-gateway-facts` (not merged), the model
  library follows what T-01 saw (OQ-058 (b), (d), (g) in part; OQ-054 (b)):
  who answered is read from `cf-aig-provider`, then from a provider prefix in
  the model's name, never from `cf-aig-step`; an embedding is settled with the
  library's own estimate because the gateway reports 0 tokens; the library
  holds the gateway token's `provider_id` (the id Cloudflare's check returns),
  now in the key record for development, so a development call can pass the
  token check; the production token's id has not been read, so a production
  call fails closed until it is (go-live list in `docs/key-rotation.md`);
  `internalCode` is read as an error code. The fake gateway sends the headers
  as seen. Still unconfirmed as before; OQ-054 (a) (where the expected id comes
  from) stays the owner's choice.
- T-16 is merged and applied in development: `config/models.yaml`, the
  route `portfolio` live on `portfolio-dev`, the limits in `counts-dev`.
  On 2026-12-04 the first live calls went through the library to the real
  development gateway and count store and behaved as specified (`confirm`
  run 47379796766). Not yet seen live: the fallback path to OpenRouter and
  a quota refusal. Production is untouched until the go-live rotation.
- The fallback (OQ-058): OpenRouter refuses `particle-ai/particle-1:free`
  (its endpoint trains on prompts). The owner chose
  `recursive/flint-v1.1:free` on 2026-12-04, which does not read images.
  On branch `feat/platform-flint-fallback` (not merged): the configuration,
  the route, the count store Worker, the library and the fakes give a
  request with an image no fallback. Spec amendment S-9, which says so,
  was approved by the owner on 2026-12-04 (OQ-060), and C-009 follows it
  (version 0.3). After merge: the route
  redeployed to `portfolio-dev` (`cloudflare-dev`) and the Worker
  redeployed to `counts-dev`, then a `confirm` run to see an answer from
  the new fallback.
- T-13, the library's visitors and questions, is merged: `models.question`, `NOT_A_VISITOR`, the IPv6 cut, the
  per-question and per-visitor refusals, give-backs sent before a question's
  next `reserve`, and production calls. `address_from_headers` reads
  `X-Real-Ip` on Railway since 2026-12-04 (T-03, OQ-063; C-009 version 0.4).
  Vercel's header is not known: there it finds no address, and a production
  visitor call fails closed.
- T-14, the library's embeddings, images and named model, is merged: `models.embed` and `Embeddings` (always `bge-m3`,
  no fallback, no label, no visitor), image parts in messages (marked in
  `reserve` and in the gateway's metadata, with a fixed token estimate), and
  `generate(model=...)` in development for a name on the library's allowed
  list. The allowed list is empty until T-16 writes it from
  `config/models.yaml`, so in development nothing can be named yet. A named
  model together with an image is refused, the most conservative reading,
  because the owner has not answered OQ-052 (a); it is one constant to
  change. What T-14 had to interpret is OQ-056. The embeddings address and
  body, how an image request is routed, and how a named model is addressed
  are unconfirmed until T-01.
- T-15, the library's LLM spans, is merged: built against the fakes and
  the fake OTLP receiver: one `CLIENT` span per call on every exit path
  with the attributes of C002-13 and no text, address, key or exception
  message in any of them, in both environments. It rests on no new
  gateway fact. What it had to interpret is OQ-057, notably that an
  `InvalidCall` gets a span, that development spans carry no text either,
  and that a fault after a model answered states 0 tokens.
- T-16, the model configuration and its application, is on a branch
  (`feat/platform-gateway-config`), not merged: `config/models.yaml`,
  `platformctl gateway render`, the configuration checks in `platformctl
  validate`, and step 4 of the count store deploy (gateway settings read
  back, limits written through the Worker, route `portfolio` created or
  updated, deployed and read back). Tested against stubs only. Once merged,
  the first run of `cloudflare-dev` on `main` writes the development
  store's limits, which ends its failing closed, and applies the route to
  `portfolio-dev`; it is also the first test of Cloudflare's route-writing
  calls, whose answer shapes are not documented, and of branching on our
  metadata (OQ-059). The production gateway is checked and given the route
  only when `cloudflare-prod` is switched on at go-live.
