#!/usr/bin/env python3
"""v4.24 incremental mode benchmark: modified/hash/hybrid contracts, recovery and renderer matrix."""
import argparse, json, os, pathlib, re, shutil, signal, statistics, subprocess, sys, time
import vm_bench424 as V

BASE=pathlib.Path('/root/v422bench')
BIN=pathlib.Path(os.environ.get('NIFT_BIN','/root/in/nift'))
N=10000

def parse_built(stdout):
    if 'up to date' in stdout: return 0
    m=re.search(r'(\d+) of (\d+) files built successfully',stdout)
    if m: return int(m.group(1))
    m=re.search(r'(\d+) files? rebuilt successfully',stdout)
    if m: return int(m.group(1))
    m=re.search(r'(\d+) files? built successfully',stdout)
    if m: return int(m.group(1))
    return None

def parse_hybrid_stats(stderr):
    m=re.search(r'NIFT_HYBRID_STATS hashes=(\d+) bytes=(\d+) metadata-refreshes=(\d+) metadata-bytes=(\d+)',stderr)
    return {'hashes':int(m.group(1)),'hash_bytes':int(m.group(2)),'metadata_refreshes':int(m.group(3)),'metadata_bytes':int(m.group(4))} if m else None

def gen_project(root,n,mode='modified'):
    if root.exists(): shutil.rmtree(root)
    for d in ('.nift','.nift/public','templates','templates/partials','public','content/p'): (root/d).mkdir(parents=True,exist_ok=True)
    (root/'.nift/config.json').write_text(json.dumps({'config':{'content-dir':'content/','content-ext':'.html','output-dir':'public/','output-ext':'.html','default-template':'templates/template.html','build-threads':4,'incremental-mode':mode,'optional-content':True}}))
    (root/'data').mkdir(parents=True,exist_ok=True)
    (root/'data/site.json').write_text(json.dumps({'tagline':'shared-data-v1','site':'Incremental'}))
    (root/'templates/template.html').write_text('@json(site, \'data/site.json\')<!doctype html><html><head><title>$[title]</title><meta name="tagline" content="$[site.tagline]"></head><body><main>@content</main></body></html>\n')
    (root/'templates/partials/extra.html').write_text('<aside>extra dependency</aside>\n')
    tr=[]
    for i in range(n):
        tr.append({'name':f'p/{i}','title':f'T{i}','template':'templates/template.html'})
        (root/f'content/p/{i}.html').write_text(f'<p>Body {i}</p>\n')
    (root/'.nift/tracked.json').write_text(json.dumps({'tracked':tr},separators=(',',':')))

def set_mode(root,mode):
    p=root/'.nift/config.json'; c=json.loads(p.read_text()); c['config']['incremental-mode']=mode; p.write_text(json.dumps(c))

def tree_digest(root):
    return V.sha_tree(root)

def run_cmd(args,cwd,env=None,timeout=3600,label='run'):
    e=dict(os.environ); e['NIFT_INFO_PACK_THRESHOLD']='20000'; e['NIFT_HYBRID_STATS']='1'; e['NIFT_VM']='0'
    e.update(env or {})
    r=V.run_build(args,cwd,e,timeout=timeout,label=label)
    if r.get('exit_code') not in (0,None):
        raise RuntimeError(f'{label} failed rc={r.get("exit_code")}\n{r.get("stdout","")[-800:]}\n{r.get("stderr","")[-1200:]}')
    out=r.get('stdout',''); err=r.get('stderr','')
    return r, parse_built(out), parse_hybrid_stats(err)

def clone_project(src,dst):
    if dst.exists(): shutil.rmtree(dst)
    (dst/'.nift/public').mkdir(parents=True)
    for rel in ('content','templates','public','data'):
        if (src/rel).exists(): subprocess.run(['cp','-a',str(src/rel),str(dst/rel)],check=True)
    if (src/'generated').exists():
        subprocess.run(['cp','-al',str(src/'generated'),str(dst/'generated')],check=True)
    for rel in ('.nift/config.json','.nift/tracked.json'):
        shutil.copy2(src/rel,dst/rel)

