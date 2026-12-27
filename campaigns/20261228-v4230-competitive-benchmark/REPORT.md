# Nift v4.23.0 benchmark refresh

Released Nift **v4.23.0**, release commit
`5f36485683ba80ed1f7af64c178b8f87f5e4ab07`, Linux archive SHA-256
`48bc477cf44857c3d6e801afb22d3f0665c19896a8bedc892df5c52f41b205c2`, extracted
executable SHA-256
`0cc22a835dc22474f8b38bbfccf24e72a770856741715495fc9756d45088d2a9`
(`Nift v4.23.0`). Same-host historical baseline: official v4.22.0 executable
`3e890ff16455873af590fdd774615d02642ab04fb7233887c93ab103f69d8f47`
(archive `5b64df15db4c0ba75e2159349fb581966c45512a4269b7f85fb9d371146c0968`).
No Nift core code was modified for this campaign.

## Infrastructure and scope

All measured workloads ran on fresh Sydney (`ap-southeast`) Ubuntu 24.04.5
Linodes (kernel 6.8.0-155-generic). Four-suite hosts were `g6-standard-4`
(4 vCPU / 8 GiB, AMD EPYC 7713 for template/scripting and AMD EPYC 7642/7713
for website/build as recorded); template/incremental hosts were
`g6-standard-6` (6 vCPU / 16 GiB, AMD EPYC 7713). Large-project tracking ran
on a `g6-standard-6` with a 1 TiB ext4 volume (134M inodes). Flat global
validation ran on a separate same-plan `g6-standard-6`; sharded global
validation ran on another same-plan `g6-standard-6` with the root ext4
filesystem. Flat and sharded profiles are therefore separate hosts/profiles,
not cross-profile paired. Workloads ran sequentially per host. All 22
campaign instances and the 1 TiB volume were deleted and verified absent by
HTTP 404; estimated campaign spend was US$1.46 (`teardown.json`).

Refreshed with the official binary: website generator (100/1,000/10,000-page
comparison plus production profiles, cgroup memory, development/browser
feedback, agentic workflows, recovery and shared-data incremental), build
systems, template engines (embedded library from release source), template
engine legacy/VM configuration, supported incremental modes, cross-machine
cache transfer, scripting regression verification, and large-project
tracking/global validation. Shell, filesystem automation, concurrency and
task runners were unaffected and retain their historical v4.18/v4.19 evidence.

## Website generator

10,000 minimal pages, all-core same host, five samples + one warmup (median):

| Generator | Fresh fixture ms | Warm full ms |
|---|---:|---:|
| Nift | **1,352.7** | **928.5** |
| Hugo 0.170.1 | 2,101.6 | — |
| Astro 7.4.13 | 98,760.9 | — |
| VitePress 1.6.4 | 115,347.5 | — |

Nift incremental medians: no-op **188.2 ms**, one page **174.8 ms**, shared
template **1,142.6 ms**. Explicit targeted builds: **7.12 / 18.68 / 68.59 ms**
at 100 / 1,000 / 10,000 pages, byte-validated against a full rebuild. Output
and route correctness passed for every sample; all 14 interrupted-build
recovery scenarios were correct. Production profiles (1,000 pages, fresh,
five samples) retained exact cgroup peaks and sampled working sets; Nift
fresh medians ranged from 151.7 ms (minimal) to 290.0 ms (heterogeneous), with
wait4 RSS 9.4–52.7 MiB and cgroup peaks 13.3–76.1 MiB. The shared-data
incremental supplement measured **221.3 ms** at 1,000 pages and **1,826.9 ms**
at 10,000 pages, with output equal to a full rebuild. Browser-visible
development feedback, persistent 100-edit sessions, agentic workflows and
recovery were refreshed; Nift requires explicit reload and makes no HMR claim.
Host/CPU differences from the v4.22 campaign limit cross-campaign absolute
comparisons.

