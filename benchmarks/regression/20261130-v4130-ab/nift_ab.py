#!/usr/bin/env python3
import json,sys,statistics,random,hashlib
from pathlib import Path
from decimal import Decimal,InvalidOperation
ROOT=Path('/opt/campaign/scripting');sys.path.insert(0,str(ROOT/'scripts'))
from campaign_measure import measure,isolated_env
work=[('sanity/noop','small'),('sanity/loops','large'),('sanity/function-calls','large'),('arrays-strings-hash/sort-index','large'),('graphs-trees-search/bfs','large'),('structured-data/json-transform','large'),('sanity/allocation','large')]
old=Path('/opt/campaign/nift-v412/nift').resolve();new=Path('/opt/campaign/nift-v413/nift').resolve()
def eq(a,b):
 if a.strip()==b.strip():return True
 try:
  x,y=Decimal(a.strip().decode()),Decimal(b.strip().decode());return x.is_finite() and y.is_finite() and x==y
 except (InvalidOperation,UnicodeDecodeError):return False
result={'samples':10,'warmups':2,'tools':{k:{'version':__import__('subprocess').check_output([str(v),'--version'],text=True).strip(),'sha256':hashlib.sha256(v.read_bytes()).hexdigest()} for k,v in [('v4.12',old),('v4.13',new)]},'cases':{}}
with __import__('tempfile').TemporaryDirectory(prefix='nift-ab-') as td:
 env=isolated_env(td)
 for fam,size in work:
  cat,bench=fam.split('/');src=ROOT/'benchmarks/sources'/cat/bench/(size+'.f');gold=ROOT/'benchmarks/golden'/f'{cat}__{bench}__{size}.txt'
  rec={'v4.12':[],'v4.13':[]};result['cases'][fam+'/'+size]=rec
  for pair in range(12):
   order=[('v4.12',old),('v4.13',new)] if pair%2==0 else [('v4.13',new),('v4.12',old)]
   for name,exe in order:
    r,out,err=measure([str(exe),str(src)],ROOT,env,180)
    ok=r['exit_code']==0 and not r['timeout'] and eq(out,gold.read_bytes())
    if not ok:raise RuntimeError(f'{name} {fam}/{size} incorrect: {err[-500:]}')
    rec[name].append({'round':pair,'warmup':pair<2,'wall_ms':r['wall_ms'],'peak_rss_kib':r['peak_rss_kib']})
  print(fam,size,flush=True)
random.seed(2)
for fam,rec in result['cases'].items():
 vals={k:[x for x in rec[k] if not x['warmup']] for k in ('v4.12','v4.13')}
 for k,xs in vals.items():
  rec[k+'_summary']={'n':len(xs),'median_ms':statistics.median(x['wall_ms'] for x in xs),'min_ms':min(x['wall_ms'] for x in xs),'max_ms':max(x['wall_ms'] for x in xs),'median_rss_kib':statistics.median(x['peak_rss_kib'] for x in xs)}
 ratios=[n['wall_ms']/o['wall_ms'] for o,n in zip(vals['v4.12'],vals['v4.13'])]
 med=statistics.median(ratios);boot=[]
 for _ in range(2000):
  s=[random.choice(ratios) for _ in ratios];boot.append(statistics.median(s))
 boot.sort();rec['paired_ratio_median']=med;rec['paired_ratio_ci95']=[boot[49],boot[1949]];rec['percent_change']=100*(med-1)
Path('/opt/campaign/evidence/nift-ab-v412-v413.json').write_text(json.dumps(result,indent=2)+'\n');print('DONE')
