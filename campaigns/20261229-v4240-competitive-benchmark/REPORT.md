# Nift v4.24.0 benchmark refresh

Released Nift **v4.24.0**, release source commit
`b1c5d875d00fba06e6851f54e579c109468250ec`, Linux archive SHA-256
`704d397fd8b7c1a41c6f0eb39b211e19b94f6b0acac6b208bacb10f297f2e642`, extracted
executable SHA-256
`43f8c7767b05923360f1ea9abf7c6754eb75179188ad608fa379af79aa637b92`
(`Nift v4.24.0`). Same-host baseline binaries were official v4.23.0
(`0cc22a835dc22474f8b38bbfccf24e72a770856741715495fc9756d45088d2a9`) and
v4.22.0 (`3e890ff16455873af590fdd774615d02642ab04fb7233887c93ab103f69d8f47`).
No Nift core code was modified for this campaign.

## Infrastructure and scope

All measured workloads ran on fresh Sydney (`ap-southeast`) Ubuntu 24.04.5
Linodes with kernel `6.8.0-155-generic`, AMD EPYC 7713 vCPUs. This campaign used
**dedicated-CPU** hosts for controlled comparison: `g6-dedicated-4`
(4 dedicated vCPU / 8 GiB) for the website suite and build/template/scripting
regression refresh, and `g6-dedicated-8` (8 dedicated vCPU / 16 GiB) for the
VM/incremental/cancellation host and for the large-project host with a 1 TiB
ext4 volume (134M inodes). `g6-dedicated-16` was unavailable under the account
plan limit at provisioning, so the large host used `g6-dedicated-8` and
completed all fixtures including 10M pages. The hardware change from the
retained shared-CPU v4.23 series is explicit; v4.22/v4.23/v4.24 baselines and
competitors were rerun on the same dedicated hosts where a direct comparison is
published. Historical v4.23/v4.22 series remain separately labelled and are
not silently re-hosted.

Refreshed with the official binary: website generator (100/1,000/10,000-page
minimal comparison, production profiles, cgroup memory, development/browser
feedback, agentic workflows, recovery and shared-data incremental), direct
v4.22/v4.23/v4.24 targeted builds, project-level legacy/VM template engine
configuration, supported incremental modes with same-host v4.22/v4.23/v4.24
baselines, 100k–10M tracking registries, full-build memory/timing scaling,
global validation, targeted scaling, batch additions/removals, metadata,
graceful cancellation and recovery at 100k/1M, build systems, template engines
and scripting regression verification. Shell, filesystem automation,
concurrency and task runners were unaffected and retain their historical
v4.18/v4.19 evidence.

All four campaign Linodes and the 1 TiB volume were deleted and verified absent
by HTTP 404; estimated campaign spend was **US$2.03** (`teardown.json`).
Unrelated hosts belonging to other concurrent sessions were not touched.

## Website generator

10,000 minimal pages, all-core same host, five samples + one warmup (median):

| Generator | Fresh fixture ms | Warm full ms |
|---|---:|---:|
| Nift | **1,381.5** | **870.1** |
| Hugo 0.170.1 | 1,977.4 | 1,930.4 |
| Astro 7.4.13 | 92,915.0 | 90,904.9 |
| VitePress 1.6.4 | 117,567.4 | 115,359.6 |

Nift incremental medians at 100 / 1,000 / 10,000 pages: no-op
**6.8 / 19.7 / 147.3 ms**, one page **8.4 / 22.3 / 156.8 ms**, shared template
**20.4 / 123.7 / 1,143.5 ms**. Explicit targeted builds (v4.24, separate
same-host cohort) were **6.48 / 12.32 / 67.91 ms** and byte-validated against a
full rebuild. Output/route correctness passed for every sample. Production
profiles (1,000 pages, fresh, five samples) retained exact cgroup peaks and
sampled working sets; Nift fresh medians ranged from **163.6 ms** (minimal) to
**353.3 ms** (heterogeneous), with wait4 RSS **8.9–40.1 MiB** and cgroup peaks
**12.9–60.7 MiB**. The memory pattern across profiles remained consistent
(smaller than v4.23's historical profile range, with heterogeneous content the
heaviest); the same host was not used for a v4.23 website rerun, so this is a
v4.24 profile result rather than a cross-campaign subtraction. Shared-data
incremental measured **186.5 ms** at 1,000 pages and **1,767.7 ms** at 10,000
pages, with output equal to a full rebuild. Browser-visible development
feedback, persistent 100-edit sessions, agentic workflows and recovery were
refreshed and passed; Nift requires explicit reload and makes no HMR claim.

