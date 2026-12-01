"""G9b: same architecture on real measured data (PhotoGEA C4 A-Ci curves; 2021 train, 2022 test)."""
import os, shutil
import csv, json, math, random
from collections import defaultdict
from pathlib import Path
HERE = Path(__file__).resolve().parent
SRC = Path(os.environ.get('SUBSTRATE_DATA', Path(__file__).resolve().parents[1] / 'data')) / 'c4_aci.csv'
READ, TEST, TOL, K = 1, 6, 2.0, 121.0

def curves():
    g = defaultdict(list)
    for x in csv.DictReader(open(SRC, encoding='utf-8', errors='ignore')):
        try: ca, a, obs = float(x['Ca']), float(x['A']), int(float(x['obs']))
        except ValueError: continue
        g[(x['date'][:8], x['instrument'], x['species'], x['plot'])].append((obs, ca, a))
    out = {}
    for k, pts in g.items():
        pts.sort(); out[k] = [(ca, a) for _, ca, a in pts]
    return out

def shape(ca): return 1 - math.exp(-max(ca, 0) / K)

def predict(curve, known):
    """fit A = amax * shape(Ca) + b through the read points (least squares; b = 0 with one point)."""
    xs = [shape(curve[i][0]) for i in known]; ys = [known[i] for i in known]
    if len(xs) == 1: amax, b = ys[0] / max(xs[0], 1e-9), 0.0
    else:
        mx, my = sum(xs) / len(xs), sum(ys) / len(ys); vx = sum((x - mx) ** 2 for x in xs)
        amax = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / vx if vx > 1e-12 else my / max(mx, 1e-9)
        b = my - amax * mx
    out = []
    pts = sorted((curve[i][0], known[i]) for i in known)
    for i in range(len(curve)):
        if i in known: out.append(known[i]); continue
        ca = curve[i][0]
        lo = [p for p in pts if p[0] <= ca]; hi = [p for p in pts if p[0] >= ca]
        if lo and hi:
            (x0, y0), (x1, y1) = lo[-1], hi[0]
            out.append(y0 if x1 == x0 else y0 + (y1 - y0) * (ca - x0) / (x1 - x0))
        else:
            out.append(amax * shape(ca) + b)
    return out

ORDER = lambda c: sorted(range(len(c)), key=lambda i: -c[i][0])[:1] + sorted(range(len(c)), key=lambda i: c[i][0])[:1]

