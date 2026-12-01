"""R2a. Compression -> abstraction. Language starts as `1 + ;` ('+' joins points in a row, ';' stacks rows, '+' binds
tighter). The organism may add library entries; each is paid once (MDL). Arms restrict what may be added:
  B0 nothing; B1 named constants (rows or blocks); B2 + times-k functions F_k (join or stack);
  B3 + REP(k, X) (generic 'repeat k times', available only after >= 2 F_k of the same operator were kept).
Every chosen encoding is printed as tokens and re-checked by an independent decoder against the real grid."""
import json, functools, random
from pathlib import Path
from substrate import grid, configs

IN, OOD = configs(1, 8), configs(1, 12, True)

class Lib:
    def __init__(s):
        s.num = {}      # n -> name        (row constant)
        s.blk = {}      # (r,c) -> name    (block constant)
        s.f = set()     # ('join'|'stack', k)
        s.rep = set()   # 'join'|'stack'
    def cost(s):
        c = 0
        for n in s.num: c += 1 + U(n)
        for (r, k) in s.blk: c += 1 + r * U(k) + r - 1
        for (op, k) in s.f: c += 1 + 2 * k - 1
        c += 5 * len(s.rep)
        return c
    def key(s):
        return (tuple(sorted(s.num)), tuple(sorted(s.blk)), tuple(sorted(s.f)), tuple(sorted(s.rep)))

def U(n):
    return 2 * n - 1

