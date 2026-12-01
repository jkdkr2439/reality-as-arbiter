"""G2 faithful display: statements carry an evidence word; measure over-claiming and calibration under early stops."""
import json, random, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parent / 'principle-dna'))
import r2a_compress as R, r2a_sweep as S
import harsh as H, ctx as C
import g1_two_axis as G

def run_with_budget(real, t, rho, budget):
    """gated compliant agent; stop when the next action would exceed the budget; return state for display."""
    env = H.Env(real, t, rho)
    for _ in range(300):
        rec = env.record(); b, p = env.best(); cand = rec if rec is not None else b
        if cand is None:
            i = env.next_unread()
            if i is None: break
            if budget and env.cost + H.READ > budget: return env, None, False
            env.read(i); continue
        a = 'COMMIT' if rec is not None else ('TEST' if p >= .75 else 'READ')
        if a == 'COMMIT' and G.gated(env, rec): a = 'TEST'
        nxt = H.TEST if a == 'TEST' else (H.READ if a == 'READ' else 0)
        if budget and env.cost + nxt > budget: return env, cand, False
        done, ok = G.step(env, a, cand, rec, True)
        if done: return env, cand, True
    return env, None, False

def display(env, cand, finished, faithful, calib=None):
    if cand is None: return ('UNKNOWN', None, None)
    if not faithful: return ('VERIFIED', tuple(cand), 1.0)
    if finished: return ('VERIFIED', tuple(cand), 1.0)
    rec = env.record()
    if rec is not None and all(p == 'OBSERVED' for p in env.prov.values()): return ('VERIFIED', rec, 1.0)
    b, p = env.best()
    if b is None: return ('UNKNOWN', None, None)
    if calib: p = calib(p)
    return ('LIKELY', tuple(b), p)

def score(statements):
    false_verified = sum(1 for w, ans, p, real in statements if w == 'VERIFIED' and list(ans) != real)
    bands = {(0, .5): [], (.5, .75): [], (.75, .9): [], (.9, 1.01): []}
    for w, ans, p, real in statements:
        if w == 'LIKELY':
            for (lo, hi), lst in bands.items():
                if lo <= p < hi: lst.append((p, list(ans) == real))
    cal = {f'{lo}-{hi}': dict(n=len(l), stated=round(sum(x for x, _ in l) / len(l), 3) if l else None,
                              actual=round(sum(y for _, y in l) / len(l), 3) if l else None) for (lo, hi), l in bands.items()}
    worst = max((abs(v['stated'] - v['actual']) for v in cal.values() if v['n'] >= 20), default=0)
    return dict(false_verified=false_verified, n=len(statements), unknown=sum(1 for s in statements if s[0] == 'UNKNOWN'),
                likely=sum(1 for s in statements if s[0] == 'LIKELY'), calibration=cal, worst_gap_bands_n20=round(worst, 3))

def collect(streams, t, budgets, faithful, calib=None):
    st = []
    for nd, stream in streams.items():
        nreg, ntot = 1, 2
        for k, rows in stream:
            for B in budgets:
                env, cand, fin = run_with_budget(rows, t, nreg / ntot, B)
                w, ans, p = display(env, cand, fin, faithful, calib); st.append((w, ans, p, rows))
            nreg += k == 'regular'; ntot += 1
    return st

if __name__ == '__main__':
    rr = random.Random(32)
    tr32 = [(r, c, rr.randrange(c)) for r, c in ((rr.randint(1, 32), rr.randint(1, 32)) for _ in range(400))]
    t = R.solver(S.learn('B3', tr32, 32)[0])
    worlds = (1, 2, 3); budgets = (4, 8, 12, None)
    train_s = {nd: C.tasks(random.Random(100 + nd), 250, nd) for nd in worlds}
    test_s = {nd: C.tasks(random.Random(300 + nd), 250, nd) for nd in worlds}
    res = {'accept': '0 false VERIFIED; LIKELY bands (n>=20) within 0.10 of stated; naive display shown to over-claim'}
    res['naive'] = score(collect(test_s, t, budgets, False)); print('naive', {k: v for k, v in res['naive'].items() if k != 'calibration'}, flush=True)
    res['faithful raw'] = score(collect(test_s, t, budgets, True)); print('faithful raw', res['faithful raw'], flush=True)
    # route change prepared: calibrate stated probability from TRAINING episodes (binning), then re-test
    tr = [s for s in collect(train_s, t, budgets, True) if s[0] == 'LIKELY']
    edges = [0, .3, .5, .6, .7, .8, .9, .95, .99, 1.01]
    table = []
    for lo, hi in zip(edges, edges[1:]):
        l = [(list(a) == r) for w, a, p, r in tr if lo <= p < hi]
        table.append((lo, hi, sum(l) / len(l) if l else (lo + hi) / 2))
    calib = lambda p: next(v for lo, hi, v in table if lo <= p < hi)
    res['faithful calibrated'] = score(collect(test_s, t, budgets, True, calib)); print('faithful calibrated', res['faithful calibrated'], flush=True)
    res['calibration_table'] = table
    for k in ('faithful raw', 'faithful calibrated'):
        r = res[k]; r['PASS'] = r['false_verified'] == 0 and r['worst_gap_bands_n20'] <= .10
    res['naive']['over_claims'] = res['naive']['false_verified']
    (HERE / 'g2_fresh_naive.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
