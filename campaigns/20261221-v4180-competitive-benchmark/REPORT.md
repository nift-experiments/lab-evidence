# Nift 4.18.0 competitive benchmark campaign — evidence report

Published release: **v4.18.0** (tag object `e4c5dcf4e2d27fd5e0824666a0335b1478e62237`, release commit `e4c5dcf4e2d27fd5e0824666a0335b1478e62237`); measured Linux executable SHA-256 `6e4b9421eda337f204544ba4cea11d361a80fed7645b82f4543cd6141855b9af`; archive `31be19c7abc02c75f756405999b91a3b93e3df85fac0832fe08d779f91e860ad`.

**Status:** all eight established suites produced complete evidence against the published v4.18.0 Linux executable on fresh g6-standard-4 hosts; the filesystem filter post-processing rescue is disclosed below. Raw evidence is preserved in canonical `nift-experiments/lab-evidence`. Historical comparisons use the v4.16.0 series (`20261219-v4160*`) and are descriptive; no outliers were removed.

## Method and infrastructure

| Item | Value |
|---|---|
| Hosts | 8 fresh g6-standard-4 shared-CPU Linodes, us-east, Ubuntu 24.04.5 LTS, kernel 6.8.0-155-generic, 4 vCPU / 8 GiB; one suite per host; all campaign hosts deleted with HTTP 404 verification |
| CPU models | scripting/template/concurrency: AMD EPYC 7642; website: AMD EPYC 7713; see per-suite host rows |
| Affinity / engine | scripting/shell/template pinned CPU 0; filesystem/concurrency/task/build/website CPUs 0–3; Runtime 2.0 default; website all-core build-threads=-1 and GOMAXPROCS unset |
| Budget / projected spend | US$10.00 authorized / US$1.63 projected; teardown receipt `teardown.json` |
| Lifecycle | All eight suites completed and produced raw evidence; outputs fetched before deletion; confirmed HTTP 404 per instance and API instance list checked |

**Filesystem post-processing note:** the generated filter supplement lacked `scripts/audit_distributions.py`; the parent suite copy was placed in `work/filter-suite/scripts`, the independent distribution audit was run after measurement (90 filter cells, 2,190 measured + 90 warmups, pass), and the evidence archives were packaged. No measured observations, fixtures or sampling decisions were changed. This mirrors the v4.16.0 rescue and is disclosed in `filesystem-postprocess-rescue.txt`.

## Correctness and coverage

| Suite | Coverage | Status / qualification |
|---|---|---|
| scripting | 260 jobs; 2600 measured + 520 warmups; 15 families | Runtime 2.0 verified cases 30; all VM True |
| shell | 76 startup cells + 141 workload jobs | workload measured 1275; startup repeated/fresh 4900/1680 |
| filesystem | 752 cells (662 primary + 90 filter) | measured 14264 + warmups 752; audits passed; rescue disclosed |
| concurrency | 608 supported + 32 unsupported cells | measured 10290 + warmups 1216; audit passed |
| task-runners | 93 cells / 31 configurations × 3 runners | measured 1434 + warmups 93; Nift lowest median in 31 configurations |
| build-systems | 291 cells | measured 8880 + warmups 468; 9 certification runs passed |
| template-engines | 375 cells; 17950 measured | independent audit pass True; exact corpus hashes 5790 |
| website-generator | 33 full cells + 6 targeted cells | full measured 165; targeted measured 30 |

## Regression analysis vs v4.16.0 baseline

Cross-version comparisons are descriptive: hosts were recreated and CPU models can differ. Counts below cover selected cells that have both current and v4.16.0 values.

| Suite | Comparable cells | Direction vs v4.16.0 | Note |
|---|---|---|---|
| scripting | 30 Nift cells | 0 faster / 30 slower | ratio 1.03–2.31×; worst sanity/noop/small 2.31× |
| shell (selected workloads) | 18 cells | 0 faster / 18 slower | ratio 1.07–1.26× |
| filesystem (selected) | 12 cells | 0 faster / 12 slower vs v4.16 | Nift best in 0/12 selected cells; ratio 1.07–1.22× |
| concurrency (selected) | 15 cells | 2 faster / 13 slower vs v4.16 | Nift best in 0/15; ratio 0.79–1.30× |
| task-runners (selected) | 12 cells | 0 faster / 12 slower vs v4.16 | Nift lowest in 31/31 configurations; ratio 1.20–1.68× |
| build-systems (selected) | 11 cells | 1 faster / 10 slower vs v4.16 | Nift best in 0/11 selected; ratio 0.65–1.44× |
| template-engines | 43 comparable Nift cells | 0 faster / 43 slower vs v4.16 | prepared-reuse gap rows 20 |
| website-generator | 33 full cells | 20 faster / 13 slower vs v4.16 | ratio 0.84–1.27× |

