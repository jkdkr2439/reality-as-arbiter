"""R3b: learn the confidence margin from breaks (see PLAN.md)."""
import json, random
from pathlib import Path
import r2a_compress as R, r2a_sweep as S, r3_loop as L

def episode(real, t, delta):
    h = len(real); known = {}; cost = L.READ; reads, tests, fails = 1, 0, 0
    order = [0, h - 1] + list(range(1, h - 1)); nxt = [0]
    def read_next():
        nonlocal cost, reads
        while order[nxt[0]] in known: nxt[0] += 1
        i = order[nxt[0]]; known[i] = real[i]; cost += L.READ; reads += 1
    read_next()
    while True:
        hyp = sorted((L.rows_cost(list(x), t), x) for x in L.hypotheses(h, known))
        best = hyp[0]; margin = hyp[1][0] - best[0] if len(hyp) > 1 else 99
        if margin >= delta or len(known) == h:
            cost += L.TEST; tests += 1
            if list(best[1]) == real: return cost, fails
            fails += 1; i = next(i for i in range(h) if best[1][i] != real[i]); known[i] = real[i]
        else:
            read_next()

if __name__ == '__main__':
    tr8 = [(r, c, q) for r in range(1, 9) for c in range(1, 9) for q in range(c)]
    rr = random.Random(32)
    tr32 = [(r, c, rr.randrange(c)) for r, c in ((rr.randint(1, 32), rr.randint(1, 32)) for _ in range(400))]
    libs = {'L0': R.Lib(), 'Ltab': R.learn(2, tr8)[0], 'Lrep': S.learn('B3', tr32, 32)[0]}
    rng = random.Random(5)
    stream = L.make_tasks(rng, 1, 8, 300) + L.make_tasks(rng, 9, 16, 300); rng.shuffle(stream)
    res = {}
    for ln, lib in libs.items():
        t = R.solver(lib)
        for mode in ('fixed', 'adaptive'):
            delta = 3; acc = {'regular': [], 'irregular': []}; trace = []
            for k, rows in stream:
                c, f = episode(rows, t, delta)
                acc[k].append(c)
                if mode == 'adaptive':
                    delta = delta + 2 * f if f else max(1, delta - 1)
                trace.append(delta)
            rec = {k: round(sum(v) / len(v), 2) for k, v in acc.items()}
            rec['overall'] = round(sum(sum(v) for v in acc.values()) / len(stream), 2)
            rec['final_margin'] = delta; rec['mean_margin'] = round(sum(trace) / len(trace), 2)
            res[f'{ln}_{mode}'] = rec
            print(f'{ln:4s} {mode:8s}: regular {rec["regular"]:6.2f}  irregular {rec["irregular"]:6.2f}  overall {rec["overall"]:6.2f}'
                  f'  margin mean {rec["mean_margin"]}', flush=True)
    full = {k: round(sum(len(r) + 1 + L.TEST for kk, r in stream if kk == k) / sum(1 for kk, _ in stream if kk == k), 2) for k in ('regular', 'irregular')}
    print('read-everything:', full); res['read_everything'] = full
    Path('results/r3b.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
