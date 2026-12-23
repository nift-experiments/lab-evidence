# LeftToSolve — fresh Nift v4.20.0 migration campaign, 23 December 2026

Independent experiment; not affiliated with or endorsed by LeftToSolve or the
upstream open-math-agents project.

## Pinned inputs

- Upstream: `https://github.com/lefttosolve2/open-math-agents` at
  `4996fd5106b235350f9e7a0e523d75e610077261` (2026-12-23 01:56:13 +0000).
- `package-lock.json` SHA-256:
  `6d54b248b4dcdae52984a37c012010567821c97a03299144beb25d4f6c944305`.
- Generated data hashes and versions are in `source-manifest.json`
  (`cards.json`, `cards.txt`, `catalog.sql`, `catalog-mo.sql`).
- Nift binary: official Linux **v4.20.0**, SHA-256
  `5ad21fd3eb4346be7e91ab160e75ee284c76de317036e3c7f96da50ee91a0d31`.
- Migrations (both zero npm dependencies; pinned corpus not vendored):
  - faithful `nift-experiments/lefttosolve` at
    `c5858f7763b9547d11bddeb37d2c42fe024bf098`
  - agent `nift-experiments/lefttosolve-agent` at
    `610022e3c461a9b215ba26d7a185785caab4a7f6`

## Host

Linode `114545234`, `g6-dedicated-4`, `ap-southeast` (Sydney), Ubuntu 24.04.5,
4 vCPU AMD EPYC 7713, 8 GiB RAM, 160 GB disk. All upstream baseline,
migration authoring/verification, build/incremental/serving/search benchmarks,
and lab report build/validation ran on this single host. Node v24.22.0, Python
3.12.3, nginx 1.24, wrk, Playwright Chromium, axe-core 4.10.2, autocannon 8.0.0.
The host was deleted after the campaign; see `teardown-receipt.json`.
List price US$0.108/hour; estimated campaign cost **US$0.35** for 3.252h
(actual provider invoice may round). Deletion returned HTTP 404 and the
instances list was empty (`[]`).

## Raw files

- `build-bench.json` — upstream install/build/warm/recovery and migration
  incremental series (3 repeats per edit scenario where repeated; recovery one
  sample).
- `final-build-bench.json` — clean-clone final fresh/warm full-pipeline
  observations for both pinned migration commits.
- `load-bench.json` — wrk 20 connections, 10 s per sample, 3 samples per target.
- `search-bench.json` — Playwright Chromium search readiness, heap, resource
  transfer/decoding and UI queries/filters/sorts.
- `verify-routes.json`, `verify-sites.json`, `verify-samples.json`,
  `verify-axe.json` — route/content, responsive/browser, sample parity/links and
  axe-core results.
- `metrics.txt` — upstream/migration repository, generated-output, dependency,
  memory and cgroup measurements.
- `source-manifest.json` — exact commits, lockfile/generated-data hashes,
  toolchain versions.
- `logs/` — raw benchmark, preparation, build, verification, upstream
  install/build/seed/preview logs.
- `campaign-results.json` — compact derived summary assembled from the raw files.

## Campaign summary

- Corpus: 62,848 catalogue rows; 23 solved overrides → **62,827** listed problem
  routes (46,123 open, 9,480 known, 7,142 unformalized, 82 warmup), 33 source
  programmes, 61,637 statements, 55,685 Lean declarations.
- Both migrations generate 62,827 problem pages, 62,827 agent briefs and 33
  programme pages, plus home/programmes/search/sitemaps/robots. Exact route
  verification: `bad_checked: 0`, zero missing/extra pages or briefs/programmes.
- Faithful retains upstream CSS, fonts, KaTeX and MiniSearch; agent is custom
  CSS/vanilla JS + compact linear search + parallel 4-worker Python preparation.
