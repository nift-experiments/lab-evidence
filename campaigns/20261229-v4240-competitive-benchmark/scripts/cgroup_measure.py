#!/usr/bin/env python3
"""Isolated cgroup-v2 measurement for Linux benchmark workloads.

Exact high-water memory is memory.peak.  Sampled memory.current/memory.stat and
optional PSS/private values are retained separately; the estimated working-set
value is an explicit formula over sampled cleaner-file components, never a claim
of exact unreclaimable memory or exact peak composition.
"""
from __future__ import annotations
import errno, hashlib, json, os, re, shutil, signal, statistics, subprocess, tempfile, threading, time
from pathlib import Path

CGROUP_BASE = Path(os.environ.get('NIFT_BENCH_CGROUP_BASE', '/sys/fs/cgroup/nift-website-bench'))


def _write(path: Path, value: str) -> None:
    path.write_text(value + '\n')


def ensure_cgroup_base() -> Path:
    CGROUP_BASE.mkdir(parents=True, exist_ok=True)
    controllers = (CGROUP_BASE.parent / 'cgroup.controllers').read_text().split()
    subtree = (CGROUP_BASE.parent / 'cgroup.subtree_control').read_text().split()
    if 'memory' in controllers and 'memory' not in subtree:
        try:
            _write(CGROUP_BASE.parent / 'cgroup.subtree_control', '+memory')
        except OSError as exc:
            raise RuntimeError(f'cannot enable memory controller on {CGROUP_BASE.parent}: {exc}') from exc
    # The base itself must delegate memory to its child scopes.
    base_ctrl=(CGROUP_BASE/'cgroup.controllers').read_text().split()
    base_sub=(CGROUP_BASE/'cgroup.subtree_control').read_text().split()
    if 'memory' in base_ctrl and 'memory' not in base_sub:
        try:
            _write(CGROUP_BASE/'cgroup.subtree_control','+memory')
        except OSError as exc:
            raise RuntimeError(f'cannot enable memory controller on {CGROUP_BASE}: {exc}') from exc
    if not (CGROUP_BASE / 'memory.current').exists() and not (CGROUP_BASE.parent / 'memory.current').exists():
        raise RuntimeError('memory controller is not available in benchmark cgroup base')
    return CGROUP_BASE


def _parse_stat(text: str) -> dict[str, int]:
    out = {}
    for line in text.splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[0].replace('_', '').isalnum():
            try: out[parts[0]] = int(parts[1])
            except ValueError: pass
    return out


def _parse_smaps(pid: int) -> tuple[int, int] | None:
    try:
        txt = Path(f'/proc/{pid}/smaps_rollup').read_text()
        vals = {}
        for line in txt.splitlines():
            if ':' in line:
                k, v = line.split(':', 1)
                try: vals[k.strip()] = int(v.strip().split()[0])
                except (ValueError, IndexError): pass
        pss = vals.get('Pss', 0) * 1024
        private = (vals.get('Private_Clean', 0) + vals.get('Private_Dirty', 0)) * 1024
        return pss, private
    except (FileNotFoundError, ProcessLookupError, PermissionError, OSError):
        return None


def _proc_pids(cg: Path) -> list[int]:
    try:
        txt = (cg / 'cgroup.procs').read_text()
    except OSError:
        return []
    return [int(x) for x in txt.split() if x.isdigit()]


def _thread_count(pid: int) -> int:
    try:
        for line in Path(f'/proc/{pid}/status').read_text().splitlines():
            if line.startswith('Threads:'):
                return int(line.split()[1])
    except (FileNotFoundError, ProcessLookupError, PermissionError, OSError, ValueError):
        pass
    return 0


def _cpu_usage_usec(cg: Path) -> int | None:
    try:
        for line in (cg / 'cpu.stat').read_text().splitlines():
            if line.startswith('usage_usec '):
                return int(line.split()[1])
    except (OSError, ValueError):
        pass
    return None


def _helper(exe_name: str = 'measure') -> str:
    # Compile outside every measured cgroup/interval.
    root = Path(__file__).resolve().parent
    src = root / 'measure_cgroup.c'
    bin_path = root / '_measure_cgroup_bin'
    if not bin_path.exists() or bin_path.stat().st_mtime < src.stat().st_mtime:
        subprocess.run(['cc', '-O2', '-Wall', '-Wextra', str(src), '-o', str(bin_path)], check=True)
    return str(bin_path)


