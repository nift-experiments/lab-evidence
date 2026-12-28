#!/usr/bin/env python3
"""v4.23 template VM benchmark: project-level template-engine config, synthetic + museum templates."""
import argparse, hashlib, json, os, pathlib, re, shutil, statistics, subprocess, sys, tempfile, time
from collections import Counter
try:
    import cgroup_measure as cgm
    HAS_CG=True
except Exception:
    HAS_CG=False

BASE=pathlib.Path('/root/v422bench')
BIN=pathlib.Path(os.environ.get('NIFT_BIN','/root/in/nift'))
TPLROOT=BASE/'vmtpl'

def sha_tree(root):
    h=hashlib.sha256(); files=0; total=0
    pub=root/'public'
    for p in sorted(pub.rglob('*')):
        if p.is_file() and 'assets' not in p.parts:
            b=p.read_bytes(); h.update(str(p.relative_to(pub)).encode()); h.update(b'\0'); h.update(b); files+=1; total+=len(b)
    return {'sha256':h.hexdigest(),'files':files,'bytes':total}

def parse_stats(path):
    recs=[]
    if path.exists():
        for line in path.read_text().splitlines():
            line=line.strip()
            if not line: continue
            try: recs.append(json.loads(line))
            except Exception: pass
    fb=[r for r in recs if r.get('fallback')]
    vm=[r for r in recs if r.get('vm_executions',0)>0]
    out={'records':len(recs),'vm_pages':len(vm),'fallback_pages':len(fb),
         'executions':sum(r.get('vm_executions',0) for r in recs),
         'compiles':sum(r.get('compiles',0) for r in recs),
         'cache_hits':sum(r.get('cache_hits',0) for r in recs),
         'compile_us':sum(r.get('compile_us',0) or 0 for r in recs),
         'lookup_us':sum(r.get('lookup_us',0) or 0 for r in recs),
         'setup_us':sum(r.get('setup_us',0) or 0 for r in recs),
         'execute_us':sum(r.get('execute_us',0) or 0 for r in recs),
         'reasons':dict(Counter(r.get('message','') for r in fb).most_common(8))}
    return out

def run_build(args, cwd, env=None, timeout=7200, label='run'):
    e=dict(os.environ); e.update(env or {})
    t0=time.perf_counter()
    if HAS_CG:
        try:
            rec,out,err=cgm.run(args,str(cwd),e,timeout=timeout,label=label,monitor_interval=0.05)
            if rec.get('timeout'):
                raise RuntimeError(f'{label} timeout')
            rec=dict(rec); rec['stdout']=out.decode(errors='replace'); rec['stderr']=err.decode(errors='replace')
            rec['wall_ms_override']=rec.get('wall_ms')
            return rec
        except Exception as ex:
            # fall through to plain timing only if cgroup unavailable, otherwise fail
            if 'cgroup' in str(ex).lower() or 'controller' in str(ex).lower():
                pass
            else:
                raise
    cmd=['/usr/bin/time','-f','RSS_KB=%M','-o',str(pathlib.Path(cwd)/'.time.txt')]+list(args)
    t0=time.perf_counter(); p=subprocess.run(cmd,cwd=cwd,env=e,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout)
    wall=(time.perf_counter()-t0)*1000.0; rss=0
    try:
        for line in (pathlib.Path(cwd)/'.time.txt').read_text().splitlines():
            if line.startswith('RSS_KB='): rss=int(line.split('=')[1])
        (pathlib.Path(cwd)/'.time.txt').unlink()
    except Exception: pass
    return {'wall_ms':wall,'peak_rss_kib':rss,'exit_code':p.returncode,
            'stdout':p.stdout.decode(errors='replace'),'stderr':p.stderr.decode(errors='replace'),'cgroup':None}

def ensure_ok(r,label):
    if r.get('exit_code') not in (0,None):
        raise RuntimeError(f'{label} failed rc={r.get("exit_code")}\n{r.get("stdout","")[-800:]}\n{r.get("stderr","")[-1200:]}')
    return r

