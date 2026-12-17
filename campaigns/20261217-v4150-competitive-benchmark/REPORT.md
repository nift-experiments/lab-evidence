# Nift 4.15.0 competitive benchmark campaign — evidence report

Published release: **v4.15.0** (6fbb00a10a0dc6631b10022fb8ebfda1e7a4de93, release commit `a5014e5d9e83b250fd2476fa83e423929cb34867`); measured Linux executable SHA-256 `8feacba13c239d22b379d810fc037191c8e7b9ea6292dcd5282ca2dbe7e702fd`; archive `39fb04cfc2098f35755a2084863e76aa093935501d493e23e089e22716e8b9b6`.

**Status:** all eight established suites produced complete evidence against the published v4.15.0 Linux executable on fresh hosts; final exit files are 0 after the disclosed filesystem post-processing rescue. Raw evidence is preserved in canonical `nift-experiments/lab-evidence`. Historical comparisons are descriptive; suites use the same methodologies, workload sets and competitor versions as the frozen v4.14.0 campaign. No outliers were removed.

## Method and infrastructure

| Item | Value |
|---|---|
| Hosts | 8 fresh g6-standard-4 shared-CPU Linodes, us-east, Ubuntu 24.04.5 LTS, kernel 6.8.0-155-generic, 4 vCPU / 8 GiB; one suite per host; all deleted with HTTP 404 verification and zero Linode API instances remaining |
| CPU models | Scripting/filesystem/concurrency/task/build/template/website: AMD EPYC 7642; shell: AMD EPYC 7542 |
| Affinity / engine | scripting/shell/template pinned CPU 0; filesystem/concurrency/task/build/website CPUs 0–3; Runtime 2.0 default; website all-core build-threads=-1 and GOMAXPROCS unset |
| Budget / projected spend | US$10.00 authorized / US$1.72 projected; teardown receipt `teardown.json` |
| Lifecycle | All eight suites completed and produced raw evidence; final exit files are 0 after the disclosed filesystem post-processing rescue; outputs fetched before deletion; confirmed HTTP 404 per instance and empty Linode instance list |

**Filesystem post-processing note:** measurements and audits completed, but the filter-suite copy lacked `scripts/audit_distributions.py`; the parent suite script was copied in, the distribution audit was run (90 filter cells, 2,190 measured + 90 warmups, pass), the evidence archives were packaged, and the separate single-request post-exec memory diagnostic was run. No measured observations, fixtures or sampling decisions were changed.

## Correctness and coverage

| Suite | Coverage | Status / qualification |
|---|---|---|
| scripting | 260 jobs; 2,600 measured + 520 warmups; 15 families; 30 Nift cells | All exact checks passed; Runtime 2.0 verification 30/30 VM-only (legacy executions 0) |
| shell | 76 startup cells (4,900 repeated + 1,680 fresh measured = 6,580 startup; 456 warmups) + 141 workload jobs (1,275 measured + 255 warmups); 7,855 measured total | Workload validation passed; exact exit/stdout/stderr checks; Runtime 2.0 syntax compatibility patch |
| filesystem | 752 cells (662 primary + 90 filter); 14,264 measured + 752 warmups | Primary and filter audits passed; exact result hashes; Runtime 2.0 syntax patch; filter predicate supplement matching expected hashes |
| concurrency | 608 supported cells + 32 explicitly unsupported cells; 10,290 measured + 1,216 warmups | Audit passed; unsupported cells retained as refusals, not timings |
| task-runners | 93 cells / 31 configurations × 3 runners; 1,434 measured + 93 warmups | Audit all_correct; Nift lowest median in 31/31 configurations; no rejected timing attempt in this fresh run |
| build-systems | 291 cells; 8,880 measured + 468 warmups; 9 certification runs | Validation passed; 9/9 certification runs passed; exact action/output checks |
| template-engines | 375 cells; 17,950 measured + 750 warmups | Independent audit passed; 5,790 corpus hashes; timed adapter linked to `libnift_c.a` built from exact release source `a5014e5d` |
| website-generator | 33 full cells + 6 targeted cells; 195 measured + 39 warmups | All files publishable; targeted checks passed; allcore415.py |

## Selected measurements

### Scripting

| Family | Size | Nift ms | Best participant | Best ms |
|---|---|---|---|---|
| sanity/noop | small | 3.66 | luajit | 1.51 |
| sanity/loops | large | 5.38 | luajit | 1.64 |
| sanity/function-calls | large | 9.48 | luajit | 1.62 |
| arrays-strings-hash/scan | large | 6.39 | luajit | 1.62 |
| arrays-strings-hash/frequency-count | large | 66.99 | luajit | 3.37 |
| arrays-strings-hash/sort-index | large | 60.15 | bun | 18.66 |
| arrays-strings-hash/map-set | large | 28.83 | luajit | 3.02 |
| dynamic-programming/fibonacci | large | 12.20 | luajit | 2.32 |
| graphs-trees-search/bfs | large | 90.86 | luajit | 18.11 |
| structured-data/json-transform | large | 88.22 | bun | 22.80 |

