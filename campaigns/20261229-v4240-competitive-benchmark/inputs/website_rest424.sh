#!/bin/bash
set -euo pipefail
mkdir -p /root/out
exec > >(tee -a /root/out/run.log) 2>&1
finish() { rc=$?; echo "$rc" > /root/out/exit; echo "EXIT $rc"; }
trap finish EXIT
export DEBIAN_FRONTEND=noninteractive
export WEBSITE_SUITE=/opt/campaign/website
export NIFT_BINARY=/opt/campaign/tools/bin/nift
TOOLS=/opt/campaign/tools
export PATH="$TOOLS/bin:$TOOLS/node-v24.22.3-linux-x64/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
apt-get -o DPkg::Lock::Timeout=180 update -qq
apt-get -o DPkg::Lock::Timeout=180 install -y -qq python3-pip
cd /opt/campaign/website
python3 -m pip install --break-system-packages playwright==1.66.1 > /root/out/pip-playwright.log 2>&1
python3 -m playwright install --with-deps chromium > /root/out/playwright-install.log 2>&1
python3 scripts/dev_benchmark.py --nift "$TOOLS/bin/nift" --hugo "$PWD/.benchmark-tools/hugo" --node-project "$PWD" --pages 100 --session-edits 100 --output /root/out/development.json > /root/out/development.log 2>&1
python3 scripts/agentic_benchmark.py --nift "$TOOLS/bin/nift" --hugo "$PWD/.benchmark-tools/hugo" --node-project "$PWD" --pages 100 --steps 10 --output /root/out/agentic.json > /root/out/agentic.log 2>&1
python3 scripts/recovery_benchmark.py --nift "$TOOLS/bin/nift" --hugo "$PWD/.benchmark-tools/hugo" --node-project "$PWD" --full-pages 1000 --incremental-pages 5000 --output /root/out/recovery.json > /root/out/recovery.log 2>&1
python3 /root/in/shared_data_bench.py --nift "$TOOLS/bin/nift" --node-project "$PWD" --pages 1000,10000 --samples 3 --warmups 1 --output /root/out/shared-data-incremental.json > /root/out/shared-data.log 2>&1
echo "WEBSITE_REST_COMPLETE"
echo "WEBSITE_COMPLETE"