def read_order(c):
    first = ORDER(c); rest = [i for i in sorted(range(len(c)), key=lambda i: c[i][0]) if i not in first]
    return first + rest[len(rest) // 2::-1] + rest[len(rest) // 2 + 1:]

def learn_point_belief(train):
    """P(|error| <= TOL) for an unread point, by number of reads (1, 2, 3, 4+) and Ca band, from training curves."""
    tab = defaultdict(lambda: [0, 0])
    for c in train:
        order = read_order(c)
        for n in range(1, len(c)):
            known = {i: c[i][1] for i in order[:n]}; pred = predict(c, known)
            for i in range(len(c)):
                if i in known: continue
                key = gapkey(c, known, n, i)
                tab[key][0] += abs(pred[i] - c[i][1]) <= TOL; tab[key][1] += 1
    return {k: (v[0] + 1) / (v[1] + 2) for k, v in tab.items()}

def gapkey(c, known, n, i):
    g = min(abs(c[i][0] - c[j][0]) for j in known)
    return (min(n, 4), 0 if g < 30 else 1 if g < 100 else 2 if g < 300 else 3)

def point_p(belief, c, known, i):
    return belief.get(gapkey(c, known, len(known), i), .5)

def episode(c, belief, budget=None):
    order = read_order(c); known = {}; cost = 0; real = [a for _, a in c]
    while True:
        if len(known) == len(c): return dict(cost=cost, committed=True, ok=True, known=dict(known), pred=real)
        if known:
            pred = predict(c, known); unread = [i for i in range(len(c)) if i not in known]
            p_all = math.prod(point_p(belief, c, known, i) for i in unread)
        else:
            pred, unread, p_all = None, list(range(len(c))), 0.0
        act = 'TEST' if (pred is not None and p_all * len(unread) > TEST) else 'READ'
        need = TEST if act == 'TEST' else READ
        if budget is not None and cost + need > budget:
            return dict(cost=cost, committed=False, ok=None, known=dict(known), pred=pred)
        if act == 'READ':
            i = next(i for i in order if i not in known); known[i] = real[i]; cost += READ; continue
        cost += TEST
        bad = [i for i in unread if abs(pred[i] - real[i]) > TOL]
        if not bad: return dict(cost=cost, committed=True, ok=True, known=dict(known), pred=pred)
        known[bad[0]] = real[bad[0]]                          # the substrate reports the first broken point

if __name__ == '__main__':
    cs = curves()
    train = [v for k, v in cs.items() if k[0].startswith('2021') and len(v) >= 6]
    test = [v for k, v in cs.items() if k[0].startswith('2022') and len(v) >= 6]
    belief = learn_point_belief(train)
    eps = [episode(c, belief) for c in test]
    res = dict(n_train=len(train), n_test=len(test), points_test=sum(map(len, test)))
    res['G1'] = dict(mean_cost=round(sum(e['cost'] for e in eps) / len(eps), 2), wrong=sum(1 for e in eps if not e['ok']),
                     read_everything=round(sum(map(len, test)) / len(test), 2))
    from collections import defaultdict as dd
    counts = dd(lambda: [0, 0])
    for c in train:                                        # prior counts from the old year
        order = read_order(c)
        for n in range(1, len(c)):
            known = {i: c[i][1] for i in order[:n]}; pred = predict(c, known)
            for i in range(len(c)):
                if i not in known: k = gapkey(c, known, n, i); counts[k][0] += abs(pred[i] - c[i][1]) <= TOL; counts[k][1] += 1
    W_OLD = 0.2                                            # old-year evidence is down-weighted once the new year speaks
    def online_belief():
        return {k: (W_OLD * v[0] + nv[0] + 1) / (W_OLD * v[1] + nv[1] + 2) for k, v in counts.items() for nv in [new_counts[k]]}
    new_counts = dd(lambda: [0, 0])
    st, false_ver, naive_false = [], 0, 0
    for c in test:
        belief = online_belief()
        real = [a for _, a in c]
        for B in (2, 4, 6, 8, None):
            e = episode(c, belief, B)
            if e['committed']:
                false_ver += sum(1 for i in range(len(c)) if abs(e['pred'][i] - real[i]) > TOL)
                continue
            if e['pred'] is None: continue
            for i in range(len(c)):
                if i in e['known']: continue                         # read points: VERIFIED and exact
                p = point_p(belief, c, e['known'], i); right = abs(e['pred'][i] - real[i]) <= TOL
                st.append((p, right)); naive_false += not right
        order = read_order(c)                              # after the curve is verified: learn from it
        for n in range(1, len(c)):
            known = {i: c[i][1] for i in order[:n]}; pred = predict(c, known)
            for i in range(len(c)):
                if i not in known: k = gapkey(c, known, n, i); new_counts[k][0] += abs(pred[i] - c[i][1]) <= TOL; new_counts[k][1] += 1
    bands = {(0, .5): [], (.5, .75): [], (.75, .9): [], (.9, 1.01): []}
    for p, r in st:
        for (lo, hi), l in bands.items():
            if lo <= p < hi: l.append((p, r))
    cal = {f'{lo}-{hi}': dict(n=len(l), stated=round(sum(x for x, _ in l) / len(l), 3) if l else None,
                              actual=round(sum(y for _, y in l) / len(l), 3) if l else None) for (lo, hi), l in bands.items()}
    worst = max((abs(v['stated'] - v['actual']) for v in cal.values() if v['n'] >= 20), default=None)
    res['G2'] = dict(false_verified=false_ver, likely_point_statements=len(st), calibration=cal, worst_gap=worst, naive_false_facts=naive_false)
    res['PASS'] = res['G1']['wrong'] == 0 and res['G1']['mean_cost'] < res['G1']['read_everything'] and false_ver == 0 \
        and worst is not None and worst <= .10 and naive_false > 0
    print(json.dumps(res, indent=1))
    (HERE / 'g9b3_results.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