## Selected measurements

### Scripting

| Family | Size | Nift ms | Best participant | Best ms |
|---|---|---|---|---|
| sanity/noop | small | 5.82 | luajit | 2.17 |
| sanity/loops | large | 6.07 | luajit | 1.94 |
| sanity/function-calls | large | 10.89 | luajit | 1.87 |
| arrays-strings-hash/scan | large | 7.25 | luajit | 1.95 |
| arrays-strings-hash/frequency-count | large | 75.38 | luajit | 3.88 |
| arrays-strings-hash/sort-index | large | 70.81 | bun | 22.67 |
| arrays-strings-hash/map-set | large | 31.62 | luajit | 3.63 |
| dynamic-programming/fibonacci | large | 13.72 | luajit | 2.79 |
| graphs-trees-search/bfs | large | 103.53 | luajit | 21.14 |
| structured-data/json-transform | large | 108.27 | bun | 26.59 |

### Shell

| Workload | Nift ms | Best | Best ms | v4.16 Nift ms | Ratio |
|---|---|---|---|---|---|
| create-empty-100000 | 2,999.07 | nift | 2,999.07 | 2,634.21 | 1.14 |
| create-small-100000 | 10,005.48 | nu | 5,209.97 | 8,652.21 | 1.16 |
| delete-selected-100000 | 2,910.76 | zsh | 2,331.97 | 2,584.17 | 1.13 |
| delete-tree-100000 | 3,086.32 | fish | 2,303.79 | 2,487.25 | 1.24 |
| copy-small-10000 | 725.73 | zsh | 579.23 | 623.71 | 1.16 |
| rename-selected-10000 | 490.90 | bash | 366.48 | 457.43 | 1.07 |
| concat-small-10000 | 309.87 | zsh | 117.58 | 262.05 | 1.18 |
| metadata-10000 | 94.88 | fish | 46.52 | 85.88 | 1.10 |
| traverse-100000 | 1,087.63 | nu | 277.46 | 953.76 | 1.14 |
| processes-1000 | 1,041.79 | fish | 780.51 | 896.70 | 1.16 |
| pipeline-8 | 14.03 | fish | 11.68 | 11.85 | 1.18 |
| arithmetic | 3.68 | nift | 3.68 | 3.05 | 1.20 |
| function-calls | 4.25 | nift | 4.25 | 3.38 | 1.26 |
| fibonacci-mod | 3.20 | nift | 3.20 | 2.76 | 1.16 |
| string-transform | 4.75 | nift | 4.75 | 4.18 | 1.14 |
| log-filter-group | 54.50 | zsh | 51.25 | 47.64 | 1.14 |
| source-tree-report | 255.56 | bash | 251.68 | 219.62 | 1.16 |
| selected-cleanup | 40.35 | fish | 37.57 | 34.83 | 1.16 |

### Filesystem automation

| Scenario | Source | Nift ms | Best | Best ms | v4.16 Nift ms |
|---|---|---|---|---|---|
| walk-1000 | primary | 18.00 | go | 5.67 | 16.05 |
| walk-10000 | primary | 159.87 | bun | 30.39 | 149.39 |
| walk-100000 | primary | 1,618.61 | bun | 218.21 | 1,423.66 |
| stat-10000 | primary | 271.36 | bun | 76.38 | 240.29 |
| filter-1-10000 | primary | 267.69 | go | 69.65 | 233.91 |
| filter-extension-10000 | filter | 253.17 | bun | 72.84 | 229.06 |
| read-10000 | primary | 1,679.25 | go | 242.68 | 1,480.00 |
| copy-10000 | primary | 991.76 | go | 603.52 | 835.02 |
| mirror-0-10000 | primary | 3,431.84 | go | 561.11 | 3,071.01 |
| mixed-10000 | primary | 1,134.21 | go | 312.84 | 1,011.00 |
| filter-prefix-100000 | filter | 2,803.59 | bun | 626.94 | 2,302.99 |
| filter-size-100000 | filter | 2,714.92 | bun | 648.80 | 2,339.28 |

