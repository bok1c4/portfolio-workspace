# Report before the repository goes public

- Task: T-00 of design.md
- Date: 2026-12-03
- For: the owner, who decides whether and when to make the switch (OQ-032,
  D-057)
- Scanned at: `main` commit `5e8039f` of the old repository, now
  `portfolio-workspace-archive`
- Outcome: see "What was done" at the end

The repository is still private. This report says what would become visible
to anyone the moment it is made public, and what the scan found. Nothing
was changed by the scan.

## What was scanned

Every commit reachable from every branch, every tag and every pull-request
ref on GitHub: 76 commits across 42 refs, about 25,000 lines of history
including every version of every file and every commit message. There are
no tags. No tool for secret scanning is installed on this machine, so the
scan was done with patterns, listed at the end; the secret scanner of
design task T-08 has not run yet.

## Findings

### Keys and secrets: none found

No provider key, token, password or private key appears in any version of
any file or in any commit message. Three strings match a key pattern, and
all three are deliberate test values:

| String | Where | What it is |
| --- | --- | --- |
| `sk-test-MARKER-5f2c9a41d8e7` | Go and Python telemetry tests | A made-up marker the tests check never leaves the process |
| `sk-abcdefghijklmnop` | key record tests | A made-up value the tripwire must refuse |

No file of a kind that usually holds secrets was ever committed: no `.env`,
key file, certificate, database or editor or tool settings folder.

### Personal details

| What | Where | Visible after the switch |
| --- | --- | --- |
| The owner's full name | Author of 112 commits; `LICENSE` | Yes |
| The owner's personal email address | Author and committer of 112 commits, in commit metadata only; it appears in no file | Yes, to anyone who clones the repository or opens a commit as a patch |
| The owner's GitHub handle and a GitHub no-reply address | 20 merge commits; Go module path | Yes; already public on GitHub |
| The domain `bok1c4.com` | `shared/DECISIONS.md`, `shared/OPEN_QUESTIONS.md` | Yes; already public |

No other person is named anywhere. No phone number, postal address or
government identifier was found. No file contains an email address.

The email address is the one finding that cannot be undone after the
switch: commit metadata is copied by anyone who clones. See "Decisions for
the owner".

### Details of the owner's own equipment and home network

`shared/OPEN_QUESTIONS.md` (14 lines) and `shared/DECISIONS.md` (5 lines)
describe the laptop planned as a home server in more detail than the
designs need: its hardware models, how it is connected at home, and how it
is administered. None of it is a secret and none of it is an address, but
together it tells a reader what runs at the owner's home and how it is
reached. These files belong to the coordinating session. The owner decided
on 2026-12-03 to have them trimmed (OQ-043); this report no longer repeats
the details.

### Provider identifiers

