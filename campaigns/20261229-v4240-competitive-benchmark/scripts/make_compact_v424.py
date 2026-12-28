#!/usr/bin/env python3
"""Build compact publication datasets from the raw v4.24 campaign outputs."""
import json, pathlib, statistics, sys
ROOT=pathlib.Path(__file__).resolve().parents[1]
OUT=ROOT/'out'; COMP=OUT/'compact'; COMP.mkdir(parents=True,exist_ok=True)
META={'nift_version':'4.24.0','binary_sha256':'43f8c7767b05923360f1ea9abf7c6754eb75179188ad608fa379af79aa637b92',
      'archive_sha256':'704d397fd8b7c1a41c6f0eb39b211e19b94f6b0acac6b208bacb10f297f2e642',
      'baseline_version':'4.23.0','baseline_binary_sha256':'0cc22a835dc22474f8b38bbfccf24e72a770856741715495fc9756d45088d2a9',
      'baseline_v422_binary_sha256':'3e890ff16455873af590fdd774615d02642ab04fb7233887c93ab103f69d8f47',
      'source_revision':'b1c5d875d00fba06e6851f54e579c109468250ec','date_local':'2026-12-29',
      'campaign':'20261229-v4240-competitive-benchmark',
      'hosts':{'website':'g6-dedicated-4 (4 dedicated vCPU / 8 GiB, AMD EPYC 7713, Sydney)','special':'g6-dedicated-8 (8 dedicated vCPU / 16 GiB, AMD EPYC 7713, Sydney)','build':'g6-dedicated-4 (4 dedicated vCPU / 8 GiB, AMD EPYC 7713, Sydney)','large':'g6-dedicated-8 (8 dedicated vCPU / 16 GiB, AMD EPYC 7713, Sydney) + 1 TiB ext4 volume'}}

def med(vals):
    vals=[v for v in vals if v is not None]
    return statistics.median(vals) if vals else None

def stats_vals(vals):
    vals=[v for v in vals if v is not None]
    if not vals: return None
    return {'n':len(vals),'median':statistics.median(vals),'min':min(vals),'max':max(vals)}

def compact_wl(name,entry):
    pages=entry.get('pages'); runs={}
    for kind,r in entry.get('runs',{}).items():
        samples=r.get('samples',[])
        ok=[s for s in samples if s.get('exit_code') in (0,None) and s.get('wall_ms') is not None]
        if not ok:
            runs[kind]={'attempted':len(samples),'error':(samples[0].get('error','')[:300] if samples else '')}; continue
        stat=samples[-1].get('template_stats') if samples else None
        adm=None
        if stat:
            adm={k:stat.get(k) for k in ('records','vm_pages','fallback_pages','executions','compiles','cache_hits','compile_us','lookup_us','setup_us','execute_us','reasons')}
        out={'wall_ms':stats_vals([x.get('wall_ms') for x in ok]),'rss_kib':stats_vals([x.get('peak_rss_kib') for x in ok]),
             'cgroup_peak_bytes':stats_vals([x.get('cgroup_exact_peak_bytes') for x in ok]),
             'working_set_bytes':stats_vals([x.get('estimated_working_set_bytes') for x in ok]),
             'cpu_ms':stats_vals([x.get('cpu_ms') for x in ok]),'config_template_engine':r.get('config_template_engine'),
             'output_equal_legacy_vm':r.get('output_equal_legacy_vm'),'admission':adm,'samples':len(ok)}
        if ok and ok[-1].get('output'): out['output']=ok[-1]['output']
        runs[kind]=out
    lw=runs.get('legacy',{}).get('wall_ms');vw=runs.get('vm',{}).get('wall_ms')
    change=None;ratio=None
    if lw and vw:
        change=(vw['median']-lw['median'])/lw['median']*100;ratio=lw['median']/vw['median']
    return {'pages':pages,'runs':runs,'change_pct':change,'speedup':ratio,'output_equal_legacy_vm':entry.get('output_equal_legacy_vm')}