def solver(lib):
    @functools.lru_cache(None)
    def num(n):  # cheapest single-row expression of length n -> (cost, tokens)
        best = (U(n), ' + '.join(['1'] * n).split(' '))
        if n in lib.num: best = min(best, (1, [lib.num[n]]))
        for a in range(1, n // 2 + 1):
            ca, ta = num(a); cb, tb = num(n - a)
            best = min(best, (ca + 1 + cb, ta + ['+'] + tb))
        for k in range(2, n + 1):
            if n % k: continue
            if ('join', k) in lib.f:
                c, t = num(n // k); best = min(best, (3 + c, [f'J{k}', '['] + t + [']']))
            if 'join' in lib.rep and k < n:
                ck, tk = num(k); c, t = num(n // k)
                best = min(best, (4 + ck + c, ['RJ', '['] + tk + [','] + t + [']']))
        return best
    @functools.lru_cache(None)
    def blk(r, c):  # r stacked rows of length c
        cr, tr = num(c)
        best = (r * cr + r - 1, sum(([';'] + tr for _ in range(r - 1)), list(tr)))
        if (r, c) in lib.blk: best = min(best, (1, [lib.blk[(r, c)]]))
        for a in range(1, r // 2 + 1):
            ca, ta = blk(a, c); cb, tb = blk(r - a, c)
            best = min(best, (ca + 1 + cb, ta + [';'] + tb))
        for k in range(2, r + 1):
            if r % k: continue
            if ('stack', k) in lib.f:
                cc, t = blk(r // k, c); best = min(best, (3 + cc, [f'S{k}', '['] + t + [']']))
            if 'stack' in lib.rep:
                ck, tk = num(k); cc, t = blk(r // k, c)
                best = min(best, (4 + ck + cc, ['RS', '['] + tk + [','] + t + [']']))
        return best
    def task(r, c, q):
        cb, tb = blk(r, c)
        if q:
            cq, tq = num(q); return cb + 1 + cq, tb + [';'] + tq
        return cb, tb
    task.num, task.blk = num, blk
    return task

# ---------- independent decoder (the substrate's reading) ----------
def decode(toks, lib):
    names = {v: ('num', n) for n, v in lib.num.items()}
    names.update({v: ('blk', rc) for rc, v in lib.blk.items()})
    pos = [0]
    def peek(): return toks[pos[0]] if pos[0] < len(toks) else None
    def eat(t):
        assert peek() == t, (t, peek(), pos[0]); pos[0] += 1
    def atom():  # returns list of rows
        t = peek()
        if t == '1': eat('1'); return [1]
        if t in names:
            eat(t); kind, v = names[t]
            return [v] if kind == 'num' else [v[1]] * v[0]
        if t and t[0] in 'JS' and t[1:].isdigit():
            eat(t); eat('['); x = stack(); eat(']'); k = int(t[1:])
            return [sum(x)] if t[0] == 'J' and len(x) == 1 and k * 0 == 0 and False else (_rep(t[0], k, x))
        if t in ('RJ', 'RS'):
            eat(t); eat('['); kx = stack(); eat(','); x = stack(); eat(']')
            assert len(kx) == 1; return _rep(t[1], kx[0], x)
        raise AssertionError(f'bad token {t}')
    def _rep(op, k, x):
        if op == 'J':
            assert len(x) == 1; return [x[0] * 1 * k] if False else [sum([x[0]] * k)]
        return x * k
    def join():
        x = atom()
        while peek() == '+':
            eat('+'); y = atom(); assert len(x) == 1 and len(y) == 1; x = [x[0] + y[0]]
        return x
    def stack():
        x = join()
        while peek() == ';':
            eat(';'); x = x + join()
        return x
    rows = stack(); assert pos[0] == len(toks); return rows

def substrate_check(toks, lib, r, c, q):
    g = grid(r, c, q, offset=(0, 0))
    real = [int(v) for v in g.sum(1) if v]
    try:
        built = decode(toks, lib)
    except AssertionError as e:
        return False, f'unreadable: {e}'
    if built == real: return True, ''
    if len(built) != len(real): return False, f'row count {len(built)} vs {len(real)}'
    i = next(i for i in range(len(real)) if built[i] != real[i]); return False, f'row {i}: {built[i]} vs {real[i]}'

def total(lib, tasks):
    t = solver(lib); return lib.cost() + sum(t(*x)[0] for x in tasks)

def learn(arm, tasks):
    lib = Lib(); log = []
    cur = total(lib, tasks); nid = [0]
    while True:
        cands = []
        if arm >= 1:
            for n in range(2, 9):
                if n not in lib.num: cands.append(('num', n))
            for r in range(2, 9):
                for c in range(1, 9):
                    if (r, c) not in lib.blk: cands.append(('blk', (r, c)))
        if arm >= 2:
            for op in ('join', 'stack'):
                for k in range(2, 9):
                    if (op, k) not in lib.f: cands.append(('f', (op, k)))
        if arm >= 3:
            for op in ('join', 'stack'):
                if op not in lib.rep and sum(1 for o, _ in lib.f if o == op) >= 2: cands.append(('rep', op))
        best = None
        for kind, v in cands:
            L = Lib(); L.num, L.blk, L.f, L.rep = dict(lib.num), dict(lib.blk), set(lib.f), set(lib.rep)
            if kind == 'num': L.num[v] = f'N{v}'
            elif kind == 'blk': L.blk[v] = f'B{v[0]}x{v[1]}'
            elif kind == 'f': L.f.add(v)
            else: L.rep.add(v)
            tt = total(L, tasks)
            if best is None or tt < best[0]: best = (tt, kind, v, L)
        if best is None or best[0] >= cur: break
        log.append(dict(added=f'{best[1]} {best[2]}', total=best[0], saved=cur - best[0])); cur, lib = best[0], best[3]
    return lib, cur, log

if __name__ == '__main__':
    res = {}
    unit_in = sum(total(Lib(), [x]) for x in IN)
    for arm in range(4):
        lib, tot, log = learn(arm, IN)
        t = solver(lib)
        ok_in = [substrate_check(t(*x)[1], lib, *x) for x in IN]
        ok_out = [substrate_check(t(*x)[1], lib, *x) for x in OOD]
        out_cost = sum(t(*x)[0] for x in OOD); unit_out = sum(total(Lib(), [x]) for x in OOD)
        fails = [(x, m) for x, (o, m) in zip(OOD, ok_out) if not o][:3]
        ex = {str(x): ' '.join(t(*x)[1]) for x in [(3, 3, 0), (3, 3, 1), (8, 7, 5), (12, 11, 3)]}
        res[f'B{arm}'] = dict(library=dict(num=sorted(lib.num), blk=sorted(lib.blk), f=sorted(lib.f), rep=sorted(lib.rep)),
                              library_cost=lib.cost(), total_in=tot, unit_in=unit_in,
                              substrate_pass_in=sum(o for o, _ in ok_in) / len(IN),
                              out_cost=out_cost, unit_out=unit_out, out_vs_unit=round(out_cost / unit_out, 3),
                              substrate_pass_out=sum(o for o, _ in ok_out) / len(OOD), out_failures=fails,
                              examples=ex, learning_log=log)
        r = res[f'B{arm}']
        print(f'B{arm}: total IN {tot} (unit {unit_in}); library cost {lib.cost()}; OUT cost {out_cost} = {r["out_vs_unit"]} of unit;'
              f' substrate pass IN {r["substrate_pass_in"]:.3f} OUT {r["substrate_pass_out"]:.3f}')
        print('   library:', r['library'])
        print('   examples:', ex)
    Path('results').mkdir(exist_ok=True)
    Path('results/r2a.json').write_text(json.dumps(res, indent=1, default=str), encoding='utf-8')
