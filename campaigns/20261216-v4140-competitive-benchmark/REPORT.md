# Nift v4.14.0 Competitive Benchmark Campaign — Evidence Report (Owner Review Draft)

**Status:** campaign execution complete; raw evidence preserved locally; owner review and publication authorization pending. This draft does not authorize publication or competitive claims.

## 1. Campaign identity and method

| Item | Value |
|---|---|
| Release | Nift v4.14.0 (immutable official release) |
| Git tag object | 49485e8dfde234ed5fdd6a1e56b5eb4910553f50 |
| Release commit | b748a5d639cd7f22bea00c3efe914c0fe823934b |
| Published Linux archive SHA-256 | 2b40bf7a8b70a7a9bd1dddfbacceeea72a91cc4369881663f50f4be82c07232b |
| Published `nift` binary SHA-256 (measured) | 6688d597698c64863637f3510e48ca719e552d2826002897811594e4b2b4e2b4 |
| Campaign plan | `docs/evidence/benchmark-v4.14.0/PLAN.md` (eight established Nift Labs suites) |
| Infrastructure | 8 fresh Linodes, `g6-standard-4`, `us-east`, Ubuntu 24.04.5 LTS, Linux 6.8.0-149-generic, 4 vCPU / 8 GiB, one suite per host, affinity: scripting/shell/template pinned to CPU 0; filesystem/concurrency/task/build/website pinned to CPUs `0-3` (website also runs all-core `build-threads=-1`, `GOMAXPROCS` unset) |
| Budget / projected actual spend | US$10.00 authorized / US$2.28 projected |
| Cleanup | All 8 instances deleted; HTTP 404 confirmed per instance; Linode API instance query returned zero instances. Receipt: `teardown.json`. |

**Host CPU models by suite:** `scripting` = EPYC 7713, `shell` = EPYC 7713, `filesystem` = EPYC 7542 32-Core Processor, `concurrency` = EPYC 7642, `task` = EPYC 7642, `build` = EPYC 7713, `template` = EPYC 7713, `website` = EPYC 7713. Exact host identities, tool versions, suite commits and adapter hashes are retained in the raw evidence files.

**Comparability discipline:** each suite preserves its historical methodology, competitor versions, workload set and measurement policy. Historical comparisons are descriptive and are qualified below where the engine mode (v4.12 legacy vs v4.13+/v4.14 Runtime 2.0 default), host CPU/kernel, or compatibility patch differs. No outliers were removed. Timing is reported as suite median wall time in milliseconds (lower is better); memory/correctness evidence remains in the raw observations.

### Runtime 2.0 and correctness

| Suite | Measured coverage | Correctness / audit | Engine qualification |
|---|---|---|---|
| scripting | 260 jobs; 2,600 measured + 520 warmups; 15 families; 30 Nift cells | All checks exact; 30/30 Runtime 2.0 stats cases: `vm_executions=1`, `legacy_executions=0` | Runtime 2.0 default; separate post-measurement verification loop used `NIFT_VM=require` + `NIFT_VM_STATS` and confirmed all 30/30 Nift cases executed VM only |
| shell | 76 startup cells + 141 workload jobs; 7,855 measured + 711 warmups (8,566 observations) | Workload validation passed; exact exit/stdout/stderr checks | Runtime 2.0 default; minor syntax qualification patch (`shell-compat.patch`) |
| filesystem | 752 cells (662 primary + 90 filter); 14,264 measured + 752 warmups (15,016 observations) | Primary and filter distribution/shape audits passed; exact result hashes | Runtime 2.0 default; primary `native::ls` syntax patch; generated filter supplement uses explicit predicate patch for variants 101/102/103 with matching expected hashes |
| concurrency | 608 supported + 32 unsupported cells; 10,290 measured + 1,216 warmups (11,506 observations) | Refresh audit passed; unsupported cells explicitly refused, not treated as timings | Runtime 2.0 default |
| task-runners | 93 cells (31 configurations × 3 runners); 1,434 measured + 93 warmups (1,527 observations) | Audit `all_correct: true`; Nift lowest in 31/31 configurations | Runtime 2.0 default; failed cache-reuse attempt preserved and excluded |
| build-systems | 291 cells; 8,880 measured + 468 warmups (9,348 observations); 9 certification runs | Validation passed; 9/9 certification runs passed; 3 high-variance cells flagged | Runtime 2.0 default |
| template-engines | 375 cells; 17,950 measured + 750 warmups (18,700 observations); 6,081,550 timed operations | Independent audit passed; 5,790 exact corpus hashes verified | Timed executable was `work/nift-adapter` linked with `libnift_c.a` built from exact release source commit b748a5d6; published CLI version/hash was recorded but not the timed template executable. Lib SHA-256 `b70680a825b5d902d53d6ecfa9552de68bf3d82c6c96006d5336bc9b34b130a5` |
| website-generator | 33 full cells + 6 targeted cells; 195 measured + 39 warmups (234 observations) | All campaign files publishable; targeted-build checks passed | All-core adapter `allcore414.py` (`build-threads=-1`, `GOMAXPROCS` unset) |

