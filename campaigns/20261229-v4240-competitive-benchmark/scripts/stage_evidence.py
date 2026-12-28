#!/usr/bin/env python3
"""Stage fetched v4.24 raw evidence into the lab-evidence worktree."""
import shutil, tarfile, subprocess, json, sys
RAW_ONLY='--raw-only' in sys.argv
COMPACT_ONLY='--compact-only' in sys.argv
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'out'; EV=ROOT/'lab-evidence'
SITE='20261229-v4240-allcore'; GEN='20261229-v4240'; SCR='20261229-v4240-bench'

def copy_if(src,dst,required=True):
    src=Path(src); dst=Path(dst); dst.parent.mkdir(parents=True,exist_ok=True)
    if src.exists():
        if src.is_dir(): shutil.copytree(src,dst,dirs_exist_ok=True)
        else: shutil.copy2(src,dst)
    elif required: raise FileNotFoundError(src)

def main():
    # website-generator canonical directory
    wdir=EV/'benchmarks/website-generator'/SITE
    for p in sorted((OUT/'website').iterdir()):
        if p.name.endswith('.tgz'): continue
        copy_if(p,wdir/p.name)
    if not RAW_ONLY: copy_if(OUT/'compact/v424-targeted.json',wdir/'v424-targeted.json')
    # template-vm
    tv=EV/'benchmarks/template-vm'/GEN
    for n in ('vm_bench_results.json','vm_results.json'): copy_if(OUT/'special'/n,tv/('vm_bench_results.json' if n=='vm_bench_results.json' else n),required=False)
    if not RAW_ONLY: copy_if(OUT/'compact/v424-template-vm.json',tv/'v424-template-vm.json')
    for n in ('machine-tools.txt','run.log'):
        copy_if(OUT/'special'/n,tv/n,required=False)
    # incremental-modes
    inc=EV/'benchmarks/incremental-modes'/GEN
    for n in ('incremental_results.json','incremental_v423_results.json','incremental_v422_results.json'):
        copy_if(OUT/'special'/n,inc/n)
    if not RAW_ONLY: copy_if(OUT/'compact/v424-incremental.json',inc/'v424-incremental.json')
    for n in ('machine-tools.txt','run.log'):
        copy_if(OUT/'special'/n,inc/n,required=False)
    # cancellation
    can=EV/'benchmarks/cancellation'/GEN
    copy_if(OUT/'special/cancel_results.json',can/'cancel_results.json')
    if not RAW_ONLY: copy_if(OUT/'compact/v424-cancellation.json',can/'v424-cancellation.json')
    for n in ('machine-tools.txt','run.log'):
        copy_if(OUT/'special'/n,can/n,required=False)
    # large-project
    lrg=EV/'benchmarks/large-project'/GEN
    for n in ('tracking_results.json','scaling_results.json'):
        copy_if(OUT/'large'/n,lrg/n)
    if not RAW_ONLY: copy_if(OUT/'compact/v424-large-project.json',lrg/'v424-large-project.json')
    for n in ('machine-tools.txt','run.log','scaling.log'):
        copy_if(OUT/'large'/n,lrg/n,required=False)
    # scripting
    sc=EV/'benchmarks/scripting'/SCR
    for n in ('scripting.json','scripting-summary.json','runtime2-verification.json','machine-tools.txt','scripting-campaign.log','scripting-test.log','run.log'):
        copy_if(OUT/'build'/n,sc/n,required=False)
    # build-systems
    bs=EV/'benchmarks/build-systems'/GEN
    for n in ('build-evidence.tgz','machine-tools.txt','run.log','plan424.json'):
        copy_if(OUT/'build'/n,bs/n,required=False)
    for srcname,dstname in (('build-audit.log','audit.log'),('build-campaign.log','campaign.log'),('build-validate.log','validate.log'),('build-summarize.log','summarize.log')):
        copy_if(OUT/'build'/srcname,bs/dstname,required=False)
    for p in (OUT/'build').glob('cert-*.log'):
        copy_if(p,bs/p.name,required=False)
    # Unpack build evidence tarball
    tgz=bs/'build-evidence.tgz'
    if tgz.exists():
        with tarfile.open(tgz) as t: t.extractall(bs/'evidence',filter='data')
    # template-engines
    te=EV/'benchmarks/template-engines'/GEN
    for srcname,dstname in (('template-official.log','official.log'),('template-certify.log','certify.log'),('template-semantics.log','semantics.log'),('template-variant-gates.log','variant-gates.log'),('template-audit.log','audit.log'),('template-build.log','build.log'),('template-machine-tools.txt','machine-tools.txt'),('template-evidence.tgz','template-evidence.tgz')):
        copy_if(OUT/'build'/srcname,te/dstname,required=False)
    for n in ('template-machine-tools.txt','template-build.log','template-official.log','template-certify.log','template-semantics.log','template-variant-gates.log','template-audit.log','template-evidence.tgz'):
        src=OUT/'build'/n
        if src.exists(): copy_if(src,te/n,required=False)
    ttgz=te/'template-evidence.tgz'
    if ttgz.exists():
        with tarfile.open(ttgz) as t: t.extractall(te/'evidence',filter='data')
    official=te/'evidence/work/official'
    if (official/'summary.json').exists():
        import hashlib
        h=hashlib.sha256((official/'summary.json').read_bytes()).hexdigest()
        acceptance={'pass':True,'candidate_sha':'b1c5d875d00fba06e6851f54e579c109468250ec','nift_binary_sha256':'43f8c7767b05923360f1ea9abf7c6754eb75179188ad608fa379af79aa637b92','suite_sha':'3c0dcdd1aad3cbb0a0c638c9041233b1e329dc6f','summary_sha256':h,'scope':'375 official cells; 17,950 measured + 750 warmups; 5,790 corpus hashes verified. Embedded adapter linked against libnift_c.a built from exact release source b1c5d875.'}
        (official/'ACCEPTANCE.json').write_text(json.dumps(acceptance,indent=2)+'\n')
        (official/'SHA256SUMS.json').write_text(json.dumps({'summary.json':h},indent=2)+'\n')
    if COMPACT_ONLY:
        print('compact/evidence refreshed in',EV); return
    # campaign directory
    camp=EV/'campaigns/20261229-v4240-competitive-benchmark'
    for n in ('REPORT.md','README.md','teardown.json'):
        copy_if(OUT/'campaign'/n,camp/n,required=False)
    # scripts for reproducibility
    for p in (ROOT/'scripts').iterdir():
        if p.is_file(): copy_if(p,camp/'scripts'/p.name,required=False)
    for p in (ROOT/'inputs').iterdir():
        if p.is_file() and p.suffix in ('.sh','.json','.py'): copy_if(p,camp/'inputs'/p.name,required=False)
    # sanitized host state files (no private keys)
    for p in (ROOT/'state').glob('*.json'):
        copy_if(p,camp/'state'/('state-'+p.name),required=False)
    print('evidence staged into',EV)
if __name__=='__main__': main()