def result_row(r, stats=None, digest=None, output_equal=None):
    cg=r.get('cgroup') or {}
    row={'wall_ms':r.get('wall_ms'),'peak_rss_kib':r.get('peak_rss_kib'),
         'cgroup_exact_peak_bytes':cg.get('exact_memory_peak_bytes'),
         'estimated_working_set_bytes':cg.get('sampled_peak_working_set_bytes'),
         'peak_processes':cg.get('peak_processes'),'peak_threads':cg.get('peak_threads'),
         'cpu_ms':r.get('cpu_ms')}
    if stats is not None: row['template_stats']=stats
    if digest is not None: row['output']=digest
    if output_equal is not None: row['output_equal']=output_equal
    return row

def stat_summary(rows):
    out={}
    for k in ('wall_ms','peak_rss_kib','cgroup_exact_peak_bytes','estimated_working_set_bytes','cpu_ms'):
        vals=[r[k] for r in rows if r.get(k) is not None]
        if vals: out[k]={'median':statistics.median(vals),'min':min(vals),'max':max(vals),'samples':vals}
    return out

def write_config(root, template, threads=4, mode='modified', optional=True):
    (root/'.nift').mkdir(parents=True,exist_ok=True)
    cfg={'config':{'content-dir':'content/','content-ext':'.html','output-dir':'public/','output-ext':'.html',
        'default-template':template,'build-threads':threads,'incremental-mode':mode,'optional-content':optional,'minify-exts':[]}}
    (root/'.nift/config.json').write_text(json.dumps(cfg,indent=2)+'\n')

def set_engine(root, engine):
    p=root/'.nift/config.json'; c=json.loads(p.read_text())
    if engine is None: c['config'].pop('template-engine', None)
    else: c['config']['template-engine']=engine
    p.write_text(json.dumps(c,indent=2)+'\n')

def gen_simple(root,n,template,content_fn=None,ctx_fn=None,shared=False):
    if root.exists(): shutil.rmtree(root)
    for d in ('.nift','templates','templates/partials','public','content','generated/data/routes'): (root/d).mkdir(parents=True,exist_ok=True)
    write_config(root,'templates/template.html')
    (root/'templates/template.html').write_text(template)
    if shared:
        (root/'templates/partials/head.html').write_text('<!doctype html><html><head><title>$[page.title] | $[page.name]</title><meta name="x" content="$[attr_escape(page.name)]"></head><body>\n')
        (root/'templates/partials/header.html').write_text('<header><nav><a href="@path(\'p/0\')">Home</a> / <span>$[page.name]</span></nav></header>\n')
        (root/'templates/partials/section.html').write_text('$[p := "generated/data/routes/" + page.name + ".json"]$[d := inject(p)]<section>@for(it : d.items){<span>$[html_escape(it)]</span>}</section>\n')
        (root/'templates/partials/footer.html').write_text('<footer>$[title]</footer></body></html>\n')
        (root/'templates/partials/extra.html').write_text('<aside>extra for $[html_escape(page.name)]</aside>\n')
    tr=[]
    for i in range(n):
        name=f'p/{i}'
        tr.append({'name':name,'title':f'Page {i}','template':'templates/template.html'})
        content=content_fn(i) if content_fn else f'<h1>Page {i}</h1><p>Body text for page {i}.</p>\n'
        cp=root/f'content/p/{i}.html'; cp.parent.mkdir(parents=True,exist_ok=True); cp.write_text(content)
        if ctx_fn:
            p=root/f'generated/data/routes/{name}.json'; p.parent.mkdir(parents=True,exist_ok=True)
            p.write_text(json.dumps(ctx_fn(i),separators=(',',':')))
    (root/'.nift/tracked.json').write_text(json.dumps({'tracked':tr},separators=(',',':')))

def hardlink_copy(src,dst):
    if dst.exists(): shutil.rmtree(dst)
    (dst/'.nift/public').mkdir(parents=True)
    for rel in ('content','templates','generated','public'):
        if (src/rel).exists():
            subprocess.run(['cp','-al',str(src/rel),str(dst/rel)],check=True)
    for rel in ('.nift/config.json','.nift/tracked.json'):
        shutil.copy2(src/rel,dst/rel)

