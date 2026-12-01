"""Phase 12: store structure, not instances.
A structure = template H (a block rule with its constants turned into slots; slots constant across all receipts stay
in H) + variable slots V + a parametric closed form P(n; V) with one Lean theorem for all slot values (IPOD: I = slots,
P = parametric form, O = the instance's closed form, D = the receipts it compresses).
  backward (G55): receipts -> templates -> exact parametric fit -> Lean theorem -> store
  forward  (G56): a block's layer counts (meaning) -> stored structures of the same degree -> slots -> closed form
  python -m smodel.structure g55 | g56 | g57"""
import ast, hashlib, json, math, os, random, re, subprocess, sys, time
from fractions import Fraction
from itertools import combinations_with_replacement
from pathlib import Path
from smodel.engine import C, X, D, PKG, ARCH, block_spec, canon, mismatch

STORE = PKG / 'weights' / 'structures.json'
SDIR = PKG / 'runs' / 'structures'; SDIR.mkdir(parents=True, exist_ok=True)


# ---------------- Name -> template (H with slots)
def template(rule):
    """(template string, slot values, kind) ; kind 'product' when the rule is a product of monic linear factors."""
    r = canon(rule)
    try: tree = ast.parse(r.replace('^', '**'), mode='eval').body
    except SyntaxError: return None
    def factors(x):
        if isinstance(x, ast.BinOp) and isinstance(x.op, ast.Mult): return factors(x.left) + factors(x.right)
        return [x]
    def lin(x):                                               # k -> 0 ; k + c -> c ; else None
        if isinstance(x, ast.Name) and x.id == 'k': return 0
        if (isinstance(x, ast.BinOp) and isinstance(x.op, ast.Add) and isinstance(x.left, ast.Name) and x.left.id == 'k'
                and isinstance(x.right, ast.Constant)): return x.right.value
        return None
    fs = factors(tree)
    if len(fs) >= 2 and all(lin(f) is not None for f in fs):
        sl = sorted(lin(f) for f in fs)
        return '*'.join(['(k+#)'] * len(sl)), tuple(sl), 'product'
    u = ast.unparse(tree).replace(' ', '').replace('**', '^')        # canonical parentheses
    sl = tuple(int(x) for x in re.findall(r'\d+', u))
    return re.sub(r'\d+', '#', u), sl, 'generic'

def fill(tmpl, names):
    it = iter(names); return re.sub('#', lambda m: str(next(it)), tmpl)


# ---------------- exact helpers
def _interp(xs, ys):
    """coefficients c[0..m-1] of the polynomial through the points (exact)."""
    return X._solve([[Fraction(x) ** i for i in range(len(xs))] for x in xs], ys)

def class_keys(cls):
    """basis keys (power of n, base or 0) of the sum implied by a layer class (as the class fit uses them)."""
    lab, d1, b, d2 = cls
    keys = [(i, 0) for i in range(0, (d1 + 2) if d1 is not None else 1)]
    if b: keys += [(j, b) for j in range(0, d2 + 1)]
    return keys

def kval(key, n): return n ** key[0] * (key[1] ** n if key[1] else 1)

def read_class(layer, lp=None):
    """the layer's class: a polynomial layer is read directly by its degree (any degree <= 9), else the class families."""
    lp = lp if lp is not None else layer_poly(layer)
    if lp is not None: d = len(lp) - 1; return (f'POLY {d}', d, None, None)
    return X.classify(layer)

def instance_coeffs(rule):
    """(class label, keys, exact coefficients of S(n) on the keys) or None (no class, or the fit fails on n <= 30)."""
    b = block_spec(canon(rule)); cls = read_class(lambda k: C.layer(b, k))
    if cls[0] == 'OTHER': return None
    keys = class_keys(cls); m = len(keys)
    co = X._solve([[Fraction(kval(k, n)) for k in keys] for n in range(0, m)], [C.S(b, n) for n in range(0, m)])
    if co is None or any(sum(c * kval(k, n) for c, k in zip(co, keys)) != C.S(b, n) for n in range(0, 31)): return None
    return cls[0], keys, co

def monos(nv, t):
    out = []
    for deg in range(t + 1):
        for comb in combinations_with_replacement(range(nv), deg):
            a = [0] * nv
            for i in comb: a[i] += 1
            out.append(tuple(a))
    return out

def mval(alpha, v):
    r = 1
    for a, x in zip(alpha, v): r *= x ** a
    return r


# ---------------- backward: compress a group's receipts into one parametric form
def fit_structure(tmpl, kind, cls, keys, insts, tmax=6):
    """insts: list of (slots, coefficients on keys). -> (structure dict, 'ok') or (None, reason)."""
    import numpy as np
    ns = len(insts[0][0])
    if any(len(s) != ns or len(c) != len(keys) for s, c in insts): return None, 'mixed slot counts'
    var = [i for i in range(ns) if len({s[i] for s, _ in insts}) > 1]
    H = {i: insts[0][0][i] for i in range(ns) if i not in var}
    V = [tuple(s[i] for i in var) for s, _ in insts]
    poly = {}
    for j in range(len(keys)):
        ys = [c[j] for _, c in insts]
        if all(y == 0 for y in ys): continue
        ok = False
        for t in range(0, tmax + 1):
            ms = monos(len(var), t)
            if len(insts) < len(ms) + 5: return None, f'too few receipts ({len(insts)}) for {len(ms)} unknowns at key {keys[j]}'
            A = np.array([[float(mval(a, v)) for a in ms] for v in V]); y = np.array([float(x) for x in ys])
            sc = np.abs(A).max(axis=0); sc[sc == 0] = 1
            sol = np.linalg.lstsq(A / sc, y, rcond=None)[0] / sc
            co = {a: Fraction(float(x)).limit_denominator(10 ** 6) for a, x in zip(ms, sol)}
            co = {a: x for a, x in co.items() if x != 0}
            if all(sum(x * mval(a, v) for a, x in co.items()) == yv for v, yv in zip(V, ys)):
                poly[j] = co; ok = True; break
        if not ok: return None, f'no polynomial in the slots fits key {keys[j]}'
    L = 1
    for co in poly.values():
        for x in co.values(): L = L * x.denominator // math.gcd(L, x.denominator)
    st = dict(template=tmpl, kind=kind, cls=cls, keys=[list(k) for k in keys], nslots=ns, H={str(k): v for k, v in H.items()},
              var=var, L=L, poly=[[j, list(a), x.numerator, x.denominator] for j, co in poly.items() for a, x in co.items()],
              instances=len(insts))
    return st, 'ok'

def coeffs_of(st, slots):
    v = [slots[i] for i in st['var']]; co = [Fraction(0)] * len(st['keys'])
    for j, a, p, q in st['poly']: co[j] += Fraction(p, q) * mval(a, v)
    return co

def value(st, co, n): return sum(c * kval(k, n) for c, k in zip(co, st['keys']))

def lossless(st, rules_slots):
    for rule, slots in rules_slots:
        co = coeffs_of(st, slots); b = block_spec(rule)
        if any(value(st, co, n) != C.S(b, n) for n in range(0, 31)): return False
    return True


# ---------------- one Lean theorem for all slot values
SHAPES = {'default': "  induction n with\n  | zero => simp [S]; try grind\n  | succ k ih =>\n    simp only [S]\n    push_cast\n    grind\n",
          'alt': "  induction n with\n  | zero => simp [S]; try grind\n  | succ k ih =>\n    simp only [S, Nat.add_sub_cancel, Int.pow_succ]\n    push_cast\n    grind\n"}

def lean_structure(st, tag, negative=False, shape='default'):
    names = [f'v{i}' for i in st['var']]
    slot = [str(st['H'][str(i)]) if str(i) in st['H'] else f'v{i}' for i in range(st['nslots'])]
    lay = fill(st['template'], [s if s.startswith('v') else f'({s})' for s in slot])
    lay = re.sub(r'\^\(k-\((\d+)\)\)', r'^(n + 1 - \1)', lay)            # exponents stay natural numbers
    lay = re.sub(r'\^\(k-(\w+)\)', r'^(n + 1 - \1)', lay)
    lay = re.sub(r'\bk\b', '((n : Int) + 1)', lay)
    args = ' '.join(names); binder = f'({args} : Int) ' if names else ''
    terms = {}
    for j, a, p, q in st['poly']:
        key = (j, tuple(a)); terms[key] = terms.get(key, Fraction(0)) + Fraction(p, q) * st['L']
    pw = lambda b, e: b if e == 1 else f'{b}^{e}'
    def mono(j):
        i, bb = st['keys'][j]
        return ''.join([f' * {pw("(n : Int)", i)}' if i else '', f' * ({bb} : Int)^n' if bb else ''])
    P = ' + '.join(f"({int(x)})" + mono(j) + ''.join(f" * {pw(names[i], e)}" for i, e in enumerate(a) if e)
                   for (j, a), x in sorted(terms.items()) if x) or '0'
    if negative: P += ' + 1'
    src = (f"def S {binder}: Nat → Int\n  | 0 => 0\n  | n + 1 => S {args} n + ({lay})\n\n"
           "set_option maxHeartbeats 4000000 in\n"
           f"theorem T {binder}(n : Nat) : {st['L']} * S {args} n = {P} := by\n" + SHAPES[shape] + "#print axioms T\n")
    f = SDIR / f'{tag}_{shape}{"_neg" if negative else ""}.lean'; f.write_text(src, encoding='utf-8')
    try:
        p = subprocess.run([str(C.LEAN), str(f)], capture_output=True, text=True, encoding='utf-8', timeout=900)
        log = p.stdout + p.stderr
    except subprocess.TimeoutExpired:
        return False, None
    m = re.search(r"'T' depends on axioms: \[([^\]]*)\]", log)
    ok = (m is not None and 'sorryAx' not in m.group(1)) or "'T' does not depend on any axioms" in log
    return ok, hashlib.sha256(src.encode()).hexdigest()