Compatibility patches are preserved locally and their SHA-256 values are in `campaign-results.json`: shell `b9ad88c67c94462ac2a6ec78b366efce9c41abf70011eb65ba6f47af33a30680` (Runtime 2.0 syntax: `native::ls`, `native::touch`, bind `run(...).stdout` before `f.write`); filesystem primary `d2813504f8469bc53a5dddde90437c61c7cac48656841bba591036126b69bc7b` (`native::ls` for Runtime 2.0); filesystem filter `2c5d3fd8d37f04edbdec6438d0ad97c4ae0dfc3a013e43aade1cb2fa53a854c8`. The filter patch is not syntax-only: it replaces the generic Nift filter predicate with explicit predicates for variants 101 (`.md` extension), 102 (`group00/` prefix) and 103 (`size < 768`) in the generated filter supplement (base `999defe8`); all 90 expected output hashes match the v4.12 filter supplement (`1ab31488`), and all adapters/fixtures/audits were regenerated for that supplement. Shell/filesystem changes do not otherwise alter measured workloads.

## 2. Suite results
### 2.1 Scripting

Selected median wall times (ms, lower is better):

| Family | Size | Nift | Python | Node | Bun | Deno | LuaJIT | Ruby | Bash |
|---|---|---|---|---|---|---|---|---|---|
| sanity/noop | small | 4.74 | 27.77 | 54.04 | 13.67 | 80.62 | 2.13 | 92.14 | 2.97 |
| sanity/loops | large | 6.30 | 36.17 | 44.33 | 10.62 | 63.15 | 1.82 | 90.97 | 287.15 |
| sanity/function-calls | large | 10.34 | 43.23 | 46.56 | 13.68 | 65.40 | 1.88 | 94.27 | 491.14 |
| arrays-strings-hash/scan | large | 7.33 | 33.85 | 55.54 | 11.69 | 71.34 | 1.80 | 96.02 | 329.37 |
| arrays-strings-hash/frequency-count | large | 64.22 | 65.78 | 51.82 | 19.90 | 68.89 | 3.66 | 112.68 | 653.49 |
| arrays-strings-hash/sort-index | large | 63.92 | 32.80 | 57.39 | 23.61 | 74.60 | 42.61 | 97.15 | 248.96 |
| arrays-strings-hash/map-set | large | 32.67 | 43.22 | 60.28 | 25.60 | 78.61 | 3.63 | 120.09 | 258.34 |
| dynamic-programming/fibonacci | large | 14.30 | 46.78 | 51.89 | 21.46 | 69.87 | 2.79 | 102.70 | — |
| graphs-trees-search/bfs | large | 95.70 | 124.00 | 109.85 | 41.86 | 123.30 | 22.41 | 150.40 | — |
| structured-data/json-transform | large | 92.21 | 107.98 | 92.18 | 28.18 | 109.72 | — | 179.20 | — |

Nift v4.14.0 vs v4.13.0 historical (same CPU model, same engine default; all 30 Nift cells):

| Cell | v4.13.0 ms | v4.14.0 ms | v4.14 / v4.13 |
|---|---|---|---|
| sanity/noop/small | 6.50 | 4.74 | 0.73× |
| sanity/noop/large | 3.57 | 3.20 | 0.90× |
| sanity/output/small | 3.86 | 3.48 | 0.90× |
| sanity/output/large | 3.61 | 3.47 | 0.96× |
| sanity/arithmetic/small | 4.14 | 3.64 | 0.88× |
| sanity/arithmetic/large | 6.67 | 6.41 | 0.96× |
| sanity/loops/small | 3.72 | 3.60 | 0.97× |
| sanity/loops/large | 6.68 | 6.30 | 0.94× |
| sanity/function-calls/small | 3.99 | 3.61 | 0.90× |
| sanity/function-calls/large | 9.74 | 10.34 | 1.06× |
| sanity/strings/small | 4.39 | 3.80 | 0.87× |
| sanity/strings/large | 14.43 | 13.39 | 0.93× |
| sanity/allocation/small | 3.89 | 3.66 | 0.94× |
| sanity/allocation/large | 12.68 | 11.86 | 0.94× |
| arrays-strings-hash/scan/small | 3.98 | 3.42 | 0.86× |
| arrays-strings-hash/scan/large | 7.94 | 7.33 | 0.92× |
| arrays-strings-hash/frequency-count/small | 4.66 | 4.30 | 0.92× |
| arrays-strings-hash/frequency-count/large | 56.27 | 64.22 | 1.14× |
| arrays-strings-hash/sliding-window/small | 4.85 | 3.98 | 0.82× |
| arrays-strings-hash/sliding-window/large | 27.23 | 25.65 | 0.94× |
| arrays-strings-hash/sort-index/small | 5.08 | 4.28 | 0.84× |
| arrays-strings-hash/sort-index/large | 67.65 | 63.92 | 0.94× |
| arrays-strings-hash/map-set/small | 4.51 | 3.86 | 0.86× |
| arrays-strings-hash/map-set/large | 29.40 | 32.67 | 1.11× |
| dynamic-programming/fibonacci/small | 3.76 | 3.73 | 0.99× |
| dynamic-programming/fibonacci/large | 14.40 | 14.30 | 0.99× |
| graphs-trees-search/bfs/small | 5.70 | 5.34 | 0.94× |
| graphs-trees-search/bfs/large | 96.60 | 95.70 | 0.99× |
| structured-data/json-transform/small | 5.97 | 4.76 | 0.80× |
| structured-data/json-transform/large | 122.53 | 92.21 | 0.75× |