Nift vs v4.14.0 baseline (30 cells): sanity/noop/small 0.77×, sanity/noop/large 0.86×, sanity/output/small 0.86×, sanity/output/large 0.88×, sanity/arithmetic/small 0.87×, sanity/arithmetic/large 0.86×. Worst ratio: arrays-strings-hash/frequency-count/large/nift (1.04×). The comparison is cross-campaign; see raw host identities.

### Shell

| Workload | Nift ms | Best | Best ms | v4.14 Nift ms | Ratio |
|---|---|---|---|---|---|
| create-empty-100000 | 2,988.44 | nift | 2,988.44 | 3,206.70 | 0.93 |
| create-small-100000 | 10,472.10 | nu | 5,589.48 | 11,024.36 | 0.95 |
| delete-selected-100000 | 3,157.66 | zsh | 2,397.65 | 3,715.22 | 0.85 |
| delete-tree-100000 | 3,037.74 | fish | 2,338.15 | 3,834.91 | 0.79 |
| copy-small-10000 | 751.74 | bash | 582.71 | 827.68 | 0.91 |
| rename-selected-10000 | 509.25 | bash | 370.80 | 527.27 | 0.97 |
| concat-small-10000 | 293.96 | fish | 117.89 | 382.55 | 0.77 |
| metadata-10000 | 98.73 | fish | 49.09 | 110.34 | 0.89 |
| traverse-100000 | 1,131.68 | nu | 275.02 | 2,964.89 | 0.38 |
| processes-1000 | 1,024.83 | fish | 784.35 | 3,185.06 | 0.32 |
| pipeline-8 | 14.91 | fish | 11.88 | 17.53 | 0.85 |
| arithmetic | 3.98 | nift | 3.98 | 4.45 | 0.89 |
| function-calls | 4.21 | nift | 4.21 | 4.80 | 0.88 |
| fibonacci-mod | 3.41 | nift | 3.41 | 3.74 | 0.91 |
| string-transform | 4.93 | nift | 4.93 | 5.66 | 0.87 |
| log-filter-group | 58.07 | bash | 53.16 | 53.43 | 1.09 |
| source-tree-report | 262.23 | bash | 252.45 | 318.45 | 0.82 |
| selected-cleanup | 42.18 | fish | 39.19 | 43.85 | 0.96 |

| Startup cell | Nift ms | v4.14 Nift ms |
|---|---|---|
| bare/immediate-exit | 3.86 | 3.52 |
| bare/trivial-command | 3.06 | 3.16 |
| bare/interactive | 2.91 | 2.99 |
| bare/interactive-login | — | — |
| light/interactive | 4.73 | 4.65 |
| moderate/interactive | 11.97 | 11.74 |

Nift improved strongly in traversal and process-heavy workloads; `log-filter-group` was slower than baseline (1.09×). Startup cells were mixed within a few tenths of a millisecond. Host CPU differs from the baseline node, so historical deltas are descriptive.

### Filesystem automation

| Scenario | Source | Nift ms | Best | Best ms | v4.14 Nift ms | Ratio |
|---|---|---|---|---|---|---|
| walk-1000 | primary | 16.54 | go | 5.27 | 18.33 | 0.90 |
| walk-10000 | primary | 149.72 | bun | 26.78 | 160.24 | 0.93 |
| walk-100000 | primary | 1,574.94 | bun | 207.80 | 2,025.78 | 0.78 |
| stat-10000 | primary | 248.68 | bun | 70.64 | 270.65 | 0.92 |
| filter-1-10000 | primary | 261.20 | go | 68.57 | 275.58 | 0.95 |
| filter-extension-10000 | filter | 247.82 | bun | 70.40 | 277.99 | 0.89 |
| read-10000 | primary | 1,537.97 | go | 219.72 | 1,630.23 | 0.94 |
| copy-10000 | primary | 927.97 | go | 542.04 | 979.42 | 0.95 |
| mirror-0-10000 | primary | 3,198.51 | go | 476.78 | 3,534.54 | 0.90 |
| mixed-10000 | primary | 1,058.55 | go | 281.32 | 1,166.98 | 0.91 |
| filter-prefix-100000 | filter | 2,340.39 | bun | 581.66 | 2,639.90 | 0.89 |
| filter-size-100000 | filter | 2,545.63 | bun | 578.17 | 2,747.30 | 0.93 |