def verify_structure(st, tag):
    for shape in SHAPES:
        ok, h = lean_structure(st, tag, shape=shape)
        if ok:
            neg, _ = lean_structure(st, tag, negative=True, shape=shape)
            if not neg: st['proof_shape'] = shape; return True, h
            return False, None
    return False, None


# ---------------- forward: matching by meaning, then fill the slots
_sym = {}
def _sp():
    if 'sp' not in _sym:
        import sympy as sp; _sym['sp'] = sp
    return _sym['sp']

def layer_poly(layer):
    """exact coefficients of the layer as a polynomial in k (degree <= 9) confirmed on k = 1..14, or None."""
    for d in range(0, 10):
        co = _interp(list(range(1, d + 2)), [layer(k) for k in range(1, d + 2)])
        if co is not None and all(sum(c * k ** i for i, c in enumerate(co)) == layer(k) for k in range(1, 15)):
            while len(co) > 1 and co[-1] == 0: co = co[:-1]
            return co
    return None

def poly_template(d): return '+'.join(['#'] + ['#*k' if i == 1 else f'#*k^{i}' for i in range(1, d + 1)])

# ---------------- Phase 14: meaning in every frame
def parse_label(label):
    """'POLY 2 + 3^k·POLY 0' -> (2, 3, 0); 'POLY 4' -> (4, None, None); '3^k·POLY 1' -> (None, 3, 1)."""
    m1 = re.match(r'POLY (\d+)', label); m2 = re.search(r'(\d+)\^k·POLY (\d+)', label)
    g = re.fullmatch(r'GEOMETRIC (\d+)', label)
    if g: return (None, int(g.group(1)), 0)
    return (int(m1.group(1)) if m1 else None, int(m2.group(1)) if m2 else None, int(m2.group(2)) if m2 else None)

def layer_basis(label):
    d1, b, d2 = parse_label(label)
    return ([(i, 0) for i in range(d1 + 1)] if d1 is not None else []) + ([(j, b) for j in range(d2 + 1)] if b else [])

def basis_template(label):
    def t(i, b):
        p = '' if i == 0 else ('*k' if i == 1 else f'*k^{i}')
        return '#' + p + (f'*{b}^(k-1)' if b else '')
    return '+'.join(t(i, b) for i, b in layer_basis(label))

def layer_coeffs(layer, label):
    """integer coefficients of the layer on its frame's basis k^i, k^j*b^(k-1), confirmed on k = 1..14, or None."""
    bs = layer_basis(label); m = len(bs)
    if not m: return None
    f = lambda key, k: k ** key[0] * (key[1] ** (k - 1) if key[1] else 1)
    co = X._solve([[Fraction(f(key, k)) for key in bs] for k in range(1, m + 1)], [layer(k) for k in range(1, m + 1)])
    if co is None or any(c.denominator != 1 for c in co): return None
    if any(sum(c * f(key, k) for c, key in zip(co, bs)) != layer(k) for k in range(1, 15)): return None
    return tuple(int(c) for c in co)


def _with_H(st, vals):
    full = [None] * st['nslots']
    for i, v in st['H'].items(): full[int(i)] = v
    for i, v in zip(st['var'], vals): full[i] = int(v)
    return tuple(full)

def solve_slots(st, lp, layer):
    sp = _sp(); k = sp.Symbol('k')
    if st['kind'] == 'product':
        if lp is None: return None
        lc, fl = sp.factor_list(sum(sp.Rational(c.numerator, c.denominator) * k ** i for i, c in enumerate(lp)), k)
        if lc != 1: return None
        roots = []
        for f, m in fl:
            fp = sp.Poly(f, k)
            if fp.degree() != 1 or fp.LC() != 1: return None
            roots += [int(fp.all_coeffs()[1])] * m
        sl = tuple(sorted(roots))
        if len(sl) != st['nslots'] or any(sl[int(i)] != v for i, v in st['H'].items()): return None
        return sl
    if st['kind'] in ('poly', 'basis'):                       # meaning: the layer's coefficients in its frame
        sl = layer_coeffs(layer, st['cls'])
        if sl is None or len(sl) != st['nslots']: return None
        return sl if all(sl[int(i)] == v for i, v in st['H'].items()) else None
    s = sp.symbols(f's0:{st["nslots"]}')
    expr = sp.sympify(fill(st['template'], [f's{i}' for i in range(st['nslots'])]).replace('^', '**'),
                      locals={'k': k, **{f's{i}': s[i] for i in range(st['nslots'])}})
    expr = expr.subs({s[int(i)]: v for i, v in st['H'].items()})
    unk = [s[i] for i in st['var']]
    if lp is not None:
        try: pc = sp.Poly(sp.expand(expr), k).all_coeffs()[::-1]
        except Exception: return None
        if len(pc) != len(lp): return None
        eqs = [sp.Eq(a, sp.Rational(c.numerator, c.denominator)) for a, c in zip(pc, lp)]
    else:
        eqs = [sp.Eq(expr.subs(k, kk), layer(kk)) for kk in range(1, len(unk) + 3)]
    try: sols = sp.solve(eqs, unk, dict=True)
    except Exception: return None
    for so in sols:
        vals = [so.get(u) for u in unk]
        if all(v is not None and v.is_integer for v in vals):
            full = _with_H(st, vals)
            e2 = expr.subs({s[i]: full[i] for i in st['var']})
            if all(int(e2.subs(k, kk)) == layer(kk) for kk in range(1, 15)): return full
    return None

def to_expr(keys, co):
    c = 1
    for x in co: c = c * x.denominator // math.gcd(c, x.denominator)
    pos = neg = None
    for (i, bb), x in zip(keys, co):
        v = int(x * c)
        if v == 0: continue
        m = X._mono(i, bb or None); t = D.num(abs(v)) if m is None else (m if abs(v) == 1 else ('*', D.num(abs(v)), m))
        if v > 0: pos = t if pos is None else ('+', pos, t)
        else: neg = t if neg is None else ('+', neg, t)
    if pos is None: return None
    return c, (pos if neg is None else ('INV_ADD', pos, neg))

_store = {}
def load_store(path=None):
    path = path or os.environ.get('SMODEL_STRUCT_PATH') or STORE
    ex = os.environ.get('SMODEL_STRUCT_EXCLUDE', '')
    key = str(path) + '|' + ex
    if key not in _store:
        st = json.loads(Path(path).read_text()) if Path(path).exists() else []
        _store[key] = [x for x in st if x['template'] != ex]
    return _store[key]

def match(layer, store):
    """(c, e, template) from the stored structures, or None. Reads only the layer counts."""
    if not store: return None
    lp = layer_poly(layer); label = read_class(layer, lp)[0]
    for st in store:
        if st.get('cls') != label or st.get('kind') == 'family': continue
        sl = solve_slots(st, lp, layer)
        if sl is None: continue
        got = to_expr([tuple(k) for k in st['keys']], coeffs_of(st, sl))
        if got: return got[0], got[1], st['template']
    return match_family(layer, store) or match_compose(layer, store)


# ---------------- Phase 15: edges between frames (the base becomes a slot)
FAM_D1 = (None, 0, 1, 2, 3)

def fam_label(d1, b, d2=0):
    if d1 is None: return f'GEOMETRIC {b}' if d2 == 0 else f'{b}^k·POLY {d2}'
    return f'POLY {d1} + {b}^k·POLY {d2}'

def read_frame(layer):
    """(d1, b) from the counts: the smallest m whose m-th difference of the layer is geometric with integer ratio >= 2."""
    vals = [layer(k) for k in range(1, 21)]
    D = vals
    for m in range(0, 5):
        if m: D = [y - x for x, y in zip(D, D[1:])]
        if len(D) > 6 and all(x != 0 for x in D) and D[1] % D[0] == 0:
            b = D[1] // D[0]
            if b >= 2 and all(D[i + 1] == b * D[i] for i in range(len(D) - 1)):
                return (None if m == 0 else m - 1, b)
    return None

