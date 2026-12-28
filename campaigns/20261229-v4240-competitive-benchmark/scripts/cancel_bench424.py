#!/usr/bin/env python3
"""v4.24 graceful cancellation, resume and conservative-fallback benchmark (official release)."""
import argparse, fcntl, hashlib, json, os, pathlib, re, select, signal, struct, statistics, subprocess, sys, termios, time
sys.path.insert(0, '/root/bench')
import cgroup_measure as cgm

ROOT = pathlib.Path('/data/scale')
OUTDIR = pathlib.Path('/root/out'); OUTDIR.mkdir(parents=True, exist_ok=True)
RESULTS_PATH = OUTDIR / 'cancel_results.json'
ENV = dict(os.environ, NIFT_INFO_PACK_THRESHOLD='20000', NIFT_VM='0', TERM='xterm-256color')
for k in list(ENV):
    if k.startswith('NIFT_TEST_PAUSE') or k == 'NIFT_CANCEL_GRACE_MS':
        ENV.pop(k, None)
TARGET = 'specimens/1'
BINS = {
    'v4.24.0': pathlib.Path('/root/in/nift'),
    'v4.23.0': pathlib.Path('/root/in/nift-4.23.0'),
}

ap = argparse.ArgumentParser()
ap.add_argument('--sizes', default='100000,1000000')
ap.add_argument('--points', default='0.1,0.5,0.9')
ap.add_argument('--binary', default='v4.24.0')
a = ap.parse_args()


def log(msg):
    line = f"[{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}] {msg}"
    print(line, flush=True)
    with (OUTDIR / 'cancel_bench.log').open('a') as f:
        f.write(line + '\n')


def built_count(stdout):
    if 'up to date' in stdout:
        return 0
    for pat in (r'all (\d+) specified files built successfully', r'(\d+) of (\d+) files built successfully',
                r'(\d+) files? rebuilt successfully', r'(\d+) files? built successfully'):
        m = re.search(pat, stdout)
        if m:
            return int(m.group(1))
    return None


def run_measured(binary, argv, cwd, timeout=14400, use_cgroup=False, label='run'):
    if use_cgroup:
        rec, out, err = cgm.run([str(binary), *argv], cwd, ENV, timeout=timeout, label=label, monitor_interval=0.05)
        code = rec.get('exit_code')
        stdout = out.decode(errors='replace'); stderr = err.decode(errors='replace')
        return {
            'binary': binary.name, 'args': argv, 'wall_ms': rec.get('wall_ms'),
            'cpu_ms': rec.get('cpu_ms'), 'peak_rss_kib': rec.get('peak_rss_kib'),
            'cgroup_exact_peak_bytes': (rec.get('cgroup') or {}).get('exact_memory_peak_bytes'),
            'exit_code': code, 'built': built_count(stdout), 'signaled': code is not None and code < 0,
            'stdout_tail': stdout[-1200:], 'stderr_tail': stderr[-1200:],
        }
    out_path = OUTDIR / 'proc.out'; err_path = OUTDIR / 'proc.err'
    t0 = time.perf_counter()
    with out_path.open('wb') as of, err_path.open('wb') as ef:
        p = subprocess.Popen([str(binary), *argv], cwd=cwd, env=ENV, stdin=subprocess.DEVNULL,
                             stdout=of, stderr=ef, start_new_session=True)
        pid, status, usage = os.wait4(p.pid, 0)
        code = os.waitstatus_to_exitcode(status)
    stdout = out_path.read_text(errors='replace'); stderr = err_path.read_text(errors='replace')
    return {
        'binary': binary.name, 'args': argv, 'wall_ms': (time.perf_counter() - t0) * 1000.0,
        'cpu_ms': (usage.ru_utime + usage.ru_stime) * 1000.0, 'peak_rss_kib': usage.ru_maxrss,
        'exit_code': code, 'built': built_count(stdout), 'signaled': code < 0,
        'stdout_tail': stdout[-1200:], 'stderr_tail': stderr[-1200:],
    }


def metadata_bytes(root):
    p = root / '.nift'; total = 0
    for dirpath, dirs, files in os.walk(p):
        for name in files:
            try: total += os.stat(os.path.join(dirpath, name)).st_size
            except OSError: pass
    return total


def page_lists(root):
    p = root / '.nift/failed.json'
    if not p.exists(): return 0, 0, 0
    try: d = json.loads(p.read_text())
    except Exception: return -1, -1, p.stat().st_size
    return len(d.get('failed', [])), len(d.get('pending', [])), p.stat().st_size