The three regressions are `sanity/function-calls/large` (1.06×), `arrays-strings-hash/frequency-count/large` (1.14×) and `arrays-strings-hash/map-set/large` (1.11×). Absolute leaders and gaps remain engine-dependent; e.g. Nift noop-small 4.74ms vs Bash 2.97ms, LuaJIT 2.13ms, Lua 5.4 2.40ms, but vs Python 27.77ms, Node 54.04ms, Deno 80.62ms. Nift JSON-transform-large 92.21ms is below Python 107.98ms and near Node 92.18ms, but behind Bun 28.18ms. Full per-engine medians and samples: `out/scripting/scripting.json`, `scripting-summary.json`, `runtime2-verification.json`, `machine-tools.txt`.

### 2.2 Shell

Selected workload medians (ms, lower is better; engines Bash/Zsh/Fish/Nu/Nift):

| Workload | Nift | Bash | Zsh | Fish | Nu | v4.12 Nift* | Nift v4.14/v4.12* |
|---|---|---|---|---|---|---|---|
| create-empty-100000 | 3,206.70 | 4,690.75 | 8,281.56 | 6,735.63 | 4,572.48 | 3,884.67 | 0.83× |
| create-small-100000 | 11,024.36 | 6,770.82 | 10,344.10 | 11,304.74 | 5,916.97 | 10,823.53 | 1.02× |
| delete-selected-100000 | 3,715.22 | 2,773.88 | 2,855.04 | 2,822.49 | 9,318.49 | 2,966.73 | 1.25× |
| delete-tree-100000 | 3,834.91 | 2,773.12 | 2,678.81 | 2,621.07 | 8,992.64 | 2,847.69 | 1.35× |
| copy-small-10000 | 827.68 | 701.88 | 692.74 | 688.72 | 2,311.80 | 768.22 | 1.08× |
| rename-selected-10000 | 527.27 | 389.72 | 382.13 | 380.04 | 1,523.40 | 546.79 | 0.96× |
| concat-small-10000 | 382.55 | 159.56 | 161.92 | 161.00 | 747.91 | 252.61 | 1.51× |
| metadata-10000 | 110.34 | 53.47 | 54.73 | 54.44 | 2,627.15 | 118.63 | 0.93× |
| traverse-100000 | 2,964.89 | 639.66 | 584.15 | 593.32 | 287.77 | 1,032.96 | 2.87× |
| processes-1000 | 3,185.06 | 1,071.38 | 1,259.71 | 892.30 | 1,066.35 | 910.41 | 3.50× |
| pipeline-8 | 17.53 | 15.53 | 18.11 | 14.01 | 30.83 | 11.70 | 1.50× |
| arithmetic | 4.45 | 63.16 | 21.76 | 4,569.12 | 33.16 | 17.26 | 0.26× |
| function-calls | 4.80 | 52.04 | 204.71 | 1,862.40 | 43.25 | 21.96 | 0.22× |
| fibonacci-mod | 3.74 | 7.87 | 5.08 | 196.54 | 19.23 | 4.07 | 0.92× |
| string-transform | 5.66 | 32.92 | 13.64 | 1,175.45 | 47.16 | 18.92 | 0.30× |
| log-filter-group | 53.43 | 50.82 | 50.44 | 48.39 | 66.69 | 47.69 | 1.12× |
| source-tree-report | 318.45 | 313.22 | 318.42 | 320.35 | 334.60 | 229.74 | 1.39× |
| selected-cleanup | 43.85 | 42.34 | 43.30 | 43.43 | 144.99 | 44.78 | 0.98× |

Selected startup medians (ms; repeated summary, Nift vs peers and v4.12 Nift*):

| Startup cell | Nift | Bash | Zsh | Fish | Nu | v4.12 Nift* |
|---|---|---|---|---|---|---|
| bare/immediate-exit | 3.52 | 2.31 | 2.93 | 3.12 | 16.94 | 2.43 |
| bare/trivial-command | 3.16 | 2.24 | 2.84 | 3.04 | 16.93 | 2.20 |
| bare/interactive | 2.99 | 2.84 | 3.93 | 25.01 | 21.59 | 1.99 |
| bare/interactive-login | — | 2.77 | 3.85 | 26.85 | 21.79 | — |
| light/interactive | 4.65 | 5.23 | 36.60 | 52.91 | 25.53 | 2.35 |
| moderate/interactive | 11.74 | 5.50 | 36.56 | 48.54 | 25.99 | 2.77 |

\* **Qualification:** v4.12 final ran on EPYC 7642 / Ubuntu 24.04.4 / kernel 6.8.0-134 with the legacy engine default; v4.14.0 ran on EPYC 7713 / Ubuntu 24.04.5 / kernel 6.8.0-149 with Runtime 2.0 default and a small syntax patch. These differences are descriptive, not a controlled version regression. Nift is faster on arithmetic (4.45ms vs 17.26ms), function-calls (4.80ms vs 21.96ms), string-transform (5.66ms vs 18.92ms), and create-empty-100k (3,207ms vs 3,885ms); slower on processes-1000 (3,185ms vs 910ms), traverse-100k (2,965ms vs 1,033ms), concat-small-10k (383ms vs 253ms), pipeline-8 (17.53ms vs 11.70ms), delete-selected/tree, log-filter-group, source-tree-report. Against peers, Nift is fastest on the arithmetic/function/string workload rows and competitive on several file workloads, but not all workloads or engines. Full evidence: `out/shell/shell-workloads.json`, `shell-repeated-summary.json`, `shell-application-cold-summary.json`, `workload-validation.json`, `shell-compat.patch`.

