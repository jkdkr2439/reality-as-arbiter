"""G6: the sandbox invents operators by anti-unification of its own encodings; MDL keeps them; substrate checks."""
import functools, itertools, json, random
from pathlib import Path
HERE = Path(__file__).resolve().parent

SUPPLIED = {'1', 'J', 'S', 'REPJ', 'REPS', 'N'}
NUMERALS = range(2, 10)

def size(t):
    if t[0] in ('1', 'N', 'V'): return 1
    if t[0] == 'F': return 1 + sum(size(a) for a in t[2])
    return 1 + sum(size(a) for a in t[1:])

@functools.lru_cache(None)
def num(n):
    """cheapest single-row tree of length n over supplied ops."""
    best = None
    def take(t):
        nonlocal best
        if best is None or size(t) < size(best): best = t
    if n in NUMERALS: take(('N', n))
    if n == 1: take(('1',))
    for a in range(1, n // 2 + 1): take(('J', num(a), num(n - a)))
    for k in range(2, n):
        if n % k == 0: take(('REPJ', num(k), num(n // k)))
    return best

def encode(r, c, q):
    b = ('REPS', num(r), num(c))
    return ('S', b, num(q)) if q else b

# ---------- substrate: expand and rebuild ----------
def rows(t, lib):
    op = t[0]
    if op == '1': return [1]
    if op == 'N': return [t[1]]
    if op == 'F':
        tmpl, nv = lib[t[1]]; return rows(subst(tmpl, t[2]), lib)
    if op == 'J':
        a, b = rows(t[1], lib), rows(t[2], lib); assert len(a) == 1 and len(b) == 1; return [a[0] + b[0]]
    if op == 'S': return rows(t[1], lib) + rows(t[2], lib)
    k = rows(t[1], lib); assert len(k) == 1; x = rows(t[2], lib)
    if op == 'REPJ': assert len(x) == 1; return [x[0] * k[0]]
    return x * k[0]

def subst(t, args):
    if t[0] == 'V': return args[t[1]]
    if t[0] in ('1', 'N'): return t
    if t[0] == 'F': return ('F', t[1], tuple(subst(a, args) for a in t[2]))
    return (t[0],) + tuple(subst(a, args) for a in t[1:])

def real_rows(r, c, q): return [c] * r + ([q] if q else [])

# ---------- sandbox: anti-unification ----------
def lgg(a, b, table):
    if a == b: return a
    if a[0] == b[0] and a[0] not in ('1', 'N', 'V', 'F') and len(a) == len(b):
        return (a[0],) + tuple(lgg(x, y, table) for x, y in zip(a[1:], b[1:]))
    key = (a, b)
    if key not in table: table[key] = len(table)
    return ('V', table[key])

def subtrees(t):
    yield t
    if t[0] == 'F':
        for a in t[2]: yield from subtrees(a)
    elif t[0] not in ('1', 'N', 'V'):
        for a in t[1:]: yield from subtrees(a)

def match(p, t, b):
    if p[0] == 'V':
        if p[1] in b: return b[p[1]] == t
        b[p[1]] = t; return True
    if p[0] != t[0]: return False
    if p[0] in ('1',): return True
    if p[0] == 'N': return p[1] == t[1]
    if p[0] == 'F': return p[1] == t[1] and len(p[2]) == len(t[2]) and all(match(x, y, b) for x, y in zip(p[2], t[2]))
    return len(p) == len(t) and all(match(x, y, b) for x, y in zip(p[1:], t[1:]))

def rewrite(t, name, tmpl, nv):
    b = {}
    if match(tmpl, t, b) and len(b) == nv:
        return ('F', name, tuple(rewrite(b[i], name, tmpl, nv) for i in range(nv)))
    if t[0] == 'F': return ('F', t[1], tuple(rewrite(a, name, tmpl, nv) for a in t[2]))
    if t[0] in ('1', 'N', 'V'): return t
    return (t[0],) + tuple(rewrite(a, name, tmpl, nv) for a in t[1:])

def nvars(t): return len({x[1] for x in subtrees(t) if x[0] == 'V'})

def invent(trees, lib, rounds=4, pairs=4000, rng=None):
    log = []
    for rd in range(rounds):
        subs = list({s for t in trees for s in subtrees(t) if size(s) >= 3})
        cands = set()
        for _ in range(pairs):
            a, b = rng.choice(subs), rng.choice(subs)
            if a[0] != b[0] or a == b: continue
            g = lgg(a, b, {})
            if 1 <= nvars(g) <= 3 and size(g) - nvars(g) >= 2: cands.add(g)
        base = sum(size(t) for t in trees) + sum(size(tm) + 1 for tm, _ in lib.values())
        best = None
        for g in cands:
            nv = nvars(g); name = f'F{len(lib)}'
            new = [rewrite(t, name, g, nv) for t in trees]
            total = sum(size(t) for t in new) + sum(size(tm) + 1 for tm, _ in lib.values()) + size(g) + 1
            if best is None or total < best[0]: best = (total, g, nv, name, new)
        if best is None or best[0] >= base: break
        total, g, nv, name, new = best
        lib[name] = (g, nv); trees = new
        log.append(dict(name=name, template=show(g), vars=nv, saved=base - total))
    return lib, trees, log

def show(t):
    op = t[0]
    if op == '1': return '1'
    if op == 'N': return f'N{t[1]}'
    if op == 'V': return 'xyz'[t[1]] if t[1] < 3 else f'v{t[1]}'
    if op == 'F': return f"{t[1]}({', '.join(show(a) for a in t[2])})"
    return f"{op}({', '.join(show(a) for a in t[1:])})"

def world(rng, n, lo, hi):
    out = []
    while len(out) < n:
        u = rng.random()
        if u < .3: c = rng.randint(lo, hi); out.append((c, c, 0))
        else:
            r, c = rng.randint(1, hi), rng.randint(2, hi)
            if max(r, c) < lo: continue
            out.append((r, c, rng.randrange(1, c) if u > .8 else 0))
    return out

if __name__ == '__main__':
    rng = random.Random(6)
    IN, OUT = world(rng, 300, 2, 10), world(rng, 300, 11, 20)
    trees = [encode(*x) for x in IN]
    lib, new, log = invent(trees, {}, rng=rng)
    for e in log: print('invented', e)
    ok_in = all(rows(t, lib) == real_rows(*x) for t, x in zip(new, IN))
    out_base = [encode(*x) for x in OUT]; out_new = list(out_base)
    for name, (g, nv) in lib.items():
        out_new = [rewrite(t, name, g, nv) for t in out_new]
    ok_out = all(rows(t, lib) == real_rows(*x) for t, x in zip(out_new, OUT))
    uses_out = sum(sum(1 for s in subtrees(t) if s[0] == 'F') for t in out_new)
    cost_base, cost_new = sum(map(size, out_base)), sum(map(size, out_new))
    res = dict(invented=log, substrate_ok_IN=ok_in, substrate_ok_OUT=ok_out, OUT_uses=uses_out,
               OUT_cost_without=cost_base, OUT_cost_with=cost_new,
               examples={str(x): show(t) for x, t in list(zip(OUT, out_new))[:6]})
    res['PASS'] = bool(log) and ok_in and ok_out and cost_new < cost_base
    print(json.dumps(res, indent=1))
    (HERE / 'g6_results.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