def vm_compact():
    raw=json.loads((OUT/'special/vm_bench_results.json').read_text())
    workloads={};museum={};museum_inc={};crossover=[];semantics=[]
    for k,v in raw.items():
        if k=='config_semantics': semantics=v; continue
        if k=='crossover':
            for row in v['rows']:
                l=row['runs'].get('legacy',{}).get('wall_ms',{}).get('median');vm=row['runs'].get('vm',{}).get('wall_ms',{}).get('median')
                crossover.append({'pages':row['pages'],'legacy_ms':l,'vm_ms':vm,'change_pct':row.get('change_pct'),'output_equal':row.get('output_equal'),'samples':len(row['runs'].get('legacy',{}).get('samples',[]))})
            continue
        if 'incremental' in v:
            pages=v.get('pages');inc={}
            def _ms(x): return x.get('median') if isinstance(x,dict) else x
            for kind in ('legacy','vm'):
                inc[kind]={'full_ms':_ms((v.get('full',{}).get(kind) or {}).get('wall_ms')),
                           'full_rss_kib':_ms((v.get('full',{}).get(kind) or {}).get('peak_rss_kib')),
                           'incremental_ms':_ms(v['incremental'][kind].get('wall_ms')),
                           'incremental_rss_kib':_ms(v['incremental'][kind].get('peak_rss_kib')),
                           'targeted_ms':_ms(v['targeted'][kind].get('wall_ms')),
                           'targeted_rss_kib':_ms(v['targeted'][kind].get('peak_rss_kib')),
                           'shared_template_ms':_ms((v.get('shared_template',{}).get(kind) or {}).get('wall_ms')),
                           'shared_template_rss_kib':_ms((v.get('shared_template',{}).get(kind) or {}).get('peak_rss_kib'))}
            museum_inc[k]={'pages':pages,'modes':inc,'output_equal':v.get('output_equal'),'shared_template_output_equal':v.get('shared_template_output_equal')}
            continue
        if 'runs' in v:
            c=compact_wl(k,v); (museum if k.startswith('museum_') else workloads)[k]=c
    data={'meta':META,'workloads':workloads,'museum':museum,'museum_incremental':museum_inc,'crossover':crossover,'config_semantics':semantics}
    (COMP/'v424-template-vm.json').write_text(json.dumps(data,separators=(',',':'))+'\n')
    print('wrote template-vm compact',(COMP/'v424-template-vm.json').stat().st_size)