### 2.3 Filesystem automation

Selected median wall times (ms, lower is better; primary suite except filter rows where marked):

| Scenario | Nift | Python | Node | Bun | Go | v4.12 Nift* |
|---|---|---|---|---|---|---|
| walk-1000 | 18.33 | 9.28 | 11.81 | 11.68 | 6.03 | 22.88 |
| walk-10000 | 160.24 | 72.93 | 47.48 | 29.14 | 47.72 | 196.06 |
| walk-100000 | 2,025.78 | 732.34 | 398.50 | 231.30 | 501.28 | 2,029.27 |
| stat-10000 | 270.65 | 119.24 | 102.18 | 79.16 | 88.05 | 309.68 |
| filter-1-10000 | 275.58 | 139.09 | 98.79 | 78.00 | 72.06 | 550.02 |
| filter-extension-10000 (filter) | 277.99 | 115.14 | 101.57 | 75.90 | 82.96 | 378.77 |
| read-10000 | 1,630.23 | 1,104.40 | 378.94 | 411.99 | 255.24 | 10,530.11 |
| copy-10000 | 979.42 | 1,190.72 | 1,396.90 | 713.39 | 634.71 | 1,568.47 |
| mirror-0-10000 | 3,534.54 | 2,500.02 | 865.83 | 925.33 | 560.17 | 21,479.64 |
| mixed-10000 | 1,166.98 | 931.53 | 577.62 | 453.71 | 319.54 | 5,921.12 |
| filter-prefix-100000 (filter) | 2,639.90 | 1,118.07 | 895.83 | 627.15 | 693.33 | 3,815.80 |
| filter-size-100000 (filter) | 2,747.30 | 1,158.16 | 930.35 | 654.73 | 763.43 | 3,425.10 |

\* **Qualification:** both hosts used EPYC 7542, but OS/kernel moved 24.04.4/6.8.0-134 → 24.04.5/6.8.0-149, engine default moved legacy → Runtime 2.0, and the primary adapter gained the `native::ls` syntax patch. Filter rows are from the v4.14.0 generated filter supplement (base `999defe8` + explicit predicate patch); old filter values come from the v4.12 supplement (`1ab31488`) with identical 90-key coverage and matching expected hashes; historical filter comparisons (Nift extension-10k 278ms vs 379ms, prefix-100k 2,640ms vs 3,816ms, size-100k 2,747ms vs 3,425ms) are descriptive. Nift is faster than old Nift on read-10k (1,630ms vs 10,530ms), mirror-0-10k (3,535ms vs 21,480ms), mixed-10k (1,167ms vs 5,921ms), copy-10k (979ms vs 1,568ms) and filter-1-10k (276ms vs 550ms), but is slower than all four peers on read-10k (Python 1,104ms, Node 379ms, Bun 412ms, Go 255ms), mirror-0-10k (Python 2,500ms, Node 866ms, Bun 925ms, Go 560ms), mixed-10k (Python 932ms, Node 578ms, Bun 454ms, Go 320ms), walk-10k (Python 73ms, Node 47ms, Bun 29ms, Go 48ms), stat-10k (Python 119ms, Node 102ms, Bun 79ms, Go 88ms) and filter cases; Nift is faster than Python/Node on copy-10k but slower than Bun/Go. Full evidence: `out/filesystem/evidence/work/official`, `out/filesystem/evidence-filter/work/official`, `primary-audit.log`, `filter-audit.log`, archived tarballs and both compatibility patches.

### 2.4 Concurrency

Selected persistent-mode medians (ms, lower is better):

| Scenario | Nift | Python | Node | Bun | Go | v4.12 Nift* |
|---|---|---|---|---|---|---|
| schedule-1000 | 102.16 | 7.10 | 6.47 | 12.06 | 2.91 | 307.24 |
| tiny-1000 | 106.34 | 8.24 | 6.92 | 12.28 | 3.00 | 328.28 |
| fan-1000 | 101.86 | 8.31 | 6.96 | 12.20 | 3.05 | 326.73 |
| wait-100 | 33.46 | 13.55 | 12.95 | 20.76 | 11.91 | 259.23 |
| wait-1000 | 182.56 | 19.85 | 19.19 | 23.12 | 15.04 | 2,579.52 |
| cpu-4 | 349.54 | 637.16 | 130.83 | 152.86 | 15.56 | 2,866.41 |
| queue-10000-4-4 | 1,436.21 | 38.81 | 13.26 | 15.98 | 12.88 | 1,166.09 |
| atomic-4 | 10.57 | — | 64.45 | 45.43 | 1.23 | 46.15 |
| mutex-8-4 | 90.14 | 5.98 | — | — | 1.01 | 275.16 |
| process-100 | 137.24 | 59.62 | 188.18 | 76.70 | 37.19 | 96.93 |
| files-10000 | 142.97 | 1,010.87 | 650.29 | 125.94 | 70.44 | 1,446.82 |
| mixed-64 | 108.74 | 62.11 | 151.44 | 75.53 | 58.35 | 93.28 |
| nested-100 | 200.69 | 5.49 | 4.17 | 10.69 | 2.01 | 53.65 |
| failures | 2.05 | 1.10 | 2.29 | 10.37 | 0.98 | 3.61 |
| waiting-memory-1000 | 929.29 | 22.55 | 19.50 | 22.46 | 16.72 | 2,796.16 |

