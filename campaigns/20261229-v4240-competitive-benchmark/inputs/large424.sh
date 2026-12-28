#!/bin/bash
set -euo pipefail
mkdir -p /root/out /root/bench /root/v424big /data/tracking /data/scale
exec > >(tee -a /root/out/run.log) 2>&1
finish() { rc=$?; echo "$rc" > /root/out/exit; echo "EXIT $rc"; }
trap finish EXIT
export DEBIAN_FRONTEND=noninteractive
apt-get -o DPkg::Lock::Timeout=180 update -qq
apt-get -o DPkg::Lock::Timeout=180 install -y -qq build-essential e2fsprogs git curl xz-utils ca-certificates python3
install -m 0755 /root/in/nift /root/v424big/nift-v424
install -m 0755 /root/in/nift-4.23.0 /root/v424big/nift-v423
install -m 0755 /root/in/nift-4.22.0 /root/v424big/nift-v422
test "$(/root/v424big/nift-v424 --version)" = "Nift v4.24.0"
test "$(/root/v424big/nift-v423 --version)" = "Nift v4.23.0"
test "$(/root/v424big/nift-v422 --version)" = "Nift v4.22.0"
test "$(sha256sum /root/v424big/nift-v424 | cut -d' ' -f1)" = "43f8c7767b05923360f1ea9abf7c6754eb75179188ad608fa379af79aa637b92"
test "$(sha256sum /root/v424big/nift-v423 | cut -d' ' -f1)" = "0cc22a835dc22474f8b38bbfccf24e72a770856741715495fc9756d45088d2a9"
test "$(sha256sum /root/v424big/nift-v422 | cut -d' ' -f1)" = "3e890ff16455873af590fdd774615d02642ab04fb7233887c93ab103f69d8f47"
cp /root/in/*.py /root/in/measure_cgroup.c /root/bench/
# Mount the dedicated 1 TiB experimental volume.
VOL=$(readlink -f /dev/disk/by-id/scsi-0Linode_Volume_nift-bench-424-large-vol)
if ! mountpoint -q /data; then
  if ! blkid "$VOL" | grep -q 'TYPE="ext4"'; then
    mkfs.ext4 -F -i 8192 -E lazy_itable_init=1,lazy_journal_init=1 "$VOL" > /root/mkfs.log 2>&1
  fi
  mount -o noatime "$VOL" /data
fi
df -h / /data; df -i / /data
{
  uname -a; cat /etc/os-release; lscpu; free -h; swapon --show; df -h / /data; df -i / /data; mount | grep -E ' / | /data '; g++ --version; python3 --version
  /root/v424big/nift-v422 --version; /root/v424big/nift-v423 --version; /root/v424big/nift-v424 --version
  sha256sum /root/v424big/nift-v422 /root/v424big/nift-v423 /root/v424big/nift-v424
  dpkg-query -W -f='${Package}\t${Version}\n'
} > /root/out/machine-tools.txt
cd /root/bench
python3 tracking424.py --base /data/tracking --scales 100000,500000,1000000,5000000,10000000
cp /data/tracking/work/tracking_results.json /root/out/tracking_results.json
echo "TRACKING_COMPLETE"
python3 scaling424.py --profiles nhm,smithsonian --sizes 100000,500000,1000000 --full-v422-max 100000 --full-v423-max 1000000 --batch-max 1000000 --cold-max 1000000 --shared-max 500000
cp /root/out/scaling_results.json /root/out/scaling_core.json
echo "SCALING_CORE_COMPLETE"
python3 scaling424.py --profiles nhm --sizes 5000000,10000000 --full-v422-max 0 --full-v423-max 5000000 --batch-max 0 --cold-max 0 --shared-max 0
cp /root/out/scaling_results.json /root/out/scaling_final.json
echo "SCALING_COMPLETE"
echo "LARGE_COMPLETE"
