#!/bin/bash
set -euo pipefail
mkdir -p /root/out /root/bench /opt/campaign /opt/campaign/tools/bin /opt/refresh-tools /opt/results /opt/node22
exec > >(tee -a /root/out/run.log) 2>&1
finish() { rc=$?; echo "$rc" > /root/out/exit; echo "EXIT $rc"; }
trap finish EXIT
git config --global --add safe.directory '*'
export DEBIAN_FRONTEND=noninteractive
apt-get -o DPkg::Lock::Timeout=180 update -qq
apt-get -o DPkg::Lock::Timeout=180 install -y -qq build-essential git curl xz-utils unzip ca-certificates python3 python3-venv autoconf automake libtool pkg-config ruby lua5.4 luajit bash

# Tools for build systems
export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
mkdir -p /opt/refresh-tools/src
cd /opt/refresh-tools/src
curl -fsSL --retry 3 -o make-4.4.1.tar.gz https://ftp.gnu.org/gnu/make/make-4.4.1.tar.gz
printf 'dd16fb1d67bfab79a72f5e8390735c49e3e8e70b4945a15ab1f81ddb78658fb3  make-4.4.1.tar.gz\n' | sha256sum -c -
tar -xzf make-4.4.1.tar.gz
(cd make-4.4.1 && ./configure --prefix=/opt/refresh-tools >/root/out/make-configure.log 2>&1 && make -j4 >/root/out/make-build.log 2>&1 && make install >/root/out/make-install.log 2>&1)
curl -fsSL --retry 3 -o ninja-1.13.2.zip https://github.com/ninja-build/ninja/releases/download/v1.13.2/ninja-linux.zip
printf '5749cbc4e668273514150a80e387a957f933c6ed3f5f11e03fb30955e2bbead6  ninja-1.13.2.zip\n' | sha256sum -c -
unzip -qo ninja-1.13.2.zip -d /opt/refresh-tools/bin
chmod +x /opt/refresh-tools/bin/ninja
export PATH=/opt/refresh-tools/bin:$PATH
make_version="$(make --version)"; test "${make_version%%$'\n'*}" = "GNU Make 4.4.1"
test "$(ninja --version)" = "1.13.2"

# Node 22 for template-engines
cd /opt/node22
curl -fsSL --retry 3 -o node.tar.xz https://nodejs.org/dist/v22.22.1/node-v22.22.1-linux-x64.tar.xz
curl -fsSL --retry 3 -o SHASUMS256.txt https://nodejs.org/dist/v22.22.1/SHASUMS256.txt
grep ' node-v22.22.1-linux-x64.tar.xz$' SHASUMS256.txt | sed 's/node-v22.22.1-linux-x64.tar.xz/node.tar.xz/' | sha256sum -c -
tar -xJf node.tar.xz --strip-components=1 -C /opt/node22
test "$(/opt/node22/bin/node --version)" = "v22.22.1"

# Node 24.22.3 + Bun + Deno for scripting
TOOLS=/opt/campaign/tools; DOWN=$TOOLS/downloads; mkdir -p "$DOWN"; cd "$DOWN"
curl -fsSL --retry 3 -o node.tar.xz https://nodejs.org/dist/v24.22.3/node-v24.22.3-linux-x64.tar.xz
curl -fsSL --retry 3 -o node-SHASUMS256.txt https://nodejs.org/dist/v24.22.3/SHASUMS256.txt
grep ' node-v24.22.3-linux-x64.tar.xz$' node-SHASUMS256.txt | sed 's/node-v24.22.3-linux-x64.tar.xz/node.tar.xz/' | sha256sum -c -
tar -xJf node.tar.xz -C "$TOOLS"
ln -sf "$TOOLS/node-v24.22.3-linux-x64/bin/node" "$TOOLS/bin/node"
ln -sf "$TOOLS/node-v24.22.3-linux-x64/bin/npm" "$TOOLS/bin/npm"
curl -fsSL --retry 3 -o bun.zip https://github.com/oven-sh/bun/releases/download/bun-v1.4.5/bun-linux-x64.zip
unzip -qo bun.zip -d "$TOOLS"
ln -sf "$TOOLS/bun-linux-x64/bun" "$TOOLS/bin/bun"
curl -fsSL --retry 3 -o deno.zip https://github.com/denoland/deno/releases/download/v2.9.8/deno-x86_64-unknown-linux-gnu.zip
mkdir -p "$TOOLS/deno-bin"; unzip -qo deno.zip -d "$TOOLS/deno-bin"
ln -sf "$TOOLS/deno-bin/deno" "$TOOLS/bin/deno"