def fam_keys(d1, d2=0): return [[i, 0] for i in range((d1 + 2) if d1 is not None else 1)] + [[j, -1] for j in range(d2 + 1)]

def fam_concrete(st, slots):
    b = slots[-1]; m = st.get('d2', 0) + 1; co = [c / (b - 1) ** m for c in coeffs_of(st, slots)]
    return [(k[0], b if k[1] == -1 else 0) for k in st['keys']], co

def fam_group(rules, both=False):
    groups = {}
    for r in rules:
        info = instance_coeffs(r)
        if info is None: continue
        label, keys, co = info; d1, b, d2 = parse_label(label)
        if not b or not ((d2 == 0 and d1 in FAM_D1) or (d1 is None and d2 in (1, 2))): continue
        lc = layer_coeffs(lambda k, bs=block_spec(r): C.layer(bs, k), label)
        if lc is None: continue
        groups.setdefault((d1, d2), []).append((r, lc + (b,), [c * (b - 1) ** (d2 + 1) for c in co]))
    return groups if both else {k[0]: v for k, v in groups.items() if k[1] == 0}

def fam_lossless(st, rows):
    for rule, slots in rows:
        keys, co = fam_concrete(st, slots); bs = block_spec(rule)
        if any(sum(c * kval(k, n) for c, k in zip(co, keys)) != C.S(bs, n) for n in range(0, 31)): return False
    return True

def lean_family(st, tag, negative=False, shape='default'):
    ns = st['nslots']; nm = lambda i: str(st['H'][str(i)]) if str(i) in st['H'] else f'v{i}'
    names = [f'v{i}' for i in st['var']]; B = nm(ns - 1); K = '((n : Int) + 1)'
    d2 = st.get('d2', 0); npoly = ns - 1 - (d2 + 1)
    parts = [f'({nm(i)}) * {K}^{i}' if i else f'({nm(i)})' for i in range(npoly)]
    parts += [f'({nm(npoly + j)})' + (f' * {K}^{j}' if j else '') + f' * {B}^(n + 1 - 1)' for j in range(d2 + 1)]
    lay = ' + '.join(parts)
    args = ' '.join(names); binder = f'({args} : Int) ' if names else ''
    terms = {}
    for j, a, p, q in st['poly']:
        key = (j, tuple(a)); terms[key] = terms.get(key, Fraction(0)) + Fraction(p, q) * st['L']
    pw = lambda b, e: b if e == 1 else f'{b}^{e}'
    def mono(j):
        i, bb = st['keys'][j]
        return ''.join([f' * {pw("(n : Int)", i)}' if i else '', f' * {B}^n' if bb == -1 else ''])
    P = ' + '.join(f"({int(x)})" + mono(j) + ''.join(f" * {pw(names[i], e)}" for i, e in enumerate(a) if e)
                   for (j, a), x in sorted(terms.items()) if x) or '0'
    if negative: P += ' + 1'
    src = (f"def S {binder}: Nat → Int\n  | 0 => 0\n  | n + 1 => S {args} n + ({lay})\n\n"
           "set_option maxHeartbeats 4000000 in\n"
           f"theorem T {binder}(n : Nat) : {st['L']} * ({B} - 1)^{d2 + 1} * S {args} n = {P} := by\n" + SHAPES[shape] + "#print axioms T\n")
    f = SDIR / f'{tag}_{shape}{"_neg" if negative else ""}.lean'; f.write_text(src, encoding='utf-8')
    try:
        p = subprocess.run([str(C.LEAN), str(f)], capture_output=True, text=True, encoding='utf-8', timeout=900)
        log = p.stdout + p.stderr
    except subprocess.TimeoutExpired:
        return False, None
    m = re.search(r"'T' depends on axioms: \[([^\]]*)\]", log)
    ok = (m is not None and 'sorryAx' not in m.group(1)) or "'T' does not depend on any axioms" in log
    return ok, hashlib.sha256(src.encode()).hexdigest()

def build_family(rules, tag):
    out, report = [], {}
    for (d1, d2), rows in sorted(fam_group(rules, both=True).items(), key=lambda kv: (kv[0][1], -1 if kv[0][0] is None else kv[0][0])):
        name = f'family d1={d1}' + (f' d2={d2}' if d2 else ''); bases = sorted({s[-1] for _, s, _ in rows})
        st, why = fit_structure(f'edge {fam_label(d1, "B", d2)}', 'family', f'FAMILY {d1} {d2}', fam_keys(d1, d2), [(s, co) for _, s, co in rows])
        row = dict(n=len(rows), bases=bases)
        if st is None: row['result'] = why; report[name] = row; print(name, row, flush=True); continue
        st['d1'] = d1; st['d2'] = d2
        import numpy as np
        Vv = [tuple(sl[i] for i in st['var']) for _, sl, _ in rows]; tdeg = max(sum(a) for _, a, _, _ in st['poly'])
        ms = monos(len(st['var']), tdeg)
        if np.linalg.matrix_rank(np.array([[float(mval(a, v)) for a in ms] for v in Vv])) < len(ms):
            mismatch('structure_not_identifiable', structure=st['template'], receipts=len(rows),
                     evidence='the slot values in the receipts satisfy a polynomial relation; the fit is not unique')
            row['result'] = 'slots not independent in the receipts'; report[name] = row; print(name, row, flush=True); continue
        if not fam_lossless(st, [(r, s) for r, s, _ in rows]): row['result'] = 'not lossless'; report[name] = row; continue
        ok = False
        for shape in SHAPES:
            ok, h = lean_family(st, f'{tag}_fam{d1}_{d2}', shape=shape)
            if ok:
                neg, _ = lean_family(st, f'{tag}_fam{d1}_{d2}', negative=True, shape=shape)
                ok = not neg; st['proof_shape'] = shape; break
        if not ok: row['result'] = 'Lean rejected the edge theorem'; report[name] = row; print(name, row, flush=True); continue
        st['lean_sha256'] = h; out.append(st)
        row.update(result='stored', L=st['L'], terms=len(st['poly']), V=len(st['var']), H=st['H'], shape=st['proof_shape'])
        report[name] = row; print(name, row, flush=True)
    return out, report

def match_family(layer, store):
    fams = [st for st in store if st.get('kind') == 'family']
    if not fams: return None
    fr = read_frame(layer)
    if fr is None: return None
    d1, b = fr; lc = layer_coeffs(layer, fam_label(d1, b))
    if lc is None: return None
    slots = lc + (b,)
    for st in fams:
        if st['d1'] != d1 or st.get('d2', 0) != 0 or len(slots) != st['nslots'] or any(slots[int(i)] != v for i, v in st['H'].items()): continue
        keys, co = fam_concrete(st, slots)
        got = to_expr(keys, co)
        if got: return got[0], got[1], st['template']
    return None

# ---------------- Phase 16: frame by recurrence, composition by linearity
def berlekamp_massey(s):
    s = [Fraction(x) for x in s]; Cc = [Fraction(1)]; Bb = [Fraction(1)]; L = 0; m = 1; bb = Fraction(1)
    for n in range(len(s)):
        d = s[n] + sum(Cc[i] * s[n - i] for i in range(1, L + 1))
        if d == 0: m += 1; continue
        T = Cc[:]; coef = d / bb
        Cc = Cc + [Fraction(0)] * max(0, len(Bb) + m - len(Cc))
        for i in range(len(Bb)): Cc[i + m] -= coef * Bb[i]
        if 2 * L <= n: L, Bb, bb, m = n + 1 - L, T, d, 1
        else: m += 1
    return Cc[:L + 1], L

def read_recurrence(layer, N=40, maxL=16):
    """{root: multiplicity} of the layer's minimal constant-coefficient recurrence (all roots integers >= 1), or
    'outside' (no recurrence of order <= maxL on k = 1..N), or None (a recurrence with other roots)."""
    s = [layer(k) for k in range(1, N + 1)]
    Cc, L = berlekamp_massey(s)
    if L > maxL or 2 * L >= N: return 'outside'
    if any(s[n] + sum(Cc[i] * s[n - i] for i in range(1, L + 1)) != 0 for n in range(L, N)): return 'outside'
    if L == 0: return {}
    sp = _sp(); x = sp.Symbol('x')
    poly = sum(sp.Rational(c.numerator, c.denominator) * x ** (L - i) for i, c in enumerate(Cc))
    rts = sp.roots(sp.Poly(poly, x))
    if sum(rts.values()) != L or any(not (r.is_integer and r >= 1) for r in rts): return None
    return {int(r): int(mu) for r, mu in rts.items()}

