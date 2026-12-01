"""G26: filtered lineage data. The organism's systematic search: direct table lookup, then a two-sided split
e = A op B with A from the small table and B looked up in the big table (sizes up to ~16). Only held-out-passing
formulas are kept. Resumable; usage: python p5_data.py <split> [seconds]"""
import json, math, pickle, sys, time
from pathlib import Path
import p5_core as C

HERE = Path(__file__).resolve().parent
RUN = HERE / 'p5_run'


def load_premises():
    d = json.loads((HERE / 'p5_premises.json').read_text())
    for k in d:
        for p in d[k]: p['terms'] = [(f, tuple(ps)) for f, ps in p['terms']]
    return d


def search(T, small, prem):
    """returns (c, e, lookups) for the smallest held-out-passing expression found, or (None, None, lookups)."""
    tgt0 = C.seq(prem, C.FIT_N); best, look = None, 0
    def consider(c, e):
        nonlocal best
        if C.holdout_ok(prem, e, c) and (best is None or C.size(e) < C.size(best[1])): best = (c, e)
    for c in range(1, C.CMAX + 1):
        T_ = tuple(c * t for t in tgt0); look += 1
        e = T.get(T_)
        if e is not None: consider(c, e)
    if best: return best[0], best[1], look
    for c in range(1, C.CMAX + 1):
        T_ = tuple(c * t for t in tgt0)
        r = [math.isqrt(t) for t in T_]
        if all(x * x == t for x, t in zip(r, T_)):
            look += 1; e = T.get(tuple(r))
            if e is not None: consider(c, ('SQUARE', e))
        for a, A in small:
            look += 4
            y = tuple(t - x for t, x in zip(T_, A))
            if min(y) >= 0 and y in T: consider(c, ('+', a, T[y]))
            if all(x and t % x == 0 for t, x in zip(T_, A)):
                y = tuple(t // x for t, x in zip(T_, A))
                if y in T: consider(c, ('*', a, T[y]))
            y = tuple(t + x for t, x in zip(T_, A))
            if y in T: consider(c, ('INV_ADD', T[y], a))
            y = tuple(x - t for t, x in zip(T_, A))
            if min(y) >= 0 and y in T: consider(c, ('INV_ADD', a, T[y]))
        if best: break                        # smallest c with a solution
    return (best[0], best[1], look) if best else (None, None, look)


if __name__ == '__main__':
    split = sys.argv[1]; budget = float(sys.argv[2]) if len(sys.argv) > 2 else 540
    T = pickle.load(open(RUN / 'enum_table.pkl', 'rb'))
    small = [(e, v) for v, e in T.items() if C.size(e) <= 6]
    out = RUN / f'data_{split}.jsonl'
    done = set()
    if out.exists(): done = {json.loads(l)['id'] for l in out.read_text().splitlines() if l.strip()}
    prem = [p for p in load_premises()[split] if p['id'] not in done]
    t0 = time.time()
    with open(out, 'a', encoding='utf-8') as f:
        for p in prem:
            c, e, look = search(T, small, p)
            f.write(json.dumps(dict(id=p['id'], c=c, expr=C.prefix(e) if e else None, size=C.size(e) if e else None, lookups=look)) + '\n')
            f.flush()
            if time.time() - t0 > budget: break
    lines = [json.loads(l) for l in out.read_text().splitlines() if l.strip()]
    print(split, 'done', len(lines), 'solved', sum(l['expr'] is not None for l in lines), round(time.time() - t0), 's')