## Build systems (same-node comparison)

762 observations, 114 cells; exact action sets, output hashes and independent
audit passed. Nift did **not** close the no-op gap to Ninja on this host:
Nift/Ninja median ratios were **3.63×** at 1,000 light units and **3.29×** at
10,000 light units for no-op; one-file leaf ratios were 1.26× and 1.65×. At
10,000 light units clean full build medians were Make 57.60 s, Ninja 58.85 s,
Nift 59.24 s. The build host CPU was AMD EPYC 7642 (48-core) rather than the
v4.22 host's EPYC 7713; same-campaign ratios are the defensible comparison.

## Template engines and legacy vs VM

Embedded full template-engine matrix (375 cells, 17,950 measured observations,
750 warmups) passed audit and byte checks. Project-level
`template-engine: legacy|vm|vm-strict` was verified with environment precedence:
unknown config values fail; strict/unadmitted templates fail; `vm` falls back
before execution; env `0` overrides config VM; env `require`/`1` is strict.
Six 50,000-page museum templates were 100% VM-admitted, fell back on 0 pages and
produced byte-identical output; VM full builds improved legacy by **−38.2% to
−50.4%** (e.g. Smithsonian faithful 11,530→6,251 ms; NHM agent
10,508→6,496 ms). The crossover remains workload-dependent: content-heavy
pages were **+411.6%** slower under the VM (51.3→262.5 ms at 200 pages), while
repeated loops improved −17.9%; 10,000 simple pages were 10.2% slower. Legacy
remains the default.

## Incremental modes and cross-machine portability

On 10,000 pages (same fixture/host), v4.23 `modified` / `hash` / `hybrid`
no-op medians were **125.2 / 385.6 / 167.7 ms**. v4.22 original hybrid was
440.0 ms on the same fixture; v4.22 experimental hybrid-exp was 163.5 ms.
v4.23 `hybrid` no longer rebuilds output on timestamp-only changes (0 built,
1 hash, 1 metadata refresh) while timestamp-preserving content changes are
detected by hash/hybrid (modified leaves stale output, its documented
contract boundary). v4.23 `hybrid-exp` is a compatibility alias (same built
counts/outputs, not a separate algorithm).

Cross-machine (two Sydney `g6-standard-4` hosts, 10,000 pages): preserved-
timestamp transfer produced 0 rebuilds in all modes; recreating timestamps
rebuilt 10,000 in `modified` and 0 in `hash`/`hybrid` (hybrid verified hashes
and refreshed 10,000 metadata records); missing or corrupt derived metadata
safely rebuilt 10,000 pages with byte-identical output; a real post-transfer
edit rebuilt exactly one page and matched a clean reference; deletion left no
stale output. Older caches opened safely: v4.22 original hybrid rebuilt all
2,000 pages once; v4.22 hybrid-exp rebuilt 0 and refreshed metadata; v4.21
modified rebuilt 36 pages (upgrade edge) with equal output. All 6
renderer × mode combinations (legacy/vm × modified/hash/hybrid) at 1,000 pages
were byte-equivalent; SIGKILL recovery was correct for all three modes.

## Large-project tracking and global validation

Tracking registry mutations (synthetic 100k–10M entries, same host, pristine):

| Operation (median ms) | 100k | 1M | 5M | 10M |
|---|---:|---:|---:|---:|
| v4.22 batch add 1k | 585.6 | 6,691.6 | 279.7* | 299.6* |
| v4.23 batch add 1k | 232.1 | 272.4 | 268.6 | 312.4 |
| v4.22 batch remove 1k | 199.8 | 228.8 | 33,512.0 | 88,616.2 |
| v4.23 batch remove 1k | 54.0 | 59.3 | 151.1 | 63.0 |
| v4.22 add 5k | 2,288.7 | 24,013.7 | 129,693.4 | >300,000 timeout |
| v4.23 add 5k | 1,000.4 | 1,071.4 | 1,243.1 | 1,236.2 |
| v4.22 remove 5k | 2,126.7 | 24,876.4 | 123,082.4 | n/a |
| v4.23 remove 5k | 155.5 | 182.3 | 248.9 | 186.1 |
| v4.23 base remove 1k | 19.6 | 21.4 | 19.7 | 30.2 |

