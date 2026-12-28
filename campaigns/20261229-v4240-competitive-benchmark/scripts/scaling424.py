#!/usr/bin/env python3
"""v4.24 large-project scaling: full builds, global validation, targeted, batch and metadata."""
import argparse, hashlib, json, multiprocessing as mp, os, pathlib, re, shutil, statistics, subprocess, sys, time
sys.path.insert(0, '/root/bench')
import cgroup_measure as cgm

ROOT = pathlib.Path('/data/scale')
OUT = pathlib.Path('/root/out/scaling_results.json')
BINS = {
    'v422': pathlib.Path('/root/v424big/nift-v422'),
    'v423': pathlib.Path('/root/v424big/nift-v423'),
    'v424': pathlib.Path('/root/v424big/nift-v424'),
}
ENV = dict(os.environ, NIFT_INFO_PACK_THRESHOLD='20000', NIFT_VM='0')
PROFILES = {
    'nhm': {'prefix': 'specimens', 'shards': 1, 'title': lambda i: f'Specimen {i} Author, 1900'},
    'smithsonian': {'prefix': 'r', 'shards': 256, 'title': lambda i: ''},
}


def name_for(profile, i):
    p = PROFILES[profile]
    if p['shards'] == 1: return f"{p['prefix']}/{i}"
    return f"{p['prefix']}/{i % p['shards']:02x}/{i}"


def content_rel(profile, i): return pathlib.Path('content') / (name_for(profile, i) + '.html')
def output_rel(profile, i): return pathlib.Path('public') / (name_for(profile, i) + '.html')


def built_count(stdout):
    if 'up to date' in stdout: return 0
    for pat in (r'all (\d+) specified files built successfully', r'(\d+) of (\d+) files built successfully',
                r'(\d+) files? rebuilt successfully', r'(\d+) files? built successfully'):
        m = re.search(pat, stdout)
        if m: return int(m.group(1))
    return None


def slim(rec):
    cg = rec.get('cgroup') or {}
    return {
        'wall_ms': rec.get('wall_ms'), 'timeout': bool(rec.get('timeout')),
        'exit_code': rec.get('exit_code'), 'built': built_count(rec.get('_stdout', '')),
        'peak_rss_kib': rec.get('peak_rss_kib'), 'cpu_ms': rec.get('cpu_ms'),
        'cgroup_exact_peak_bytes': cg.get('exact_memory_peak_bytes'),
        'sampled_peak_working_set_bytes': cg.get('sampled_peak_working_set_bytes'),
        'sampled_max_current_bytes': cg.get('sampled_max_current_bytes'),
        'peak_processes': cg.get('peak_processes'), 'peak_threads': cg.get('peak_threads'),
        'memory_events': cg.get('memory_events'),
        'stdout_tail': rec.get('_stdout', '')[-1000:], 'stderr_tail': rec.get('_stderr', '')[-1200:],
    }


def run_cmd(bin_label, args, cwd, timeout=14400, monitor=0.1, drop_caches=False, env_extra=None):
    env = dict(ENV); env.update(env_extra or {})
    t0 = time.perf_counter()
    try:
        rec, out, err = cgm.run([str(BINS[bin_label]), *args], str(cwd), env, timeout=timeout,
                                label=f'{bin_label}-' + '-'.join(str(a) for a in args[:2]),
                                monitor_interval=monitor, drop_caches=drop_caches)
    except Exception as exc:
        return {'error': str(exc), 'exit_code': None, 'wall_ms': None, 'timeout': True, 'built': None}
    stdout = out.decode(errors='replace'); stderr = err.decode(errors='replace')
    rec = dict(rec); rec['_stdout'] = stdout; rec['_stderr'] = stderr
    r = slim(rec); r['binary'] = bin_label; r['args'] = args
    return r


def must(bin_label, args, cwd, label='', timeout=14400, monitor=0.1, drop_caches=False, env_extra=None, expect_built=None):
    r = run_cmd(bin_label, args, cwd, timeout=timeout, monitor=monitor, drop_caches=drop_caches, env_extra=env_extra)
    if r.get('timeout') or r.get('exit_code') != 0:
        raise RuntimeError(f'{bin_label} {args} {label} failed: {r}')
    if expect_built is not None and r.get('built') is not None and r['built'] != expect_built:
        raise RuntimeError(f'{bin_label} {args} {label} expected built={expect_built}, got {r["built"]}: {r.get("stdout_tail", "")[-300:]}')
    return r


