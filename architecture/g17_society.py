"""G17-G19: a society of populations on the frozen benchmark, with a shared library (or isolated), a generic Lean
proof search and honest display. Usage: python g17_society.py <shared|isolated> <seed>
Truth: substrate counts filter (fit n=1..7, held-out n=8..14); Lean is the only acceptor of proof.
Library: only Lean-VERIFIED discoveries become operators (receipt-only memory)."""
import os, shutil
import json, random, subprocess, hashlib, sys, time
from functools import lru_cache
from pathlib import Path
import g16_benchmark as B

HERE = Path(__file__).resolve().parent
LEAN = Path(os.environ.get('LEAN_PATH') or shutil.which('lean') or 'lean')   # Lean 4 executable
FIT_N, HOLD_N = range(1, 8), range(8, 15)
CMAX = 30


@lru_cache(None)
def S(name, n): return B.count(name, n)


# ---------------- organism grammar
def ev(e, n, lib):
    if e == 'n': return n
    if e == '1': return 1
    if e[0] in lib: return ev(lib[e[0]]['expr'], ev(e[1], n, lib), lib)
    a = [ev(x, n, lib) for x in e[1:]]
    return a[0] + a[1] if e[0] == '+' else a[0] * a[1] if e[0] == '*' else a[0] * a[0]
def size(e): return 1 if isinstance(e, str) else 1 + sum(size(x) for x in e[1:])
def show(e): return e if isinstance(e, str) else f"{e[0]}({', '.join(show(x) for x in e[1:])})"
def uses(e): return set() if isinstance(e, str) else ({e[0]} | set().union(*(uses(x) for x in e[1:])))


