"""Phase 5 core: procedural premises (G25), organism grammar with the invented subtraction, evolution, substrate check,
batched Lean verification. Premise = a stack of layers; layer k holds p(k) points (one or two point blocks)."""
import os, shutil
import json, random, re, subprocess, hashlib, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
LEAN = Path(os.environ.get('LEAN_PATH') or shutil.which('lean') or 'lean')   # Lean 4 executable
FIT_N, HOLD_N = range(1, 8), range(8, 15)
CMAX = 60

# ---------------- G25 premise families: a block of points per layer k (k >= 1)
FAMILIES = {
    'lin':    (lambda rng: (rng.randint(1, 6), rng.randint(0, 6)),      lambda a, b: f'({a} * K + {b})',       lambda k, a, b: a * k + b),
    'linneg': (lambda rng: (lambda a: (a, rng.randint(1, a - 1)))(rng.randint(2, 6)),
                                                                        lambda a, b: f'({a} * K - {b})',       lambda k, a, b: a * k - b),
    'quad':   (lambda rng: tuple(sorted((rng.randint(0, 5), rng.randint(0, 5)))), lambda a, b: f'((K + {a}) * (K + {b}))', lambda k, a, b: (k + a) * (k + b)),
    'quadc':  (lambda rng: (rng.randint(1, 4), rng.randint(0, 5)),      lambda a, b: f'({a} * K * K + {b})',   lambda k, a, b: a * k * k + b),
    'cubic':  (lambda rng: tuple(sorted((rng.randint(0, 3), rng.randint(0, 3)))), lambda a, b: f'(K * (K + {a}) * (K + {b}))', lambda k, a, b: k * (k + a) * (k + b)),
    'cubic2': (lambda rng: (rng.randint(0, 3), rng.randint(1, 3)),      lambda a, b: f'((K + {a}) * (K * K + {b}))', lambda k, a, b: (k + a) * (k * k + b)),
}
SEEN = ['lin', 'linneg', 'quad', 'quadc', 'cubic']
UNSEEN = 'cubic2'


def layer(prem, k): return sum(FAMILIES[f][2](k, *ps) for f, ps in prem['terms'])
def S(prem, n): return sum(layer(prem, k) for k in range(1, n + 1))
def seq(prem, ns): return [S(prem, n) for n in ns]
def lean_term(prem): return ' + '.join(FAMILIES[f][1](*ps) for f, ps in prem['terms']).replace('K', '(n + 1)')


def generate(seed=0, n_train=1200, heldout_frac=.15, n_unseen=40):
    rng = random.Random(seed)
    seen_vals, pool, unseen = set(), [], []
    def mk(terms):
        p = dict(terms=terms); v = tuple(seq(p, range(1, 15)))
        if v in seen_vals: return None
        seen_vals.add(v); return p
    tries = 0
    while len(pool) < int(n_train / (1 - heldout_frac)) and tries < 10 ** 6:
        tries += 1
        fs = [rng.choice(SEEN) for _ in range(rng.choice([1, 1, 2]))]
        p = mk([(f, FAMILIES[f][0](rng)) for f in fs])
        if p: pool.append(p)
    while len(unseen) < n_unseen:
        extra = [(rng.choice(SEEN), None)] if rng.random() < .4 else []
        terms = [('cubic2', FAMILIES['cubic2'][0](rng))] + [(f, FAMILIES[f][0](rng)) for f, _ in extra]
        p = mk(terms)
        if p: unseen.append(p)
    rng.shuffle(pool)
    k = int(len(pool) * heldout_frac)
    for i, p in enumerate(pool + unseen): p['id'] = i
    return dict(train=pool[k:], heldout=pool[:k], unseen=unseen)


# ---------------- grammar
class Undefined(Exception): pass
OPS = {'+': 2, '*': 2, 'SQUARE': 1, 'INV_ADD': 2}
NUMERALS = [str(d) for d in range(1, 10)]          # compressed numerals: d is defined as 1 + ... + 1 (MDL macro)
LEAVES = ['n'] + NUMERALS

