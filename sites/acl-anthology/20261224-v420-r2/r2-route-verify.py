#!/usr/bin/env python3
import json, sqlite3, gzip
from pathlib import Path
ROOT = Path('/root/r2')
EXPECTED = [l.strip() for l in open('/root/bench/upstream-routes.txt') if l.strip()]
out = {'checked_at': None, 'projects': {}}
for name in ('faithful', 'agent'):
    proj = ROOT / name
    pub = proj / 'public'
    missing = []
    for r in EXPECTED:
        if r.endswith('/'):
            p = pub / r.strip('/') / 'index.html'
        else:
            p = pub / r.lstrip('/')
        if not p.is_file():
            missing.append(r)
    # actual route set from public html files
    actual = set()
    for p in pub.rglob('*.html'):
        rel = p.relative_to(pub).as_posix()
        if rel == 'index.html':
            actual.add('/index.html')
        elif rel.endswith('/index.html'):
            actual.add('/' + rel[:-len('index.html')])
        else:
            actual.add('/' + rel)
    expected = set(EXPECTED)
    extra = sorted(actual - expected)
    missing_sorted = sorted(missing)
    db = proj / '.nift/acl-state.sqlite'
    conn = sqlite3.connect(db)
    missing_authors = conn.execute(
        "SELECT COUNT(*) FROM papers p, json_each(p.authors) j LEFT JOIN people pe ON pe.pid=j.value WHERE pe.pid IS NULL"
    ).fetchone()[0]
    alias_count = 0
    import collections
    for (rec,) in conn.execute("SELECT record FROM people"):
        alias_count += len(json.loads(rec).get('aliases', []) or [])
    conn.close()
    p_path = proj / 'public/1952.earlymt-1.1/index.html'
    v_path = proj / 'public/volumes/1952.earlymt-1/index.html'
    person_path = proj / 'public/people/leon-dostert/index.html'
    sample_ok = (p_path.exists() and "citation_title" in p_path.read_text() and "Translation" in p_path.read_text()
                 and 'https://aclanthology.org/1952.earlymt-1.1/' in p_path.read_text()
                 and v_path.exists() and '/volumes/1952.earlymt-1.bib' in v_path.read_text()
                 and person_path.exists() and 'Léon' in person_path.read_text())
    bib_ok = (pub/'anthology.bib').exists() and (pub/'anthology.bib.gz').exists() and (pub/'anthology+abstracts.bib.gz').exists()
    out['projects'][name] = {
        'expected_routes': len(EXPECTED),
        'missing_routes': len(missing_sorted),
        'missing_sample': missing_sorted[:20],
        'extra_routes': len(extra),
        'extra_sample': extra[:20],
        'missing_author_ids': missing_authors,
        'alias_redirect_count': alias_count,
        'sample_page_checks': bool(sample_ok),
        'citation_bundles_present': bool(bib_ok),
    }
Path('/root/bench/r2-full/route-verification.json').write_text(json.dumps(out, indent=2) + '\n')
print(json.dumps(out, indent=2))