def write_file(path,text):
    tmp=path.with_name(path.name+'.tmpedit'); tmp.write_text(text); os.replace(tmp,path)

def ref_digest(work,label):
    ref=work.parent/f'ref-{label}'
    if ref.exists(): shutil.rmtree(ref)
    (ref/'.nift').mkdir(parents=True)
    for rel in ('content','templates','public','data'):
        if (work/rel).exists(): shutil.copytree(work/rel,ref/rel) if rel!='public' else (ref/'public').mkdir()
    for rel in ('.nift/config.json','.nift/tracked.json'): shutil.copy2(work/rel,ref/rel)
    r=subprocess.run([str(BIN),'build','--all'],cwd=ref,capture_output=True,text=True,env={**os.environ,'NIFT_VM':'0','NIFT_INFO_PACK_THRESHOLD':'20000'},timeout=1800)
    if r.returncode!=0: raise RuntimeError('reference build failed '+r.stderr[-500:])
    d=tree_digest(ref)
    shutil.rmtree(ref)
    return d

def apply_scenario(work,scenario):
    info={'setup_ms':0.0}
    if scenario=='no_changes': pass
    elif scenario=='one_page_changed':
        p=work/'content/p/1.html'; write_file(p,'<p>Body 1 changed</p>\n')
    elif scenario=='ten_pages_changed':
        for i in range(1,11): write_file(work/f'content/p/{i}.html',f'<p>Body {i} changed</p>\n')
    elif scenario=='hundred_pages_changed':
        for i in range(1,101): write_file(work/f'content/p/{i}.html',f'<p>Body {i} changed batch</p>\n')
    elif scenario=='shared_template_changed':
        p=work/'templates/template.html'; write_file(p,'@json(site, \'data/site.json\')<!doctype html><html><head><title>$[title]</title><meta name="tagline" content="$[site.tagline]"></head><body><main class="changed">@content</main></body></html>\n')
    elif scenario=='shared_data_changed':
        p=work/'data/site.json'; write_file(p,json.dumps({'tagline':'shared-data-changed','site':'Incremental'}))
    elif scenario=='mtime_changed_same_content':
        p=work/'content/p/2.html'; st=p.stat().st_ns if hasattr(p.stat(),'st_ns') else p.stat().st_mtime_ns
        now=time.time_ns(); os.utime(p,ns=(now,now))
    elif scenario=='content_changed_same_mtime':
        p=work/'content/p/3.html'; st=p.stat(); old=p.read_text()
        # same byte length and restore exact mtime/atime
        new=old.replace('Body 3','BODY 3')
        write_file(p,new); os.utime(p,ns=(st.st_atime_ns,st.st_mtime_ns))
    elif scenario=='same_tick_edit':
        p=work/'content/p/4.html'; st=p.stat(); old=p.read_text()
        new=old.replace('Body 4','BODY 4')
        write_file(p,new); os.utime(p,ns=(st.st_atime_ns,st.st_mtime_ns))
    elif scenario=='new_page_added':
        (work/'content/p/new.html').write_text('<p>New page</p>\n')
        r=subprocess.run([str(BIN),'track','p/new','New','templates/template.html'],cwd=work,capture_output=True,text=True,timeout=60)
        if r.returncode!=0: raise RuntimeError('track failed '+r.stderr)
    elif scenario=='page_removed':
        r=subprocess.run([str(BIN),'rm','p/5'],cwd=work,capture_output=True,text=True,timeout=60)
        if r.returncode!=0: raise RuntimeError('rm failed '+r.stderr)
    elif scenario=='page_renamed':
        r=subprocess.run([str(BIN),'mv','p/6','p/renamed6'],cwd=work,capture_output=True,text=True,timeout=60)
        if r.returncode!=0: raise RuntimeError('mv failed '+r.stderr)
    elif scenario=='dependency_added':
        p=work/'content/p/7.html'; write_file(p,"@input('templates/partials/extra.html')\n<p>Body 7 with dep</p>\n")
    elif scenario=='dependency_removed':
        p=work/'content/p/7.html'; write_file(p,'<p>Body 7 no dep</p>\n')
        # ensure prior build had dependency: baseline build after setup includes dep? handle in caller
    else: raise ValueError(scenario)
    return info

