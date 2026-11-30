#!/usr/bin/env python3
"""Paired ABBA v4.12/v4.13 10k website-build regression experiment."""
import argparse,hashlib,json,os,random,shutil,statistics,subprocess,tempfile
from pathlib import Path
import sys
sys.path.insert(0,'/opt/campaign/website/scripts')
import benchmark as legacy
from campaign_measure import measure,isolated_env
from campaign import validate
ROOT=Path('/opt/campaign/website')

def digest(cwd):
    out=cwd/'public'; h=hashlib.sha256()
    for p in sorted(out.rglob('*')):
        if p.is_file(): h.update(str(p.relative_to(out)).encode()+b'\0'+p.read_bytes())
    return h.hexdigest()

def fixture(base,n,nift):
    cwd,_,_=legacy.nift_fixture(base,n,nift)
    p=cwd/'.nift/config.json';d=json.loads(p.read_text());d['config']['build-threads']=-1;p.write_text(json.dumps(d))
    return cwd

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--nift-old',required=True);ap.add_argument('--nift-new',required=True);ap.add_argument('--samples',type=int,default=15);ap.add_argument('--warmups',type=int,default=3);ap.add_argument('--pages',type=int,default=10000);ap.add_argument('--output',required=True);a=ap.parse_args()
    versions={'v4.12':str(Path(a.nift_old).resolve()),'v4.13':str(Path(a.nift_new).resolve())}
    for k,v in versions.items():
        out=subprocess.check_output([v,'--version'],text=True).strip();print(k,out)
    result={'schema':1,'pages':a.pages,'samples':a.samples,'warmups':a.warmups,'order':'ABBA paired, old/new alternating','tools':{k:{'path':v,'sha256':hashlib.sha256(Path(v).read_bytes()).hexdigest(),'version':subprocess.check_output([v,'--version'],text=True).strip()} for k,v in versions.items()},'cases':{}}
    dest=Path(a.output);dest.parent.mkdir(parents=True,exist_ok=True)
    def save():dest.write_text(json.dumps(result,indent=2)+'\n')
    with tempfile.TemporaryDirectory(prefix='ab-website-') as td:
        base=Path(td);env=isolated_env(base/'home');env['CI']='1'
        # One prepared fixture per version for warm/no-op/incremental cases.
        prepared={}
        for name,nift in versions.items():
            cwd=fixture(base/name,a.pages,nift)
            r,out,err=measure([nift,'build','--all'],cwd,env,3600)
            if r['exit_code'] or r['timeout']:raise RuntimeError(name+' initial full failed')
            validate('Nift',cwd,a.pages)
            prepared[name]=cwd
        # Verify both full outputs have the same route/content bytes.
        oldhash=digest(prepared['v4.12']);newhash=digest(prepared['v4.13']);result['output_sha256']={'v4.12':oldhash,'v4.13':newhash,'equal':oldhash==newhash}
        cases=['fresh-full','warm-full','no-op','one-page','shared-template']
        for case in cases:
            rec={'v4.12':[],'v4.13':[],'order':[]};result['cases'][case]=rec
            for pair in range(a.warmups+a.samples):
                order=['v4.12','v4.13'] if pair%2==0 else ['v4.13','v4.12']
                # ABBA across adjacent pairs: pair even A,B; pair odd B,A.
                for name in order:
                    nift=versions[name]
                    if case=='fresh-full':
                        cwd=fixture(base/f'{case}-{pair}-{name}',a.pages,nift)
                    else:
                        cwd=prepared[name]
                        legacy.clean_outputs(cwd,['public','.nift/public'])
                        r,_,err=measure([nift,'build','--all'],cwd,env,3600)
                        if r['exit_code']:raise RuntimeError(name+' baseline failed')
                        if case=='no-op': pass
                        elif case=='one-page':
                            p=cwd/'content/page-1.html';p.write_text('<h1>Page 1</h1><p>Equivalent benchmark content.</p><!--AB-'+str(pair)+'-->');legacy.force_mtime_change(p,pair)
                        elif case=='shared-template':
                            p=cwd/'templates/template.html';p.write_text('<!doctype html><html><head><title>$[title]</title></head><body>@content</body></html><!--AB-'+str(pair)+'-->');legacy.force_mtime_change(p,1000+pair)
                        elif case=='warm-full':
                            pass
                    cmd=[nift,'build','--all'] if case in ('fresh-full','warm-full') else [nift,'build']
                    r,out,err=measure(cmd,cwd,env,3600)
                    if r['exit_code'] or r['timeout']:raise RuntimeError(f'{name} {case} failed: {err[-1000:]}')
                    rec[name].append({'round':pair,'warmup':pair<a.warmups,'wall_ms':r['wall_ms'],'peak_rss_kib':r['peak_rss_kib']})
                    rec['order'].append(order)
                    if case in ('warm-full','no-op','one-page','shared-template'):
                        validate('Nift',cwd,a.pages)
                    if case in ('one-page','shared-template'):
                        before=digest(cwd);full,_,_=measure([nift,'build','--all'],cwd,env,3600)
                        if full['exit_code'] or before!=digest(cwd):raise RuntimeError(name+' '+case+' differs from full rebuild')
                    save()
                print(case,pair,flush=True)
    # Summaries and paired bootstrap CI on median ratio.
    random.seed(1)
    for case,rec in result['cases'].items():
        vals={k:[x for x in rec[k] if not x['warmup']] for k in ('v4.12','v4.13')}
        for k,xs in vals.items():
            rec[k+'_summary']={'n':len(xs),'median_ms':statistics.median(x['wall_ms'] for x in xs),'min_ms':min(x['wall_ms'] for x in xs),'max_ms':max(x['wall_ms'] for x in xs),'median_rss_kib':statistics.median(x['peak_rss_kib'] for x in xs)}
        old=vals['v4.12'];new=vals['v4.13'];ratios=[]
        for o,n in zip(old,new): ratios.append(n['wall_ms']/o['wall_ms'])
        med=statistics.median(ratios);boot=[]
        for _ in range(2000):
            sample=[random.choice(ratios) for _ in ratios];boot.append(statistics.median(sample))
        boot.sort();lo=boot[int(.025*len(boot))];hi=boot[int(.975*len(boot))-1]
        rec['paired_ratio_median']=med;rec['paired_ratio_ci95']=[lo,hi];rec['percent_change']=100*(med-1);rec['classification']=('unchanged' if abs(med-1)<=.03 else 'minor' if med<1.05 else 'meaningful' if med<1.10 else 'clear' if med<1.15 else 'high-priority')
    result['publishable']=True;save();print('DONE')
if __name__=='__main__':main()