Nift improved in the selected cells but still trails peers on large-tree traversal, read/checksum, copy/mirror and filter workloads. Missing native SHA-256 and timestamp access remain functional gaps.

### Concurrency

| Case | Nift ms | Best | Best ms | v4.14 Nift ms | Ratio |
|---|---|---|---|---|---|
| schedule-1000 | 22.78 | go | 3.39 | 102.16 | 0.22 |
| tiny-1000 | 18.75 | go | 2.88 | 106.34 | 0.18 |
| fan-1000 | 20.33 | go | 2.89 | 101.86 | 0.20 |
| wait-100 | 27.43 | go | 12.17 | 33.46 | 0.82 |
| wait-1000 | 168.71 | go | 15.34 | 182.56 | 0.92 |
| cpu-4 | 360.35 | go | 16.62 | 349.54 | 1.03 |
| queue-10000-4-4 | 1,511.30 | go | 13.17 | 1,436.21 | 1.05 |
| atomic-4 | 11.04 | go | 1.24 | 10.57 | 1.04 |
| mutex-8-4 | 74.62 | go | 1.15 | 90.14 | 0.83 |
| process-100 | 95.43 | go | 38.31 | 137.24 | 0.70 |
| files-10000 | 134.68 | go | 74.14 | 142.97 | 0.94 |
| mixed-64 | 68.15 | go | 59.03 | 108.74 | 0.63 |
| nested-100 | 49.52 | go | 2.04 | 200.69 | 0.25 |
| failures | 1.60 | go | 0.96 | 2.05 | 0.78 |
| waiting-memory-1000 | 665.40 | go | 16.22 | 929.29 | 0.72 |

Nift scheduling and many task paths improved substantially; CPU scaling and queue throughput still trail Go, with queue-10000-4-4 slightly slower than the v4.14 baseline.

### Task runners

Nift recorded the lowest median in **31/31** configurations. Selected medians:

| Tasks | Size | Workers | Case | Nift ms | Turbo ms | Nx ms | v4.14 Nift ms |
|---|---|---|---|---|---|---|---|
| mixed | 20 | 4 | noop | 8.37 | 63.68 | 698.17 | 6.83 |
| mixed | 20 | 4 | leaf | 63.26 | 463.96 | 775.26 | 54.29 |
| mixed | 20 | 4 | full | 510.03 | 4,225.69 | 1,287.46 | 439.83 |
| mixed | 1000 | 4 | noop | 127.42 | 485.88 | 1,984.25 | 105.52 |
| mixed | 1000 | 4 | leaf | 186.16 | 866.14 | 2,167.66 | 160.77 |
| mixed | 1000 | 4 | full | 15,909.92 | 133,084.81 | 21,604.43 | 13,255.65 |
| mixed | 100 | 4 | full | 1,655.90 | 14,604.13 | 2,686.84 | 1,436.27 |
| mixed | 100 | 1 | full | 5,638.40 | 42,251.17 | 7,214.59 | 4,722.21 |
| mixed | 100 | 2 | full | 2,979.23 | 23,370.46 | 4,118.12 | 2,583.36 |
| tiny | 1000 | 4 | full | 1,616.27 | 112,189.24 | 13,368.69 | 1,849.81 |
| mixed | 20 | 4 | uncached-full | 511.83 | 4,054.35 | 1,241.15 | 445.95 |
| mixed | 20 | 4 | target-leaf | 60.48 | 449.46 | 708.31 | 53.19 |

Nift remained the lowest participant but was slower than its v4.14 baseline on most selected cells; this is a clear retained performance qualification. No rejected cache-reuse attempt occurred in the fresh campaign.

### Build systems

| Graph | Size | Profile | Workers | Case | Make ms | Ninja ms | Nift ms | v4.14 Nift ms |
|---|---|---|---|---|---|---|---|---|
| native | 100 | light | 4 | noop | 5.72 | 4.74 | 15.43 | 14.78 |
| native | 1000 | light | 4 | noop | 43.27 | 20.23 | 87.19 | 77.20 |
| native | 1000 | light | 4 | leaf | 263.77 | 219.33 | 302.59 | 334.55 |
| native | 1000 | light | 4 | full | 5,792.12 | 6,295.52 | 6,541.12 | 6,869.64 |
| native | 10000 | light | 4 | noop | 658.15 | 195.49 | 770.36 | 677.56 |
| native | 10000 | light | 4 | full | 69,601.41 | 70,026.35 | 80,904.38 | 74,381.76 |
| native | 1000 | heavy | 4 | full | 15,635.12 | 15,976.25 | 16,187.56 | 15,364.42 |
| native | 100 | heavy | 1 | full | 6,538.43 | 6,625.23 | 6,709.38 | 6,068.04 |
| tiny | 1000 | light | 4 | noop | 10.95 | 13.86 | 68.91 | 64.45 |
| tiny | 10000 | light | 4 | full | 5,892.13 | 8,772.37 | 17,618.10 | 20,636.54 |
| tiny | 10000 | light | 4 | noop | 110.80 | 117.95 | 630.69 | 540.71 |

