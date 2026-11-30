# Nift v4.12.0 vs v4.13.0 paired regression evidence

Internal investigation only; not part of the public lab competition.

- Both versions were built from exact tags with the same GCC 13.3/default Make
  flags on one fresh g6-standard-4 Linode (AMD EPYC 7642, 4 vCPU/8 GiB,
  Ubuntu 24.04.5). See `builds.json`/`hosts.json`.
- `ab-v412-v413-30.json`: 10,000-page website fixture, 30 measured pairs plus
  5 warmups, ABBA ordering. The earlier 15-sample file was under-resampled and
  is retained only as a diagnostic.
- `nift-ab-v412-v413.json`: paired Nift-only scripting workloads, 10 measured
  pairs + 2 warmups.
- `task-ab-v4*-cell13`: same-host 1,000-task full-dirty task-runner A/B.
- `profile-ab.json`: perf counters for fresh/warm 10k builds.

## Website classification

Using 1,000,000 bootstrap resamples of the 30 paired ratios:

| Case | Median ratio | Change | 95% CI | Classification |
|---|---:|---:|---:|---|
| fresh full | 1.0726 | +7.26% | 0.9871–1.1441 | possible/unresolved; CI includes 1 |
| warm full | 0.9856 | −1.44% | 0.9678–1.0129 | unchanged |
| no-op | 0.9687 | −3.13% | 0.9197–1.0138 | unchanged |
| one-page | 0.9638 | −3.62% | 0.9529–0.9916 | slightly faster |
| shared template | 0.9780 | −2.20% | 0.9466–1.0167 | unchanged |

The earlier +13.4% fresh / +13.6% warm cross-host comparison is not controlled
and must not be used. The controlled result is a possible fresh-only slowdown,
not a confirmed 13–14% regression; warm full is unchanged.

Perf counters show v4.13 with fewer instructions/cycles on the profiled runs, so
the fresh wall difference is not explained by extra CPU work. First-build
I/O/metadata remains a hypothesis; the counters do not prove it.

## Scripting improvements

v4.13 (Runtime 2.0 default) vs v4.12 (legacy default), same host, paired:

- loops: −92.8% (13.9× faster)
- function calls: −95.8% (23.8× faster)
- sort/index: −89.1% (9.2× faster)
- BFS: −88.1% (8.4× faster)
- JSON transform: −82.2% (5.6× faster)
- allocation: −91.2% (11.7× faster)
- no-op: −1.4% (CI crosses 1; unchanged)

These are engine-default script microbenchmark results, not website-build or
general application claims.

## Task regression check

Same-host 1,000-task full-dirty A/B: v4.12 Nift 17,652.9 ms; v4.13 Nift
14,610.2 ms — v4.13 is 17.2% faster. The earlier cross-host +28.7% apparent
regression was confounded by host/kernel/date and is not confirmed.