def incremental_compact():
    raw=json.loads((OUT/'special/incremental_results.json').read_text())
    base423=json.loads((OUT/'special/incremental_v423_results.json').read_text())
    base422=json.loads((OUT/'special/incremental_v422_results.json').read_text())
    def compact_local(source,modes):
        local={}
        for key,v in source.get('local',{}).items():
            mode,scenario=key.split(':',1)
            if mode not in modes: continue
            local.setdefault(mode,{})[scenario]={
                'median_ms':v.get('wall_ms',{}).get('median'),'min_ms':v.get('wall_ms',{}).get('min'),'max_ms':v.get('wall_ms',{}).get('max'),
                'n':len(v.get('samples',[])),'rss_kib_median':v.get('peak_rss_kib',{}).get('median'),
                'cgroup_exact_peak_bytes_median':(v.get('cgroup_exact_peak_bytes') or {}).get('median') if isinstance(v.get('cgroup_exact_peak_bytes'),dict) else v.get('cgroup_exact_peak_bytes'),
                'built_counts':v.get('built_counts'),'output_equal_reference':v.get('output_equal_reference'),
                'correct_contract':all(x.get('correct_contract') for x in v.get('samples',[])),'hybrid_stats':v.get('hybrid_stats_first')}
        return local
    alias={}
    for sc,e in (raw.get('hybrid_exp_alias') or {}).items():
        alias[sc]={'median_ms':e.get('wall_ms',{}).get('median'),'built_counts':e.get('built_counts'),'output_equal_reference':e.get('output_equal_reference'),'hybrid_stats':e.get('hybrid_stats_first') if 'hybrid_stats_first' in e else None}
    interrupted={k:{kk:v.get(kk) for kk in ('killed_mid_build','recovery_wall_ms','recovery_rss_kib','recovery_cgroup_exact_peak_bytes','output_equal_reference')} for k,v in raw.get('interrupted',{}).items()}
    combined=[]
    for row in raw.get('combined',[]):
        ss=row.get('samples',[]); combined.append({'incremental_mode':row['incremental_mode'],'renderer':row['renderer'],'pages':row.get('pages'),
            'full_ms':med([x['full_ms'] for x in ss]),'full_min_ms':min(x['full_ms'] for x in ss),'full_max_ms':max(x['full_ms'] for x in ss),
            'full_rss_kib':med([x['full_rss_kib'] for x in ss]),'noop_ms':med([x['noop_ms'] for x in ss]),
            'noop_built':sorted(set(x['noop_built'] for x in ss)),'one_page_ms':med([x['one_page_ms'] for x in ss]),
            'one_page_built':sorted(set(x['one_page_built'] for x in ss)),'targeted_ms':med([x['targeted_ms'] for x in ss]),
            'shared_template_ms':med([x['shared_template_ms'] for x in ss]),'shared_template_built':sorted(set(x['shared_template_built'] for x in ss)),
            'n':len(ss),'output_equal':row.get('output_equal_across_samples')})
    shared=None; sd_path=OUT/'website'/'shared-data-incremental.json'
    if sd_path.exists():
        sdraw=json.loads(sd_path.read_text())
        shared={'workload':sdraw.get('workload'),'samples':sdraw.get('samples'),'warmups':sdraw.get('warmups'),'tool':sdraw.get('tool'),
                'cases':[{k:c.get(k) for k in ('pages','wall_ms','peak_rss_kib','cgroup_exact_peak_bytes','estimated_working_set_bytes','output','full_reference_equal')} for c in sdraw.get('cases',[])]}
    data={'meta':META,'pages':raw.get('pages'),'local':compact_local(raw,('modified','hash','hybrid')),
          'local_v423':compact_local(base423,('modified','hash','hybrid')),'local_v422':compact_local(base422,('modified','hash','hybrid','hybrid-exp')),
          'hybrid_exp_alias':alias,'interrupted':interrupted,'combined':combined,'repeated_cycles':raw.get('repeated_cycles',[]),
          'shared_data_website':shared,
          'blackbox_info':'v4.22/v4.23/v4.24 official binaries measured on the same 10,000-page fixture and dedicated g6-dedicated-8 Linode. v4.22 original hybrid and experimental hybrid-exp remain separately labelled. Cross-machine relocation from the retained v4.23 campaign is not rerun; v4.24 repeats repository-copy, git-checkout and missing/corrupt metadata scenarios locally.'}
    (COMP/'v424-incremental.json').write_text(json.dumps(data,separators=(',',':'))+'\n')
    print('wrote incremental compact',(COMP/'v424-incremental.json').stat().st_size)

def slim_rec(r):
    if not isinstance(r,dict): return r
    keep=('wall_ms','timeout','exit_code','built','peak_rss_kib','cpu_ms','cgroup_exact_peak_bytes','sampled_peak_working_set_bytes','sampled_max_current_bytes','peak_processes','peak_threads','memory_events','binary','args','command','round','warmup','correct','restore_ms','marker','output_files','validation','checks')
    out={k:r.get(k) for k in keep if k in r}
    if 'stdout_tail' in r: out['stdout_tail']=r['stdout_tail'][-500:]
    if 'stderr_tail' in r: out['stderr_tail']=r['stderr_tail'][-800:]
    return out

def slim_summary(s):
    if not isinstance(s,dict): return s
    out={k:v for k,v in s.items() if k!='samples'}
    if isinstance(s.get('samples'),list): out['samples']=[slim_rec(x) for x in s['samples']]
    return out