def frame_coeffs(layer, fr):
    """basis keys (j, b or 0) and exact integer coefficients of the layer on the frame's basis, or None."""
    keys = []
    for r, mu in sorted(fr.items()):
        keys += [(j, 0 if r == 1 else r) for j in range(mu)]
    f = lambda key, k: k ** key[0] * (key[1] ** (k - 1) if key[1] else 1)
    m = len(keys)
    co = X._solve([[Fraction(f(key, k)) for key in keys] for k in range(1, m + 1)], [layer(k) for k in range(1, m + 1)])
    if co is None or any(c.denominator != 1 for c in co): return None
    if any(sum(c * f(key, k) for c, key in zip(co, keys)) != layer(k) for k in range(1, 21)): return None
    return keys, [int(c) for c in co]

def match_compose(layer, store):
    fr = read_recurrence(layer)
    if not isinstance(fr, dict) or not fr: return None
    got = frame_coeffs(layer, fr)
    if got is None: return None
    keys, co = got; total = {}; used = []
    def add(ks, cs):
        for k, c in zip(ks, cs): total[tuple(k)] = total.get(tuple(k), Fraction(0)) + c
    for r in sorted(fr):
        part = [c for (j, b), c in zip(keys, co) if b == (0 if r == 1 else r)]
        while len(part) > 1 and part[-1] == 0: part = part[:-1]
        if r == 1:
            d1 = len(part) - 1
            cand = [s for s in store if s.get('kind') == 'poly' and s.get('cls') == f'POLY {d1}' and s['nslots'] == len(part)
                    and all(part[int(i)] == v for i, v in s['H'].items())]
            if not cand: return None
            add(cand[0]['keys'], coeffs_of(cand[0], tuple(part))); used.append(cand[0]['template'])
        else:
            d2 = len(part) - 1; slots = tuple(part) + (r,)
            cand = [s for s in store if s.get('kind') == 'family' and s.get('d1') is None and s.get('d2', 0) == d2
                    and s['nslots'] == len(slots) and all(slots[int(i)] == v for i, v in s['H'].items())]
            if not cand: return None
            ks, cs = fam_concrete(cand[0], slots); add(ks, cs); used.append(cand[0]['template'] + f' (b={r})')
    ks = sorted(total); got = to_expr(ks, [total[k] for k in ks])
    if got: return got[0], got[1], 'compose: ' + ' + '.join(used)
    return None

# ---------------- runs
EXTRA = SDIR / 'receipts_extra.json'
def receipts(exclude):
    lib = json.loads((PKG / 'weights' / 'library.json').read_text())
    rules = set(lib)
    for f in ('extra_g52b.jsonl', 'extra_g52.jsonl'):
        p = PKG / 'runs' / 'env' / f
        if p.exists():
            rules |= {json.loads(l)['rule'] for l in p.read_text().splitlines() if 'rule' in json.loads(l)}
    if EXTRA.exists(): rules |= set(json.loads(EXTRA.read_text()))
    rules = {canon(r) for r in rules} - exclude
    return sorted(rules)

def add_receipts(rules):
    have = set(json.loads(EXTRA.read_text())) if EXTRA.exists() else set()
    EXTRA.write_text(json.dumps(sorted(have | {canon(r) for r in rules})))

def group(rules, meaning=True, skip=()):
    groups, fails = {}, 0
    for r in rules:
        t = template(r)
        if t is None or t[0] in skip: continue
        info = instance_coeffs(r)
        if info is None: fails += 1; continue
        label, keys, co = info
        g = groups.setdefault((t[0], label), dict(kind=t[2], keys=keys, insts=[])); g['insts'].append((r, t[1], co))
        if meaning:
            b = block_spec(r); lc = layer_coeffs(lambda k: C.layer(b, k), label)
            if lc is not None:
                kind = 'basis' if parse_label(label)[1] else 'poly'
                g = groups.setdefault((basis_template(label), label), dict(kind=kind, keys=keys, insts=[]))
                g['insts'].append((r, lc, co))
    return groups, fails

def build(rules, tag, skip=(), meaning=True):
    groups, fails = group(rules, meaning, skip)
    store, report = [], {}
    order = sorted(groups.items(), key=lambda kv: (kv[1]['kind'] in ('poly', 'basis'), -len(kv[1]['insts'])))
    for (tm, label), g in order:
        insts = g['insts']; name = f'{tm} | {label}'
        st, why = fit_structure(tm, g['kind'], label, g['keys'], [(s, co) for _, s, co in insts])
        row = dict(n=len(insts), kind=g['kind'])
        if st is None: row['result'] = why; report[name] = row; continue
        if not lossless(st, [(r, s) for r, s, _ in insts]): row['result'] = 'not lossless on n = 0..30'; report[name] = row; continue
        ok, h = verify_structure(st, f"{tag}_{hashlib.md5(name.encode()).hexdigest()[:8]}")
        if not ok: row['result'] = 'Lean rejected the parametric theorem'; report[name] = row; continue
        st['lean_sha256'] = h; store.append(st)
        row.update(result='stored', L=st['L'], terms=len(st['poly']), V=len(st['var']), shape=st['proof_shape'])
        report[name] = row; print(name, row, flush=True)
    return store, report, fails

def g55():
    B = json.loads((PKG / 'runs' / 'env' / 'blocks.json').read_text())
    rules = receipts(set(map(canon, B['fresh'])))
    t = time.time(); store, report, nonpoly = build(rules, 'g55')
    covered = sum(r['n'] for r in report.values() if r.get('result') == 'stored')
    total = sum(r['n'] for r in report.values()) + nonpoly
    lib = json.loads((PKG / 'weights' / 'library.json').read_text())
    inst_bytes = sum(len(json.dumps([lib[r]['c'], lib[r]['expr']])) for r in rules if r in lib)
    env_rows = [json.loads(l) for l in (PKG / 'runs' / 'env' / 'extra_g52b.jsonl').read_text().splitlines()]
    inst_bytes += sum(len(json.dumps([x['c'], x['expr']])) for x in env_rows if 'rule' in x)
    st_bytes = len(json.dumps(store)) + sum(len(json.dumps(template(r)[1])) for r in rules if template(r))
    STORE.write_text(json.dumps(store, indent=0)); _store.clear()
    res = dict(receipts=len(rules), templates=len(report), structures=len(store), covered=covered, total=total,
               coverage=round(covered / total, 3) if total else None, geometric_or_nonpoly=nonpoly,
               instance_closed_form_bytes=inst_bytes, structure_plus_slots_bytes=st_bytes, seconds=round(time.time() - t),
               report=report)
    res['PASS'] = res['coverage'] is not None and res['coverage'] >= .9 and all(
        r.get('result') != 'stored' for tm, r in report.items() if '^' in tm)
    (PKG / 'runs' / 'g55_structures.json').write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != 'report'}, indent=1))

def audit_expr(rule, c, e):
    q = X.gexpand(e); b = block_spec(rule)
    return all(X.gvalue(q, n) == c * C.S(b, n) for n in range(0, 31))

def g56():
    B = json.loads((PKG / 'runs' / 'env' / 'blocks.json').read_text()); store = load_store()
    have = {st['template'] for st in store}
    rows = []; ts = tf = 0
    for r in B['fresh']:
        b = block_spec(r); lay = lambda k: C.layer(b, k)
        t = time.time(); got = match(lay, store); ts += time.time() - t
        ok = bool(got) and C.holdout_ok(b, got[1], got[0]); true = ok and audit_expr(r, got[0], got[1])
        t = time.time(); cls = X.classify(lay); X.class_fit(cls, lambda n: C.S(b, n), D.num); tf += time.time() - t
        tm = template(r)
        rows.append(dict(rule=r, stored_template=bool(tm and tm[0] in have), solved=ok, true=true, via=got[2] if got else None))
    st_rows = [x for x in rows if x['stored_template']]
    res = dict(fresh=len(rows), solved=sum(x['solved'] for x in rows), false=sum(x['solved'] and not x['true'] for x in rows),
               stored_template_blocks=len(st_rows), solved_on_stored=sum(x['solved'] for x in st_rows),
               seconds_per_block_matching=round(ts / len(rows), 4), seconds_per_block_class_fit=round(tf / len(rows), 4),
               current_proposer_alone=42, rows=rows)
    res['rate_on_stored'] = round(res['solved_on_stored'] / max(1, len(st_rows)), 3)
    res['PASS'] = res['solved'] >= 52 and res['rate_on_stored'] >= .9 and res['false'] == 0
    (PKG / 'runs' / 'g56_matching.json').write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != 'rows'}, indent=1))

