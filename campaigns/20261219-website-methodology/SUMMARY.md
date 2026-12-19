# Nift v4.16.0 website-generator methodology campaign — summary

Measured published Nift v4.16.0 binary: `12f96ac56cad7817286b8ae3b64db3cb793ddc37d516391aed3a4dbc4299896b`; suite commit `419e1304f9c3a053ccfc6d39be8e54034c839e56`.

## Calibration
Cgroup calibration pass: **True**. Exact peak and sampled maxima/estimated working-set are published separately; see raw evidence. Instrumentation overhead: `{"coarse_10s": {"wall_ms": 551.763139, "sampled_points": 0, "exact_memory_peak_bytes": 67391488, "max_pss_bytes": null}, "light_20ms": {"wall_ms": 552.2358, "sampled_points": 27, "exact_memory_peak_bytes": 67391488, "max_pss_bytes": null}, "heavy_pss_100ms": {"wall_ms": 555.936736, "sampled_points": 5, "exact_memory_peak_bytes": 67596288, "max_pss_bytes": 67261440}}`.

## Production profiles (full builds; medians)

| Profile | Mode | Tool | Wall ms | Wait4 MiB | Cgroup peak MiB | Diff MiB | Rel. vs wait4 | Working set MiB | Procs | Threads |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| minimal | application-cold | Nift | 136.5 | 8.6 | 13.9 | 5.3 | 61.3% | 12.0 | 1 | 5 |
| minimal | warm-full | Nift | 93.0 | 8.6 | 7.7 | -0.9 | -10.8% | 6.9 | 1 | 5 |
| minimal | application-cold | Hugo | 196.5 | 66.5 | 37.2 | -29.3 | -44.0% | 35.0 | 1 | 7 |
| minimal | warm-full | Hugo | 192.1 | 66.1 | 36.4 | -29.7 | -45.0% | 34.7 | 1 | 7 |
| minimal | application-cold | Astro | 4,679.7 | 579.1 | 526.5 | -52.5 | -9.1% | 524.6 | 1 | 37 |
| minimal | warm-full | Astro | 4,737.3 | 577.2 | 525.5 | -51.7 | -9.0% | 524.0 | 2 | 37 |
| minimal | application-cold | VitePress | 8,234.5 | 699.7 | 731.3 | 31.6 | 4.5% | 722.0 | 2 | 21 |
| minimal | warm-full | VitePress | 8,318.6 | 695.8 | 724.6 | 28.8 | 4.1% | 713.7 | 2 | 20 |
| documentation | application-cold | Nift | 170.5 | 9.2 | 14.2 | 5.0 | 54.0% | 13.1 | 1 | 5 |
| documentation | warm-full | Nift | 137.4 | 9.2 | 8.1 | -1.1 | -11.8% | 7.3 | 1 | 5 |
| documentation | application-cold | Hugo | 310.8 | 96.2 | 66.9 | -29.3 | -30.5% | 65.7 | 1 | 7 |
| documentation | warm-full | Hugo | 307.2 | 96.1 | 66.5 | -29.6 | -30.8% | 65.9 | 1 | 7 |
| documentation | application-cold | Astro | 5,325.0 | 663.3 | 595.8 | -67.5 | -10.2% | 595.4 | 1 | 37 |
| documentation | warm-full | Astro | 5,311.1 | 664.4 | 597.9 | -66.5 | -10.0% | 595.5 | 1 | 37 |
| documentation | application-cold | VitePress | 8,562.0 | 724.3 | 752.1 | 27.8 | 3.8% | 748.9 | 2 | 20 |
| documentation | warm-full | VitePress | 8,558.8 | 738.4 | 774.6 | 36.2 | 4.9% | 759.8 | 2 | 20 |
| content-heavy | application-cold | Nift | 197.9 | 15.0 | 28.6 | 13.6 | 90.9% | 26.0 | 1 | 5 |
| content-heavy | warm-full | Nift | 166.1 | 14.9 | 22.5 | 7.6 | 51.2% | 21.9 | 1 | 5 |
| content-heavy | application-cold | Hugo | 363.3 | 139.2 | 114.3 | -24.9 | -17.9% | 108.8 | 1 | 7 |
| content-heavy | warm-full | Hugo | 372.3 | 140.0 | 114.3 | -25.7 | -18.4% | 113.4 | 1 | 7 |
| content-heavy | application-cold | Astro | 5,406.0 | 707.9 | 658.4 | -49.5 | -7.0% | 656.2 | 1 | 37 |
| content-heavy | warm-full | Astro | 5,367.9 | 711.9 | 661.8 | -50.1 | -7.0% | 658.9 | 1 | 37 |
| content-heavy | application-cold | VitePress | 10,547.5 | 1044.2 | 1118.9 | 74.7 | 7.2% | 1104.6 | 2 | 20 |
| content-heavy | warm-full | VitePress | 10,421.5 | 1038.8 | 1138.2 | 99.4 | 9.6% | 1118.9 | 2 | 20 |
| interactive | application-cold | Nift | 180.5 | 9.0 | 18.9 | 9.9 | 110.2% | 17.2 | 1 | 5 |
| interactive | warm-full | Nift | 151.8 | 9.1 | 12.7 | 3.6 | 39.4% | 12.0 | 1 | 5 |
| interactive | application-cold | Hugo | 204.8 | 71.0 | 41.7 | -29.3 | -41.2% | 36.4 | 1 | 7 |
| interactive | warm-full | Hugo | 206.0 | 68.7 | 39.2 | -29.4 | -42.9% | 35.8 | 1 | 7 |
| interactive | application-cold | Astro | 4,931.2 | 597.9 | 555.8 | -42.1 | -7.0% | 554.0 | 1 | 37 |
| interactive | warm-full | Astro | 4,952.7 | 599.4 | 554.8 | -44.6 | -7.4% | 553.6 | 1 | 37 |
| interactive | application-cold | VitePress | 8,013.8 | 657.6 | 692.4 | 34.8 | 5.3% | 675.9 | 2 | 20 |
| interactive | warm-full | VitePress | 8,010.7 | 658.7 | 689.2 | 30.5 | 4.6% | 676.9 | 2 | 20 |
| heterogeneous | application-cold | Nift | 273.4 | 57.3 | 81.5 | 24.1 | 42.1% | 65.8 | 1 | 5 |
| heterogeneous | warm-full | Nift | 238.9 | 57.3 | 76.1 | 18.8 | 32.7% | 60.1 | 1 | 5 |
| heterogeneous | application-cold | Hugo | 564.9 | 198.2 | 191.0 | -7.3 | -3.7% | 183.6 | 1 | 7 |
| heterogeneous | warm-full | Hugo | 594.8 | 190.1 | 182.0 | -8.1 | -4.3% | 176.4 | 1 | 7 |
| heterogeneous | application-cold | Astro | 6,330.1 | 1102.9 | 1036.1 | -66.9 | -6.1% | 1089.3 | 1 | 37 |
| heterogeneous | warm-full | Astro | 6,317.7 | 1231.9 | 1161.3 | -70.5 | -5.7% | 1157.4 | 1 | 37 |
| heterogeneous | application-cold | VitePress | 15,100.1 | 1470.9 | 1638.2 | 167.3 | 11.4% | 1576.6 | 2 | 21 |
| heterogeneous | warm-full | VitePress | 15,009.5 | 1463.7 | 1627.2 | 163.5 | 11.2% | 1565.9 | 2 | 21 |
| heterogeneous-uniform | application-cold | Nift | 244.4 | 31.6 | 61.7 | 30.1 | 95.3% | 57.3 | 1 | 5 |
| heterogeneous-uniform | warm-full | Nift | 222.4 | 31.7 | 55.6 | 23.9 | 75.2% | 53.5 | 1 | 5 |
| heterogeneous-uniform | application-cold | Hugo | 552.5 | 159.1 | 150.4 | -8.7 | -5.5% | 145.7 | 1 | 7 |
| heterogeneous-uniform | warm-full | Hugo | 552.5 | 160.5 | 151.1 | -9.4 | -5.9% | 149.7 | 1 | 7 |
| heterogeneous-uniform | application-cold | Astro | 6,065.1 | 1284.3 | 1272.8 | -11.5 | -0.9% | 1272.1 | 1 | 37 |
| heterogeneous-uniform | warm-full | Astro | 6,091.1 | 1285.9 | 1274.6 | -11.3 | -0.9% | 1274.5 | 1 | 37 |
| heterogeneous-uniform | application-cold | VitePress | 14,599.4 | 1602.9 | 1785.6 | 182.6 | 11.4% | 1738.2 | 2 | 20 |
| heterogeneous-uniform | warm-full | VitePress | 14,491.3 | 1593.4 | 1808.4 | 215.1 | 13.5% | 1793.2 | 2 | 20 |

