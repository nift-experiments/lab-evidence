#!/usr/bin/env python3
"""Direct v4.22/v4.23/v4.24 explicit-target comparison on identical website fixtures."""
import argparse, hashlib, json, os, pathlib, re, shutil, statistics, sys, tempfile
ROOT = pathlib.Path(os.environ.get('WEBSITE_SUITE', '/opt/campaign/website'))
sys.path.insert(0, str(ROOT / 'scripts'))
import benchmark as legacy
import campaign as basecampaign
from campaign_measure import measure, isolated_env, identity

VERSIONS = {
    'v4.22.0': '/opt/campaign/tools/bin/nift-4.22.0',
    'v4.23.0': '/opt/campaign/tools/bin/nift-4.23.0',
    'v4.24.0': '/opt/campaign/tools/bin/nift',
}


def parse_built(stdout):
    text = stdout.decode(errors='replace')
    if 'up to date' in text: return 0
    m = re.search(r'all (\d+) specified files built successfully', text)
    if m: return int(m.group(1))
    m = re.search(r'(\d+) files? (?:re)?built successfully', text)
    if m: return int(m.group(1))
    return None


def tree_digest(cwd):
    out = cwd / 'public'; h = hashlib.sha256(); files = 0; total = 0
    for p in sorted(out.rglob('*')):
        if p.is_file():
            b = p.read_bytes(); h.update(str(p.relative_to(out)).encode()); h.update(b'\0'); h.update(b)
            files += 1; total += len(b)
    return {'sha256': h.hexdigest(), 'files': files, 'bytes': total}


def make_fixture(base, pages, binary):
    cwd, cmd, outputs = legacy.nift_fixture(base, pages, binary)
    p = cwd / '.nift/config.json'; c = json.loads(p.read_text()); c['config']['build-threads'] = -1; p.write_text(json.dumps(c))
    return cwd


def run(cmd, cwd, env, timeout=120):
    rec, out, err = measure(cmd, cwd, env, timeout)
    rec.update(command=cmd, stdout_tail=out.decode(errors='replace')[-500:], stderr_tail=err.decode(errors='replace')[-800:], built=parse_built(out))
    if rec['exit_code'] or rec['timeout']:
        raise RuntimeError(f'failed {cmd}: {rec}')
    return rec


