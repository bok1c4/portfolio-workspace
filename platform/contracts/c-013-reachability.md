# C-013: Reachability signal

How the site learns whether a demo on the stage 2 cluster can be used, so
that it can show the demo as offline, with a recorded demo in its place,
when it cannot (D-036).

- Contract: C-013, "Reachability signal: the health address the site
  checks to learn whether a demo on the home server can be reached, and
  what it returns" (../../shared/CONTRACTS.md)
- Provider: `platform`. Consumer: `site`.
- Version: 0.1, a draft. Nothing may be built against it by `site` until
  it is Active (D-069).
- Status in the register: **Proposed**. Its location is proposed to the
  coordinating session in ../OPEN_QUESTIONS.md, P-024. It rests on R-074
  and R-075 of ../SPEC.md (amendment S-14, approved 2026-12-08) and on
  ../docs/design-stage-2.md (approved 2026-12-08). It becomes Active when
  `site`'s approved spec also refers to it.
- Written: 2026-12-09 (task T-36). Platform's side is built in
  ../cmd/health/.

## Rules

- **C013-1 Address.** `https://health.bok1c4.com/`, method GET, no
  parameters, no key. It is reached through the tunnel to the cluster
  (D-035); nothing else answers at that name.
- **C013-2 Answer.** HTTP 200 with `Content-Type: application/json` and
  this body, and no other field:

  ```json
  { "version": 1, "checked_at": "2026-12-09T10:00:00Z",
    "demos": { "probe": "ready" } }
  ```

  - `version`: the integer 1. A change that a consumer must act on raises
    it (see "Versioning").
  - `checked_at`: when the demos were last asked, UTC, RFC 3339, to the
    second. It may be up to 15 seconds old.
  - `demos`: one entry per demo on the cluster, keyed by a name of
    lower-case letters, digits and hyphens; the value is `ready` or
    `not_ready`. A demo is `ready` when its own readiness address answered
    2xx within 1 second at `checked_at`.
- **C013-3 Offline.** Any other outcome means every demo on the cluster is
  offline: no answer within 5 seconds, a network error, a status other
  than 200, a body that is not the JSON above, or a `version` the
  consumer does not know. When the home server is off, Cloudflare answers
  with an error of its own or the request times out; the consumer does not
  need to tell these apart.
- **C013-4 Unknown demo.** A demo the consumer expects that is missing
  from `demos` is offline for the consumer. A demo in `demos` that the
  consumer does not know is ignored.
- **C013-5 From a browser.** The answer may be read by a page of
  `https://bok1c4.com`, the site's one origin as C-006 names it, from a
  visitor's browser: it carries `Access-Control-Allow-Origin` with that
  origin, and `Vary: Origin`. `https://www.bok1c4.com` is not the site
  (C-006) and is not allowed. Another consumer's origin is added only when
  this contract names it (pending questions (c) and (d)). (R-074,
  "proposed here, to be agreed with `site`".)
- **C013-6 Not cached.** The answer carries `Cache-Control: no-store`. A
  consumer asks at most once every 15 seconds for one visitor; the
  provider asks its demos at most once every 15 seconds whatever the
  number of requests.
- **C013-7 Nothing about the machine.** The answer names no machine, no
  part of it, no address and no load (R-082). Only the fields of C013-2.
- **C013-8 Measured.** Platform checks this address from outside every 15
  minutes and publishes how often it was reachable, as the home server's
  uptime, once G-6 is built (R-075). The consumer does not report it.

## Examples

Server on, the sample service ready:

```http
HTTP/1.1 200 OK
Content-Type: application/json
Cache-Control: no-store
Access-Control-Allow-Origin: https://bok1c4.com
Vary: Origin

{"version":1,"checked_at":"2026-12-09T10:00:00Z","demos":{"probe":"ready"}}
```

Server on, a demo starting: `"demos":{"probe":"not_ready"}`, shown as
offline.

Server off: no answer within 5 seconds, shown as offline.

## Versioning

A rule added that no consumer must act on (a new demo in `demos`, a new
optional header) keeps `version` 1 and raises this file's minor version.
Removing or renaming a field, changing a value's meaning, or a new value
besides `ready` and `not_ready` raises `version` and this file's major
version, and is agreed with every consumer first.

## Pending questions

- (a) For `site`: whether it asks from the visitor's browser (C013-5) or
  from somewhere else; R-074 proposed the browser.
- (b) For `site`: the names it expects in `demos`. Today only `probe`;
  Odoo's name comes with C-008.
- (c) For `odoo-copilot`: whether its chat app, on its own origin, reads
  this address to learn that the demo cannot be reached (its OQ-031), and
  that origin.
- (d) For `doc-intake`: whether its review pages, on their own origin,
  read it, and that origin.
