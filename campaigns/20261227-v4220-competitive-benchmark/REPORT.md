# Nift v4.22.0 benchmark refresh and regression investigation

Published release: **v4.22.0**, annotated tag object
`82a30bb34a7873063f24adfdeca061bfe9a7ff97`, release commit
`fb45607e4e402bb405615f393f30b00a02fb6f27`.
Official Linux archive `nift-4.22.0-linux-x86_64.tar.gz` SHA-256
`5b64df15db4c0ba75e2159349fb581966c45512a4269b7f85fb9d371146c0968`;
extracted executable SHA-256
`3e890ff16455873af590fdd774615d02642ab04fb7233887c93ab103f69d8f47`,
verified against the release `SHA256SUMS` and reporting `Nift v4.22.0`.
Baseline for controlled comparisons: official v4.21.0 Linux archive
(`c47bad888549c7c5426ff3e7c97455b6ea32b823be4b1d331d2308b3331bc5e0`),
executable `38185e851a7f775480e900e30ec528f750cece7f89e18b3ad62635ae338a9795`.
No Nift core code was modified for this campaign.

## Infrastructure and scope

All campaign workloads ran on fresh Sydney (`ap-southeast`) Linodes with Ubuntu
24.04.5 LTS, kernel 6.8.0-155-generic. Canonical four-suite hosts were
`g6-standard-4` (4 vCPU / 8 GiB, AMD EPYC 7713); template VM, incremental and
large-project hosts were `g6-standard-6` (6 vCPU / 16 GiB, AMD EPYC 7642).
Competing tools remained pinned: Hugo 0.170.1, Astro 7.4.13, VitePress 1.6.4,
Node.js 24.22.3, GNU Make 4.4.1, Ninja 1.13.2, the scripting and template-engine
cohorts from the established suites. Eight temporary Linodes were deleted and
confirmed absent by HTTP 404; estimated campaign spend was **US$1.08**
(`teardown.json`). Unrelated active Linodes belonging to other sessions were
not touched.

Measured suites:

- **Refreshed on v4.22.0:** website generator (minimal 100/1,000/10,000 pages +
  controlled methodology profiles), build systems, template engines, scripting
  regression verification, plus new same-host studies for the opt-in template
  VM, four incremental modes, cross-machine relocation, million-page full-build
  regression and 100k–10M tracking/large-project operations.
- **Retained historical:** shell, filesystem automation, concurrency and task
  runners. These measure runtime/filesystem areas whose contracts did not change
  in v4.22 and retain their correctly attributed v4.18/v4.19 data.

## Headline findings

### Website generator

On 10,000 minimal pages, Nift's fresh-fixture median was **995.5 ms** and warm-full
**700.7 ms**, versus Hugo 1,654.4/1,688.9 ms, Astro 68,181.8/69,039.2 ms and
VitePress 84,312.9/85,406.3 ms on the same all-core host. Nift incremental
medians were no-op **114.8 ms**, one changed page **117.3 ms** and shared-template
**820.3 ms**. Explicit one-page targeted builds were **5.90 ms** at 100 pages,
**11.25 ms** at 1,000 and **55.31 ms** at 10,000 pages, each compared against a
fresh full reference and byte-validated. The refreshed methodology profiles
(1,000 pages, five samples + one warm-up) retained cgroup-v2 exact peaks and
sampled working sets: Nift fresh medians ranged from 122.8 ms/13.0 MiB cgroup
(minimal) to 252.5 ms/77.6 MiB cgroup (heterogeneous), and 223.5 ms/69.3 MiB
(heterogeneous-uniform). Development feedback, 100-edit persistent sessions,
agent-style workflows, interrupted-build recovery and cache-state probes were
rerun; all 14 recovery scenarios and all production correctness gates passed.
Nift still requires explicit reload (no HMR claim).

### Build systems (same-node comparison)

