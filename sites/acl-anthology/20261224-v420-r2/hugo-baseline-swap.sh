#!/bin/bash
set -euo pipefail
OUT=/root/bench/hugo-baseline-swap
mkdir -p "$OUT"
echo "START $(date -u +%FT%TZ)" > "$OUT/status"
if ! swapon --show | grep -q '/swapfile'; then
  if [ ! -f /swapfile ]; then
    fallocate -l 24G /swapfile || dd if=/dev/zero of=/swapfile bs=1M count=24576
    chmod 600 /swapfile
    mkswap /swapfile >/dev/null
  fi
  swapon /swapfile
  grep -q '/swapfile' /etc/fstab || echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi
swapon --show > "$OUT/swapon.txt"
free -h > "$OUT/free-before.txt"
cd /root/src/acl-anthology
# Preserve the existing .static/.data/.bib stages from the identical run on this host;
# add whichever are missing so make can complete the full site pipeline.
make build/.static build/.data build/.bib > "$OUT/prereq.log" 2>&1
python3 - "$OUT/monitor.jsonl" > "$OUT/monitor.log" 2>&1 <<'PY' &
import json,time,sys,os
out=sys.argv[1]
def cpu():
    with open('/proc/stat') as f:
        line=f.readline().split()
    vals=list(map(int,line[1:]))
    return sum(vals), vals[3]+vals[4], (vals[7] if len(vals)>7 else 0)
def mem():
    d={}
    with open('/proc/meminfo') as f:
        for l in f:
            k,v=l.split(':',1); d[k]=v.strip()
    def kb(k): return int(d.get(k,'0').split()[0])
    return kb('MemTotal'),kb('MemAvailable'),kb('SwapTotal'),kb('SwapFree')
def hugo_rss():
    total=0; hwm=0
    for pid in os.listdir('/proc'):
        if not pid.isdigit(): continue
        try:
            cmd=open(f'/proc/{pid}/cmdline','rb').read()
            if b'hugo' not in cmd: continue
            st=open(f'/proc/{pid}/status').read()
            for l in st.splitlines():
                if l.startswith('VmRSS:'): total+=int(l.split()[1])
                elif l.startswith('VmHWM:'): hwm=max(hwm,int(l.split()[1]))
        except Exception: pass
    return total,hwm
t0,i0,s0=cpu(); start=time.time()
with open(out,'a') as f:
    while os.path.exists('/root/bench/hugo-baseline-swap/running'):
        time.sleep(5)
        t,i,s=cpu(); mt,ma,st,sf=mem(); rss,hwm=hugo_rss()
        rec={'t':round(time.time()-start,1),'mem_total_kb':mt,'mem_available_kb':ma,
             'swap_total_kb':st,'swap_free_kb':sf,'swap_used_kb':st-sf,
             'hugo_rss_kb':rss,'hugo_hwm_kb':hwm,
             'cpu_total_delta':t-t0,'cpu_idle_delta':i-i0,'cpu_steal_delta':s-s0,
             'loadavg':open('/proc/loadavg').read().strip()}
        f.write(json.dumps(rec)+'\n'); f.flush()
PY
MON=$!
touch "$OUT/running"
echo "hugo $(date -u +%FT%TZ)" >> "$OUT/status"
/usr/bin/time -v make hugo > "$OUT/hugo.log" 2> "$OUT/hugo.time"
echo "sitemap $(date -u +%FT%TZ)" >> "$OUT/status"
/usr/bin/time -v make sitemap > "$OUT/sitemap.log" 2> "$OUT/sitemap.time"
rm -f "$OUT/running"
wait "$MON" || true
echo "DONE $(date -u +%FT%TZ)" >> "$OUT/status"
du -sb build/website > "$OUT/output-bytes.txt" 2>/dev/null || true
find build/website -type f | wc -l > "$OUT/output-files.txt" 2>/dev/null || true
free -h > "$OUT/free-after.txt"