def stats(rows):
    xs = sorted(r['wall_ms'] for r in rows); rs = sorted(r['peak_rss_kib'] for r in rows if r.get('peak_rss_kib') is not None)
    return {'samples': len(rows), 'median_ms': statistics.median(xs), 'min_ms': min(xs), 'max_ms': max(xs),
            'median_peak_rss_kib': statistics.median(rs) if rs else None}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--output', required=True); ap.add_argument('--samples', type=int, default=5); ap.add_argument('--warmups', type=int, default=1)
    a = ap.parse_args(); dest = pathlib.Path(a.output); dest.parent.mkdir(parents=True, exist_ok=True)
    result = {'schema': 1, 'versions': {k: identity(v, ['--version']) for k, v in VERSIONS.items()},
              'samples': a.samples, 'warmups': a.warmups,
              'notes': ['Identical website-generator minimal fixtures per version; all-core, build-threads=-1; separate copies per version to avoid state-format interference; rotated measurement order.',
                        'Explicit targeted builds always rebuild the named target; multiple target uses root plus nine record pages.'],
              'fixtures': {}}
    def save(): dest.write_text(json.dumps(result, indent=2) + '\n')
    with tempfile.TemporaryDirectory(prefix='target-compare-') as td:
        base = pathlib.Path(td); env = isolated_env(base / 'home')
        for pages in (100, 1000, 10000):
            entry = {'pages': pages, 'full_build': {}, 'operations': {}}
            roots = {}; baseline = {}
            for label, binary in VERSIONS.items():
                cwd = make_fixture(base / f'{pages}' / label, pages, binary)
                full = run([binary, 'build', '--all'], cwd, env, timeout=600)
                full['validation'] = basecampaign.validate('Nift', cwd, pages)
                if full.get('built') != pages: raise RuntimeError(f'full built {full.get("built")} != {pages}')
                entry['full_build'][label] = full
                roots[label] = cwd; baseline[label] = tree_digest(cwd)
            operations = [
                ('targeted_no_change_record', lambda cwd, label, rnd: ([VERSIONS[label], 'build', 'page-1'], None)),
                ('targeted_root', lambda cwd, label, rnd: ([VERSIONS[label], 'build', '/'], None)),
                ('multiple_targets_10', lambda cwd, label, rnd: ([VERSIONS[label], 'build', '/', *[f'page-{i}' for i in range(1, 10)]], None)),
                ('targeted_after_content_change', lambda cwd, label, rnd: ('edit', rnd)),
            ]
            for opname, spec in operations:
                job = {'samples': []}
                labels = list(VERSIONS)
                for rnd in range(a.warmups + a.samples):
                    order = labels if rnd % 2 == 0 else list(reversed(labels))
                    for label in order:
                        cwd = roots[label]
                        s = spec(cwd, label, rnd)
                        if s[0] == 'edit':
                            leaf = cwd / 'content/page-1.html'
                            orig = leaf.read_text()
                            marker = f'TC-{pages}-{label}-{rnd}'
                            leaf.write_text(f'<h1>Page 1</h1><p>Equivalent benchmark content.</p><!--{marker}-->')
                            legacy.force_mtime_change(leaf, rnd + 10)
                            rec, out, err = measure([VERSIONS[label], 'build', 'page-1'], cwd, env, 120)
                            rec.update(command=[VERSIONS[label], 'build', 'page-1'], stdout_tail=out.decode(errors='replace')[-300:], stderr_tail=err.decode(errors='replace')[-500:], built=parse_built(out))
                            if rec['exit_code'] or rec['timeout']: raise RuntimeError(f'{opname} failed {rec}')
                            out_text = (cwd / 'public/page-1.html').read_text()
                            correct = marker in out_text
                            # Verify other pages unchanged then restore.
                            d = tree_digest(cwd)
                            leaf.write_text(orig)
                            legacy.force_mtime_change(leaf, rnd + 1000)
                            restore = run([VERSIONS[label], 'build', 'page-1'], cwd, env, 120)
                            restored_ok = tree_digest(cwd) == baseline[label]
                            if not correct or not restored_ok: raise RuntimeError(f'{opname} correctness failed {label} {rnd} marker={correct} restored={restored_ok}')
                            rec.update(round=rnd, warmup=rnd < a.warmups, correct=True, marker=marker, restore_ms=restore['wall_ms'], output_files=d['files'])
                        else:
                            cmd = s[0]
                            rec, out, err = measure(cmd, cwd, env, 120)
                            rec.update(command=cmd, stdout_tail=out.decode(errors='replace')[-300:], stderr_tail=err.decode(errors='replace')[-500:], built=parse_built(out))
                            if rec['exit_code'] or rec['timeout']: raise RuntimeError(f'{opname} failed {rec}')
                            d = tree_digest(cwd)
                            expected_built = 1 if opname in ('targeted_no_change_record', 'targeted_root') else 10
                            correct = (rec.get('built') == expected_built and d == baseline[label])
                            if not correct: raise RuntimeError(f'{opname} correctness failed {label} {rnd} built={rec.get("built")} digest={d == baseline[label]}')
                            rec.update(round=rnd, warmup=rnd < a.warmups, correct=True, output_files=d['files'])
                        job['samples'].append(rec)
                        save()
                measured = [r for r in job['samples'] if not r['warmup']]
                job['summary'] = stats(measured)
                entry['operations'][opname] = job
                save()
            result['fixtures'][str(pages)] = entry
            save()
            for cwd in roots.values(): shutil.rmtree(cwd, ignore_errors=True)
    print('TARGETED_WEBSITE_DONE', flush=True)

if __name__ == '__main__': main()
