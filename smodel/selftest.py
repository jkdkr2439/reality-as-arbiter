"""G38/G39/G40 acceptance. demo: expected statuses on the demo premises, every VERIFIED re-audited against counts
n = 0..30. heldout / unseen: the package (library OFF, so no held-out knowledge) on the lab's premises written as rules.
geometric: 40 premises outside polynomial growth (fixed seed 8)."""
import json, os, random, sys
from pathlib import Path
from smodel.engine import solve, C, PKG, X

EXPECT = ['VERIFIED', 'VERIFIED', 'VERIFIED', 'VERIFIED', 'VERIFIED', 'VERIFIED', 'VERIFIED', 'LIKELY']

def audit(spec, e):
    from smodel.engine import make_premise
    p = make_premise(spec, 0); q = X.gexpand(C.from_prefix(C.prefix(parse(e['formula']))))
    return all(X.gvalue(q, n) == e['c'] * C.S(p, n) for n in range(0, 31))

def geometric_set():
    """20 single blocks a*b^(k-1) and 20 geometric + polynomial premises; fixed seed, generated before any run."""
    rng, seen, out = random.Random(8), set(), []
    while len(out) < 20:
        a, b = rng.randint(1, 5), rng.randint(2, 6)
        r = f'{a}*{b}^(k-1)' if a > 1 else f'{b}^(k-1)'
        if r not in seen: seen.add(r); out.append(dict(name=f'geometric {r}', blocks=[r]))
    while len(out) < 40:
        a, b = rng.randint(1, 5), rng.randint(2, 6)
        f = rng.choice(C.SEEN); ps = C.FAMILIES[f][0](rng)
        rs = [f'{a}*{b}^(k-1)' if a > 1 else f'{b}^(k-1)', C.FAMILIES[f][1](*ps).replace('K', 'k')]
        if tuple(rs) not in seen: seen.add(tuple(rs)); out.append(dict(name=f'geometric+{f} ' + ' + '.join(rs), blocks=rs))
    return out

CONTROLS = [dict(name=f'control {r}', blocks=[r], control=True) for r in ('k^k', '(k+1)^k', 'k^k+k', '2^(k*k)')]

def hard_set():
    """G43, fixed seed 9: degree 4-5 blocks, a*k^d*b^(k-1), geometric + polynomial in one rule, two-block mixes."""
    rng, seen = random.Random(9), set()
    def deg45():
        fs = [f'(k+{rng.randint(0, 3)})' for _ in range(rng.choice([4, 5]))]
        return '*'.join(sorted(fs)).replace('(k+0)', 'k')
    def kgeo():
        a, d, b = rng.randint(1, 3), rng.randint(1, 2), rng.randint(2, 4)
        return (f'{a}*' if a > 1 else '') + ('k' if d == 1 else f'k^{d}') + f'*{b}^(k-1)'
    def mixed():
        a, b = rng.randint(1, 4), rng.randint(2, 5)
        f = rng.choice(C.SEEN); return f'{a}*{b}^(k-1)+' + C.FAMILIES[f][1](*C.FAMILIES[f][0](rng)).replace('K', 'k')
    def seen_block():
        f = rng.choice(C.SEEN); return C.FAMILIES[f][1](*C.FAMILIES[f][0](rng)).replace('K', 'k')
    out = []
    for kind, mk, n in (('degree 4-5', lambda: [deg45()], 10), ('k^d geometric', lambda: [kgeo()], 10),
                        ('geometric+poly in one rule', lambda: [mixed()], 10),
                        ('two blocks', lambda: [rng.choice([deg45, kgeo, mixed])(), seen_block()], 10)):
        got = 0
        while got < n:
            rs = mk()
            if tuple(rs) in seen: continue
            seen.add(tuple(rs)); out.append(dict(name=f'{kind}: ' + ' + '.join(rs), blocks=rs)); got += 1
    return out

def parse(s):
    s = s.strip()
    if '(' not in s: return s
    i = s.index('('); op, body = s[:i], s[i + 1:-1]; parts, depth, cur = [], 0, ''
    for ch in body:
        if ch == ',' and depth == 0: parts.append(cur); cur = ''; continue
        depth += ch == '('; depth -= ch == ')'; cur += ch
    parts.append(cur); return (op,) + tuple(parse(p) for p in parts)