def ev(e, n):
    if e == 'n': return n
    if isinstance(e, str): return int(e)
    a = [ev(x, n) for x in e[1:]]
    o = e[0]
    if o == '+': return a[0] + a[1]
    if o == '*': return a[0] * a[1]
    if o == 'SQUARE': return a[0] * a[0]
    if a[0] < a[1]: raise Undefined
    return a[0] - a[1]

def size(e): return 1 if isinstance(e, str) else 1 + sum(size(x) for x in e[1:])
def show(e): return e if isinstance(e, str) else f"{e[0]}({', '.join(show(x) for x in e[1:])})"
def prefix(e): return [e] if isinstance(e, str) else [e[0]] + [t for x in e[1:] for t in prefix(x)]

def from_prefix(toks):
    it = iter(toks)
    def rd():
        t = next(it)
        if t in LEAVES: return t
        if t not in OPS: raise ValueError(t)
        return (t,) + tuple(rd() for _ in range(OPS[t]))
    e = rd()
    if next(it, None) is not None: raise ValueError('trailing')
    return e


def score(e, tgt):
    """(miss, c): copies c measured as ratio expression / count on the fit points."""
    try:
        vals = [ev(e, n) for n in FIT_N]
        c = max(1, min(CMAX, round(vals[-1] / tgt[-1])))
        return sum(abs(v - c * t) for v, t in zip(vals, tgt)) / (c * sum(tgt)), c
    except (Undefined, OverflowError, RecursionError): return 9e9, 1

def holdout_ok(prem, e, c):
    try: return all(ev(e, n) == c * S(prem, n) for n in HOLD_N)
    except Undefined: return False