def g57():
    hidden = '(k+#)*(k*k+#)'
    base = [st for st in load_store() if st['template'] != hidden]
    rng = random.Random(40)
    stream = [canon(f'(k+{a})*(k*k+{b})') for a in range(0, 10) for b in range(1, 10)]; rng.shuffle(stream)
    store = list(base); cluster = []; log = []; formed_at = None
    C.PROOF = C._proof_poly
    for i, r in enumerate(stream):
        b = dict(block_spec(r), id=70000 + i); lay = lambda k: C.layer(b, k)
        got = match(lay, store)
        if got and C.holdout_ok(b, got[1], got[0]):
            log.append(dict(i=i, rule=r, via='matching', true=audit_expr(r, got[0], got[1]))); continue
        mismatch('structure_unmatched', block=r, evidence='no stored structure of degree 3 gave integer slots passing the substrate')
        cls = X.classify(lay); got = X.class_fit(cls, lambda n: C.S(b, n), D.num)
        acc, _, _ = C.lean_batch([(b, got[0], got[1])], f'g57_{i}') if got else ({}, None, None)
        row = dict(i=i, rule=r, via='class fit + Lean', receipt=bool(acc.get(b['id'])))
        if row['receipt']:
            cluster.append(r)
            insts = [(rr, template(rr)[1], instance_coeffs(rr)) for rr in cluster]
            st, why = fit_structure(hidden, 'generic', insts[0][2][0], insts[0][2][1], [(s, info[2]) for _, s, info in insts]); row['compression'] = why
            if st and lossless(st, [(rr, s) for rr, s, _ in insts]):
                ok, h = verify_structure(st, f'g57_{i}'); row['lean_structure'] = ok
                if ok: st['lean_sha256'] = h; store.append(st); formed_at = i; row['formed'] = True
        log.append(row); print(i, row, flush=True)
    after = [x for x in log if formed_at is not None and x['i'] > formed_at]
    res = dict(stream=len(stream), mismatches_before_structure=None if formed_at is None else formed_at + 1,
               after=len(after), matched_after=sum(x['via'] == 'matching' for x in after),
               false=sum(x['via'] == 'matching' and not x['true'] for x in log), log=log)
    res['rate_after'] = round(res['matched_after'] / max(1, len(after)), 3)
    res['PASS'] = formed_at is not None and res['rate_after'] >= .9 and res['false'] == 0
    (PKG / 'runs' / 'g57_backward.json').write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != 'log'}, indent=1))


# ---------------- Phase 13
def fresh_set():
    return set(map(canon, json.loads((PKG / 'runs' / 'env' / 'blocks.json').read_text())['fresh']))

def rebuild(tag='p13', meaning=True, skip=(), path=STORE, fam=False):
    rules = receipts(fresh_set())
    store, report, fails = build(rules, tag, skip=skip, meaning=meaning)
    if fam:
        fs, fr = build_family(rules, tag); store += fs; report.update(fr)
    Path(path).write_text(json.dumps(store, indent=0)); _store.clear()
    return store, report, fails

def close_by_fit(rule, pid, tag, proof=None):
    """class fit + Lean on one block -> receipt (bool)."""
    b = dict(block_spec(rule), id=pid); lay = lambda k: C.layer(b, k)
    cls = read_class(lay); budget = 'big' if cls[1] is not None and cls[1] > 5 else 'default'
    got = X.class_fit(cls, lambda n: C.S(b, n), D.num, budget)
    if not got or not C.holdout_ok(b, got[1], got[0]): return False
    C.PROOF = proof or (C._proof_iter if X.has_iter(got[1]) else C._proof_poly)
    acc, _, _ = C.lean_batch([(b, got[0], got[1])], tag)
    return bool(acc.get(pid))

def g59():
    """a constant (H) becomes a variable when receipts disagree with it."""
    tm, label = '(k+#)*(k+#)*(k+#)', 'POLY 3'
    store, _, _ = rebuild('g59_base', meaning=False, path=SDIR / 'store_g59.json')
    old = [x for x in store if x['template'] == tm and x['cls'] == label][0]
    groups, _ = group(receipts(fresh_set()), meaning=False)
    cluster = [(r, s, info) for r, s, info in [(r, s, (label, groups[(tm, label)]['keys'], co)) for r, s, co in groups[(tm, label)]['insts']]]
    stream = [canon(f'(k+{a})*(k+{b})*(k+{c})') for a in range(1, 7) for b in range(a, 7) for c in range(b, 7)]
    random.Random(41).shuffle(stream)
    log, formed_at, cur = [], None, old
    for i, r in enumerate(stream):
        b = block_spec(r); lay = lambda k: C.layer(b, k)
        got = match(lay, [cur] + [x for x in store if x is not old])
        if got and C.holdout_ok(b, got[1], got[0]):
            log.append(dict(i=i, rule=r, via='matching', true=audit_expr(r, got[0], got[1]))); continue
        free = dict(cur, H={}); sl = solve_slots(dict(cur, H={}, var=list(range(cur['nslots']))), layer_poly(lay), lay)
        if sl is not None:
            mismatch('structure_H_violated', structure=tm, slots=list(sl), H=cur['H'],
                     evidence='the layer factors into the template but a constant slot differs from the stored H')
        row = dict(i=i, rule=r, via='class fit + Lean', H_violated=sl is not None, receipt=close_by_fit(r, 71000 + i, f'g59_{i}'))
        if row['receipt']:
            add_receipts([r]); info = instance_coeffs(r); cluster.append((r, template(r)[1], info))
            st, why = fit_structure(tm, 'product', label, info[1], [(s, inf[2]) for _, s, inf in cluster]); row['compression'] = why
            if st and st['var'] != cur['var'] and lossless(st, [(rr, s) for rr, s, _ in cluster]):
                ok, h = verify_structure(st, f'g59_{i}'); row['lean_structure'] = ok
                if ok: st['lean_sha256'] = h; cur = st; formed_at = i; row['formed'] = True; row['V'] = st['var']
        log.append(row); print(i, row, flush=True)
    after = [x for x in log if formed_at is not None and x['i'] > formed_at]
    res = dict(stream=len(stream), old_H=old['H'], old_receipts=old['instances'],
               mismatches_before_refined=None if formed_at is None else formed_at + 1,
               H_violations=sum(x.get('H_violated', False) for x in log),
               after=len(after), matched_after=sum(x['via'] == 'matching' for x in after),
               false=sum(x['via'] == 'matching' and not x['true'] for x in log), refined_V=cur['var'], log=log)
    res['rate_after'] = round(res['matched_after'] / max(1, len(after)), 3)
    res['PASS'] = formed_at is not None and res['rate_after'] >= .9 and res['false'] == 0
    (PKG / 'runs' / 'g59_h_to_v.json').write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != 'log'}, indent=1))

def solve_premises(specs, base_pid):
    from smodel.engine import solve
    from smodel.selftest import audit
    os.environ['SMODEL_NO_LIBRARY'] = '1'
    rows = []
    for i, spec in enumerate(specs):
        e = solve(spec, pid=base_pid + i)
        true = e['status'] != 'VERIFIED' or audit(spec, e)
        rows.append(dict(name=spec.get('name'), status=e['status'], paths=e.get('block_paths'), true=true))
        print(i, e['status'], e.get('block_paths'), flush=True)
    return rows

def g60():
    from smodel import boundary as Bd
    env = Bd.neighbours(30, 120); ok = []
    for i, c in enumerate(env):
        r = c['blocks'][0]
        if close_by_fit(r, 72000 + i, f'g60_env_{i}'): ok.append(r)
        print('env', i, r, r in ok, flush=True)
    add_receipts(ok)
    store, report, _ = rebuild('g60')
    poly_st = {x['cls']: x['instances'] for x in store if x['kind'] == 'poly'}
    _store.clear()
    stuck = [c for c in Bd.stuck_set(11) if c['kind'] == 'degree 6-8']
    rows_stuck = solve_premises([{k: v for k, v in c.items() if k != 'kind'} for c in stuck], 73000)
    # unseen family: its template and its receipts absent from the store
    rebuild('g60u', skip=('(k+#)*(k*k+#)',), path=SDIR / 'store_no_unseen.json')
    os.environ['SMODEL_STRUCT_PATH'] = str(SDIR / 'store_no_unseen.json'); _store.clear()
    sys.path.insert(0, str(ARCH)); from p5_data import load_premises
    P = load_premises()['unseen']
    specs = [dict(name=f'unseen {p["id"]}', blocks=[canon(C.FAMILIES[f][1](*ps).replace('K', 'k')) for f, ps in p['terms']]) for p in P]
    rows_un = solve_premises(specs, 74000)
    os.environ.pop('SMODEL_STRUCT_PATH'); _store.clear()
    res = dict(env=len(env), env_receipts=len(ok), meaning_structures=poly_st,
               report={k: v for k, v in report.items() if v.get('kind') == 'poly'},
               stuck_degree68=len(rows_stuck), stuck_verified=sum(x['status'] == 'VERIFIED' for x in rows_stuck),
               unseen=len(rows_un), unseen_verified=sum(x['status'] == 'VERIFIED' for x in rows_un),
               unseen_paths=sorted({p for x in rows_un for p in (x['paths'] or [])}),
               false=sum(not x['true'] for x in rows_stuck + rows_un), rows_stuck=rows_stuck, rows_unseen=rows_un)
    res['PASS'] = all(f'POLY {d}' in poly_st for d in range(1, 9)) and res['stuck_verified'] >= 9 \
        and res['unseen_verified'] >= 36 and res['false'] == 0
    (PKG / 'runs' / 'g60_meaning.json').write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if not k.startswith('rows')}, indent=1))

