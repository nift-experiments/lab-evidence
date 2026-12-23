# LeftToSolve migration attempt 1 (historical archive)

This archive preserves the original November 2026 LeftToSolve feasibility
experiments before the fresh Nift v4.20.0 migration campaign replaced them.

## Final repository identities

- `nift-experiments/lefttosolve` at `d1b6ae563214ea67ff6ae027145bdfc07d156921`
  (measured upstream and migrated robots generation to Nift).
- `nift-experiments/lefttosolve-agent` at `636663094c5a4c2708643ceae53382fe02a418af`
  (built and verified the listed static problem catalogue with Nift).
- Upstream pin used then: `lefttosolve2/open-math-agents` at
  `3edb0ca6cbccedacb2d75369a9ff1c2865b32340` (2026-11-30); the public upstream
  repository remains the authoritative source for that historical revision and
  is not duplicated here.

## Compact reproducibility bundles

- `bundles/lefttosolve-d1b6ae563214ea67ff6ae027145bdfc07d156921.bundle`
  SHA-256 `9cc3530c07e6240eec77d5c616468c9edfcd65b3174e1eb0970555c2fea7420d`
- `bundles/lefttosolve-agent-636663094c5a4c2708643ceae53382fe02a418af.bundle`
  SHA-256 `83c6127ac7ffc307d0d463e40667f039a7275228c813b1bf757ed55e6341f60a`

Clone with `git clone <bundle> <dir>` and inspect the historical commits without
reusing their implementation in the new v4.20.0 migration campaign.

## Useful prior findings

- Earlier upstream analysis found 37 page route modules and 23 handlers, with
  the problem page returning an empty `generateStaticParams()` at that pin
  (details from D1); the generated catalogue contained 62,636 distinct problem
  IDs (21,367 Open, 6,720 Known, 82 Warm-up, 34,467 Unformalized).
- The Vinext production build produced no static HTML in `dist`; a local
  seeded Worker smoke covered homepage, core/MathOverflow problem pages, agent
  text and problem API, without production Supabase/secret fixtures.
- A Nift 4.13.0 feasibility project rendered the listed 62,636 problem routes
  in 4.79 s wall / 196,492 KiB peak RSS from already-generated catalogue
  artifacts; this was a static catalogue feasibility test, not functional or
  visual parity.
- Previous timing and baseline notes are retained under `evidence/` for
  historical comparison only. The fresh campaign re-verifies the latest
  upstream source and datasets from scratch using Nift v4.20.0 on Linode.
