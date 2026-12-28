# Nift v4.16.0 website-generator methodology campaign — summary

Measured published Nift v4.16.0 binary: `43f8c7767b05923360f1ea9abf7c6754eb75179188ad608fa379af79aa637b92`; suite commit `419e1304f9c3a053ccfc6d39be8e54034c839e56`.

## Calibration
Cgroup calibration pass: **True**. Exact peak and sampled maxima/estimated working-set are published separately; see raw evidence. Instrumentation overhead: `{"coarse_10s": {"wall_ms": 572.654088, "sampled_points": 0, "exact_memory_peak_bytes": 67391488, "max_pss_bytes": null}, "light_20ms": {"wall_ms": 568.554935, "sampled_points": 28, "exact_memory_peak_bytes": 67653632, "max_pss_bytes": null}, "heavy_pss_100ms": {"wall_ms": 573.042634, "sampled_points": 5, "exact_memory_peak_bytes": 67653632, "max_pss_bytes": 67266560}}`.

## Production profiles (full builds; medians)

| Profile | Mode | Tool | Wall ms | Wait4 MiB | Cgroup peak MiB | Diff MiB | Rel. vs wait4 | Working set MiB | Procs | Threads |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| minimal | application-cold | Nift | 163.6 | 8.9 | 12.9 | 4.1 | 45.8% | 12.3 | 1 | 5 |
| minimal | warm-full | Nift | 105.1 | 8.8 | 7.7 | -1.0 | -11.9% | 7.0 | 1 | 5 |
| minimal | application-cold | Hugo | 261.4 | 66.4 | 36.2 | -30.2 | -45.5% | 33.7 | 1 | 7 |
| minimal | warm-full | Hugo | 250.7 | 65.2 | 35.6 | -29.6 | -45.4% | 35.0 | 1 | 7 |
| minimal | application-cold | Astro | 6,358.0 | 583.2 | 529.4 | -53.8 | -9.2% | 527.9 | 1 | 37 |
| minimal | warm-full | Astro | 6,265.0 | 579.9 | 528.5 | -51.4 | -8.9% | 526.9 | 1 | 37 |
| minimal | application-cold | VitePress | 11,307.8 | 697.7 | 738.2 | 40.5 | 5.8% | 737.7 | 2 | 20 |
| minimal | warm-full | VitePress | 11,351.5 | 688.6 | 720.7 | 32.1 | 4.7% | 707.7 | 2 | 20 |
| documentation | application-cold | Nift | 216.9 | 9.1 | 13.6 | 4.5 | 49.1% | 12.6 | 1 | 5 |
| documentation | warm-full | Nift | 166.7 | 9.0 | 7.6 | -1.4 | -15.2% | 7.3 | 1 | 5 |
| documentation | application-cold | Hugo | 439.8 | 97.6 | 68.2 | -29.4 | -30.2% | 67.0 | 1 | 7 |
| documentation | warm-full | Hugo | 423.0 | 97.2 | 67.6 | -29.6 | -30.4% | 66.6 | 1 | 7 |
| documentation | application-cold | Astro | 7,387.6 | 665.7 | 596.3 | -69.4 | -10.4% | 593.1 | 1 | 37 |
| documentation | warm-full | Astro | 7,574.9 | 667.8 | 598.3 | -69.5 | -10.4% | 594.5 | 1 | 37 |
| documentation | application-cold | VitePress | 12,174.2 | 724.5 | 752.6 | 28.1 | 3.9% | 743.3 | 2 | 20 |
| documentation | warm-full | VitePress | 12,045.1 | 719.9 | 750.4 | 30.5 | 4.2% | 735.6 | 2 | 20 |
| content-heavy | application-cold | Nift | 245.5 | 11.2 | 24.6 | 13.3 | 118.6% | 23.1 | 1 | 5 |
| content-heavy | warm-full | Nift | 195.9 | 11.1 | 18.5 | 7.4 | 66.7% | 17.4 | 1 | 5 |
| content-heavy | application-cold | Hugo | 497.0 | 142.0 | 117.1 | -24.9 | -17.5% | 112.3 | 1 | 7 |
| content-heavy | warm-full | Hugo | 495.1 | 138.4 | 113.2 | -25.2 | -18.2% | 110.7 | 1 | 7 |
| content-heavy | application-cold | Astro | 7,503.3 | 707.7 | 654.0 | -53.7 | -7.6% | 651.8 | 1 | 37 |
| content-heavy | warm-full | Astro | 7,536.5 | 706.2 | 651.3 | -54.9 | -7.8% | 649.4 | 2 | 37 |
| content-heavy | application-cold | VitePress | 14,441.5 | 1044.8 | 1147.9 | 103.1 | 9.9% | 1147.3 | 2 | 21 |
| content-heavy | warm-full | VitePress | 14,568.9 | 1044.0 | 1157.9 | 114.0 | 10.9% | 1157.7 | 2 | 21 |
| interactive | application-cold | Nift | 242.8 | 9.2 | 18.4 | 9.1 | 98.4% | 17.0 | 1 | 5 |
| interactive | warm-full | Nift | 183.8 | 9.1 | 12.1 | 3.0 | 33.0% | 11.5 | 1 | 5 |
| interactive | application-cold | Hugo | 291.5 | 70.0 | 40.4 | -29.6 | -42.3% | 38.4 | 1 | 7 |
| interactive | warm-full | Hugo | 286.5 | 69.6 | 40.5 | -29.1 | -41.8% | 36.7 | 1 | 7 |
| interactive | application-cold | Astro | 7,027.2 | 600.3 | 557.5 | -42.8 | -7.1% | 555.9 | 1 | 37 |
| interactive | warm-full | Astro | 7,011.3 | 597.7 | 556.7 | -41.0 | -6.9% | 555.1 | 1 | 37 |
| interactive | application-cold | VitePress | 11,548.0 | 650.2 | 673.8 | 23.6 | 3.6% | 665.8 | 2 | 20 |
| interactive | warm-full | VitePress | 11,521.2 | 644.4 | 674.4 | 30.0 | 4.7% | 663.5 | 2 | 20 |
| heterogeneous | application-cold | Nift | 353.3 | 40.1 | 60.7 | 20.6 | 51.5% | 53.1 | 1 | 5 |
| heterogeneous | warm-full | Nift | 302.3 | 39.5 | 54.0 | 14.5 | 36.8% | 41.9 | 1 | 5 |
| heterogeneous | application-cold | Hugo | 726.5 | 195.0 | 187.9 | -7.1 | -3.6% | 179.6 | 1 | 7 |
| heterogeneous | warm-full | Hugo | 727.6 | 198.4 | 191.1 | -7.3 | -3.7% | 183.5 | 1 | 7 |
| heterogeneous | application-cold | Astro | 9,012.7 | 1218.2 | 1150.0 | -68.2 | -5.6% | 1145.6 | 2 | 37 |
| heterogeneous | warm-full | Astro | 8,998.3 | 1223.7 | 1155.3 | -68.4 | -5.6% | 1151.7 | 2 | 37 |
| heterogeneous | application-cold | VitePress | 20,919.7 | 1453.1 | 1608.2 | 155.2 | 10.7% | 1558.1 | 2 | 22 |
| heterogeneous | warm-full | VitePress | 20,954.8 | 1464.9 | 1650.1 | 185.2 | 12.6% | 1598.5 | 2 | 21 |
| heterogeneous-uniform | application-cold | Nift | 291.4 | 17.2 | 46.8 | 29.5 | 171.2% | 45.3 | 1 | 5 |
| heterogeneous-uniform | warm-full | Nift | 234.0 | 17.1 | 40.7 | 23.6 | 137.5% | 39.7 | 1 | 5 |
| heterogeneous-uniform | application-cold | Hugo | 687.5 | 156.6 | 148.0 | -8.6 | -5.5% | 145.4 | 1 | 7 |
| heterogeneous-uniform | warm-full | Hugo | 689.1 | 154.9 | 145.8 | -9.0 | -5.8% | 145.1 | 1 | 7 |
| heterogeneous-uniform | application-cold | Astro | 8,778.9 | 1276.6 | 1261.9 | -14.7 | -1.1% | 1236.1 | 1 | 37 |
| heterogeneous-uniform | warm-full | Astro | 8,589.0 | 1269.6 | 1255.7 | -14.0 | -1.1% | 1254.1 | 1 | 37 |
| heterogeneous-uniform | application-cold | VitePress | 19,728.5 | 1588.9 | 1804.0 | 215.1 | 13.5% | 1763.1 | 2 | 20 |
| heterogeneous-uniform | warm-full | VitePress | 19,908.8 | 1594.6 | 1855.7 | 261.0 | 16.4% | 1813.8 | 2 | 20 |