def tracking_compact():
    path=OUT/'large/tracking_results.json'
    tracking=json.loads(path.read_text()) if path.exists() else {}
    tcompact={}
    for scale,res in tracking.items():
        w=res.get('workloads',{})
        def slim_obj(v):
            if not isinstance(v,dict): return v
            out={}
            for kk,vv in v.items():
                if kk=='samples': continue
                if isinstance(vv,dict) and 'median_ms' in vv:
                    out[kk]={k2:vv[k2] for k2 in ('median_ms','max_rss_kib','repeats') if k2 in vv}
                else: out[kk]=vv
            return out
        tw={}
        for name,val in w.items():
            if isinstance(val,dict) and ('base' in val or 'cand' in val):
                tw[name]={lbl:slim_obj(v) for lbl,v in val.items() if lbl in ('base','cand')}
            elif isinstance(val,dict) and name in ('warm_candidate',):
                tw[name]=slim_obj(val)
            else: tw[name]=val
        tcompact[scale]={'pages':res.get('pages'),'generation_s':res.get('generation_s'),'workloads':tw,'sizes':res.get('sizes'),'overlay_cliff':res.get('overlay_cliff',{})}
    return tcompact

def large_compact():
    track=tracking_compact()
    scaling=json.loads((OUT/'large/scaling_results.json').read_text()) if (OUT/'large/scaling_results.json').exists() else {}
    gcompact={}
    for key,f in (scaling.get('fixtures') or {}).items():
        entry={'profile':f.get('profile'),'pages':f.get('pages'),'generation':f.get('generation'),
               'full_build':{b:slim_rec(r) for b,r in (f.get('full_build') or {}).items()},
               'settle_v424':slim_rec(f.get('settle_v424')),
               'sizes_after_full':f.get('sizes_after_full'),'open_warmup':{b:slim_rec(r) for b,r in (f.get('open_warmup') or {}).items()},
               'global':{sec:{b:slim_summary(v) for b,v in d.items()} for sec,d in (f.get('global') or {}).items()},
               'targeted_clean':{b:slim_summary(v) for b,v in (f.get('targeted_clean') or {}).items()},
               'targeted_stats_diagnostic':f.get('targeted_stats_diagnostic'),
               'targeted_edit_restore':{b:{k:(v if k!='samples' else [{op:slim_rec(rec) for op,rec in x.items()} for x in v]) for k,v in d.items()} for b,d in (f.get('targeted_edit_restore') or {}).items()},
               'multi_targets':{c:{b:slim_summary(v) for b,v in d.items()} for c,d in (f.get('multi_targets') or {}).items()},
               'batch_add_remove':{b:{k:(slim_rec(v) if isinstance(v,dict) and 'wall_ms' in v else v) for k,v in d.items()} for b,d in (f.get('batch_add_remove') or {}).items()},
               'cold_noop':{b:slim_rec(v) for b,v in (f.get('cold_noop') or {}).items()},
               'shared_template_change':{b:slim_rec(v) for b,v in (f.get('shared_template_change') or {}).items()},
               'sizes_final':f.get('sizes_final')}
        gcompact[key]=entry
    data={'meta':META,'tracking':track,'global':gcompact,'binaries':scaling.get('meta',{}).get('binaries'),'setup':scaling.get('meta',{}).get('setup'),'environment_scaling':scaling.get('meta',{}).get('env')}
    (COMP/'v424-large-project.json').write_text(json.dumps(data,separators=(',',':'))+'\n')
    print('wrote large compact',(COMP/'v424-large-project.json').stat().st_size)

