import json,shutil,subprocess,tempfile
from pathlib import Path
import sys
sys.path.insert(0,'/opt/campaign/website/scripts')
import benchmark as legacy
bins={'v4.12':'/opt/campaign/nift-v412/nift','v4.13':'/opt/campaign/nift-v413/nift'}
out={}
with tempfile.TemporaryDirectory(prefix='prof-') as td:
 base=Path(td)
 for mode in ['fresh','warm']:
  for name,exe in bins.items():
   rows=[]
   for i in range(5):
    cwd,_,_=legacy.nift_fixture(base/f'{mode}-{name}-{i}',10000,exe)
    p=cwd/'.nift/config.json';d=json.loads(p.read_text());d['config']['build-threads']=-1;p.write_text(json.dumps(d))
    if mode=='warm':
     r=subprocess.run([exe,'build','--all'],cwd=cwd,capture_output=True);assert r.returncode==0
     shutil.rmtree(cwd/'public',ignore_errors=True);shutil.rmtree(cwd/'.nift/public',ignore_errors=True)
    rep=base/f'rep-{mode}-{name}-{i}.csv'
    r=subprocess.run(['perf','stat','-x,','-e','task-clock,cycles,instructions,branches,branch-misses,cache-references,cache-misses','-o',str(rep),'--',exe,'build','--all'],cwd=cwd,capture_output=True)
    assert r.returncode==0,r.stderr[-500:]
    vals={}
    for line in rep.read_text().splitlines():
     parts=line.split(','); 
     if len(parts)>=3 and parts[2]: vals[parts[2]]=float(parts[0]) if parts[0] not in ('<not counted>','') else None
    rows.append(vals)
   out[mode+'-'+name]=rows
Path('/opt/campaign/evidence/profile-ab.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