## Nift incremental production (median ms)

| Case | Wall ms | Wait4 MiB | Cgroup peak MiB | Relative vs wait4 | Working set MiB |
|---|---:|---:|---:|---:|---:|
| no-op | 28.7 | 8.9 | 3.8 | -57.4% | — |
| one-page | 31.8 | 8.9 | 3.8 | -57.5% | — |
| ten-page | 36.6 | 8.8 | 3.8 | -56.9% | — |
| one-percent | 33.4 | 8.8 | 3.8 | -56.8% | — |
| shared-template | 134.0 | 8.9 | 6.5 | -27.1% | 2.2 |
| fully-dirty | 133.7 | 8.9 | 6.3 | -28.7% | 2.3 |
| add-page | 30.9 | 8.9 | 3.8 | -57.5% | — |
| delete-page | 27.0 | 8.8 | 3.8 | -56.8% | — |

## Development feedback (browser-visible medians / scenarios)

Capabilities, startup boundaries, feedback scenarios, add/delete, shared-change and 100-operation session summaries are retained in `development` of the machine-readable summary. "Server update (no explicit Playwright reload)" is distinct from HMR: Nift uses explicit reload; Hugo/Astro/VitePress changed the browser DOM without a Playwright reload, but every JS-component edit reset the counter, so no state-preservation/HMR claim is made.