## Nift incremental production (median ms)

| Case | Wall ms | Wait4 MiB | Cgroup peak MiB | Relative vs wait4 | Working set MiB |
|---|---:|---:|---:|---:|---:|
| no-op | 23.5 | 6.9 | 2.2 | -67.5% | — |
| one-page | 23.6 | 7.9 | 2.3 | -71.2% | — |
| ten-page | 28.7 | 7.9 | 2.3 | -70.2% | — |
| one-percent | 28.1 | 7.9 | 2.3 | -71.2% | — |
| shared-template | 117.6 | 8.5 | 6.7 | -21.2% | 2.4 |
| fully-dirty | 118.5 | 8.6 | 6.7 | -21.8% | 2.4 |
| add-page | 24.9 | 8.0 | 2.2 | -72.2% | — |
| delete-page | 24.8 | 6.8 | 2.3 | -66.9% | — |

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

- Nift / dev_browser_automation: correct=True; steps 1863.2 ms; complete+publish 1893.7 ms; peak cgroup 14.4 MiB
- Nift / warm_full_production: correct=True; steps 278.3 ms; complete+publish 303.3 ms; peak cgroup 3.0 MiB
- Nift / incremental_production: correct=True; steps 244.3 ms; complete+publish 268.7 ms; peak cgroup 3.0 MiB
- Nift / targeted_production: correct=True; steps 70.5 ms; complete+publish 96.5 ms; peak cgroup 2.8 MiB
- Hugo / dev_browser_automation: correct=True; steps 4829.6 ms; complete+publish 4912.3 ms; peak cgroup 25.5 MiB
- Hugo / warm_full_production: correct=True; steps 807.7 ms; complete+publish 884.4 ms; peak cgroup 16.9 MiB
- Astro / dev_browser_automation: correct=True; steps 1594.9 ms; complete+publish 3153.8 ms; peak cgroup 400.0 MiB
- Astro / warm_full_production: correct=True; steps 15250.9 ms; complete+publish 16756.1 ms; peak cgroup 262.2 MiB
- VitePress / dev_browser_automation: correct=True; steps 272.6 ms; complete+publish 2720.1 ms; peak cgroup 336.1 MiB
- VitePress / warm_full_production: correct=True; steps 24878.3 ms; complete+publish 27283.6 ms; peak cgroup 340.0 MiB