# Templates
T_SIMPLE='<!doctype html><html><head><title>$[title]</title></head><body><main>@content</main></body></html>\n'
T_COMPLEX='''$[p := "generated/data/routes/" + page.name + ".json"]$[d := inject(p)]
<!doctype html><html><head><title>$[html_escape(d.title)] | $[page.name]</title><meta name="description" content="$[attr_escape(d.desc)]"></head>
<body><header><h1>$[html_escape(d.title)]</h1>@if(d.mc){<span class="count">$[d.mc]</span>}</header>
@for(it : d.items){<article class="item"><span>$[html_escape(it)]</span></article>}
<section class="facts">$[html_escape(d.x)]</section>
@if(d.show){<aside>@input('templates/partials/extra.html')</aside>}else{<aside>none</aside>}
@content
</body></html>
'''
T_NESTED='''@input('templates/partials/head.html')
@input('templates/partials/header.html')
<main>
@input('templates/partials/section.html')
@content
</main>
@input('templates/partials/footer.html')
'''
T_COND='''$[p := "generated/data/routes/" + page.name + ".json"]$[d := inject(p)]
$[flag := d.show]
@if(flag){<section class="on"><h1>$[html_escape(d.title)]</h1><p>$[html_escape(d.desc)]</p></section>}else{<section class="off"><h1>$[html_escape(d.title)]</h1></section>}
@content
'''
T_LOOP='''$[p := "generated/data/routes/" + page.name + ".json"]$[d := inject(p)]
<ul>@for(it : d.items){<li>$[html_escape(it)] <em>$[d.title]</em></li>}</ul>
@content
'''
T_CONDIN='''$[p := "generated/data/routes/" + page.name + ".json"]$[d := inject(p)]
@if(d.show){@input('templates/partials/extra.html')}else{<p>none</span></p>}
<h1>$[html_escape(d.title)]</h1>
@content
'''

def ctx_basic(i,items=10,show=None,mc=1,long=False):
    return {'title':f'Record {i}','desc':f'Description for record {i}','mc':mc if i%2==0 else 0,
            'show': (i%2==0) if show is None else show,
            'items':[f'Item {i}-{j}' for j in range(items)],
            'x':'Fact line for record %d. '%i*20 + ('Long facts. '*200 if long else '')}

def make_workloads(base):
    W={}
    # simple small
    r=base/'wl_small_simple'; gen_simple(r,50,T_SIMPLE); W['small_simple']={'root':r,'pages':50,'samples':5}
    # simple larger
    r=base/'wl_simple_10000'; gen_simple(r,10000,T_SIMPLE); W['simple_10000']={'root':r,'pages':10000,'samples':3}
    # nested partials
    r=base/'wl_nested'; gen_simple(r,1000,T_NESTED,ctx_fn=lambda i: ctx_basic(i,items=5),shared=True); W['nested_partials']={'root':r,'pages':1000,'samples':3,'incremental':True}
    # conditional rendering
    r=base/'wl_cond'; gen_simple(r,2000,T_COND,ctx_fn=lambda i: ctx_basic(i,items=3,show=(i%3==0))); W['conditional_rendering']={'root':r,'pages':2000,'samples':3}
    # repeated loops
    r=base/'wl_loops'; gen_simple(r,1000,T_LOOP,ctx_fn=lambda i: ctx_basic(i,items=20)); W['repeated_loops']={'root':r,'pages':1000,'samples':3}
    # complex contexts
    r=base/'wl_complex'; gen_simple(r,2000,T_COMPLEX,ctx_fn=lambda i: ctx_basic(i,items=4),shared=True); W['complex_context']={'root':r,'pages':2000,'samples':3,'incremental':True}
    # content-heavy
    r=base/'wl_heavy'; gen_simple(r,200,T_SIMPLE,content_fn=lambda i: ('<h1>Page %d</h1>'%i)+('<p>'+('Heavy body content for page %d. '%i*200)+'</p>')*4); W['content_heavy']={'root':r,'pages':200,'samples':3}
    # conditional inputs
    r=base/'wl_condin'; gen_simple(r,1000,T_CONDIN,ctx_fn=lambda i: ctx_basic(i,items=2,show=(i%2==0)),shared=True); W['conditional_inputs']={'root':r,'pages':1000,'samples':3}
    # unadmitted template for fallback/require semantics
    r=base/'wl_unadmitted'; gen_simple(r,50,'@script{return "X"}@content\n'); W['unadmitted_script']={'root':r,'pages':50,'samples':1,'expected_refusal':True}
    return W

