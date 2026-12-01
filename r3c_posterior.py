"""R3c: evidence-specific trust (posterior over regular vs irregular), rho learned from experience."""
import json, random, math
from pathlib import Path
import r2a_compress as R, r2a_sweep as S, r3_loop as L

def regular_hyps(h, known):
    c = known.get(0); out = []
    if c is None: return out
    for r, q in [(h, 0)] + [(h - 1, q) for q in range(1, c)]:
        rows = [c] * r + ([q] if q else [])
        if all(rows[i] == v for i, v in known.items()): out.append(tuple(rows))
    return out

def episode(real, t, rho, tau=0.75):
    h = len(real); known = {}; cost = L.READ; reads = 1; tests = 0
    order = [0, h - 1] + list(range(1, h - 1)); nxt = [0]
    def read_next():
        nonlocal cost, reads
        while order[nxt[0]] in known: nxt[0] += 1
        i = order[nxt[0]]; known[i] = real[i]; cost += L.READ; reads += 1
    read_next(); tried = set()
    while True:
        regs = [x for x in regular_hyps(h, known) if x not in tried]
        if regs and len(known) < h:
            w = [2.0 ** -L.rows_cost(list(x), t) for x in regs]
            like_irr = (1 / L.WMAX) ** (len(known) - 1)          # row 0 is free under both classes
            z = rho * sum(w) + (1 - rho) * like_irr
            i = max(range(len(regs)), key=lambda j: w[j]); p = rho * w[i] / z
            if p >= tau:
                cost += L.TEST; tests += 1; tried.add(regs[i])
                if list(regs[i]) == real: return cost, True
                j = next(j for j in range(h) if regs[i][j] != real[j]); known[j] = real[j]
                continue
        if len(known) == h:
            cost += L.TEST; tests += 1; return cost, None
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
        for mode in ('rho=0.5 fixed', 'rho learned'):
            nreg, ntot = 1, 2; acc = {'regular': [], 'irregular': []}
            for k, rows in stream:
                rho = 0.5 if mode.endswith('fixed') else nreg / ntot
                c, guessed = episode(rows, t, rho); acc[k].append(c)
                is_reg = len(set(rows[:-1])) == 1 and (len(rows) == 1 or rows[-1] <= rows[0])
                nreg += is_reg; ntot += 1
            rec = {k: round(sum(v) / len(v), 2) for k, v in acc.items()}
            rec['overall'] = round(sum(sum(v) for v in acc.values()) / len(stream), 2); rec['final_rho'] = round(nreg / ntot, 3)
            res[f'{ln}_{mode}'] = rec
            print(f'{ln:4s} {mode:13s}: regular {rec["regular"]:6.2f}  irregular {rec["irregular"]:6.2f}  overall {rec["overall"]:6.2f}', flush=True)
    full = {k: round(sum(len(r) + 1 + L.TEST for kk, r in stream if kk == k) / sum(1 for kk, _ in stream if kk == k), 2) for k in ('regular', 'irregular')}
    full['overall'] = round(sum(len(r) + 1 + L.TEST for _, r in stream) / len(stream), 2)
    print('read-everything:', full); res['read_everything'] = full
    Path('results/r3c.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