def _working_set(sample: dict) -> int | None:
    """Explicit estimate: sampled total minus clean file-backed cache estimate.

    It is a sampled approximation, not exact unreclaimable memory and not the
    exact memory.peak composition.  Kernel/shmem/dirty/writeback/mapped active
    pages are retained in the estimate by subtracting only clean, unmapped,
    non-shmem file pages; raw anon/file/etc are always published.
    """
    if sample.get('current_bytes') is None or sample.get('file_bytes') is None:
        return None
    # Retain shmem, mapped-file, dirty and writeback pages in the estimate; subtract only
    # nominal clean, unmapped, non-shmem page cache at the sampled instant.
    clean_file = max(0, sample['file_bytes'] - sample.get('shmem_bytes', 0) - sample.get('file_mapped_bytes', 0) - sample.get('file_dirty_bytes', 0) - sample.get('file_writeback_bytes', 0))
    return max(0, sample['current_bytes'] - clean_file)


def run(cmd: list[str], cwd: Path | str, env: dict | None = None, timeout: float = 120,
        label: str = 'run', monitor_interval: float = 0.1,
        diagnostic_pss: bool = False, drop_caches: bool = False,
        cache_policy: str | None = None) -> tuple[dict, bytes, bytes]:
    """Run one command in an isolated cgroup-v2 scope.

    Returns (record, stdout, stderr).  All descendants inherit the cgroup;
    wait4 maximum RSS comes from the same C supervisor used by the historical
    suite and remains independently labelled.
    """
    base = ensure_cgroup_base()
    if drop_caches:
        subprocess.run(['sync'], check=True)
        try:
            Path('/proc/sys/vm/drop_caches').write_text('3\n')
        except OSError as exc:
            raise RuntimeError(f'cannot drop OS caches: {exc}') from exc
    safe = re.sub(r'[^A-Za-z0-9_.-]', '-', label)[:48]
    cg = base / f'{safe}-{os.getpid()}-{time.time_ns()}'
    cg.mkdir()
    helper = _helper()
    samples: list[dict] = []
    stop = threading.Event()
    peak_proc_seen = 0
    peak_thread_seen = 0
    peak_pss = None
    peak_private = None
    cpu_start = _cpu_usage_usec(cg)
    started_ns = time.monotonic_ns()
    with tempfile.TemporaryDirectory(prefix='cgroup-sample-') as td, \
         tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err, \
         tempfile.TemporaryFile() as inp:
        report = Path(td) / 'sample.json'
        helper_env=dict(env if env is not None else os.environ)
        helper_env['NIFT_MEASURE_CGROUP']=str(cg/'cgroup.procs')
        proc = subprocess.Popen([helper, str(report), *cmd], cwd=str(cwd), env=helper_env,
                                stdin=inp, stdout=out, stderr=err,
                                start_new_session=True, close_fds=True)
        helper_pid = proc.pid
        # Helper stays outside the scope; the forked measured child moves itself into the cgroup
        # before exec and all descendants inherit that scope.
        excluded = set()

        def monitor():
            nonlocal peak_proc_seen, peak_thread_seen, peak_pss, peak_private
            next_sample = time.monotonic()
            while not stop.is_set():
                now = time.monotonic()
                if now < next_sample:
                    time.sleep(min(0.01, next_sample - now)); continue
                next_sample = now + monitor_interval
                pids = [p for p in _proc_pids(cg) if p not in excluded]
                if not pids:
                    continue
                threads = sum(_thread_count(p) for p in pids)
                peak_proc_seen = max(peak_proc_seen, len(pids))
                peak_thread_seen = max(peak_thread_seen, threads)
                row = {'t_ms': round((time.monotonic_ns() - started_ns) / 1e6, 3),
                       'process_count': len(pids), 'thread_count': threads}
                try:
                    row['current_bytes'] = int((cg / 'memory.current').read_text().strip())
                except (OSError, ValueError):
                    row['current_bytes'] = None
                try:
                    st = _parse_stat((cg / 'memory.stat').read_text())
                    row.update({
                        'anon_bytes': st.get('anon'), 'file_bytes': st.get('file'),
                        'kernel_bytes': st.get('kernel'), 'shmem_bytes': st.get('shmem'),
                        'file_dirty_bytes': st.get('file_dirty', 0),
                        'file_writeback_bytes': st.get('file_writeback', 0),
                        'file_mapped_bytes': st.get('file_mapped', 0),
                        'slab_reclaimable_bytes': st.get('slab_reclaimable', 0),
                        'slab_unreclaimable_bytes': st.get('slab_unreclaimable', 0),
                    })
                except OSError:
                    pass
                row['estimated_working_set_bytes'] = _working_set(row)
                if diagnostic_pss:
                    pss = private = 0
                    for p in pids:
                        got = _parse_smaps(p)
                        if got: pss += got[0]; private += got[1]
                    row['pss_bytes'] = pss; row['private_bytes'] = private
                    if pss: peak_pss = max(peak_pss or 0, pss)
                    if private: peak_private = max(peak_private or 0, private)
                samples.append(row)

        t = threading.Thread(target=monitor, daemon=True); t.start()
        expired = False
        try:
            proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            expired = True
            try: (cg / 'cgroup.kill').write_text('1\n')
            except OSError: pass
            try: os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError: pass
            proc.wait()
        stop.set(); t.join(timeout=2)
        # Take one final observation before removing the cgroup.
        try:
            final_stat = _parse_stat((cg / 'memory.stat').read_text())
            final_current = int((cg / 'memory.current').read_text().strip())
            final_peak = int((cg / 'memory.peak').read_text().strip()) if (cg / 'memory.peak').exists() else None
            final_events = _parse_stat((cg / 'memory.events').read_text()) if (cg / 'memory.events').exists() else {}
        except OSError:
            final_stat, final_current, final_peak, final_events = {}, None, None, {}
        cpu_end = _cpu_usage_usec(cg)
        wall_ms = round((time.monotonic_ns() - started_ns) / 1e6, 3)
        out.seek(0); err.seek(0); stdout, stderr = out.read(), err.read()
        if expired or not report.exists():
            rec = {'wall_ms': None, 'peak_rss_kib': None, 'cpu_ms': None, 'exit_code': proc.returncode if proc.returncode is not None else 124}
        else:
            rec = json.loads(report.read_text())
        try: (cg / 'cgroup.kill').write_text('1\n')
        except OSError: pass
        for _ in range(50):
            if not _proc_pids(cg): break
            time.sleep(0.02)
        try: cg.rmdir()
        except OSError: pass
    rec.update({
        'timeout': expired,
        'stdout_sha256': hashlib.sha256(stdout).hexdigest(),
        'stderr_sha256': hashlib.sha256(stderr).hexdigest(),
        'cgroup': {
            'path_convention': '/sys/fs/cgroup/nift-website-bench/<isolated-run>',
            'exact_memory_peak_bytes': final_peak,
            'final_memory_current_bytes': final_current,
            'sampled_max_current_bytes': max((s['current_bytes'] for s in samples if s.get('current_bytes') is not None), default=None) if samples else None,
            'sampled_max_minus_exact_peak_bytes': (max((s['current_bytes'] for s in samples if s.get('current_bytes') is not None), default=0) - final_peak) if (final_peak is not None and samples and any(s.get('current_bytes') is not None for s in samples)) else None,
            'final_memory_stat_bytes': final_stat,
            'memory_events': final_events,
            'peak_processes': peak_proc_seen if samples else None,
            'peak_threads': peak_thread_seen if samples else None,
            'peak_pss_bytes': peak_pss,
            'peak_private_bytes': peak_private,
            'monitor_interval_ms': round(monitor_interval * 1000, 3),
            'diagnostic_pss': diagnostic_pss,
            'supervisor_accounting': 'measurement supervisor stays outside the cgroup; forked measured child moves itself into scope before exec',
            'active_samples': len(samples),
            'estimated_working_set_definition': 'sampled memory.current minus max(0, sampled file - shmem - file_mapped - file_dirty - file_writeback); sampled estimate over active-process samples, not exact peak composition or exact unreclaimable memory',
            'sampled_peak_working_set_bytes': max((s.get('estimated_working_set_bytes') or 0 for s in samples), default=None) if samples else None,
            'sampled_peak_anon_bytes': max((s.get('anon_bytes') or 0 for s in samples), default=None) if samples else None,
            'sampled_peak_file_bytes': max((s.get('file_bytes') or 0 for s in samples), default=None) if samples else None,
            'samples': samples,
        },
        'cache_policy': cache_policy or ('OS filesystem caches dropped before cgroup run' if drop_caches else 'OS caches uncontrolled; fixture and tool cache preparation outside run'),
        'cpu_cgroup_usage_ms': ((cpu_end - cpu_start) / 1000.0) if (cpu_start is not None and cpu_end is not None) else None,
        'wall_ms_outer': wall_ms,
    })
    return rec, stdout, stderr