def make_museum(base):
    M={}
    configs=[
     ('nhm_agent','nhm_agent_tpl','nhm_agent_assets','templates/record.html','nhm_agent_sample.json'),
     ('nhm_faithful','nhm_faithful_tpl','nhm_faithful_assets','templates/record_specimen.html','nhm_faithful_sample.json'),
     ('smith_agent','smith_agent_tpl','smith_agent_assets','templates/record.html','smith_agent_sample.json'),
     ('smith_faithful','smith_faithful_tpl','smith_faithful_assets','templates/record_edanmdm.html','smith_faithful_sample.json'),
     ('mv_agent','mv_agent_tpl','mv_agent_assets','templates/record.html','mv_agent_sample.json'),
     ('mv_faithful','mv_faithful_tpl','mv_faithful_assets','templates/record_item.html','mv_faithful_sample.json'),
    ]
    N=int(os.environ.get('VM_MUSEUM_PAGES','50000'))
    for label,tplname,assetname,tplrel,samplefile in configs:
        root=base/f'museum-{label}-pristine'
        if root.exists(): shutil.rmtree(root)
        for d in ('.nift','templates','public','content','generated/data/routes'): (root/d).mkdir(parents=True,exist_ok=True)
        shutil.copytree(TPLROOT/tplname,root/'templates',dirs_exist_ok=True)
        if (TPLROOT/assetname).exists(): shutil.copytree(TPLROOT/assetname,root/'public/assets',dirs_exist_ok=True)
        sample=json.loads((TPLROOT/samplefile).read_text())
        write_config(root,tplrel)
        tr=[]
        base_ctx=root/'generated/data/routes'
        for i in range(N):
            name=f'item/{i:06d}'
            tr.append({'name':name,'title':f'Title {i}','template':tplrel})
            ctx=dict(sample)
            ctx['t']=f'Title {i}'; ctx['title']=f'Title {i}'; ctx['id']=name; ctx['url']='/'+name; ctx['rid']=f'ID{i:06d}'; ctx['name']=name
            for k in ('heading','th','title_html'):
                if k in ctx: ctx[k]=f'Title {i}'
            p=base_ctx/name; p=p.with_suffix('.json'); p.parent.mkdir(parents=True,exist_ok=True)
            p.write_text(json.dumps(ctx,separators=(',',':')))
        (root/'.nift/tracked.json').write_text(json.dumps({'tracked':tr},separators=(',',':')))
        M[label]={'pristine':root,'pages':N,'samples':2,'tplrel':tplrel}
    return M

def bench_wl(base,name,spec,out):
    root_src=spec['root']; routes=spec['samples']
    entry={'pages':spec['pages'],'runs':{}}
    digests={}
    for kind,engine in (('legacy','legacy'),('vm','vm')):
        runs=[]; stats_last=None; digest_last=None
        for rnd in range(routes):
            rdir=base/f'run-{name}-{kind}-{rnd}'
            hardlink_copy(root_src,rdir)
            set_engine(rdir,engine)
            # clean output/cache before each full run (retain fixture + assets)
            for p in list((rdir/'public').glob('*.html'))+list((rdir/'public').glob('p'))+list((rdir/'public').glob('item')):
                if p.is_dir(): shutil.rmtree(p)
                else: p.unlink()
            if (rdir/'.nift/public').exists(): shutil.rmtree(rdir/'.nift/public')
            env={'NIFT_INFO_PACK_THRESHOLD':'20000','NIFT_VM':'0'}
            stats_path=rdir/'.vmstats.jsonl'
            env.pop('NIFT_VM_TEMPLATES',None)
            if engine=='vm': env['NIFT_TEMPLATE_STATS']=str(stats_path)
            r=run_build([str(BIN),'build','--all'],rdir,env=env,label=f'vm-{name}-{kind}')
            if r.get('exit_code') not in (0,None):
                runs.append({'exit_code':r.get('exit_code'),'error':(r.get('stderr') or '')[-1200:],'stdout':(r.get('stdout') or '')[-400:]})
                break
            st=parse_stats(stats_path) if engine=='vm' else None
            dig=sha_tree(rdir)
            runs.append(result_row(r,st,dig))
            stats_last=st; digest_last=dig
            shutil.rmtree(rdir)
        entry['runs'][kind]={'samples':runs,'config_template_engine':engine}
        if any('wall_ms' in x and x['wall_ms'] is not None for x in runs):
            entry['runs'][kind].update(stat_summary([x for x in runs if x.get('wall_ms') is not None]))
        if digest_last: digests[kind]=digest_last
    entry['output_equal_legacy_vm']=(digests.get('legacy')==digests.get('vm')) if ('legacy' in digests and 'vm' in digests) else None
    out[name]=entry
    print('DONE',name,json.dumps({k:(v.get('median') if isinstance(v,dict) else v) for k,v in entry['runs'].items()}),flush=True)

