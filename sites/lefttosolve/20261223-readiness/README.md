# LeftToSolve — production-readiness and incremental optimisation campaign

Independent experiment; not affiliated with or endorsed by LeftToSolve or the
upstream open-math-agents project. Date: 23 December 2026. Nift v4.20.0
unmodified.

## Pinned inputs and final repositories

- Upstream: `https://github.com/lefttosolve2/open-math-agents` at
  `4996fd5106b235350f9e7a0e523d75e610077261`; package-lock and generated-data
  hashes in `source-manifest.json` (identical to the baseline campaign).
- Faithful: `nift-experiments/lefttosolve` at
  `dc0a233bfff9e1c5b29d2cd864af46c09d8dc3a7`.
- Agent: `nift-experiments/lefttosolve-agent` at
  `341606268e6362010620d4accfdaf9e0564e52aa`.
- Final committed Nift configuration in **both** repositories:
  `"incremental-mode": "modified"` (confirmed from `.nift/config.json`).
- Baseline evidence retained at commit
  `ca2feb98daa6480b4ae0aa6cfe2e32a3d4f41908` under
  `sites/lefttosolve/20261223-v420/`.

## Hosts

- Primary: Linode `114558009`, g6-dedicated-4, ap-southeast (Sydney), 4 vCPU
  AMD EPYC 7713, 8 GiB RAM, 160 GB disk, Ubuntu 24.04.5, Node v24.22.0, Python
  3.12.3, Nift v4.20.0, nginx 1.24, Playwright Chromium, axe-core 4.10.2.
- Portability: Linode `114562637`, same class/region, Nift v4.20.0 binary only.
- List price US$0.108/hour each. Both deleted at closure; API instances list
  verified empty `[]`. Estimated campaign cost **US$0.62** (primary 3.444 h =
  US$0.372; portability 2.278 h = US$0.246); see `teardown-receipt.json`.

## What changed in the migrations

1. **Incremental preparation** in both `tools/prepare.py`:
   - deterministic record fingerprints and `.nift/prepare-state.json` cache;
   - only changed/missing records are rendered; unchanged page/brief bytes and
     mtimes are preserved;
   - additions, removals, solved-status changes, programme/index/search/sitemap
     updates and stale-output cleanup are handled;
   - `--full` forces full rendering for clean comparison; `--timings` emits
     machine-readable phase timings; `data_manifest.json` is deterministic;
   - preparation state is gitignored cache; missing/corrupt state falls back to
     a full pass.
2. **Search improvements** in both `public/assets/js/search.js`:
   - search index fetch/construction is deferred until search/filter/tab
     engagement; server-rendered initial results remain visible;
   - faithful releases its temporary MiniSearch document array after indexing;
   - query/filter/sort semantics and result counts are unchanged.
3. **Production plan** committed as `PRODUCTION.md` in both repositories
   (copy included here): static catalogue ownership, existing Worker for
   dynamic services, live-status overlay endpoint, Cloudflare/R2 file-count
   considerations, sync/rollback/SEO and staged rollout.

## Incremental mode results (Nift-only, medians)

| Implementation / mode | Fresh full | Warm full | No-op | Single edit | Ten edits | Shared template | Nift metadata |
|---|---:|---:|---:|---:|---:|---:|---:|
| faithful modified | 13.95 s | 9.57 s | 170 ms | 203 ms | 204 ms | 10.48 s | 13.63 MB |
| faithful hash | 17.24 s | 16.73 s | 3.48 s | 3.46 s | 3.51 s | 24.20 s | 60.55 MB |
| faithful hybrid | 19.04 s | 16.77 s | 3.32 s | 3.50 s | 3.47 s | 23.92 s | 60.55 MB |
| agent modified | 14.59 s | 9.86 s | 168 ms | 207 ms | 208 ms | 10.87 s | 13.63 MB |
| agent hash | 17.28 s | 17.30 s | 3.43 s | 3.48 s | 3.42 s | 24.27 s | 60.55 MB |
| agent hybrid | 18.60 s | 17.10 s | 3.41 s | 3.56 s | 3.62 s | 23.72 s | 60.55 MB |

All modes produced output identical to the initial reference build. Modified is
fastest; hash and hybrid add per-consumer dependency hashing (~3.3–3.5 s no-op,
~60.5 MB Nift metadata vs 13.6 MB). Hybrid is not preferred. Final committed
config is modified for both; hash is the portable option when timestamps cannot
be preserved.

### Portability

Tested across a different checkout path on the primary host and on the second
Linode, with preserved mtimes and with source/template mtimes shifted to a new
date. Every run's output hash matched the reference. With preserved mtimes all
modes reused state (no-op). With shifted mtimes, hash mode still reused state
(no-op) while modified and hybrid correctly rebuilt. See
`portability-summary.json` and `path-*.json` / `host-*.json`.

## End-to-end incremental publication (preparation + Nift, medians)

