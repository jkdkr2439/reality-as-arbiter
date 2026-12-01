"""R3: look, imagine (sandbox), test (substrate). See PLAN.md round 3."""
import json, random
from pathlib import Path
import r2a_compress as R
import r2a_sweep as S

WMAX, READ, TEST, DELTA = 16, 1, 3, 3

def rows_cost(rows, t):
    """encoding cost of an arbitrary row list under a library: maximal runs of equal rows -> blocks."""
    c, i = 0, 0
    while i < len(rows):
        j = i
        while j < len(rows) and rows[j] == rows[i]: j += 1
        c += t.blk(j - i, rows[i])[0] + (1 if i else 0); i = j
    return c

def hypotheses(h, known):
    """layouts of h rows consistent with known {row: length}."""
    out = set()
    c = known.get(0)
    if c is not None:
        for r, q in [(h, 0)] + [(h - 1, q) for q in range(1, c)]:
            rows = [c] * r + ([q] if q else [])
            if all(rows[i] == v for i, v in known.items()): out.add(tuple(rows))
    base = list(out)
    for rows in base:  # single deviation on an unread row
        for i in range(h):
            if i in known: continue
            for v in range(1, WMAX + 1):
                if v != rows[i]:
                    alt = list(rows); alt[i] = v; out.add(tuple(alt))
    if not out:  # nothing structured fits: fill unknown rows with the most common known length
        fill = max(set(known.values()), key=list(known.values()).count)
        out.add(tuple(known.get(i, fill) for i in range(h)))
    return out

def episode(real, t):
    h = len(real); known = {}; cost = READ  # read the column height
    order = [0, h - 1] + list(range(1, h - 1))
    reads, tests = 1, 0
    nxt = 0
    def read_next():
        nonlocal nxt, cost, reads
        while order[nxt] in known: nxt += 1
        i = order[nxt]; known[i] = real[i]; cost += READ; reads += 1
    read_next()
    while True:
        hyp = sorted((rows_cost(list(x), t), x) for x in hypotheses(h, known))
        best = hyp[0]; margin = hyp[1][0] - best[0] if len(hyp) > 1 else 99
        if margin >= DELTA or len(known) == h:
            cost += TEST; tests += 1
            if list(best[1]) == real: return dict(cost=cost, reads=reads, tests=tests, ok=True)
            i = next(i for i in range(h) if best[1][i] != real[i]); known[i] = real[i]  # substrate says where it broke
        else:
            read_next()

def make_tasks(rng, lo, hi, n):
    tasks = []
    while len(tasks) < n:
        if rng.random() < .8:
            r, c = rng.randint(1, hi), rng.randint(2, hi)
            if max(r, c) < lo: continue
            q = rng.randrange(c); rows = [c] * r + ([q] if q else [])
            if len(rows) > WMAX: continue
            tasks.append(('regular', rows))
        else:
            h = rng.randint(max(2, lo), hi); tasks.append(('irregular', [rng.randint(1, min(hi, WMAX)) for _ in range(h)]))
    return tasks

if __name__ == '__main__':
    rng = random.Random(3)
    libs = {'L0': R.Lib()}
    tr8 = [(r, c, q) for r in range(1, 9) for c in range(1, 9) for q in range(c)]
    libs['Ltab'] = R.learn(2, tr8)[0]
    rr = random.Random(32)
    tr32 = [(r, c, rr.randrange(c)) for r, c in ((rr.randint(1, 32), rr.randint(1, 32)) for _ in range(400))]
    libs['Lrep'] = S.learn('B3', tr32, 32)[0]
    print({k: dict(num=len(v.num), tables=len(v.f), rep=sorted(v.rep)) for k, v in libs.items()})
    sets = {'IN': make_tasks(rng, 1, 8, 300), 'OUT': make_tasks(rng, 9, 16, 300)}
    res = {}
    for ln, lib in libs.items():
        t = R.solver(lib)
        for sn, tasks in sets.items():
            for kind in ('regular', 'irregular'):
                eps = [episode(rows, t) for k, rows in tasks if k == kind]
                full = sum(len(rows) for k, rows in tasks if k == kind) / len(eps)
                rec = dict(n=len(eps), mean_cost=round(sum(e['cost'] for e in eps) / len(eps), 2),
                           mean_reads=round(sum(e['reads'] for e in eps) / len(eps), 2),
                           mean_tests=round(sum(e['tests'] for e in eps) / len(eps), 2),
                           read_everything_cost=round(full + 1 + TEST, 2), all_correct=all(e['ok'] for e in eps))
                res[f'{ln}_{sn}_{kind}'] = rec
                print(f'{ln:4s} {sn:3s} {kind:9s}: cost {rec["mean_cost"]:6.2f} (reads {rec["mean_reads"]:5.2f}, tests {rec["mean_tests"]:4.2f})'
                      f' vs read-everything {rec["read_everything_cost"]:6.2f}; all correct {rec["all_correct"]}', flush=True)
    Path('results/r3.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
