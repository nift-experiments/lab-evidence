# Task runners: Nift v4.13.0 vs Turbo/Nx

Rerun of the established task-runner suite with released Nift v4.13.0.

- One fresh g6-standard-4 Linode, us-east, AMD EPYC 7642, 4 vCPU / 8 GiB,
  Ubuntu 24.04.5, kernel 6.8.0-149.
- Nift v4.13.0 release binary `c1fa47ec...`; Turbo 2.11.7; Nx 23.3.0;
  Node 22.22.1. CPU affinity 0-3.
- Established 31-cell / 93-runner-cell / 1,527-observation plan, including
  20/100/1,000 tasks, worker limits 1/2/4, targeting, cache-disabled and
  failure/recovery semantics.
- No remote cache; Nx daemon and cloud disabled. Raw samples, traces,
  metrics, stdout/stderr and probe evidence are retained.
- Independent `scripts/audit.py` reconstructed every task input/output/trace
  and accepted the complete matrix.