def g61():
    from smodel.selftest import geometric_set
    singles = [s['blocks'][0] for s in geometric_set() if len(s['blocks']) == 1]
    rng = random.Random(42); combos = [(a, b) for a in range(1, 21) for b in range(2, 8)]
    pool = [canon(f'{a}*{b}^(k-1)') for a, b in combos]
    pool = [r for r in pool if r not in set(map(canon, singles))]
    rng.shuffle(pool); env, rest = pool[:60], pool[60:]
    fresh = random.Random(43).sample(rest, 40)
    ok = []
    for i, r in enumerate(env + singles):
        if close_by_fit(r, 75000 + i, f'g61_env_{i}', proof=C._proof_iter): ok.append(r)
        print('env', i, r, r in ok, flush=True)
    add_receipts(ok)
    store, report, _ = rebuild('g61')
    geo = {x['cls']: x['instances'] for x in store if x['cls'].startswith('GEOMETRIC')}
    rows = []
    for r in fresh:
        b = block_spec(r); got = match(lambda k: C.layer(b, k), store)
        solved = bool(got) and C.holdout_ok(b, got[1], got[0])
        rows.append(dict(rule=r, solved=solved, true=solved and audit_expr(r, got[0], got[1]), via=got[2] if got else None))
    res = dict(env=len(env) + len(singles), receipts=len(ok), geometric_structures=geo,
               report={k: v for k, v in report.items() if '^' in k}, fresh=len(fresh),
               solved=sum(x['solved'] for x in rows), false=sum(x['solved'] and not x['true'] for x in rows), rows=rows)
    res['rate'] = round(res['solved'] / len(fresh), 3)
    res['PASS'] = len(geo) >= 1 and res['rate'] >= .9 and res['false'] == 0
    (PKG / 'runs' / 'g61_frames.json').write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != 'rows'}, indent=1))

def rebuild_cmd():
    store, report, fails = rebuild('final', fam=True)
    print(len(store), 'structures'); [print(k, v) for k, v in report.items()]


# ---------------- Phase 14 runs
def g63():
    """the leading coefficient of the meaning structures (H = 1) becomes a variable on non-monic arrivals."""
    store = [dict(x) for x in load_store()]
    rng = random.Random(44); stream = []
    for d in range(3, 9):
        for _ in range(8):
            a = rng.randint(2, 6); bs = sorted(rng.randint(0, 5) for _ in range(d))
            stream.append(canon(f'{a}*' + '*'.join(f'(k+{x})' for x in bs)))
    stream = list(dict.fromkeys(stream)); rng.shuffle(stream)
    groups, _ = group(receipts(fresh_set()), meaning=True)
    cl = {d: list(groups[(poly_template(d), f'POLY {d}')]['insts']) for d in range(3, 9)}
    refined_at, log = {}, []
    for i, r in enumerate(stream):
        b = block_spec(r); lay = lambda k: C.layer(b, k); lp = layer_poly(lay); d = len(lp) - 1
        got = match(lay, store)
        if got and C.holdout_ok(b, got[1], got[0]):
            log.append(dict(i=i, d=d, rule=r, via='matching', path=got[2], true=audit_expr(r, got[0], got[1]))); continue
        cur = [x for x in store if x['kind'] == 'poly' and x['cls'] == f'POLY {d}'][0]
        sl = solve_slots(dict(cur, H={}, var=list(range(cur['nslots']))), lp, lay)
        if sl is not None:
            mismatch('structure_H_violated', structure=cur['template'], slots=list(sl), H=cur['H'],
                     evidence='the layer fits the meaning structure but its leading coefficient differs from the stored H')
        row = dict(i=i, d=d, rule=r, via='class fit + Lean', H_violated=sl is not None,
                   receipt=close_by_fit(r, 76000 + i, f'g63_{i}'))
        if row['receipt']:
            add_receipts([r]); info = instance_coeffs(r); cl[d].append((r, layer_coeffs(lay, info[0]), info[2]))
            st, why = fit_structure(cur['template'], 'poly', info[0], info[1], [(s, co) for _, s, co in cl[d]]); row['compression'] = why
            if st and st['var'] != cur['var'] and lossless(st, [(rr, s) for rr, s, _ in cl[d]]):
                ok, h = verify_structure(st, f'g63_{i}'); row['lean_structure'] = ok
                if ok:
                    st['lean_sha256'] = h; store[store.index(cur)] = st; refined_at[d] = i
                    row.update(formed=True, V=st['var'], H=st['H'], receipts=len(cl[d]))
        log.append(row); print(i, row, flush=True)
    after = [x for x in log if x['d'] in refined_at and x['i'] > refined_at[x['d']]]
    res = dict(stream=len(stream), refined_at={d: refined_at.get(d) for d in range(3, 9)},
               mismatches=sum(x['via'] != 'matching' for x in log), H_violations=sum(x.get('H_violated', False) for x in log),
               after=len(after), matched_after=sum(x['via'] == 'matching' for x in after),
               false=sum(x['via'] == 'matching' and not x['true'] for x in log), log=log)
    res['rate_after'] = round(res['matched_after'] / max(1, len(after)), 3)
    res['PASS'] = len(refined_at) == 6 and res['rate_after'] >= .9 and res['false'] == 0
    (PKG / 'runs' / 'g63_leading.json').write_text(json.dumps(res, indent=1))
    Path(SDIR / 'store_g63.json').write_text(json.dumps(store, indent=0))
    print(json.dumps({k: v for k, v in res.items() if k != 'log'}, indent=1))

def mixed_rule(rng, d, b, form):
    a = rng.randint(1, 9); u, v, w = (rng.randint(0, 6) for _ in range(3)); c = rng.randint(1, 6); e = rng.randint(0, 9)
    P = {(1, 0): f'({c}*k+{e})', (2, 0): f'({c}*k*k+{e})', (2, 1): f'(k+{u})*(k+{v})', (3, 0): f'(k+{u})*(k+{v})*(k+{w})',
         (1, 9): f'{c}*(k+{u})', (2, 9): f'({c}*k*k+{rng.randint(1, 6)}*k+{e})', (3, 9): f'(k+{u})*(k*k+{rng.randint(1, 9)})'}[(d, form)]
    return canon(f'{a}*{b}^(k-1)+{P}')

def g64():
    rng = random.Random(45); env = []
    for d in (1, 2, 3):
        for b in (2, 3, 4, 5):
            seen = set()
            while len(seen) < 15:
                seen.add(mixed_rule(rng, d, b, len(seen) % 2 if d == 2 else 0))
            env += sorted(seen)
    ok = []
    for i, r in enumerate(env):
        if close_by_fit(r, 77000 + i, f'g64_env_{i}'): ok.append(r)
        print('env', i, r, r in ok, flush=True)
    add_receipts(ok)
    store, report, _ = rebuild('g64')
    mixed = {x['cls']: x['instances'] for x in store if x['kind'] == 'basis' and x['cls'].startswith('POLY ')}
    frames = [f'POLY {d} + {b}^k·POLY 0' for d in (1, 2, 3) for b in (2, 3, 4, 5)]
    rng = random.Random(46); have = set(receipts(set())); fresh = []
    while len(fresh) < 40:
        d, b = rng.choice((1, 2, 3)), rng.choice((2, 3, 4, 5)); form = 9 if len(fresh) % 2 else (rng.randint(0, 1) if d == 2 else 0)
        r = mixed_rule(rng, d, b, form)
        if r not in have and r not in fresh: fresh.append(r)
    rows = []
    for j, r in enumerate(fresh):
        b = block_spec(r); got = match(lambda k: C.layer(b, k), store)
        solved = bool(got) and C.holdout_ok(b, got[1], got[0])
        rows.append(dict(rule=r, new_form=j % 2 == 1, solved=solved, true=solved and audit_expr(r, got[0], got[1]),
                         via=got[2] if got else None))
    res = dict(env=len(env), receipts=len(ok), frames_stored=sum(f in mixed for f in frames), mixed_structures=mixed,
               report={k: v for k, v in report.items() if v.get('kind') == 'basis'}, fresh=len(fresh),
               solved=sum(x['solved'] for x in rows), solved_new_form=sum(x['solved'] for x in rows if x['new_form']),
               false=sum(x['solved'] and not x['true'] for x in rows), rows=rows)
    res['rate'] = round(res['solved'] / len(fresh), 3)
    res['PASS'] = res['frames_stored'] >= 10 and res['rate'] >= .9 and res['false'] == 0
    (PKG / 'runs' / 'g64_mixed.json').write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != 'rows'}, indent=1))