`platform/docs/owner-checklist.md` holds the Cloudflare account identifier,
the two gateway names, the two D1 database identifiers, the Grafana stack
name, instance ID and OTLP endpoint. None is a secret: each is useless
without a token. They were recorded on purpose (design, "Public
repository"). Once keys exist, `platform/keys/record.yaml` will add key
names and identifiers, also not secret.

### Network addresses in the code

All addresses in tests are loopback, private or reserved for documentation
(`192.0.2.x`, `198.51.100.x`, `203.0.113.x`), with one exception:
`110.0.0.1`, used in a masking test as "a longer address that contains
10.0.0.1". It is a real public address that belongs to no one connected
with this project. It should be replaced by a documentation address.

### Everything else that becomes readable

Every brief, spec, design, decision and open question of all seven
projects, with their full history: the budget, the providers and plans,
the limits set on them, what was tried and rejected, and every question
the owner was asked and how it was answered. That is the point of a public
portfolio, but it is stated here so that it is a choice.

## Decisions for the owner

1. **The email address in commit history.** Three ways to handle it:
   - Accept it. The address is then public for good.
   - Rewrite history so every commit carries the GitHub no-reply address
     instead. This changes every commit identifier, needs a forced push,
     and invalidates the links to commits in closed pull requests. It is
     safe to do only while the repository is private and nobody else has
     cloned it, which is the case today.
   - Publish a fresh repository that starts from one commit of today's
     state. The address never appears, but the history that shows how the
     decisions were reached is lost from the public copy.
   Whichever is chosen, future commits should use the no-reply address;
   that is a setting on the owner's machine and on GitHub ("Keep my email
   addresses private"), not something a session changes.
2. **The home equipment details in `shared/`.** Leave them, or have the
   coordinating session trim them to what the design needs.
3. **When to switch.** Not before the first two are decided.

## Before the switch, in order

- [x] D-021 amended for a public repository (D-057, pull request 10).
- [x] MIT licence at the repository root (D-040, pull request 10).
- [x] `.gitignore` excludes `.env` files, key files and local tool state.
- [x] History scanned for keys and personal details (this report).
- [x] The owner decided the first point: a new repository with the
      history rewritten (see "What was done"). The second, the home
      equipment details in `shared/`, is still open.
- [x] `110.0.0.1` replaced in the masking tests by `010.0.0.1`, which is
      not an address and tests the same boundary (a digit before).
- [x] The history cleaned of the home equipment details (see the last
      section).
- [x] GitHub's two email privacy settings are on.
- [x] The owner made the repository public on 2026-12-03; the settings of
      Group 7 of owner-checklist.md are made.

## Patterns used

Key shapes: OpenAI and OpenRouter (`sk-`), GitHub (`ghp_`, `gho_`,
`github_pat_`), Grafana (`glc_`, `glsa_`), Cloudflare (`cfut_`), AWS
(`AKIA`), Slack (`xox…`), private key blocks, JSON web tokens, `Bearer` and
`Basic` headers with a long value. Assignments of a long value to a name
containing key, secret, token or password. Email addresses, phone numbers,
IPv4 addresses, home-directory paths. File names that usually hold secrets.

A pattern scan can miss a secret of an unusual shape. No secret was ever
handled in this repository's sessions, which is the stronger assurance.

## What was done (2026-12-03)

The owner chose to rewrite the address out of the history. A forced push
would not have been enough: GitHub keeps every pull request's commits in
refs of its own that a push cannot change, and the old repository had 21 of
them. So the owner chose a new repository.

- The old repository was renamed `bok1c4/portfolio-workspace-archive`. It
  stays private and keeps pull requests 1 to 21 and the original history.
- A new private `bok1c4/portfolio-workspace` was created and given the same
  history with every author and committer address replaced by the owner's
  GitHub no-reply address. Only `main` and the one unmerged branch were
  pushed.
- Checked from a fresh clone of the new repository: 78 commits, no
  pull-request refs, the personal address in no commit, message or file,
  and the files on `main` identical to the old `main`.
- This repository's git setting `user.email` on the owner's machine now
  holds the no-reply address, so new commits do not bring the old one back.

Every commit identifier changed. Identifiers quoted in older documents and
in the archive's pull requests do not exist in the new repository.

Still for the owner:

- Turn on "Keep my email addresses private" and "Block command line pushes
  that expose my email" in GitHub's email settings, so no machine can push
  the address by mistake.
- Never make the archive public, and do not push any old local branch to
  the new repository. Old branches still exist in local worktrees on the
  owner's machine.

## The history was cleaned as well (2026-12-03, later the same day)

The owner then decided that the details of the home server should not be
readable in older versions of the files either (OQ-043, OQ-044).

- The coordinating session trimmed the current files in `shared/`; platform
  shortened one constraint in its brief with the owner's approval.
- About fifteen lines across five files carried the details. In every commit
  each was replaced by its trimmed wording, or removed where it had none.
- Because the repository already had pull requests, whose commits GitHub
  keeps where a push cannot change them, the cleaned history was published
  as a fresh repository once more. The previous one is now
  `bok1c4/portfolio-workspace-archive-2`, private, with its pull requests 1
  to 6. The first archive is unchanged.
- Checked from a fresh clone of this repository: 97 commits, only `main`, no
  pull-request refs; none of the removed terms and no personal address in
  any object; the files on `main` identical to those before the cleaning.

Every commit identifier changed again. Both archives must stay private.