def median(vals):
    vals = [v for v in vals if v is not None]
    return statistics.median(vals) if vals else None


def summary_samples(rows):
    return {
        'samples': rows, 'n': len(rows),
        'median_ms': median([r.get('wall_ms') for r in rows]),
        'min_ms': min([r['wall_ms'] for r in rows if r.get('wall_ms') is not None], default=None),
        'max_ms': max([r['wall_ms'] for r in rows if r.get('wall_ms') is not None], default=None),
        'median_rss_kib': median([r.get('peak_rss_kib') for r in rows]),
        'median_cgroup_exact_peak_bytes': median([r.get('cgroup_exact_peak_bytes') for r in rows]),
    }


def nift_sizes(root):
    out = {}
    for rel in ('.nift/tracked.json', '.nift/public/tracked-cache.bin', '.nift/public/tracking-index.bin',
                '.nift/public/tracked-overlay.bin', '.nift/public/page-cache.bin', '.nift/public/page-cache-delta.bin',
                '.nift/public/authoritative-fast.bin', '.nift/public/sidecar-cache.bin', '.nift/public/authoritative-metadata'):
        p = root / rel; out[rel] = p.stat().st_size if p.exists() else 0
    total = 0; count = 0
    for p in (root / '.nift').rglob('*'):
        if p.is_file(): total += p.stat().st_size; count += 1
    out['_nift_total_bytes'] = total; out['_nift_file_count'] = count
    return out


def check_samples(profile, root, n):
    rows = []
    for i in (0, n // 2, n - 1):
        p = root / output_rel(profile, i); ok = p.exists()
        txt = p.read_text(errors='replace') if ok else ''
        rows.append({'i': i, 'exists': ok, 'bytes': len(txt), 'name_present': name_for(profile, i) in txt,
                     'title_present': (PROFILES[profile]['title'](i) in txt) if PROFILES[profile]['title'](i) else True,
                     'content_present': 'body text' in txt or 'Added batch page' in txt})
    return rows


def link_range(args):
    src_root_s, dst_root_s, profile, a, b = args
    src = pathlib.Path(src_root_s); dst = pathlib.Path(dst_root_s)
    for i in range(a, b):
        c = content_rel(profile, i); d = dst / c; d.parent.mkdir(parents=True, exist_ok=True)
        s = src / c
        try: os.link(s, d)
        except FileNotFoundError: d.write_text('<p>body text missing</p>\n')
    return b - a


def source_generate(profile, n, root):
    if root.exists(): shutil.rmtree(root)
    t0 = time.perf_counter()
    cmd = [sys.executable, '/root/bench/gen_simple_scale.py', '--profile', profile, '--scale', str(n), '--root', str(root),
           '--workers', '6', '--threads', '6', '--mode', 'modified']
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=28800)
    if p.returncode != 0: raise RuntimeError('gen_workload failed: ' + p.stderr[-1500:])
    info = json.loads(p.stdout.strip().splitlines()[-1]); info['generation_wall_s'] = time.perf_counter() - t0
    return info


def load_results():
    if OUT.exists(): return json.loads(OUT.read_text())
    return {
        'meta': {
            'host': os.uname().nodename, 'kernel': os.uname().release, 'started_at': time.time(),
            'env': {k: v for k, v in ENV.items() if k.startswith('NIFT_')},
            'binaries': {k: {'path': str(v), 'sha256': hashlib.sha256(v.read_bytes()).hexdigest()} for k, v in BINS.items()},
            'setup': {'NIFT_INFO_PACK_THRESHOLD': '20000', 'NIFT_VM': '0', 'build_threads': 6,
                      'note': 'Content-only NHM-shaped flat and Smithsonian-shaped 256-shard fixtures generated by gen_simple_scale.py; synthetic fixtures distinct from real migration corpora.'},
        },
        'fixtures': {},
    }


def save_results(results):
    tmp = OUT.with_suffix('.tmp'); tmp.write_text(json.dumps(results, indent=2) + '\n'); tmp.replace(OUT)


def log(msg):
    line = f"[{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}] {msg}"
    print(line, flush=True)
    with pathlib.Path('/root/out/scaling.log').open('a') as f: f.write(line + '\n')