In the refreshed focused same-node plan (762 observations, 114 cells; exact
rebuilt sets, output hashes and independent distribution audit passed), Nift's
gap to Ninja narrowed on no-op and leaf incremental work relative to the earlier
same-suite v4.19 cohort: at 10,000 light units Nift/Ninja median ratio was
**2.78×** for no-op (was 3.17×) and **1.08×** for leaf (was 1.27×); at 1,000
light units Nift/Make leaf improved from 1.24× to 1.13× and Nift/Ninja no-op
from 3.49× to 3.09×. Nift remained competitive on full builds (10,000 light:
Nift 65.67 s vs Ninja 63.95 s vs Make 59.38 s on this host). Absolute timings
were 6–20% slower across *all* tools than the v4.19 us-east series, consistent
with host/CPU differences; same-campaign ratios are the defensible comparison.
Leaf/heavy/no-op evidence is retained with min–max variability, including small
sample counts.

### Opt-in template VM (v4.22)

On the same official v4.22.0 binary, all six representative museum migration
templates at 50,000 pages each were **100% VM-admitted**, fell back on **0 pages**
and produced **byte-identical output**:

| Template (50,000 pages) | Legacy ms | VM ms | Change | Legacy / VM wait4 RSS KiB |
|---|---:|---:|---:|---:|
| NHM agent | 10,604.5 | 6,133.4 | **−42.2%** | 50,592 / 51,618 |
| NHM faithful | 14,094.0 | 6,728.0 | **−52.3%** | 50,898 / 49,648 |
| Smithsonian agent | 11,100.2 | 6,135.5 | **−44.7%** | 48,468 / 54,580 |
| Smithsonian faithful | 15,087.2 | 7,512.3 | **−50.2%** | 51,690 / 50,508 |
| Museums Victoria agent | 8,334.1 | 5,177.9 | **−37.9%** | 41,776 / 43,756 |
| Museums Victoria faithful | 10,983.8 | 5,356.0 | **−51.2%** | 45,924 / 47,922 |

The crossover is workload-dependent. A repeated-loop workload was 20.2% faster
and nested partials 13.6% faster; complex contexts 6.5% faster; conditional
rendering (+1.5%), conditional inputs (+11.1%) and small/10k simple templates
were parity or slightly slower. **Content-heavy pages were 5.05× slower** under
the VM (200 pages: 48.0 ms legacy vs 242.2 ms VM) because page content is itself
compiled per page and compilation dominated. Museum incremental builds were near
parity (0.2–0.34 s) and targeted builds 15–36 ms in both renderers. Exact cgroup
peaks were ~1–3% higher for the VM on museum runs; wait4 RSS stayed within a few
MiB. Verified semantics against the release binary: unset = legacy; `1` and
`require` both enable strict VM admission with build errors on refusal; `fallback`
falls back only before VM execution starts; unknown/typo values silently disable
the VM.

### Incremental modes and combined matrix

On a 10,000-page project, all four modes were exercised across no-op, one/ten
pages, shared template, timestamp-only change, content change with preserved
mtime, add/remove/rename, dependency add/remove, SIGKILL recovery and
cross-machine relocation. Results matched the documented contracts: `modified`
left stale output only when content changed with mtime preserved (documented
limitation); `hash` and `hybrid` detected it; `hybrid-exp` also detected it via
metadata mismatch + hash while avoiding output rebuilds on timestamp-only
changes (observed hash/meta-refresh telemetry, not assumed equivalence). All
interrupted-build recoveries produced byte-identical output. All eight
default/VM × four-mode combinations on 1,000 pages produced identical output.
At that small scale the VM was parity/slightly slower (e.g. modified full 122.8
ms default vs 125.8 ms VM; shared template 95.2 vs 104.3 ms), reinforcing that VM
adoption is workload-dependent. Experimental `hybrid-exp` improved no-op
(39.2 vs 54.9–57.1 ms) and one-page rebuilds (35.9 vs 55.9–56.1 ms) at this
scale but remains experimental.

