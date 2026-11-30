# Nift v4.13.0 scripting campaign

Measured released Nift v4.13.0 (Runtime 2.0 default) against Python 3.12.3,
Ruby 3.2.3, Lua 5.4.6, LuaJIT 2.1.1703358377, Node.js 24.22.3, Bash 5.2.21,
Bun 1.4.5 and Deno 2.9.8.

- Host: one fresh g6-standard-4 Linode, us-east, AMD EPYC 7713, 4 vCPU / 8 GiB,
  Ubuntu 24.04.5, kernel 6.8.0-149-generic.
- All measured processes pinned to CPU 0. OS caches uncontrolled.
- Each sample is a fresh runtime process (fresh-process-repeated), 10 measured
  samples + 2 retained warmups per job.
- C supervisor times fork/exec through wait4; RSS is waited-child high-water,
  not simultaneous aggregate process-tree RSS.
- Nift release archive SHA-256 `d93760ba...`; extracted binary SHA-256
  `c1fa47ec...`; measured suite `0b6e6cfe240d7538cce4f28eead4f6f55fa0338e`.

Measured families: all seven sanity families, all five arrays/strings/hash
families, dynamic-programming/fibonacci, graphs-trees-search/bfs,
structured-data/json-transform.

Deliberately omitted: structured-data/json-parse, json-traverse, json-mutate,
json-query (legacy `inject` is deferred by Runtime 2.0); all filesystem families
(native APIs vs external `find`/`wc` helpers are not equivalent); two-pointer;
shell/cold-start. These are coverage gaps, not zeroes, and v4.13 rows are not a
speedup comparison against v4.12 rows with different coverage.

BFS keeps its per-node direction-array allocation. Scalar/cell declarations are
hoisted only to satisfy Runtime 2.0's documented prepared-declaration rule. BFS
and JSON-transform outputs match the same golden oracles as all participants.

LuaJIT's large scan emits alternative numeric formatting but is accepted only
because the exact finite Decimal value equals the golden value.
