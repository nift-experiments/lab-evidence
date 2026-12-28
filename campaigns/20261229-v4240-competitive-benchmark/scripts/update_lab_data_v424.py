#!/usr/bin/env python3
"""Apply v4.24 campaign compact datasets and evidence index updates to the Lab worktree."""
import argparse, hashlib, json, shutil, subprocess, os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'lab'; EV=ROOT/'lab-evidence'; OUT=ROOT/'out'
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--commit',required=True); ap.add_argument('--no-render',action='store_true'); a=ap.parse_args()
    C=a.commit; assert len(C)==40 and all(c in '0123456789abcdef' for c in C)
    data=LAB/'content/benchmarks/data'; data.mkdir(parents=True,exist_ok=True)
    for n in ('website-100.json','website-1000.json','website-10000.json','targeted-builds.json','website-methodology.json'):
        shutil.copy2(OUT/'website'/n,data/n)
    for n in ('v424-template-vm.json','v424-incremental.json','v424-large-project.json','v424-targeted.json','v424-cancellation.json'):
        shutil.copy2(OUT/'compact'/n,data/n)
    raw=json.loads((OUT/'scripting'/'scripting.json').read_text())
    for j in raw['jobs']: j.pop('samples',None)
    raw['compact']=True
    (data/'scripting.json').write_text(json.dumps(raw,separators=(',',':'))+'\n')
    sp=data/'series.json'; s=json.loads(sp.read_text())
    for slug,series in (('scripting','20261229-v4240-bench'),('website-generator','20261229-v4240-allcore')):
        s[slug]={'series':series,'date_local':'2026-12-29','nift_version':'4.24.0','nift_status':'released','nift_revision':'b1c5d875d00fba06e6851f54e579c109468250ec','results_repo':'nift-experiments/lab-evidence','results_commit':C}
    sp.write_text(json.dumps(s,indent=2)+'\n')
    ep=LAB/'content/data/evidence-sources.json'; es=json.loads(ep.read_text()); es['evidence_commit']=C
    def add(key,path):
        p=EV/path; assert p.exists(),p
        h=sha(p); es['files'][key]={'repo':'nift-experiments/lab-evidence','commit':C,'path':path,'sha256':h,'origin_sha256':h}
    add('content/benchmarks/data/scripting.json','benchmarks/scripting/20261229-v4240-bench/scripting.json')
    for n in ('website-100.json','website-1000.json','website-10000.json','targeted-builds.json','website-methodology.json'):
        add('content/benchmarks/data/'+n,'benchmarks/website-generator/20261229-v4240-allcore/'+n)
    add('content/data/incremental-memory/website-generator.json','benchmarks/website-generator/20261229-v4240-allcore/incremental-memory.json')
    for n in ('v424-template-vm.json','v424-incremental.json','v424-large-project.json','v424-targeted.json','v424-cancellation.json'):
        add('content/benchmarks/data/'+n,'benchmarks/compact/'+n if False else {
            'v424-template-vm.json':'benchmarks/template-vm/20261229-v4240/v424-template-vm.json',
            'v424-incremental.json':'benchmarks/incremental-modes/20261229-v4240/v424-incremental.json',
            'v424-large-project.json':'benchmarks/large-project/20261229-v4240/v424-large-project.json',
            'v424-targeted.json':'benchmarks/website-generator/20261229-v4240-allcore/v424-targeted.json',
            'v424-cancellation.json':'benchmarks/cancellation/20261229-v4240/v424-cancellation.json'}[n])
    ep.write_text(json.dumps(es,indent=2)+'\n')
    ip=LAB/'content/benchmarks/index.html'; text=ip.read_text()
    start=text.find('<section class="section"><h2>Nift v4.23.0 benchmark refresh</h2>')
    new=f'''<section class="section"><h2>Nift v4.24.0 benchmark refresh</h2><p>Released Nift v4.24.0, source <code style="overflow-wrap:anywhere">b1c5d875d00fba06e6851f54e579c109468250ec</code>, SHA-256-verified Linux binary <code style="overflow-wrap:anywhere">43f8c7767b05923360f1ea9abf7c6754eb75179188ad608fa379af79aa637b92</code>. Dedicated-CPU Sydney Linode hosts refreshed website generator, scripting, build systems and template engines. New evidence sections report the restored lightweight targeted builds (direct v4.22/v4.23/v4.24 comparison, root and multi-target builds, 100,000–10,000,000-page scaling), reduced full-build memory, project-level legacy/VM templating, supported incremental modes, 100,000–10,000,000 tracking and batch scaling, metadata loading, and new graceful cancellation/resumable recovery at 100,000 and 1,000,000 pages. Shell, filesystem automation, concurrency and task-runner reports are unaffected and retain their correctly attributed historical data.</p><p><a href="https://github.com/nift-experiments/lab-evidence/tree/{C}/campaigns/20261229-v4240-competitive-benchmark">v4.24.0 campaign report and raw evidence</a> · <a href="https://github.com/nift-experiments/lab-evidence/tree/{C}/benchmarks/scripting/20261229-v4240-bench">scripting</a> · <a href="https://github.com/nift-experiments/lab-evidence/tree/{C}/benchmarks/website-generator/20261229-v4240-allcore">website</a> · <a href="https://github.com/nift-experiments/lab-evidence/tree/{C}/benchmarks/template-vm/20261229-v4240">template VM</a> · <a href="https://github.com/nift-experiments/lab-evidence/tree/{C}/benchmarks/incremental-modes/20261229-v4240">incremental modes</a> · <a href="https://github.com/nift-experiments/lab-evidence/tree/{C}/benchmarks/large-project/20261229-v4240">large project/tracking</a> · <a href="https://github.com/nift-experiments/lab-evidence/tree/{C}/benchmarks/cancellation/20261229-v4240">cancellation/recovery</a>.</p></section>'''
    if start!=-1:
        end=text.find('</section>',start)+len('</section>')
        text=text[:start]+new+text[end:]
    else:
        text=text.replace('<section class="section"><h2>Website methodology expansion (2026)</h2>',new+'<section class="section"><h2>Website methodology expansion (2026)</h2>',1)
    text=text.replace('(refreshed for v4.23.0)','(refreshed for v4.24.0)')
    text=text.replace('Task runners (retained historical suite; unaffected by v4.23)','Task runners (retained historical suite; unaffected by v4.24)')
    text=text.replace('Nift 4.23.0, Jinja2 3.1.6, Nunjucks 3.2.4, Handlebars 4.7.10 and LiquidJS 10.30.0 (plus project-level template-engine legacy/VM results)','Nift 4.24.0, Jinja2 3.1.6, Nunjucks 3.2.4, Handlebars 4.7.10 and LiquidJS 10.30.0 (plus project-level template-engine legacy/VM results)')
    text=text.replace('Task runners (retained historical suite; unaffected by v4.23): released Nift v4.18.0','Task runners (retained historical suite; unaffected by v4.24): released Nift v4.18.0')
    ip.write_text(text)
    # update benchmark catalogue website description if present
    bj=LAB/'content/data/benchmarks.json'
    if bj.exists():
        arr=json.loads(bj.read_text())
        for row in arr:
            if row.get('slug')=='website-generator':
                row['description']='Production profiles from minimal to heterogeneous pages, Nift incremental and targeted builds, graceful cancellation and resumable recovery, cgroup-v2 memory accounting, local development/browser feedback, agentic edit-verify workflows and real-world migration context.'
        bj.write_text(json.dumps(arr,indent=2)+'\n')
    if not a.no_render:
        py=str(ROOT/'.venv-benchmarks/bin/python')
        if not Path(py).exists(): py='python3'
        e=dict(os.environ); e['NIFT_WEBSITE_PUBLICATION_EVIDENCE_REVISION']=C
        cmds=[
          [py,'scripts/render_benchmarks.py','--suites','scripting','website-generator'],
          [py,'scripts/render_template_engines.py','--evidence',str(EV/'benchmarks/template-engines/20261229-v4240/evidence/work/official'),'--commit',C],
          [py,'scripts/render_build_systems.py','--evidence',str(EV/'benchmarks/build-systems/20261229-v4240/evidence/build-systems-official'),'--commit',C,'--series','20261229-v4240'],
          [py,'scripts/render_v422_special.py'],
          [py,'scripts/render_v423_special.py'],
          [py,'scripts/render_v424_special.py'],
        ]
        for cmd in cmds:
            print('RUN',' '.join(cmd)); subprocess.run(cmd,cwd=LAB,check=True,env=e)
    print('lab data updated')
if __name__=='__main__': main()