install -m 0755 /root/in/nift /opt/campaign/tools/bin/nift
test "$(/opt/campaign/tools/bin/nift --version)" = "Nift v4.24.0"
test "$(sha256sum /opt/campaign/tools/bin/nift | cut -d' ' -f1)" = "43f8c7767b05923360f1ea9abf7c6754eb75179188ad608fa379af79aa637b92"

{
  uname -a; cat /etc/os-release; lscpu; free -h; g++ --version; ld --version; ar --version; python3 --version; make --version; ninja --version
  /opt/node22/bin/node --version; /opt/campaign/tools/bin/node --version; /opt/campaign/tools/bin/bun --version; /opt/campaign/tools/bin/deno --version | head -1
  ruby --version; lua5.4 -v; luajit -v; bash --version | head -1
  /opt/campaign/tools/bin/nift --version
  sha256sum /opt/campaign/tools/bin/nift /opt/refresh-tools/bin/make /opt/refresh-tools/bin/ninja "$(command -v g++)"
  dpkg-query -W -f='${Package}\t${Version}\n'
} > /root/out/machine-tools.txt

# ---------------- Scripting (regression refresh) ----------------
export PATH="$TOOLS/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
test "$(node --version)" = "v24.22.3"
test "$(bun --version)" = "1.4.5"
test "$(deno --version | head -1)" = "deno 2.9.8 (stable, release, x86_64-unknown-linux-gnu)"
mkdir -p /opt/campaign/scripting-benchmark
tar -C /opt/campaign/scripting-benchmark -xzf /root/in/scripting.tgz
cd /opt/campaign/scripting-benchmark
test "$(git rev-parse HEAD)" = "0b6e6cfe240d7538cce4f28eead4f6f55fa0338e"
test -z "$(git status --porcelain)"
python3 scripts/test_measurement.py > /root/out/scripting-test.log 2>&1
FAMS="sanity/noop,sanity/output,sanity/arithmetic,sanity/loops,sanity/function-calls,sanity/strings,sanity/allocation,arrays-strings-hash/scan,arrays-strings-hash/frequency-count,arrays-strings-hash/sliding-window,arrays-strings-hash/sort-index,arrays-strings-hash/map-set,dynamic-programming/fibonacci,graphs-trees-search/bfs,structured-data/json-transform"
taskset -c 0 python3 scripts/campaign.py --nift "$TOOLS/bin/nift" --families "$FAMS" --samples 10 --warmups 2 --timeout 180 --output /root/out/scripting.json > /root/out/scripting-campaign.log 2>&1
python3 scripts/summarize.py --input /root/out/scripting.json --output /root/out/scripting-summary.json
python3 - <<'PY' > /root/out/runtime2-verification.json
import json, os, subprocess, tempfile, hashlib, sys
from decimal import Decimal, InvalidOperation
from pathlib import Path
root = Path('/opt/campaign/scripting-benchmark')
manifest = json.loads((root/'benchmarks/manifest.json').read_text())
families = ['sanity/noop','sanity/output','sanity/arithmetic','sanity/loops','sanity/function-calls','sanity/strings','sanity/allocation','arrays-strings-hash/scan','arrays-strings-hash/frequency-count','arrays-strings-hash/sliding-window','arrays-strings-hash/sort-index','arrays-strings-hash/map-set','dynamic-programming/fibonacci','graphs-trees-search/bfs','structured-data/json-transform']
rows=[]
def eq(a,b):
    if a.strip()==b.strip(): return True
    try:
        x,y=Decimal(a.strip().decode()),Decimal(b.strip().decode())
        return x.is_finite() and y.is_finite() and x==y
    except (InvalidOperation,UnicodeDecodeError): return False
