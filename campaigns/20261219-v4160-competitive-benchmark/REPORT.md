# Nift 4.16.0 competitive benchmark campaign — evidence report

Published release: **v4.16.0** (cd0578a7e701724d6196c8c602a414d54ff72fd7, release commit `fb738461755837f728704631cee6bbd68b17fa61`); measured Linux executable SHA-256 `12f96ac56cad7817286b8ae3b64db3cb793ddc37d516391aed3a4dbc4299896b`; archive `877ba42254004b45395fa5d6bf8220a3e2d50fc0f7c41212845960541df6aeba`.

**Status:** all eight established suites produced complete evidence against the published v4.16.0 Linux executable on fresh hosts; final exit files are 0 after the disclosed filesystem post-processing rescue. Raw evidence is preserved in canonical `nift-experiments/lab-evidence`. Historical comparisons are descriptive; suites use the same methodologies, workload sets and competitor versions as the frozen v4.15.0 campaign. No outliers were removed.

## Method and infrastructure

| Item | Value |
|---|---|
| Hosts | 8 fresh g6-standard-4 shared-CPU Linodes, us-east, Ubuntu 24.04.5 LTS, kernel 6.8.0-155-generic, 4 vCPU / 8 GiB; one suite per host; all deleted with HTTP 404 verification and zero Linode API instances remaining |
| CPU models | All eight hosts: AMD EPYC 7642 |
| Affinity / engine | scripting/shell/template pinned CPU 0; filesystem/concurrency/task/build/website CPUs 0–3; Runtime 2.0 default; website all-core build-threads=-1 and GOMAXPROCS unset |
| Budget / projected spend | US$10.00 authorized / US$2.56 projected; teardown receipt `teardown.json` |
| Lifecycle | All eight suites completed and produced raw evidence; final exit files are 0 after the disclosed filesystem post-processing rescue; outputs fetched before deletion; confirmed HTTP 404 per instance and empty Linode instance list |

**Filesystem post-processing note:** the first setup attempt failed on git safe.directory before measurement and was restarted; during finalization the filter-suite copy lacked `scripts/audit_distributions.py`. The parent suite script was copied in, the distribution audit was run (90 filter cells, 2,190 measured + 90 warmups, pass), and the evidence archives were packaged. No measured observations, fixtures or sampling decisions were changed.

## Correctness and coverage

| Suite | Coverage | Status / qualification |
|---|---|---|
| scripting | 260 jobs; 2,600 measured + 520 warmups; 15 families; 30 Nift cells | All exact checks passed; Runtime 2.0 verification 30/30 VM-only (legacy executions 0) |
| shell | 76 startup cells (4,900 repeated + 1,680 fresh measured = 6,580 startup; 456 warmups) + 141 workload jobs (1,275 measured + 255 warmups); 7,855 measured total | Workload validation passed; exact exit/stdout/stderr checks; Runtime 2.0 syntax compatibility patch |
| filesystem | 752 cells (662 primary + 90 filter); 14,264 measured + 752 warmups | Primary and filter audits passed; exact result hashes; Runtime 2.0 syntax patch; filter predicate supplement matching expected hashes |
| concurrency | 608 supported cells + 32 explicitly unsupported cells; 10,290 measured + 1,216 warmups | Audit passed; unsupported cells retained as refusals, not timings |
| task-runners | 93 cells / 31 configurations × 3 runners; 1,434 measured + 93 warmups | Audit all_correct; Nift lowest median in 31/31 configurations; no rejected timing attempt in this fresh run |
| build-systems | 291 cells; 8,880 measured + 468 warmups; 9 certification runs | Validation passed; 9/9 certification runs passed; exact action/output checks |
| template-engines | 375 cells; 17,950 measured + 750 warmups | Independent audit passed; 5,790 corpus hashes; timed adapter linked to `libnift_c.a` built from exact release source `fb738461` |
| website-generator | 33 full cells + 6 targeted cells; 195 measured + 39 warmups | All files publishable; targeted checks passed; allcore416.py |

## Selected measurements

### Scripting

| Family | Size | Nift ms | Best participant | Best ms |
|---|---|---|---|---|
| sanity/noop | small | 2.52 | luajit | 1.23 |
| sanity/loops | large | 4.86 | luajit | 1.33 |
| sanity/function-calls | large | 8.85 | luajit | 1.35 |
| arrays-strings-hash/scan | large | 5.79 | luajit | 1.34 |
| arrays-strings-hash/frequency-count | large | 64.55 | luajit | 3.02 |
| arrays-strings-hash/sort-index | large | 55.63 | bun | 17.64 |
| arrays-strings-hash/map-set | large | 30.68 | luajit | 2.58 |
| dynamic-programming/fibonacci | large | 11.32 | luajit | 2.05 |
| graphs-trees-search/bfs | large | 86.85 | luajit | 16.85 |
| structured-data/json-transform | large | 80.77 | bun | 21.11 |