### Concurrency

| Case | Nift ms | Best | Best ms | v4.16 Nift ms |
|---|---|---|---|---|
| schedule-1000 | 19.91 | go | 3.07 | 17.51 |
| tiny-1000 | 20.52 | go | 3.04 | 18.96 |
| fan-1000 | 21.12 | go | 3.14 | 20.97 |
| wait-100 | 28.79 | go | 12.41 | 27.89 |
| wait-1000 | 165.38 | go | 15.09 | 164.53 |
| cpu-4 | 377.29 | go | 16.95 | 355.75 |
| queue-10000-4-4 | 1,441.52 | go | 12.90 | 1,317.97 |
| atomic-4 | 7.93 | go | 1.07 | 10.04 |
| mutex-8-4 | 82.44 | go | 1.62 | 82.11 |
| process-100 | 90.51 | go | 38.22 | 84.57 |
| files-10000 | 140.61 | go | 73.46 | 148.84 |
| mixed-64 | 66.48 | go | 59.04 | 62.82 |
| nested-100 | 48.55 | go | 1.98 | 40.23 |
| failures | 1.61 | go | 1.04 | 1.24 |
| waiting-memory-1000 | 668.37 | go | 15.96 | 635.05 |

### Task runners

| Tasks | Size | Workers | Case | Nift ms | Turbo ms | Nx ms | v4.16 Nift ms |
|---|---|---|---|---|---|---|---|
| mixed | 20 | 4 | noop | 11.70 | 67.98 | 742.06 | 6.98 |
| mixed | 20 | 4 | leaf | 70.90 | 485.25 | 805.00 | 57.15 |
| mixed | 20 | 4 | full | 553.58 | 4,185.06 | 1,322.39 | 453.37 |
| mixed | 1000 | 4 | noop | 134.54 | 476.76 | 1,940.57 | 98.80 |
| mixed | 1000 | 4 | leaf | 198.94 | 846.85 | 2,109.28 | 156.65 |
| mixed | 1000 | 4 | full | 16,037.21 | 131,553.73 | 20,214.46 | 13,094.22 |
| mixed | 100 | 4 | full | 1,720.03 | 14,330.44 | 2,638.58 | 1,423.91 |
| mixed | 100 | 1 | full | 5,886.37 | 43,939.85 | 7,852.01 | 4,810.79 |
| mixed | 100 | 2 | full | 3,228.74 | 23,042.98 | 4,222.46 | 2,572.95 |
| tiny | 1000 | 4 | full | 1,869.92 | 117,374.92 | 12,437.61 | 1,541.19 |
| mixed | 20 | 4 | uncached-full | 540.47 | 4,289.58 | 1,320.83 | 451.38 |
| mixed | 20 | 4 | target-leaf | 69.82 | 504.12 | 764.37 | 54.56 |

### Build systems

| Graph | Size | Profile | Workers | Case | Make ms | Ninja ms | Nift ms | v4.16 Nift ms |
|---|---|---|---|---|---|---|---|---|
| native | 100 | light | 4 | noop | 5.77 | 4.54 | 14.75 | 10.25 |
| native | 1000 | light | 4 | noop | 42.46 | 19.19 | 62.45 | 52.50 |
| native | 1000 | light | 4 | leaf | 241.05 | 222.57 | 266.66 | 210.18 |
| native | 1000 | light | 4 | full | 5,980.92 | 6,454.25 | 6,722.87 | 5,445.56 |
| native | 10000 | light | 4 | noop | 646.17 | 182.01 | 530.37 | 452.37 |
| native | 10000 | light | 4 | full | 66,890.28 | 65,539.49 | 75,589.84 | 61,707.29 |
| native | 1000 | heavy | 4 | full | 16,387.27 | 16,930.11 | 16,447.80 | 14,344.51 |
| native | 100 | heavy | 1 | full | 6,185.42 | 6,297.87 | 6,393.78 | 5,740.61 |
| tiny | 1000 | light | 4 | noop | 10.79 | 13.59 | 52.39 | 51.00 |
| tiny | 10000 | light | 4 | full | 5,418.98 | 8,263.90 | 15,725.13 | 24,268.36 |
| tiny | 10000 | light | 4 | noop | 101.71 | 115.85 | 426.83 | 406.99 |

