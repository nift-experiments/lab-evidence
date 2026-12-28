#!/bin/bash
set -euo pipefail
mkdir -p /root/out /opt/campaign/tools/bin /opt/campaign/tools/downloads
exec > >(tee -a /root/out/run.log) 2>&1
finish() { rc=$?; echo "$rc" > /root/out/exit; echo "EXIT $rc"; }
trap finish EXIT
git config --global --add safe.directory '*'

export DEBIAN_FRONTEND=noninteractive
apt-get -o DPkg::Lock::Timeout=180 update -qq
apt-get -o DPkg::Lock::Timeout=180 install -y -qq build-essential git curl xz-utils ca-certificates python3 python3-pip

TOOLS=/opt/campaign/tools
cd "$TOOLS/downloads"
curl -fsSL --retry 3 -o node.tar.xz https://nodejs.org/dist/v24.22.3/node-v24.22.3-linux-x64.tar.xz
curl -fsSL --retry 3 -o node-SHASUMS256.txt https://nodejs.org/dist/v24.22.3/SHASUMS256.txt
grep ' node-v24.22.3-linux-x64.tar.xz$' node-SHASUMS256.txt | sed 's/node-v24.22.3-linux-x64.tar.xz/node.tar.xz/' | sha256sum -c -
tar -xJf node.tar.xz -C "$TOOLS"
export PATH="$TOOLS/bin:$TOOLS/node-v24.22.3-linux-x64/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
ln -sf "$TOOLS/node-v24.22.3-linux-x64/bin/node" /usr/local/bin/node
ln -sf "$TOOLS/node-v24.22.3-linux-x64/bin/npm" /usr/local/bin/npm
ln -sf "$TOOLS/node-v24.22.3-linux-x64/bin/npx" /usr/local/bin/npx
test "$(node --version)" = "v24.22.3"
install -m 0755 /root/in/nift "$TOOLS/bin/nift"
test "$(nift --version)" = "Nift v4.24.0"
test "$(sha256sum "$TOOLS/bin/nift" | cut -d' ' -f1)" = "43f8c7767b05923360f1ea9abf7c6754eb75179188ad608fa379af79aa637b92"
install -m 0755 /root/in/nift-4.23.0 "$TOOLS/bin/nift-4.23.0"
install -m 0755 /root/in/nift-4.22.0 "$TOOLS/bin/nift-4.22.0"
test "$("$TOOLS/bin/nift-4.23.0" --version)" = "Nift v4.23.0"
test "$("$TOOLS/bin/nift-4.22.0" --version)" = "Nift v4.22.0"
test "$(sha256sum "$TOOLS/bin/nift-4.23.0" | cut -d' ' -f1)" = "0cc22a835dc22474f8b38bbfccf24e72a770856741715495fc9756d45088d2a9"
test "$(sha256sum "$TOOLS/bin/nift-4.22.0" | cut -d' ' -f1)" = "3e890ff16455873af590fdd774615d02642ab04fb7233887c93ab103f69d8f47"

rm -rf /opt/campaign/website
mkdir -p /opt/campaign/website
tar -C /opt/campaign/website -xzf /root/in/website-generator.tgz
cd /opt/campaign/website
test "$(git rev-parse HEAD)" = "419e1304f9c3a053ccfc6d39be8e54034c839e56"
test -z "$(git status --porcelain)"
install -m 0755 /root/in/allcore424.py /opt/campaign/allcore424.py

NIFT_BINARY="$TOOLS/bin/nift" NIFT_VERSION=4.24.0 ./scripts/setup-tools.sh > /root/out/setup-tools.log 2>&1
test "$(.benchmark-tools/nift --version)" = "Nift v4.24.0"
test "$(node -p "require('./node_modules/astro/package.json').version")" = "7.4.13"
test "$(node -p "require('./node_modules/vitepress/package.json').version")" = "1.6.4"

{
  uname -a
  cat /etc/os-release
  lscpu
  free -h
  g++ --version
  python3 --version
  node --version
  npm --version
  .benchmark-tools/hugo version | head -1
  node -p "'astro ' + require('./node_modules/astro/package.json').version"
  node -p "'vitepress ' + require('./node_modules/vitepress/package.json').version"
  .benchmark-tools/nift --version
  sha256sum .benchmark-tools/nift .benchmark-tools/hugo "$(command -v node)" "$(command -v npm)"
  sha256sum "$TOOLS/downloads/"*
  dpkg-query -W -f='${Package}\t${Version}\n'
} > /root/out/machine-tools.txt