def prepare(profile, n, args):
    key = f'{profile}-{n}'; root = ROOT / key
    full = {}
    if not (root / '.nift/tracked.json').exists():
        log(f'generate {key}')
        gen = source_generate(profile, n, root)
        log(f'generated {key}: {gen}')
    else:
        gen = {'reused': True}
    # Full build memory/time comparisons.
    if n <= args.full_v423_max:
        log(f'full v423 {key}')
        full['v423'] = must('v423', ['build', '--all'], root, label='full', timeout=28800, monitor=0.25)
        checks = check_samples(profile, root, n)
        if not all(x['exists'] and x['name_present'] and x['title_present'] and x['content_present'] for x in checks):
            raise RuntimeError(f'sample check failed v423 {key}: {checks}')
        full['v423']['checks'] = checks
    if n <= args.full_v422_max:
        log(f'full v422 {key}')
        full['v422'] = must('v422', ['build', '--all'], root, label='full', timeout=28800, monitor=0.25)
        checks = check_samples(profile, root, n)
        if not all(x['exists'] and x['name_present'] and x['title_present'] and x['content_present'] for x in checks):
            raise RuntimeError(f'sample check failed v422 {key}: {checks}')
        full['v422']['checks'] = checks
    log(f'full v424 {key}')
    full['v424'] = must('v424', ['build', '--all'], root, label='full', timeout=28800, monitor=0.25)
    checks = check_samples(profile, root, n)
    if not all(x['exists'] and x['name_present'] and x['title_present'] and x['content_present'] for x in checks):
        raise RuntimeError(f'sample check failed v424 {key}: {checks}')
    full['v424']['checks'] = checks
    time.sleep(2.2)
    settle = run_cmd('v424', ['build'], root, timeout=7200, monitor=0.1)
    if settle.get('built') not in (0, None):
        raise RuntimeError(f'settle v424 built {settle.get("built")}')
    entry = {'profile': profile, 'pages': n, 'generation': gen, 'full_build': full,
             'settle_v424': settle, 'sizes_after_full': nift_sizes(root)}
    return root, entry


def measure_global(root, profile, n, entry, args):
    key = f'{profile}-{n}'; samples = 4 if n <= 1000000 else (3 if n <= 5000000 else 2)
    out = {}
    # Check/settle compatibility for both versions before interleaving.
    warm = {}
    for label in ('v423', 'v424'):
        r = run_cmd(label, ['build'], root, timeout=7200, monitor=0.1)
        warm[label] = r
    entry['open_warmup'] = warm
    # If v423 failed to see settled state, re-settle v424 then retry.
    if warm['v423'].get('built') not in (0, None):
        log(f'{key}: v423 open built {warm["v423"].get("built")}; re-settling with v423 then v424')
        run_cmd('v423', ['build'], root, timeout=7200, monitor=0.1)
        time.sleep(2.2)
        run_cmd('v424', ['build'], root, timeout=7200, monitor=0.1)
        time.sleep(2.2)
    for sec, argv in (('noop', ['build']), ('status', ['status'])):
        rows = {'v423': [], 'v424': []}
        for s in range(samples):
            order = ('v423', 'v424') if s % 2 == 0 else ('v424', 'v423')
            for label in order:
                r = must(label, argv, root, label=sec, timeout=7200, monitor=0.1)
                if sec == 'noop' and r.get('built') not in (0, None):
                    raise RuntimeError(f'global no-op built {r.get("built")} {label} {key}')
                rows[label].append(r)
        out[sec] = {label: summary_samples(rs) for label, rs in rows.items()}
    entry['global'] = out
    log('global ' + key + ' ' + ' '.join(f'{sec}:{label}={out[sec][label]["median_ms"]:.1f}ms/{out[sec][label]["median_rss_kib"]/1024:.0f}MiB' for sec in ('noop', 'status') for label in ('v423', 'v424')))