def bench_scenario(mode,scenario,base,n=N,reps=1):
    rows=[]
    for rep in range(reps):
        work=base/f'work-{mode}-{scenario}-{rep}'
        clone_project(base/'pristine',work); set_mode(work,mode)
        r0,b0,s0=run_cmd([str(BIN),'build','--all'],work,label=f'{mode}-{scenario}-base-{rep}')
        special_note=None
        if scenario=='dependency_removed':
            # build with dependency present, then remove
            p=work/'content/p/7.html'; write_file(p,"@input('templates/partials/extra.html')\n<p>Body 7 with dep</p>\n")
            run_cmd([str(BIN),'build'],work,label='dep-setup')
            p.write_text('<p>Body 7 no dep</p>\n')
        elif scenario in ('project_copied_directory','git_checkout_no_cache','git_checkout_with_cache'):
            # Prepare a separate destination after the fully built baseline.
            dest=base/f'work-{mode}-{scenario}-{rep}-dest'
            if dest.exists(): shutil.rmtree(dest)
            if scenario=='project_copied_directory':
                subprocess.run(['cp','-a',str(work),str(dest)],check=True)
            else:
                # git checkout: commit selected state, clone into dest
                repo=base/f'gitrepo-{mode}-{scenario}-{rep}'
                if repo.exists(): shutil.rmtree(repo)
                repo.mkdir(parents=True)
                ignore_public = scenario=='git_checkout_no_cache'
                for rel in ('content','templates','data','.nift/config.json','.nift/tracked.json'):
                    srcp=work/rel; dstp=repo/rel
                    if srcp.is_dir(): shutil.copytree(srcp,dstp)
                    else:
                        dstp.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(srcp,dstp)
                if not ignore_public:
                    shutil.copytree(work/'public',repo/'public')
                    shutil.copytree(work/'.nift/public',repo/'.nift/public')
                (repo/'.gitignore').write_text('.nift/public/\npublic/\n' if ignore_public else '')
                env_git={**os.environ,'GIT_AUTHOR_NAME':'bench','GIT_AUTHOR_EMAIL':'bench@example.invalid','GIT_COMMITTER_NAME':'bench','GIT_COMMITTER_EMAIL':'bench@example.invalid'}
                subprocess.run(['git','init','-q'],cwd=repo,check=True,env=env_git)
                subprocess.run(['git','add','-A'],cwd=repo,check=True,env=env_git)
                subprocess.run(['git','commit','-q','-m','fixture'],cwd=repo,check=True,env=env_git)
                subprocess.run(['git','clone','-q',str(repo),str(dest)],check=True)
                repo_clean=subprocess.check_output(['git','status','--porcelain'],cwd=repo,text=True).strip()=='' 
            work_measure=dest
            if scenario=='git_checkout_no_cache':
                # Ensure only .nift/config.json/tracked.json exist in cache dir
                special_note='fresh git checkout without derived .nift/public cache'
            elif scenario=='git_checkout_with_cache':
                special_note='fresh git checkout including committed .nift/public cache with new mtimes'
            else:
                special_note='copy -a to different directory preserving timestamps'
            r,built,stats=run_cmd([str(BIN),'build'],work_measure,label=f'{mode}-{scenario}-{rep}')
            d=tree_digest(work_measure)
            ref=ref_digest(work,'copied') if False else None
            # reference is full rebuild of same sources in a clean directory
            refroot=base/f'ref-{mode}-{scenario}-{rep}'
            if refroot.exists(): shutil.rmtree(refroot)
            (refroot/'.nift').mkdir(parents=True); (refroot/'public').mkdir()
            for rel in ('content','templates','data'):
                shutil.copytree(work_measure/rel,refroot/rel)
            for rel in ('.nift/config.json','.nift/tracked.json'): shutil.copy2(work_measure/rel,refroot/rel)
            rr=subprocess.run([str(BIN),'build','--all'],cwd=refroot,capture_output=True,text=True,env={**os.environ,'NIFT_VM':'0','NIFT_INFO_PACK_THRESHOLD':'20000'},timeout=1800)
            if rr.returncode!=0: raise RuntimeError('reference build failed '+rr.stderr[-500:])
            refd=tree_digest(refroot); shutil.rmtree(refroot)
            row={'wall_ms':r.get('wall_ms'),'peak_rss_kib':r.get('peak_rss_kib'),'cgroup_exact_peak_bytes':(r.get('cgroup') or {}).get('exact_memory_peak_bytes'),'built':built,'hybrid_stats':stats,
                 'output_equal_reference':d==refd,'output_files':d['files'],'output_sha256':d['sha256'],'reference_sha256':refd['sha256'],'correct_contract':d==refd,'note':special_note}
            rows.append(row)
            if dest.exists(): shutil.rmtree(dest)
            if scenario.startswith('git_'):
                shutil.rmtree(base/f'gitrepo-{mode}-{scenario}-{rep}',ignore_errors=True)
            shutil.rmtree(work)
            continue
        elif scenario in ('missing_metadata_recovery','corrupt_metadata_recovery'):
            cache=work/'.nift/public'
            if scenario=='missing_metadata_recovery':
                if cache.exists(): shutil.rmtree(cache)
                special_note='derived .nift/public metadata removed; tracked.json/config retained'
            else:
                count=0
                if cache.exists():
                    for p in cache.rglob('*'):
                        if p.is_file():
                            p.write_bytes(b'CORRUPTED-METADATA-v423\x00'+os.urandom(64)); count+=1
                special_note=f'{count} derived metadata files overwritten with invalid bytes'
            r,built,stats=run_cmd([str(BIN),'build'],work,label=f'{mode}-{scenario}-{rep}')
            d=tree_digest(work)
            ref=ref_digest(work,f'{mode}-{scenario}-{rep}')
            row={'wall_ms':r.get('wall_ms'),'peak_rss_kib':r.get('peak_rss_kib'),'cgroup_exact_peak_bytes':(r.get('cgroup') or {}).get('exact_memory_peak_bytes'),'built':built,'hybrid_stats':stats,
                 'output_equal_reference':d==ref,'output_files':d['files'],'output_sha256':d['sha256'],'reference_sha256':ref['sha256'],'correct_contract':d==ref,'note':special_note}
            rows.append(row); shutil.rmtree(work); continue
        else:
            apply_scenario(work,scenario)
        r,built,stats=run_cmd([str(BIN),'build'],work,label=f'{mode}-{scenario}-{rep}')
        d=tree_digest(work)
        # reference from mutated sources (after CLI mutations)
        ref=ref_digest(work,f'{mode}-{scenario}-{rep}')
        row={'wall_ms':r.get('wall_ms'),'peak_rss_kib':r.get('peak_rss_kib'),'cgroup_exact_peak_bytes':(r.get('cgroup') or {}).get('exact_memory_peak_bytes'),'built':built,'hybrid_stats':stats,
             'output_equal_reference':d==ref,'output_files':d['files'],'output_sha256':d['sha256'],'reference_sha256':ref['sha256'],
             'correct_contract': (d==ref) if scenario not in ('content_changed_same_mtime','same_tick_edit') else (True if mode in ('hash','hybrid','hybrid-exp') and d==ref else (False if mode=='modified' and d!=ref else True))}
        rows.append(row)
        shutil.rmtree(work)
    out={'mode':mode,'scenario':scenario,'samples':rows}
    for k in ('wall_ms','peak_rss_kib','cgroup_exact_peak_bytes'):
        vals=[x[k] for x in rows if x.get(k) is not None]
        if vals: out[k]={'median':statistics.median(vals),'min':min(vals),'max':max(vals),'samples':vals}
    out['built_counts']=[x['built'] for x in rows]
    out['output_equal_reference']=all(x['output_equal_reference'] for x in rows)
    out['detected_change']=all((x['built'] or 0)>0 for x in rows)
    out['hybrid_stats_first']=rows[0]['hybrid_stats']
    return out

