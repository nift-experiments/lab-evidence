#!/usr/bin/env python3
"""Large tracking-registry operations: official v4.23 vs v4.24, 100k-10M entries."""
import argparse, hashlib, json, os, pathlib, re, shutil, statistics, subprocess, sys, time
sys.path.insert(0, '/root/bench')
import cgroup_measure as cgm

BASE = pathlib.Path('/data/tracking')
BIN_BASE = pathlib.Path('/root/v424big/nift-v423')
BIN_CAND = pathlib.Path('/root/v424big/nift-v424')
ENV = dict(os.environ, NIFT_INFO_PACK_THRESHOLD='20000', NIFT_VM='0')


def write_project(root, n, deletables=1000):
    if root.exists(): shutil.rmtree(root)
    for d in ('.nift', '.nift/public', 'templates', 'public'): (root / d).mkdir(parents=True, exist_ok=True)
    (root / '.nift/config.json').write_text(json.dumps({'config': {
        'content-dir': 'content/', 'content-ext': '.html', 'output-dir': 'public/', 'output-ext': '.html',
        'default-template': 'templates/template.html', 'build-threads': 4, 'incremental-mode': 'modified',
        'optional-content': True}}))
    (root / 'templates/template.html').write_text('<div class="p">$[page.title]|@content</div>\n')
    total = n + deletables
    with (root / '.nift/tracked.json').open('w') as f:
        f.write('{"tracked":[')
        first = True
        for r in range(0, total, 5000):
            parts = []
            for i in range(r, min(r + 5000, total)):
                if i < n: name, title = f'p/{i}', f'T{i}'
                else: name, title = f'd/{i-n}', f'D{i-n}'
                if not first: parts.append(',')
                first = False
                parts.append('{"name":"' + name + '","title":"' + title + '","template":"templates/template.html"}')
            f.write(''.join(parts))
        f.write(']}\n')


def copy_project(src, dst):
    if dst.exists(): shutil.rmtree(dst)
    subprocess.run(['cp', '-a', str(src), str(dst)], check=True)


def run_op(label, args, cwd, timeout=300, extra_env=None):
    env = dict(ENV); env.update(extra_env or {})
    try:
        rec, out, err = cgm.run(args, str(cwd), env, timeout=timeout, label='track-' + label, monitor_interval=0.1)
    except Exception as exc:
        return {'error': str(exc), 'wall_ms': None, 'exit_code': None}
    cg = rec.get('cgroup') or {}
    return {
        'wall_ms': rec.get('wall_ms') if not rec.get('timeout') else None,
        'timeout': bool(rec.get('timeout')),
        'peak_rss_kib': rec.get('peak_rss_kib'),
        'cgroup_exact_peak_bytes': cg.get('exact_memory_peak_bytes'),
        'estimated_working_set_bytes': cg.get('sampled_peak_working_set_bytes'),
        'peak_processes': cg.get('peak_processes'),
        'peak_threads': cg.get('peak_threads'),
        'cpu_ms': rec.get('cpu_ms'),
        'exit_code': rec.get('exit_code'),
        'stdout_tail': out.decode(errors='replace')[-500:],
        'stderr_tail': err.decode(errors='replace')[-500:],
    }


def must(label, args, cwd, timeout=300, extra_env=None):
    r = run_op(label, args, cwd, timeout, extra_env)
    if r.get('timeout') or r.get('exit_code') not in (0, None):
        raise RuntimeError(f'{label} failed: {r}')
    return r


def sizes(root):
    out = {}
    for rel in ('.nift/tracked.json', '.nift/public/tracked-cache.bin', '.nift/public/tracking-index.bin',
                '.nift/public/tracked-overlay.bin', '.nift/public/tracking-wal.bin',
                '.nift/public/page-cache.bin', '.nift/public/page-cache-delta.bin',
                '.nift/public/authoritative-fast.bin', '.nift/public/sidecar-cache.bin'):
        p = root / rel; out[rel] = p.stat().st_size if p.exists() else 0
    total = 0; count = 0
    nift = root / '.nift'
    for p in nift.rglob('*'):
        if p.is_file():
            total += p.stat().st_size; count += 1
    out['_nift_total_bytes'] = total; out['_nift_file_count'] = count
    return out


def overlay_info(root):
    p = root / '.nift/public/tracked-overlay.bin'
    if not p.exists(): return {'present': False, 'size': 0}
    data = p.read_bytes()[:64]
    info = {'present': True, 'size': p.stat().st_size}
    try:
        import struct
        info['version'] = struct.unpack_from('<I', data, 16)[0]
        info['base_count'] = struct.unpack_from('<I', data, 40)[0]
        info['final_count'] = struct.unpack_from('<I', data, 44)[0]
        info['op_count'] = struct.unpack_from('<I', data, 48)[0]
    except Exception: pass
    return info


def manifest(path, ops):
    with path.open('w') as f:
        for op in ops: f.write(json.dumps(op, separators=(',', ':')) + '\n')
    return str(path)


