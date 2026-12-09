# Key rotation handbook: platform

For the owner. How to replace any key, step by step, and when to do it.

A key value is only ever in two places: where the provider shows it once,
and where you paste it. It never goes into a file of this repository, a
chat, or an editor. A session can prepare the forms and check the result,
but the paste is always done by the owner. A value that did pass through a
chat or a file counts as leaked and is rotated before production.

## When to rotate

- **At go-live, all of them.** See "Everything to replace at go-live"
  below; it is the complete list.
- **Before the first production deploy.** Every production key that was
  used while building or testing is replaced (SPEC R-041). The gate refuses
  a production deploy while the key record marks one as used.
- **At once, if a key may have leaked:** it appeared in a chat, a
  screenshot, a log, a commit or a pull request, or GitHub's secret
  scanning or the `secrets` job reported it.
- **When a provider says so,** or when you stop trusting a machine that
  held it.
- Otherwise there is no fixed schedule. None of these keys expires by
  itself.

## Everything to replace at go-live

Decided by the owner on 2026-12-04: until go-live the keys below are used
as they are, although their values were seen outside the place they are
stored. At go-live every one of them is deleted and made again, once, and
nothing made before that day stays in use. Until that is done, no
production deploy.

Tick each line when its old key is deleted at the provider and the new one
is stored and recorded.