def bench_crossover(base,out):
    sizes=[10,50,100,250,500,1000,2500,5000,10000,25000,50000]
    rows=[]
    for n in sizes:
        src=base/f'co-{n}'
        gen_simple(src,n,T_COMPLEX,ctx_fn=lambda i: ctx_basic(i,items=6),shared=True)
        runs=3 if n<=1000 else 2
        row={'pages':n,'runs':{}}
        digs={}
        for kind,engine in (('legacy','legacy'),('vm','vm')):
            samples=[]; st_last=None; dig=None
            for rnd in range(runs):
                rdir=base/f'co-run-{n}-{kind}-{rnd}'; hardlink_copy(src,rdir)
                set_engine(rdir,engine)
                if (rdir/'public/p').exists(): shutil.rmtree(rdir/'public/p')
                if (rdir/'.nift/public').exists(): shutil.rmtree(rdir/'.nift/public')
                env={'NIFT_INFO_PACK_THRESHOLD':'20000','NIFT_VM':'0','NIFT_VM_TEMPLATES':''}
                env.pop('NIFT_VM_TEMPLATES',None)
                sp=rdir/'.vmstats.jsonl'
                if engine=='vm': env['NIFT_TEMPLATE_STATS']=str(sp)
                r=ensure_ok(run_build([str(BIN),'build','--all'],rdir,env=env,label=f'co-{n}-{kind}'),f'crossover {n} {kind}')
                samples.append(result_row(r,parse_stats(sp) if engine=='vm' else None))
                # digest only once for correctness at <=5000 (avoid expensive hashing large)
                if rnd==0 and n<=5000: dig=sha_tree(rdir)
                shutil.rmtree(rdir)
            row['runs'][kind]={'samples':samples}; row['runs'][kind].update(stat_summary(samples))
            if dig: digs[kind]=dig
        if 'legacy' in digs and 'vm' in digs: row['output_equal']=digs['legacy']==digs['vm']
        if 'legacy' in row['runs'] and 'vm' in row['runs']:
            lm=row['runs']['legacy'].get('wall_ms',{}).get('median'); vm=row['runs']['vm'].get('wall_ms',{}).get('median')
            if lm and vm: row['vm_speedup_ratio']=lm/vm; row['change_pct']=(vm-lm)/lm*100
        rows.append(row)
        print('CROSSOVER',n,row.get('vm_speedup_ratio'),row.get('change_pct'),flush=True)
        shutil.rmtree(src)
    out['crossover']={'sizes':sizes,'rows':rows}