Nift vs v4.15.0 baseline (30 cells): sanity/noop/small 0.69×, sanity/noop/large 0.86×, sanity/output/small 0.82×, sanity/output/large 0.81×, sanity/arithmetic/small 0.80×, sanity/arithmetic/large 0.89×. Worst ratio: arrays-strings-hash/map-set/large/nift (1.06×). The comparison is cross-campaign; see raw host identities.

### Shell

| Workload | Nift ms | Best | Best ms | v4.15 Nift ms | Ratio |
|---|---|---|---|---|---|
| create-empty-100000 | 2,634.21 | nift | 2,634.21 | 2,988.44 | 0.88 |
| create-small-100000 | 8,652.21 | nu | 4,356.32 | 10,472.10 | 0.83 |
| delete-selected-100000 | 2,584.17 | fish | 2,065.86 | 3,157.66 | 0.82 |
| delete-tree-100000 | 2,487.25 | zsh | 2,005.55 | 3,037.74 | 0.82 |
| copy-small-10000 | 623.71 | bash | 508.32 | 751.74 | 0.83 |
| rename-selected-10000 | 457.43 | fish | 335.47 | 509.25 | 0.90 |
| concat-small-10000 | 262.05 | bash | 100.77 | 293.96 | 0.89 |
| metadata-10000 | 85.88 | bash | 38.58 | 98.73 | 0.87 |
| traverse-100000 | 953.76 | nu | 248.70 | 1,131.68 | 0.84 |
| processes-1000 | 896.70 | fish | 680.09 | 1,024.83 | 0.87 |
| pipeline-8 | 11.85 | fish | 10.09 | 14.91 | 0.80 |
| arithmetic | 3.05 | nift | 3.05 | 3.98 | 0.77 |
| function-calls | 3.38 | nift | 3.38 | 4.21 | 0.80 |
| fibonacci-mod | 2.76 | nift | 2.76 | 3.41 | 0.81 |
| string-transform | 4.18 | nift | 4.18 | 4.93 | 0.85 |
| log-filter-group | 47.64 | fish | 46.44 | 58.07 | 0.82 |
| source-tree-report | 219.62 | zsh | 215.89 | 262.23 | 0.84 |
| selected-cleanup | 34.83 | bash | 32.27 | 42.18 | 0.83 |

| Startup cell | Nift ms | v4.15 Nift ms |
|---|---|---|
| bare/immediate-exit | 2.55 | 3.86 |
| bare/trivial-command | 2.24 | 3.06 |
| bare/interactive | 2.06 | 2.91 |
| bare/interactive-login | — | — |
| light/interactive | 3.39 | 4.73 |
| moderate/interactive | 9.39 | 11.97 |

All 18 selected Nift workload cells were faster than the v4.15.0 baseline (median ratio 0.83×), and selected startup cells were also faster on this host (0.66–0.78×). Baseline shell nodes used a different host CPU, so historical deltas are descriptive.

### Filesystem automation

| Scenario | Source | Nift ms | Best | Best ms | v4.15 Nift ms | Ratio |
|---|---|---|---|---|---|---|
| walk-1000 | primary | 16.05 | go | 5.00 | 16.54 | 0.97 |
| walk-10000 | primary | 149.39 | bun | 26.11 | 149.72 | 1.00 |
| walk-100000 | primary | 1,423.66 | bun | 186.63 | 1,574.94 | 0.90 |
| stat-10000 | primary | 240.29 | bun | 69.12 | 248.68 | 0.97 |
| filter-1-10000 | primary | 233.91 | go | 60.46 | 261.20 | 0.90 |
| filter-extension-10000 | filter | 229.06 | bun | 62.35 | 247.82 | 0.92 |
| read-10000 | primary | 1,480.00 | go | 215.32 | 1,537.97 | 0.96 |
| copy-10000 | primary | 835.02 | go | 506.08 | 927.97 | 0.90 |
| mirror-0-10000 | primary | 3,071.01 | go | 472.12 | 3,198.51 | 0.96 |
| mixed-10000 | primary | 1,011.00 | go | 254.90 | 1,058.55 | 0.96 |
| filter-prefix-100000 | filter | 2,302.99 | bun | 528.60 | 2,340.39 | 0.98 |
| filter-size-100000 | filter | 2,339.28 | bun | 542.36 | 2,545.63 | 0.92 |

All 12 selected Nift cells were faster than the v4.15.0 baseline, while peers still lead on the large-tree traversal, read/checksum, copy/mirror and filter workloads. Missing native SHA-256 and timestamp access remain functional gaps.