\* **Qualification:** both hosts used EPYC 7642, but v4.12 final used Ubuntu 24.04.4/kernel 6.8.0-134 and legacy default; v4.14.0 used Ubuntu 24.04.5/kernel 6.8.0-149 and Runtime 2.0 default. Descriptive only. Nift improved substantially on schedule/tiny/fan (≈102–106ms vs 307–328ms old), wait-1000 (183ms vs 2,580ms), cpu-4 (350ms vs 2,866ms), files-10k (143ms vs 1,447ms), mutex-8-4 (90ms vs 275ms), waiting-memory-1000 (929ms vs 2,796ms); it is slower than old on queue-10000-4-4 (1,436ms vs 1,166ms), process-100 (137ms vs 97ms), mixed-64 (109ms vs 93ms) and nested-100 (201ms vs 54ms). Unsupported cells (32) are explicitly excluded, not failures. Full evidence: `out/concurrency/evidence/work/refresh-official`, `environment.json`.

### 2.5 Task runners

Selected median wall times (ms; persistent runner modes; 31/31 configurations have Nift lowest):

| Configuration | Nift | Turbo | Nx | v4.13 Nift |
|---|---|---|---|---|
| native 20/4 noop | 6.83 | 52.69 | 574.29 | 7.08 |
| native 20/4 leaf | 54.29 | 377.68 | 632.94 | 59.23 |
| native 20/4 full | 439.83 | 3,395.91 | 1,041.42 | 479.74 |
| native 1000/4 noop | 105.52 | 419.26 | 1,657.65 | 120.41 |
| native 1000/4 leaf | 160.77 | 733.69 | 1,805.26 | 188.22 |
| native 1000/4 full | 13,255.65 | 106,022.36 | 16,638.92 | 17,254.56 |
| native 100/4 full | 1,436.27 | 11,800.06 | 2,088.94 | 1,765.94 |
| native 100/1 full | 4,722.21 | 33,855.91 | 5,836.70 | 5,894.93 |
| native 100/2 full | 2,583.36 | 18,435.81 | 3,329.75 | 3,284.41 |
| tiny 1000/4 full | 1,849.81 | 92,742.44 | 9,780.22 | 2,047.29 |
| native 20/4 uncached-full | 445.95 | 3,426.30 | 1,048.65 | 548.77 |
| native 20/4 target-leaf | 53.19 | 396.22 | 614.01 | 67.08 |

All selected Nift cells improved versus v4.13.0 on the same EPYC 7642 class, Ubuntu 24.04.5/kernel 6.8.0-149: full-1000/4 13,255.6ms vs 17,254.6ms; full-100/4 1,436.3ms vs 1,765.9ms; full-100/2 2,583.4ms vs 3,284.4ms; full-100/1 4,722.2ms vs 5,894.9ms; tiny-full-1000/4 1,849.8ms vs 2,047.3ms. Nift was lowest in all 31 measured configurations; the full cell set is in raw evidence. The initial official run was invalidated because Turbo reused cached outputs from the preflight fixture; its 153 trace rows (154 metric/stream artifacts) are preserved as `task-official-failed-cache` and excluded, and a fresh work fixture passed all 1,527 observations. Audit log: `out/task/official-audit.log`; evidence: `out/task/task-official/{observations.jsonl,summary.json,identity.json}`.

### 2.6 Build systems

Selected median wall times (ms; lower is better):

| Cell | Nift | Make | Ninja | v4.12 Nift* |
|---|---|---|---|---|
| native/100/light/j4 noop | 14.78 | 6.46 | 5.03 | 16.27 |
| native/1000/light/j4 noop | 77.20 | 47.11 | 20.60 | 91.19 |
| native/1000/light/j4 leaf | 334.55 | 262.86 | 242.67 | 269.98 |
| native/1000/light/j4 full | 6,869.64 | 5,629.53 | 6,017.68 | 6,256.29 |
| native/10000/light/j4 noop | 677.56 | 706.13 | 187.01 | 793.87 |
| native/10000/light/j4 full | 74,381.76 | 59,349.42 | 62,245.76 | 68,583.90 |
| native/1000/heavy/j4 full | 15,364.42 | 13,910.35 | 14,298.21 | 15,621.58 |
| native/100/heavy/j1 full | 6,068.04 | 5,508.66 | 5,586.95 | 6,268.82 |
| tiny/1000/light/j4 noop | 64.45 | 12.10 | 14.60 | 68.95 |
| tiny/10000/light/j4 full | 20,636.54 | 5,418.37 | 8,025.51 | 15,846.31 |
| tiny/10000/light/j4 noop | 540.71 | 107.62 | 118.71 | 617.33 |

