"""smodel engine: a premise -> a ledger entry. Truth stays with the substrate (counts) and the Lean kernel.

Premise format (JSON): {"name": "...", "blocks": ["(k+1)*(k+2)", "3*k-1"]}
  each block is the number of points it adds to layer k (k = 1, 2, ...), written with k, integers, + - * ^ ( ).
Optionally {"name": "...", "counts": [S(1), ..., S(14)]}: totals only (no formal premise) -> LIKELY at best.
Path per block: library (verified forms) -> trained proposer -> systematic enumeration (+ escalation).
"""
import ast, hashlib, json, math, os, re, sys, time
from pathlib import Path

PKG = Path(__file__).resolve().parent
ARCH = PKG.parent / 'architecture'
sys.path.insert(0, str(ARCH))
import p5_core as C                       # noqa: E402
import p5_data                           # noqa: E402
import p7_decomp as D                    # noqa: E402
from smodel import ext as X              # noqa: E402

LIB = PKG / 'weights' / 'library.json'
RUNS = PKG / 'runs'; RUNS.mkdir(exist_ok=True)


# ---------------- premises written as rules
class RuleError(ValueError): pass

_ALLOWED = (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Add, ast.Sub, ast.Mult, ast.Pow, ast.USub, ast.Constant,
            ast.Name, ast.Load)

def _compile(rule):
    src = rule.replace('^', '**')
    tree = ast.parse(src, mode='eval')
    for node in ast.walk(tree):
        if not isinstance(node, _ALLOWED): raise RuleError(f'not allowed in a rule: {type(node).__name__}')
        if isinstance(node, ast.Name) and node.id != 'k': raise RuleError(f'unknown name {node.id}')
        if isinstance(node, ast.Constant) and not isinstance(node.value, int): raise RuleError('integers only')
    return compile(tree, '<rule>', 'eval')

def canon(rule): return re.sub(r'\s+', '', rule)

def make_premise(spec, pid):
    if 'blocks' in spec:
        rules = [canon(r) for r in spec['blocks']]
        code = [_compile(r) for r in rules]
        for k in range(1, 15):
            for r, c in zip(rules, code):
                if eval(c, {'__builtins__': {}}, {'k': k}) < 0: raise RuleError(f'block {r} is negative at k={k}')
        return dict(id=pid, name=spec.get('name', f'premise {pid}'), rules=rules, _code=code)
    return dict(id=pid, name=spec.get('name', f'premise {pid}'), counts=list(spec['counts']))

def lean_of_rule(rule):
    return re.sub(r'\bk\b', '(n + 1)', rule.replace('**', '^'))


# the lab's substrate and Lean writer, extended to rule premises
_layer, _term = C.layer, C.lean_term
def _layer_any(prem, k):
    if 'rules' in prem: return sum(eval(c, {'__builtins__': {}}, {'k': k}) for c in prem['_code'])
    if 'counts' in prem:
        s = prem['counts']; return s[k - 1] - (s[k - 2] if k > 1 else 0)
    return _layer(prem, k)
def _term_any(prem):
    if 'rules' in prem: return ' + '.join(f'({lean_of_rule(r)})' for r in prem['rules'])
    return _term(prem)
C.layer, C.lean_term = _layer_any, _term_any
X.install(C)                              # G40: ITER_MUL in the evaluator, parser and Lean statement


# ---------------- G50 mismatch ledger: every refuted prediction, with the evidence that refuted it
MISMATCH = RUNS / 'mismatch.jsonl'
def mismatch(kind, evidence, **kw):
    if not evidence: return
    with open(MISMATCH, 'a', encoding='utf-8') as f:
        f.write(json.dumps(dict(kind=kind, evidence=evidence, t=round(time.time()), **kw)) + chr(10))


# ---------------- proposer and tables (loaded lazily)
_state = {}
def tables():
    if 'T' not in _state: _state['T'], _state['small'] = D.load_tables()
    return _state['T'], _state['small']

def ext_tables():
    if 'X' not in _state: _state['X'] = X.ext_tables(C)
    return _state['X']

def proposer():
    if 'm' not in _state:
        import torch
        import p5_model as M
        M.MAX_OUT = 44
        m = M.Proposer(); m.load_state_dict(torch.load(PKG / 'weights' / 'proposer.pt')['model']); m.eval()
        _state['m'], _state['M'], _state['torch'] = m, M, torch
    return _state['m'], _state['M'], _state['torch']

def propose(prem, K=128, seed=1):
    m, M, torch = proposer(); torch.manual_seed(seed)
    tgt = C.seq(prem, C.FIT_N); best = None
    cands = M.propose(m, tgt, K)
    for _, e in cands:
        miss, c = C.score(e, tgt)
        if miss == 0 and C.holdout_ok(prem, e, c) and (best is None or C.size(e) < C.size(best[1])): best = (c, e)
    return best, len(cands)


