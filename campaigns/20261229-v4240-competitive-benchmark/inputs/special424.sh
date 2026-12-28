#!/bin/bash
set -euo pipefail
mkdir -p /root/out /root/bench /root/work-vm /root/work-inc /data/scale /root/in/bin
exec > >(tee -a /root/out/run.log) 2>&1
finish() { rc=$?; echo "$rc" > /root/out/exit; echo "EXIT $rc"; }
trap finish EXIT
export DEBIAN_FRONTEND=noninteractive
apt-get -o DPkg::Lock::Timeout=180 update -qq
apt-get -o DPkg::Lock::Timeout=180 install -y -qq build-essential git curl xz-utils ca-certificates python3
install -m 0755 /root/in/nift /root/in/bin/nift
install -m 0755 /root/in/nift-4.23.0 /root/in/bin/nift-4.23.0
install -m 0755 /root/in/nift-4.22.0 /root/in/bin/nift-4.22.0
test "$(/root/in/bin/nift --version)" = "Nift v4.24.0"
test "$(/root/in/bin/nift-4.23.0 --version)" = "Nift v4.23.0"
test "$(/root/in/bin/nift-4.22.0 --version)" = "Nift v4.22.0"
test "$(sha256sum /root/in/bin/nift | cut -d' ' -f1)" = "43f8c7767b05923360f1ea9abf7c6754eb75179188ad608fa379af79aa637b92"
test "$(sha256sum /root/in/bin/nift-4.23.0 | cut -d' ' -f1)" = "0cc22a835dc22474f8b38bbfccf24e72a770856741715495fc9756d45088d2a9"
test "$(sha256sum /root/in/bin/nift-4.22.0 | cut -d' ' -f1)" = "3e890ff16455873af590fdd774615d02642ab04fb7233887c93ab103f69d8f47"
cp /root/in/*.py /root/in/measure_cgroup.c /root/bench/
tar -C /root/work-vm -xzf /root/in/vmtpl.tgz
{
  uname -a; cat /etc/os-release; lscpu; free -h; df -h / /data; df -i /; g++ --version; python3 --version
  /root/in/bin/nift --version; /root/in/bin/nift-4.23.0 --version; /root/in/bin/nift-4.22.0 --version
  sha256sum /root/in/bin/nift /root/in/bin/nift-4.23.0 /root/in/bin/nift-4.22.0
  dpkg-query -W -f='${Package}\t${Version}\n'
} > /root/out/machine-tools.txt
cd /root/bench
export NIFT_BIN=/root/in/bin/nift
python3 vm_bench424.py --base /root/work-vm --museum-pages 50000
cp /root/work-vm/vm_bench_results.json /root/out/vm_bench_results.json
rm -rf /root/work-vm
echo "VM_COMPLETE"

python3 incremental_bench424.py --base /root/work-inc --pages 10000
cp /root/work-inc/incremental_results.json /root/out/incremental_results.json
rm -rf /root/work-inc
python3 incremental_baseline424.py --version 4.23.0 --bin /root/in/bin/nift-4.23.0 --out /root/out/incremental_v423_results.json
rm -rf /root/work-inc-4.23.0
python3 incremental_baseline424.py --version 4.22.0 --bin /root/in/bin/nift-4.22.0 --out /root/out/incremental_v422_results.json
rm -rf /root/work-inc-4.22.0
echo "INCREMENTAL_COMPLETE"

python3 /root/bench/gen_simple_scale.py --profile nhm --scale 100000 --root /data/scale/nhm-100000 --workers 6 --threads 6 --mode modified > /root/out/gen-100k.log 2>&1
python3 /root/bench/gen_simple_scale.py --profile nhm --scale 1000000 --root /data/scale/nhm-1000000 --workers 6 --threads 6 --mode modified > /root/out/gen-1m.log 2>&1
python3 cancel_bench424.py --sizes 100000,1000000 --points 0.1,0.5,0.9
cp /root/out/cancel_results.json /root/out/cancel_results.json.bak 2>/dev/null || true
echo "CANCEL_COMPLETE"
echo "SPECIAL_COMPLETE"