def tree_digest(root):
    pub = root / 'public'; h = hashlib.sha256(); files = 0; total = 0
    for p in sorted(pub.rglob('*')):
        if p.is_file():
            b = p.read_bytes(); h.update(str(p.relative_to(pub)).encode()); h.update(b'\0'); h.update(b)
            files += 1; total += len(b)
    return {'sha256': h.hexdigest(), 'files': files, 'bytes': total}


def run_cancel_pty(binary, argv, root, fraction, baseline_s, sig=signal.SIGTERM, timeout=14400):
    master, slave = os.openpty()
    fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack('HHHH', 40, 120, 0, 0))
    pid = os.fork()
    if pid == 0:
        try:
            os.setsid(); fcntl.ioctl(slave, termios.TIOCSCTTY, 0)
            os.dup2(slave, 0); os.dup2(slave, 1); os.dup2(slave, 2)
            os.close(master); os.close(slave); os.chdir(root)
            os.execve(str(binary), [str(binary), *argv], ENV)
        except Exception:
            pass
        os._exit(127)
    os.close(slave)
    start = time.perf_counter(); buf = bytearray(); done = total = 0
    signalled_at = None; exit_at = None; status = usage = None
    while True:
        now = time.perf_counter()
        if exit_at is None:
            got = os.wait4(pid, os.WNOHANG)
            if got[0] == pid:
                status, usage = got[1], got[2]; exit_at = now
        r, _, _ = select.select([master], [], [], 0.02)
        if r:
            try: chunk = os.read(master, 65536)
            except OSError: chunk = b''
            if chunk:
                buf.extend(chunk); text = buf.decode('utf-8', 'replace')
                for m in re.finditer(r'(\d+)/(\d+)\s+(\d+)%', text):
                    d, t = int(m.group(1)), int(m.group(2))
                    if t: total, done = t, d
        if exit_at is not None:
            while True:
                r2, _, _ = select.select([master], [], [], 0.02)
                if not r2: break
                try: chunk = os.read(master, 65536)
                except OSError: break
                if not chunk: break
                buf.extend(chunk)
            break
        if time.perf_counter() - start > timeout:
            os.kill(pid, signal.SIGKILL); got = os.wait4(pid, 0); status, usage = got[1], got[2]
            exit_at = time.perf_counter(); break
        if signalled_at is None:
            threshold = max(1, int(total * fraction)) if total > 0 else None
            reached = threshold is not None and done >= threshold
            elapsed = time.perf_counter() - start
            if not reached and threshold is None and elapsed >= baseline_s * fraction:
                reached = True
            if reached:
                os.kill(pid, sig); signalled_at = time.perf_counter()
    os.close(master)
    code = os.waitstatus_to_exitcode(status)
    text = buf.decode('utf-8', 'replace'); clean = re.sub(r'\x1b\[[0-9;?]*[A-Za-z]', '', text)
    mdone = re.search(r'(\d+) pages? completed', clean); mrem = re.search(r'(\d+) pages? remaining', clean)
    return {
        'binary': binary.name, 'args': argv, 'fraction': fraction, 'signal': sig.name,
        'wall_ms': (exit_at - start) * 1000.0,
        'signal_to_exit_ms': (exit_at - signalled_at) * 1000.0 if signalled_at else None,
        'peak_rss_kib': usage.ru_maxrss if usage else None,
        'exit_code': code,
        'progress_done': done, 'progress_total': total,
        'summary_completed': int(mdone.group(1)) if mdone else None,
        'summary_remaining': int(mrem.group(1)) if mrem else None,
        'stdout_tail': clean[-1600:], 'stderr_tail': '',
    }


def load_results():
    if RESULTS_PATH.exists(): return json.loads(RESULTS_PATH.read_text())
    return {'meta': {'host': os.uname().nodename, 'kernel': os.uname().release,
                     'binaries': {k: {'path': str(v), 'sha256': hashlib.sha256(v.read_bytes()).hexdigest()} for k, v in BINS.items()}},
            'fixtures': {}}


def save_results(r):
    tmp = RESULTS_PATH.with_suffix('.tmp'); tmp.write_text(json.dumps(r, indent=2) + '\n'); tmp.replace(RESULTS_PATH)


