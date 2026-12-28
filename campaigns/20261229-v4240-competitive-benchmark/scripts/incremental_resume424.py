#!/usr/bin/env python3
import json, pathlib, sys
sys.path.insert(0,'/root/bench')
import incremental_bench424 as I
BASE=pathlib.Path('/root/work-inc'); BIN=pathlib.Path('/root/in/bin/nift'); N=10000
I.BASE=BASE; I.BIN=BIN
out=BASE/'incremental_results.json'
result=json.loads(out.read_text())
modes=('modified','hash','hybrid')
for scenario,reps in [('git_checkout_no_cache',1),('git_checkout_with_cache',2)]:
    for mode in modes:
        key=f'{mode}:{scenario}'
        if key in result.get('local',{}): continue
        res=I.bench_scenario(mode,scenario,BASE,N,reps)
        result['local'][key]=res
        out.write_text(json.dumps(result,indent=2)+'\n')
        print('RESUME LOCAL',key,'median',res.get('wall_ms',{}).get('median'),'built',res['built_counts'],'equal',res['output_equal_reference'],flush=True)
if not result.get('hybrid_exp_alias'):
    alias={}
    for scenario in ('no_changes','one_page_changed','mtime_changed_same_content','content_changed_same_mtime','shared_template_changed','shared_data_changed'):
        res=I.bench_scenario('hybrid-exp',scenario,BASE,N,1)
        alias[scenario]=res
        out.write_text(json.dumps(result,indent=2)+'\n')
        print('RESUME ALIAS',scenario,'median',res.get('wall_ms',{}).get('median'),flush=True)
    result['hybrid_exp_alias']=alias
if not result.get('interrupted'):
    for mode in modes:
        res=I.bench_interrupted(mode,BASE,N)
        result['interrupted'][mode]=res
        out.write_text(json.dumps(result,indent=2)+'\n')
        print('RESUME INTERRUPTED',res,flush=True)
if not result.get('repeated_cycles'):
    result['repeated_cycles']=I.bench_repeated_cycles(BASE,N,10)
    out.write_text(json.dumps(result,indent=2)+'\n')
    print('RESUME REPEATED',result['repeated_cycles'],flush=True)
if not result.get('combined'):
    result['combined']=I.bench_combined(BASE,1000)
    out.write_text(json.dumps(result,indent=2)+'\n')
    print('RESUME COMBINED done',len(result['combined']),flush=True)
print('INCREMENTAL_RESUME_COMPLETE',flush=True)
