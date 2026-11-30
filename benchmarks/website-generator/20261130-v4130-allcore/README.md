# Nift v4.13.0 website-generator all-core campaign

This replaces the accidentally single-CPU website report with the established
all-core methodology. Only the web-generator benchmark was rerun.

## Method

- One fresh g6-standard-4 Linode, us-east, AMD EPYC 7713, 4 vCPU / 8 GiB,
  Ubuntu 24.04.5, kernel 6.8.0-149-generic.
- All timed processes could use CPUs 0–3 (`affinity [0,1,2,3]`).
- Nift `build_threads=-1`; Hugo `GOMAXPROCS` unset; Astro and VitePress normal.
- 100 / 1,000 / 10,000 minimal pages.
- Fresh-fixture full builds, warm full builds, and Nift incremental
  no-op / one-page / shared-template.
- A separate, same-host serial explicit-target cohort at all three sizes.
- Five measured samples plus one warmup per full/incremental cell; five plus one
  per target/reference cell.
- Every build checks complete routes, titles, headings and body; incremental and
  target cases require full-rebuild byte parity and unchanged unrelated pages.
- Timing is C-supervised fork/exec-to-exit; RSS is Linux wait4 waited-child
  high-water, not aggregate process-tree memory. Shared dependencies/caches and
  OS caches are not reset; this is not machine-cold.

The only harness adaptation was worker configuration: `allcore413.py` changes
Nift `build-threads 1→-1`, removes `GOMAXPROCS=1`, and updates notes. Workloads,
timers, cleanup, oracles and sample counts are unchanged. Adapter receipts and
exact diffs are included.

## Tools

Nift v4.13.0 release binary `c1fa47ec...`; Hugo 0.170.1; Astro 7.4.13;
VitePress 1.6.4; Node.js 24.22.3. Official Linux release archive is
`d93760ba...`. See `machine-tools.txt` and `release-identity.json`.

## Results

10,000 pages, all-core medians: Nift 1.4365 s fresh / 1.0686 s warm at
17.8 MiB; Hugo 2.167 s / 2.189 s at 236.5 / 243.1 MiB; Astro 91.972 s /
94.637 s at 1572.7 / 1546.7 MiB; VitePress 116.367 s / 110.137 s at
2520.1 / 2486.1 MiB. Nift incremental: no-op 0.388 s, one-page 0.379 s,
shared-template 1.383 s. Explicit target at 10,000 pages: 0.196 s versus a
1.488 s fresh-full reference in the separate cohort.

No historical v4.12 comparison is part of the active public presentation.
The only material retained outliers are disclosed by the full min/max samples.
