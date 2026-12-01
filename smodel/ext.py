"""Phase 8 reader moves.
G39: a polynomial block rule is read as its monomials k^d (exact expansion of the rule).
G40: each block is classified by its substrate signature on n = 1..7 (POLY d / GEOMETRIC b / OTHER); non-POLY blocks
     get the grammar extended with ITER_MUL (invented by the iterate meta-move in Phase 4) at exponent n.
The lab's evaluator, normal form and Lean writer are extended in place; polynomial forms are unchanged."""
import ast, math, pickle
from pathlib import Path

ITER = 'ITER_MUL'
PKG = Path(__file__).resolve().parent
EXT_TABLE = PKG / 'weights' / 'ext_table.pkl'


# ---------------- G39: exact expansion of a rule into monomials of k
def rule_poly(rule):
    """{degree: coefficient} or None when the rule is not a polynomial in k (e.g. k in an exponent)."""
    def mul(p, q):
        r = {}
        for i, a in p.items():
            for j, b in q.items(): r[i + j] = r.get(i + j, 0) + a * b
        return r
    def go(x):
        if isinstance(x, ast.Expression): return go(x.body)
        if isinstance(x, ast.Constant): return {0: x.value}
        if isinstance(x, ast.Name): return {1: 1}
        if isinstance(x, ast.UnaryOp): p = go(x.operand); return None if p is None else {d: -v for d, v in p.items()}
        a, b = go(x.left), go(x.right)
        if a is None or b is None: return None
        if isinstance(x.op, ast.Add): return {d: a.get(d, 0) + b.get(d, 0) for d in a.keys() | b.keys()}
        if isinstance(x.op, ast.Sub): return {d: a.get(d, 0) - b.get(d, 0) for d in a.keys() | b.keys()}
        if isinstance(x.op, ast.Mult): return mul(a, b)
        if isinstance(x.op, ast.Pow):
            if set(b) != {0} or b[0] < 0: return None
            r = {0: 1}
            for _ in range(b[0]): r = mul(r, a)
            return r
        return None
    p = go(ast.parse(rule.replace('^', '**'), mode='eval'))
    return None if p is None else {d: v for d, v in p.items() if v}

def unit_rule(d): return '1' if d == 0 else 'k' if d == 1 else f'k^{d}'