Nift improved on several incremental and tiny-action cells, including tiny full-dirty, but Make and Ninja remain faster on no-op and large clean full builds. Large full-build cells have three samples; no high-percentile or universal ranking claim follows.

### Template engines

Nift was faster than its v4.14 baseline in 31/43 comparable cells and slower in 12.

| Case | Engine | Mode | Current ms | v4.14 ms | Ratio |
|---|---|---|---|---|---|
| literal | nift | fresh | 3.351 | 4.021 | 0.83 |
| literal | jinja | fresh | 75.315 | 86.281 | 0.87 |
| literal | nunjucks | fresh | 47.566 | 53.473 | 0.89 |
| literal | handlebars | fresh | 59.283 | 67.822 | 0.87 |
| literal | liquid | fresh | 60.332 | 63.314 | 0.95 |
| loop-10000 | nift | source-reuse | 30.166 | 24.187 | 1.25 |
| loop-10000 | jinja | render | 17.374 | 17.097 | 1.02 |
| loop-10000 | nunjucks | render | 12.536 | 9.220 | 1.36 |
| loop-10000 | handlebars | render | 2.579 | 2.110 | 1.22 |
| loop-10000 | liquid | render | 88.955 | 76.642 | 1.16 |
| article | nift | fresh | 3.781 | 4.363 | 0.87 |
| article | nift | source-reuse | 0.124 | 0.115 | 1.08 |
| article | jinja | render | 2.008 | 2.074 | 0.97 |
| collection | nift | source-reuse | 6.126 | 4.632 | 1.32 |

Source-reuse and prepared persistent modes remain slower than prepared peer engines; the public prepared-template API gap and the measured adapter identity remain explicit qualifications.

### Website generator

| Case (10,000 pages) | Current ms | v4.14 ms | Ratio |
|---|---|---|---|
| Nift/application-cold | 1,167.12 | 1,249.70 | 0.93 |
| Hugo/application-cold | 1,602.32 | 1,837.92 | 0.87 |
| Astro/application-cold | 73,593.78 | 69,948.82 | 1.05 |
| VitePress/application-cold | 92,424.08 | 86,888.34 | 1.06 |
| Nift/warm-full | 888.90 | 969.05 | 0.92 |
| Hugo/warm-full | 1,630.47 | 1,922.42 | 0.85 |
| Astro/warm-full | 72,998.58 | 70,403.41 | 1.04 |
| VitePress/warm-full | 92,625.44 | 89,060.97 | 1.04 |
| Nift/incremental/no-op | 345.66 | 318.94 | 1.08 |
| Nift/incremental/one-page | 342.68 | 324.52 | 1.06 |
| Nift/incremental/shared-template | 1,111.38 | 1,217.05 | 0.91 |

| Targeted cohort | Pages | Case | Current ms | v4.14 ms |
|---|---|---|---|---|
| 100 | 100 | fresh-full | 16.94 | 17.40 |
| 100 | 100 | targeted-one-page | 6.89 | 6.43 |
| 1000 | 1000 | fresh-full | 126.88 | 132.13 |
| 1000 | 1000 | targeted-one-page | 23.03 | 18.90 |
| 10000 | 10000 | fresh-full | 1,235.83 | 1,272.78 |
| 10000 | 10000 | targeted-one-page | 163.39 | 139.46 |

Nift remained fastest overall and improved cold/warm full builds; small incremental no-op/one-page cells were slightly slower than baseline. All three targeted fresh-full cells improved, while all three targeted-one-page cells were slower than baseline. Astro and VitePress also shifted slower on this host, reinforcing the cross-node qualification.

## Independent review and limitations

All measurements are retained, including unfavorable results, cross-node differences and the filesystem post-processing rescue. Shared cloud hosts, host CPU differences (shell used EPYC 7542; baseline template/website used a different EPYC class), small full-build sample counts and synthetic workloads limit generalization. Template timing uses an embedded adapter rather than the release CLI binary. No Nift implementation code was changed for benchmarking. Raw observations, audits, environment/toolchain identities and lifecycle receipts are authoritative in this repository.

Workspace: `/home/nick/Repositories/nift/benchmark-v4.15.0/`; structured summary `campaign-results.json`; teardown `teardown.json`; canonical evidence commit is recorded by the lab-evidence publication.