\* **Qualification:** v4.12 final ran on EPYC 7642 / Ubuntu 24.04.4 / kernel 6.8.0-134 with legacy engine default and compiler `g++ ...24.04.1`; v4.14.0 ran on EPYC 7713 / Ubuntu 24.04.5 / kernel 6.8.0-149 with Runtime 2.0 default and compiler `g++ ...24.04.2` (linker/archiver hashes also differ). These are cross-node/cross-toolchain comparisons and cannot be attributed solely to Nift. Nift no-op improved (e.g. native-10k 677.6ms vs 793.9ms old), while full builds were slower in this comparison: native-1000 full 6,869.6ms vs 6,256.3ms (+9.8%), native-10k full 74,381.8ms vs 68,583.9ms (+8.5%), tiny-10k full 20,636.5ms vs 15,846.3ms (+30%). Three small-sample cells exceed 25% range/median: `native/1000/light/batch10/nift` (69%), `tiny/10000/light/batch10/nift` (27%), `tiny/10000/light/batch10/ninja` (29%); no observations were removed and these remain descriptive. Full evidence: `out/build/evidence/build-systems-official/{summary.json,observations.jsonl,identity.json,validation.json}` and archive.

### 2.7 Template engines

Selected median times (ms per operation/case; lower is better). Nift `source-reuse` includes reparsing; peer `render` is persistent parse-plus-render. Peer prepared reuse is a separate boundary shown below.

| Case | Engine | Mode | v4.14.0 ms | v4.12.0 ms* | v4.14/v4.12* |
|---|---|---|---|---|---|
| literal | nift | fresh | 4.021 | 4.426 | 0.91× |
| literal | jinja | fresh | 86.281 | 78.642 | 1.10× |
| literal | nunjucks | fresh | 53.473 | 50.702 | 1.05× |
| literal | handlebars | fresh | 67.822 | 63.797 | 1.06× |
| literal | liquid | fresh | 63.314 | 63.970 | 0.99× |
| loop-10000 | nift | source-reuse | 24.187 | 34.085 | 0.71× |
| loop-10000 | jinja | render | 17.097 | 16.886 | 1.01× |
| loop-10000 | nunjucks | render | 9.220 | 11.820 | 0.78× |
| loop-10000 | handlebars | render | 2.110 | 2.249 | 0.94× |
| loop-10000 | liquid | render | 76.642 | 85.047 | 0.90× |
| article | nift | fresh | 4.363 | 4.695 | 0.93× |
| article | nift | source-reuse | 0.115 | 0.275 | 0.42× |
| article | jinja | render | 2.074 | 2.046 | 1.01× |
| collection | nift | source-reuse | 4.632 | 7.149 | 0.65× |

\* **Qualification / limitations:** v4.12 ran on EPYC 7642 / Ubuntu 24.04.4 / kernel 6.8.0-134 with legacy runtime default, embedded library from source `c14d068` (old adapter `764e337d`); v4.14.0 ran on EPYC 7713 / Ubuntu 24.04.5 / kernel 6.8.0-149 with Runtime 2.0 default, library from exact release source `b748a5d6` (library SHA `b70680a825b5d902d53d6ecfa9552de68bf3d82c6c96006d5336bc9b34b130a5`; adapter SHA `a67207df24b80f3063e693ba6c846390baf2b928d4a435a8e98294e684e78ab9`). The timed template executable was `work/nift-adapter` linked with `libnift_c.a`; the published v4.14.0 CLI (`6688d597...`) was version/hash checked by suite prep but was not the template benchmark executable. Raw `environment.json`/`summary.json` also carry a stale `tools.nift_source=30d177...` / `nift_version="4.11.0 source snapshot"` string; authoritative fields are top-level `nift_source_sha=b748a5d...`, the library/adapter hashes, and `build.log` (`HEAD is now at b748a5d`). Raw `audit.json` records `unsupported_nift_modes: [parse-only, prepared-AST reuse]`; Nift source-reuse includes reparsing and is not a prepared AST handle. Nift was slower than v4.12 in 26 of 43 cells (17 faster): e.g. literal source-reuse 1.34×, includes files 1.20–1.21×, many-renders/templates 1.09–1.19×, transform fresh/reuse 1.08×/1.20×, interpolation/condition reuse ~1.15×. Nift source-reuse was slower than the best peer prepared reuse in all 20 reusable cases (e.g. loop-10k 24.19ms vs Handlebars 1.59ms; collection 4.63ms vs Handlebars 0.61ms; article 0.115ms vs Handlebars 0.009ms), as expected for a distinct unsupported boundary. Favorable Nift deltas are loop-10k source-reuse 24.19ms vs 34.08ms (-29%), collection source-reuse 4.63ms vs 7.15ms (-35%), article source-reuse 0.115ms vs 0.275ms (-58%), literal fresh 4.02ms vs 4.43ms (-9%), article fresh 4.36ms vs 4.69ms (-7%). Peer deltas are mixed and cannot be attributed to Nift; cross-host comparisons are descriptive. Full evidence: `out/template/evidence/work/official/{summary.json,observations.jsonl,environment.json,audit.json}`. Prepared-reuse comparison:

