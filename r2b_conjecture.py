"""R2b. Idea world -> reality. The sandbox takes expressions over sizes a, b, c and the constant 1, with two
spatial operators: x + y (put two point sets side by side) and x * y (stack x copies of a row of y points), and
'bends' them with rewrite moves to propose equalities it has never tested. The substrate builds both sides as point
sets and counts points (and compares shapes). A conjecture survives only if every test instance agrees.
Test strategies with the same budget (5 instances): all-twos, small (1..3), wide (1..9), adaptive (small then wide).
Oracle for scoring only (never shown to the organism): agreement on every instance in 1..12 for each variable."""
import json, random, itertools
from pathlib import Path

VARS = ('a', 'b', 'c')
rng = random.Random(7)

def rand_expr(d):
    if d == 0 or rng.random() < .3:
        return rng.choice(VARS + VARS + ('1',))
    return (rng.choice('+*'), rand_expr(d - 1), rand_expr(d - 1))

def show(e):
    return e if isinstance(e, str) else f'({show(e[1])}{e[0]}{show(e[2])})'

# ---- substrate: build point sets, count them ----
def build(e, env):
    """-> list of row lengths (a point layout)."""
    if e == '1': return [1]
    if isinstance(e, str): return [env[e]]
    op, x, y = e
    X, Y = build(x, env), build(y, env)
    if op == '+':                     # side by side: rows of y appended after rows of x
        return X + Y
    k = sum(X)                        # stack (count of x) copies of a row of (count of y) points
    return [sum(Y)] * k

def count(e, env):
    return sum(build(e, env))

def shape(e, env):
    rows = sorted(build(e, env), reverse=True); return tuple(rows)

# ---- sandbox bending moves (some sound, some not; the organism does not know which) ----
def moves(e):
    """yield (name, new_expr) for one rewrite at the root."""
    if isinstance(e, str):
        yield 'double', ('+', e, e)
        return
    op, x, y = e
    yield 'swap', (op, y, x)
    if not isinstance(x, str) and x[0] == op:
        yield 'regroup', (op, x[1], (op, x[2], y))
    if op == '*' and not isinstance(y, str) and y[0] == '+':
        yield 'distribute', ('+', ('*', x, y[1]), ('*', x, y[2]))
        yield 'distribute-half', ('+', ('*', x, y[1]), y[2])
    if op == '*' and not isinstance(x, str) and x[0] == '+' and x == y:
        yield 'square-sum-naive', ('+', ('*', x[1], x[1]), ('*', x[2], x[2]))
    if op == '*':
        yield 'times-as-plus', ('+', x, y)
    if op == '+':
        yield 'plus-as-times', ('*', x, y)
        if x == y: yield 'double-as-square', ('*', x, x)
    if op == '*' and y == '1': yield 'times-one', x
    if op == '+' and y == '1': yield 'drop-one', x
    if op == '*' and not isinstance(y, str) and y[0] == '*':
        yield 'nested-times-as-sum', ('+', ('*', x, y[1]), ('*', x, y[2]))

def all_moves(e, path=()):
    for name, new in moves(e):
        yield name, path, new
    if not isinstance(e, str):
        for i in (1, 2):
            for name, p, new in all_moves(e[i], path + (i,)):
                yield name, p, new

def replace(e, path, new):
    if not path: return new
    l = list(e); l[path[0]] = replace(e[path[0]], path[1:], new); return tuple(l)

def oracle_true(l, r):
    used = sorted(set(v for v in VARS if v in show(l) + show(r)))
    for vals in itertools.product(range(1, 13), repeat=len(used)):
        env = dict(zip(used, vals)); env.update({v: 1 for v in VARS if v not in env})
        if count(l, env) != count(r, env): return False
    return True

STRATS = {
    'all-twos': lambda i: {v: 2 for v in VARS},
    'small': lambda i: {v: rng.randint(1, 3) for v in VARS},
    'wide': lambda i: {v: rng.randint(1, 9) for v in VARS},
    'adaptive': lambda i: {v: (rng.randint(1, 3) if i < 2 else rng.randint(1, 9)) for v in VARS},
}

if __name__ == '__main__':
    conj = []
    seen = set()
    while len(conj) < 600:
        e = rand_expr(3)
        ms = list(all_moves(e))
        if not ms: continue
        name, path, new = rng.choice(ms)
        l, r = e, replace(e, path, new)
        key = (show(l), show(r))
        if key in seen or key[0] == key[1]: continue
        seen.add(key); conj.append((name, l, r, oracle_true(l, r)))
    res = {'n_conjectures': len(conj), 'true_by_oracle': sum(c[3] for c in conj)}
    per_move = {}
    for name, l, r, t in conj:
        d = per_move.setdefault(name, [0, 0]); d[0] += 1; d[1] += t
    res['per_move'] = {k: dict(proposed=v[0], true=v[1]) for k, v in sorted(per_move.items())}
    print('conjectures:', len(conj), 'true (oracle):', res['true_by_oracle'])
    print('per bending move (proposed / true):', {k: f'{v[0]}/{v[1]}' for k, v in sorted(per_move.items())})
    BUDGET = 5
    for sname, draw in STRATS.items():
        acc_false = acc_true = rej_true = 0; kill_tests = []; witnesses = []; shape_equal = 0
        for name, l, r, t in conj:
            ok = True
            for i in range(BUDGET):
                env = draw(i)
                if count(l, env) != count(r, env):
                    ok = False; kill_tests.append(i + 1)
                    if len(witnesses) < 3 and not t:
                        witnesses.append(dict(move=name, law=f'{show(l)} = {show(r)}', env=env,
                                              counts=[count(l, env), count(r, env)]))
                    break
            if ok and t: acc_true += 1
            if ok and not t:
                acc_false += 1
                if len(witnesses) < 6: witnesses.append(dict(ACCEPTED_FALSE=f'{show(l)} = {show(r)}', move=name))
            if ok and t:
                env = {v: rng.randint(2, 9) for v in VARS}; shape_equal += shape(l, env) == shape(r, env)
        nf = len(conj) - res['true_by_oracle']
        rec = dict(false_accepted=acc_false, false_total=nf, false_accept_rate=round(acc_false / nf, 4),
                   true_accepted=acc_true, mean_tests_to_kill=round(sum(kill_tests) / max(1, len(kill_tests)), 2),
                   accepted_true_with_same_shape=shape_equal, witnesses=witnesses)
        res[sname] = rec
        print(f'{sname:9s}: false accepted {acc_false}/{nf} ({rec["false_accept_rate"]:.1%}), true kept {acc_true}, '
              f'tests to kill {rec["mean_tests_to_kill"]}, kept laws with identical shape {shape_equal}/{acc_true}')
    print('examples:', json.dumps(res['all-twos']['witnesses'][:4], ensure_ascii=False))
    Path('results/r2b.json').write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding='utf-8')