### Concurrency

| Case | Nift ms | Best | Best ms | v4.15 Nift ms | Ratio |
|---|---|---|---|---|---|
| schedule-1000 | 17.51 | go | 2.52 | 22.78 | 0.77 |
| tiny-1000 | 18.96 | go | 2.81 | 18.75 | 1.01 |
| fan-1000 | 20.97 | go | 2.90 | 20.33 | 1.03 |
| wait-100 | 27.89 | go | 12.19 | 27.43 | 1.02 |
| wait-1000 | 164.53 | go | 14.56 | 168.71 | 0.98 |
| cpu-4 | 355.75 | go | 15.28 | 360.35 | 0.99 |
| queue-10000-4-4 | 1,317.97 | go | 12.12 | 1,511.30 | 0.87 |
| atomic-4 | 10.04 | go | 0.99 | 11.04 | 0.91 |
| mutex-8-4 | 82.11 | go | 1.01 | 74.62 | 1.10 |
| process-100 | 84.57 | go | 34.51 | 95.43 | 0.89 |
| files-10000 | 148.84 | go | 70.23 | 134.68 | 1.11 |
| mixed-64 | 62.82 | go | 55.76 | 68.15 | 0.92 |
| nested-100 | 40.23 | go | 1.68 | 49.52 | 0.81 |
| failures | 1.24 | go | 0.89 | 1.60 | 0.78 |
| waiting-memory-1000 | 635.05 | go | 15.76 | 665.40 | 0.95 |

Nift improved in 10 of 15 selected cells (schedule, queue, atomic, process, nested, failure and waiting-memory paths) but regressed in 5 (mutex-8-4 and files-10000 by ~10–11%); CPU scaling and queue throughput still trail Go.

### Task runners

Nift recorded the lowest median in **31/31** configurations. Selected medians:

| Tasks | Size | Workers | Case | Nift ms | Turbo ms | Nx ms | v4.15 Nift ms |
|---|---|---|---|---|---|---|---|
| mixed | 20 | 4 | noop | 6.98 | 55.38 | 586.81 | 8.37 |
| mixed | 20 | 4 | leaf | 57.15 | 413.58 | 665.27 | 63.26 |
| mixed | 20 | 4 | full | 453.37 | 3,584.77 | 1,082.76 | 510.03 |
| mixed | 1000 | 4 | noop | 98.80 | 441.85 | 1,736.66 | 127.42 |
| mixed | 1000 | 4 | leaf | 156.65 | 749.61 | 1,854.91 | 186.16 |
| mixed | 1000 | 4 | full | 13,094.22 | 112,993.27 | 17,656.38 | 15,909.92 |
| mixed | 100 | 4 | full | 1,423.91 | 12,505.36 | 2,196.44 | 1,655.90 |
| mixed | 100 | 1 | full | 4,810.79 | 35,552.27 | 6,350.72 | 5,638.40 |
| mixed | 100 | 2 | full | 2,572.95 | 19,261.33 | 3,503.21 | 2,979.23 |
| tiny | 1000 | 4 | full | 1,541.19 | 97,842.25 | 10,658.27 | 1,616.27 |
| mixed | 20 | 4 | uncached-full | 451.38 | 3,601.24 | 1,098.19 | 511.83 |
| mixed | 20 | 4 | target-leaf | 54.56 | 415.99 | 636.50 | 60.48 |

Nift remained the lowest participant in all 31/31 configurations and was faster than its v4.15.0 baseline on all 12 selected cells. No rejected cache-reuse attempt occurred in the fresh campaign.

### Build systems

| Graph | Size | Profile | Workers | Case | Make ms | Ninja ms | Nift ms | v4.15 Nift ms |
|---|---|---|---|---|---|---|---|---|
| native | 100 | light | 4 | noop | 4.61 | 3.66 | 10.25 | 15.43 |
| native | 1000 | light | 4 | noop | 33.64 | 15.52 | 52.50 | 87.19 |
| native | 1000 | light | 4 | leaf | 176.25 | 166.12 | 210.18 | 302.59 |
| native | 1000 | light | 4 | full | 4,985.18 | 5,359.54 | 5,445.56 | 6,541.12 |
| native | 10000 | light | 4 | noop | 521.92 | 144.65 | 452.37 | 770.36 |
| native | 10000 | light | 4 | full | 52,092.33 | 55,436.87 | 61,707.29 | 80,904.38 |
| native | 1000 | heavy | 4 | full | 13,656.25 | 13,869.82 | 14,344.51 | 16,187.56 |
| native | 100 | heavy | 1 | full | 5,545.69 | 5,674.90 | 5,740.61 | 6,709.38 |
| tiny | 1000 | light | 4 | noop | 10.36 | 13.24 | 51.00 | 68.91 |
| tiny | 10000 | light | 4 | full | 5,172.07 | 7,381.73 | 24,268.36 | 17,618.10 |
| tiny | 10000 | light | 4 | noop | 85.79 | 99.86 | 406.99 | 630.69 |