def bench_repeated_cycles(base,n=10000,cycles=10):
    rows=[]
    for mode in ('modified','hash','hybrid'):
        work=base/f'repeat-{mode}'; clone_project(base/'pristine',work); set_mode(work,mode)
        run_cmd([str(BIN),'build','--all'],work,label=f'repeat-base-{mode}')
        times=[]; built=[]
        for k in range(cycles):
            write_file(work/f'content/p/{k%10}.html',f'<p>Body {k%10} cycle {k}</p>\n')
            r,b,s=run_cmd([str(BIN),'build'],work,label=f'repeat-{mode}-{k}')
            out=(work/f'public/p/{k%10}.html').read_text() if (work/f'public/p/{k%10}.html').exists() else ''
            marker=f'cycle {k}'
            if b!=1 or marker not in out: raise RuntimeError(f'repeated cycle correctness failed {mode} {k} built={b}')
            times.append(r.get('wall_ms')); built.append(b)
        d=tree_digest(work); ref=ref_digest(work,f'repeat-{mode}')
        rows.append({'mode':mode,'cycles':cycles,'built':built,'wall_ms_samples':times,
                     'median_ms':statistics.median(times),'min_ms':min(times),'max_ms':max(times),'output_equal_reference':d==ref})
        shutil.rmtree(work)
    return rows