# ---------------- library of verified block forms
def load_library():
    import os
    if os.environ.get('SMODEL_NO_LIBRARY'): return {}
    if LIB.exists(): return json.loads(LIB.read_text())
    lib = {}                                       # seed from the lab's library (family keys -> rule strings)
    src = ARCH / 'p7_run' / 'block_library.json'
    if src.exists():
        for key, v in json.loads(src.read_text()).items():
            f, ps = key.split(':'); ps = tuple(int(x) for x in ps.split(','))
            lib[canon(C.FAMILIES[f][1](*ps).replace('K', 'k'))] = v
    LIB.write_text(json.dumps(lib, indent=0)); return lib


# ---------------- G56 structure store (Phase 12): matching by meaning, slots filled into a parametric form
def match_structure(layer, entry):
    if os.environ.get('SMODEL_NO_STRUCT'): return None
    from smodel import structure as ST
    store = ST.load_store()
    if not store: return None
    entry['cost']['structure_matches'] = entry['cost'].get('structure_matches', 0) + 1
    return ST.match(layer, store)


# ---------------- reporting helpers
def poly_text(e): return X.gtext(X.gexpand(e))


def block_spec(r): return dict(id=-1, rules=[r], _code=[_compile(r)])

def solve_block(r, lib, entry, depth=0, K=128, budget='default'):
    """(c, e, path) for one block, or None. The route depends on the block's substrate signature (G40)."""
    T, small = tables()
    b = block_spec(r)
    cls = X.classify(lambda k: C.layer(b, k), budget)        # G42: smallest class family that fits and predicts
    if depth == 0: entry.setdefault('signatures', []).append(cls[0])
    if r in lib: return lib[r]['c'], C.from_prefix(lib[r]['expr']), 'library'
    got = match_structure(lambda k: C.layer(b, k), entry)   # G56: stored structure, matched by the layer's meaning
    if got and C.holdout_ok(b, got[1], got[0]): return got[0], got[1], f'structure {got[2]}'
    if budget != 'default':                                  # G48 dC switch: larger family budget, class fit only
        entry['cost']['fits'] = entry['cost'].get('fits', 0) + 1
        got = X.class_fit(cls, lambda n: C.S(b, n), D.num, budget)
        return (got[0], got[1], f'fit(class, {budget})') if got and C.holdout_ok(b, got[1], got[0]) else None
    def fit():
        if os.environ.get('SMODEL_NO_FIT'): return None
        entry['cost']['fits'] = entry['cost'].get('fits', 0) + 1
        got = X.class_fit(cls, lambda n: C.S(b, n), D.num)
        if got and C.holdout_ok(b, got[1], got[0]): return got[0], got[1], 'fit(class)'
        mismatch('class_fit_refuted', block=r, cls=cls[0], evidence='no exact fit on n=0..7' if not got else 'substrate n=8..14 refuted the fit')
        return None
    if not cls[0].startswith('POLY ') or ' + ' in cls[0]:  # outside polynomial growth
        got = fit()
        if got: return got
        TX, sx = ext_tables()
        c, e, look = p5_data.search(TX, sx, b); entry['cost']['enumeration'] += look
        return (c, e, 'extended(ITER_MUL)') if e is not None else None
    best, n = propose(b, K); entry['cost']['model_samples'] += n
    if best: return best[0], best[1], 'model'
    mismatch('proposer_refuted', block=r, cls=cls[0], evidence=f'{n} samples, none passed substrate n=8..14')
    got = fit()
    if got: return got
    c, e, look = p5_data.search(T, small, b); entry['cost']['enumeration'] += look
    for big in (D.BIG7, D.BIG8):
        if e is None and big:
            c, e, look = p5_data.search(T, big(), b); entry['cost']['enumeration'] += look
    if e is not None: return c, e, 'enumeration'
    poly = X.rule_poly(r)                                  # G39: read the stuck block as its monomials
    if depth > 0 or not poly or (len(poly) == 1 and list(poly.values())[0] == 1): return None
    parts = []
    for d, a in sorted(poly.items()):
        u = solve_block(X.unit_rule(d), lib, entry, depth + 1)
        if u is None: return None
        parts.append((a, u[0], u[1]))
    L = 1
    for _, c, _ in parts: L = L * c // math.gcd(L, c)
    pos = neg = None
    for a, c, e in parts:
        w = abs(a) * L // c; t = e if w == 1 else ('*', D.num(w), e)
        if a > 0: pos = t if pos is None else ('+', pos, t)
        else: neg = t if neg is None else ('+', neg, t)
    if pos is None: return None
    e = pos if neg is None else ('INV_ADD', pos, neg)
    return (L, e, 'monomials') if C.holdout_ok(b, e, L) else None