Cross-machine transfer (10,000 pages, two g6-standard-4 Linodes, 819 KB–1.45 MB
tars, ~0.29–0.32 s transfer, 1.46–2.42 s extraction, separate from build time):
with preserved timestamps every mode was a no-op with byte-identical output;
after recreating timestamps with identical content, `modified` and `hybrid`
rebuilt 10,000 pages, `hash` rebuilt 0, and `hybrid-exp` rebuilt 0 output pages
after 10,001 hashes and 10,000 metadata refreshes. A real post-transfer edit
rebuilt exactly one page in every mode; deletion left no stale output. A
v4.21-built transferred project opened in v4.22 with byte-identical output, and
a v4.21 cache on the 100k conversion fixture was opened by v4.22 with zero
rebuilt pages in 357.5 ms.

### Large-project tracking and global incremental operations

Six figure/seven-figure scaling results (median or single observation clearly
labelled in raw data):

| Entries | v4.21 track one | v4.22 track one | v4.21 untrack one | v4.22 untrack one | v4.22 batch remove 1,000 | v4.22 batch add 1,000 |
|---:|---:|---:|---:|---:|---:|---:|
| 100,000 | 984.6 ms | **18.0 ms** | 585.7 ms | **15.9 ms** | 51.5 ms | 465.9 ms |
| 1,000,000 | 8,007.5 ms | **14.6 ms** | 4,612.0 ms | **18.8 ms** | 52.7 ms | 9,448.3 ms |
| 2,000,000 | 16,606.8 ms | **19.2 ms** | 10,402.2 ms | **19.8 ms** | 62.8 ms | 16,929.5 ms |
| 5,000,000 | 40,095.8 ms | **23.3 ms** | 26,295.4 ms | **22.2 ms** | 74.1 ms | 47,582.3 ms |
| 10,000,000 | 116,551.2 ms | **22.1 ms** | 62,456.9 ms | **25.5 ms** | 84.9 ms | 87,693.2 ms |

The previously observed seven-million-page untrack improvement is confirmed in
kind (single-page untrack tens of ms; batch untrack 1,000 at 10M is 84.9 ms),
while the 10M batch-add manifest is a **new documented scaling limitation**
(87.7 s; linear-ish with registry size). Invalid batch manifests rolled back
unchanged. v4.21 does not implement `--batch` and silently treats it as a page
name. Global incremental checks on 1M pages improved materially: settled no-op
2,542.6→1,645.5 ms (−35%), status 2,450.1→1,581.6 ms (−35%), one dirty page
4,388.1→3,197.2 ms (−27%), ten dirty 4,419.3→3,295.3 ms (−25%) and targeted
single 33.0→8.9 ms (−73%). 100k improved similarly (no-op 235.5→164.6 ms,
status 231.3→180.9 ms, targeted 15.5→7.8 ms).

### Million-page full-build regression

Four ABBA-paired full builds per binary (eight total) of the same 1,000,000-page
synthetic NHM-shaped corpus were measured with sync/writeback sampling and
per-run CPU, RSS, filesystem inputs/outputs and disk sectors retained. All-run
medians: v4.21.0 **289.6 s** (range 233.4–299.2) vs v4.22.0 **297.0 s** (range
283.2–336.9), **+2.5%**. The very first run (v4.21, block 0 position 0) had
filesystem input 992 vs 6.2–8.5 million for every later run (source files still
cached from fixture creation) and was ~50–60 s faster than all other runs.
Excluding that acquisition effect gives medians of 294.6 vs 297.0 s (**+0.8%**).
Per-block medians differed by +11.2% and +7.4% with substantial within-cell
spread; CPU and max RSS (~1.20 GiB) were essentially identical, filesystem
output block counts matched, and immediate first-incremental latency improved
(4,347→3,825 ms median). The earlier single-observation 12.8% regression is
**not reproduced as a 12.8% effect**; these data rule out a large reproducible
regression but cannot exclude a small single-digit overhead, and are too noisy
to establish equivalence confidently. Further profiling is an engineering
follow-up, not a reason to open another release campaign.

## Consolidated regression assessment

