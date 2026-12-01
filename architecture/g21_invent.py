"""G21-G23: operator invention by generic meta-moves (inverse, iterate) on the organism's own binary operators, used by
the shared-library society on the frozen benchmark. Usage: python g21_invent.py <seed> [noinvent]
Invented operators are defined by value tables; admitted only when a trial on stuck problems passes held-out counts."""
import json, random, sys, time
from pathlib import Path
import g16_benchmark as B
from g17_society import S, size, show, uses, subst, defs_src, ALLDEFS, lean_run, FIT_N, HOLD_N, CMAX

HERE = Path(__file__).resolve().parent
GRID = range(0, 13)


class Undefined(Exception): pass


# ---------------- meta-moves on binary operators (value semantics only)
BASE2 = {'+': lambda a, b: a + b, '*': lambda a, b: a * b}

def identity(f):
    for e in range(0, 4):
        if all(f(e, x) == x for x in range(0, 11)): return e
    return None

def inverse_table(f):              # x with f(x, b) = a, unique, searched among 0..a
    t = {}
    for a in GRID:
        for b in GRID:
            xs = [x for x in range(0, a + b + 2) if f(x, b) == a]
            t[(a, b)] = xs[0] if len(xs) == 1 else None
    return t

def iterate_table(f):              # a combined with itself b times, starting from f's identity
    e = identity(f)
    if e is None: return None
    t = {}
    for a in GRID:
        for b in range(0, 7):
            acc = e
            for _ in range(b): acc = f(a, acc)
            t[(a, b)] = acc
    return t

# machine kernels the compiler may bind an invented table to (checked against the table, never assumed)
KERNELS = {'a-b': lambda a, b: a - b if a >= b else None,
           'a/b': lambda a, b: a // b if b and a % b == 0 else None,
           'a^b': lambda a, b: a ** b,
           'a*b': lambda a, b: a * b, 'a+b': lambda a, b: a + b}
LEAN_OF = {'a-b': '-', 'a/b': '/', 'a^b': '^'}

def bind(table):
    for k, f in KERNELS.items():
        if all(f(a, b) == v for (a, b), v in table.items()): return k
    return None

def invent(existing):
    """candidate operators from meta-moves; duplicates of existing operators (same table) are discarded."""
    out, log = {}, []
    for name, f in BASE2.items():
        for move, tab in (('INV', inverse_table(f)), ('ITER', iterate_table(f))):
            if tab is None: continue
            k = bind(tab)
            dup = any(all(g(a, b) == v for (a, b), v in tab.items()) for g in existing.values())
            log.append(dict(move=move, of=name, kernel=k, duplicate=dup, defined=sum(v is not None for v in tab.values())))
            if k and not dup and k in LEAN_OF:
                out[f"{move}_{'ADD' if name == '+' else 'MUL'}"] = k
    return out, log


# ---------------- grammar with invented binary operators
def ev(e, n, lib, inv):
    if e == 'n': return n
    if e == '1': return 1
    if e[0] in lib: return ev(lib[e[0]]['expr'], ev(e[1], n, lib, inv), lib, inv)
    a = [ev(x, n, lib, inv) for x in e[1:]]
    if e[0] == '+': return a[0] + a[1]
    if e[0] == '*': return a[0] * a[1]
    if e[0] == 'SQUARE': return a[0] * a[0]
    k = inv[e[0]]
    if k == 'a^b' and (a[1] > 40 or a[0] > 10 ** 4): raise Undefined
    v = KERNELS[k](a[0], a[1])
    if v is None: raise Undefined
    return v