def incubate(stream, base, meaning, tag, pid0):
    store = list(base); nodes = {}; log = []
    for i, r in enumerate(stream):
        b = block_spec(r); lay = lambda k: C.layer(b, k)
        got = match(lay, store)
        if got and C.holdout_ok(b, got[1], got[0]):
            log.append(dict(i=i, rule=r, via='matching', path=got[2], true=audit_expr(r, got[0], got[1]))); continue
        mismatch('structure_unmatched', block=r, evidence=f'{tag}: no stored structure fits the layer')
        row = dict(i=i, rule=r, via='class fit + Lean', receipt=close_by_fit(r, pid0 + i, f'{tag}_{i}'))
        if row['receipt']:
            info = instance_coeffs(r); label, keys, co = info; t = template(r)
            touched = [((t[0], label), t[2], t[1])]
            if meaning:
                lc = layer_coeffs(lay, label)
                if lc is not None: touched.append(((basis_template(label), label), 'basis' if parse_label(label)[1] else 'poly', lc))
            for key, kind, slots in touched:
                nd = nodes.setdefault(key, dict(kind=kind, keys=keys, insts=[], formed=None))
                nd['insts'].append((r, slots, co))
                if nd['formed'] is not None: continue
                st, why = fit_structure(key[0], kind, label, keys, [(s, c) for _, s, c in nd['insts']])
                if st and lossless(st, [(rr, s) for rr, s, _ in nd['insts']]):
                    okk, h = verify_structure(st, f'{tag}_{i}_{hashlib.md5(key[0].encode()).hexdigest()[:6]}')
                    if okk:
                        st['lean_sha256'] = h; store.append(st); nd['formed'] = i
                        row.setdefault('formed', []).append(f'{key[0]} ({len(nd["insts"])} receipts)')
        log.append(row); print(tag, i, row, flush=True)
    first = min([nd['formed'] for nd in nodes.values() if nd['formed'] is not None], default=None)
    after = [x for x in log if first is not None and x['i'] > first]
    return dict(mismatches=sum(x['via'] != 'matching' for x in log), first_formed=first,
                after=len(after), matched_after=sum(x['via'] == 'matching' for x in after),
                false=sum(x['via'] == 'matching' and not x['true'] for x in log),
                nodes={f'{k[0]} | {k[1]}': dict(receipts=len(v['insts']), formed_at=v['formed']) for k, v in nodes.items()},
                last_mismatch=max([x['i'] for x in log if x['via'] != 'matching'], default=None), log=log)

def g65():
    rng = random.Random(47); forms = []
    def mk(f):
        a, u, v, c, d, e = (rng.randint(1, 9) for _ in range(6))
        return canon({0: f'{a}*6^(k-1)+(k+{u})*(k+{v})', 1: f'{a}*6^(k-1)+({c}*k*k+{e})', 2: f'{a}*6^(k-1)+({c}*k*k+{d}*k+{e})'}[f])
    for f in range(3):
        s = set()
        while len(s) < 20: s.add(mk(f))
        forms += sorted(s)
    rng.shuffle(forms)
    base = [x for x in load_store() if '6^k' not in x['cls']]
    res = dict(stream=len(forms))
    res['name_and_meaning'] = incubate(forms, base, True, 'g65nm', 78000)
    res['name_only'] = incubate(forms, base, False, 'g65n', 78100)
    m = res['name_and_meaning']
    m['rate_after'] = round(m['matched_after'] / max(1, m['after']), 3)
    res['PASS'] = m['first_formed'] is not None and m['rate_after'] >= .9 and m['false'] == 0 \
        and res['name_only']['false'] == 0 and m['mismatches'] < res['name_only']['mismatches']
    (PKG / 'runs' / 'g65_incubation.json').write_text(json.dumps(res, indent=1))
    print(json.dumps({k: ({kk: vv for kk, vv in v.items() if kk != 'log'} if isinstance(v, dict) else v) for k, v in res.items()}, indent=1))


# ---------------- Phase 15 runs
G67_FRAMES = [(None, 1), (None, 2), (1, 1), (2, 1), (1, 2), (2, 2)]

def exp_rule(rng, d1, d2, b, new=False):
    r = lambda lo, hi: rng.randint(lo, hi)
    if d2 == 1: E = f'{r(1, 9)}*(k+{r(0, 6)})' if new else f'({r(1, 9)}*k+{r(0, 9)})'
    else: E = f'(k+{r(0, 6)})*(k+{r(0, 6)})' if new else f'({r(1, 6)}*k*k+{r(0, 9)}*k+{r(0, 9)})'
    if d1 is None: P = ''
    elif d1 == 1: P = f'+{r(1, 6)}*(k+{r(0, 6)})' if new else f'+({r(1, 6)}*k+{r(0, 9)})'
    else: P = f'+(k+{r(0, 6)})*(k+{r(0, 6)})' if new else f'+({r(1, 6)}*k*k+{r(0, 9)}*k+{r(0, 9)})'
    return canon(f'{E}*{b}^(k-1){P}')

def exp_label(d1, d2, b): return f'{b}^k·POLY {d2}' if d1 is None else f'POLY {d1} + {b}^k·POLY {d2}'

def g67():
    rng = random.Random(48); env = []
    for d1, d2 in G67_FRAMES:
        for b in (2, 3):
            seen = set()
            while len(seen) < 15: seen.add(exp_rule(rng, d1, d2, b))
            env += sorted(seen)
    ok = []
    for i, r in enumerate(env):
        if close_by_fit(r, 79000 + i, f'g67_env_{i}'): ok.append(r)
        print('env', i, r, r in ok, flush=True)
    add_receipts(ok)
    store, report, _ = rebuild('g67')
    frames = [exp_label(d1, d2, b) for d1, d2 in G67_FRAMES for b in (2, 3)]
    stored = {x['cls']: x['instances'] for x in store if x['kind'] == 'basis' and x['cls'] in frames}
    rng = random.Random(49); have = set(receipts(set())); fresh = []
    while len(fresh) < 40:
        d1, d2 = rng.choice(G67_FRAMES); b = rng.choice((2, 3)); r = exp_rule(rng, d1, d2, b, new=len(fresh) % 2 == 1)
        if r not in have and r not in fresh: fresh.append(r)
    rows = []
    for j, r in enumerate(fresh):
        b = block_spec(r); got = match(lambda k: C.layer(b, k), store)
        solved = bool(got) and C.holdout_ok(b, got[1], got[0])
        rows.append(dict(rule=r, new_form=j % 2 == 1, solved=solved, true=solved and audit_expr(r, got[0], got[1]),
                         via=got[2] if got else None))
    res = dict(env=len(env), receipts=len(ok), frames_stored=len(stored), stored=stored,
               report={k: v for k, v in report.items() if any(f in k for f in frames)}, fresh=len(fresh),
               solved=sum(x['solved'] for x in rows), solved_new_form=sum(x['solved'] for x in rows if x['new_form']),
               false=sum(x['solved'] and not x['true'] for x in rows), rows=rows)
    res['rate'] = round(res['solved'] / len(fresh), 3)
    res['PASS'] = res['frames_stored'] >= 10 and res['rate'] >= .9 and res['false'] == 0
    (PKG / 'runs' / 'g67_exp_poly.json').write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != 'rows'}, indent=1))

def fam_rule(rng, d1, b):
    a = rng.randint(1, 9); r = lambda lo, hi: rng.randint(lo, hi)
    P = {None: '', 0: f'+{r(1, 9)}', 1: f'+({r(1, 6)}*k+{r(0, 9)})', 2: f'+({r(1, 6)}*k*k+{r(0, 9)}*k+{r(0, 9)})',
         3: f'+(k+{r(0, 6)})*(k+{r(0, 6)})*(k+{r(0, 6)})'}[d1]
    return canon(f'{a}*{b}^(k-1){P}')