### Direct targeted comparison (website fixtures and large projects)

On identical website fixtures, root-page (`nift build /`), individual
record-page, ten-target and post-content-change builds were all correct and
close across v4.22/v4.23/v4.24 (e.g. 10,000-page record target 54–56 ms and
root target 55–57 ms across all three; the packed page-cache path is not active
at that size). The v4.23 targeted-build regression is clearly visible once the
packed large-project path is exercised; see below.

## Template engines and legacy vs VM

Embedded full template-engine matrix (375 cells, 17,950 measured observations,
750 warmups; source `b1c5d875…`) passed audit, corpus hashes and byte checks.
Project-level `template-engine: legacy|vm|vm-strict` and environment precedence
were verified. Six 50,000-page museum templates were 100% VM-admitted, fell
back on 0 pages, and produced byte-identical output; VM full builds improved
legacy by **−39.4% to −55.2%** (e.g. NHM faithful 16.89→7.56 s; Smithsonian
agent 13.04→6.47 s; Museums Victoria faithful 11.85→5.80 s). The crossover
remains workload-dependent: content-heavy pages were **+584.8%** slower under
the VM (45.6→312.2 ms at 200 pages), simple 10,000 pages were 15.6% slower,
while repeated loops improved −27.2%. Museum incremental one-page builds were
roughly neutral (legacy 272–320 ms vs VM 250–267 ms) and targeted builds were
similar (~15–22 ms); shared-template and full builds retained VM gains on
admitted templates. Full-build RSS was slightly higher under the VM in the
museum cells (roughly +3–8 MiB typical; e.g. NHM agent 45.1→49.7 MiB). Legacy
remains the default.

## Incremental modes and same-host continuity

On 10,000 pages (same dedicated host and fixture), v4.22 / v4.23 / v4.24
no-op medians were: `modified` 149.1 / 162.0 / 164.8 ms, `hash`
502.9 / 405.2 / 440.7 ms, `hybrid` 488.7 / 204.1 / 220.6 ms. v4.24 retains
the v4.23 hybrid improvement over v4.22 original hybrid (roughly 2.2× faster
no-op) with small same-host differences versus v4.23 on this fixture (within
about 8% and preserved in direction; no claim that every cell is faster).
`hybrid` no longer rebuilds output on timestamp-only changes; timestamp-
preserving content changes are detected by `hash` and `hybrid` (modified
retains its documented mtime contract boundary). `hybrid-exp` remains a
compatibility alias matching hybrid built counts and output equality. A
100-page batch scenario, repeated ten-cycle edit/build runs and page
additions/deletions all rebuilt the expected pages and matched a clean full
rebuild. Repository-copy, git-checkout and missing/corrupt metadata scenarios
recovered correctly locally; the v4.23 cross-machine transfer evidence remains
retained and was not rerun.

## Large-project tracking and global validation

Tracking registry mutations (100k–10M entries, v4.23 vs v4.24 same host) were
preserved: batch add-1k ~232–286 ms, remove-1k ~55–70 ms, add-5k
~1.01–1.18 s, remove-5k ~0.17–0.21 s across both binaries. The dedicated
2,000-overlay then add-1,000 cliff stayed flat at **232–275 ms** from 100k to
10M; explicit maintenance compaction at 10M took **28.7 s / 2.86 GiB** and
rewrote canonical state once. At 10M, metadata storage was 732.8 MiB
`tracked.json`, 504.6 MiB `tracked-cache.bin` and 1,238.6 MiB total `.nift` in
9 files.

Full-build peak memory (`build --all`, content-only synthetic NHM-shaped flat
and Smithsonian-shaped 256-shard fixtures, same host):