# ---------------- G40: substrate signature of a block (layer values at k = 1..7)
def signature(vals):
    v = list(vals)
    if len(set(v)) == 1: return ('POLY', 0)
    if all(x > 0 for x in v) and all(v[i + 1] % v[i] == 0 for i in range(len(v) - 1)):
        r = {v[i + 1] // v[i] for i in range(len(v) - 1)}
        if len(r) == 1 and min(r) >= 2: return ('GEOMETRIC', r.pop())
    for d in range(1, len(v) - 1):
        v = [v[i + 1] - v[i] for i in range(len(v) - 1)]
        if len(set(v)) == 1 and len(v) >= 2: return ('POLY', d)
    return ('OTHER', None)


# ---------------- extended evaluator / normal form / Lean statement
def has_iter(e): return not isinstance(e, str) and (e[0] == ITER or any(has_iter(x) for x in e[1:]))

def install(C):
    """extend the lab's core in place: ITER_MUL evaluates, prints and parses; polynomial forms are unchanged."""
    if getattr(C, '_ext_installed', False): return
    C._ext_installed = True
    ev0, from_prefix0, statement0, proof0 = C.ev, C.from_prefix, C.statement, C.PROOF
    def ev(e, n):
        if not isinstance(e, str) and e[0] == ITER:
            b, x = ev(e[1], n), ev(e[2], n)
            if x > 64: raise OverflowError
            return b ** x
        return ev0(e, n)
    C.ev = ev                                     # ev0 recurses through the module global, so it reaches this one
    def from_prefix(toks):
        if ITER not in toks: return from_prefix0(toks)
        it = iter(toks); ops = dict(C.OPS, **{ITER: 2})
        def rd():
            t = next(it)
            if t in C.LEAVES or t.isdigit(): return t
            return (t,) + tuple(rd() for _ in range(ops[t]))
        e = rd()
        if next(it, None) is not None: raise ValueError('trailing')
        return e
    C.from_prefix = from_prefix
    def statement(prem, c, e, extra=''):
        if not has_iter(e): return statement0(prem, c, e, extra)
        q = gexpand(e); pos = {k: v for k, v in q.items() if v > 0}; neg = {k: -v for k, v in q.items() if v < 0}
        lhs = f"{c} * S{prem['id']} n" + (f" + {glean(neg)}" if neg else '')
        return f"{lhs} = {glean(pos)}{extra}"
    C.statement = statement
    C._proof_poly = proof0
    C._proof_iter = ("  induction n with\n  | zero => first | decide | simp [S{i}]\n  | succ k ih =>\n"
                     "    simp only [S{i}, Nat.pow_succ, Nat.add_sub_cancel]\n    grind\n")
    C._proof_alt = ("  induction n with\n  | zero => first | decide | simp [S{i}]\n  | succ k ih =>\n"
                    "    simp only [S{i}, Nat.pow_succ, Nat.add_sub_cancel, Nat.mul_add, Nat.add_mul] at *\n"
                    "    first | grind | omega\n")

def gexpand(e):
    """{(degree of n, base b): coefficient} meaning coefficient * n^degree * b^n."""
    def mul(p, q):
        r = {}
        for (i, x), a in p.items():
            for (j, y), b in q.items():
                k = (i + j, x * y); r[k] = r.get(k, 0) + a * b
        return r
    if e == 'n': return {(1, 1): 1}
    if isinstance(e, str): return {(0, 1): int(e)}
    if e[0] == ITER:
        if e[2] == 'n' and isinstance(e[1], str) and e[1] != 'n': return {(0, int(e[1])): 1}
        if 'n' not in str(e[2]):
            base, r = gexpand(e[1]), {(0, 1): 1}
            for _ in range(int(_const(e[2]))): r = mul(r, base)
            return r
        raise ValueError('ITER_MUL only with a numeral base and exponent n')
    ps = [gexpand(x) for x in e[1:]]
    if e[0] == 'SQUARE': return mul(ps[0], ps[0])
    if e[0] == '*': return mul(ps[0], ps[1])
    r = dict(ps[0]); sg = -1 if e[0] == 'INV_ADD' else 1
    for k, v in ps[1].items(): r[k] = r.get(k, 0) + sg * v
    return {k: v for k, v in r.items() if v}

def _const(e):
    if isinstance(e, str): return int(e)
    a = [_const(x) for x in e[1:]]
    return {'+': lambda: a[0] + a[1], '*': lambda: a[0] * a[1], 'SQUARE': lambda: a[0] * a[0],
            'INV_ADD': lambda: a[0] - a[1], ITER: lambda: a[0] ** a[1]}[e[0]]()

def gvalue(q, n): return sum(v * n ** d * b ** n for (d, b), v in q.items())

def glean(q):
    t = [' * '.join([str(v)] + ['n'] * d + ([f'{b}^n'] if b != 1 else [])) for (d, b), v in sorted(q.items()) if v]
    return '(' + ' + '.join(t) + ')' if t else '0'

def gtext(q):
    parts = []
    for (d, b), v in sorted(q.items(), key=lambda kv: (kv[0][1], kv[0][0]), reverse=True):
        mono = '·'.join(([('n' if d == 1 else f'n^{d}')] if d else []) + ([f'{b}^n'] if b != 1 else []))
        coef = str(abs(v)) if (abs(v) != 1 or not mono) else ''
        sep = '·' if coef and mono and mono[0].isdigit() else ''
        parts.append(('- ' if v < 0 else '+ ') + coef + sep + mono)
    s = ' '.join(parts)
    return s[2:] if s.startswith('+ ') else '-' + s[2:] if s else '0'


# ---------------- G40: enumeration of the extended grammar (pieces that contain ITER_MUL)
def build_ext_table(C, max_size=7, limit=1_500_000):
    """value vector (n = 1..7) -> smallest expression; atoms: the lab's leaves and ITER_MUL(b, n), b = 2..9."""
    table, by_size = {}, {s: [] for s in range(1, max_size + 1)}
    def add(e, vals, s):
        if vals not in table and max(vals) < 10 ** 12: table[vals] = e; by_size[s].append((e, vals))
    for leaf in C.LEAVES: add(leaf, tuple(C.ev(leaf, n) for n in C.FIT_N), 1)
    for b in range(2, 10): add((ITER, str(b), 'n'), tuple(b ** n for n in C.FIT_N), 3)
    for s in range(2, max_size + 1):
        for e, v in by_size[s - 1]: add(('SQUARE', e), tuple(x * x for x in v), s)
        for s1 in range(1, s - 1):
            for e1, v1 in by_size[s1]:
                for e2, v2 in by_size[s - 1 - s1]:
                    add(('+', e1, e2), tuple(a + b for a, b in zip(v1, v2)), s)
                    add(('*', e1, e2), tuple(a * b for a, b in zip(v1, v2)), s)
                    if all(a >= b for a, b in zip(v1, v2)): add(('INV_ADD', e1, e2), tuple(a - b for a, b in zip(v1, v2)), s)
                if len(table) > limit: break
    return table

def ext_tables(C):
    if EXT_TABLE.exists():
        T = pickle.load(open(EXT_TABLE, 'rb'))
    else:
        T = build_ext_table(C); pickle.dump(T, open(EXT_TABLE, 'wb'))
    small = [(e, v) for v, e in T.items() if C.size(e) <= 5]
    return T, small


# ---------------- Phase 9 (G42): class families; the class implies the family of the sum
from fractions import Fraction

def _solve(rows, ys):
    """exact solution of a square linear system over the rationals, or None if singular."""
    m = len(rows); A = [[Fraction(x) for x in r] + [Fraction(y)] for r, y in zip(rows, ys)]
    for col in range(m):
        piv = next((i for i in range(col, m) if A[i][col] != 0), None)
        if piv is None: return None
        A[col], A[piv] = A[piv], A[col]
        for i in range(m):
            if i != col and A[i][col] != 0:
                f = A[i][col] / A[col][col]; A[i] = [a - f * b for a, b in zip(A[i], A[col])]
    return [A[i][m] / A[i][i] for i in range(m)]

def _fit(basis, xs, ys, check_xs, check_ys):
    """coefficients fitted exactly on the first len(basis) points, confirmed on the rest and on the check points."""
    m = len(basis)
    if m > len(xs): return None
    co = _solve([[f(x) for f in basis] for x in xs[:m]], ys[:m])
    if co is None: return None
    val = lambda x: sum(c * f(x) for c, f in zip(co, basis))
    if any(val(x) != y for x, y in zip(xs, ys)) or any(val(x) != y for x, y in zip(check_xs, check_ys)): return None
    return co

# budgets: default (Phases 9) and the dC switch (Phase 10): (max POLY degree, bases, max unknowns, fit / check ranges)
BUDGETS = {'default': dict(maxd=5, bases=range(2, 10), maxu=6, lfit=range(1, 8), lcheck=range(8, 15), sfit=range(0, 8), scheck=range(8, 15)),
           'big': dict(maxd=9, bases=range(2, 21), maxu=11, lfit=range(1, 15), lcheck=range(15, 25), sfit=range(0, 15), scheck=range(15, 25))}

def families(maxd=5, bases=range(2, 10), maxu=6):
    """(label, d1, b, d2) by number of unknowns; d1 None = no polynomial part, b None = no exponential part."""
    out = [(f'POLY {d}', d, None, None) for d in range(0, maxd + 1)]
    for b in bases:
        for d2 in range(0, 3):
            for d1 in [None, 0, 1, 2, 3]:
                if (0 if d1 is None else d1 + 1) + d2 + 1 > maxu: continue
                lab = (f'GEOMETRIC {b}' if d2 == 0 else f'{b}^k·POLY {d2}') if d1 is None else f'POLY {d1} + {b}^k·POLY {d2}'
                out.append((lab, d1, b, d2))
    return sorted(out, key=lambda f: ((0 if f[1] is None else f[1] + 1) + (0 if f[2] is None else f[3] + 1), f[2] or 0))

def _basis(d1, b, d2):
    B = [(lambda i: lambda x: x ** i)(i) for i in range(0, (d1 + 1) if d1 is not None else 0)]
    if b: B += [(lambda j: lambda x: x ** j * b ** x)(j) for j in range(0, d2 + 1)]
    return B

def classify(layer, budget='default'):
    """layer(k) for k = 1..14 -> (label, d1, b, d2) of the smallest family that fits k = 1..7 and predicts 8..14."""
    B = BUDGETS[budget]
    xs, ys = list(B['lfit']), [layer(k) for k in B['lfit']]
    cx, cy = list(B['lcheck']), [layer(k) for k in B['lcheck']]
    for d in range(0, B['maxd'] + 1):                        # read a polynomial layer's degree directly (same answer:
        if d + 1 > len(xs): break                            # no exponential family fits a polynomial on every point)
        if _fit(_basis(d, None, None), xs, ys, cx, cy) is not None: return (f'POLY {d}', d, None, None)
    for lab, d1, b, d2 in families(B['maxd'], B['bases'], B['maxu']):
        if _fit(_basis(d1, b, d2), xs, ys, cx, cy) is not None: return (lab, d1, b, d2)
    return ('OTHER', None, None, None)

def _mono(d, b):
    t = None
    for _ in range(d): t = 'n' if t is None else ('*', t, 'n')
    if b: t = (ITER, str(b), 'n') if t is None else ('*', t, (ITER, str(b), 'n'))
    return t

def class_fit(cls, S, num, budget='default'):
    """the sum family implied by the class, fitted on n = 0..7 (S(0) = 0), checked on n = 8..14 -> (c, e) or None."""
    lab, d1, b, d2 = cls
    if lab == 'OTHER': return None
    sd1 = (d1 + 1) if d1 is not None else 0                      # sum of POLY d1 -> polynomial of degree d1 + 1
    keys = [(i, None) for i in range(0, sd1 + 1)] if d1 is not None else [(0, None)]
    if b: keys += [(j, b) for j in range(0, d2 + 1)]             # sum of b^k POLY d2 -> b^n POLY d2 + constant
    basis = [(lambda i, bb: (lambda x: x ** i * (bb ** x if bb else 1)))(i, bb) for i, bb in keys]
    B = BUDGETS[budget]
    co = _fit(basis, list(B['sfit']), [S(n) for n in B['sfit']], list(B['scheck']), [S(n) for n in B['scheck']])
    if co is None: return None
    c = 1
    for x in co: c = c * x.denominator // math.gcd(c, x.denominator)
    pos = neg = None
    for (i, bb), x in zip(keys, co):
        v = int(x * c)
        if v == 0: continue
        m = _mono(i, bb)
        t = num(abs(v)) if m is None else (m if abs(v) == 1 else ('*', num(abs(v)), m))
        if v > 0: pos = t if pos is None else ('+', pos, t)
        else: neg = t if neg is None else ('+', neg, t)
    if pos is None: return None
    return c, (pos if neg is None else ('INV_ADD', pos, neg))