python3 scripts/test_measurement.py > /root/out/test-measurement.log 2>&1
export WEBSITE_SUITE=/opt/campaign/website
export NIFT_BINARY="$TOOLS/bin/nift"
taskset -c 0-3 python3 /opt/campaign/allcore424.py campaign --nift "$TOOLS/bin/nift" --hugo "$PWD/.benchmark-tools/hugo" --node-project "$PWD" --pages 100 --samples 5 --warmups 1 --timeout 1200 --output /root/out/website-100.json > /root/out/website-100.log 2>&1
taskset -c 0-3 python3 /opt/campaign/allcore424.py campaign --nift "$TOOLS/bin/nift" --hugo "$PWD/.benchmark-tools/hugo" --node-project "$PWD" --pages 1000 --samples 5 --warmups 1 --timeout 1200 --output /root/out/website-1000.json > /root/out/website-1000.log 2>&1
taskset -c 0-3 python3 /opt/campaign/allcore424.py campaign --nift "$TOOLS/bin/nift" --hugo "$PWD/.benchmark-tools/hugo" --node-project "$PWD" --pages 10000 --samples 5 --warmups 1 --timeout 2400 --output /root/out/website-10000.json > /root/out/website-10000.log 2>&1
taskset -c 0-3 python3 /opt/campaign/allcore424.py targeted_campaign --nift "$TOOLS/bin/nift" --expected-nift-version 4.24.0 --expected-nift-sha256 43f8c7767b05923360f1ea9abf7c6754eb75179188ad608fa379af79aa637b92 --same-host-serial --samples 5 --warmups 1 --output /root/out/targeted-builds.json > /root/out/targeted.log 2>&1
taskset -c 0-3 python3 /root/in/targeted_compare_website.py --samples 5 --warmups 1 --output /root/out/targeted-compare.json > /root/out/targeted-compare.log 2>&1

python3 scripts/summarize.py --input /root/out/website-100.json --output /root/out/website-100-summary.json
python3 scripts/summarize.py --input /root/out/website-1000.json --output /root/out/website-1000-summary.json
python3 scripts/summarize.py --input /root/out/website-10000.json --output /root/out/website-10000-summary.json
python3 scripts/summarize.py --input /root/out/targeted-builds.json --output /root/out/targeted-builds-summary.json || true

# Methodology expansion: cgroup calibration, production profiles, development, agentic and recovery.
python3 scripts/calibration.py --output /root/out/calibration.json > /root/out/calibration.log 2>&1
python3 scripts/production_profiles.py --nift "$TOOLS/bin/nift" --hugo "$PWD/.benchmark-tools/hugo" --node-project "$PWD" --profiles minimal,documentation,content-heavy,interactive,heterogeneous,heterogeneous-uniform --pages 1000 --samples 5 --warmups 1 --incremental --cache-probe --output /root/out/production.json > /root/out/production.log 2>&1
python3 -m pip install --break-system-packages playwright==1.66.1 > /root/out/pip-playwright.log 2>&1
python3 -m playwright install --with-deps chromium > /root/out/playwright-install.log 2>&1
python3 scripts/dev_benchmark.py --nift "$TOOLS/bin/nift" --hugo "$PWD/.benchmark-tools/hugo" --node-project "$PWD" --pages 100 --session-edits 100 --output /root/out/development.json > /root/out/development.log 2>&1
python3 scripts/agentic_benchmark.py --nift "$TOOLS/bin/nift" --hugo "$PWD/.benchmark-tools/hugo" --node-project "$PWD" --pages 100 --steps 10 --output /root/out/agentic.json > /root/out/agentic.log 2>&1
python3 scripts/recovery_benchmark.py --nift "$TOOLS/bin/nift" --hugo "$PWD/.benchmark-tools/hugo" --node-project "$PWD" --full-pages 1000 --incremental-pages 5000 --output /root/out/recovery.json > /root/out/recovery.log 2>&1


# Supplemental shared-data incremental benchmark (Nift, documentation profile, 1k/10k pages).
python3 /root/in/shared_data_bench.py --nift "$TOOLS/bin/nift" --node-project "$PWD" --pages 1000,10000 --samples 3 --warmups 1 --output /root/out/shared-data-incremental.json > /root/out/shared-data.log 2>&1

echo "WEBSITE_COMPLETE"