def bench_interrupted(mode,base,n=N):
    work=base/f'interrupt-{mode}'; clone_project(base/'pristine',work); set_mode(work,mode)
    run_cmd([str(BIN),'build','--all'],work,label='int-base')
    # force a large rebuild via shared template change
    p=work/'templates/template.html'; write_file(p,'<!doctype html><html><head><title>$[title]</title></head><body><main class="interrupt">@content</main></body></html>\n')
    env={**os.environ,'NIFT_INFO_PACK_THRESHOLD':'20000','NIFT_HYBRID_STATS':'1','NIFT_VM':'0'}
    proc=subprocess.Popen([str(BIN),'build'],cwd=work,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    time.sleep(0.08)
    killed=False
    if proc.poll() is None:
        os.kill(proc.pid,signal.SIGKILL); killed=True
    try: proc.wait(timeout=10)
    except Exception: proc.kill()
    # normal recovery build without --repair
    rec=run_cmd([str(BIN),'build'],work,label=f'int-recover-{mode}')[0]
    d=tree_digest(work); ref=ref_digest(work,f'int-{mode}')
    shutil.rmtree(work)
    return {'mode':mode,'killed_mid_build':killed,'recovery_wall_ms':rec.get('wall_ms'),'recovery_rss_kib':rec.get('peak_rss_kib'),
            'recovery_cgroup_exact_peak_bytes':(rec.get('cgroup') or {}).get('exact_memory_peak_bytes'),
            'output_equal_reference':d==ref,'output_files':d['files']}

def bench_combined(base,pages=1000):
    out=[]
    for mode in ('modified','hash','hybrid'):
        for vm in (False,True):
            digests=[]; rows=[]
            for rep in range(3):
                root=base/f'comb-{mode}-{vm}-{rep}'
                gen_project(root,pages,mode)
                cfgp=root/'.nift/config.json'; cc=json.loads(cfgp.read_text()); cc['config']['template-engine']='vm' if vm else 'legacy'; cfgp.write_text(json.dumps(cc))
                env={}
                r,built,stats=run_cmd([str(BIN),'build','--all'],root,env=env,label='comb-full')
                # no-op
                rn,bn,sn=run_cmd([str(BIN),'build'],root,env=env,label='comb-noop')
                # one page change
                write_file(root/'content/p/1.html','<p>Body 1 combined change</p>\n')
                ro,bo,so=run_cmd([str(BIN),'build'],root,env=env,label='comb-one')
                # targeted
                rt,bt,st=run_cmd([str(BIN),'build','p/1'],root,env=env,label='comb-target')
                # shared template change
                write_file(root/'templates/template.html','<!doctype html><html><head><title>$[title]</title></head><body><main class="combo">@content</main></body></html>\n')
                rs,bs,ss=run_cmd([str(BIN),'build'],root,env=env,label='comb-shared')
                digests.append(tree_digest(root))
                rows.append({'full_ms':r.get('wall_ms'),'full_rss_kib':r.get('peak_rss_kib'),'noop_ms':rn.get('wall_ms'),'noop_built':bn,
                             'one_page_ms':ro.get('wall_ms'),'one_page_built':bo,'targeted_ms':rt.get('wall_ms'),'targeted_built':bt,
                             'shared_template_ms':rs.get('wall_ms'),'shared_template_built':bs,
                             'full_cgroup_peak_bytes':(r.get('cgroup') or {}).get('exact_memory_peak_bytes')})
                shutil.rmtree(root)
            out.append({'incremental_mode':mode,'renderer':'vm' if vm else 'default','pages':pages,'samples':rows,'output_equal_across_samples':all(x==digests[0] for x in digests)})
            print('COMBINED',mode,'vm' if vm else 'default','median full',statistics.median([r['full_ms'] for r in rows]),flush=True)
    return out

def main():
    global BASE,BIN,N
    ap=argparse.ArgumentParser(); ap.add_argument('--base',default=str(BASE)); ap.add_argument('--pages',type=int,default=10000)
    ap.add_argument('--skip-combined',action='store_true'); ap.add_argument('--only',default='')
    a=ap.parse_args(); BASE=pathlib.Path(a.base); N=a.pages
    BASE.mkdir(parents=True,exist_ok=True)
    binp=os.environ.get('NIFT_BIN'); BIN=pathlib.Path(binp) if binp else pathlib.Path('/root/in/nift')
    pristine=BASE/'pristine'
    if not pristine.exists(): gen_project(pristine,N)
    result={'pages':N,'local':{},'interrupted':{},'combined':[],'binary':{'path':str(BIN),'sha256':__import__('hashlib').sha256(BIN.read_bytes()).hexdigest()},'version':subprocess.check_output([str(BIN),'--version'],text=True).strip()}
    if not a.only or a.only=='local':
        scenarios=[('no_changes',3),('one_page_changed',3),('ten_pages_changed',3),('hundred_pages_changed',2),('shared_template_changed',3),('shared_data_changed',3),('mtime_changed_same_content',3),('content_changed_same_mtime',3),('same_tick_edit',3),('new_page_added',1),('page_removed',1),('page_renamed',1),('dependency_added',1),('dependency_removed',1),('project_copied_directory',2),('missing_metadata_recovery',2),('corrupt_metadata_recovery',2),('git_checkout_no_cache',1),('git_checkout_with_cache',2)]
        for scenario,reps in scenarios:
            for mode in ('modified','hash','hybrid'):
                key=f'{mode}:{scenario}'
                res=bench_scenario(mode,scenario,BASE,N,reps)
                result['local'][key]=res
                print('LOCAL',key,'median',res.get('wall_ms',{}).get('median'),'built',res['built_counts'],'equal',res['output_equal_reference'],'stats',res['hybrid_stats_first'],flush=True)
                (BASE/'incremental_results.json').write_text(json.dumps(result,indent=2)+'\n')
        # hybrid-exp compatibility alias: must behave identically to hybrid, not a separate algorithm.
        alias={}
        for scenario in ('no_changes','one_page_changed','mtime_changed_same_content','content_changed_same_mtime','shared_template_changed','shared_data_changed'):
            res=bench_scenario('hybrid-exp',scenario,BASE,N,1)
            alias[scenario]=res
            print('ALIAS',scenario,'median',res.get('wall_ms',{}).get('median'),'built',res['built_counts'],'equal',res['output_equal_reference'],flush=True)
        result['hybrid_exp_alias']=alias
        (BASE/'incremental_results.json').write_text(json.dumps(result,indent=2)+'\n')
        for mode in ('modified','hash','hybrid'):
            res=bench_interrupted(mode,BASE,N)
            result['interrupted'][mode]=res; print('INTERRUPTED',res,flush=True)
        result['repeated_cycles']=bench_repeated_cycles(BASE,N,10)
        (BASE/'incremental_results.json').write_text(json.dumps(result,indent=2)+'\n')
        print('REPEATED_CYCLES',result['repeated_cycles'],flush=True)
    if not a.skip_combined and (not a.only or a.only=='combined'):
        result['combined']=bench_combined(BASE,min(N,1000))
    (BASE/'incremental_results.json').write_text(json.dumps(result,indent=2)+'\n')
    print('WROTE',BASE/'incremental_results.json',flush=True)

if __name__=='__main__': main()