for fam in families:
    cat, bench = fam.split('/')
    for size in manifest['sizes']:
        src = root/'benchmarks/sources'/cat/bench/(size+'.f')
        gold = root/'benchmarks/golden'/f'{cat}__{bench}__{size}.txt'
        if not src.exists() or not gold.exists(): raise SystemExit(f'missing scripting source/golden {fam}/{size}')
        stats = Path(tempfile.mktemp(prefix='nift-vm-stats-'))
        env = dict(os.environ, NIFT_VM='require', NIFT_VM_STATS=str(stats), CI='1')
        p = subprocess.run(['/opt/campaign/tools/bin/nift', str(src)], cwd=root, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=180)
        ok = p.returncode==0 and eq(p.stdout, gold.read_bytes())
        records = [json.loads(x) for x in stats.read_text().splitlines() if x.strip()] if stats.exists() else []
        stats.unlink(missing_ok=True)
        row = {'family':fam,'size':size,'source':str(src.relative_to(root)),'correct':bool(ok),'exit':p.returncode,'vm_executions':sum(int(r.get('vm_executions',0)) for r in records),'legacy_executions':sum(int(r.get('legacy_executions',0)) for r in records),'outcome':records[-1].get('outcome') if records else None,'reason':records[-1].get('reason') if records else None,'stdout_sha256':hashlib.sha256(p.stdout).hexdigest(),'golden_sha256':hashlib.sha256(gold.read_bytes()).hexdigest(),'stats_records':len(records)}
        if not row['correct'] or row['vm_executions']!=1 or row['legacy_executions']!=0 or row['outcome']!='vm':
            raise SystemExit(f'Runtime 2 verification failed for {fam}/{size}: {row}')
        rows.append(row)
print(json.dumps({'schema':1,'verified':True,'cases':len(rows),'all_vm_executions_one':True,'all_legacy_executions_zero':True,'rows':rows}, indent=2))
PY
rm -rf /opt/campaign/scripting-benchmark
echo "SCRIPTING_COMPLETE"

# ---------------- Template engines ----------------
export PATH="/opt/node22/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
test "$(node --version)" = "v22.22.1"
mkdir -p /opt/campaign/template-engines
tar -C /opt/campaign/template-engines -xzf /root/in/template-engines.tgz
cd /opt/campaign/template-engines
test "$(git rev-parse HEAD)" = "3c0dcdd1aad3cbb0a0c638c9041233b1e329dc6f"
test -z "$(git status --porcelain)"
mkdir -p work/nift-source
git -C work/nift-source init -q
git -C work/nift-source remote add origin https://github.com/nift-dev/nift.git
git -C work/nift-source fetch -q --depth 1 origin b1c5d875d00fba06e6851f54e579c109468250ec
git -C work/nift-source checkout -q FETCH_HEAD
test "$(git -C work/nift-source rev-parse HEAD)" = "b1c5d875d00fba06e6851f54e579c109468250ec"
test -z "$(git -C work/nift-source status --porcelain)"
export NIFT_SOURCE_SHA=b1c5d875d00fba06e6851f54e579c109468250ec
export NIFT_BENCH_VERSIONS_JSON=/root/in/VERSIONS-424.json
sh scripts/build.sh > /root/out/template-build.log 2>&1
python3 - <<'PY'
from pathlib import Path
R=Path('/opt/campaign/template-engines')
for p in ['work/nift-source/libnift_c.a','work/nift-adapter']:
    assert (R/p).is_file(), p
