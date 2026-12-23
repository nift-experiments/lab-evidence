#!/usr/bin/env python3
import json, os, re, shutil, subprocess, time
from pathlib import Path
UP = Path('/root/src/acl-anthology')
PROJS = {'faithful': Path('/root/r2/faithful'), 'agent': Path('/root/r2/agent')}
OUT = Path('/root/bench/r2-full/incremental.json')
BACK = Path('/root/bench/r2-backup')
FILES = [UP/'data/xml/1952.earlymt.xml', UP/'data/xml/2024.wassa.xml', UP/'data/json/people.json']
BACK.mkdir(parents=True, exist_ok=True)
for f in FILES:
    b = BACK / f.name
    if not b.exists():
        shutil.copy2(f, b)
def backup_all():
    for f in FILES:
        shutil.copy2(BACK / f.name, f)
def save(res):
    OUT.write_text(json.dumps(res, indent=2))
def run(cmd, cwd, timeout=1200):
    t=time.monotonic()
    p=subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    w=round(time.monotonic()-t,3)
    return {'wall_s':w,'rc':p.returncode,'stdout_tail':p.stdout[-2000:],'stderr_tail':p.stderr[-1000:]}
def prep(root):
    r=run(['/root/src/acl-anthology/.venv/bin/python','tools/prepare.py','--upstream',str(UP),'--timings','--workers','6'], root)
    tm=None
    m=re.search(r'PREP_TIMINGS (\{.*\})', r['stdout_tail'] or '')
    if m:
        try: tm=json.loads(m.group(1))
        except Exception: pass
    mode=None
    for line in (r['stdout_tail'] or '').splitlines():
        if line.startswith('{') and '"mode"' in line:
            try: mode=json.loads(line).get('mode')
            except Exception: pass
    return {'wall_s':r['wall_s'],'rc':r['rc'],'timings':tm,'mode':mode,'tail':(r['stdout_tail']+r['stderr_tail'])[-800:]}
def build(root, allpages=False):
    cmd=['nift','build'] + (['--all'] if allpages else [])
    return run(cmd, root)
def restore_projects():
    for name,root in PROJS.items():
        p=prep(root); b=build(root)
        if p['rc'] or b['rc']:
            raise RuntimeError(f'restore failed {name}: {p} {b}')
def mutate_abstract():
    p=UP/'data/xml/2024.wassa.xml'; s=p.read_text()
    s=s.replace('<abstract>This study examines a novel methodology', '<abstract>SCENARIO ABSTRACT UPDATE. This study examines a novel methodology',1)
    p.write_text(s)
    before=s[:s.index('SCENARIO ABSTRACT UPDATE')]
    mp=list(re.finditer(r'<paper id="([^"]+)"', before))
    mv=list(re.finditer(r'<volume id="([^"]+)"', before))
    return f"2024.wassa-{mv[-1].group(1)}.{mp[-1].group(1)}" if mp and mv else None
def mutate_title():
    p=UP/'data/xml/1952.earlymt.xml'; s=p.read_text()
    s=s.replace('<title>Translation</title>','<title>Translation — scenario revised title</title>',1)
    p.write_text(s)
def mutate_author():
    p=UP/'data/json/people.json'; d=json.loads(p.read_text())
    d['leon-dostert']['names'][0]['first']='Léon Scenario'
    p.write_text(json.dumps(d,ensure_ascii=False,indent=2))
def mutate_add():
    p=UP/'data/xml/1952.earlymt.xml'; s=p.read_text()
    block='''    <paper id="999">
      <title>Scenario Added Paper</title>
      <author><first>Scenario</first><last>Author</last></author>
      <bibkey>author-1952-scenario</bibkey>
    </paper>
'''
    s=s.replace('  </volume>', block+'  </volume>',1); p.write_text(s)
def mutate_remove_added():
    p=UP/'data/xml/1952.earlymt.xml'; s=p.read_text()
    start=s.index('    <paper id="999">'); end=s.index('    </paper>\n',start)+len('    </paper>\n')
    p.write_text(s[:start]+s[end:])
def verify_text(root, rel, needles):
    txt=(root/rel).read_text(errors='ignore') if (root/rel).exists() else ''
    return all(n in txt for n in needles)
res={'started':time.time(),'results':{}}
backup_all()
# warm filesystem state before measuring no-op builds
for name,root in PROJS.items():
    build(root)
# no changes
res['results']['no_changes']={}
for name,root in PROJS.items():
    p=prep(root); b=build(root)
    res['results']['no_changes'][name]={'prep':p,'nift':b,'total_wall_s':round(p['wall_s']+b['wall_s'],3),'verified':p['rc']==0 and b['rc']==0}
    save(res)