- Final clean-clone fresh pipeline (prep + Nift full build), seconds:
  - upstream `npm run build:vinext`: `[34.501, 20.679, 20.467]`, median **20.68**
    (first Vinext/JIT warmup outlier); warm `[20.687, 20.726, 20.405]`.
  - faithful: total `[111.989, 93.081, 93.991]`, median **93.99** (prep
    `[96.467, 82.538, 82.872]`, build `[15.522, 10.543, 11.119]`); warm
    `[9.633, 9.686, 9.649]`.
  - agent: total `[60.888, 52.287, 52.073]`, median **52.29** (prep
    `[42.360, 41.586, 41.713]`, build `[18.528, 10.701, 10.360]`); warm
    `[9.991, 10.148, 9.386]`.
  - **Comparability:** upstream `build:vinext` does not prerender the 62,827
    problem pages; Nift totals produce the entire static catalogue plus search
    and briefs. Nift's build phase (~10–11 s) is faster than upstream's
    app-only build, but total pipeline time is dominated by Python preparation
    (especially faithful's serial pass). This is not an equal-output benchmark.
- Incremental Nift observations (median / range): no-op ~0.15–0.16 s; single
  route edit ~0.23–0.25 s; ten edits ~0.22–0.24 s; shared template edit
  ~10.4–10.6 s; removal of one record followed by build removes its output
  (~0.58–0.59 s); interrupted full build recovery ~27.3–27.8 s.
- Serving (wrk, 20 conns, 10 s, median of 3): upstream problem page **387 rps**,
  p50 ~49 ms (warm local Wrangler Worker cache HIT); faithful problem **8,356
  rps**, p50 2.17 ms; agent problem **8,192 rps**, p50 2.28 ms; upstream search
  API **246 rps**, p50 74.9 ms; faithful home **7,386 rps**; agent home **7,390
  rps**. Upstream is a local Vite preview/Worker cache, not Cloudflare edge;
  migrations are nginx static files on the same 4-vCPU host.
- Search: faithful ready **6.29 s**, JS heap **245.8 MB**, index 23.89 MB raw /
  8.11 MB gzip; agent ready **1.08 s**, heap **78.8 MB**, index 19.59 MB raw /
  6.48 MB gzip. Browser UI query timings ~0.19–0.25 s including Playwright/DOM
  overhead. Filter/source/kind/sort checks pass. Result counts differ from
  upstream FTS and each other (e.g. “twin primes”: 183 faithful / 171 agent vs
  upstream API 209; “graph”: 1,487 / 2,216) due to different search/index
  behavior; not claimed identical relevance.
- Footprint: upstream checkout ~8.7 GB (proofs 5.0 GB etc.), 861 MB
  `node_modules`, 177,862 tracked files, needs Cloudflare Worker + D1 + KV +
  Supabase; faithful public 753 MB / 125,816 files / 1,887 authored lines / 0 npm
  deps; agent public 711 MB / 125,760 files / 765 lines / 0 npm deps. Warm
  full-build cgroup peak (includes charged cache): upstream 2.17 GB, faithful
  1.89 GB, agent 1.85 GB; individual build process RSS ~0.44–0.47 GB.
- Verification: 9/9 sample statements equal upstream normalized after wrapper;
  80 checked internal links, 0 broken; Playwright 390/1280 px home/problem/
  programme/brief checks no overflow/console errors; KaTeX on samples; valid
  JSON-LD; axe-core zero violations for both migrations (upstream problem page
  has one serious `scrollable-region-focusable`). Representative samples and
  link checks are not a claim that all 62,827 pages were individually
  pixel-tested.
- Scope limits: static public catalogue only. Upstream dynamic desk leases,
  auth/accounts, proof verdict/credits/reviews/proposals/submission APIs,
  live/solved/research/map/news/papers/letters/biology/physics/challenges
  services are not reimplemented. Both migrations link to upstream for these
  surfaces where relevant; see `KNOWN-DIVERGENCES.md` in each repo. No Nift
  core optimisation or v4.21 work was performed.

## Reproduce (on a fresh clone)

```sh
git clone https://github.com/nift-experiments/lefttosolve.git
git clone https://github.com/nift-experiments/lefttosolve-agent.git
# obtain upstream read-only at the pinned commit with data/gen built:
export UPSTREAM_DIR=/path/to/open-math-agents
cd lefttosolve            # or lefttosolve-agent
python3 tools/prepare.py
nift build --all
# incremental checks: nift build
# serve public/ with nginx mapping /p/<id> -> /p/<id>.html
```

`data/gen`, `content/` generated outputs, `public/p`, `public/programs`,
`public/agent`, `public/search-data.json`, `public/sitemap*` and tracked cache
metadata are generated and ignored by Git. Vendored original styling/fonts/KaTeX
and notices are committed; corpus text is not redistributed in the migration
repositories.