| Tool | Counter before | Counter after | State preserved | Method |
|---|---:|---:|---|---|
| Nift | 2 | 0 | no | explicit_reload |
| Hugo | 2 | 0 | no | server_update_no_explicit_playwright_reload |
| Astro | 2 | 0 | no | server_update_no_explicit_playwright_reload |
| VitePress | 2 | 0 | no | server_update_no_explicit_playwright_reload |

Development correctness failures retained in raw/summary tables: Hugo delete_page.

## Agentic workflows

- Nift / dev_browser_automation: correct=True; steps 2053.0 ms; complete+publish 2092.7 ms; peak cgroup 16.8 MiB
- Nift / warm_full_production: correct=True; steps 334.5 ms; complete+publish 367.4 ms; peak cgroup 3.1 MiB
- Nift / incremental_production: correct=True; steps 283.9 ms; complete+publish 313.8 ms; peak cgroup 3.6 MiB
- Nift / targeted_production: correct=True; steps 94.2 ms; complete+publish 130.2 ms; peak cgroup 3.1 MiB
- Hugo / dev_browser_automation: correct=True; steps 4729.2 ms; complete+publish 4839.4 ms; peak cgroup 25.7 MiB
- Hugo / warm_full_production: correct=True; steps 1075.8 ms; complete+publish 1182.9 ms; peak cgroup 16.8 MiB
- Astro / dev_browser_automation: correct=True; steps 1817.3 ms; complete+publish 3940.5 ms; peak cgroup 391.9 MiB
- Astro / warm_full_production: correct=True; steps 20615.6 ms; complete+publish 22667.4 ms; peak cgroup 262.8 MiB
- VitePress / dev_browser_automation: correct=True; steps 334.6 ms; complete+publish 3705.4 ms; peak cgroup 332.1 MiB
- VitePress / warm_full_production: correct=True; steps 36446.2 ms; complete+publish 40253.9 ms; peak cgroup 336.9 MiB

## Interrupted-build recovery

- Nift / full_build / SIGTERM: interrupted=True; correct=True; recovery 265.0 ms; observed files written 976; missing=0; mismatched=0; subsequent incremental correct=True
- Nift / full_build / SIGKILL: interrupted=True; correct=True; recovery 262.1 ms; observed files written 970; missing=0; mismatched=0; subsequent incremental correct=True
- Nift / single_page_incremental / SIGTERM: interrupted=True; correct=True; recovery 99.4 ms; observed files written 1; missing=0; mismatched=0; subsequent incremental correct=True
- Nift / single_page_incremental / SIGKILL: interrupted=True; correct=True; recovery 100.3 ms; observed files written 1; missing=0; mismatched=0; subsequent incremental correct=True
- Nift / shared_template_rebuild / SIGTERM: interrupted=True; correct=True; recovery 1021.3 ms; observed files written 4968; missing=0; mismatched=0; subsequent incremental correct=True
- Nift / shared_template_rebuild / SIGKILL: interrupted=True; correct=True; recovery 1176.0 ms; observed files written 4984; missing=0; mismatched=0; subsequent incremental correct=True
- Nift / fully_dirty_incremental / SIGTERM: interrupted=True; correct=True; recovery 998.5 ms; observed files written 4996; missing=0; mismatched=0; subsequent incremental correct=True
- Nift / fully_dirty_incremental / SIGKILL: interrupted=True; correct=True; recovery 1312.3 ms; observed files written 4996; missing=0; mismatched=0; subsequent incremental correct=True
- Hugo / full_build / SIGTERM: interrupted=True; correct=True; recovery 285.1 ms; observed files written 924; missing=0; mismatched=0; subsequent incremental correct=n/a
- Hugo / full_build / SIGKILL: interrupted=True; correct=True; recovery 297.5 ms; observed files written 920; missing=0; mismatched=0; subsequent incremental correct=n/a
- Astro / full_build / SIGTERM: interrupted=True; correct=True; recovery 7181.7 ms; observed files written 999; missing=0; mismatched=0; subsequent incremental correct=n/a
- Astro / full_build / SIGKILL: interrupted=True; correct=True; recovery 7382.5 ms; observed files written 999; missing=0; mismatched=0; subsequent incremental correct=n/a
- VitePress / full_build / SIGTERM: interrupted=True; correct=True; recovery 12268.2 ms; observed files written 1003; missing=0; mismatched=0; subsequent incremental correct=n/a
- VitePress / full_build / SIGKILL: interrupted=True; correct=True; recovery 12275.2 ms; observed files written 1003; missing=0; mismatched=0; subsequent incremental correct=n/a

## Limitations and review

See `docs/METHODOLOGY-IMPROVEMENTS.md` and the published independent review report for boundaries, unsupported-mode handling, cache-state definitions and qualifications. Jarring or unfavourable results are retained.
Canonical raw evidence: `nift-experiments/lab-evidence` commit `3e80f4d6746e30b337e39d320fecf25322df8900` path `benchmarks/website-generator/20261229-v4240-allcore`.
