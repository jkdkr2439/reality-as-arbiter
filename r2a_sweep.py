"""R2a sweep: when does the general rule (REP) beat a times-table (S_k, J_k)? Widen the task family (max size M).
Arms: B2 (tables only), B3 (REP after >= 2 functions of that operator), B3s (REP available from the start).
Tasks: 400 sampled (r,c,q) with r,c <= M; OUT: 200 sampled with max(r,c) in M+1..M+8. Substrate check rebuilds rows."""
import json, random, functools
from pathlib import Path
import r2a_compress as R

def real_rows(r, c, q):  # the substrate: r rows of c points + q points (same as grid() but any size)
    import numpy as np
    g = np.zeros((r + 1, c), int); g[:r, :] = 1; g[r, :q] = 1
    return [int(v) for v in g.sum(1) if v]

def check(toks, lib, r, c, q):
    try: return R.decode(toks, lib) == real_rows(r, c, q)
    except AssertionError: return False

def learn(arm, tasks, M):
    lib = R.Lib(); cur = R.total(lib, tasks); log = []
    while True:
        cands = [('num', n) for n in range(2, M + 1) if n not in lib.num]
        cands += [('f', (op, k)) for op in ('join', 'stack') for k in range(2, M + 1) if (op, k) not in lib.f]
        if arm in ('B3', 'B3s'):
            for op in ('join', 'stack'):
                if op not in lib.rep and (arm == 'B3s' or sum(1 for o, _ in lib.f if o == op) >= 2):
                    cands.append(('rep', op))
        best = None
        for kind, v in cands:
            L = R.Lib(); L.num, L.f, L.rep = dict(lib.num), set(lib.f), set(lib.rep)
            if kind == 'num': L.num[v] = f'N{v}'
            elif kind == 'f': L.f.add(v)
            else: L.rep.add(v)
            tt = R.total(L, tasks)
            if best is None or tt < best[0]: best = (tt, kind, v, L)
        if best is None or best[0] >= cur: break
        log.append(f'{best[1]} {best[2]}'); cur, lib = best[0], best[3]
    return lib, cur, log

if __name__ == '__main__':
    out = {}
    for M in (8, 16, 24, 32):
        rng = random.Random(M)
        tasks = [(r, c, rng.randrange(c)) for r, c in ((rng.randint(1, M), rng.randint(1, M)) for _ in range(400))]
        ood = []
        while len(ood) < 200:
            r, c = rng.randint(1, M + 8), rng.randint(1, M + 8)
            if max(r, c) > M: ood.append((r, c, rng.randrange(c)))
        for arm in ('B2', 'B3', 'B3s'):
            lib, tot, log = learn(arm, tasks, M)
            t = R.solver(lib)
            p_out = sum(check(t(*x)[1], lib, *x) for x in ood) / len(ood)
            uses_rep = sum(any(tok in ('RJ', 'RS') for tok in t(*x)[1]) for x in tasks)
            rec = dict(total=tot, library_cost=lib.cost(), n_num=len(lib.num), n_tables=len(lib.f), rep=sorted(lib.rep),
                       tasks_using_rep=uses_rep, out_cost=sum(t(*x)[0] for x in ood), out_substrate_pass=p_out,
                       order=log[:12])
            out[f'M{M}_{arm}'] = rec
            print(f'M={M:2d} {arm:3s}: total {tot:6d} lib {lib.cost():4d} numerals {len(lib.num):2d} tables {len(lib.f):2d}'
                  f' REP {rec["rep"]} (used in {uses_rep}/400) | OUT cost {rec["out_cost"]} pass {p_out:.3f}', flush=True)
    Path('results/r2a_sweep.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
