# ACL Anthology round-two campaign evidence (Nift v4.20.0)

Campaign: 2026-12-23/24 UTC. Upstream pinned `acl-org/acl-anthology@52af33d12cd14ff3fb543df3fd6ff2b00953ffce`.
Host: Linode 114603347 `g6-standard-6`, Sydney ap-southeast, 6 shared vCPU (AMD EPYC 7713), 16 GiB RAM, 320 GB SSD, Ubuntu 24.04.5, Nift v4.20.0 (SHA-256 5ad21fd3...0d31). All measurements same instance sequentially.

## Contents

- `campaign-results.json` — structured metrics and teardown.
- `teardown.json` — instance deletion receipt and estimated cost (US$0.447; instance deleted HTTP 404; remaining API instance belonged to another campaign).
- `raw/` — GNU time/log/status files for full authoritative pipeline, Nift fresh/warm/no-op, incremental scenarios, route verification, unconstrained Hugo OOM, swap-backed Hugo baseline with 5 s memory/swap/CPU monitor, old same-host pre-round-two baseline, system info and linode state.
- `r2-full-bench.sh`, `r2-inc-scenarios.py`, `r2-cleanup.py`, `r2-route-verify.py`, `hugo-baseline-swap.sh`, `r2-post.sh` — campaign scripts.

## Highlights

- Full authoritative prep: faithful 27.17 s / 2.29 GiB RSS; agent 38.47 s / 2.30 GiB.
- Nift fresh full: faithful 7.97 s (RSS 1.51 GiB), agent 5.81 s (RSS 1.51 GiB); warm 43.48/50.02 s.
- Genuine no-op: prep 0.55/0.60 s; Nift 2.63/2.55 s; complete 3.18/3.15 s.
- Incremental single-paper prep peak RSS ~608 MiB.
- Hugo on 16 GiB unconstrained OOM-killed (~15.8 GiB anon RSS, ~415 s). With 24 GiB swap: complete 3,069 s (51m09s); Hugo 2,746.81 s / 12.73 GiB peak RSS / 12.57 GiB peak swap; output 12.53 GB / 311,111 files.
- Verification: 300,278 expected HTML routes, 0 missing, 0 extra, 0 missing author IDs, 3,773 aliases, sample page checks and citation bundles present, all incremental scenarios verified after final code.
- Remaining limitations: full prep RSS ~2.4 GiB; Nift generation RSS ~1.5 GiB; complete single-paper edit 11.6–14.7 s above 5 s target due consolidated citation bundle rewrite and Nift tracked-page scan; simplified interactive widgets; no scaling/hash/hybrid full-corpus rerun.
