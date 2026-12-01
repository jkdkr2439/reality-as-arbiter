"""Anchor: substrate, symbol table, decoder (the only judge), teacher labels."""
import random
import numpy as np

H = W = 16
TOK = ['<pad>', '<bos>', '<eos>', '1', '+', '*', '(', ')']
T2I = {t: i for i, t in enumerate(TOK)}

def grid(r, c, q, rng=None, offset=None):
    """r full rows of c points, then q points in row r (q < c); random offset if rng given."""
    hh = r + (1 if q else 0)
    if offset is None:
        oy = rng.randint(0, H - hh) if rng else 0
        ox = rng.randint(0, W - c) if rng else 0
    else:
        oy, ox = offset
    g = np.zeros((H, W), np.int64)
    g[oy:oy + r, ox:ox + c] = 1
    if q:
        g[oy + r, ox:ox + q] = 1
    return g

# minimal expressions over {1,+,*} (integer complexity), as token lists
_best = {1: ['1']}
def E(n):
    if n in _best:
        return _best[n]
    cand = []
    for a in range(1, n // 2 + 1):
        cand.append(E(a) + ['+'] + E(n - a))
    for a in range(2, int(n ** .5) + 1):
        if n % a == 0:
            cand.append(['('] + E(a) + [')', '*', '('] + E(n // a) + [')'])
    _best[n] = min(cand, key=len)
    return _best[n]

def teacher(r, c, q):
    t = ['('] + E(r) + [')', '*', '('] + E(c) + [')']
    if q:
        t += ['+'] + E(q)
    return t

# ---- decoder ----
class Bad(Exception):
    pass

def _parse(toks):
    pos = [0]
    def peek():
        return toks[pos[0]] if pos[0] < len(toks) else None
    def eat(t):
        if peek() != t:
            raise Bad(f'expected {t}')
        pos[0] += 1
    def atom():
        if peek() == '1':
            eat('1'); return ('1',)
        if peek() == '(':
            eat('('); e = expr(); eat(')'); return e
        raise Bad('atom')
    def term():
        a = atom()
        while peek() == '*':
            eat('*'); a = ('*', a, atom())
        return a
    def expr():
        a = term()
        while peek() == '+':
            eat('+'); a = ('+', a, term())
        return a
    tree = expr()
    if pos[0] != len(toks):
        raise Bad('trailing')
    return tree

def value(tree):
    if tree[0] == '1':
        return 1
    a, b = value(tree[1]), value(tree[2])
    return a + b if tree[0] == '+' else a * b

def decode(toks):
    """-> (count, layout (r,c,q) or None). Layout read only for the form (A)*(B) [+ Q]."""
    tree = _parse(toks)
    n = value(tree)
    # flatten the top-level sum: first term must be a product (the block), the rest is the remainder row
    terms, t = [], tree
    while t[0] == '+':
        terms.append(t[2]); t = t[1]
    terms.append(t); terms.reverse()
    lay = None
    if terms[0][0] == '*':
        lay = (value(terms[0][1]), value(terms[0][2]), sum(value(x) for x in terms[1:]))
    return n, lay

def check(toks, r, c, q):
    """anchor verdict: count_ok, layout_ok (layout must rebuild the same substrate shape)."""
    try:
        n, lay = decode(toks)
    except (Bad, RecursionError):
        return False, False
    return n == r * c + q, lay == (r, c, q)

def configs(lo, hi, need_out=False):
    out = []
    for r in range(1, hi + 1):
        for c in range(1, hi + 1):
            for q in range(0, c):
                if r + (1 if q else 0) > H:
                    continue
                isout = max(r, c) > 8
                if (need_out and isout) or (not need_out and not isout and max(r, c) >= lo):
                    out.append((r, c, q))
    return out
