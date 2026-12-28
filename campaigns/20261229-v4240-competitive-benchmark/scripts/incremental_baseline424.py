#!/usr/bin/env python3
"""Same-host incremental baseline for official v4.23.0/v4.22.0 binaries on the v4.24 fixture."""
import argparse, hashlib, json, pathlib, sys
sys.path.insert(0, '/root/bench')
import incremental_bench424 as I

SCENARIOS = [('no_changes', 2), ('one_page_changed', 2), ('ten_pages_changed', 2), ('hundred_pages_changed', 1),
             ('mtime_changed_same_content', 2), ('content_changed_same_mtime', 2), ('shared_template_changed', 2),
             ('shared_data_changed', 2), ('new_page_added', 1), ('page_removed', 1),
             ('project_copied_directory', 1), ('missing_metadata_recovery', 1)]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--version', required=True); ap.add_argument('--bin', required=True); ap.add_argument('--out', required=True)
    a = ap.parse_args()
    BASE = pathlib.Path(f'/root/work-inc-{a.version}')
    BASE.mkdir(parents=True, exist_ok=True)
    BIN = pathlib.Path(a.bin)
    I.BIN = BIN; I.BASE = BASE
    pristine = BASE / 'pristine'
    if not pristine.exists(): I.gen_project(pristine, 10000, 'modified')
    result = {'pages': 10000, 'binary': {'path': str(BIN), 'sha256': hashlib.sha256(BIN.read_bytes()).hexdigest()},
              'version': a.version, 'local': {}, 'interrupted': {}, 'note': f'{a.version} baseline on the same 10,000-page fixture and host as v4.24; original hybrid and experimental hybrid-exp are shown separately.'}
    modes = ('modified', 'hash', 'hybrid', 'hybrid-exp') if a.version in ('4.22.0', 'v4.22.0') else ('modified', 'hash', 'hybrid')
    for scenario, reps in SCENARIOS:
        for mode in modes:
            if scenario == 'hundred_pages_changed' and mode == 'hybrid-exp': continue
            key = f'{mode}:{scenario}'
            res = I.bench_scenario(mode, scenario, BASE, 10000, reps)
            result['local'][key] = res
            print(a.version, 'LOCAL', key, 'median', res.get('wall_ms', {}).get('median'), 'built', res.get('built_counts'), 'equal', res.get('output_equal_reference'), flush=True)
            pathlib.Path(a.out).write_text(json.dumps(result, indent=2) + '\n')
    for mode in (('modified', 'hash', 'hybrid', 'hybrid-exp') if modes[-1] == 'hybrid-exp' else ('modified', 'hash', 'hybrid')):
        res = I.bench_interrupted(mode, BASE, 10000)
        result['interrupted'][mode] = res
        print(a.version, 'INTERRUPTED', res, flush=True)
    pathlib.Path(a.out).write_text(json.dumps(result, indent=2) + '\n')
    print(a.version, 'DONE', flush=True)

if __name__ == '__main__': main()