def measure_targeted(root, profile, n, entry, args):
    key = f'{profile}-{n}'; target = name_for(profile, 1)
    samples = 5 if n <= 1000000 else (3 if n <= 5000000 else 2)
    labels = ['v422', 'v423', 'v424']
    rows = {l: [] for l in labels}
    for l in labels:
        r = must(l, ['build', target], root, label='target-warm', timeout=7200, monitor=0.1)
        if r.get('built') != 1: raise RuntimeError(f'target warm {l} built {r.get("built")} {key}')
    for s in range(samples):
        order = labels[s % 3:] + labels[:s % 3] if s % 2 == 0 else list(reversed(labels[s % 3:] + labels[:s % 3]))
        for l in order:
            r = must(l, ['build', target], root, label='target-clean', timeout=7200, monitor=0.1)
            if r.get('built') != 1: raise RuntimeError(f'target clean {l} built {r.get("built")} {key}')
            rows[l].append(r)
    entry['targeted_clean'] = {l: summary_samples(rs) for l, rs in rows.items()}
    # Architectural stats diagnostics (not timed).
    diag = {}
    for l in labels:
        r = run_cmd(l, ['build', target], root, timeout=3600, monitor=0.1,
                    env_extra={'NIFT_TARGETED_STATS': '1', 'NIFT_PACK_STATS': '1'})
        diag[l] = {'exit_code': r.get('exit_code'), 'stdout_tail': r.get('stdout_tail'), 'stderr_tail': r.get('stderr_tail')}
    entry['targeted_stats_diagnostic'] = diag
    # Edit and restore, interleaved 2 reps.
    er = {l: [] for l in labels}; orig = (root / content_rel(profile, 1)).read_text(); op = root / output_rel(profile, 1)
    for rep in range(2):
        order = labels if rep % 2 == 0 else list(reversed(labels))
        for l in order:
            marker = f'TARGET-EDIT-{l}-{profile}-{n}-{rep}'
            (root / content_rel(profile, 1)).write_text(orig + f'\n<!--{marker}-->\n')
            e = must(l, ['build', target], root, label='target-edit', timeout=7200, monitor=0.05)
            if e.get('built') != 1 or marker not in op.read_text(errors='replace'):
                raise RuntimeError(f'target edit correctness {l} {key} built={e.get("built")}')
            (root / content_rel(profile, 1)).write_text(orig)
            rs = must(l, ['build', target], root, label='target-restore', timeout=7200, monitor=0.05)
            if rs.get('built') != 1 or marker in op.read_text(errors='replace'):
                raise RuntimeError(f'target restore correctness {l} {key} built={rs.get("built")}')
            er[l].append({'edit': e, 'restore': rs})
    entry['targeted_edit_restore'] = {
        l: {'samples': vals,
            'edit_median_ms': median([x['edit'].get('wall_ms') for x in vals]),
            'restore_median_ms': median([x['restore'].get('wall_ms') for x in vals]),
            'edit_median_rss_kib': median([x['edit'].get('peak_rss_kib') for x in vals]),
            'restore_median_rss_kib': median([x['restore'].get('peak_rss_kib') for x in vals])}
        for l, vals in er.items()}
    # Multiple explicitly targeted pages.
    counts = [10, 100] + ([1000] if n == 1000000 else [])
    multi = {}
    for count in counts:
        names = [name_for(profile, i) for i in range(count)]
        multi[str(count)] = {}
        for l in labels:
            recs = []
            for s in range(2 if n <= 1000000 else 1):
                r = must(l, ['build', *names], root, label=f'multi-{count}', timeout=7200, monitor=0.1)
                if r.get('built') != count: raise RuntimeError(f'multi {l} {count} built {r.get("built")} {key}')
                for i in (0, count - 1):
                    if not (root / output_rel(profile, i)).is_file(): raise RuntimeError(f'multi output missing {key} {i}')
                recs.append(r)
            multi[str(count)][l] = summary_samples(recs)
    entry['multi_targets'] = multi
    log('targeted ' + key + ' ' + ' '.join(f'{l}={entry["targeted_clean"][l]["median_ms"]:.1f}ms/{entry["targeted_clean"][l]["median_rss_kib"]/1024:.1f}MiB' for l in labels))


def add_pages_files(root, profile, start, k):
    p = PROFILES[profile]; written = []
    for j in range(k):
        i = start + j; c = root / content_rel(profile, i); c.parent.mkdir(parents=True, exist_ok=True)
        c.write_text(f'<p>Added batch page {i}</p>\n'); written.append((i, name_for(profile, i)))
    return written