# abstract edit
try:
    res['results']['abstract_edit']={}
    pid=mutate_abstract()
    for name,root in PROJS.items():
        p=prep(root); b=build(root)
        ok=bool(pid) and verify_text(root,f'content/{pid}/index.html',['SCENARIO ABSTRACT UPDATE'])
        res['results']['abstract_edit'][name]={'prep':p,'nift':b,'total_wall_s':round(p['wall_s']+b['wall_s'],3),'verified':ok,'paper_id':pid}
        save(res)
finally:
    backup_all(); restore_projects()
# title edit
try:
    res['results']['title_edit']={}
    mutate_title()
    for name,root in PROJS.items():
        p=prep(root); b=build(root)
        import gzip
        volbib=root/'public/volumes/1952.earlymt-1.bib'
        anth=root/'public/anthology.bib'
        absgz=root/'public/anthology+abstracts.bib.gz'
        ok=(verify_text(root,'content/1952.earlymt-1.1/index.html',['scenario revised title'])
            and verify_text(root,'content/volumes/1952.earlymt-1/index.html',['scenario revised title'])
            and volbib.exists() and 'scenario revised title' in volbib.read_text(errors='ignore')
            and anth.exists() and 'scenario revised title' in anth.read_text(errors='ignore')
            and absgz.exists() and 'scenario revised title' in gzip.open(absgz,'rt',errors='ignore').read())
        res['results']['title_edit'][name]={'prep':p,'nift':b,'total_wall_s':round(p['wall_s']+b['wall_s'],3),'verified':ok}
        save(res)
finally:
    backup_all(); restore_projects()
# author name edit
try:
    res['results']['author_name_edit']={}
    mutate_author()
    for name,root in PROJS.items():
        p=prep(root); b=build(root)
        search=root/'.nift/acl-cache/static/people/index/l.json'
        ok=(verify_text(root,'content/people/leon-dostert/index.html',['Léon Scenario Dostert'])
            and verify_text(root,'content/1952.earlymt-1.6/index.html',['Léon Scenario Dostert'])
            and verify_text(root,'public/people/leon-dostert/index.html',['Léon Scenario Dostert'])
            and search.exists() and 'Léon Scenario Dostert' in search.read_text(errors='ignore'))
        res['results']['author_name_edit'][name]={'prep':p,'nift':b,'total_wall_s':round(p['wall_s']+b['wall_s'],3),'verified':ok}
        save(res)
finally:
    backup_all(); restore_projects()
# add paper
try:
    res['results']['add_paper']={}
    mutate_add()
    for name,root in PROJS.items():
        p=prep(root); b=build(root)
        ok=((root/'content/1952.earlymt-1.999/index.html').exists()
            and (root/'public/1952.earlymt-1.999/index.html').exists()
            and verify_text(root,'content/volumes/1952.earlymt-1/index.html',['Scenario Added Paper'])
            and (root/'content/people/scenario-author/unverified/index.html').exists())
        res['results']['add_paper'][name]={'prep':p,'nift':b,'total_wall_s':round(p['wall_s']+b['wall_s'],3),'verified':ok}
        save(res)
finally:
    backup_all(); restore_projects()
# remove added paper sequence
res['results']['remove_added_paper']={}
mutate_add()
for name,root in PROJS.items():
    prep(root); build(root)
mutate_remove_added()
for name,root in PROJS.items():
    p=prep(root); b=build(root)
    ok=not (root/'content/1952.earlymt-1.999/index.html').exists() and not verify_text(root,'content/volumes/1952.earlymt-1/index.html',['Scenario Added Paper'])
    res['results']['remove_added_paper'][name]={'prep':p,'nift':b,'total_wall_s':round(p['wall_s']+b['wall_s'],3),'verified':ok}
    save(res)
restore_projects()
# shared template edit
res['results']['shared_template_edit']={}
for name,root in PROJS.items():
    tmpl=root/'templates/page.html'; orig=tmpl.read_text(); marker='R2-SHARED-TEMPLATE-MARKER'
    try:
        tmpl.write_text(orig+f'\n<!-- {marker} -->\n')
        p=prep(root); b=build(root)
        ok=verify_text(root,'public/index.html',[marker]) and verify_text(root,'public/volumes/1952.earlymt-1/index.html',[marker])
        res['results']['shared_template_edit'][name]={'prep':p,'nift':b,'total_wall_s':round(p['wall_s']+b['wall_s'],3),'verified':ok}
        save(res)
    finally:
        tmpl.write_text(orig)
        build(root)
res['finished']=time.time(); save(res); print('DONE')
