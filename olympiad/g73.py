"""G73: infrastructure. Mathlib import cost; elaboration rate of corpus / miniF2F / PutnamBench statements against this
Mathlib; re-check rate of the corpus's own proofs (receipts). python olympiad/g73.py"""
import json, os, random, re, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import leancheck as LC

HERE = Path(__file__).resolve().parent; DATA = HERE / 'data'; RUNS = HERE / 'runs'


def peak_ram_check():
    import psutil
    f = LC.WORK / 'import_only.lean'; f.write_text('import Mathlib\n#check Real.sqrt_nonneg\n', encoding='utf-8')
    env = dict(os.environ, PATH=(str(LC.BIN) + os.pathsep if LC.BIN is not None else '') + os.environ['PATH'])
    t = time.time(); p = subprocess.Popen([LC.lean_executable('lake'), 'env', LC.lean_executable('lean'), str(f)], cwd=LC.PROJ,
                                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env)
    peak = 0; pp = psutil.Process(p.pid)
    while p.poll() is None:
        try: peak = max(peak, sum(c.memory_info().rss for c in [pp] + pp.children(recursive=True)))
        except Exception: pass
        time.sleep(0.2)
    out = p.stdout.read().decode('utf-8', 'replace')
    return dict(seconds=round(time.time() - t, 1), peak_rss_gb=round(peak / 2**30, 2), ok='sqrt_nonneg' in out, out=out[-300:])


def minif2f():
    out = []
    for split in ('Test', 'Valid'):
        for f in sorted((DATA / 'minif2f' / 'MiniF2F' / split).glob('*.lean')):
            s = f.read_text(encoding='utf-8')
            m = re.search(r'^theorem[\s\S]*?:=\s*by\s+sorry', s, re.M)
            if m: out.append((f'{split}/{f.stem}', re.sub(r':=\s*by\s+sorry\s*$', '', m.group(0)).strip(), split))
    return out


def batches(items, n):
    for i in range(0, len(items), n): yield i // n, items[i:i + n]


def run_statements(name, items, n=120):
    res = {}
    for b, chunk in batches(items, n):
        r, sec = LC.check([(k, st, None) for k, st in chunk], f'g73_{name}_{b}')
        res.update(r); print(name, b, sum(v['elaborates'] for v in r.values()), '/', len(r), round(sec), 's', flush=True)
    return res


def putnam():
    """each file -> namespace block (its own abbrevs/defs + theorem with sorry), one big file per batch."""
    files = sorted((DATA / 'putnambench' / 'lean4' / 'src').glob('*.lean')); blocks = []
    for f in files:
        s = f.read_text(encoding='utf-8')
        s = '\n'.join(l for l in s.split('\n') if not l.startswith('import '))
        blocks.append((f.stem, s))
    res = {}
    for b, chunk in batches(blocks, 80):
        src = LC.PRELUDE.format(hb=400000); ranges = []
        for key, body in chunk:
            a = src.count('\n') + 1; src += f'namespace P_{key}\n{body}\nend P_{key}\n\n'; ranges.append((key, a, src.count('\n')))
        f = LC.WORK / f'g73_putnam_{b}.lean'; f.write_text(src, encoding='utf-8')
        env = dict(os.environ, PATH=(str(LC.BIN) + os.pathsep if LC.BIN is not None else '') + os.environ['PATH'])
        p = subprocess.run([LC.lean_executable('lake'), 'env', LC.lean_executable('lean'), str(f)], cwd=LC.PROJ, capture_output=True,
                           text=True, encoding='utf-8', errors='replace', timeout=3600, env=env)
        errs = [int(m.group(1)) for m in re.finditer(r'\.lean:(\d+):\d+: error', p.stdout + p.stderr)]
        for key, a, z in ranges: res[key] = dict(elaborates=not any(a <= e <= z for e in errs))
        print('putnam', b, sum(res[k]['elaborates'] for k, _, _ in ranges), '/', len(ranges), flush=True)
    return res


if __name__ == '__main__':
    out = {}
    out['import'] = peak_ram_check(); print(out['import'], flush=True)
    R = [json.loads(l) for l in open(RUNS / 'corpus.jsonl', encoding='utf-8')]
    rng = random.Random(73)
    tr = rng.sample([r for r in R if r['split'] == 'train'], 300); ho = rng.sample([r for r in R if r['split'] == 'heldout'], 300)
    rp, sec = {}, 0
    for b, chunk in batches(tr, 60):
        r, s = LC.check([(x['id'], x['statement'], x['proof']) for x in chunk], f'g73_proofs_{b}'); rp.update(r); sec += s
        print('proofs', b, sum(v['ok'] for v in r.values()), '/', len(r), round(s), 's', flush=True)
    out['corpus_proofs_recheck'] = dict(n=len(rp), ok=sum(v['ok'] for v in rp.values()), seconds=round(sec),
                                        errors=[v['error'] for v in rp.values() if v['error']][:15])
    rs = run_statements('heldout', [(x['id'], x['statement']) for x in ho])
    out['corpus_heldout_statements'] = dict(n=len(rs), elaborate=sum(v['elaborates'] for v in rs.values()))
    mf = minif2f(); rm = run_statements('minif2f', [(k, st) for k, st, _ in mf])
    out['minif2f'] = {sp: dict(n=sum(1 for k, _, s in mf if s == sp), elaborate=sum(rm[k]['elaborates'] for k, _, s in mf if s == sp)) for sp in ('Test', 'Valid')}
    rpn = putnam(); out['putnambench'] = dict(n=len(rpn), elaborate=sum(v['elaborates'] for v in rpn.values()))
    (RUNS / 'g73_infra.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
    print(json.dumps(out, indent=1))