## Interrupted-build recovery

- Nift / full_build / SIGTERM: interrupted=True; correct=True; recovery 210.1 ms; observed files written 980; missing=0; mismatched=0; subsequent incremental correct=True
- Nift / full_build / SIGKILL: interrupted=True; correct=True; recovery 212.2 ms; observed files written 980; missing=0; mismatched=0; subsequent incremental correct=True
- Nift / single_page_incremental / SIGTERM: interrupted=True; correct=True; recovery 84.2 ms; observed files written 1; missing=0; mismatched=0; subsequent incremental correct=True
- Nift / single_page_incremental / SIGKILL: interrupted=True; correct=True; recovery 82.1 ms; observed files written 1; missing=0; mismatched=0; subsequent incremental correct=True
- Nift / shared_template_rebuild / SIGTERM: interrupted=True; correct=True; recovery 1215.3 ms; observed files written 4984; missing=0; mismatched=0; subsequent incremental correct=True
- Nift / shared_template_rebuild / SIGKILL: interrupted=True; correct=True; recovery 960.8 ms; observed files written 4975; missing=0; mismatched=0; subsequent incremental correct=True
- Nift / fully_dirty_incremental / SIGTERM: interrupted=True; correct=True; recovery 992.5 ms; observed files written 4992; missing=0; mismatched=0; subsequent incremental correct=True
- Nift / fully_dirty_incremental / SIGKILL: interrupted=True; correct=True; recovery 1029.1 ms; observed files written 4980; missing=0; mismatched=0; subsequent incremental correct=True
- Hugo / full_build / SIGTERM: interrupted=True; correct=True; recovery 203.4 ms; observed files written 952; missing=0; mismatched=0; subsequent incremental correct=n/a
- Hugo / full_build / SIGKILL: interrupted=True; correct=True; recovery 201.9 ms; observed files written 939; missing=0; mismatched=0; subsequent incremental correct=n/a
- Astro / full_build / SIGTERM: interrupted=True; correct=True; recovery 5062.9 ms; observed files written 998; missing=0; mismatched=0; subsequent incremental correct=n/a
- Astro / full_build / SIGKILL: interrupted=True; correct=True; recovery 4926.3 ms; observed files written 998; missing=0; mismatched=0; subsequent incremental correct=n/a
- VitePress / full_build / SIGTERM: interrupted=True; correct=True; recovery 8088.1 ms; observed files written 1003; missing=0; mismatched=0; subsequent incremental correct=n/a
- VitePress / full_build / SIGKILL: interrupted=True; correct=True; recovery 8159.0 ms; observed files written 1003; missing=0; mismatched=0; subsequent incremental correct=n/a

## Limitations and review

See `docs/METHODOLOGY-IMPROVEMENTS.md` and the published independent review report for boundaries, unsupported-mode handling, cache-state definitions and qualifications. Jarring or unfavourable results are retained.
Canonical raw evidence: `nift-experiments/lab-evidence` commit `c3590658bc7afa924d60c3a188c65645c610367a` path `benchmarks/website-generator/20261219-v4160-methodology`.