def evolve(name, lib, rng, pop, gens, log):
    ops = {'+': 2, '*': 2, 'SQUARE': 1, **{k: 1 for k in lib}}
    def rnd(d):
        if d == 0 or rng.random() < .3: return rng.choice(['n', '1'])
        op = rng.choice(list(ops)); return (op,) + tuple(rnd(d - 1) for _ in range(ops[op]))
    def mut(e):
        if isinstance(e, str) or rng.random() < .3: return rnd(3)
        i = rng.randrange(1, len(e)); l = list(e); l[i] = mut(e[i]); return tuple(l)
    def cross(a, b):                                  # graft a random subtree of b into a
        if isinstance(a, str) or isinstance(b, str) or rng.random() < .3: return b if rng.random() < .5 else a
        i = rng.randrange(1, len(a)); l = list(a); l[i] = cross(a[i], b); return tuple(l)
    tgt = [S(name, n) for n in FIT_N]
    def fit(g):
        _, e = g                                   # copies c are MEASURED: ratio of expression to count
        try:
            vals = [ev(e, n, lib) for n in FIT_N]
            c = max(1, min(CMAX, round(vals[-1] / tgt[-1])))
            miss = sum(abs(v - c * t) for v, t in zip(vals, tgt)) / (c * sum(tgt))
        except (OverflowError, MemoryError): c, miss = 1, 9e9
        return (miss, size(e), c)
    P = [(rng.randint(1, CMAX), rnd(4)) for _ in range(pop)]
    for g in range(gens):
        P.sort(key=fit)
        if g % 10 == 0 or g == gens - 1:
            log.write(json.dumps(dict(problem=name, gen=g, best=show(P[0][1]), c=P[0][0], miss=fit(P[0])[0])) + '\n')
        surv = P[:pop // 2]; kids = []
        for _ in range(pop - len(surv)):
            c, e = rng.choice(surv); r = rng.random()
            if r < .2: c = rng.randint(1, CMAX)
            elif r < .5: e = cross(e, rng.choice(surv)[1])
            else: e = mut(e)
            kids.append((c, e))
        P = surv + kids
    P.sort(key=fit)
    exact = {}
    for c, e in P:
        f = fit((c, e))
        if f[0] == 0: exact.setdefault(show(e) + f'@{f[2]}', (f[2], e))
    return sorted(exact.values(), key=lambda g: (size(g[1]), g[0]))


def holdout_ok(name, c, e, lib):
    return all(ev(e, n, lib) == c * S(name, n) for n in HOLD_N)


# ---------------- Lean: premise file + generic proof search
def defs_src():
    out = ["set_option linter.unusedSimpArgs false\n"]
    for p in B.ORDER:
        out.append(f"def S_{p} : Nat → Nat\n  | 0 => 0\n  | n + 1 => S_{p} n + {B.PROBLEMS[p][1]()}\n")
    for p in B.ORDER:                                   # premise consistency: kernel value == substrate count
        out.append(f"example : S_{p} 6 = {S(p, 6)} := by decide")
    return '\n'.join(out) + '\n'

ALLDEFS = ', '.join(f'S_{p}' for p in B.ORDER)

def to_lean(e, x, lib):
    if e == 'n': return x
    if e == '1': return '1'
    if e[0] in lib: return f"({lib[e[0]]['c']} * S_{lib[e[0]]['problem']} {to_lean(e[1], x, lib)})"
    a = [to_lean(c, x, lib) for c in e[1:]]
    return f'({a[0]} + {a[1]})' if e[0] == '+' else f'({a[0]} * {a[1]})' if e[0] == '*' else f'({a[0]} * {a[0]})'

def subst(t, a):
    if t == 'n': return a
    if isinstance(t, str): return t
    return (t[0],) + tuple(subst(x, a) for x in t[1:])

def inline(e, lib):
    """mechanical rewrite: replace each library operator by its own (already inlined) closed form."""
    if isinstance(e, str): return e
    if e[0] in lib: return subst(lib[e[0]]['poly'], inline(e[1], lib))
    return (e[0],) + tuple(inline(x, lib) for x in e[1:])

def op_uses(e, lib):
    if isinstance(e, str): return []
    here = [(e[0], e[1])] if e[0] in lib else []
    return here + [u for x in e[1:] for u in op_uses(x, lib)]

VARIANTS = ['none', 'lib']

def closed_proof(variant, lib, name):
    """generic induction script for E_p: c * S_p n = closed form (no S on the right)."""
    hints = []
    if variant == 'lib':
        for v in lib.values():
            q = v['problem']; hints += [f"    have e_{q}0 := E_{q} k", f"    have e_{q}1 := E_{q} (k + 1)"]
    return ("  induction n with\n  | zero => first | decide | simp [" + ALLDEFS + "]\n  | succ k ih =>\n"
            + ''.join(h + '\n' for h in hints) + f"    simp only [S_{name}]\n    grind\n")

def own_form_proof(name, e, lib):
    """the organism's own statement (with library operators) follows from E_p and the operators' closed forms."""
    hs = [f"  have h0 := E_{name} n"]
    for i, (op, arg) in enumerate(op_uses(e, lib)):
        hs.append(f"  have h{i + 1} := E_{lib[op]['problem']} {to_lean(arg, 'n', lib)}")
    return '\n'.join(hs) + "\n  grind\n"

def lean_run(src, tag, outdir):
    f = outdir / f'{tag}.lean'; f.write_text(src, encoding='utf-8')
    t0 = time.time()
    try:
        p = subprocess.run([str(LEAN), str(f)], capture_output=True, text=True, encoding='utf-8', timeout=240)
        ok, log = p.returncode == 0, (p.stdout + p.stderr).strip()[:800]
    except subprocess.TimeoutExpired:
        ok, log = False, 'timeout'
    return ok, log, round(time.time() - t0, 1), hashlib.sha256(src.encode()).hexdigest()


def run(mode, seed, rounds=6, pop=200, gens=120):
    rng = random.Random(seed)
    outdir = HERE / 'g17_run' / f'{mode}_{seed}'; outdir.mkdir(parents=True, exist_ok=True)
    log = open(outdir / 'lineage.jsonl', 'w', encoding='utf-8')
    lib, proven_src = {}, []           # lib: op -> {expr, c, problem}; proven_src: accepted lemma texts in order
    status = {p: dict(status='UNKNOWN') for p in B.ORDER}
    lean_calls = 0
    for rnd_i in range(rounds):
        for p in B.ORDER:
            if status[p]['status'] == 'VERIFIED': continue
            use_lib = lib if mode == 'shared' else {}
            cands = evolve(p, use_lib, rng, pop, gens, log)[:3]
            for c, e in cands:
                if not holdout_ok(p, c, e, use_lib):
                    log.write(json.dumps(dict(problem=p, refuted_heldout=show(e), c=c)) + '\n'); continue
                if status[p]['status'] == 'UNKNOWN':
                    status[p] = dict(status='LIKELY', formula=show(e), c=c, round=rnd_i)
                base = defs_src() + '\n'.join(proven_src) + '\n'
                poly = inline(e, use_lib)
                est = f"{c} * S_{p} n = {to_lean(poly, 'n', {})}"
                lst = f"{c} * S_{p} n = {to_lean(e, 'n', use_lib)}"
                tried = []
                for v in VARIANTS:
                    if v != 'none' and not use_lib: break
                    e_src = f"theorem E_{p} (n : Nat) : {est} := by\n" + closed_proof(v, use_lib, p)
                    l_src = f"theorem L_{p} (n : Nat) : {lst} := by\n" + own_form_proof(p, e, use_lib)
                    ok, llog, sec, h = lean_run(base + e_src + '\n' + l_src, f'{p}_r{rnd_i}_{v}', outdir)
                    lean_calls += 1; tried.append(dict(variant=v, ok=ok, sec=sec, err=None if ok else llog[-400:]))
                    if ok:
                        neg = base + f"theorem E_{p} (n : Nat) : {est} + 1 := by\n" + closed_proof(v, use_lib, p)
                        nok, _, _, _ = lean_run(neg, f'{p}_r{rnd_i}_negative', outdir); lean_calls += 1
                        status[p] = dict(status='VERIFIED', formula=show(e), closed_form=show(poly), c=c, round=rnd_i,
                                         variant=v, proof_needed_library=(v != 'none'),
                                         uses_ops=sorted(uses(e) & set(use_lib)),
                                         lean_sha256=h, negative_rejected=not nok, tried=tried)
                        proven_src += [e_src, l_src]
                        if mode == 'shared':
                            lib[f'OP_{p}'] = dict(expr=e, c=c, problem=p, poly=poly)
                        break
                if status[p]['status'] == 'VERIFIED': break
                status[p]['lean_tried'] = tried
            log.flush()
        print(mode, seed, 'round', rnd_i, {p: s['status'][0] for p, s in status.items()}, flush=True)
    log.close()
    passed = [p for p in B.ORDER if status[p]['status'] in ('LIKELY', 'VERIFIED')]
    ver = [p for p in B.ORDER if status[p]['status'] == 'VERIFIED']
    res = dict(mode=mode, seed=seed, verified=len(ver), verified_list=ver, substrate_passed=len(passed),
               proof_rate=round(len(ver) / max(1, len(passed)), 3), lean_calls=lean_calls,
               negatives_all_rejected=all(status[p].get('negative_rejected', True) for p in ver),
               needed_library=[p for p in ver if status[p].get('proof_needed_library')],
               used_library_ops=[p for p in ver if status[p].get('uses_ops')], status=status,
               budget=dict(rounds=rounds, pop=pop, gens=gens))
    (HERE / 'g17_run' / f'{mode}_{seed}.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    return res


if __name__ == '__main__':
    r = run(sys.argv[1], int(sys.argv[2]))
    print(json.dumps({k: v for k, v in r.items() if k != 'status'}))
    for p, s in r['status'].items(): print(p, s['status'], s.get('formula'), s.get('c'), s.get('variant'))