def g68():
    rules = receipts(fresh_set())
    fams, report = build_family(rules, 'g68')
    have_frames = {(d1, s[-1]) for d1, rows in fam_group(rules).items() for _, s, _ in rows}
    stored_d1 = [st['d1'] for st in fams]
    rng = random.Random(50); have = set(rules); fresh = []
    while len(fresh) < 40 and stored_d1:
        d1 = rng.choice(stored_d1); b = rng.randint(7, 16)
        if (d1, b) in have_frames: continue
        r = fam_rule(rng, d1, b)
        if r not in have and r not in fresh: fresh.append(r)
    rows = []
    for r in fresh:
        b = block_spec(r); lay = lambda k: C.layer(b, k); got = match(lay, fams)
        solved = bool(got) and C.holdout_ok(b, got[1], got[0])
        rows.append(dict(rule=r, frame=read_frame(lay), default_class=X.classify(lay)[0], solved=solved,
                         true=solved and audit_expr(r, got[0], got[1])))
        print(rows[-1], flush=True)
    store = [x for x in json.loads(STORE.read_text()) if x.get('kind') != 'family'] + fams
    STORE.write_text(json.dumps(store, indent=0)); _store.clear()
    from smodel import boundary as Bd
    stuck = Bd.stuck_set(11)
    base = [c for c in stuck if c['kind'] == 'base 10-16']; sup = [c for c in stuck if c['kind'] == 'super-exponential']
    rows_base = solve_premises([{k: v for k, v in c.items() if k != 'kind'} for c in base], 80000)
    rows_sup = solve_premises([{k: v for k, v in c.items() if k != 'kind'} for c in sup], 80100)
    res = dict(edge_structures=len(fams), stored_d1=stored_d1, report=report, receipt_frames=sorted(map(str, have_frames)),
               fresh=len(fresh), solved=sum(x['solved'] for x in rows), false=sum(x['solved'] and not x['true'] for x in rows),
               fresh_other_class=sum(x['default_class'] == 'OTHER' for x in rows),
               stuck_base=len(rows_base), stuck_base_verified=sum(x['status'] == 'VERIFIED' for x in rows_base),
               super_exponential=len(rows_sup), super_verified=sum(x['status'] == 'VERIFIED' for x in rows_sup),
               stuck_false=sum(not x['true'] for x in rows_base + rows_sup), rows=rows, rows_base=rows_base, rows_sup=rows_sup)
    res['rate'] = round(res['solved'] / max(1, len(fresh)), 3)
    res['PASS'] = len(fams) >= 3 and res['rate'] >= .9 and res['false'] == 0 and res['stuck_base_verified'] >= 9 \
        and res['stuck_false'] == 0
    (PKG / 'runs' / 'g68_edges.json').write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if not k.startswith('rows')}, indent=1))


def g68b():
    rng = random.Random(51); env = set()
    while len(env) < 30:
        env.add(canon(f'{rng.randint(1, 9)}*{rng.randint(2, 5)}^(k-1)+({rng.randint(2, 6)}*k*k+{rng.randint(1, 9)}*k+{rng.randint(0, 9)})'))
    ok = [r for i, r in enumerate(sorted(env)) if close_by_fit(r, 81000 + i, f'g68b_env_{i}')]
    add_receipts(ok); print('receipts', len(ok), flush=True)
    rules = receipts(fresh_set()); fams, report = build_family(rules, 'g68b')
    have_frames = {(d1, s[-1]) for d1, rows in fam_group(rules).items() for _, s, _ in rows}
    rng = random.Random(52); fresh = []
    while len(fresh) < 20:
        b = rng.randint(6, 16); r = fam_rule(rng, 2, b)
        if (2, b) not in have_frames and r not in fresh and r not in set(rules): fresh.append(r)
    st2 = [x for x in fams if x['d1'] == 2]; rows = []
    for r in fresh:
        b = block_spec(r); got = match(lambda k: C.layer(b, k), st2)
        solved = bool(got) and C.holdout_ok(b, got[1], got[0]); rows.append(dict(rule=r, solved=solved, true=solved and audit_expr(r, got[0], got[1])))
    res = dict(env=len(env), receipts=len(ok), report=report, fresh_d1_2=len(fresh), solved=sum(x['solved'] for x in rows),
               false=sum(x['solved'] and not x['true'] for x in rows), rows=rows)
    (PKG / 'runs' / 'g68b_identifiable.json').write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != 'rows'}, indent=1))

# ---------------- Phase 16 runs
def compose_rule(rng):
    d1 = rng.randint(4, 8); P = '*'.join(f'(k+{rng.randint(0, 5)})' for _ in range(d1))
    bases = rng.sample(range(2, 17), rng.randint(1, 2)); parts = [P]
    for b in bases:
        parts.append(f'{rng.randint(1, 9)}*{b}^(k-1)' if rng.random() < .5 else f'({rng.randint(1, 9)}*k+{rng.randint(0, 9)})*{b}^(k-1)')
    return canon('+'.join(parts))

def g70():
    rng = random.Random(53); env = set()
    for d2, per in ((1, 6), (2, 12)):
        for b in range(4, 10):
            got = set()
            while len(got) < per: got.add(exp_rule(rng, None, d2, b))
            env |= got
    env = sorted(env); ok = []
    if sys.argv[2:] == ['fresh']:                       # re-test the fresh set on the stored edges (no environment rerun)
        ok = [r for r in env if r in set(receipts(set()))]; rules = receipts(fresh_set())
        store = json.loads(STORE.read_text()); report = {f"family d1={x['d1']}" + (f" d2={x['d2']}" if x.get('d2') else ''): dict(result='stored') for x in store if x.get('kind') == 'family'}
    else:
        for i, r in enumerate(env):
            if close_by_fit(r, 82000 + i, f'g70_env_{i}'): ok.append(r)
            print('env', i, r, r in ok, flush=True)
        add_receipts(ok)
        rules = receipts(fresh_set()); fams, report = build_family(rules, 'g70')
        store = [x for x in json.loads(STORE.read_text()) if x.get('kind') != 'family'] + fams
        STORE.write_text(json.dumps(store, indent=0)); _store.clear()
    rng = random.Random(54); have = set(rules); fresh = []
    while len(fresh) < 40:
        r = compose_rule(rng)
        if r not in have and r not in fresh: fresh.append(r)
    rows = []; C.PROOF = C._proof_iter
    for i, r in enumerate(fresh):
        b = dict(block_spec(r), id=83000 + i); lay = lambda k: C.layer(b, k)
        t = time.time(); got = match_compose(lay, store); sec = time.time() - t
        solved = bool(got) and C.holdout_ok(b, got[1], got[0]); true = solved and audit_expr(r, got[0], got[1])
        row = dict(rule=r, frame=str(read_recurrence(lay)), solved=solved, true=true, via=got[2] if got else None, seconds=round(sec, 3))
        if solved:
            acc, _, _ = C.lean_batch([(b, got[0], got[1])], f'g70_inst_{i}')
            neg, _, _ = C.lean_batch([(b, got[0], got[1])], f'g70_inst_{i}_neg', negative=True)
            row['lean'] = bool(acc.get(b['id'])); row['lean_negative_rejected'] = not neg.get(b['id'])
        rows.append(row); print(i, row, flush=True)
    res = dict(env=len(env), env_receipts=len(ok), edges={k: v.get('result') for k, v in report.items()},
               fresh=len(fresh), solved=sum(x['solved'] for x in rows), false=sum(x['solved'] and not x['true'] for x in rows),
               lean=sum(x.get('lean', False) for x in rows), neg_rejected=sum(x.get('lean_negative_rejected', False) for x in rows),
               rows=rows)
    res['rate'] = round(res['solved'] / len(fresh), 3)
    res['PASS'] = res['rate'] >= .9 and res['false'] == 0 and res['lean'] == res['solved'] == res['neg_rejected']
    (PKG / 'runs' / 'g70_compose.json').write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != 'rows'}, indent=1))

def g71():
    from smodel import boundary as Bd
    from smodel.selftest import geometric_set, hard_set
    sys.path.insert(0, str(ARCH)); from p5_data import load_premises
    P = load_premises()
    sets = {m: [blk for p in P[m] for blk in (C.FAMILIES[f][1](*ps).replace('K', 'k') for f, ps in p['terms'])] for m in ('heldout', 'unseen')}
    sets['geometric'] = [blk for s in geometric_set() for blk in s['blocks']]
    sets['hard'] = [blk for s in hard_set() for blk in s['blocks']]
    g70r = PKG / 'runs' / 'g70_compose.json'
    if g70r.exists(): sets['g70_fresh'] = [x['rule'] for x in json.loads(g70r.read_text())['rows']]
    sup = [blk for c in Bd.stuck_set(11) if c['kind'] == 'super-exponential' for blk in c['blocks']]
    out = {}
    for name, blocks in sets.items():
        blocks = sorted(set(map(canon, blocks))); named = []
        for r in blocks:
            b = block_spec(r)
            if read_recurrence(lambda k: C.layer(b, k)) == 'outside': named.append(r)
        out[name] = dict(blocks=len(blocks), named_outside=len(named), examples=named[:5])
    sup_rows = []
    for r in sup:
        b = block_spec(r); t = time.time(); fr = read_recurrence(lambda k: C.layer(b, k)); sec = time.time() - t
        if fr == 'outside':
            mismatch('outside_language', block=r, evidence='no linear recurrence with constant coefficients of order <= 16 holds on k = 1..40')
        sup_rows.append(dict(rule=r, outside=fr == 'outside', seconds=round(sec, 3)))
    res = dict(in_language=out, super_exponential=sup_rows, super_named=sum(x['outside'] for x in sup_rows),
               in_language_named=sum(v['named_outside'] for v in out.values()))
    res['PASS'] = res['super_named'] == len(sup_rows) and res['in_language_named'] == 0
    (PKG / 'runs' / 'g71_outside.json').write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    dict(g55=g55, g56=g56, g57=g57, g59=g59, g60=g60, g61=g61, g63=g63, g64=g64, g65=g65, g67=g67, g68=g68, g68b=g68b, g70=g70, g71=g71, rebuild=rebuild_cmd)[sys.argv[1]]()