| Benchmark | Workload | Controlled / baseline | v4.22 | Change | Assessment |
|---|---|---|---:|---:|---|
| Template VM | 50k museum templates (6) | Legacy same binary | 5.18–7.51 s | **−38% to −52%** | Strong win; 100% admitted, byte-identical |
| Template VM | Content-heavy 200 pages | Legacy same binary | 242.2 ms | **+405% regression** | Keep VM opt-in; compile-per-page-body boundary |
| Template VM | Conditional inputs 1k | Legacy same binary | 163.3 ms | +11.1% slower | Workload-dependent |
| Template VM | Nested partials / loops | Legacy same binary | 165.8 / 159.4 ms | −13.6% / −20.2% | Beneficial for admitted repeated template work |
| Combined matrix | 1k simple pages | Default same binary | 125.8 ms full | +2.4% vs default | Parity/slightly slower at small scale; verify workload |
| Incremental | mtime-only identical content | 10k pages | hybrid-exp no output rebuild | avoids output rewrite | Expected experimental behaviour; metadata refresh cost retained |
| Incremental | content change with preserved mtime | 10k pages | seen only by hash/hybrid/hybrid-exp | `modified` stale | Documented `modified` contract boundary |
| Cross-machine | new timestamps identical content | 10k pages | hash 0 / modified+hybrid 10k rebuilt | hybrid-exp 0 output rebuild + hash/meta refresh | Portable modes behave as documented; experimental validated |
| Tracking | 10M single untrack | v4.21 same host | 25.5 ms | **−99.96%** vs 62.46 s | Massive improvement confirmed |
| Tracking | 10M batch add 1,000 | v4.21 unsupported | 87.7 s | new limitation | Scales with registry; recommend batching strategy / future optimization |
| Large project | 1M global no-op / status | v4.21 same host | 1.65 / 1.58 s | **−35% / −35%** | Clear improvement |
| Large project | 1M targeted single | v4.21 same host | 8.9 ms | **−73%** | Clear improvement |
| Million full build | 1M full (ABBA, 4+4) | v4.21 same host | 297.0 s | **+2.5% all / +0.8% stable median** | 12.8% regression not reproduced; small/noisy difference, more sampling recommended |
| Build systems | 10k no-op / leaf vs Ninja | Same-campaign ratio | 2.78× / 1.08× | improved from 3.17× / 1.27× | Gap to Ninja narrowed |
| Build systems | Absolute all systems | v4.19 different host | 6–20% slower all tools | host difference | Do not attribute cross-host absolute deltas to Nift |
| Website generator | 10k minimal fresh | v4.19 different host | 995.5 ms | −17.5% (all tools faster too) | Descriptive cross-host only; same-host competitor ordering retained |
| Scripting | 30 Nift cells | v4.19 different host | 7 faster / 23 slower (0.76–1.32×) | host/runtime noise | No v4.22 runtime change; descriptive regression check only |
| Template engines | 43 Nift cells | v4.19 different host | 42 faster / 1 slower | 0.75–1.25× | No template-engine contract change; refreshed cohort retained |
| Shell/FS/concurrency/task | canonical suites | v4.18/v4.19 retained | not rerun | n/a | Unaffected by v4.22; historical attribution preserved |

## Evidence and limitations

Raw observations, failed/retried recovery attempts, exact cgroup peaks, sampled
working sets, output hashes, transfer receipts, machine/tool versions and
teardown records are retained under `out/` and the per-suite series directories.
Cross-version comparisons use different Sydney hosts from the earlier us-east
campaigns where noted; controlled same-host comparisons are identified
separately. Shared cloud hosts, synthetic museum-shaped contexts, two-sample
museum full builds, single observations for structural mutations and large-scale
tracking, and noisy million-page full builds limit generalization. No outliers
were removed. Speculative recommendations for a future Nift release (embedding
updated build/VM/tracking guidance in generated `HANDOVER.md`/scaffolding, and
investigating large batch-add validation scaling and million-page filesystem
sampling) are recorded for engineering follow-up rather than implemented here.