def bench_museum_incremental(base,label,spec,out,m_in,vm_stats):
    # use two copies of a 50000-page (or configured) project; run incremental/targeted after mutating one page JSON
    root_src=spec['pristine']; tplrel=spec['tplrel']; pages=spec['pages']
    res={'pages':pages,'incremental':{},'targeted':{},'shared_template':{}}
    for kind,engine in (('legacy','legacy'),('vm','vm')):
        rdir=base/f'mus-{label}-{kind}'
        hardlink_copy(root_src,rdir)
        set_engine(rdir,engine)
        env={'NIFT_INFO_PACK_THRESHOLD':'20000','NIFT_VM':'0'}
        env.pop('NIFT_VM_TEMPLATES',None)
        r=ensure_ok(run_build([str(BIN),'build','--all'],rdir,env=env,label=f'mus-full-{label}-{kind}'),'museum full')
        res.setdefault('full',{})[kind]=result_row(r)
        target_name='item/000001'; jp=rdir/f'generated/data/routes/{target_name}.json'
        orig=jp.read_text()
        inc=[]; tar=[]
        for rnd in range(3):
            if rnd%2==1:
                obj=json.loads(orig); obj['t']=obj.get('t','')+' EDIT'; obj['title']=obj.get('title','')+' EDIT'
                if 'heading' in obj: obj['heading']=str(obj['heading'])+' EDIT'
                if 'th' in obj: obj['th']=str(obj['th'])+' EDIT'
                if 'title_html' in obj: obj['title_html']=str(obj['title_html'])+' EDIT'
                txt=json.dumps(obj,separators=(',',':'))
            else:
                txt=orig
            tmp=jp.with_suffix('.tmp'); tmp.write_text(txt); os.replace(tmp,jp)
            rr=ensure_ok(run_build([str(BIN),'build'],rdir,env=env,label=f'mus-inc-{label}-{kind}'),'museum inc')
            inc.append(result_row(rr))
            rr2=ensure_ok(run_build([str(BIN),'build',target_name],rdir,env=env,label=f'mus-tar-{label}-{kind}'),'museum tar')
            tar.append(result_row(rr2))
        # restore JSON to baseline before shared-template change
        jp.write_text(orig)
        ensure_ok(run_build([str(BIN),'build'],rdir,env=env,label=f'mus-restore-{label}-{kind}'),'museum restore')
        tp=rdir/tplrel; tpl_orig=tp.read_text()
        tp.write_text(tpl_orig+'<!--shared-template-marker-->')
        rs=ensure_ok(run_build([str(BIN),'build'],rdir,env=env,label=f'mus-shared-{label}-{kind}'),'museum shared')
        shared_dig=sha_tree(rdir)
        res['shared_template'][kind]=result_row(rs,digest=shared_dig)
        tp.write_text(tpl_orig)
        res['incremental'][kind]={'samples':inc}; res['incremental'][kind].update(stat_summary(inc))
        res['targeted'][kind]={'samples':tar}; res['targeted'][kind].update(stat_summary(tar))
        res.setdefault('digest',{})[kind]=sha_tree(rdir)
        shutil.rmtree(rdir)
    res['output_equal']=res['digest'].get('legacy')==res['digest'].get('vm')
    res['shared_template_output_equal']=res.get('shared_template',{}).get('legacy',{}).get('output',{}).get('sha256')==res.get('shared_template',{}).get('vm',{}).get('output',{}).get('sha256')
    res['outputs_equal_digest']=res.get('digest',{}).get('legacy')==res.get('digest',{}).get('vm')
    out[f'museum_{label}_incremental']=res

