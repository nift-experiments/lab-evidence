# ACL Anthology — round three evidence (Nift v4.20.0)

Campaign date: 2026-12-24 UTC. Host: Linode `g6-standard-6` instance 114625411 (6 shared vCPU, 16 GiB RAM, 320 GB SSD, Sydney). Nift v4.20.0 unmodified. Upstream `acl-org/acl-anthology` @ `52af33d12cd14ff3fb543df3fd6ff2b00953ffce`.

Repos: faithful https://github.com/nift-experiments/acl-anthology @ `cda4e78`; agent https://github.com/nift-experiments/acl-anthology-agent @ `ab05d7b`.

## Headline results
- Final clean full run: faithful prep 180.05 s / 1.265 GiB, Nift fresh 35.47 s / 349 MiB, warm 28.19 s, no-op median 0.97 s; agent prep 173.21 s / 1.264 GiB, Nift fresh 35.66 s / 350 MiB, warm 27.76 s, no-op median 0.98 s. Complete publication: 215.52 s / 208.88 s (3m36s / 3m29s).
- All authoritative incremental scenarios verified true (12 scenario rows + deferred workflow); core edits 4.3–5.8 s, add/remove 7.8–8.9 s, deferred edit 3.8–4.0 s.
- Final route verification: 300,278 expected routes; 0 missing routes, 0 missing author IDs, 3,773 aliases for both migrations.
- Scaling subsets 10k–200k show near-linear full build time/memory; Nift `modified` is 10–20× faster than hybrid/hash; hybrid/hash caught same-second edits while modified did not.
- Full preparation RSS 1.26 GiB remains above the <1 GiB target; generation RSS ~350 MiB meets it.

## Contents
- `baseline/` — pre-change host baseline logs/times.
- `final/` — final full prepare/Nift logs, GNU time files, JSON, route verification.
- `scenarios/` — incremental scenario JSON/log and scaling JSON.
- `modes/` — Nift mode/cache/relocation JSON and log.
See `CAMPAIGN.md` in both migration repos and https://lab.nift.dev/sites/acl-anthology/ for narrative and limitations.