def evolve(prem, rng, pop=200, gens=120):
    """returns (held-out-passing formulas sorted by size, number of evaluations)."""
    tgt = seq(prem, FIT_N)
    def rnd(d):
        if d == 0 or rng.random() < .3: return 'n' if rng.random() < .45 else rng.choice(NUMERALS)
        o = rng.choice(list(OPS)); return (o,) + tuple(rnd(d - 1) for _ in range(OPS[o]))
    def mut(e):
        if isinstance(e, str) or rng.random() < .3: return rnd(3)
        i = rng.randrange(1, len(e)); l = list(e); l[i] = mut(e[i]); return tuple(l)
    def tweak(e):                                     # local move: one numeral +-1
        if isinstance(e, str):
            if e == 'n': return e
            return str(min(9, max(1, int(e) + rng.choice((-1, 1)))))
        i = rng.randrange(1, len(e)); l = list(e); l[i] = tweak(e[i]); return tuple(l)
    def cross(a, b):
        if isinstance(a, str) or isinstance(b, str) or rng.random() < .3: return b if rng.random() < .5 else a
        i = rng.randrange(1, len(a)); l = list(a); l[i] = cross(a[i], b); return tuple(l)
    def child(e):
        r = rng.random()
        return cross(e, rng.choice(surv)) if r < .3 else tweak(e) if r < .6 else mut(e)
    cache = {}
    def fit(e):
        if e not in cache: m, c = score(e, tgt); cache[e] = (m, size(e), c)
        return cache[e]
    P = [rnd(4) for _ in range(pop)]
    for g in range(gens):
        P.sort(key=fit)
        if fit(P[0])[0] == 0 and holdout_ok(prem, P[0], fit(P[0])[2]): break
        surv = P[:pop // 2]
        P = surv + [child(rng.choice(surv)) for _ in range(pop - len(surv))]
    P.sort(key=fit)
    out = {}
    for e in P:
        m, s, c = fit(e)
        if m == 0 and holdout_ok(prem, e, c) and size(e) <= 40: out.setdefault(show(e), (c, e))
    return sorted(out.values(), key=lambda g: size(g[1])), (g + 1) * pop


# ---------------- Lean: batch verification (one file, theorem-level errors located by line)
def to_lean(e):
    if isinstance(e, str): return e
    a = [to_lean(x) for x in e[1:]]
    if e[0] == 'SQUARE': return f'({a[0]} * {a[0]})'
    return f"({a[0]} {'+' if e[0] == '+' else '*' if e[0] == '*' else '-'} {a[1]})"

def expand(e):
    def mul(p, q):
        r = {}
        for i, a in p.items():
            for j, b in q.items(): r[i + j] = r.get(i + j, 0) + a * b
        return r
    if e == 'n': return {1: 1}
    if isinstance(e, str): return {0: int(e)}
    ps = [expand(x) for x in e[1:]]
    if e[0] == 'SQUARE': return mul(ps[0], ps[0])
    if e[0] == '*': return mul(ps[0], ps[1])
    r = dict(ps[0]); sg = -1 if e[0] == 'INV_ADD' else 1
    for d, v in ps[1].items(): r[d] = r.get(d, 0) + sg * v
    return r

def poly_lean(p):
    t = [' * '.join([str(v)] + ['n'] * d) for d, v in sorted(p.items()) if v]
    return '(' + ' + '.join(t) + ')' if t else '0'

def statement(prem, c, e, extra=''):
    """additive normal form (negative monomials moved left): no truncated subtraction in the claim."""
    q = expand(e); pos = {d: v for d, v in q.items() if v > 0}; neg = {d: -v for d, v in q.items() if v < 0}
    lhs = f"{c} * S{prem['id']} n" + (f" + {poly_lean(neg)}" if neg else '')
    return f"{lhs} = {poly_lean(pos)}{extra}"

PROOF = "  induction n with\n  | zero => first | decide | simp [S{i}]\n  | succ k ih =>\n    simp only [S{i}]\n    grind\n"

def lean_batch(items, tag, negative=False):
    """items: list of (prem, c, e). Returns {premise id: accepted?}, sha256 of the file."""
    out = ["set_option linter.unusedSimpArgs false\n"]
    spans = {}
    for prem, c, e in items:
        i = prem['id']
        out.append(f"def S{i} : Nat → Nat\n  | 0 => 0\n  | n + 1 => S{i} n + ({lean_term(prem)})\n")
        out.append(f"example : S{i} 6 = {S(prem, 6)} := by decide\n")
    lines = '\n'.join(out).count('\n') + 1
    body = []
    for prem, c, e in items:
        i = prem['id']
        thm = f"theorem E{i} (n : Nat) : {statement(prem, c, e, ' + 1' if negative else '')} := by\n" + PROOF.format(i=i)
        spans[i] = (lines, lines + thm.count('\n')); lines += thm.count('\n') + 1
        body.append(thm + f"\n#print axioms E{i}\n")
    src = '\n'.join(out) + '\n' + '\n'.join(body)
    first_thm = src[:src.index('theorem ')].count('\n') + 1 if body else 0
    d = HERE / 'p5_run'; d.mkdir(exist_ok=True)
    f = d / f'{tag}.lean'; f.write_text(src, encoding='utf-8')
    try:
        p = subprocess.run([str(LEAN), str(f)], capture_output=True, text=True, encoding='utf-8', timeout=1500)
        log = p.stdout + p.stderr
    except subprocess.TimeoutExpired:
        return {prem['id']: False for prem, _, _ in items}, None, 'timeout'
    # accepted iff the kernel reports the theorem's axioms and they do not include sorryAx (no line mapping needed)
    ax = {int(m.group(1)): m.group(2) for m in re.finditer(r"'E(\d+)' depends on axioms: \[([^\]]*)\]", log)}
    ax.update({int(m.group(1)): '' for m in re.finditer(r"'E(\d+)' does not depend on any axioms", log)})
    pre_err = any(int(m.group(1)) < first_thm for m in re.finditer(r':(\d+):\d+: error', log))   # premise file broken
    res = {i: (i in ax and 'sorryAx' not in ax[i] and not pre_err) for i in spans}
    return res, hashlib.sha256(src.encode()).hexdigest(), log[-2000:]