def evolve(name, lib, inv, rng, pop, gens, log):
    ops = {'+': 2, '*': 2, 'SQUARE': 1, **{k: 1 for k in lib}, **{k: 2 for k in inv}}
    def rnd(d):
        if d == 0 or rng.random() < .3: return rng.choice(['n', '1'])
        op = rng.choice(list(ops)); return (op,) + tuple(rnd(d - 1) for _ in range(ops[op]))
    def mut(e):
        if isinstance(e, str) or rng.random() < .3: return rnd(3)
        i = rng.randrange(1, len(e)); l = list(e); l[i] = mut(e[i]); return tuple(l)
    def cross(a, b):
        if isinstance(a, str) or isinstance(b, str) or rng.random() < .3: return b if rng.random() < .5 else a
        i = rng.randrange(1, len(a)); l = list(a); l[i] = cross(a[i], b); return tuple(l)
    tgt = [S(name, n) for n in FIT_N]
    cache = {}
    def fit(e):
        if e in cache: return cache[e]
        try:
            vals = [ev(e, n, lib, inv) for n in FIT_N]
            c = max(1, min(CMAX, round(vals[-1] / tgt[-1])))
            miss = sum(abs(v - c * t) for v, t in zip(vals, tgt)) / (c * sum(tgt))
        except (Undefined, OverflowError, MemoryError, ZeroDivisionError): c, miss = 1, 9e9
        cache[e] = r = (miss, size(e), c); return r
    P = [rnd(4) for _ in range(pop)]
    for g in range(gens):
        P.sort(key=fit)
        if g % 20 == 0 or g == gens - 1:
            log.write(json.dumps(dict(problem=name, gen=g, best=show(P[0]), miss=fit(P[0])[0])) + '\n')
        surv = P[:pop // 2]
        P = surv + [cross(e, rng.choice(surv)) if rng.random() < .35 else mut(e) for e in (rng.choice(surv) for _ in range(pop - len(surv)))]
    P.sort(key=fit)
    exact = {}
    for e in P:
        f = fit(e)
        if f[0] == 0: exact.setdefault(show(e) + f'@{f[2]}', (f[2], e))
    return sorted(exact.values(), key=lambda g: (size(g[1]), g[0]))


def holdout_ok(name, c, e, lib, inv):
    try: return all(ev(e, n, lib, inv) == c * S(name, n) for n in HOLD_N)
    except Undefined: return False


# ---------------- Lean translation and generic proof search
def to_lean(e, x, lib, inv):
    if e == 'n': return x
    if e == '1': return '1'
    if e[0] in lib: return f"({lib[e[0]]['c']} * S_{lib[e[0]]['problem']} {to_lean(e[1], x, lib, inv)})"
    a = [to_lean(c, x, lib, inv) for c in e[1:]]
    if e[0] == 'SQUARE': return f'({a[0]} * {a[0]})'
    op = e[0] if e[0] in '+*' else LEAN_OF[inv[e[0]]]
    return f'({a[0]} {op} {a[1]})'

def inline(e, lib):
    if isinstance(e, str): return e
    if e[0] in lib: return subst(lib[e[0]]['poly'], inline(e[1], lib))
    return (e[0],) + tuple(inline(x, lib) for x in e[1:])

def op_uses(e, lib):
    if isinstance(e, str): return []
    here = [(e[0], e[1])] if e[0] in lib else []
    return here + [u for x in e[1:] for u in op_uses(x, lib)]

def has_n(e): return e == 'n' or (not isinstance(e, str) and any(has_n(x) for x in e[1:]))

def expand(e, inv):
    """signed sum of monomials {(degree of n, atoms): coefficient}; an iterated product with n in its exponent is
    kept as an atom; None only with division."""
    def mul(p, q):
        r = {}
        for (i, x), a in p.items():
            for (j, y), b in q.items():
                k = (i + j, tuple(sorted(x + y))); r[k] = r.get(k, 0) + a * b
        return r
    if e == 'n': return {(1, ()): 1}
    if e == '1': return {(0, ()): 1}
    k = inv.get(e[0])
    if k == 'a/b': return None
    if k == 'a^b':
        if has_n(e[2]): return {(0, (to_lean(e, 'n', {}, inv),)): 1}
        base, r = expand(e[1], inv), {(0, ()): 1}
        if base is None: return None
        for _ in range(ev(e[2], 0, {}, inv)): r = mul(r, base)
        return r
    ps = [expand(x, inv) for x in e[1:]]
    if any(p is None for p in ps): return None
    if e[0] == 'SQUARE': return mul(ps[0], ps[0])
    if e[0] == '*': return mul(ps[0], ps[1])
    sgn = -1 if k == 'a-b' else 1
    r = dict(ps[0])
    for d, v in ps[1].items(): r[d] = r.get(d, 0) + sgn * v
    return r

def poly_lean(p):
    t = [' * '.join([str(v)] + ['n'] * d + list(at)) for (d, at), v in sorted(p.items()) if v]
    return '(' + ' + '.join(t) + ')' if t else '0'

def closed_statements(c, p, poly, inv):
    """direct statement, plus a generic additive normal form when subtraction is involved."""
    out = [('direct', f"{c} * S_{p} n = {to_lean(poly, 'n', {}, inv)}")]
    if any(inv.get(o) == 'a-b' for o in uses(poly)):
        q = expand(poly, inv)
        if q is not None:
            pos = {d: v for d, v in q.items() if v > 0}; neg = {d: -v for d, v in q.items() if v < 0}
            out.append(('additive', f"{c} * S_{p} n + {poly_lean(neg)} = {poly_lean(pos)}"))
        elif inv.get(poly[0]) == 'a-b':
            out.append(('additive', f"{c} * S_{p} n + {to_lean(poly[2], 'n', {}, inv)} = {to_lean(poly[1], 'n', {}, inv)}"))
    return out

def closed_proof(hints_on, lib, name):
    hints = []
    if hints_on:
        for v in lib.values():
            q = v['problem']; hints += [f"    have e_{q}0 := E_{q} k", f"    have e_{q}1 := E_{q} (k + 1)"]
    return ("  induction n with\n  | zero => first | decide | simp [" + ALLDEFS + "]\n  | succ k ih =>\n"
            + ''.join(h + '\n' for h in hints) + f"    simp only [S_{name}, Nat.pow_succ]\n    grind\n")

def own_form_proof(name, e, lib, inv, split=False):
    """own form from E_p and the operators' closed forms; generic variant: split n = 0 / n = m + 1 first."""
    x = '(m + 1)' if split else 'n'
    hs = [f"  have h0 := E_{name} {x}"]
    for i, (op, arg) in enumerate(op_uses(e, lib)):
        hs.append(f"  have h{i + 1} := E_{lib[op]['problem']} {to_lean(arg, x, lib, inv)}")
    if not split: return '\n'.join(hs) + "\n  grind\n"
    return ("  cases n with\n  | zero => first | decide | simp [" + ALLDEFS + "]\n  | succ m =>\n"
            + '\n'.join('  ' + h for h in hs) + "\n    try simp only [Nat.add_sub_cancel] at *\n    grind\n")


def run(seed, do_invent=True, rounds=8, pop=200, gens=120):
    rng = random.Random(seed)
    tag = f"{'invent' if do_invent else 'noinvent'}_{seed}"
    outdir = HERE / 'g21_run' / tag; outdir.mkdir(parents=True, exist_ok=True)
    log = open(outdir / 'lineage.jsonl', 'w', encoding='utf-8')
    lib, inv, proven_src = {}, {}, []
    status = {p: dict(status='UNKNOWN') for p in B.ORDER}
    lean_calls, inventions = 0, []
    def attempt(p, cands, rnd_i):
        nonlocal lean_calls
        for c, e in cands:
            if not holdout_ok(p, c, e, lib, inv):
                log.write(json.dumps(dict(problem=p, refuted_heldout=show(e), c=c)) + '\n'); continue
            if status[p]['status'] == 'UNKNOWN': status[p] = dict(status='LIKELY', formula=show(e), c=c, round=rnd_i)
            base = defs_src() + '\n'.join(proven_src) + '\n'
            poly = inline(e, lib)
            lst = f"{c} * S_{p} n = {to_lean(e, 'n', lib, inv)}"
            tried = []
            for form, est in closed_statements(c, p, poly, inv):
                for hints_on in ([False, True] if lib else [False]):
                    e_src = f"theorem E_{p} (n : Nat) : {est} := by\n" + closed_proof(hints_on, lib, p)
                    v = f"{form}_{'lib' if hints_on else 'none'}"
                    ok, llog, sec, h = lean_run(base + e_src, f'{p}_r{rnd_i}_{v}', outdir)
                    lean_calls += 1; tried.append(dict(variant=v, ok=ok, sec=sec, err=None if ok else llog[-400:]))
                    if ok:
                        neg = base + f"theorem E_{p} (n : Nat) : {est} + 1 := by\n" + closed_proof(hints_on, lib, p)
                        nok, _, _, _ = lean_run(neg, f'{p}_r{rnd_i}_negative', outdir); lean_calls += 1
                        own = None
                        for split in (False, True):          # the organism's own form, with its operators
                            l_src = f"theorem L_{p} (n : Nat) : {lst} := by\n" + own_form_proof(p, e, lib, inv, split)
                            lok, _, _, _ = lean_run(base + e_src + '\n' + l_src, f'{p}_r{rnd_i}_own{int(split)}', outdir)
                            lean_calls += 1
                            if lok: own = 'split' if split else 'plain'; break
                        status[p] = dict(status='VERIFIED', formula=show(e), closed_form=show(poly), c=c, round=rnd_i,
                                         variant=v, statement=est, own_form_proved=own,
                                         uses_invented=sorted(uses(e) & set(inv)),
                                         lean_sha256=h, negative_rejected=not nok, tried=tried)
                        proven_src.extend([e_src] + ([l_src] if own else []))
                        lib[f'OP_{p}'] = dict(expr=e, c=c, problem=p, poly=poly)
                        return True
            status[p]['lean_tried'] = tried
        return False
    for rnd_i in range(rounds):
        new = 0
        for p in B.ORDER:
            if status[p]['status'] == 'VERIFIED': continue
            big = rnd_i >= 2                                   # effort escalates on problems still open
            new += attempt(p, evolve(p, lib, inv, rng, 2 * pop if big else pop, 2 * gens if big else gens, log)[:3], rnd_i)
            log.flush()
        print(tag, 'round', rnd_i, 'ops', sorted(inv), {p: s['status'][0] for p, s in status.items()}, flush=True)
        stuck = [p for p in B.ORDER if status[p]['status'] != 'VERIFIED']
        if do_invent and len(inventions) < 3 and new == 0 and stuck:    # plateau -> invent (retry the unadmitted)
            existing = dict(BASE2)
            cands, mlog = invent(existing)
            cands = {k: v for k, v in cands.items() if k not in inv}
            if not cands: continue
            trials = {}
            trial_hits = {}
            joint, trials = {**inv, **cands}, {name: dict(kernel=k, used_in_passing_formulas=[]) for name, k in cands.items()}
            for p in stuck:                                   # joint trial; credit goes to operators actually used
                for _ in range(2):
                    for c, e in evolve(p, lib, joint, rng, 2 * pop, 2 * gens, log)[:5]:
                        if holdout_ok(p, c, e, lib, joint):
                            for name in uses(e) & set(cands): trials[name]['used_in_passing_formulas'].append(p)
                            trial_hits.setdefault(p, []).append((c, e))
            for name, t in trials.items():
                t['used_in_passing_formulas'] = sorted(set(t['used_in_passing_formulas']))
                if t['used_in_passing_formulas']: inv[name] = t['kernel']          # admitted by evidence
            for p, hits in trial_hits.items():          # the trial's evidence is not thrown away: send it to proof
                if status[p]['status'] != 'VERIFIED' and all(o in inv or o in lib or o in '+*' or o == 'SQUARE'
                                                             for _, e in hits[:1] for o in uses(e)):
                    attempt(p, sorted(hits, key=lambda g: size(g[1]))[:3], rnd_i)
            inventions.append(dict(round=rnd_i, meta_moves=mlog, trials=trials, admitted=dict(inv)))
            print(tag, 'invention', json.dumps(trials), flush=True)
    log.close()
    ver = [p for p in B.ORDER if status[p]['status'] == 'VERIFIED']
    res = dict(seed=seed, invent=do_invent, verified=len(ver), verified_list=ver, invention=inventions,
               unlocked=[p for p in ('pent', 'quart', 'geom', 'oddcube') if p in ver], lean_calls=lean_calls,
               negatives_all_rejected=all(status[p].get('negative_rejected') for p in ver), status=status,
               budget=dict(rounds=rounds, pop=pop, gens=gens))
    (HERE / 'g21_run' / f'{tag}.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    return res


if __name__ == '__main__':
    r = run(int(sys.argv[1]), do_invent=(len(sys.argv) < 3))
    print(json.dumps({k: v for k, v in r.items() if k not in ('status', 'invention')}))
    for p, s in r['status'].items(): print(p, s['status'], s.get('formula'), s.get('c'), s.get('variant'))