| Scenario | Faithful prep / Nift / total | Agent prep / Nift / total | Search update (faithful / agent) |
|---|---:|---:|---:|
| No upstream data changes | 12.72 / 0.16 / 12.88 s | 12.57 / 0.17 / 12.75 s | 0.59 / 0.54 s |
| One changed problem | 12.95 / 0.55 / 13.49 s | 12.48 / 0.65 / 13.12 s | 0.98 / 0.85 s |
| Ten changed problems | 13.11 / 0.52 / 13.62 s | 12.78 / 0.50 / 13.28 s | 0.98 / 0.94 s |
| One newly solved problem | 13.30 / 0.58 / 13.87 s | 13.32 / 0.62 / 13.93 s | 1.04 / 1.01 s |
| One newly added problem | 13.13 / 0.66 / 13.78 s | 12.67 / 0.64 / 13.30 s | 1.03 / 0.91 s |
| One removed problem | 13.06 / 0.58 / 13.64 s | 13.06 / 0.60 / 13.65 s | 1.01 / 0.97 s |
| Shared template change | 12.69 / 10.95 / 23.64 s | 12.58 / 13.77 / 26.35 s | 0.66 / 0.54 s |
| Interrupted build recovery | prep 12.98 + recovery 24.07 = 37.06 s | prep 12.84 + recovery 26.65 = 39.49 s | — |

Notes: one changed statement renders 1 page + 1 brief; ten changed titles render
10 pages + 10 briefs plus 3 affected index/programme pages; adding one problem
changed 7 existing pages because difficulty levels are a global catalogue
dependency. Preparation still loads/fingerprints the full corpus (~4.5 s load +
~4.5 s record scan), setting a ~12–13 s floor. Interrupted recovery killed a
shared-template Nift build after 1.3 s and reran it; output converged correctly.

## Clean equivalence

A combined mutation (statement edit, added problem, solved problem, removed
problem) was prepared incrementally and built with Nift, then compared with an
independent clean `prepare.py --full` + `nift build --all` tree. Complete
generated-tree hashes matched:

- faithful: `5cada43af56ecb76d916fc5b1e814cb27c932e65f6bcdeca1a24df67fe9e174d`
- agent: `016470400bec5f32cadb6d93a62299bf79faf9e0b41e6502d29381df30f80c5c`

## Search results (Chromium, 1280×900, one observation)

| Measurement | Faithful | Agent |
|---|---:|---:|
| Initial page load | 720 ms | 574 ms |
| Search index requested before engagement | 0 | 0 |
| Initial JS heap | 2.20 MiB | 2.11 MiB |
| Initial page transfer (all resources) | 0.74 MiB | 0.31 MiB |
| On-demand search ready after focus | 7.28 s | 0.77 s |
| Active JS heap after index load | 221.59 MiB | 78.53 MiB |
| Search dataset raw | 22.78 MiB | 18.68 MiB |
| Search dataset gzip -9 | 7.70 MiB | 6.15 MiB |
| Resource load duration | 242 ms | 194 ms |
| Query evaluation (5 runs) | 15.8–46.3 ms | 16.5–24.5 ms |

Initial pages no longer download the index; on-demand search still downloads
and builds the full index. Faithful active heap fell from 245.8 MiB baseline to
221.6 MiB (~10%) after releasing temporary MiniSearch documents. Agent active
heap is similar to baseline (78.5 vs 78.8 MiB); on-demand readiness was 0.77 s
vs 1.08 s baseline. Result counts are unchanged from baseline and still differ
from upstream FTS (e.g. “twin primes”: 183 faithful / 171 agent vs upstream API
209). Filters/sort checks pass.

## Verification

- 62,827 problem HTML pages, 62,827 briefs, 33 programme pages, 62,827 search
  rows, 62,827 sitemap problem URLs; zero missing/extra; `bad_checked: 0`.
- 55,685 Lean targets checked in generated pages; structure/canonical/JSON-LD
  checks passed.
- Browser checks at 390/1280 px: no overflow, no console errors; KaTeX renders;
  lazy search works after engagement; 41/42 sampled internal links checked, 0
  broken.
- axe-core WCAG A/AA: 0 violations on home/problem/programme for both.
- Combined incremental-vs-clean equivalence passed for both migrations.

## Production plan

`PRODUCTION.md` (also in both repos) covers request ownership, existing Worker
retention, live-status overlay endpoint, Cloudflare/R2 file-count limits
(>125k files; Pages documents 20,000-file limit), content sync, atomic
versioned publish, rollback/fallback, SEO/solved-page policy, monitoring and
staged rollout. It is a proposal; no production integration was deployed.

## Raw files

- `modes-bench.json`, `metadata-footprint.json`, `portability-summary.json`,
  `path-*.json`, `host-*.json`
- `publication-bench.json`
- `search-bench.json`
- `verify-routes.json`, `verify-sites.json`, `verify-axe.json`
- `clean-equivalence-receipt.json`
- `campaign-results.json` (compact derived summary)
- `source-manifest.json`, `linode.json`, `teardown-receipt.json`
- `logs/` (raw benchmark, publication, search and verification logs)
- `PRODUCTION.md`
- `SHA256SUMS`

## Reproduce

```sh
git clone https://github.com/nift-experiments/lefttosolve.git
git clone https://github.com/nift-experiments/lefttosolve-agent.git
export UPSTREAM_DIR=/path/to/open-math-agents   # pinned commit with data/gen built
cd lefttosolve    # or lefttosolve-agent
python3 tools/prepare.py --timings   # incremental preparation
nift build                           # incremental Nift publication
nift build --all                     # full/recovery build
python3 tools/prepare.py --full      # force full preparation for clean comparison
# serve public/ with nginx; map /p/<id> to /p/<id>.html
```
