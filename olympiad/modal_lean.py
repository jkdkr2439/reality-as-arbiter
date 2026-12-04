"""Lean 4.34.0-rc1 + Mathlib ac47869 on Modal: one function that checks a .lean source and returns Lean's output.
deploy:  modal deploy olympiad/modal_lean.py      use: leancheck.check_many(..., backend='modal')"""
from pathlib import Path
import modal

HERE = Path(__file__).resolve().parent
REV = 'ac47869476d367300219cbbb258ca07760b89821'
TOOLCHAIN = 'leanprover/lean4:v4.34.0-rc1'

image = (
    modal.Image.debian_slim(python_version='3.12')
    .apt_install('curl', 'git', 'ca-certificates', 'zstd')
    .run_commands(f'curl -sSfL https://raw.githubusercontent.com/leanprover/elan/master/elan-init.sh | sh -s -- -y --default-toolchain {TOOLCHAIN}')
    .env({'PATH': '/root/.elan/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin'})
    .add_local_file(HERE / 'lean' / 'lakefile.toml', '/proj/lakefile.toml', copy=True)
    .add_local_file(HERE / 'lean' / 'lean-toolchain', '/proj/lean-toolchain', copy=True)
    .add_local_file(HERE / 'lean' / 'lake-manifest.json', '/proj/lake-manifest.json', copy=True)
    .add_local_file(HERE / 'lean' / 'Olympiad.lean', '/proj/Olympiad.lean', copy=True)
    .run_commands('mkdir -p /proj/Olympiad',
                  'cd /proj && lake exe cache get',
                  'cd /proj && printf "import Mathlib\\n#check Real.sqrt_nonneg\\n" > /tmp/t.lean && lake env lean /tmp/t.lean')
    .run_commands('cd /proj && lake env printenv LEAN_PATH > /proj/lean-path')
    .add_local_file(HERE / 'lean_guard.py', '/root/lean_guard.py', copy=True)
)

app = modal.App('olympiad-lean', image=image)


@app.function(cpu=(2.0, 2.0), memory=(12288, 16384), timeout=240, max_containers=16, retries=0)
def check(src: str, seconds: int = 180) -> dict:
    import hashlib, tempfile, os
    from lean_guard import run_guarded, MAX_SECONDS
    if not 0 < seconds <= MAX_SECONDS:
        raise ValueError('Invalid wall-time budget')
    with tempfile.NamedTemporaryFile('w', suffix='.lean', delete=False, encoding='utf-8') as f:
        f.write(src); path = f.name
    try:
        env = dict(os.environ, LEAN_PATH=Path('/proj/lean-path').read_text().strip())
        result = run_guarded(['lean', '-DmaxErrors=1000000', path], cwd='/proj', seconds=seconds, env=env)
        result['source_sha256'] = hashlib.sha256(src.encode()).hexdigest()
        return result
    finally:
        os.unlink(path)


@app.function(cpu=(2.0, 2.0), memory=(8192, 12288), timeout=120, retries=0)
def guard_controls() -> dict:
    """Exercise real Linux memory/time limits without allocating large memory."""
    import sys
    from lean_guard import run_guarded
    good = run_guarded([sys.executable, '-c', 'print("ok")'], seconds=5, rss_mib=96, address_mib=32768)
    memory = run_guarded([sys.executable, '-c', 'import time; x=[]; [(x.append(bytearray(8*1024*1024)),time.sleep(.01)) for _ in range(64)]'], seconds=5, rss_mib=96, address_mib=32768)
    timeout = run_guarded([sys.executable, '-c', 'import time; time.sleep(30)'], seconds=.5, rss_mib=96, address_mib=32768)
    return dict(good=good, memory=memory, timeout=timeout)
