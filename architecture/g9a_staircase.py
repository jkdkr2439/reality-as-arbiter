"""G9a: same architecture on a non-rectangular family (arithmetic-progression rows: staircases, triangles)."""
import json, random
from pathlib import Path
HERE = Path(__file__).resolve().parent
READ, TEST = 1, 6
DS = range(-2, 3)

def ap(a, d, h): return [max(1, a + d * i) for i in range(h)]

def tasks(rng, n):
    out = []
    while len(out) < n:
        a, d, h = rng.randint(1, 10), rng.choice(list(DS)), rng.randint(3, 12)
        rows = ap(a, d, h)
        if rng.random() < .5:
            for i in rng.sample(range(h), 2): rows[i] = rng.choice([v for v in range(1, 17) if v != rows[i]])
            out.append(('near', rows))
        else: out.append(('regular', rows))
    return out

def fits(h, known, maxmis):
    out = []
    for a in range(1, 17):
        for d in DS:
            r = ap(a, d, h); mis = sum(1 for i, v in known.items() if r[i] != v)
            if mis <= maxmis: out.append((mis, r))
    return out

def deviations(rows):
    return min(m for m, _ in fits(len(rows), dict(enumerate(rows)), len(rows)))

from math import comb
def belief(h, known, PK, _unused=None):
    """-> (hypothesis rows, P(all rows right)); PK = learned distribution of the number of deviating rows."""
    f = fits(h, known, 2)
    if not f: return None, 0.0
    mmin = min(m for m, _ in f); best = [r for m, r in f if m == mmin]
    hyp = [known.get(i, best[0][i]) for i in range(h)]
    share = sum(1 for r in best if all(r[i] == hyp[i] for i in range(h) if i not in known)) / len(best)
    n = len(known); w = {}
    for k, pk in PK.items():
        if k < mmin or k - mmin > h - n or k > h: continue
        w[k] = pk * comb(n, mmin) * comb(h - n, k - mmin) / comb(h, k)
    z = sum(w.values())
    return hyp, (share * w.get(mmin, 0) / z) if z else 0.0

def episode(real, rho, delta, budget=None):
    h = len(real); known = {}; cost = 0; order = [0, 1, h - 1] + list(range(2, h - 1)); tried = set()
    while True:
        if len(known) == h: return dict(cost=cost, ok=True, word='VERIFIED', ans=[known[i] for i in range(h)], p=1.0, done=True)
        hyp, p = belief(h, known, rho, delta) if known else (None, 0.0)
        if hyp is not None and tuple(hyp) in tried: p = 0.0
        act = 'TEST' if (hyp is not None and p * (h - len(known)) > TEST) else 'READ'
        need = TEST if act == 'TEST' else READ
        if budget is not None and cost + need > budget:
            if hyp is None: return dict(cost=cost, ok=None, word='UNKNOWN', ans=None, p=None, done=False)
            return dict(cost=cost, ok=None, word='LIKELY', ans=hyp, p=p, done=False)
        if act == 'READ':
            i = next(i for i in order if i not in known); known[i] = real[i]; cost += READ; continue
        cost += TEST; tried.add(tuple(hyp))
        if hyp == real: return dict(cost=cost, ok=True, word='VERIFIED', ans=hyp, p=1.0, done=True)
        j = next(j for j in range(h) if hyp[j] != real[j]); known[j] = real[j]   # substrate says where it broke

def calibration(st):
    bands = {(0, .5): [], (.5, .75): [], (.75, .9): [], (.9, 1.01): []}
    for p, right in st:
        for (lo, hi), l in bands.items():
            if lo <= p < hi: l.append((p, right))
    cal = {f'{lo}-{hi}': dict(n=len(l), stated=round(sum(x for x, _ in l) / len(l), 3) if l else None,
                              actual=round(sum(y for _, y in l) / len(l), 3) if l else None) for (lo, hi), l in bands.items()}
    worst = max((abs(v['stated'] - v['actual']) for v in cal.values() if v['n'] >= 20), default=None)
    return cal, worst

if __name__ == '__main__':
    train, test = tasks(random.Random(1), 400), tasks(random.Random(2), 600)
    from collections import Counter
    cnt = Counter(deviations(r) for _, r in train); PK = {k: v / len(train) for k, v in cnt.items()}
    rho, delta = PK, None
    res = dict(learned_K_distribution={k: round(v, 3) for k, v in sorted(PK.items())})
    eps = [episode(r, rho, delta) for k, r in test]
    res['G1'] = dict(mean_cost=round(sum(e['cost'] for e in eps) / len(eps), 2), wrong=sum(1 for e in eps if not e['ok']),
                     read_everything=round(sum(len(r) for _, r in test) / len(test), 2))
    st, false_ver, naive_false = [], 0, 0
    for k, r in test:
        for B in (4, 8, 12, None):
            e = episode(r, rho, delta, B)
            if e['word'] == 'VERIFIED' and e['ans'] != r: false_ver += 1
            if e['word'] == 'LIKELY': st.append((e['p'], e['ans'] == r))
            if e['ans'] is not None and e['ans'] != r: naive_false += 1   # naive display states every guess as fact
    cal, worst = calibration(st)
    res['G2'] = dict(false_verified=false_ver, likely=len(st), calibration=cal, worst_gap=worst, naive_false_facts=naive_false)
    res['PASS'] = res['G1']['wrong'] == 0 and res['G1']['mean_cost'] < res['G1']['read_everything'] and false_ver == 0 \
        and worst is not None and worst <= .10 and naive_false > 0
    print(json.dumps(res, indent=1))
    (HERE / 'g9a2_results.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
