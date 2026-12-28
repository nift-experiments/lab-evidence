#!/usr/bin/env python3
"""Supplemental website shared-data incremental benchmark for Nift v4.23.0."""
import argparse, hashlib, json, os, statistics, sys, tempfile
from pathlib import Path

ROOT = Path(os.environ.get('WEBSITE_SUITE', '/opt/campaign/website'))
sys.path.insert(0, str(ROOT / 'scripts'))
import fixtures_methodology as fx
import cgroup_measure as cgm
import campaign_measure as legacy_measure


def tree_digest(root):
    out = root / 'public'
    h = hashlib.sha256()
    files = 0
    total = 0
    for p in sorted(out.rglob('*')):
        if p.is_file():
            b = p.read_bytes()
            h.update(str(p.relative_to(out)).encode()); h.update(b'\0'); h.update(b)
            files += 1; total += len(b)
    return {'sha256': h.hexdigest(), 'files': files, 'bytes': total}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--nift', required=True)
    ap.add_argument('--node-project', required=True)
    ap.add_argument('--pages', default='1000,10000')
    ap.add_argument('--samples', type=int, default=3)
    ap.add_argument('--warmups', type=int, default=1)
    ap.add_argument('--output', required=True)
    a = ap.parse_args()
    tools = {'nift': str(Path(a.nift).resolve()), 'node_project': str(Path(a.node_project).resolve())}
    result = {
        'schema': 1,
        'workload': 'Nift shared JSON data change invalidating every page (documentation profile)',
        'samples': a.samples, 'warmups': a.warmups,
        'tool': legacy_measure.identity(tools['nift'], ['--version']),
        'cases': [],
    }
    dest = Path(a.output); dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='shared-data-') as td:
        base = Path(td)
        for pages in [int(x) for x in a.pages.split(',') if x.strip()]:
            rows = []
            for rnd in range(a.warmups + a.samples):
                f = fx.make_fixture('Nift', 'documentation', base / str(pages) / str(rnd), pages, tools)
                env = legacy_measure.isolated_env(f['cwd'] / '.bench-home')
                env['CI'] = '1'; env.pop('GOMAXPROCS', None)
                rec0, _, err0 = cgm.run(f['build_cmd'], f['cwd'], env, timeout=1200,
                                        label='shared-data-baseline', monitor_interval=10.0)
                if rec0['exit_code'] or rec0['timeout']:
                    raise RuntimeError(f'baseline failed: {err0[-500:]}')
                marker = f'Shared data marker {pages}-{rnd}'
                fx.mutate_shared_data(f, marker)
                rec, _, err = cgm.run([tools['nift'], 'build'], f['cwd'], env, timeout=1200,
                                      label='shared-data-incremental', monitor_interval=0.1)
                if rec['exit_code'] or rec['timeout']:
                    raise RuntimeError(f'incremental failed: {err[-1000:]}')
                fx.validate(f)
                pub = f['cwd'] / f['output_rel']
                marker_pages = 0
                for i in (0, 1, 2, pages - 1):
                    p = pub / ('index.html' if i == 0 else f'page-{i}.html')
                    if marker in p.read_text():
                        marker_pages += 1
                if marker_pages != 4:
                    raise RuntimeError(f'shared data marker missing on checked pages: {marker_pages}/4')
                before = tree_digest(f['cwd'])
                full, _, fullerr = cgm.run(f['build_cmd'], f['cwd'], env, timeout=1200,
                                           label='shared-data-full-reference', monitor_interval=10.0)
                if full['exit_code'] or full['timeout']:
                    raise RuntimeError(f'full rebuild failed: {fullerr[-500:]}')
                after = tree_digest(f['cwd'])
                if before != after:
                    raise RuntimeError('incremental shared-data output differs from full rebuild')
                rec.update(round=rnd, warmup=rnd < a.warmups, correct=True,
                           marker='shared data changed on every page', output_digest=before,
                           full_reference_equal=True, command=[tools['nift'], 'build'])
                rows.append(rec)
                print('shared-data', pages, rnd, rec.get('wall_ms'), flush=True)
            measured = [r for r in rows if not r['warmup']]
            def stats(fn):
                vals = [fn(r) for r in measured if fn(r) is not None]
                return {'median': statistics.median(vals), 'min': min(vals), 'max': max(vals), 'n': len(vals)}
            result['cases'].append({
                'pages': pages,
                'wall_ms': stats(lambda r: r.get('wall_ms')),
                'peak_rss_kib': stats(lambda r: r.get('peak_rss_kib')),
                'cgroup_exact_peak_bytes': stats(lambda r: r.get('cgroup', {}).get('exact_memory_peak_bytes')),
                'estimated_working_set_bytes': stats(lambda r: r.get('cgroup', {}).get('sampled_peak_working_set_bytes')),
                'output': measured[-1].get('output_digest'),
                'full_reference_equal': all(r.get('full_reference_equal') for r in measured),
                'samples': measured,
            })
    result['publishable'] = all(c['full_reference_equal'] for c in result['cases'])
    dest.write_text(json.dumps(result, indent=2) + '\n')
    if not result['publishable']:
        raise SystemExit('shared-data benchmark failed correctness')


if __name__ == '__main__':
    main()
