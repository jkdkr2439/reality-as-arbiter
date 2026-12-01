"""G10: premises -> evolutionary population in a math environment -> log -> filtered lemma chain -> Lean kernel."""
import os, shutil
import json, random, subprocess, hashlib
from pathlib import Path
HERE = Path(__file__).resolve().parent
LEAN = Path(os.environ.get('LEAN_PATH') or shutil.which('lean') or 'lean')   # Lean 4 executable
OUT = HERE / 'g10_run'; OUT.mkdir(exist_ok=True)

# ---------- premises -> substrate ----------
def odds_layout(n): return [2 * k + 1 for k in range(n)]          # rows 1, 3, ..., 2n-1
def substrate_count(n): return sum(odds_layout(n))                 # the substrate counts points (no formula given)

# ---------- organism grammar (its own operators; SQUARE invented in G6) ----------
LEAVES = ['n', '1']; OPS = {'+': 2, '*': 2, 'SQUARE': 1}
def rand_expr(rng, d):
    if d == 0 or rng.random() < .35: return rng.choice(LEAVES)
    op = rng.choice(list(OPS)); return (op,) + tuple(rand_expr(rng, d - 1) for _ in range(OPS[op]))
def ev(e, n):
    if e == 'n': return n
    if e == '1': return 1
    a = [ev(x, n) for x in e[1:]]
    return a[0] + a[1] if e[0] == '+' else a[0] * a[1] if e[0] == '*' else a[0] * a[0]
def size(e): return 1 if isinstance(e, str) else 1 + sum(size(x) for x in e[1:])
def show(e): return e if isinstance(e, str) else f"{e[0]}({', '.join(show(x) for x in e[1:])})"
def mutate(e, rng):
    if isinstance(e, str) or rng.random() < .3: return rand_expr(rng, 2)
    i = rng.randrange(1, len(e)); l = list(e); l[i] = mutate(e[i], rng); return tuple(l)

def fitness(e):
    miss = sum(abs(ev(e, n) - substrate_count(n)) for n in range(1, 9))
    return (miss, size(e))

def evolve(seed=10, pop=64, gens=30):
    rng = random.Random(seed); P = [rand_expr(rng, 3) for _ in range(pop)]
    log = open(OUT / 'evolution.jsonl', 'w', encoding='utf-8'); ids = {}
    for g in range(gens):
        P.sort(key=fitness)
        for rank, e in enumerate(P[:8]):
            log.write(json.dumps(dict(gen=g, rank=rank, expr=show(e), miss=fitness(e)[0], size=size(e))) + '\n')
        survivors = P[:pop // 2]
        children = [mutate(rng.choice(survivors), rng) for _ in range(pop - len(survivors))]
        for c in children: log.write(json.dumps(dict(gen=g, event='birth', expr=show(c))) + '\n')
        P = survivors + children
    log.close(); P.sort(key=fitness); return P

# ---------- sandbox: step relation from the log ----------
def step_holds(e, N=31):
    return all(ev(e, n) + (2 * n + 1) == ev(e, n + 1) for n in range(N)), ev(e, 0) == 0

def to_lean(e):
    if e == 'n': return 'n'
    if e == '1': return '1'
    a = [to_lean(x) for x in e[1:]]
    return f'({a[0]} + {a[1]})' if e[0] == '+' else f'({a[0]} * {a[1]})' if e[0] == '*' else f'({a[0]} * {a[0]})'

def lean_check(src, name):
    f = OUT / f'{name}.lean'; f.write_text(src, encoding='utf-8')
    p = subprocess.run([str(LEAN), str(f)], capture_output=True, text=True, encoding='utf-8', timeout=120)
    return p.returncode == 0, (p.stdout + p.stderr).strip(), hashlib.sha256(src.encode()).hexdigest()

if __name__ == '__main__':
    res = {}
    P = evolve()
    exact = [e for e in P if fitness(e)[0] == 0]
    res['population_exact_survivors'] = len(exact)
    best = min(exact, key=size) if exact else P[0]
    res['filtered_survivor'] = show(best)
    res['heldout_substrate_ok_9_30'] = all(ev(best, n) == substrate_count(n) for n in range(9, 31))
    step, base = step_holds(best); res['sandbox_step_relation_holds_0_30'] = step; res['base_case'] = base
    f = to_lean(best).replace('n', '{v}')
    fn = lambda v: f.format(v=v)
    lean = f"""-- premise: the layout of the first n odd rows, defined recursively (ODDS(n+1) = ODDS(n) + row 2n+1)
def oddsum : Nat → Nat
  | 0 => 0
  | n + 1 => oddsum n + (2 * n + 1)

-- base lemma (from the log: the survivor is 0 at n = 0)
theorem base_lemma : oddsum 0 = {fn('0')} := by simp [oddsum]

-- step lemma (from the sandbox: survivor(n) + new row = survivor(n+1))
theorem step_lemma (n : Nat) : {fn('n')} + (2 * n + 1) = {fn('(n + 1)')} := by grind

-- theorem: chain base + step by induction
theorem sum_of_odds (n : Nat) : oddsum n = {fn('n')} := by
  induction n with
  | zero => exact base_lemma
  | succ k ih => rw [oddsum, ih]; exact step_lemma k

-- the statement asked for: the first n odd numbers sum to n * n
theorem target (n : Nat) : oddsum n = n * n := by
  have h := sum_of_odds n; grind
"""
    ok, log, h = lean_check(lean, 'sum_of_odds')
    res['lean_accepted'] = ok; res['lean_log'] = log[:800]; res['lean_source_sha256'] = h
    # count log size
    res['log_lines'] = sum(1 for _ in open(OUT / 'evolution.jsonl', encoding='utf-8'))
    res['PASS'] = ok and res['heldout_substrate_ok_9_30'] and step and base
    print(json.dumps(res, indent=1, ensure_ascii=False))
    (HERE / 'g10_results.json').write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding='utf-8')
