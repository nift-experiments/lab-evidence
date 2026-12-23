#!/usr/bin/env python3
import json, re, shutil, sqlite3, subprocess, time
from pathlib import Path
UP=Path('/root/src/acl-anthology')
PROJS={'faithful':Path('/root/r2/faithful'),'agent':Path('/root/r2/agent')}
OUT=Path('/root/bench/r2-full/incremental.json')
d=json.loads(OUT.read_text())
XML=UP/'data/xml/1952.earlymt.xml'
def run(cmd,cwd,timeout=1200):
 t=time.monotonic(); p=subprocess.run(cmd,cwd=cwd,capture_output=True,text=True,timeout=timeout); return {'wall_s':round(time.monotonic()-t,3),'rc':p.returncode,'stdout_tail':p.stdout[-1500:],'stderr_tail':p.stderr[-800:]}
def prep(root):
 r=run(['/root/src/acl-anthology/.venv/bin/python','tools/prepare.py','--upstream',str(UP),'--timings','--workers','6'],root)
 tm=None; mode=None
 m=re.search(r'PREP_TIMINGS (\{.*\})',r['stdout_tail'] or '')
 if m:
  try: tm=json.loads(m.group(1))
  except Exception: pass
 for line in (r['stdout_tail'] or '').splitlines():
  if line.startswith('{') and '"mode"' in line:
   try: mode=json.loads(line).get('mode')
   except Exception: pass
 return {'wall_s':r['wall_s'],'rc':r['rc'],'timings':tm,'mode':mode,'tail':(r['stdout_tail']+r['stderr_tail'])[-600:]}
def build(root): return run(['nift','build'],root)
def add():
 s=XML.read_text()
 if 'id="999"' in s: return
 block='''    <paper id="999">
      <title>Scenario Added Paper</title>
      <author><first>Scenario</first><last>Author</last></author>
      <bibkey>author-1952-scenario</bibkey>
    </paper>
'''
 XML.write_text(s.replace('  </volume>', block+'  </volume>',1))
def remove():
 s=XML.read_text()
 if 'id="999"' not in s: return
 start=s.index('    <paper id="999">'); end=s.index('    </paper>\n',start)+len('    </paper>\n')
 XML.write_text(s[:start]+s[end:])
def verify_text(root,rel,needles):
 p=root/rel; txt=p.read_text(errors='ignore') if p.exists() else ''
 return all(n in txt for n in needles)
# settle state first and measure true no-op
for name,root in PROJS.items():
 prep(root); build(root)
d['results']['no_changes']={}
for name,root in PROJS.items():
 p=prep(root); b=build(root)
 ok=p.get('mode')=='noop' and p['rc']==0 and b['rc']==0
 d['results']['no_changes'][name]={'prep':p,'nift':b,'total_wall_s':round(p['wall_s']+b['wall_s'],3),'verified':ok}
OUT.write_text(json.dumps(d,indent=2))
# add paper (measures and creates person scenario-author/unverified)
add()
d['results']['add_paper']={}
for name,root in PROJS.items():
 p=prep(root); b=build(root)
 ok=((root/'content/1952.earlymt-1.999/index.html').exists() and (root/'public/1952.earlymt-1.999/index.html').exists()
     and verify_text(root,'content/volumes/1952.earlymt-1/index.html',['Scenario Added Paper'])
     and (root/'content/people/scenario-author/unverified/index.html').exists())
 d['results']['add_paper'][name]={'prep':p,'nift':b,'total_wall_s':round(p['wall_s']+b['wall_s'],3),'verified':ok}
OUT.write_text(json.dumps(d,indent=2))
# remove paper and verify orphan person page pruning
remove()
d['results']['remove_added_paper']={}
for name,root in PROJS.items():
 p=prep(root); b=build(root)
 conn=sqlite3.connect(root/'.nift/acl-state.sqlite')
 nrow=conn.execute("select count(*) from people where pid='scenario-author/unverified'").fetchone()[0]
 conn.close()
 ok=(not (root/'content/1952.earlymt-1.999/index.html').exists()
     and not (root/'content/people/scenario-author/unverified/index.html').exists()
     and not (root/'public/people/scenario-author/unverified/index.html').exists()
     and nrow==0 and not verify_text(root,'content/volumes/1952.earlymt-1/index.html',['Scenario Added Paper']))
 d['results']['remove_added_paper'][name]={'prep':p,'nift':b,'total_wall_s':round(p['wall_s']+b['wall_s'],3),'verified':ok}
OUT.write_text(json.dumps(d,indent=2))
# verify follow-up no-op stays clean
for name,root in PROJS.items():
 p=prep(root)
 d['results']['post_remove_noop_'+name]={'prep':p,'verified':p.get('mode')=='noop'}
OUT.write_text(json.dumps(d,indent=2))
print('CLEANUP DONE')