def start_server(cmd: list[str], cwd: Path | str, env: dict | None = None, label: str = 'server') -> dict:
    """Start a persistent process tree in its own cgroup for dev-server measurement."""
    base = ensure_cgroup_base()
    cg = base / (re.sub(r'[^A-Za-z0-9_.-]', '-', label)[:40] + f'-{os.getpid()}-{time.time_ns()}')
    cg.mkdir()
    logdir = Path('/tmp/nift-cgroup-logs'); logdir.mkdir(parents=True, exist_ok=True)
    tag = f'{re.sub(r"[^A-Za-z0-9_.-]", "-", label)[:32]}-{os.getpid()}-{time.time_ns()}'
    outpath = logdir / f'{tag}.stdout.log'; errpath = logdir / f'{tag}.stderr.log'
    outfile = open(outpath, 'wb'); errfile = open(errpath, 'wb')
    def _enter_cgroup():
        _write(cg / 'cgroup.procs', str(os.getpid()))
    proc = subprocess.Popen(cmd, cwd=str(cwd), env=env, stdin=subprocess.DEVNULL,
                            stdout=outfile, stderr=errfile,
                            start_new_session=True, close_fds=True, preexec_fn=_enter_cgroup)
    return {'proc': proc, 'cgroup': cg, 'cmd': cmd, 'started_ns': time.monotonic_ns(), 'pids_excluded': {proc.pid},
            'stdout_path': outpath, 'stderr_path': errpath, 'stdout_file': outfile, 'stderr_file': errfile}


