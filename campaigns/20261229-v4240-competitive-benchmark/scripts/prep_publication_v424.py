#!/usr/bin/env python3
import argparse, json, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'out'
SUITE=Path('/home/nick/Repositories/nift/nift-benchmarks/website-generator-benchmark/scripts/summarize_methodology.py')
def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--commit',required=True); a=ap.parse_args()
    assert len(a.commit)==40
    ident={'suite_commit':'419e1304f9c3a053ccfc6d39be8e54034c839e56','harness_commit':'419e1304f9c3a053ccfc6d39be8e54034c839e56','measured_final_scripts_commit':'419e1304f9c3a053ccfc6d39be8e54034c839e56','created_utc':'2026-12-29T00:00:00Z','nift_binary_sha256':'43f8c7767b05923360f1ea9abf7c6754eb75179188ad608fa379af79aa637b92','nift_version':'Nift v4.24.0','pins':{'hugo':'0.170.1','astro':'7.4.13','vitepress':'1.6.4','node':'24.22.3','playwright':'1.66.1'}}
    (OUT/'website'/'suite-identity.json').write_text(json.dumps(ident,indent=2)+'\n')
    cmd=[sys.executable,str(SUITE),'--raw-dir',str(OUT/'website'),'--suite-identity',str(OUT/'website'/'suite-identity.json'),
         '--host-info',str(OUT/'website'/'machine-tools.txt'),'--output',str(OUT/'website'/'website-methodology.json'),
         '--report',str(OUT/'website'/'methodology-report.md'),'--evidence-repo','nift-experiments/lab-evidence',
         '--evidence-path','benchmarks/website-generator/20261229-v4240-allcore','--evidence-commit',a.commit]
    subprocess.run(cmd,check=True)
    print('website methodology written')
if __name__=='__main__': main()
