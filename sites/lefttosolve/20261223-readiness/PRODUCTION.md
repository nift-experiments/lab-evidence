# Production integration and rollout plan

Status: proposal for discussion with Left to Solve. Nothing in this document
changes the upstream site; the experiment remains an independent static
catalogue migration. Measured results are in the 24 December production-readiness
evidence bundle and the Lab report.

## Goal

Keep the existing Left to Solve application as the authority for accounts, desk
leases, proof submissions, verdicts, credits, reviews, proposals, live status
and community workflows. Use Nift to publish the large, mostly read-only
mathematical catalogue and static agent briefs quickly and cheaply. The existing
canonical URLs must continue to work for search engines, users and agents.

## Proposed request ownership

Keep the existing `open-math-agents` Worker on `lefttosolve.com` (and its
existing redirects/domains). Add a static-catalogue branch before application
rendering, or route the static paths to a dedicated catalogue origin:

| Request | Owner |
|---|---|
| `GET /`, `/programs`, `/programs/<source>`, `/p/<id>` (HTML problem page), `/p/<id>/agent.txt` | Nift static catalogue |
| `GET /search-data.json`, `/sitemaps/*`, `/sitemap.xml`, `/robots.txt`, static `/assets/*` | Nift static catalogue |
| `/api/*`, authentication/session routes, desk/lease writes, submissions, verdicts, credits, reviews, proposals, physics/biology desks, any non-GET request | Existing upstream Worker |
| Dynamic per-problem sections/actions (lease, submit, comments, verdict history, live status details) | Existing upstream Worker or links/navigation to its existing routes |

The exact static-path allowlist must be agreed after auditing the current Worker
route table. Static ownership should be an allowlist, not a catch-all `/*`
replacement, so new upstream dynamic routes keep working without touching the
static deployment. Keep `/www` and legacy-domain redirects, canonical headers,
trailing-slash behaviour and `agent.txt` content type (`text/plain; charset=utf-8`)
compatible.

### Live status without giving up static rendering

The Nift pages are snapshots. A production catalogue can add live status
progressively:

1. Static HTML renders the problem page, exact Lean target, statement, briefs and
   snapshot notice immediately from the versioned publication.
2. Add a small read-only upstream endpoint, for example
   `GET /api/catalogue-status?ids=<id1>,<id2>&fields=kind,claimed,solved,leased,verdict`.
   It reads the existing authoritative D1/KV/Supabase status sources and returns
   a compact JSON map with short `Cache-Control` and ETag/version metadata. It
   must not expose user identities, desk private data or secrets.
3. A tiny same-origin script on static pages requests status only when a status
   region becomes visible (or on idle), updates the badge/status text and links
   to the upstream action page when actionable. Errors fail open to the static
   snapshot notice and never block reading the statement/Lean target.
4. Never cache personalised or authenticated responses in the static page. A
   user-triggered action always goes to the existing Worker.

This gives fast static reads while keeping solved/claimed/lease/verdict state
fresh and owned by upstream. Existing dynamic sections remain upstream links or
routes; they are not guessed or double-written by the static build.

## Hosting and Cloudflare fit

The output is 125,760–125,816 files (about 710–753 MB including briefs,
KaTeX/fonts and assets). That is a normal object-storage/CDN workload, but it is
not a conventional small static-site upload:

- **Option A — existing Worker + R2/CDN catalogue.** Put versioned static
  catalogue files in an R2 bucket (or a static origin) and have the existing
  Worker serve matching GET paths from that binding/cache, falling back to the
  current application for everything else. Cache immutable hashed assets for a
  long time; cache HTML briefly and purge changed paths. This keeps one domain
  and lets the Worker own redirects and dynamic routes. Verify Worker CPU/subrequest
  and R2/cache economics during canary.
- **Option B — dedicated static origin/CDN behind the same domain.** Serve the
  Nift output from nginx/object storage behind Cloudflare's CDN, using the Worker
  only for dynamic prefixes (or routing static prefixes to the origin). This is
  straightforward operationally and avoids platform file-count limits, at the
  cost of a second deployment target and routing configuration.
- **Direct Cloudflare Pages/Workers Static Assets upload** must be checked
  against current product limits before adoption: the catalogue's >125k files
  are likely to exceed documented per-deployment file-count limits (Pages has a
  20,000-file limit; verify current Workers Assets limits too). Do not assume a
  drag-and-drop Pages deployment will hold the complete catalogue. A 125k-file
  R2/Worker or CDN-origin design is the realistic default.

