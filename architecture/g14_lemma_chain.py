"""G14: a proof that needs an intermediate lemma discovered by an earlier population and kept in the library."""
import os, shutil
import json, random, subprocess, hashlib
from pathlib import Path
HERE = Path(__file__).resolve().parent
LEAN = Path(os.environ.get('LEAN_PATH') or shutil.which('lean') or 'lean')   # Lean 4 executable
OUT = HERE / 'g14_run'; OUT.mkdir(exist_ok=True)

# ---------- premises -> substrate counts (points are counted, no formulas) ----------
def staircase(n): return [k for k in range(1, n + 1)]                         # rows 1..n
def count_two_staircases(n): return 2 * sum(staircase(n))
def cube_layers(n): return [[k] * (k * k) for k in range(1, n + 1)]          # layer k: k*k rows of k points
def count_four_cubes(n): return 4 * sum(sum(layer) for layer in cube_layers(n))

# ---------- organism grammar ----------
def ev(e, n, lib):
    if e == 'n': return n
    if e == '1': return 1
    if e[0] in lib: return ev(lib[e[0]], ev(e[1], n, lib), lib)
    a = [ev(x, n, lib) for x in e[1:]]
    return a[0] + a[1] if e[0] == '+' else a[0] * a[1] if e[0] == '*' else a[0] * a[0]
def size(e): return 1 if isinstance(e, str) else 1 + sum(size(x) for x in e[1:])
def show(e): return e if isinstance(e, str) else f"{e[0]}({', '.join(show(x) for x in e[1:])})"

def evolve(target, ops, lib, seed, tag, pop=96, gens=60):
    rng = random.Random(seed)
    def rnd(d):
        if d == 0 or rng.random() < .3: return rng.choice(['n', '1'])
        op = rng.choice(list(ops)); return (op,) + tuple(rnd(d - 1) for _ in range(ops[op]))
    def mut(e):
        if isinstance(e, str) or rng.random() < .3: return rnd(3)
        i = rng.randrange(1, len(e)); l = list(e); l[i] = mut(e[i]); return tuple(l)
    def fit(e): return (sum(abs(ev(e, n, lib) - target(n)) for n in range(1, 8)), size(e))
    P = [rnd(4) for _ in range(pop)]
    with open(OUT / f'{tag}_evolution.jsonl', 'w', encoding='utf-8') as log:
        for g in range(gens):
            P.sort(key=fit)
            for r, e in enumerate(P[:6]): log.write(json.dumps(dict(gen=g, rank=r, expr=show(e), miss=fit(e)[0])) + '\n')
            surv = P[:pop // 2]; kids = [mut(rng.choice(surv)) for _ in range(pop - len(surv))]
            for k in kids: log.write(json.dumps(dict(gen=g, event='birth', expr=show(k))) + '\n')
            P = surv + kids
    P.sort(key=fit)
    exact = [e for e in P if fit(e)[0] == 0]
    return (min(exact, key=size) if exact else None), len(exact)

def to_lean(e, x):
    if e == 'n': return x
    if e == '1': return '1'
    if e[0] == 'TRI2': return f'(2 * trisum {to_lean(e[1], x)})'
    a = [to_lean(c, x) for c in e[1:]]
    return f'({a[0]} + {a[1]})' if e[0] == '+' else f'({a[0]} * {a[1]})' if e[0] == '*' else f'({a[0]} * {a[0]})'

def lean_check(src, name):
    f = OUT / f'{name}.lean'; f.write_text(src, encoding='utf-8')
    p = subprocess.run([str(LEAN), str(f)], capture_output=True, text=True, encoding='utf-8', timeout=180)
    return p.returncode == 0, (p.stdout + p.stderr).strip()[:1500], hashlib.sha256(src.encode()).hexdigest()

if __name__ == '__main__':
    res = {}
    base_ops = {'+': 2, '*': 2, 'SQUARE': 1}
    fA, nA = evolve(count_two_staircases, base_ops, {}, 21, 'A')
    res['A_survivor'] = show(fA) if fA else None; res['A_exact'] = nA
    res['A_heldout_ok'] = fA is not None and all(ev(fA, n, {}) == count_two_staircases(n) for n in range(8, 31))
    res['A_step_ok'] = fA is not None and all(ev(fA, n, {}) + 2 * (n + 1) == ev(fA, n + 1, {}) for n in range(0, 31)) and ev(fA, 0, {}) == 0
    lib = {'TRI2': fA}                                   # library: A's discovery becomes an operator for later problems
    fB, nB = evolve(count_four_cubes, dict(base_ops, TRI2=1), lib, 22, 'B')
    res['B_survivor'] = show(fB) if fB else None; res['B_exact'] = nB
    res['B_uses_library_operator'] = fB is not None and 'TRI2' in show(fB)
    res['B_heldout_ok'] = fB is not None and all(ev(fB, n, lib) == count_four_cubes(n) for n in range(8, 31))
    res['B_step_ok'] = fB is not None and all(ev(fB, n, lib) + 4 * (n + 1) ** 3 == ev(fB, n + 1, lib) for n in range(0, 31))
    if fA and fB:
        A = lambda x: to_lean(fA, x); Bx = lambda x: to_lean(fB, x)
        src = f"""def trisum : Nat → Nat
  | 0 => 0
  | n + 1 => trisum n + (n + 1)

def cubesum : Nat → Nat
  | 0 => 0
  | n + 1 => cubesum n + (n + 1) * (n + 1) * (n + 1)

-- lemma from population A (staircases)
theorem tri_lemma (n : Nat) : 2 * trisum n = {A('n')} := by
  induction n with
  | zero => simp [trisum]
  | succ k ih => simp only [trisum]; grind

-- lemma from population B (cubes), stated with A's operator; its proof needs tri_lemma
theorem cube_lemma (n : Nat) : 4 * cubesum n = {Bx('n')} := by
  induction n with
  | zero => simp [cubesum, trisum]
  | succ k ih =>
    have t := tri_lemma k
    simp only [cubesum, trisum]
    grind

theorem target (n : Nat) : 4 * cubesum n = (n * (n + 1)) * (n * (n + 1)) := by
  have h1 := cube_lemma n
  have h2 := tri_lemma n
  grind
"""
        ok, log, h = lean_check(src, 'cubes')
        res['lean_accepted'] = ok; res['lean_log'] = log; res['lean_sha256'] = h
        neg = src.replace('theorem target (n : Nat) : 4 * cubesum n = (n * (n + 1)) * (n * (n + 1))',
                          'theorem target (n : Nat) : 4 * cubesum n = (n * (n + 1)) * (n * (n + 1)) + 1')
        nok, nlog, _ = lean_check(neg, 'cubes_negative')
        res['negative_control_rejected'] = not nok
        # does cube_lemma really depend on tri_lemma? remove the hint and see
        nohint = src.replace('    have t := tri_lemma k\n', '')
        hok, hlog, _ = lean_check(nohint, 'cubes_without_tri_lemma')
        res['cube_lemma_without_tri_lemma_accepted'] = hok
    res['PASS'] = bool(res.get('lean_accepted') and res.get('negative_control_rejected') and res['A_heldout_ok'] and res['B_heldout_ok']
                       and res['A_step_ok'] and res['B_step_ok'] and res['B_uses_library_operator'])
    print(json.dumps({k: v for k, v in res.items() if k != 'lean_log'}, indent=1)); print('lean log:', res.get('lean_log', '')[:600])
    (HERE / 'g14_results.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