| Case | Nift source-reuse ms | Best peer prepared reuse ms | Nift / best peer |
|---|---|---|---|
| article | 0.115 | handlebars 0.009 | 12.7× |
| collection | 4.632 | handlebars 0.612 | 7.6× |
| condition | 0.026 | nunjucks 0.001 | 51.9× |
| includes-1 | 0.044 | handlebars 0.003 | 15.5× |
| includes-4 | 0.079 | handlebars 0.003 | 23.6× |
| includes-8 | 0.130 | handlebars 0.004 | 31.9× |
| interpolation | 0.032 | nunjucks 0.001 | 47.7× |
| literal | 0.020 | nunjucks 0.001 | 39.3× |
| loop-10 | 0.061 | handlebars 0.005 | 12.3× |
| loop-100 | 0.262 | handlebars 0.018 | 14.5× |
| loop-1000 | 2.319 | handlebars 0.235 | 9.9× |
| loop-10000 | 24.187 | handlebars 1.587 | 15.2× |
| many-renders-100 | 0.026 | nunjucks 0.000 | 52.1× |
| many-renders-1000 | 0.027 | nunjucks 0.001 | 49.7× |
| many-templates-10 | 0.025 | nunjucks 0.001 | 46.8× |
| many-templates-100 | 0.026 | nunjucks 0.001 | 40.8× |
| many-templates-1000 | 0.026 | nunjucks 0.001 | 28.1× |
| nested-loops | 0.735 | handlebars 0.051 | 14.3× |
| nested-object | 0.028 | nunjucks 0.001 | 34.6× |
| transform | 0.025 | nunjucks 0.000 | 52.8× |

Source-reuse and prepared reuse are deliberately distinct boundaries; prepared peers have a public prepared-template handle, while Nift does not. Do not read the ratio column as an apples-to-apples prepared-API claim.

### 2.8 Website generator

All-core full-build medians (ms, lower is better):

| Pages | Nift cold | Hugo cold | Astro cold | VitePress cold | v4.13 Nift cold* |
|---|---|---|---|---|---|
| 100 pages | 18.15 | 91.96 | 1,652.28 | 2,434.21 | 23.46 |
| 1,000 pages | 129.78 | 248.47 | 5,074.00 | 8,093.63 | 136.57 |
| 10,000 pages | 1,249.70 | 1,837.92 | 69,948.82 | 86,888.34 | 1,436.53 |

Warm full-build medians and Nift incremental medians (ms):

| Pages | Nift warm | Hugo warm | Astro warm | VitePress warm | Nift no-op | Nift one-page | Nift shared-template |
|---|---|---|---|---|---|---|---|
| 100 | 16.23 | 85.70 | 1,671.16 | 2,596.43 | 8.39 | 8.09 | 15.97 |
| 1,000 | 100.43 | 230.35 | 5,107.49 | 8,028.18 | 36.48 | 39.70 | 125.09 |
| 10,000 | 969.05 | 1,922.42 | 70,403.41 | 89,060.97 | 318.94 | 324.52 | 1,217.05 |

Targeted-build medians (ms):

| Pages | Case | v4.14.0 Nift | v4.13.0 Nift* |
|---|---|---|---|
| 100 | fresh-full | 17.40 | 19.50 |
| 100 | targeted-one-page | 6.43 | 6.61 |
| 1,000 | fresh-full | 132.13 | 150.84 |
| 1,000 | targeted-one-page | 18.90 | 21.96 |
| 10,000 | fresh-full | 1,272.78 | 1,487.66 |
| 10,000 | targeted-one-page | 139.46 | 196.30 |

\* **Qualification:** v4.13.0 all-core run is the historical baseline on EPYC 7713/Ubuntu 24.04.5, but suite revision and adapter changed: old suite `79fd5c0508476f32ab2f5496a288d9f1f7ba07ce` with `allcore413.py` (original script SHA `f8f3aaf1...`) vs new suite `c8ebd809494e07c329fd006556d3c2afe6fcd66e` with `allcore414.py` (original script SHA `2456dfb7...`); both use the same all-core protocol (`build-threads=-1`, `GOMAXPROCS` unset). v4.14.0 tool versions: Node 24.22.3, Hugo 0.170.1, Astro 7.4.13, VitePress 1.6.4. Nift is fastest in full cold/warm builds at every size; at 10,000 pages cold Nift is 1,249.7ms vs 1,436.5ms v4.13 (-13%), warm 969.05ms vs 1,068.6ms (-9%). Incremental no-op/one-page/shared-template are 318.9/324.5/1,217.1ms (all faster than v4.13). The first run attempt exited 1 during preparation; a same-host rerun succeeded (log shows `EXIT 1` followed by successful `WEBSITE_COMPLETE`, one website Linode total), and that rerun is the evidence used. Full evidence: `out/website/website-{100,1000,10000}.json`, summaries, `targeted-builds.json`, and `.adapter.json` receipts.

## 3. Cross-suite reconciliation

