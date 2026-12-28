#!/bin/bash
set -euo pipefail
mkdir -p /root/out /root/bench /root/work-inc /data/scale /root/in/bin
exec > >(tee -a /root/out/run.log) 2>&1
finish() { rc=$?; echo "$rc" > /root/out/exit; echo "EXIT $rc"; }
trap finish EXIT
cd /root/bench
python3 /root/bench/gen_simple_scale.py --profile nhm --scale 100000 --root /data/scale/nhm-100000 --workers 6 --threads 6 --mode modified > /root/out/gen-100k.log 2>&1
python3 /root/bench/gen_simple_scale.py --profile nhm --scale 1000000 --root /data/scale/nhm-1000000 --workers 6 --threads 6 --mode modified > /root/out/gen-1m.log 2>&1
echo "GEN_COMPLETE"
python3 incremental_bench424.py --base /root/work-inc --pages 10000
cp /root/work-inc/incremental_results.json /root/out/incremental_results.json
rm -rf /root/work-inc
echo "INCREMENTAL_MAIN_COMPLETE"
python3 incremental_baseline424.py --version 4.23.0 --bin /root/in/bin/nift-4.23.0 --out /root/out/incremental_v423_results.json
rm -rf /root/work-inc-4.23.0
echo "INCREMENTAL_423_COMPLETE"
python3 incremental_baseline424.py --version 4.22.0 --bin /root/in/bin/nift-4.22.0 --out /root/out/incremental_v422_results.json
rm -rf /root/work-inc-4.22.0
echo "INCREMENTAL_COMPLETE"
python3 cancel_bench424.py --sizes 100000,1000000 --points 0.1,0.5,0.9
echo "CANCEL_COMPLETE"
echo "SPECIAL_COMPLETE"
