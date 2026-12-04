"""Run a G75 experiment entirely on Modal (driver + Lean), results in the volume 'olympiad-runs'.
  modal volume put olympiad-runs runs/corpus.jsonl /corpus.jsonl      (once)
  modal run --detach olympiad/modal_driver.py --n 400 --levels 1234
  modal volume get olympiad-runs /g75_levels.json runs/"""
from pathlib import Path
import modal

HERE = Path(__file__).resolve().parent
vol = modal.Volume.from_name('olympiad-runs', create_if_missing=True)
image = (modal.Image.debian_slim(python_version='3.12').pip_install('scikit-learn', 'numpy', 'scipy')
         .add_local_file(HERE / 'lean_guard.py', '/root/oly/lean_guard.py')
         .add_local_file(HERE / 'g75.py', '/root/oly/g75.py').add_local_file(HERE / 'structure.py', '/root/oly/structure.py')
         .add_local_file(HERE / 'leancheck.py', '/root/oly/leancheck.py').add_local_file(HERE / 'g77.py', '/root/oly/g77.py').add_local_file(HERE / 'g78.py', '/root/oly/g78.py').add_local_file(HERE / 'g80.py', '/root/oly/g80.py').add_local_file(HERE / 'p19.py', '/root/oly/p19.py')
         .add_local_dir(HERE / 'data' / 'minif2f' / 'MiniF2F', '/root/data/minif2f/MiniF2F')
         .add_local_dir(HERE / 'data' / 'putnambench' / 'lean4' / 'src', '/root/data/putnambench/lean4/src'))
app = modal.App('olympiad-driver', image=image)


def structure_mod():
    import structure; return structure


def lc_mod():
    import leancheck; return leancheck


@app.function(volumes={'/runs': vol}, timeout=24 * 3600, cpu=2.0, memory=8192)
def run(n: int = 400, levels: str = '1234', seed: int = 75, tag: str = 'g75', dedupe: bool = False):
    import io, os, sys, threading, contextlib
    os.environ.update(OLY_RUNS='/runs', LEAN_BACKEND='modal', PYTHONIOENCODING='utf-8')
    sys.path.insert(0, '/root/oly')
    buf = io.StringIO()
    class Tee(io.TextIOBase):
        def write(self, x): sys.__stdout__.write(x); buf.write(x); return len(x)
    stop = threading.Event()
    def commit():
        while not stop.wait(60):
            open(f'/runs/{tag}_driver.log', 'w').write(buf.getvalue()); vol.commit()
    threading.Thread(target=commit, daemon=True).start()
    try:
        with contextlib.redirect_stdout(Tee()):
            import importlib, g75; importlib.reload(structure_mod()); importlib.reload(lc_mod()); importlib.reload(g75); g75.main(n, levels, seed, tag, dedupe)
    finally:
        stop.set(); open(f'/runs/{tag}_driver.log', 'w').write(buf.getvalue()); vol.commit()
    return buf.getvalue()[-3000:]


@app.function(volumes={'/runs': vol}, timeout=24 * 3600, cpu=4.0, memory=16384)
def run77(which: str = 'minif2f,putnam', extra: bool = False, numina: bool = False, all_levels: bool = False, out_name: str = 'g77_benchmarks.json'):
    import io, os, sys, contextlib
    os.environ.update(OLY_RUNS='/runs', OLY_DATA='/root/data', LEAN_BACKEND='modal', PYTHONIOENCODING='utf-8')
    sys.path.insert(0, '/root/oly'); buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            import importlib, g77; importlib.reload(structure_mod()); importlib.reload(lc_mod()); importlib.reload(g77); g77.ALL_LEVELS = all_levels
            (g77.main_extra(which) if extra else g77.main(which, numina=numina, out_name=out_name))
    finally:
        open('/runs/%s_driver.log' % out_name.split('.')[0], 'w').write(buf.getvalue()); vol.commit()
    return buf.getvalue()[-3000:]


@app.function(volumes={'/runs': vol}, timeout=24 * 3600, cpu=4.0, memory=16384)
def run78(tag: str = 'g75', seed: int = 75, n: int = 400, dedupe: bool = False):
    import io, os, sys, contextlib
    os.environ.update(OLY_RUNS='/runs', LEAN_BACKEND='modal', PYTHONIOENCODING='utf-8')
    sys.path.insert(0, '/root/oly'); buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            import importlib, g78; importlib.reload(structure_mod()); importlib.reload(lc_mod()); importlib.reload(g78); g78.main(tag, seed, n, dedupe)
    finally:
        open(f'/runs/{tag}_g78_driver.log', 'w').write(buf.getvalue()); vol.commit()
    return buf.getvalue()[-3000:]


@app.function(volumes={'/runs': vol}, timeout=24 * 3600, cpu=4.0, memory=16384)
def run80():
    import io, os, sys, contextlib
    os.environ.update(OLY_RUNS='/runs', OLY_DATA='/root/data', LEAN_BACKEND='modal', PYTHONIOENCODING='utf-8')
    sys.path.insert(0, '/root/oly'); buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            import importlib, g80; importlib.reload(structure_mod()); importlib.reload(lc_mod()); importlib.reload(g80); g80.main()
    finally:
        open('/runs/g80_driver.log', 'w').write(buf.getvalue()); vol.commit()
    return buf.getvalue()[-3000:]


@app.function(volumes={'/runs': vol}, timeout=11400, cpu=(4.0, 4.0), memory=(16384, 24576), retries=0)
def run19(tag: str = 'p19', seed: int = 79, n: int = 1000, rounds: int = 4, half: int = -1, use_conditions: bool = True,
          grow: bool = True, extra_from: str = '', conds_from: str = '', run_seconds: int = 5400):
    import io, os, sys, json, threading, contextlib
    if not 180 <= run_seconds <= 10800:
        raise ValueError('Run budget must be between 180 and 10800 seconds')
    os.environ.update(OLY_RUNS='/runs', LEAN_BACKEND='modal', PYTHONIOENCODING='utf-8')
    os.environ['LEAN_RUN_SECONDS'] = str(run_seconds)
    sys.path.insert(0, '/root/oly'); buf = io.StringIO()
    stop = threading.Event()
    def commit():
        while not stop.wait(90):
            open(f'/runs/{tag}_driver.log', 'w').write(buf.getvalue()); vol.commit()
    threading.Thread(target=commit, daemon=True).start()
    try:
        with contextlib.redirect_stdout(buf):
            import importlib, p19; importlib.reload(structure_mod()); importlib.reload(lc_mod()); importlib.reload(p19)
            ext = [json.loads(l) for l in open(f'/runs/{extra_from}', encoding='utf-8') if l.strip()] if extra_from else []
            cf = json.loads(open(f'/runs/{conds_from}', encoding='utf-8').read()) if conds_from else None
            p19.main(tag, seed, n, rounds, None if half < 0 else half, use_conditions, grow, ext, cf)
    except Exception:
        import traceback; buf.write(traceback.format_exc())
    finally:
        stop.set(); open(f'/runs/{tag}_driver.log', 'w').write(buf.getvalue()); vol.commit()
    return buf.getvalue()[-3000:]


@app.local_entrypoint()
def main(n: int = 400, levels: str = '1234'):
    print(run.remote(n, levels))