### Template engines

| Case | Engine | Mode | Current ms | v4.16 ms | Ratio |
|---|---|---|---|---|---|
| literal | nift | fresh | 3.960 | 3.120 | 1.27 |
| literal | jinja | fresh | 86.414 | 71.594 | 1.21 |
| literal | nunjucks | fresh | 52.527 | 45.122 | 1.16 |
| literal | handlebars | fresh | 65.704 | 57.003 | 1.15 |
| literal | liquid | fresh | 67.786 | 57.734 | 1.17 |
| loop-10000 | nift | source-reuse | 32.375 | 28.435 | 1.14 |
| loop-10000 | jinja | render | 18.960 | 16.435 | 1.15 |
| loop-10000 | nunjucks | render | 13.493 | 11.475 | 1.18 |
| loop-10000 | handlebars | render | 2.819 | 2.177 | 1.29 |
| loop-10000 | liquid | render | 100.795 | 83.388 | 1.21 |
| article | nift | fresh | 4.808 | 3.620 | 1.33 |
| article | nift | source-reuse | 0.143 | 0.123 | 1.16 |
| article | jinja | render | 2.235 | 1.961 | 1.14 |
| collection | nift | source-reuse | 8.406 | 5.937 | 1.42 |

### Website generator (10,000 pages unless noted)

| Pages | Case | Current ms | v4.16 ms | Ratio |
|---|---|---|---|---|
| 100 | Nift/application-cold | 22.98 | 18.09 | 1.27 |
| 100 | Nift/warm-full | 15.08 | 15.10 | 1.00 |
| 100 | Nift/incremental/no-op | 6.81 | 5.84 | 1.17 |
| 100 | Nift/incremental/one-page | 8.56 | 7.52 | 1.14 |
| 100 | Nift/incremental/shared-template | 17.67 | 14.83 | 1.19 |
| 1000 | Nift/application-cold | 124.30 | 118.80 | 1.05 |
| 1000 | Nift/warm-full | 94.60 | 88.64 | 1.07 |
| 1000 | Nift/incremental/no-op | 19.27 | 18.36 | 1.05 |
| 1000 | Nift/incremental/one-page | 20.06 | 21.27 | 0.94 |
| 1000 | Nift/incremental/shared-template | 94.13 | 101.34 | 0.93 |
| 10000 | Nift/application-cold | 1,145.67 | 1,201.49 | 0.95 |
| 10000 | Hugo/application-cold | 1,800.81 | 1,772.66 | 1.02 |
| 10000 | Astro/application-cold | 76,559.33 | 78,092.54 | 0.98 |
| 10000 | VitePress/application-cold | 96,511.22 | 99,694.06 | 0.97 |
| 10000 | Nift/warm-full | 766.09 | 767.88 | 1.00 |
| 10000 | Hugo/warm-full | 1,886.38 | 1,814.90 | 1.04 |
| 10000 | Astro/warm-full | 76,018.02 | 78,533.99 | 0.97 |
| 10000 | VitePress/warm-full | 95,202.17 | 99,967.05 | 0.95 |
| 10000 | Nift/incremental/no-op | 115.84 | 138.42 | 0.84 |
| 10000 | Nift/incremental/one-page | 125.49 | 144.75 | 0.87 |
| 10000 | Nift/incremental/shared-template | 943.71 | 907.91 | 1.04 |

## Independent review and limitations

All measurements are retained, including unfavorable results, cross-host differences and the filesystem post-processing rescue. Shared cloud hosts, separate baseline nodes, small full-build sample counts and synthetic workloads limit generalization. Template timing uses an embedded adapter linked to exact release source rather than the release CLI binary. No Nift implementation code was changed for benchmarking. Raw observations, audits, environment/toolchain identities and lifecycle receipts are authoritative in the canonical evidence repository.

Workspace: `/home/nick/Repositories/nift/benchmark-v4.18.0/`; structured summary `campaign-results.json`; teardown `teardown.json`; canonical evidence commit recorded by the lab-evidence publication.
