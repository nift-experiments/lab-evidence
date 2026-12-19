# Post-run derived-field corrections (no raw observations changed)

After the full rerun, independent review identified derived accounting/metadata
corrections; timing, correctness, sample order, exit codes and all raw sample
arrays are unchanged:

1. **Estimated working set formula.** The sampled formula was corrected to subtract
   only nominal clean, unmapped, non-shmem file pages:
   `sampled memory.current - max(0, sampled file - shmem - file_mapped - file_dirty - file_writeback)`.
   Previously all `file` pages (including shmem/mapped pages) were subtracted,
   wrongly collapsing the shared-mapping calibration working set. Production and
   development derived working-set fields were recomputed from their retained raw
   sample arrays. Calibration and agentic suites were rerun with the corrected
   harness. The worker-probe selected rows were retained; its minimal Nift fixture
   has no shmem/mapped contribution to this formula.
2. **Astro shared cache accounting.** `node_modules/.astro` is a shared dependency
   cache under shared `node_modules` and is now excluded from Astro per-build
   declared cache/build-directory totals in derived output metrics; the raw
   filesystem inventory remains available through the fixture/measurement rules.
3. **Methodology metadata strings.** Raw `production.json` documented 100 ms
   sampling and CPU affinity binding, and raw `development.json` documented a
   200 ms Nift auto-probe; the harness actually used 20 ms sampling for main
   production profiles, applied no explicit taskset/affinity binding, and skips
   the Nift auto-probe (explicit reload loop). Metadata strings were corrected to
   match the code and observed sample timestamps; no observations changed.
4. **Calibration/agentic reruns.** Calibration and agentic full outputs/logs were
   regenerated with the final harnesses after these fixes; calibration now asserts
   both nonzero PSS observation and retained shared-mapping working set.
