# Static catalogue feasibility

Nift 4.13.0 built all 62,636 problem routes listed in the upstream card
index. Each route has its own HTML file at `p/<id>/index.html`. The
preparer reads both data shards. The detail store also contains 153
unformalized problems that upstream intentionally removes from the card
index. This workload targets the listed catalogue.

After running the pinned upstream statement and catalogue generation:

```sh
python3 tools/prepare-static-catalogue.py /path/to/upstream/data/gen /path/to/new/disposable-project
(cd /path/to/new/disposable-project && nift build --all)
python3 tools/verify-static-catalogue.py /path/to/new/disposable-project
```

The verifier checks the exact route inventory and literal preservation of each
prepared page body. The prep stage escapes Nift metacharacters in data as
HTML entities. During development the verifier detected raw backslash escaping
on 333 routes. Escaping backslashes at the data boundary corrected all 333.

| Local diagnostic stage | Wall time | Peak RSS (KiB) |
| --- | ---: | ---: |
| Generate inputs from existing catalogue artifacts | 5.12 s | 341,948 |
| Nift full HTML generation | 4.79 s | 196,492 |

See [raw timing records](evidence/). These stages start from the already
generated catalogue and perform a different workload from the upstream
Vinext production build. These are developer diagnostics.

The feasibility project renders available statements and Lean text literally.
It does not establish parity for KaTeX rendering, visual presentation,
search, aliases, live data, or contribution flows. The generated HTML and
upstream source data stay in the disposable local working area. See the
upstream NOTICE for per-source terms before publishing generated content.