def bench_config_semantics(base):
    """Verify documented project-level template-engine values and env precedence."""
    rows=[]
    def gen(root, unadmitted=False):
        if root.exists(): shutil.rmtree(root)
        for d in ('.nift','templates','public','content/p'): (root/d).mkdir(parents=True,exist_ok=True)
        cfg={'content-dir':'content/','content-ext':'.html','output-dir':'public/','output-ext':'.html','default-template':'templates/template.html','build-threads':4,'incremental-mode':'modified','optional-content':True}
        (root/'.nift/config.json').write_text(json.dumps({'config':cfg}))
        tpl='@script{return "X"}@content\n' if unadmitted else T_SIMPLE
        (root/'templates/template.html').write_text(tpl)
        (root/'content/p/0.html').write_text('<p>Body</p>\n')
        (root/'.nift/tracked.json').write_text(json.dumps({'tracked':[{'name':'p/0','title':'T0','template':'templates/template.html'}]}))
    cases=[
        ('default_unadmitted',None,None,False,'fallback legacy default'),
        ('config_legacy', 'legacy',None,False,'legacy'),
        ('config_vm_fallback','vm',None,False,'vm fallback'),
        ('config_vm_strict','vm-strict',None,False,'vm strict'),
        ('config_vm_strict_unadmitted','vm-strict',None,True,'vm strict'),
        ('config_invalid','bogus',None,False,'invalid config'),
        ('env_1_over_config_legacy','legacy','1',False,'env strict overrides legacy'),
        ('env_require_over_config_legacy','legacy','require',False,'env strict overrides legacy'),
        ('env_fallback_over_config_legacy','legacy','fallback',False,'env fallback overrides legacy'),
        ('env_0_over_config_vm','vm','0',False,'env legacy overrides vm'),
        ('env_0_over_config_vm_strict','vm-strict','0',False,'env legacy overrides vm-strict'),
        ('env_fallback_unadmitted','legacy','fallback',True,'env fallback renders legacy'),
        ('env_require_unadmitted','legacy','require',True,'env strict refuses'),
    ]
    for idx,(name,cval,envval,unadmitted,expect) in enumerate(cases):
        root=base/f'semantics-{idx}'
        gen(root,unadmitted=unadmitted)
        if cval is not None: set_engine(root,cval)
        env={'NIFT_INFO_PACK_THRESHOLD':'20000','NIFT_VM':'0'}
        env.pop('NIFT_VM_TEMPLATES',None)
        stats=root/'.vmstats.jsonl'
        if envval is not None:
            env['NIFT_VM_TEMPLATES']=envval; env['NIFT_TEMPLATE_STATS']=str(stats)
        elif cval in ('vm','vm-strict'):
            env['NIFT_TEMPLATE_STATS']=str(stats)
        r=run_build([str(BIN),'build','--all'],root,env=env,label='semantics-'+name,timeout=120)
        st=parse_stats(stats) if stats.exists() and (envval is not None or cval in ('vm','vm-strict')) else None
        out=(root/'public/p/0.html')
        rows.append({'name':name,'config_template_engine':cval,'env_NIFT_VM_TEMPLATES':envval,'unadmitted_template':unadmitted,'expectation':expect,
                     'exit_code':r.get('exit_code'),'stdout_tail':(r.get('stdout') or '')[-300:],'stderr_tail':(r.get('stderr') or '')[-500:],
                     'output_exists':out.exists(),'has_marker':'X' in out.read_text() if out.exists() else False,
                     'vm_pages':(st or {}).get('vm_pages'),'fallback_pages':(st or {}).get('fallback_pages'),'reasons':(st or {}).get('reasons')})
        shutil.rmtree(root)
    return rows

def main():
    global BASE,TPLROOT
    ap=argparse.ArgumentParser(); ap.add_argument('--base',default=str(BASE)); ap.add_argument('--museum-pages',type=int,default=50000)
    ap.add_argument('--skip-crossover',action='store_true'); ap.add_argument('--skip-museum',action='store_true')
    a=ap.parse_args()
    BASE=pathlib.Path(a.base); TPLROOT=BASE/'vmtpl'
    BASE.mkdir(parents=True,exist_ok=True)
    import tarfile
    if not TPLROOT.exists():
        if (BASE/'vmtpl.tgz').exists():
            with tarfile.open(BASE/'vmtpl.tgz') as t: t.extractall(BASE,filter='data')
        elif pathlib.Path('/root/in/vmtpl.tgz').exists():
            with tarfile.open('/root/in/vmtpl.tgz') as t: t.extractall(BASE,filter='data')
    out={}
    out['config_semantics']=bench_config_semantics(BASE)
    W=make_workloads(BASE)
    for name,spec in W.items():
        bench_wl(BASE,name,spec,out)
    if not a.skip_museum:
        M=make_museum(BASE)
        for label,spec in M.items():
            bench_wl(BASE,'museum_'+label,{'root':spec['pristine'],'pages':spec['pages'],'samples':spec['samples']},out)
            bench_museum_incremental(BASE,label,spec,out,label,None)
            shutil.rmtree(spec['pristine'])
    if not a.skip_crossover:
        bench_crossover(BASE,out)
    (BASE/'vm_bench_results.json').write_text(json.dumps(out,indent=2)+'\n')
    print('WROTE',BASE/'vm_bench_results.json',flush=True)

if __name__=='__main__': main()