Amended by the owner on 2026-12-09 ("we don't need the development those
are used for development who gives a crap about them"; "skip"): the
development keys are **not** rotated at go-live. They reach development
resources only, with one exception the owner was told of and accepted:
Cloudflare tokens cover the whole account, so the development edit token
`portfolio-dev-edit` can also change production's count store, Worker and
gateway. The development rows below are marked "not rotated"; only the
unused development D1 token was deleted.

| Done | Key | Environment | Why it must be replaced |
| --- | --- | --- | --- |
| not rotated (owner, 2026-12-09) | `CLOUDFLARE_GATEWAY_TOKEN` | development | value passed through a chat and was pasted into a file for a moment (never committed); also narrow it to "AI Gateway Run" only and test that a direct call to Workers AI is refused (OQ-027c) |
| [x] 2026-12-08 | `CLOUDFLARE_D1_TOKEN` | development | value passed through a chat; it is no longer needed, so delete it, its GitHub secret too, and do not make a new one (ADR-0006). Nothing reads it: `confirm` uses the edit token for D1 since 2026-12-08 |
| not rotated (owner, 2026-12-09) | `CLOUDFLARE_EDIT_TOKEN` | development | value passed through a chat |
| not rotated (owner, 2026-12-09) | OpenRouter key `portfolio-dev` | development | value passed through a chat |
| not rotated (owner, 2026-12-09) | `GRAFANA_OTLP_TOKEN` | development | value passed through a chat |
| not rotated (owner, 2026-12-09) | `COUNT_STORE_SECRET` | development | made by a session, not by the owner; the value was piped into the GitHub secret unseen, but it is replaced with the rest so that every secret in use at go-live was made by the owner |
| not rotated (owner, 2026-12-09) | `ASK_BORIS_DATABASE_URL_DEV` | development | made before go-live; replaced with the writer's address by one run of the setup script with `--rotate` (see "Neon" below) |
| not rotated (owner, 2026-12-09) | `ASK_BORIS_DATABASE_WRITER_URL_DEV` | development | as above, in the same run |
| not rotated (owner, 2026-12-09) | `NEON_API_KEY` | development | made before go-live, in a session's browser tab (the value was copied by the owner and not read by the session) |
| [x] 2026-12-08 | `CLOUDFLARE_GATEWAY_TOKEN` | production | value passed through a chat; narrow to "AI Gateway Run" only |
| [x] 2026-12-08 | `CLOUDFLARE_D1_TOKEN` | production | value passed through a chat; no longer needed, delete it and its GitHub secret, and do not make a new one |
| [x] 2026-12-08 | `CLOUDFLARE_EDIT_TOKEN` | production | value passed through a chat; the new one also needs "Workers Scripts Edit" so `cloudflare-prod` can deploy |
| [x] 2026-12-08 | OpenRouter key `portfolio-prod` | production | value passed through a chat |
| [x] 2026-12-09 | `GRAFANA_OTLP_TOKEN` | production | value passed through a chat |
| [x] 2026-12-09 | `GRAFANA_READ_TOKEN` | production | value passed through a chat |
| [x] 2026-12-08 | `RAILWAY_API_TOKEN` | production | value passed through a chat |
| [x] 2026-12-08 | `COUNT_STORE_SECRET` | production | does not exist yet; made for the first time at go-live, by the owner |
| [ ] | `VERCEL_TOKEN` | production | made before go-live (2026-12-07); kept in the site's repository `bok1c4/prtf`, in both of its environments `Production` and `Preview`; steps in the site's guide, `site/docs/keys.md` |
| [ ] | Neon production keys | production | do not exist yet; made for the first time at go-live with the production Neon project (`docs/owner-checklist.md`, Group 11) |

After the last line is ticked:

- [ ] `platform/keys/record.yaml` lists only the new keys as live; the old
      entries carry `replaced` with the date, and the notes about values
      seen in a chat are gone from the live entries.
- [ ] The provider pages (Cloudflare API tokens, OpenRouter keys, Grafana
      access policies, Railway tokens, Neon API keys, Vercel tokens) list no
      key made before go-live, and Neon's roles have the passwords of the
      last `--rotate` run.
- [ ] The new gateway tokens' ids are read with the `confirm` workflow
      (development: its usual run; production: the input
      `production_token_id`, at the owner's word) and
      written as `provider_id` into `platform/keys/record.yaml` and into
      `GATEWAY_TOKEN_IDENTIFIERS` in the library (the production token's id
      has not been read yet; until it is, production model calls fail
      closed).
- [ ] A `confirm` run and a `gate` run on `main` pass with the new keys.
- [x] Only then is `PLATFORM_STORE_PROD_ENABLED` set, and production
      deployed.

## The same five steps for every key

1. **Create the new key** at the provider, with the same permission as the
   old one (table below). Leave the old key alone for now.
2. **Paste the new value** over the old one, in every place the table
   lists. A GitHub secret is replaced by adding a secret with the same
   name.
3. **Update the record.** In `platform/keys/record.yaml`, on the line for
   that key: put the new identifier, set `created` to today, and set
   `used_in_dev_or_test` to `false` for a production key that has not been
   used yet. An identifier is the ID or label the provider lists, never the
   value. Commit it through a pull request.
4. **Check that the new key works.** The pull request's `gate` must pass;
   it runs `platformctl keys check` on the record. For a key that a service
   uses, send the service one request and look for it in Grafana.
5. **Delete the old key** at the provider. Do this last, and do it: a key
   that still exists can still be used.

If a key leaked, do step 5 first and accept that things fail for the few
minutes until step 2 is done.

## Where each key lives

| Key (name in the record) | Create at | Permission | Paste the value into |
| --- | --- | --- | --- |
| `CLOUDFLARE_GATEWAY_TOKEN` | Cloudflare > AI > AI Gateway > the environment's gateway > "Create token" | AI Gateway Run | GitHub environment secret of the same name; for production also the Railway variable of each service that calls models |
| `CLOUDFLARE_D1_TOKEN` | Cloudflare > profile > API tokens > "Create token" > Account policy | D1 Edit | GitHub environment secret; for production also the Railway variable of each service that calls models |
| `CLOUDFLARE_EDIT_TOKEN` | Cloudflare > profile > API tokens | AI Gateway Edit and D1 Edit; the development one also Workers Scripts Edit (production gains it at go-live) | GitHub environment secret only |
| `COUNT_STORE_SECRET` | your own terminal: `openssl rand -hex 32` (see "Count store secret" below); no provider makes it | none at any provider: it is the count store Worker's own secret, which the Worker of the same environment checks on every call | GitHub environment secret of the same name; the `cloudflare-dev` or `cloudflare-prod` job copies it into the Worker; for production also the Railway variable of each service that calls models, once services exist |
| `OPENROUTER_KEY` | OpenRouter > Keys > "New key" (`portfolio-dev` or `portfolio-prod`) | none to choose; credit limit 1 USD | Cloudflare > the environment's gateway > Provider Keys > OpenRouter. Nowhere else |
| `GRAFANA_OTLP_TOKEN` | Grafana Cloud portal > Access Policies > `portfolio-dev-write` or `portfolio-prod-write` > "Add token" | set by the policy: metrics, logs, traces write | GitHub environment secret; for production also the Railway variable `OTEL_EXPORTER_OTLP_HEADERS` of each service, in the form Grafana's OpenTelemetry page shows |
| `GRAFANA_READ_TOKEN` | Grafana Cloud portal > Access Policies > `portfolio-read` > "Add token" | set by the policy: metrics, logs, traces read | GitHub `production` secret only |
| `RAILWAY_API_TOKEN` | Railway > Account > Tokens | token for the workspace | GitHub `production` secret only |
| `ASK_BORIS_DATABASE_URL_DEV` | not at a provider page: `sh platform/scripts/database-setup.sh development ask-boris` sets the role's password and writes the address to the git-ignored `platform/keys/LOCAL-SECRETS.txt` | the role `ask_boris_serving`: read and write on the project's schema, nothing else | GitHub `development` secret only; the eval step hands it to the project as `DATABASE_URL` |
| `ASK_BORIS_DATABASE_WRITER_URL_DEV` | the same script run, the same file | the role `ask_boris_writer`, owner of the schema | GitHub `development` secret only; handed over as `DATABASE_WRITER_URL`, never to a deployed service |
| `NEON_API_KEY` | Neon console > organization settings > API keys > "Create new API key" > project-scoped, project `portfolio-dev` | that one project | GitHub `development` secret only |
| `VERCEL_TOKEN` | Vercel > Account Settings > Tokens, name `prtf-github-actions` | the team that holds the project `prtf` | the site's repository `bok1c4/prtf`, environments `Production` and `Preview`, both; not this repository. Steps: `site/docs/keys.md` |

On a Railway service a key may be held under another variable name than
the record's (`GRAFANA_OTLP_TOKEN` inside `OTEL_EXPORTER_OTLP_HEADERS`, a
project's serving database address as `DATABASE_URL`). The record says so
with `host_name`, and the gate's `keys` job compares Railway's names with it
(OQ-086).

GitHub environment secrets: repository Settings > Environments >
`development` or `production` > "Add environment secret". Development
values go only into `development`, production values only into
`production`.

This repository has a third environment, `optimistic-grace / production`.
Railway's GitHub integration made it on 2026-12-04 to record its deploys of
the Railway project `optimistic-grace`; it holds no secret and no variable
(read on 2026-12-07). Put nothing in it and leave it: removing it would
only take Railway's deploy records off the repository page.

## Click by click

These are the exact steps used when the keys were first made on 2026-12-03.
Button names are as the providers showed them that day; if a page has
changed, the permission and the paste target in the table above are what
matter.

Pages used below:

- GitHub development secrets:
  <https://github.com/bok1c4/portfolio-workspace/settings/environments/29493135146/edit>
- GitHub production secrets:
  <https://github.com/bok1c4/portfolio-workspace/settings/environments/29493137099/edit>
- Cloudflare API tokens: <https://dash.cloudflare.com/profile/api-tokens>
- Cloudflare gateway provider keys: Cloudflare dashboard > AI > AI Gateway >
  `portfolio-dev` or `portfolio-prod` > tab "Provider Keys"
- OpenRouter keys: <https://openrouter.ai/workspaces/default/keys>
- Grafana access policies:
  <https://grafana.com/orgs/ardentparrot669/access-policies>
- Railway tokens: <https://railway.com/account/tokens>
- Neon console: <https://console.neon.tech/> (project `portfolio-dev`)

### Putting a value into GitHub (used by most keys below)

New secret:

1. Open the development or production secrets page.
2. Scroll to "Environment secrets" and click **Add environment secret**.
3. Name: the key's name from the record, for example
   `CLOUDFLARE_GATEWAY_TOKEN`.
4. Paste the value into **Value** and click **Add secret**.

Replacing an existing secret:

1. Open the same page.
2. Click the pencil icon on the secret's row.
3. Paste the new value into **Value** and click **Update secret**.

GitHub never shows a stored value again. The row's "Last updated" time is
the only sign that the paste worked.

### Cloudflare tokens (`CLOUDFLARE_D1_TOKEN`, `CLOUDFLARE_GATEWAY_TOKEN`, `CLOUDFLARE_EDIT_TOKEN`)

Quick rotation, same token with a new value:

1. Open the Cloudflare API tokens page.
2. On the token's row click **...** and then **Roll**.
3. Confirm with the red **Roll** button. The old value stops working now.
4. Click the copy icon next to the new value. It is shown once.
5. Replace the GitHub secret of the same name (pencil icon, as above).
6. Click **Done**.

Making a token from nothing:

1. Open the Cloudflare API tokens page and click **Create token**.
2. Token name: `portfolio-<dev or prod>-<d1, gateway or edit>`.
3. On the row "Start from scratch" click **Custom**, then
   **Start with an Account policy**.
4. Leave "Include: All accounts".
5. In "Search for permission groups" type the permission name and tick the
   box on its row:
   - D1 token: type `D1`, tick **Edit**.
   - Gateway token: type `AI Gateway`, tick **Run**; then type
     `Workers AI`, tick **Read**.
   - Edit token: type `D1`, tick **Edit**; then type `AI Gateway`, tick
     **Edit**.
6. Token expiration: **No expiration**.
7. Click **Continue to summary** and check the name and permissions listed.
8. Click **Create Token**, then the copy icon next to the value.
9. Add or replace the GitHub secret of the same name.
10. Gateway token only: after creating a gateway token, read its id with the
    `confirm` workflow (the token check it makes shows the id Cloudflare
    gives the token; the id is not secret) and write it as `provider_id`
    on the token's line of `platform/keys/record.yaml` and into
    `GATEWAY_TOKEN_IDENTIFIERS` in
    `platform/lib/python/portfolio_platform/models.py`, in the same pull
    request. A test keeps the two equal. Until both hold the id, the library
    refuses every model call in that environment (it fails closed).

Do not use the "Create token" button on the gateway's own overview page. It
adds a Workers AI Edit permission the token does not need.

### OpenRouter key (stored in the Cloudflare gateway, not in GitHub)

1. Open the OpenRouter keys page and click **New key**.
2. Name: `portfolio-dev` or `portfolio-prod`. If the old key still has that
   name, delete the old one first (step 9) or add `-2` to the new name.
3. Expiration: **No expiration**.
4. Credit limit: **Custom amount**, then type `1`. The form must then say
   requests are rejected once the key has used $1 in total.
5. Click **Create**, then the copy icon next to the masked key. It is shown
   once.
6. Open the gateway's "Provider Keys" tab in Cloudflare.
7. If a key with the alias `default` is already there: click **...** on its
   row, **Edit**, paste the new value into **API Key**, click **Edit Key**.
   If there is none: scroll to OpenRouter, click **Add key**, paste into
   **API Key**, make sure **Key Alias** says `default`, click **Add Key**.
8. Check the row shows the alias `default` and today's date.
9. Back on the OpenRouter keys page: **...** on the old key's row,
   **Delete**, confirm.

An alias cannot be renamed after it is made. A key stored under any other
alias is not used unless every request names it, so if that happens, delete
that entry (**...**, **Delete**, type the alias to confirm) and add the key
again as `default`.

### Grafana tokens (`GRAFANA_OTLP_TOKEN`, `GRAFANA_READ_TOKEN`)

1. Open the Grafana access policies page.
2. Find the policy: `portfolio-dev-write`, `portfolio-prod-write` or
   `portfolio-read`.
3. Click **Add token** on that policy.
4. Token name: `portfolio-dev-otlp`, `portfolio-prod-otlp` or
   `portfolio-read`. Add `-2` if the old token still has the name.
5. Expiration: **No expiry**. Click **Create token**.
6. Click the copy icon next to the generated token. It is shown once.
7. Add or replace the GitHub secret of the same name.
8. Click **Close**. On the policy, open the token list (it says
   "1 token" or more) and delete the old token.

### Railway token (`RAILWAY_API_TOKEN`)

1. Open the Railway tokens page.
2. Under "New Token", Name: `portfolio-platform`. If the old token still
   has that name, delete it first with the bin icon on its row.
3. Workspace: choose the workspace, not "No workspace".
4. Click **Create**, then the copy icon next to the value. It is shown
   once.
5. Replace the GitHub production secret `RAILWAY_API_TOKEN`.

### Count store secret (`COUNT_STORE_SECRET`)

One per environment. It is not a provider's key: it is a random value you
make, and the count store Worker of the same environment refuses every call
that does not carry it (design, "The count store Worker", Authentication).
It lives in the GitHub environment secret `COUNT_STORE_SECRET`. The
`cloudflare-dev` or `cloudflare-prod` job of `gate` sets it as the Worker's
secret on every deploy; nobody types it into Cloudflare. In production it
will also be a Railway variable of each service that calls models.

The value goes only into the GitHub secret (and, in production, the
Railway variables). Never into a file, a chat, a note, or this repository.

**Making the development secret (first time).**

1. Open a terminal of your own, outside the Claude app (a session can read
   the app's terminal panel). Make the value and put it straight on the
   clipboard, so it is never shown:

   ```sh
   openssl rand -hex 32 | tr -d '\n' | wl-copy                 # Wayland
   openssl rand -hex 32 | tr -d '\n' | xclip -selection clipboard   # X11
   openssl rand -hex 32 | tr -d '\n' | pbcopy                  # macOS
   ```

   It is 64 characters of `0-9a-f`. The deploy script refuses a value with
   a space or line break in it, or shorter than 32 characters, naming
   only the variable.
2. Open the GitHub development secrets page, click **Add environment
   secret**, Name `COUNT_STORE_SECRET`, paste into **Value**, click **Add
   secret**.
3. Copy some ordinary text so the value is no longer on the clipboard.
4. Add it to the key record by pull request. These lines go under
   `# development` in `platform/keys/record.yaml`, with the date you made
   it:

   ```yaml
     - name: COUNT_STORE_SECRET
       identifier: "counts-dev-secret"
       provider: cloudflare
       environment: development
       created: YYYY-MM-DD
       used_in_dev_or_test: true
   ```

   In the same pull request, raise the development count in
   `TestR039CommittedRecordPasses`
   (`platform/internal/keyrecord/keyrecord_test.go`) from 5 to 6 and
   correct its comment; that test counts the keys in the record and fails
   otherwise. Until the secret exists, the record has no line for it.
5. Turn the development deploy on (your decision; see "Switches" below):
   repository Settings > Secrets and variables > Actions > tab
   **Variables** > **New repository variable**, Name
   `PLATFORM_STORE_DEV_ENABLED`, Value `true`, **Add variable**.
6. The next push to `main` that changes the count store
   (`platform/store/`, `platform/config/`, `platform/gateway/` or
   `platform/scripts/deploy-count-store.sh`) runs `cloudflare-dev`. Its
   log ends with `count store: done: counts-dev deployed and verified`.
   Opening <https://counts-dev.bok1c4.workers.dev/v1/health> in a browser
   then answers 401 with `"env":"dev"`: the Worker is there and refuses a
   call without the secret.

**Making the production secret (at go-live).** The same steps with the
production secrets page, the identifier `counts-prod-secret`,
`environment: production`, `used_in_dev_or_test: false`, and the
production count in the test raised from 7 to 8. Turn on
`PLATFORM_STORE_PROD_ENABLED` only after the production
`CLOUDFLARE_EDIT_TOKEN` has been replaced by one that may deploy Workers
(design, "Key changes this design needs", item 3); until then the job
fails at the deploy step. When services that call models exist, paste the
same value into each one's Railway variable `COUNT_STORE_SECRET`.

**Rotating it.** There is one secret per Worker and no overlap, so calls
fail for a short time in between; do it when that is acceptable.

1. Make a new value as in step 1 above.
2. Replace the GitHub environment secret (pencil icon, **Update secret**).
   From now until step 3 is done, anything that reads the new value from
   GitHub (the `evals` job in development) is refused by the Worker, which
   still holds the old one.
3. Put the new value into the Worker: in Actions > `gate`, open the newest
   run on `main` in which `cloudflare-dev` (or `cloudflare-prod`) ran, not
   skipped, and choose **Re-run jobs** > **Re-run all jobs**. A push to
   `main` that changes the count store does the same. The script refuses
   to deploy from a run whose count store differs from `main`'s, so an
   older run cannot put an older Worker back; it then deploys nothing and
   says so. Unconfirmed until tried: that a re-run reads the current
   secret and variable values.
4. Production only: replace the Railway variable `COUNT_STORE_SECRET` of
   each service that calls models. Between step 3 and this step those
   services' calls to the Worker are refused with 401, and the library
   answers "no capacity" (it fails closed). Changing a variable redeploys
   the service.
5. In `platform/keys/record.yaml`, set `created` to today. The identifier
   stays the same.

If it leaked, do the same at once; there is nothing to delete at a
provider, because once the Worker holds the new value the old one is
worth nothing.

**Switches.** Repository variables turn jobs that read keys on. Each job
runs only when its variables are the text `true`; unset, or any other
value, skips it, and a skipped job does not fail its workflow. Setting one
is the owner's decision, not a session's. Repository Settings > Secrets and
variables > Actions > tab **Variables**.

| Variable | Turns on | State on 2026-12-07 |
| --- | --- | --- |
| `PLATFORM_DEPLOY_ENABLED` | in `gate`: `keys`, `evals`, `publish` and `deploy` | on |
| `PLATFORM_STORE_DEV_ENABLED` | in `gate`: `cloudflare-dev`, tables, Worker and secret of `counts-dev`; set only when `COUNT_STORE_SECRET` is in `development` | on |
| `PLATFORM_STORE_PROD_ENABLED` | in `gate`: `cloudflare-prod`, the same for `counts-prod` after `cloudflare-dev` passed on the same commit; also needed by `daily`'s `purge` and `monthly`'s `record`. Set only when `COUNT_STORE_SECRET` is in `production` and the production edit token may deploy Workers (go-live) | on since 2026-12-09 |
| `PLATFORM_DAILY_ENABLED` | in `daily`: `railway-verify` (production `RAILWAY_API_TOKEN`, read only), `database-usage` (development `NEON_API_KEY`), and `purge` with the switch above | on |
| `PLATFORM_WEEKLY_ENABLED` | in `weekly`: `sleep-test` (production `RAILWAY_API_TOKEN`, read only) | on |
| `PLATFORM_MONTHLY_ENABLED` | in `monthly`: `record`, together with `PLATFORM_STORE_PROD_ENABLED` | on since 2026-12-09 |

To turn one off, delete the variable or set it to `false`. A Worker
already deployed keeps serving.

### Neon (`ASK_BORIS_DATABASE_URL_DEV`, `ASK_BORIS_DATABASE_WRITER_URL_DEV`, `NEON_API_KEY`)

The two database addresses are made by a script, not on a provider page.
Running it again with `--rotate` gives both roles new passwords, which ends
the old addresses at once.

1. In the Neon console open the project `portfolio-dev`, click
   **Connect**, turn **Connection pooling** off and copy the address. It
   is the administrator's; keep it yourself and put it in no GitHub
   environment.
2. In a terminal of your own, from the repository's root:
   `sh platform/scripts/database-setup.sh development ask-boris --rotate`,
   and paste the administrator's address when it asks.
3. The script writes the two new addresses to
   `platform/keys/LOCAL-SECRETS.txt` (git-ignored), under the names
   `ASK_BORIS_DATABASE_URL_DEV` and `ASK_BORIS_DATABASE_WRITER_URL_DEV`.
   Replace the two GitHub `development` secrets of those names with them.
4. `shred -u platform/keys/LOCAL-SECRETS.txt`.
5. In `platform/keys/record.yaml`, set `created` on both lines to today.

The Neon API key:

1. Neon console > your organization's settings > **API keys** >
   **Create new API key**.
2. Choose a key scoped to a project, project `portfolio-dev`, name
   `portfolio-dev-usage` (add `-2` if the old one still has the name).
3. Copy the value (shown once) and replace the GitHub `development` secret
   `NEON_API_KEY`.
4. Delete the old key on the same page.

At go-live the same is done for the production project `portfolio-prod`
when it is created; its serving address goes to Railway, not to GitHub
(`docs/owner-checklist.md`, Group 11).

### Vercel (`VERCEL_TOKEN`)

Kept in the site's repository, not this one. The steps are in the site's
guide, `site/docs/keys.md`: one token, pasted into both environments
`Production` and `Preview` of `bok1c4/prtf`. When it is replaced, set
`created` on its line in `platform/keys/record.yaml` to today.

### The cluster (stage 2: tunnel credentials, Grafana on the cluster, the sealing key)

The cluster holds development keys until go-live (R-081), as sealed
secrets in `platform/cluster/apps/` (design-stage-2.md, "A key on the
cluster"). At go-live:

1. **Grafana**: seal the production write token's endpoint and
   authorization as `alloy-grafana` in place of the development ones, and
   set `PLATFORM_ENVIRONMENT` to `production` in `apps/alloy`, `apps/health`
   and `apps/probe`, in one pull request.
2. **Tunnel**: `cloudflared tunnel create` a new tunnel, seal its
   credentials, change the tunnel ID in `apps/cloudflared/config.yaml`,
   route the public names to it, merge, and when the new tunnel answers,
   `cloudflared tunnel delete` the old one.
3. **Sealing key**: let the controller make a new key (delete the active
   key's secret in `kube-system` and restart the controller), reseal every
   sealed secret with the new public half (`sealed-secrets-cert.pem`,
   committed), back the new key up, and delete the old backup.

Each value is typed by the owner into `kubeseal`; a session sees only the
sealed output.

### After any of the above

1. In `platform/keys/record.yaml`, set that key's `created` to today. Change
   `identifier` only if the name changed. Names only, never a value.
2. Open a pull request with that change and wait for `gate` to pass.
3. Copy some ordinary text so the key is no longer on the clipboard.

## Notes for particular keys

- **OpenRouter key in the gateway.** Cloudflare stores it under the alias
  `default`, which cannot be renamed. Replace its value with the row's
  **Edit** action. If the entry was deleted instead, fallback calls fail
  until a key is added again as `default`, and the client library reports
  "no capacity"; calls answered by Workers AI are not affected.
- **Grafana tokens.** Deleting a token does not delete its access policy.
  Add the new token to the same policy, then delete the old token.
- **Cloudflare tokens.** Cloudflare's "Roll" button on a token gives it a
  new value and makes the old one stop working at once, in one step. It is
  the quickest way to rotate when a key leaked; for a planned rotation,
  create a second token so nothing fails in between. The identifier in the
  record stays the same after a roll; only `created` changes.
- **Both environments on one Cloudflare account.** A development token
  works against production resources too, because Cloudflare's permissions
  cover the whole account. If a development Cloudflare token leaks, treat
  it as seriously as a production one.
- **Railway variables.** Changing a variable redeploys the service. Do it
  when a short restart is acceptable.

## After a rotation

- [ ] The old key is deleted at the provider.
- [ ] `platform/keys/record.yaml` shows the new identifier and date, and
      the pull request with it is merged.
- [ ] The `gate` run on `main` is green.
- [ ] If the key leaked: the place it leaked is cleaned too (the chat
      message deleted, the commit dealt with), and the provider's usage
      page shows nothing you do not recognise since the leak.

## If you are unsure whether a key leaked

Rotate it. Every key here can be replaced in a few minutes and costs
nothing to replace.