def solve(spec, pid=0, lean=True, K=128, budget='default', proof='default'):
    t0 = time.time()
    prem = make_premise(spec, pid)
    entry = dict(name=prem['name'], input=spec, status='UNKNOWN', cost=dict(model_samples=0, enumeration=0))
    T, small = tables()
    lib = load_library()
    if 'counts' in prem:                                   # totals only: no formal premise, no proof possible
        best, n, route = None, 0, 'model'
        got = match_structure(lambda k: C.layer(prem, k), entry)
        if got and C.holdout_ok(prem, got[1], got[0]): best, route = got[:2], f'structure {got[2]}'
        if best is None:
            best, n = propose(prem, K); entry['cost']['model_samples'] += n
        if best is None and n:
            mismatch('proposer_refuted', counts=prem['counts'], evidence=f'{n} samples, none passed substrate n=8..14')
        if best is None and not os.environ.get('SMODEL_NO_FIT'):        # G53: the class fit on counts only
            cls = X.classify(lambda k: C.layer(prem, k)); entry['signatures'] = [cls[0]]
            got = X.class_fit(cls, lambda n: C.S(prem, n), D.num)
            if got and C.holdout_ok(prem, got[1], got[0]): best, route = got, 'fit(class)'
        if best is None:
            c, e, look = p5_data.search(T, small, prem); entry['cost']['enumeration'] += look
            best, route = ((c, e) if e is not None else None), 'enumeration'
        if best:
            c, e = best; entry['block_paths'] = [route]
            entry.update(status='LIKELY', claim=f'{c} * S(n) = {poly_text(e)}', formula=C.show(e), c=c,
                         evidence='substrate only: fit n=1..7, held-out n=8..14 (no formal premise was given, so no proof)')
        entry['seconds'] = round(time.time() - t0, 1); return entry
    sols, how = [], []
    for r in prem['rules']:
        got = solve_block(r, lib, entry, K=K, budget=budget)
        if got is None:
            entry.update(reason=f"no form found for block {r} (class {entry['signatures'][-1]})", block_paths=how + ['none'])
            entry['seconds'] = round(time.time() - t0, 1); return entry
        sols.append(got[:2]); how.append(got[2])
    c, e = D.combine(sols)
    if not C.holdout_ok(prem, e, c):
        entry.update(reason='combined form refuted by held-out counts', block_paths=how)
        entry['seconds'] = round(time.time() - t0, 1); return entry
    entry.update(status='LIKELY', claim=f'{c} * S(n) = {poly_text(e)}', c=c, formula=C.show(e), block_paths=how,
                 evidence='substrate: fit n=1..7, held-out n=8..14')
    if lean:
        tag = f'smodel_{pid}_{int(time.time())}'
        nonpoly = X.has_iter(e) or any(X.rule_poly(r) is None for r in prem['rules'])
        C.PROOF = C._proof_iter if nonpoly else C._proof_poly
        if proof != 'default': C.PROOF = C._proof_alt          # G48 dP switch: alternative proof shape
        acc, h, log = C.lean_batch([(prem, c, e)], tag)
        neg, _, _ = C.lean_batch([(prem, c, e)], tag + '_neg', negative=True)
        lean_file = C.HERE / 'p5_run' / f'{tag}.lean'
        if acc.get(pid) and not neg.get(pid):
            entry.update(status='VERIFIED', evidence='Lean 4 kernel accepted (axiom check, no sorry); negative control (+1) rejected',
                         lean_file=str(lean_file), lean_sha256=h)
            for r, (bc, be), p in zip(prem['rules'], sols, how):
                if p != 'library': lib.setdefault(r, dict(c=bc, expr=C.prefix(be), path=p))
            if not __import__('os').environ.get('SMODEL_NO_LIBRARY'): LIB.write_text(json.dumps(lib, indent=0))
        else:
            entry['lean_note'] = 'kernel did not accept the generic induction proof; claim stays LIKELY'
            mismatch('kernel_rejected', premise=prem.get('rules'), claim=entry['claim'], evidence=f'lean file {lean_file}')
            entry['lean_file'] = str(lean_file)
    entry['seconds'] = round(time.time() - t0, 1)
    return entry


def render(entry):
    head = f"{entry['status']:8s}  {entry['name']}"
    if entry.get('claim'): head += f"\n          {entry['claim']}   (S(n) = total points of layers 1..n)"
    if entry.get('signatures'): head += '\n          reader: block classes ' + ', '.join(entry['signatures'])
    if entry.get('block_paths'): head += f"\n          blocks solved by: {', '.join(entry['block_paths'])}"
    if entry.get('evidence'): head += f"\n          evidence: {entry['evidence']}"
    if entry.get('lean_sha256'): head += f"\n          lean: {entry['lean_file']}  sha256 {entry['lean_sha256'][:16]}..."
    if entry.get('reason'): head += f"\n          reason: {entry['reason']}"
    if entry.get('boundary'):
        head += (f"\n          boundary: {entry['boundary']} ({entry['boundary_signal']}); "
                 f"switch {entry['switch']}: {entry['status_before_switch']} -> {entry['status']}")
    return head + f"\n          cost: {entry['cost']['model_samples']} model samples, {entry['cost']['enumeration']} enumeration lookups, {entry['seconds']} s"
