# Keys and settings: site

For the owner. The site's one key, the settings around it, click by click,
and how to check each step. It follows the rules of the workspace's key
handbook, `../../platform/docs/key-rotation.md`: a key value is only ever
where the provider shows it once and where you paste it, never in a file,
a chat or an editor, and every paste is yours. A session opens the pages
and checks the result by name, never the value.

The site's code and its deploy workflow are in `bok1c4/prtf` (D-037). The
workflow is `.github/workflows/site.yml` there (`bok1c4/prtf` pull request
38; ADR-0006).

## What the site uses

| Name | Kind | Made at | Stored in | Read by |
| --- | --- | --- | --- | --- |
| `VERCEL_TOKEN` | secret (a key) | Vercel > Account Settings > Tokens | `bok1c4/prtf` > environments `Production` and `Preview` > environment secret | the `deploy` and `preview` jobs only |
| `VERCEL_PROJECT_ID` | variable (an identifier, not secret) | Vercel > project `prtf` > Settings > General | `bok1c4/prtf` > repository variable | the same two jobs |
| `VERCEL_ORG_ID` | variable (an identifier, not secret) | Vercel > the team's Settings > General ("Team ID") | `bok1c4/prtf` > repository variable | the same two jobs |

Nothing else. The site holds no key of the workspace and the workspace
holds no key of the site (D-071). The site calls `ask-boris` from the
visitor's browser with no key (D-067).

One token, stored twice: in `Production`, which only `main` may use, and
in `Preview`, which runs only after you approve each run (ADR-0006). The
approval is what keeps a branch that changes the workflow from reading
the token: before approving a preview, look at whether the pull request
changes anything under `.github/`.

## Setup, once, in this order

Done on 2026-12-07: steps 1, 2, 4, 5 and 6 set by the site session at the
owner's word; step 3, the token, created by the session in the owner's
browser at the owner's request and pasted into both environments by the
owner. The first deploy from the workflow succeeded the same day. Kept
here for a new setup or a replacement.

Tick each step; a session can check every one except the token's value.

### 1. Require your approval on `Preview`

1. Open <https://github.com/bok1c4/prtf/settings/environments/13407451719/edit>.
2. Tick **Required reviewers**, type your user name, select it.
3. Leave **Prevent self-review** unticked: you approve your own runs.
4. Leave **Deployment branches and tags** at "No restriction".
5. Click **Save protection rules**.

Check: the page shows one required reviewer.

### 2. Limit `Production` to `main`

1. Open <https://github.com/bok1c4/prtf/settings/environments/13407390450/edit>.
2. Under **Deployment branches and tags** choose **Selected branches and
   tags**, click **Add deployment branch or tag rule**, type `main`, add it.
3. No reviewer here.

Check: the page lists one rule, `main`.

### 3. Create the token and store it in both environments

1. Open <https://vercel.com/account/settings/tokens>.
2. **Token name**: `prtf-github-actions`.
3. **Scope**: "b0kic4's projects", then the project `prtf` only. A token
   limited to the project is enough for the workflow's deploys (seen on
   the first deploy, 2026-12-07) and can touch nothing else.
4. **Expiration**: the owner chose "No Expiration" on 2026-12-07; it is
   replaced at go-live with every other key. A token with an expiry stops
   every deploy when it runs out.
5. Click **Create** and copy the value. Vercel shows it once.
6. Open the `Production` page from step 2, scroll to **Environment
   secrets**, click **Add environment secret**. Name: `VERCEL_TOKEN`.
   Paste the value, click **Add secret**.
7. Do the same on the `Preview` page from step 1.
8. Close the Vercel tab. Do not keep the value anywhere else.

Check: both environments list a secret named `VERCEL_TOKEN`.

### 4. Add the two identifiers

1. Open the project's settings in Vercel: <https://vercel.com/b0kic4s-projects/prtf/settings>
   (Settings > General). Copy **Project ID**, third box down (it begins
   `prj_`).
2. Open <https://github.com/bok1c4/prtf/settings/variables/actions/new>.
   Name `VERCEL_PROJECT_ID`, paste, **Add variable**.
3. Open the team's settings: <https://vercel.com/b0kic4s-projects/~/settings>
   ("b0kic4's projects", on the Hobby plan). Scroll to **Team ID** and
   copy it (it begins `team_`).
4. Open the same GitHub page again. Name `VERCEL_ORG_ID`, paste, **Add
   variable**.

These two are identifiers, not keys: a session may read and check them.

Check: the repository lists both variables.

### 5. Require the `test` check on `main`

1. Open <https://github.com/bok1c4/prtf/settings/rules/22996796>.
2. Under **Require status checks to pass**, click **Add checks**, type
   `test`, choose the one from GitHub Actions.
3. Keep `Vercel` for now. Click **Save changes**.

Check: the ruleset lists `Vercel` and `test`.

### 6. Remove `Vercel` from the required checks, then merge

1. Same page as step 5. Remove `Vercel`, keep `test`, **Save changes**.
2. Merge `bok1c4/prtf` pull request 38. It turns off Vercel's deploys
   from Git, so it never gets a `Vercel` check and cannot merge while one
   is required. From the merge on, pull requests get no `Vercel` check.

Check: the ruleset lists `test` only. After the merge, the next run of
the workflow on `main` ends with `deploy` passed, and in Vercel the
project's newest production deployment was made by the CLI, not from
Git (only you can see that page).

## Replacing the token

At go-live, with every other key (the handbook's go-live list; the
owner's decision of 2026-12-04), and at once if it may have leaked:

1. Create a new token as in step 3.
2. Replace `VERCEL_TOKEN` in **both** environments: the pencil icon on
   the secret's row, paste, **Update secret**.
3. Start the workflow by hand (Actions > site > Run workflow, on `main`)
   and check that `deploy` passes.
4. Delete the old token in Vercel > Account Settings > Tokens.

The identifiers do not change unless the project or the team is replaced.

## If a step fails

- `deploy` or `preview` fails with an authentication error: the token is
  missing, expired or in only one environment.
- `deploy` says the project is not found: `VERCEL_PROJECT_ID` or
  `VERCEL_ORG_ID` is wrong, or the token's scope is not the project's
  team.
- `preview` waits: it is waiting for your approval (step 1). Approve it
  on the run's page.
- A pull request cannot merge and asks for `Vercel`: step 6 is not done.