print('artifacts present')
PY
{
  uname -a; cat /etc/os-release; lscpu; free -h; g++ --version; python3 --version; node --version; npm --version; .venv/bin/python --version; .venv/bin/pip freeze
  node -e "console.log(require('./node_modules/nunjucks/package.json').version, require('./node_modules/handlebars/package.json').version, require('./node_modules/liquidjs/package.json').version)"
  /opt/campaign/tools/bin/nift --version
  sha256sum /opt/campaign/tools/bin/nift work/nift-source/libnift_c.a work/nift-source/libnift_c.so work/nift-adapter
  dpkg-query -W -f='${Package}\t${Version}\n'
} > /root/out/template-machine-tools.txt
python3 scripts/certify.py > /root/out/template-certify.log 2>&1
python3 scripts/semantics.py > /root/out/template-semantics.log 2>&1
python3 scripts/variant_gates.py > /root/out/template-variant-gates.log 2>&1
python3 scripts/run.py work/official > /root/out/template-official.log 2>&1
python3 scripts/audit.py work/official > /root/out/template-audit.log 2>&1
tar -czf /root/out/template-evidence.tgz work/official work/local-certification.json work/semantic-gates.json work/variant-gates.json work/nift-adapter work/nift-source/libnift_c.a work/nift-source/libnift_c.so
echo "TEMPLATE_COMPLETE"

# ---------------- Build systems ----------------
export PATH=/opt/refresh-tools/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
mkdir -p /opt/campaign/build-systems-suite
if [ ! -d /opt/campaign/build-systems-suite/.git ]; then
  git -C /opt/campaign/build-systems-suite init -q
  git -C /opt/campaign/build-systems-suite remote add origin https://github.com/nift-experiments/build-systems.git
  git -C /opt/campaign/build-systems-suite fetch -q --depth 1 origin e95bfe88ac9e1eaf67cfeb8f67020fc3373ab81e
  git -C /opt/campaign/build-systems-suite checkout -q FETCH_HEAD
fi
cd /opt/campaign/build-systems-suite
test "$(git rev-parse HEAD)" = "e95bfe88ac9e1eaf67cfeb8f67020fc3373ab81e"
test -z "$(git status --porcelain)"
install -m 0644 /root/in/plan424.json /root/out/plan424.json
export NINJA=/opt/refresh-tools/bin/ninja
export NIFT=/opt/campaign/tools/bin/nift
export NIFT_SOURCE_SHA=b1c5d875d00fba06e6851f54e579c109468250ec
mkdir -p /root/out/certs
for profile in light heavy; do
  for jobs in 1 2 4; do
    python3 scripts/certify.py --size 100 --profile "$profile" --jobs "$jobs" --results "/root/out/certs/native-$profile-j$jobs" > "/root/out/cert-native-$profile-j$jobs.log" 2>&1
  done
done
for jobs in 1 2 4; do
  python3 scripts/certify.py --kind tiny --size 100 --jobs "$jobs" --scenarios noop leaf batch10 batch10pct full --results "/root/out/certs/tiny-j$jobs" > "/root/out/cert-tiny-j$jobs.log" 2>&1
done
python3 scripts/campaign.py --plan /root/in/plan424.json --output /opt/results/build-systems-official --cpus 0,1,2,3 > /root/out/build-campaign.log 2>&1
python3 scripts/validate_campaign.py /opt/results/build-systems-official --official > /root/out/build-validate.log 2>&1
python3 scripts/summarize.py /opt/results/build-systems-official > /root/out/build-summarize.log 2>&1
python3 scripts/audit_campaign.py /opt/results/build-systems-official > /root/out/build-audit.log 2>&1
cp /root/in/plan424.json /opt/results/build-systems-official/plan.json
tar -czf /root/out/build-evidence.tgz -C /opt/results build-systems-official -C /root/out certs
echo "BUILD_COMPLETE"