def scale_bench(n, work, overall):
    print('=== tracking scale', n, flush=True)
    pristine = work / f'pristine-{n}'
    t0 = time.perf_counter(); write_project(pristine, n); gen_s = time.perf_counter() - t0
    roots = {}
    for label in ('base', 'cand'):
        root = work / f'{label}-{n}'; copy_project(pristine, root); roots[label] = root
    bins = {'base': BIN_BASE, 'cand': BIN_CAND}
    res = {'pages': n, 'deletables': 1000, 'generation_s': gen_s, 'workloads': {}, 'sizes': {}, 'overlay_cliff': {}}
    # initial indexed cache creation
    res['workloads']['init_targeted'] = {}
    for label in ('base', 'cand'):
        res['workloads']['init_targeted'][label] = must('init', [str(bins[label]), 'build', 'p/0'], roots[label], timeout=600)
    # single mutations with repeats
    reps = 2 if n <= 1000000 else 1
    res['workloads']['single_track'] = {}; res['workloads']['single_untrack'] = {}
    for label in ('base', 'cand'):
        tr = []; ut = []
        for i in range(reps):
            name = f'single/{label}/{i}'
            tr.append(must('single-track', [str(bins[label]), 'track', name, 'New', 'templates/template.html'], roots[label], timeout=120))
            ut.append(must('single-untrack', [str(bins[label]), 'untrack', name], roots[label], timeout=120))
        res['workloads']['single_track'][label] = {'median_ms': statistics.median(x['wall_ms'] for x in tr), 'samples': tr, 'repeats': reps}
        res['workloads']['single_untrack'][label] = {'median_ms': statistics.median(x['wall_ms'] for x in ut), 'samples': ut, 'repeats': reps}
    # warm candidate cycles
    warm = []
    for i in range(3 if n <= 1000000 else 2):
        nm = f'warm/{n}/t{i}'
        r1 = must('warm-track', [str(BIN_CAND), 'track', nm, 'Warm', 'templates/template.html'], roots['cand'], timeout=120)
        r2 = must('warm-untrack', [str(BIN_CAND), 'untrack', nm], roots['cand'], timeout=120)
        warm.append({'track': r1, 'untrack': r2})
    res['workloads']['warm_candidate'] = {'track_median_ms': statistics.median(x['track']['wall_ms'] for x in warm),
        'untrack_median_ms': statistics.median(x['untrack']['wall_ms'] for x in warm), 'samples': warm}
    # batch untrack k for both binaries (positional untrack of multiple names)
    for k in (10, 100, 1000):
        names = [f'd/{i}' for i in range(k)]
        for label in ('base', 'cand'):
            if n >= 5000000 and label == 'base' and k == 1000:
                continue
            r = must(f'untrack{k}', [str(bins[label]), 'untrack'] + names, roots[label], timeout=300)
            res['workloads'].setdefault(f'untrack_{k}', {})[label] = r
    # batch track add/remove 10, 100, 1000, 5000
    for k in (10, 100, 1000, 5000):
        addnames = [f'batch/a{k}/{n}/{i}' for i in range(k)]
        mf = work / f'manifest-add-{k}.jsonl'
        manifest(mf, [{'op': 'add', 'name': nm, 'title': f'B{i}', 'template': 'templates/template.html'} for i, nm in enumerate(addnames)])
        for label in ('base', 'cand'):
            timeout = 300 if not (k == 5000 and n >= 5000000) else 300
            r = run_op(f'batch-add{k}-{label}', [str(bins[label]), 'track', '--batch', str(mf)], roots[label], timeout=timeout)
            res['workloads'].setdefault(f'batch_add_{k}', {})[label] = r
            res['workloads'].setdefault(f'batch_add_{k}_overlay', {})[label] = overlay_info(roots[label])
        remnames = addnames
        mr = work / f'manifest-rem-{k}.jsonl'
        manifest(mr, [{'op': 'remove', 'name': nm} for nm in remnames])
        for label in ('base', 'cand'):
            add_ok = not res['workloads'].get(f'batch_add_{k}', {}).get(label, {}).get('timeout')
            if add_ok:
                r = run_op(f'batch-rem{k}-{label}', [str(bins[label]), 'track', '--batch', str(mr)], roots[label], timeout=300)
            else:
                r = {'skipped': 'add timed out'}
            res['workloads'].setdefault(f'batch_remove_{k}', {})[label] = r
            res['workloads'].setdefault(f'batch_remove_{k}_overlay', {})[label] = overlay_info(roots[label])
    # Remove 1000 non-contiguous base entries.
    mbase = work / 'manifest-base-rem1000.jsonl'
    manifest(mbase, [{'op': 'remove', 'name': f'd/{100+i}'} for i in range(1000)])
    for label in ('base', 'cand'):
        res['workloads'].setdefault('base_remove_1000', {})[label] = run_op('base-rem1000', [str(bins[label]), 'track', '--batch', str(mbase)], roots[label], timeout=300)
    # mixed batch at k=100
    mf = work / 'manifest-mix.jsonl'
    ops = [{'op': 'add', 'name': f'batch/mix/{i}', 'title': f'M{i}', 'template': 'templates/template.html'} for i in range(50)]
    ops += [{'op': 'remove', 'name': f'd/{300+i}'} for i in range(50)]
    manifest(mf, ops)
    for label in ('base', 'cand'):
        res['workloads'].setdefault('batch_mixed_50_50', {})[label] = run_op('batch-mix', [str(bins[label]), 'track', '--batch', str(mf)], roots[label], timeout=300)
    # invalid batch rollback at 100k
    if n == 100000:
        before = hashlib.sha256((roots['cand'] / '.nift/tracked.json').read_bytes()).hexdigest()
        bad = work / 'manifest-bad.jsonl'
        manifest(bad, [{'op': 'add', 'name': 'rollback/a', 'title': 'A', 'template': 'templates/template.html'},
                       {'op': 'add', 'name': 'rollback/a', 'title': 'B', 'template': 'templates/template.html'}])
        rb = run_op('bad-batch', [str(BIN_CAND), 'track', '--batch', str(bad)], roots['cand'], timeout=120)
        after = hashlib.sha256((roots['cand'] / '.nift/tracked.json').read_bytes()).hexdigest()
        res['workloads']['invalid_batch_rollback'] = {'exit_code': rb.get('exit_code'), 'tracked_unchanged': before == after, 'stderr_tail': rb.get('stderr_tail')}
        p = subprocess.run([str(BIN_CAND), 'track', '--batch', '-'], cwd=roots['cand'],
                           input='{"op":"ensure","name":"stdin/one","title":"S","template":"templates/template.html"}\n',
                           capture_output=True, text=True, env=ENV, timeout=120)
        res['workloads']['batch_stdin'] = {'exit_code': p.returncode, 'stderr_tail': p.stderr[-200:]}
    for label in ('base', 'cand'):
        res['sizes'][label] = sizes(roots[label])
    # Dedicated overlay-cliff + explicit compaction test on fresh copies.
    cliff = {'root_sizes': {}}
    for label in ('base', 'cand'):
        root = work / f'cliff-{label}-{n}'; copy_project(pristine, root)
        cliff[f'init_{label}'] = must('cliff-init', [str(bins[label]), 'build', 'p/0'], root, timeout=600)
        pre = [{'op': 'add', 'name': f'pre/{n}/{i}', 'title': f'P{i}', 'template': 'templates/template.html'} for i in range(2000)]
        mp = work / f'cliff-pre-{label}.jsonl'; manifest(mp, pre)
        cliff[f'add_pre2000_{label}'] = run_op('cliff-pre2000', [str(bins[label]), 'track', '--batch', str(mp)], root, timeout=300)
        cliff[f'overlay_after_pre2000_{label}'] = overlay_info(root)
        step = [{'op': 'add', 'name': f'step/{n}/{i}', 'title': f'S{i}', 'template': 'templates/template.html'} for i in range(1000)]
        ms = work / f'cliff-step-{label}.jsonl'; manifest(ms, step)
        cliff[f'add_1000_with_2000_overlay_{label}'] = run_op('cliff-step1000', [str(bins[label]), 'track', '--batch', str(ms)], root, timeout=300)
        cliff[f'overlay_after_step_{label}'] = overlay_info(root)
        if label == 'cand':
            before_sizes = sizes(root)
            comp = run_op('explicit-compaction', [str(BIN_CAND), 'track', 'compaction/next', 'C', 'templates/template.html'], root, timeout=300,
                          extra_env={'NIFT_TRACKING_OVERLAY_MAX_OPS': '1'})
            cliff['explicit_compaction'] = {'result': comp, 'sizes_before': before_sizes, 'sizes_after': sizes(root), 'overlay_after': overlay_info(root)}
            # verify tracked registry still valid and targeted build works
            cliff['post_compaction_build'] = must('post-compaction', [str(BIN_CAND), 'build', 'p/0'], root, timeout=300)
        cliff['root_sizes'][label] = sizes(root)
        shutil.rmtree(root)
    res['overlay_cliff'] = cliff
    # metadata sizes after all operations
    overall[str(n)] = res
    outfile = work / 'tracking_results.json'; outfile.write_text(json.dumps(overall, indent=2) + '\n')
    shutil.copyfile(outfile, pathlib.Path('/root/out/tracking_results.json'))
    for r in roots.values(): shutil.rmtree(r)
    shutil.rmtree(pristine)
    print('DONE tracking scale', n, flush=True)


def main():
    global BASE, BIN_BASE, BIN_CAND
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', default=str(BASE)); ap.add_argument('--scales', default='100000,500000,1000000,5000000,10000000')
    a = ap.parse_args(); BASE = pathlib.Path(a.base)
    BASE.mkdir(parents=True, exist_ok=True)
    work = BASE / 'work'; work.mkdir(exist_ok=True)
    outfile = work / 'tracking_results.json'
    overall = json.loads(outfile.read_text()) if outfile.exists() else {}
    for n in [int(x) for x in a.scales.split(',') if x.strip()]:
        if str(n) in overall: continue
        scale_bench(n, work, overall)
    print('TRACKING_COMPLETE', flush=True)


if __name__ == '__main__':
    main()