| Pages | Layout | v4.23 wait4 RSS MiB | v4.24 wait4 RSS MiB | Change |
|---:|---|---:|---:|---:|
| 100,000 | NHM flat | 110.9 | **71.7** | −35.3% |
| 500,000 | NHM flat | 542.5 | **342.7** | −36.8% |
| 1,000,000 | NHM flat | 1,076.0 | **584.7** | −45.7% |
| 5,000,000 | NHM flat | 5,174.8 | **2,925.3** | −43.5% |
| 10,000,000 | NHM flat | not rerun (v4.23 engineering ref 10,434) | **6,088.3** | — |
| 100,000 | Smithsonian 256-shard | 103.9 | **60.4** | −41.8% |
| 500,000 | Smithsonian 256-shard | 464.2 | **258.4** | −44.3% |
| 1,000,000 | Smithsonian 256-shard | 929.0 | **473.4** | −49.0% |

The 5M independent measurement reproduces the engineering improvement
(5.04→2.80 GiB there; 5.05→2.86 GiB here). The 10M v4.24 build completed
independently (2,880.8 s, 5.95 GiB wait4 RSS / 8.66 GiB cgroup peak including
charged file cache); the v4.23 10M row is the engineering reference on a
different host/fixture and is not presented as a same-host subtraction.
Full-build times were broadly similar (e.g. NHM 1M 116.8→113.2 s, 5M
1,279.8→1,311.9 s; Smithsonian 1M 115.6→138.6 s, showing host/order
variability). Global warm no-op/status medians were essentially preserved with
mixed small differences at ≤5M (NHM 1M no-op 844.2→857.6 ms, 5M no-op
3,983.9→4,148.5 ms; 10M no-op 44,464.9→36,285.6 ms and status
26,763.6→26,320.8 ms) while retaining the v4.23 improvements over historical
v4.22. Cold-cache no-op and full-project 1,000-page add/remove builds were also
comparable. The `modified`/`hash`/`hybrid` contracts and metadata packing were
preserved.

### Targeted-build regression and v4.24 correction

Same directed host and prepared NHM-shaped state, median clean target build
(ms) / wait4 RSS (MiB):

| Pages | v4.22.0 | v4.23.0 | v4.24.0 |
|---:|---:|---:|---:|
| 100,000 | 16.9 / 8.1 | 34.2 / 19.9 | **16.4 / 8.2** |
| 500,000 | 15.9 / 8.0 | 135.1 / 67.5 | **17.5 / 8.2** |
| 1,000,000 | 16.2 / 8.0 | 271.3 / 127.4 | **18.7 / 8.1** |
| 5,000,000 | 14.3 / 7.9 | 995.3 / 637.0 | **14.3 / 8.2** |
| 10,000,000 | 15.9 / 8.0 | 1,981.2 / 1,268.5 | **16.0 / 8.0** |
| Smithsonian 1M | 15.2 / 8.1 | 299.1 / 117.8 | **15.8 / 8.2** |

The regression is unmistakable for v4.23 and the v4.24 correction restores
flat, v4.22-level time and memory through 10M. Edit/restore and multiple
targets follow the same pattern (10M: v4.23 edit/restore 2,278/2,204 ms vs
v4.24 18/20 ms; 10 targets 2,249 vs 24.5 ms; 100 targets 2,263 vs 61.0 ms).
Deterministic `NIFT_TARGETED_STATS` on v4.24 shows the partial tracked path and
`pack_materialized=0`; no full page-cache load. 10M full-build state metadata
was 3,105 MiB total in 12 files.

## Cancellation and resumable recovery

Graceful cancellation (official v4.24.0, prepared NHM-style fixtures,
SIGTERM at ~10/50/90%):

| Pages | Point | Full s | Signal→exit ms | Preserved / pending / rebuilt | Unnecessary | Resume s | Combined s vs full | Output equal |
|---:|---|---:|---:|---|---:|---:|---|---|
| 100k | 10% | 8.05 | 250.7 | 10,459 / 89,541 / 89,541 | 0 | 7.78 | 8.90 s (110.7%) | yes |
| 100k | 50% | 8.05 | 287.4 | 50,761 / 49,239 / 49,239 | 0 | 4.85 | 8.90 s (110.6%) | yes |
| 100k | 90% | 8.05 | 410.6 | 90,548 / 9,452 / 9,452 | 0 | 1.86 | 9.54 s (118.6%) | yes |
| 1M | 10% | 94.40 | 7,959.5 | 100,505 / 899,495 / 899,495 | 0 | 96.56 | 114.25 s (121.0%) | yes |
| 1M | 50% | 94.40 | 5,119.5 | 500,208 / 499,792 / 499,792 | 0 | 56.64 | 99.38 s (105.3%) | yes |
| 1M | 90% | 94.40 | 5,008.8 | 901,140 / 98,860 / 98,860 | 0 | 20.93 | 95.43 s (101.1%) | yes |