(*v4.22 5M/10M add-1k cells reflect earlier overlay/compaction state in the
batch sequence; the dedicated overlay-cliff test is unambiguous below.)
Dedicated 2,000-overlay then add-1,000 cliff: v4.22 **2.37 / 5.01 / 7.92 /
40.61 / 88.24 s** at 100k→10M versus v4.23 **0.243 / 0.253 / 0.259 / 0.286 /
0.293 s** (10M: ~300× faster). Explicit maintenance compaction
(`NIFT_TRACKING_OVERLAY_MAX_OPS=1`) at 10M took 23.6 s / 2.86 GiB and rewrote
canonical state once. Metadata storage at 10M: tracked.json 732.8 MiB,
tracked-cache 504.6 MiB, index 1.2 MiB; only 9 files in `.nift` (no per-page
metadata files). Single-page mutations stayed tens of ms across scales.

Global incremental validation (warm settled medians, same fixture/host; flat
NHM-shaped and 256-shard Smithsonian-shaped content-only fixtures):

| Pages | Layout | v4.22 no-op ms | v4.23 no-op ms | v4.22 status ms | v4.23 status ms | v4.22 no-op RSS MiB | v4.23 no-op RSS MiB |
|---:|---|---:|---:|---:|---:|---:|---:|
| 100k | flat | 159.0 | **87.6** | 146.1 | **79.3** | 39.9 | **18.0** |
| 500k | flat | 617.5 | **372.9** | 655.4 | **345.0** | 164.4 | **45.0** |
| 1M | flat | 1,292.3 | **625.8** | 1,391.0 | **672.0** | 321.2 | **80.6** |
| 100k | 256 shards | 349.5 | **146.7** | 319.0 | **153.4** | — | — |
| 500k | 256 shards | 1,828.3 | **618.8** | 1,385.9 | **537.4** | — | — |
| 1M | 256 shards | 3,308.4 | **1,292.7** | 3,116.5 | **1,109.2** | — | — |

Cold-cache 1M flat no-op was 6,043→5,667 ms with RSS 320→78 MiB; sharded 1M
cold no-op 7,882→7,282 ms with RSS 239→71 MiB. Shared template change rebuilt
all pages and matched output (1M flat 99.0→93.3 s; 1M sharded 111.0→92.6 s).

Page additions/deletions on full projects: v4.23 added and built 1,000 pages
in **0.55 / 2.38 / 5.23 s** at 100k / 500k / 1M flat (v4.22: 48.2 / 244.8 s
at 100k / 500k); multi-name `nift rm` removed tracking/content/output and
left no stale output. A **targeted-build regression** was observed in v4.23:
clean targeted builds scaled with total pages (49/97/192 ms flat at
100k/500k/1M; 37/146/302 ms sharded) while v4.22 stayed ~16–36 ms. Outputs
were correct; recorded for core follow-up rather than fixed here.

## Limitations

Global-validation fixtures used content-only tracked records without per-page
JSON context files to bound repeated fixture I/O; flat states stopped at 1M
(5M flat output creation was prohibitive on the 16 GiB host and was abandoned),
and sharded states stopped at 1M. 10M global states, 17.36M/25M synthetic
cohorts and 32/64 GiB memory sweeps were not rerun; 100k–10M tracking registry
work is complete. Flat and sharded profiles ran on separate same-plan hosts.
Synthetic results do not replace real migration reports. Raw samples,
warmups, failures/corrections, machine/tool receipts and teardown records are
retained here and in per-suite evidence.
