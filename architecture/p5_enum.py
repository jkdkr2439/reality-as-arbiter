"""Systematic enumeration of the organism's grammar by size, deduplicated by the substrate's view (values at n = 1..7).
One table serves every premise: look up c * S(1..7) for c = 1..CMAX."""
import sys, time, pickle
from pathlib import Path
import p5_core as C

HERE = Path(__file__).resolve().parent


def build(max_size, limit=2_500_000):
    table = {}                                   # value vector -> smallest expression
    by_size = {s: [] for s in range(1, max_size + 1)}
    def add(e, vals, s):
        if vals not in table:
            table[vals] = e; by_size[s].append((e, vals))
    for leaf in C.LEAVES:
        add(leaf, tuple(C.ev(leaf, n) for n in C.FIT_N), 1)
    for s in range(2, max_size + 1):
        for e, v in by_size[s - 1]:                                  # unary: SQUARE
            add(('SQUARE', e), tuple(x * x for x in v), s)
        for s1 in range(1, s - 1):
            s2 = s - 1 - s1
            for e1, v1 in by_size[s1]:
                for e2, v2 in by_size[s2]:
                    add(('+', e1, e2), tuple(a + b for a, b in zip(v1, v2)), s)
                    add(('*', e1, e2), tuple(a * b for a, b in zip(v1, v2)), s)
                    if all(a >= b for a, b in zip(v1, v2)):
                        add(('INV_ADD', e1, e2), tuple(a - b for a, b in zip(v1, v2)), s)
                if len(table) > limit: break
            if len(table) > limit: break
        print('size', s, 'new', len(by_size[s]), 'table', len(table), flush=True)
        if len(table) > limit: break
    return table


def solve(table, prem):
    """smallest matching expression over c = 1..CMAX that also passes held-out counts; also the number of lookups."""
    tgt = C.seq(prem, C.FIT_N); best = None
    for c in range(1, C.CMAX + 1):
        e = table.get(tuple(c * t for t in tgt))
        if e is not None and C.holdout_ok(prem, e, c) and (best is None or C.size(e) < C.size(best[1])):
            best = (c, e)
    return best


if __name__ == '__main__':
    t0 = time.time()
    T = build(int(sys.argv[1]) if len(sys.argv) > 1 else 9)
    print('built', len(T), round(time.time() - t0), 's')
    with open(HERE / 'p5_run' / 'enum_table.pkl', 'wb') as f: pickle.dump(T, f)