| Suite | Historical baseline | Host/engine qualification | Headline favorable / unfavorable |
|---|---|---|---|
| scripting | 20261130-v4130-bench | EPYC 7713 both; Runtime 2 both; same suite | 27/30 Nift cells faster; regressions function-calls large 1.06×, frequency-count large 1.14×, map-set large 1.11× |
| shell | 20261015-v4120-final-c14d068 | EPYC 7642→7713; Ubuntu 24.04.4→24.04.5; legacy→Runtime 2; syntax patch | Faster arithmetic/function/string + create-empty; slower processes/traverse/delete/concat; descriptive only |
| filesystem | 20261015-v4120-final-c14d068 | EPYC 7542 both; Ubuntu/kernel changed; legacy→Runtime 2; adapter patch | Large gains on read/mirror/mixed/filter; still behind some peers on walk/stat; descriptive only |
| concurrency | 20261015-v4120-final-c14d068 | EPYC 7642 both; Ubuntu/kernel changed; legacy→Runtime 2 | Large gains on schedule/wait/cpu/files; slower queue-10k, process-100, mixed-64, nested-100; descriptive only |
| task-runners | 20261130-v4130 | EPYC 7642 both; same OS/kernel/suite; Runtime 2 both | Nift improved in all selected cells and was lowest in 31/31 configurations |
| build-systems | 20261015-v4120-final-c14d068 | EPYC 7642→7713; Ubuntu/kernel changed; legacy→Runtime 2; compiler/linker updated | Noop faster; full builds slower (+9.8%/+8.5%/+30%); cross-node only, 3 high-variance cells |
| template-engines | 20261015-v4120-final-c14d068 | EPYC 7642→7713; Ubuntu/kernel changed; legacy→Runtime 2; source c14d068→b748a5d6; adapter changed | Favorable: loop -29%, collection -35%, article reuse -58%, fresh -7–9%; unfavorable: 26/43 Nift cells slower; no prepared-AST API; source-reuse trails prepared peers in all 20 reuse cases |
| website-generator | 20261130-v4130-allcore | EPYC 7713 both; same all-core protocol; suite revision 79fd5c05→c8ebd809 and adapter allcore413→allcore414 | Nift faster at all sizes: 10k cold -13%, warm -9%; incremental and targeted faster |

## 4. Limitations and owner-review notes

- Host CPU/kernel/baseline engine differences prevent attributing shell, filesystem, concurrency, build and template historical deltas solely to Nift; the report keeps those qualifications explicit and preserves unfavorable deltas.
- All results are single-suite, one-host-per-suite campaigns with no outlier removal. The build-systems suite carries three small-sample spread warnings.
- Task-runners `nift-lowest` is 31/31 configurations; the earlier cache-reuse failed attempt is preserved and excluded from official numbers.
- Suite compatibility patches are preserved; no Nift runtime source was changed for benchmarking. The filesystem filter patch changes explicit predicate code (semantics alignment) and the template measured executable is the embedded adapter, not the published CLI; raw template metadata also contains a stale tools.nift_source string (authoritative top-level hash/build log say b748a5d6).
- Raw evidence is local; nothing has been published to the Nift Labs website, lab-evidence repository, or public release assets.

## 5. Independent review

Independent read-only review was completed against raw evidence. Initial findings were substantive and were corrected: filesystem prose/database comparisons and filter-patch/historical-filter disclosure; task configuration labels/numbers, audit path and failed-attempt wording; template measured-executable/metadata caveat and omitted unfavorable 26/43 cells plus distinct prepared-reuse boundary; website warm value, same-host rerun and suite/adapter revision disclosure; per-suite CPU affinity and scripting verification wording; build/template historical engine/toolchain/source qualifications. A follow-up review verified the corrections against raw summaries, adapter receipts, logs and teardown state and concluded **pass with no material correctness issues in REPORT.md**. Its minor cleanup items (embedding teardown in campaign-results.json, updating website/build historical notes, softening the website rerun-cause sentence) were then applied.

## 6. Local evidence index

- **scripting:** `out/scripting/scripting.json`, `out/scripting/scripting-summary.json`, `out/scripting/runtime2-verification.json`, `out/scripting/machine-tools.txt`
- **shell:** `out/shell/shell-workloads.json`, `out/shell/shell-repeated-summary.json`, `out/shell/shell-application-cold-summary.json`, `out/shell/workload-validation.json`, `out/shell/machine-tools.txt`, `out/shell/shell-compat.patch`
- **filesystem:** `out/filesystem/evidence/work/official`, `out/filesystem/evidence-filter/work/official`, `out/filesystem/primary-audit.log`, `out/filesystem/filter-audit.log`, `out/filesystem/filesystem-primary.tgz`, `out/filesystem/filesystem-filter.tgz`
- **concurrency:** `out/concurrency/evidence/work/refresh-official/summary.json`, `out/concurrency/evidence/work/refresh-official/observations.jsonl`, `out/concurrency/evidence/work/environment.json`, `out/concurrency/evidence/work/refresh-official/audit.json`
- **task:** `out/task/task-official/observations.jsonl`, `out/task/task-official/summary.json`, `out/task/task-official/identity.json`, `out/task/official-audit.log`, `out/task/official-failed-cache.log`
- **build:** `out/build/evidence/build-systems-official/summary.json`, `out/build/evidence/build-systems-official/observations.jsonl`, `out/build/evidence/build-systems-official/identity.json`, `out/build/evidence/build-systems-official/validation.json`, `out/build/build-evidence.tgz`
- **template:** `out/template/evidence/work/official/summary.json`, `out/template/evidence/work/official/observations.jsonl`, `out/template/evidence/work/official/environment.json`, `out/template/evidence/work/official/audit.json`, `out/template/template-evidence.tgz`
- **website:** `out/website/website-100.json`, `out/website/website-1000.json`, `out/website/website-10000.json`, `out/website/targeted-builds.json`, `out/website/website-10000-summary.json`, `out/website/targeted-builds-summary.json`, `out/website/website-100.adapter.json`, `out/website/targeted-builds.adapter.json`
- **Workspace:** `/home/nick/Repositories/nift/benchmark-v4.14.0/`; structured summary `campaign-results.json`; teardown receipt `teardown.json`.

