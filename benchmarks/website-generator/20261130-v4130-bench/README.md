# Nift v4.13.0 website-generator campaign

Correctness-gated single-CPU measurements of minimal generated-page throughput:
Nift v4.13.0, Hugo 0.170.1, Astro 7.4.13 and VitePress 1.6.4 on Node.js 24.22.3.

- Host: fresh g6-standard-4 Linode, us-east, AMD EPYC 7713, 4 vCPU / 8 GiB,
  Ubuntu 24.04.5, kernel 6.8.0-149-generic.
- Every timed process pinned to CPU 0; Nift `build_threads=1`; Hugo
  `GOMAXPROCS=1`. This is a single-CPU cohort, not an all-core claim.
- 100, 1,000 and 10,000 minimal pages; 5 measured samples + 1 warmup per cell.
- Fresh fixture recreates the project but retains shared pinned node_modules and
  generated dependency caches; warm full removes generated output/cache while
  retaining other build state. Neither is a machine-cold boot; OS caches are
  uncontrolled.
- Nift website builds use ordinary `nift build`/`nift build --all`, not the
  Runtime 2.0 scripting VM. Runtime scripting performance and website-build
  performance are separate.
- Exact routes, titles, headings and body are checked after every build.
  VitePress emits one extra validated 404 page. Astro/VitePress retain their
  hydration/assets; output volume is not normalized.
- Nift release archive SHA-256 `d93760ba...`; extracted binary `c1fa47ec...`;
  measured suite `c8ebd809494e07c329fd006556d3c2afe6fcd66e`.

The 10,000-page Hugo warm-full median is stable but one sample is a 4.85 s
outlier; medians and full retained samples are reported without deletion.