def measure_batch(root, profile, n, entry, args):
    if n > args.batch_max: return
    key = f'{profile}-{n}'; k = 1000; out = {}
    for l in ('v423', 'v424'):
        start = n
        written = add_pages_files(root, profile, start, k)
        mf = root / f'.batch-add-{l}.jsonl'
        with mf.open('w') as f:
            for idx, nm in written:
                f.write(json.dumps({'op': 'add', 'name': nm, 'title': PROFILES[profile]['title'](idx), 'template': 'templates/record.html'}, separators=(',', ':')) + '\n')
        tb = must(l, ['track', '--batch', str(mf)], root, label='batch-add-track', timeout=1800, monitor=0.1)
        rb = must(l, ['build'], root, label='batch-add-build', timeout=7200, monitor=0.1)
        out_file = root / output_rel(profile, start)
        sample_ok = out_file.exists() and f'Added batch page {start}' in out_file.read_text(errors='replace')
        if rb.get('built') != k or not sample_ok:
            raise RuntimeError(f'batch add build {l} {key} built={rb.get("built")} sample_ok={sample_ok}')
        names = [nm for _, nm in written]
        tr = must(l, ['rm', *names], root, label='batch-rm', timeout=1800, monitor=0.1)
        rr = must(l, ['build'], root, label='batch-rm-build', timeout=7200, monitor=0.1)
        removed_ok = not out_file.exists(); content_removed = not (root / content_rel(profile, start)).exists()
        if not removed_ok or not content_removed:
            raise RuntimeError(f'page removal {l} {key} left stale output out={not removed_ok} content={not content_removed}')
        for j in range(k):
            p = root / content_rel(profile, start + j)
            if p.exists(): p.unlink()
        if mf.exists(): mf.unlink()
        out[l] = {'pages': k, 'track_add': tb, 'build_add': rb, 'rm_remove': tr, 'build_after_rm': rr,
                  'add_sample_ok': sample_ok, 'removed_no_stale': removed_ok, 'content_removed': content_removed}
        log(f'batch {key} {l}: track={tb["wall_ms"]:.1f}ms build={rb["wall_ms"]:.1f}ms rm={tr["wall_ms"]:.1f}ms after={rr["wall_ms"]:.1f}ms')
    entry['batch_add_remove'] = out


def measure_cold_shared(root, profile, n, entry, args):
    key = f'{profile}-{n}'
    if n <= args.cold_max:
        entry['cold_noop'] = {}
        for l in ('v423', 'v424'):
            r = must(l, ['build'], root, label='cold-noop', timeout=7200, monitor=0.25, drop_caches=True)
            if r.get('built') not in (0, None): raise RuntimeError(f'cold noop {l} built {r.get("built")} {key}')
            entry['cold_noop'][l] = r
    if n <= args.shared_max:
        tpl = root / 'templates/record.html'; orig = tpl.read_text()
        entry['shared_template_change'] = {}
        for l in ('v423', 'v424'):
            tpl.write_text(orig.replace('</main>', f'<p>SHARED-{l}-{n}</p></main>'))
            r = must(l, ['build'], root, label='shared-template', timeout=7200, monitor=0.25)
            if r.get('built') != n: raise RuntimeError(f'shared template {l} built {r.get("built")} expected {n} {key}')
            sample = (root / output_rel(profile, 0)).read_text(errors='replace')
            if f'SHARED-{l}-{n}' not in sample: raise RuntimeError('shared template marker missing')
            entry['shared_template_change'][l] = r
            log(f'shared template {key} {l}: {r["wall_ms"]/1000:.1f}s')
        tpl.write_text(orig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--profiles', default='nhm,smithsonian')
    ap.add_argument('--sizes', default='100000,500000,1000000,5000000,10000000')
    ap.add_argument('--full-v422-max', type=int, default=100000)
    ap.add_argument('--full-v423-max', type=int, default=5000000)
    ap.add_argument('--batch-max', type=int, default=1000000)
    ap.add_argument('--cold-max', type=int, default=1000000)
    ap.add_argument('--shared-max', type=int, default=500000)
    a = ap.parse_args()
    results = load_results()
    for profile in [x.strip() for x in a.profiles.split(',') if x.strip()]:
        for n in [int(x) for x in a.sizes.split(',') if x.strip()]:
            key = f'{profile}-{n}'
            if key in results['fixtures'] and results['fixtures'][key].get('complete'):
                log(f'skip complete {key}'); continue
            root, entry = prepare(profile, n, a)
            results['fixtures'][key] = entry; save_results(results)
            measure_global(root, profile, n, entry, a); save_results(results)
            measure_targeted(root, profile, n, entry, a); save_results(results)
            measure_batch(root, profile, n, entry, a); save_results(results)
            measure_cold_shared(root, profile, n, entry, a); save_results(results)
            entry['sizes_final'] = nift_sizes(root)
            entry['complete'] = True; save_results(results)
            log(f'complete {key}')
            # Keep large fixture state on disk for possible follow-up; cleanup handled manually if needed.
    results['meta']['finished_at'] = time.time(); save_results(results)
    log('SCALING_COMPLETE')

if __name__ == '__main__': main()