def cgroup_snapshot(server: dict, diagnostic_pss: bool = False) -> dict:
    cg = server['cgroup']
    pids = _proc_pids(cg)
    threads = [_thread_count(p) for p in pids]
    out = {'process_count': len(pids), 'thread_count': sum(threads)}
    for key, name in [('current_bytes', 'memory.current'), ('peak_bytes', 'memory.peak')]:
        try: out[key] = int((cg / name).read_text().strip())
        except (OSError, ValueError): out[key] = None
    try:
        st = _parse_stat((cg / 'memory.stat').read_text())
        out.update({'anon_bytes': st.get('anon'), 'file_bytes': st.get('file'),
                    'kernel_bytes': st.get('kernel'), 'shmem_bytes': st.get('shmem'),
                    'file_dirty_bytes': st.get('file_dirty', 0), 'file_writeback_bytes': st.get('file_writeback', 0),
                    'file_mapped_bytes': st.get('file_mapped', 0),
                    'slab_reclaimable_bytes': st.get('slab_reclaimable', 0),
                    'slab_unreclaimable_bytes': st.get('slab_unreclaimable', 0)})
        out['estimated_working_set_bytes'] = _working_set(out)
    except OSError:
        pass
    if diagnostic_pss:
        pss = private = 0
        for p in pids:
            got = _parse_smaps(p)
            if got: pss += got[0]; private += got[1]
        out['pss_bytes'] = pss; out['private_bytes'] = private
    try: out['cpu_usage_usec'] = _cpu_usage_usec(cg)
    except Exception: pass
    return out


def stop_server(server: dict) -> dict:
    p = server['proc']; cg = server['cgroup']
    try: (cg / 'cgroup.kill').write_text('1\n')
    except OSError: pass
    try: os.killpg(p.pid, signal.SIGKILL)
    except ProcessLookupError: pass
    try: p.wait(timeout=5)
    except Exception: pass
    for f in (server.get('stdout_file'), server.get('stderr_file')):
        try: f.close()
        except Exception: pass
    for _ in range(50):
        if not _proc_pids(cg): break
        time.sleep(0.02)
    info = {'returncode': p.returncode}
    try: info['stdout_tail'] = Path(server['stdout_path']).read_text(errors='replace')[-8000:]
    except Exception: pass
    try: info['stderr_tail'] = Path(server['stderr_path']).read_text(errors='replace')[-8000:]
    except Exception: pass
    for f in (server.get('stdout_path'), server.get('stderr_path')):
        try: Path(f).unlink()
        except Exception: pass
    try: cg.rmdir()
    except OSError: pass
    return info
