"""G35/G36: the reader reads each block of a layer separately; P solves each block (library first, then enumeration);
the combined closed form for the whole premise is checked by the substrate and proved whole by Lean.
Usage: python p7_decomp.py <split> [lean]"""
import json, math, pickle, sys, time
from pathlib import Path
import p5_core as C
from p5_data import load_premises, search, RUN

OUT = C.HERE / 'p7_run'; OUT.mkdir(exist_ok=True)
LIB_FILE = OUT / 'block_library.json'


def blocks(prem):
    """what the substrate shows per layer: one point block per term."""
    return [dict(terms=[t], id=-1) for t in prem['terms']]

def block_key(b): f, ps = b['terms'][0]; return f'{f}:{",".join(map(str, ps))}'

def num(m):
    """an integer in the organism's grammar (numerals 1..9, +, *)."""
    if m <= 9: return str(m)
    q, r = divmod(m, 9)
    t = ('*', '9', num(q)) if q > 1 else '9'
    return ('+', t, num(r)) if r else t

def combine(sols):
    L = 1
    for c, _ in sols: L = L * c // math.gcd(L, c)
    e = None
    for c, x in sols:
        part = x if L // c == 1 else ('*', num(L // c), x)
        e = part if e is None else ('+', e, part)
    return L, e


class Library:
    """verified block forms (substrate held-out + Lean-accepted as part of a whole proof), reused across premises."""
    def __init__(self):
        self.d = json.loads(LIB_FILE.read_text()) if LIB_FILE.exists() else {}
        self.reuse = 0
    def get(self, b):
        r = self.d.get(block_key(b))
        if r: self.reuse += 1; return r['c'], C.from_prefix(r['expr'])
    def put(self, b, c, e): self.d.setdefault(block_key(b), dict(c=c, expr=C.prefix(e)))
    def save(self): LIB_FILE.write_text(json.dumps(self.d, indent=0))


def solve(prem, T, small, lib, cache, proposer=None):
    """returns (c, e, path, block_sources) or None."""
    sols, src = [], []
    for b in blocks(prem):
        k = block_key(b)
        got = lib.get(b) if lib else None
        if got: sols.append(got); src.append('library'); continue
        if k in cache: r = cache[k]
        else:
            r = None
            if proposer is not None: r = proposer(b)
            if r is None:
                c, e, _ = search(T, small, b)
                r = (c, e) if e is not None else None
            for big in (BIG7, BIG8):                  # effort escalates only on blocks still unsolved
                if r is None and big:
                    c, e, _ = search(T, big(), b)
                    r = (c, e) if e is not None else None
            cache[k] = r
        if r is None: return None
        sols.append(r); src.append('search')
    L, e = combine(sols)
    if not C.holdout_ok(prem, e, L): return None
    return L, e, src, sols


BIG7 = BIG8 = None

def load_tables():
    global BIG7, BIG8
    T = pickle.load(open(RUN / 'enum_table.pkl', 'rb'))
    small = [(e, v) for v, e in T.items() if C.size(e) <= 6]
    memo = {}
    def mk(s):
        return lambda: memo.setdefault(s, [(e, v) for v, e in T.items() if C.size(e) <= s])
    BIG7, BIG8 = mk(7), mk(8)
    return T, small


if __name__ == '__main__':
    split = sys.argv[1]; do_lean = len(sys.argv) > 2
    T, small = load_tables(); lib = Library(); cache = {}
    prem = load_premises()[split]; t0 = time.time(); rows = []
    for p in prem:
        r = solve(p, T, small, lib, cache)
        rows.append(dict(id=p['id'], nblocks=len(p['terms']), c=r[0] if r else None, expr=C.prefix(r[1]) if r else None,
                         sources=r[2] if r else None))
    print(split, 'decomposition substrate-passed', sum(r['expr'] is not None for r in rows), '/', len(rows), round(time.time() - t0), 's', flush=True)
    res = dict(split=split, rows=rows)
    if do_lean:
        P = {p['id']: p for p in prem}
        items = [(P[r['id']], r['c'], C.from_prefix(r['expr'])) for r in rows if r['expr']]
        acc, neg, hs = {}, {}, []
        for j in range(0, len(items), 250):            # chunks keep each kernel run short
            a, h, _ = C.lean_batch(items[j:j + 250], f'p7_{split}_{j}')
            n_, _, _ = C.lean_batch(items[j:j + 250], f'p7_{split}_{j}_neg', negative=True)
            acc.update(a); neg.update(n_); hs.append(h)
        h = hs
        bad = [i for i, (p, c, e) in zip(acc, items) if acc[i] and
               not all(sum(v * n ** d for d, v in C.expand(e).items()) == c * C.S(p, n) for n in range(0, 31))]
        for r in rows: r['lean'] = bool(acc.get(r['id']))
        if lib is not None:                       # library entries only from blocks of Lean-accepted wholes
            for r in rows:
                if r.get('lean'):
                    for b, s in zip(blocks(P[r['id']]), r['sources']):
                        if s == 'search': lib.put(b, *cache[block_key(b)])
            lib.save()
        two = [r for r in rows if r['nblocks'] == 2]
        res.update(lean_verified=sum(acc.values()), negatives_accepted=sum(neg.values()), false_verified=bad, lean_sha256=h,
                   two_block_verified=sum(r.get('lean', False) for r in two), two_block_total=len(two),
                   library_size=len(lib.d) if lib else None, library_reuse=lib.reuse if lib else None)
        print({k: v for k, v in res.items() if k != 'rows'}, flush=True)
    (OUT / f'decomp_{split}.json').write_text(json.dumps(res))