if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else 'demo'
    res = {}
    if mode == 'demo':
        specs = json.loads((PKG / 'examples' / 'demo.json').read_text())
        got = [solve(s, pid=i) for i, s in enumerate(specs)]
        res['statuses'] = [g['status'] for g in got]
        res['expected_ok'] = all(x is None or x == g for x, g in zip(EXPECT, res['statuses']))
        res['false_verified'] = [g['name'] for s, g in zip(specs, got) if g['status'] == 'VERIFIED' and not audit(s, g)]
        res['PASS'] = res['expected_ok'] and not res['false_verified']
        out = PKG / 'runs' / 'selftest_demo.json'
    else:
        os.environ['SMODEL_NO_LIBRARY'] = '1'
        sys.path.insert(0, str(PKG.parent / 'architecture'))
        from p5_data import load_premises
        if mode == 'geometric':
            specs = geometric_set()
        elif mode == 'hard':
            specs = hard_set() + CONTROLS
        else:
            specs = [dict(name=f"{mode} {p['id']}", blocks=[C.FAMILIES[f][1](*ps).replace('K', 'k') for f, ps in p['terms']], _id=p['id'])
                     for p in load_premises()[mode]]
        rows = []
        for i, spec in enumerate(specs):
            g = solve({k: v for k, v in spec.items() if k != '_id'}, pid=spec.get('_id', 9000 + i)); rows.append((spec, g))
            print(i, g['status'], g.get('block_paths'), g.get('signatures'), flush=True)
        res['verified'] = sum(g['status'] == 'VERIFIED' for _, g in rows); res['total'] = len(rows)
        res['likely'] = sum(g['status'] == 'LIKELY' for _, g in rows)
        res['false_verified'] = [g['name'] for s, g in rows if g['status'] == 'VERIFIED' and not audit(s, g)]
        res['block_paths'] = {k: sum(k in (g.get('block_paths') or []) for _, g in rows)
                              for k in ('library', 'model', 'fit(class)', 'enumeration', 'monomials', 'extended(ITER_MUL)', 'none')}
        res['block_paths']['structure'] = sum(any(p.startswith('structure') for p in (g.get('block_paths') or [])) for _, g in rows)
        res['unknown'] = [dict(name=g['name'], blocks=s['blocks'], reason=g.get('reason')) for s, g in rows if g['status'] == 'UNKNOWN']
        res['not_verified'] = [dict(name=g['name'], blocks=s['blocks'], status=g['status'], note=g.get('lean_note') or g.get('reason'))
                               for s, g in rows if g['status'] != 'VERIFIED']
        ctrl = [g for s, g in rows if s.get('control')]
        rows = [(s, g) for s, g in rows if not s.get('control')]
        res['verified'] = sum(g['status'] == 'VERIFIED' for _, g in rows); res['total'] = len(rows)
        res['controls'] = [g['status'] for g in ctrl]
        res['cost'] = dict(model_samples=sum(g['cost']['model_samples'] for _, g in rows),
                           enumeration=sum(g['cost']['enumeration'] for _, g in rows),
                           fits=sum(g['cost'].get('fits', 0) for _, g in rows),
                           seconds=round(sum(g['seconds'] for _, g in rows), 1))
        res['classes'] = {}
        for _, g in rows:
            for c in g.get('signatures') or []: res['classes'][c] = res['classes'].get(c, 0) + 1
        res['iter_mul_used'] = sum('extended(ITER_MUL)' in (g.get('block_paths') or []) for _, g in rows)
        floor = dict(heldout=205, unseen=36, geometric=32, hard=36).get(mode, 0)   # fixed Phase 8/9 accept criteria
        res['PASS'] = (not res['false_verified'] and res['verified'] >= floor and (mode != 'heldout' or res['iter_mul_used'] == 0)
                       and all(c == 'UNKNOWN' for c in res['controls']))
        out = PKG / 'runs' / f'selftest_{mode}.json'
    print(json.dumps(res, indent=1)); out.write_text(json.dumps(res, indent=1))
