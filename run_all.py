"""G13: one-command regression of the grounded IPOD architecture. Exit 1 on any failure."""
import hashlib, json, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parent
PY = sys.executable

def job(name, args, result_file, key=None, env=None):
    t0 = time.time()
    (ROOT / result_file).unlink(missing_ok=True)        # never read a stale result
    e = dict(os.environ, **(env or {}))
    p = subprocess.run([PY, '-X', 'utf8'] + args, cwd=ROOT, capture_output=True, text=True, encoding='utf-8', env=e, timeout=900)
    try:
        d = json.loads((ROOT / result_file).read_text(encoding='utf-8'))
        ok = (d[key]['PASS'] if key else d['PASS'])
    except Exception as ex:
        ok, d = False, {'error': str(ex), 'stderr': p.stderr[-800:]}
    return name, dict(PASS=bool(ok) and p.returncode == 0, seconds=round(time.time() - t0), returncode=p.returncode)

JOBS = [('G16-G19 theorem society (shared vs isolated)', ['architecture/g19_phase3.py'], 'architecture/g19_results.json', None, None)]
JOBS += [('G21-G23 operator invention (seed 11)', ['architecture/g23_phase4.py'], 'architecture/g23_results.json', None, None)]
JOBS += [('G25-G29 trained Proposer vs evolution', ['architecture/p5_check.py'], 'architecture/p5_check_results.json', None, None)]
JOBS += [('G35-G38 smodel end-to-end (demo)', ['-m', 'smodel.selftest', 'demo'], 'smodel/runs/selftest_demo.json', None, None)]
JOBS += [('G40 smodel geometric set (40)', ['-m', 'smodel.selftest', 'geometric'], 'smodel/runs/selftest_geometric.json', None, None)]
JOBS += [('G43 smodel hard set (40 + 4 controls)', ['-m', 'smodel.selftest', 'hard'], 'smodel/runs/selftest_hard.json', None, None)]
JOBS += [('G47-G48 boundary diagnosis (stuck set)', ['-m', 'smodel.boundary', 'stuck'], 'smodel/runs/boundary_stuck.json', None, None)]
JOBS += [('G53 counts-only route (20, hidden-rule check)', ['-m', 'smodel.boundary', 'g53'], 'smodel/runs/g53_counts_only.json', None, None)]
JOBS += [('G56 structure matching (fresh 200)', ['-m', 'smodel.structure', 'g56'], 'smodel/runs/g56_matching.json', None, None)]
JOBS += [(f'G11 {w}', ['ipod_g11.py', w], f'results/g11_{w}.json', w, {'G11_SEED': '500'})
        for w in ('rect1', 'rect2', 'rect3', 'stair', 'rect2noise', 'wur')]
JOBS += [('G12 fractal ablation', ['ipod_g12.py'], 'results/g12.json', None, None),
         ('G10 proof sum of odds', ['architecture/g10_proof.py'], 'architecture/g10_results.json', None, None),
         ('G14 proof with intermediate lemma', ['architecture/g14_lemma_chain.py'], 'architecture/g14_results.json', None, None)]

if __name__ == '__main__':
    t0 = time.time()
    with ThreadPoolExecutor(4) as ex:
        results = dict(ex.map(lambda j: job(*j), JOBS))
    sources = sorted([*ROOT.glob('ipod/*.py'), ROOT / 'ipod_g11.py', ROOT / 'ipod_g12.py', ROOT / 'run_all.py',
                      ROOT / 'architecture/g10_proof.py', ROOT / 'architecture/g14_lemma_chain.py',
                      ROOT / 'architecture/g16_benchmark.py', ROOT / 'architecture/g17_society.py', ROOT / 'architecture/g19_phase3.py',
                      ROOT / 'architecture/g21_invent.py', ROOT / 'architecture/g23_phase4.py',
                      *[ROOT / f'architecture/p5_{x}.py' for x in ('core', 'enum', 'data', 'model', 'evo_baseline', 'verify', 'check')],
                      ROOT / 'architecture/p7_decomp.py', ROOT / 'architecture/p7_model.py', *ROOT.glob('smodel/*.py')])
    hashes = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}
    allok = all(r['PASS'] for r in results.values())
    out = dict(all_pass=allok, seconds=round(time.time() - t0), results=results, source_sha256=hashes)
    (ROOT / 'results' / 'run_all.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
    for k, r in results.items():
        print(f"{'PASS' if r['PASS'] else 'FAIL'}  {k:38s} {r['seconds']:4d}s")
    print('ALL PASS' if allok else 'FAILURES', f'({out["seconds"]}s)')
    sys.exit(0 if allok else 1)