Every resumed output matched the uninterrupted full-build tree digest, zero
unnecessary rebuilds occurred, pending counts exactly matched rebuilt counts,
and subsequent no-op (~100–1,345 ms), targeted (~7.5–13.6 ms) and real
edit/restore checks were correct. Resume wait4 RSS was higher than a full build
(96–106 MiB vs 67.5 MiB at 100k; 984–1,094 MiB vs 587 MiB at 1M), as the
release notes state. Combined cancellation + resume time was **not** shorter
than the uninterrupted full build in these runs; there is no such guarantee.
At 100k/50%, retained v4.23 had no graceful path (SIGTERM exit −15, unfinished
marker left, next build conservatively rebuilt all 100,000 pages in 12.05 s).
Abrupt v4.24 SIGKILL at 100k/50% also left the marker and required
conservative recovery (plain build rebuilt all 100,000 pages correctly, no
`--repair` needed). Graceful cancellation is clearly distinct from SIGKILL,
OOM or power loss.

## Build systems, template engines and scripting regression

Build systems rerun the full same-node plan (762 observations, 114 cells;
exact action sets and output hashes validated). Nift/Ninja no-op ratios were
**3.30×** at 1,000 light units and **3.36×** at 10,000; one-file leaf ratios
were 1.24× and 1.28×. Automated, template-engine and scripting suites all
passed their gates: 375 template cells / 17,950 measured observations / 750
warmups with 5,790 corpus hashes, and all 30 Runtime 2 verification cases
(`vm_executions=1`, `legacy_executions=0`). Scripting results are retained as
a v4.24 regression refresh; there was no scripting-runtime optimization
campaign. Shell, filesystem automation, concurrency and task runner series are
unchanged and retain their historical version/provenance labels.

## Limitations

- Host hardware changed to dedicated CPUs; direct cross-version comparisons
  rely on same-host reruns. Historical cross-campaign absolute values are
  contextual only.
- Large-project fixtures are synthetic content-only shape corpora without
  per-page context JSON to bound repeated I/O; they do not replace migration
  reports. v4.22 global validation was not rerun on this host; historical v4.22
  values remain from the v4.23 campaign. v4.23/v4.24 full-build comparisons
  are same-host through 5M; 10M v4.23 full-build memory is the engineering
  reference from a different host/fixture.
- 10M v4.24 full build is an expensive single observation (48 minutes) and was
  not repeated; all 10M correctness checks passed.
- `g6-dedicated-16` was blocked by an account plan limit; the large host used
  `g6-dedicated-8` (16 GiB) and the 1 TiB volume, with kernel reclaim/kswapd
  active during the 10M build. No OOM occurred.
- v4.23 cross-machine transfer was retained rather than rerun; v4.24 tested
  local repository-copy, git-checkout and missing/corrupt metadata paths.
- Cancellation uses one observation per point at 100k and 1M; combined time is
  not guaranteed shorter than an uninterrupted build and recovery memory is
  higher; no direct 17.5M cancellation/resume claim is made.
- Website production profiles are a same-host v4.24 series; the v4.23 profile
  values on their different shared host are historical context. No Nift core
  code was modified and no migration repository was touched.

## Evidence layout

- Website: `benchmarks/website-generator/20261229-v4240-allcore/`
- Build systems: `benchmarks/build-systems/20261229-v4240/`
- Template engines: `benchmarks/template-engines/20261229-v4240/`
- Scripting: `benchmarks/scripting/20261229-v4240-bench/`
- Template engine legacy/VM: `benchmarks/template-vm/20261229-v4240/`
- Incremental modes: `benchmarks/incremental-modes/20261229-v4240/`
- Large project/tracking: `benchmarks/large-project/20261229-v4240/`
- Cancellation/recovery: `benchmarks/cancellation/20261229-v4240/`
- Campaign report/raw copy/teardown: `campaigns/20261229-v4240-competitive-benchmark/`