def main():
    binary = BINS[a.binary]
    results = load_results(); points = [float(x) for x in a.points.split(',')]
    for n in [int(x) for x in a.sizes.split(',')]:
        root = ROOT / f'nhm-{n}'
        if not root.is_dir():
            log(f'missing fixture {root}'); continue
        key = f'nhm-{n}'; section = results['fixtures'].setdefault(key, {'pages': n, 'points': {}})
        # Prepare a clean settled v4.24 state, then compute the reference digest.
        prep = run_measured(binary, ['build', '--all'], root, timeout=14400, label='prep-full')
        if prep['exit_code'] != 0 or prep.get('built') != n:
            log(f'{key}: prep failed built={prep.get("built")} rc={prep["exit_code"]}'); continue
        ref = tree_digest(root)
        section['reference_output'] = ref
        log(f'{key}: prepared {ref["files"]} files metadata={metadata_bytes(root)}')
        full = run_measured(binary, ['build', '--all'], root, timeout=14400, use_cgroup=True, label='uninterrupted-full')
        full_digest = tree_digest(root)
        if full['exit_code'] != 0 or full.get('built') != n or full_digest != ref:
            log(f'{key}: uninterrupted full failed rc={full["exit_code"]} built={full.get("built")} digest_equal={full_digest == ref}')
            section['uninterrupted_full'] = full; save_results(results); continue
        section['uninterrupted_full'] = full
        section['metadata_after_full'] = metadata_bytes(root)
        baseline_s = full['wall_ms'] / 1000.0
        log(f'{key}: full {baseline_s:.2f}s rss={full["peak_rss_kib"]}KiB cgroup={full.get("cgroup_exact_peak_bytes")}')
        for frac in points:
            label = f'{int(frac*100)}%'; log(f'{key}: cancel at {label} start')
            before_meta = metadata_bytes(root)
            cancel = run_cancel_pty(binary, ['build', '--all'], root, frac, baseline_s)
            failed_n, pending_n, list_bytes = page_lists(root)
            after_cancel_meta = metadata_bytes(root)
            cancel.update({'failed_count': failed_n, 'pending_count': pending_n, 'failed_list_bytes': list_bytes,
                           'metadata_before': before_meta, 'metadata_after_cancel': after_cancel_meta,
                           'marker_exists': (root / '.nift/.unfinished').exists()})
            if cancel['exit_code'] != 143:
                log(f'{key} {label}: unexpected cancel exit {cancel["exit_code"]} {cancel["stdout_tail"][-200:]}')
                section['points'][label] = {'cancel': cancel}; save_results(results); continue
            resume = run_measured(binary, ['build'], root, timeout=14400, use_cgroup=True, label=f'resume-{label}')
            resumed_digest = tree_digest(root)
            actual_rebuilt = resume.get('built')
            unnecessary = (actual_rebuilt - pending_n) if (actual_rebuilt is not None and pending_n >= 0) else None
            time.sleep(2.2)
            noop = run_measured(binary, ['build'], root, timeout=3600, label=f'noop-{label}')
            targeted = run_measured(binary, ['build', TARGET], root, timeout=3600, label=f'targeted-{label}')
            # One real incremental content edit and restore after recovery.
            cp = root / 'content/specimens/2.html'; orig = cp.read_text()
            marker = f'POST-RESUME-EDIT-{n}-{label}'
            cp.write_text(orig + f'<!--{marker}-->\n')
            edit = run_measured(binary, ['build'], root, timeout=7200, label=f'edit-{label}')
            edit_out = root / 'public/specimens/2.html'
            edit_ok = edit.get('built') == 1 and edit_out.is_file() and marker in edit_out.read_text(errors='replace')
            cp.write_text(orig)
            restore = run_measured(binary, ['build'], root, timeout=7200, label=f'restore-{label}')
            restored_digest = tree_digest(root)
            entry = {
                'cancel': cancel, 'resume': resume, 'actual_rebuilt': actual_rebuilt,
                'pages_preserved': cancel.get('summary_completed') if cancel.get('summary_completed') is not None else (n - pending_n if pending_n >= 0 else None),
                'pages_pending': pending_n, 'unnecessary_rebuilt': unnecessary,
                'combined_ms': cancel['wall_ms'] + resume['wall_ms'],
                'overhead_vs_full_ms': (cancel['wall_ms'] + resume['wall_ms']) - baseline_s * 1000.0,
                'output_equal_reference': resumed_digest == ref,
                'output_digest_after_resume': resumed_digest,
                'noop': noop, 'targeted': targeted, 'incremental_edit': edit, 'incremental_edit_correct': edit_ok,
                'incremental_restore': restore, 'digest_after_restore_equal_reference': restored_digest == ref,
                'failed_list_cleared': not (root / '.nift/failed.json').exists(),
                'marker_after_resume': (root / '.nift/.unfinished').exists(),
                'metadata_after_resume': metadata_bytes(root),
            }
            if pending_n > 0 and actual_rebuilt != pending_n:
                log(f'WARNING {key} {label}: pending={pending_n} rebuilt={actual_rebuilt} unnecessary={unnecessary}')
            if not entry['output_equal_reference'] or not edit_ok or not entry['digest_after_restore_equal_reference']:
                log(f'ERROR {key} {label}: correctness failure equal={entry["output_equal_reference"]} edit={edit_ok} restore={entry["digest_after_restore_equal_reference"]}')
            section['points'][label] = entry; save_results(results)
            log(f"{key} {label}: cancel_exit={cancel['exit_code']} sig2exit={cancel['signal_to_exit_ms']:.1f}ms resume={resume['wall_ms']/1000:.2f}s built={actual_rebuilt} pending={pending_n} preserved={entry['pages_preserved']} unnec={unnecessary} equal={entry['output_equal_reference']} noop={noop['wall_ms']:.1f}ms target={targeted['wall_ms']:.1f}ms")
        # v4.23 fallback comparison at 100k/50%.
        if n == 100000:
            log(f'{key}: v4.23 SIGTERM fallback comparison at 50%')
            b423 = BINS['v4.23.0']
            base423 = run_measured(b423, ['build', '--all'], root, timeout=14400, use_cgroup=True, label='v423-full')
            c423 = run_cancel_pty(b423, ['build', '--all'], root, 0.5, base423['wall_ms'] / 1000.0)
            f423, p423, _ = page_lists(root)
            marker423 = (root / '.nift/.unfinished').exists()
            r423 = run_measured(b423, ['build'], root, timeout=14400, use_cgroup=True, label='v423-recovery')
            section['v423_compare'] = {'base_full': base423, 'cancel': c423, 'failed_count': f423,
                'pending_count': p423, 'marker_exists_before_resume': marker423,
                'recovery': r423, 'rebuilt': r423.get('built'),
                'note': 'v4.23 has no graceful cancellation: SIGTERM leaves .nift/.unfinished and the next ordinary build conservatively rebuilds all pages.'}
            save_results(results)
            log(f'{key} v4.23: cancel_exit={c423["exit_code"]} sig2exit={c423["signal_to_exit_ms"]} marker={marker423} recovery={r423["wall_ms"]/1000:.2f}s rebuilt={r423.get("built")}')
            # Restore v4.24 state for any further checks.
            run_measured(binary, ['build', '--all'], root, timeout=14400, label='restore-v424')
        # v4.24 SIGKILL conservative recovery comparison at 100k/50%.
        if n == 100000:
            log(f'{key}: v4.24 SIGKILL conservative recovery comparison at 50%')
            base = run_measured(binary, ['build', '--all'], root, timeout=14400, label='sigkill-base')
            ck = run_cancel_pty(binary, ['build', '--all'], root, 0.5, base['wall_ms'] / 1000.0, sig=signal.SIGKILL)
            fk, pk, _ = page_lists(root)
            mk = (root / '.nift/.unfinished').exists()
            rec = run_measured(binary, ['build'], root, timeout=14400, use_cgroup=True, label='sigkill-recovery')
            repair = None
            if rec['exit_code'] != 0:
                repair = run_measured(binary, ['build', '--repair'], root, timeout=14400, use_cgroup=True, label='sigkill-repair')
            recovered = repair or rec
            d = tree_digest(root)
            section['sigkill_compare'] = {'base_full': base, 'cancel': ck, 'failed_count': fk, 'pending_count': pk,
                'marker_exists_before_resume': mk, 'recovery': rec, 'repair': repair,
                'rebuilt': recovered.get('built'), 'output_equal_reference': d == ref,
                'note': 'Abrupt SIGKILL/power-loss termination bypasses graceful cancellation; v4.24 retains conservative automatic/--repair recovery and does not preserve the pending-page list.'}
            save_results(results)
            log(f'{key} SIGKILL: cancel_exit={ck["exit_code"]} marker={mk} recovery_rc={rec["exit_code"]} repair={bool(repair)} rebuilt={recovered.get("built")} equal={d==ref}')
    save_results(results)

if __name__ == '__main__': main()
