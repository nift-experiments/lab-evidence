# Nift v4.12.0 vs v4.13.0 paired regression evidence

Internal regression investigation only; not part of the public lab comparison.

- Source-built both tags from exact release tags with the same GCC 13.3/default
  Make flags on one fresh g6-standard-4 Linode (AMD EPYC 7642, 4 vCPU/8 GiB,
  Ubuntu 24.04.5). Nift v4.12 binary `7dd42dce...`; v4.13 source-built binary
  `9db24584...`. No public website result is replaced.
- `ab-v412-v413.json`: 10,000-page website fixture, 15 paired measured samples
  plus 3 warmups per case, ABBA ordering; full/warm/no-op/one-page/shared.
- `nift-ab-v412-v413.json`: paired Nift-only scripting workloads, 10 measured +
  2 warmups, ABBA ordering.
- `profile-ab.json`: `perf stat` counters for fresh and warm 10k builds.

Website paired result: fresh +9.68% slower (95% bootstrap median-ratio CI
1.008–1.210), warm full −2.54% (CI 0.968–1.018, unchanged), no-op +3.22%
(CI 0.929–1.055), one-page −7.85% (CI 0.884–0.978), shared-template −2.09%
(CI 0.971–1.024). The earlier +13.4%/+13.6% public-adjacent comparison mixed
release/source and host conditions; it is not treated as a controlled result.
Perf counters show lower v4.13 instructions/cycles on both fresh and warm, so
the fresh wall regression is not explained by additional CPU work; first-build
I/O/metadata is the leading hypothesis, not Runtime 2.0.

Scripting paired result: large changes favour v4.13 (loops −92.8%, function
calls −95.8%, sort/index −89.1%, BFS −88.1%, JSON transform −82.2%),
consistent with Runtime 2.0 replacing the legacy path. No-op was unchanged
(−1.4%, CI crosses 1).
