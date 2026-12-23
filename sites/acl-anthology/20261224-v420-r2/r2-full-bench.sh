#!/bin/bash
set -euo pipefail
OUT=/root/bench/r2-full
mkdir -p "$OUT"
echo "START $(date -u +%FT%TZ)" > "$OUT/status"
UP=/root/src/acl-anthology
PY=$UP/.venv/bin/python
for p in faithful agent; do
  cd /root/r2/$p
  rm -rf .nift/acl-cache .nift/acl-state.sqlite* content/* public/*
  git checkout -q -- public content 2>/dev/null || true
  rm -rf .nift/acl-cache .nift/acl-state.sqlite* .nift/tracked.json
  echo "$p prep-full $(date -u +%FT%TZ)" >> "$OUT/status"
  /usr/bin/time -v $PY tools/prepare.py --upstream $UP --full --timings --workers 6 > "$OUT/$p-prep.log" 2> "$OUT/$p-prep.time"
  echo "$p build-fresh $(date -u +%FT%TZ)" >> "$OUT/status"
  /usr/bin/time -v nift build --all > "$OUT/$p-build.log" 2> "$OUT/$p-build.time"
  echo "$p build-warm $(date -u +%FT%TZ)" >> "$OUT/status"
  /usr/bin/time -v nift build --all > "$OUT/$p-warm.log" 2> "$OUT/$p-warm.time"
  echo "$p nift-noop $(date -u +%FT%TZ)" >> "$OUT/status"
  /usr/bin/time -v nift build > "$OUT/$p-noop.log" 2> "$OUT/$p-noop.time"
  echo "$p prep-noop $(date -u +%FT%TZ)" >> "$OUT/status"
  /usr/bin/time -v $PY tools/prepare.py --upstream $UP --timings --workers 6 > "$OUT/$p-prepnoop.log" 2> "$OUT/$p-prepnoop.time"
  echo "$p nift-noop2 $(date -u +%FT%TZ)" >> "$OUT/status"
  /usr/bin/time -v nift build > "$OUT/$p-noop2.log" 2> "$OUT/$p-noop2.time"
done
echo "DONE $(date -u +%FT%TZ)" >> "$OUT/status"