The SPA/app Worker's existing `assets.runWorkerFirst` configuration is close to
the inverse of this split (it deliberately keeps the Worker first for almost
all paths). Add explicit catalogue routes/allowlist entries rather than
replacing that setting blindly. Keep the existing D1/KV/R2/Supabase bindings and
secrets unchanged; the static build needs none of them.

## Content synchronisation and deployment

1. **Upstream update detection:** trigger CI on an upstream catalogue commit or
   schedule, pin the upstream revision, and build `data/gen` in a clean
   environment (the source corpus is not vendored).
2. **Incremental preparation:** restore the preparation cache
   (`.nift/prepare-state.json` and generated content/output metadata) from CI
   cache or object storage. Run `python3 tools/prepare.py`; it fingerprints
   records, preserves unchanged file mtimes/bytes, updates changed pages,
   briefs, programmes, indexes, search, sitemaps and tracked metadata, removes
   deleted records, and records phase timings. On a cache miss/corruption it
   falls back safely to a full deterministic generation.
3. **Nift build:** use the selected incremental mode (hybrid if the campaign's
   performance, correctness and portability gates pass; otherwise hash/modified
   as documented). `nift build` updates affected outputs; `--all` is available
   for verified recovery/clean builds.
4. **Validate before promotion:** exact route inventory, briefs/programmes,
   statement samples, internal links, JSON-LD/canonical, search/filter smoke,
   deletion checks (no stale pages), and incremental-vs-clean output equality.
   For a data change, verify preparation output and Nift output against an
   independent clean build before enabling automatic promotion.
5. **Publish atomically:** upload a new immutable output version with a manifest
   of object keys/hashes; promote by atomically switching a version pointer or
   deployment version. Upload only changed objects where the target supports
   content-addressed/sync deployment. Purge CDN cache for changed HTML indexes,
   changed problem/programme URLs, `search-data.json`, sitemaps and any page
   whose live-status endpoint changed. Keep at least the previous good version.

### Solved/removed pages and SEO

When a problem becomes solved or is removed from the upstream catalogue, decide
the public URL policy before launch. The static build removes the generated page
and brief because the catalogue no longer lists it, but inbound links and search
indexes may still point to `/p/<id>`. Production should either keep a terminal
page explaining the updated status with a link to the proof/upstream record, or
redirect to the upstream canonical URL; a silent 404 is not ideal for a
mathematical reference site. Preserve this policy in route validation.

## Rollback and recovery

- **Static rollback:** switch the catalogue version pointer/deployment back to
  the previous immutable version; purge changed paths. No rebuild is required.
- **Instant fallback:** keep a Worker feature flag that routes all traffic to
  the existing upstream application if static publication, the status endpoint
  or routing is unhealthy. This is the lowest-risk launch mode for a canary.
- **Build recovery:** preparation writes every generated file atomically only
  when bytes differ; a killed preparation leaves prior complete files intact and
  the next run repeats unfinished records. Interrupted Nift builds are repaired
  by rerunning `nift build` (or `--all` if metadata is damaged) and compared
  with a clean reference.
- **Data rollback:** redeploy the previous publication version and retain the
  previous upstream revision; do not mutate generated outputs in place.

## Validation, monitoring and security

- Health checks: home, a sample problem page, an agent brief, a programme page,
  static assets, a dynamic API route, search data and status endpoint. Assert
  canonical URLs, content-type, cache headers, status codes and expected body
  markers.
- Synthetic browser check: search loads on engagement, filters/sort work, KaTeX
  renders, no console errors/overflow at mobile/desktop sizes, axe checks pass.
- Build metrics: record preparation phases, Nift time/RSS, changed/removed
  counts, metadata cache size and publish diff size per update.
- Alert on stale publication version, failed validation, missing briefs/routes,
  stale status endpoint or cache-purge failures.
- Security: static build has no secrets and no write paths. Authentication,
  rate limits, submission validation, credits and secrets remain in the existing
  Worker. Do not expose private desk/account data in any status overlay.

## Rollout sequence

1. Canary on a staging origin/subdomain with the same URL paths; verify route
   parity, headers, live-status overlay and dynamic fallbacks.
2. Shadow-publish daily from upstream while the production Worker still serves
   today's site; measure full/incremental update time, diff size and cache
   behaviour.
3. Enable the static catalogue branch for a small percentage (or an internal
   worker route) with instant Worker fallback; monitor errors/latency/SEO.
4. Promote fully once validation, rollback rehearsal and load/caching tests pass;
   keep the upstream application as the authoritative platform.