Nift was faster than its v4.15.0 baseline on 10 of 11 selected cells; the exception was tiny/10,000-page light j4 all-dirty at 1.38×. Make and Ninja remain faster on no-op and large clean full builds. Large full-build cells have three samples; no high-percentile or universal ranking claim follows.

### Template engines

Nift was faster than its v4.15 baseline in 43/43 comparable cells and slower in 0.

| Case | Engine | Mode | Current ms | v4.15 ms | Ratio |
|---|---|---|---|---|---|
| literal | nift | fresh | 3.120 | 3.351 | 0.93 |
| literal | jinja | fresh | 71.594 | 75.315 | 0.95 |
| literal | nunjucks | fresh | 45.122 | 47.566 | 0.95 |
| literal | handlebars | fresh | 57.003 | 59.283 | 0.96 |
| literal | liquid | fresh | 57.734 | 60.332 | 0.96 |
| loop-10000 | nift | source-reuse | 28.435 | 30.166 | 0.94 |
| loop-10000 | jinja | render | 16.435 | 17.374 | 0.95 |
| loop-10000 | nunjucks | render | 11.475 | 12.536 | 0.92 |
| loop-10000 | handlebars | render | 2.177 | 2.579 | 0.84 |
| loop-10000 | liquid | render | 83.388 | 88.955 | 0.94 |
| article | nift | fresh | 3.620 | 3.781 | 0.96 |
| article | nift | source-reuse | 0.123 | 0.124 | 1.00 |
| article | jinja | render | 1.961 | 2.008 | 0.98 |
| collection | nift | source-reuse | 5.937 | 6.126 | 0.97 |

Source-reuse and prepared persistent modes remain slower than prepared peer engines; the public prepared-template API gap and the measured adapter identity remain explicit qualifications.

### Website generator

| Case (10,000 pages) | Current ms | v4.15 ms | Ratio |
|---|---|---|---|
| Nift/application-cold | 1,201.49 | 1,167.12 | 1.03 |
| Hugo/application-cold | 1,772.66 | 1,602.32 | 1.11 |
| Astro/application-cold | 78,092.54 | 73,593.78 | 1.06 |
| VitePress/application-cold | 99,694.06 | 92,424.08 | 1.08 |
| Nift/warm-full | 767.88 | 888.90 | 0.86 |
| Hugo/warm-full | 1,814.90 | 1,630.47 | 1.11 |
| Astro/warm-full | 78,533.99 | 72,998.58 | 1.08 |
| VitePress/warm-full | 99,967.05 | 92,625.44 | 1.08 |
| Nift/incremental/no-op | 138.42 | 345.66 | 0.40 |
| Nift/incremental/one-page | 144.75 | 342.68 | 0.42 |
| Nift/incremental/shared-template | 907.91 | 1,111.38 | 0.82 |

| Targeted cohort | Pages | Case | Current ms | v4.15 ms |
|---|---|---|---|---|
| 100 | 100 | fresh-full | 16.72 | 16.94 |
| 100 | 100 | targeted-one-page | 5.62 | 6.89 |
| 1000 | 1000 | fresh-full | 124.90 | 126.88 |
| 1000 | 1000 | targeted-one-page | 13.26 | 23.03 |
| 10000 | 10000 | fresh-full | 1,270.84 | 1,235.83 |
| 10000 | 10000 | targeted-one-page | 73.03 | 163.39 |

At 10,000 pages Nift improved warm full builds, no-op, one-page and shared-template increments; its fresh-fixture full build was 3% slower than the v4.15.0 baseline. All three targeted-one-page cells were faster, while targeted fresh-full at 10,000 pages was 3% slower. Competitor fresh and warm full builds were 6–11% slower on this host, reinforcing the cross-node qualification.

## Independent review and limitations

All measurements are retained, including unfavorable results, cross-node differences and the filesystem post-processing rescue. Shared cloud hosts, separate baseline nodes (including shell’s v4.15 baseline on EPYC 7542), small full-build sample counts and synthetic workloads limit generalization. Template timing uses an embedded adapter rather than the release CLI binary. No Nift implementation code was changed for benchmarking. Raw observations, audits, environment/toolchain identities and lifecycle receipts are authoritative in this repository.

Workspace: `/home/nick/Repositories/nift/benchmark-v4.16.0/`; structured summary `campaign-results.json`; teardown `teardown.json`; canonical evidence commit is recorded by the lab-evidence publication.
