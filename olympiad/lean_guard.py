"""Bound a Linux subprocess without killing its supervising Modal worker."""
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time

POLICY = 'guard-v3-direct-as32768-rss10240-wall180-output16'
MAX_SECONDS = 180


def group_rss_kib(pgid):
    total = 0
    for path in Path('/proc').glob('[0-9]*/stat'):
        try:
            tail = path.read_text().rsplit(')', 1)[1].split()
            if int(tail[2]) == pgid:
                total += int(tail[21]) * os.sysconf('SC_PAGE_SIZE') // 1024
        except (OSError, ValueError, IndexError):
            continue
    return total


def run_guarded(command, *, cwd=None, seconds=MAX_SECONDS, rss_mib=10240,
                address_mib=32768, output_bytes=16 * 1024 * 1024, env=None):
    """Return structured evidence; resource failures never become Lean verdicts."""
    if sys.platform != 'linux':
        raise RuntimeError('The process resource guard requires Linux')
    started = time.monotonic()
    status, peak, proc = 'completed', 0, None
    with tempfile.TemporaryFile() as output:
        try:
            proc = subprocess.Popen(
                [sys.executable, str(Path(__file__).resolve()), '--exec', str(address_mib), *command],
                cwd=cwd, stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.STDOUT,
                start_new_session=True, env=env)
            while proc.poll() is None:
                rss = group_rss_kib(proc.pid)
                peak = max(peak, rss)
                if rss > rss_mib * 1024:
                    status = 'memory_limit'; break
                if time.monotonic() - started >= seconds:
                    status = 'wall_timeout'; break
                if os.fstat(output.fileno()).st_size > output_bytes:
                    status = 'output_limit'; break
                time.sleep(.05)
        finally:
            if proc is not None:
                # Also reap surviving grandchildren after their parent exits.
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                proc.wait(timeout=10)
        output.seek(0)
        log = output.read(output_bytes + 1).decode('utf-8', errors='replace')
        if len(log.encode('utf-8')) > output_bytes:
            status = 'output_limit'
        low = log.lower()
        if status == 'completed' and any(s in low for s in ('out of memory', 'bad_alloc', 'failed to allocate', 'cannot allocate memory', 'memoryerror')):
            status = 'memory_limit'
        if status == 'completed' and 'failed to read file' in low:
            status = 'environment_error'
        if status == 'completed' and proc.returncode not in (0, 1):
            status = 'process_error'
        return dict(policy=POLICY, status=status, log=log,
                    returncode=proc.returncode, seconds=round(time.monotonic() - started, 3),
                    peak_rss_mib=round(peak / 1024, 2))


if __name__ == '__main__':
    if sys.argv[1] != '--exec':
        raise SystemExit('Internal process launcher only')
    import resource
    limit = int(sys.argv[2]) * 1024 * 1024
    resource.setrlimit(resource.RLIMIT_AS, (limit, limit))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    os.execvpe(sys.argv[3], sys.argv[3:], os.environ)
