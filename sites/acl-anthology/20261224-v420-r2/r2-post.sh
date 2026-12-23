#!/bin/bash
set -euo pipefail
OUT=/root/bench/r2-full
echo "POST START $(date -u +%FT%TZ)" > "$OUT/post-status"
python3 /root/r2-inc-scenarios.py > "$OUT/inc-scenarios-rerun.log" 2>&1
echo "INC DONE $(date -u +%FT%TZ)" >> "$OUT/post-status"
python3 /root/r2-route-verify.py > "$OUT/route-verify.log" 2>&1
echo "ROUTE DONE $(date -u +%FT%TZ)" >> "$OUT/post-status"