def targeted_compact():
    wpath=OUT/'website/targeted-compare.json'
    website=json.loads(wpath.read_text()) if wpath.exists() else {}
    # compact summaries for website jobs (retain samples slim)
    if website:
        for pages,entry in website.get('fixtures',{}).items():
            entry['full_build']={b:slim_rec(r) for b,r in entry.get('full_build',{}).items()}
            for op,job in entry.get('operations',{}).items():
                job['samples']=[slim_rec(x) for x in job.get('samples',[])]
    scaling=json.loads((OUT/'large/scaling_results.json').read_text()) if (OUT/'large/scaling_results.json').exists() else {}
    large={}
    for key,f in (scaling.get('fixtures') or {}).items():
        large[key]={'profile':f.get('profile'),'pages':f.get('pages'),
                    'targeted_clean':{b:slim_summary(v) for b,v in (f.get('targeted_clean') or {}).items()},
                    'targeted_edit_restore':f.get('targeted_edit_restore'),
                    'multi_targets':{c:{b:slim_summary(v) for b,v in d.items()} for c,d in (f.get('multi_targets') or {}).items()},
                    'targeted_stats_diagnostic':f.get('targeted_stats_diagnostic')}
    data={'meta':META,'website':website,'large':large}
    (COMP/'v424-targeted.json').write_text(json.dumps(data,separators=(',',':'))+'\n')
    print('wrote targeted compact',(COMP/'v424-targeted.json').stat().st_size)

def cancel_compact():
    raw=json.loads((OUT/'special/cancel_results.json').read_text())
    def slim_point(e):
        if not isinstance(e,dict): return e
        out={}
        for k,v in e.items():
            if k in ('cancel','resume','noop','targeted','incremental_edit','incremental_restore'):
                out[k]=slim_rec(v) if isinstance(v,dict) and 'wall_ms' in v else v
            elif k in ('output_digest_after_resume','reference_output'):
                out[k]={kk:v2 for kk,v2 in v.items() if kk in ('sha256','files','bytes')} if isinstance(v,dict) else v
            else: out[k]=v
        return out
    fixtures={}
    for key,f in raw.get('fixtures',{}).items():
        e={'pages':f.get('pages'),'reference_output':f.get('reference_output'),
           'uninterrupted_full':slim_rec(f.get('uninterrupted_full')),'metadata_after_full':f.get('metadata_after_full'),
           'points':{pt:slim_point(v) for pt,v in (f.get('points') or {}).items()}}
        if 'v423_compare' in f:
            vc=f['v423_compare']; e['v423_compare']={'base_full':slim_rec(vc.get('base_full')),'cancel':vc.get('cancel'),'failed_count':vc.get('failed_count'),'pending_count':vc.get('pending_count'),'marker_exists_before_resume':vc.get('marker_exists_before_resume'),'recovery':slim_rec(vc.get('recovery')),'rebuilt':vc.get('rebuilt'),'note':vc.get('note')}
        if 'sigkill_compare' in f:
            sc=f['sigkill_compare']; e['sigkill_compare']={'base_full':slim_rec(sc.get('base_full')),'cancel':sc.get('cancel'),'failed_count':sc.get('failed_count'),'pending_count':sc.get('pending_count'),'marker_exists_before_resume':sc.get('marker_exists_before_resume'),'recovery':slim_rec(sc.get('recovery')),'repair':slim_rec(sc.get('repair')) if sc.get('repair') else None,'rebuilt':sc.get('rebuilt'),'output_equal_reference':sc.get('output_equal_reference'),'note':sc.get('note')}
        fixtures[key]=e
    data={'meta':META,'meta_raw':raw.get('meta'),'fixtures':fixtures}
    (COMP/'v424-cancellation.json').write_text(json.dumps(data,separators=(',',':'))+'\n')
    print('wrote cancellation compact',(COMP/'v424-cancellation.json').stat().st_size)

if __name__=='__main__':
    which=set(sys.argv[1:])
    if not which or 'vm' in which: vm_compact()
    if not which or 'inc' in which: incremental_compact()
    if not which or 'large' in which: large_compact()
    if not which or 'targeted' in which: targeted_compact()
    if not which or 'cancel' in which: cancel_compact()
