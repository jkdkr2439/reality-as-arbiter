"""Phase 11 (G52): an environment that produces the proposer's mismatches, and retraining on them.
  python -m smodel.envlearn env            # 600 environment blocks (seed 20) + 200 fresh blocks (seed 21)
  python -m smodel.envlearn mine           # current proposer on the environment; misses solved by class fit + Lean
  python -m smodel.envlearn train <segments> <minutes>
  python -m smodel.envlearn eval           # proposer alone on the fresh blocks: current vs retrained"""
import json, os, random, sys, time
from pathlib import Path
os.environ['SMODEL_NO_LIBRARY'] = '1'
from smodel.engine import C, X, D, PKG, block_spec, ARCH
from smodel import engine as E

OUT = PKG / 'runs' / 'env'; OUT.mkdir(exist_ok=True)
EXTRA = OUT / 'extra_g52.jsonl'


def gen(seed, n, exclude):
    rng, out, seen = random.Random(seed), [], set(exclude); tries = 0
    while len(out) < n:
        tries += 1
        if tries > 10 ** 6: raise RuntimeError(f'generator exhausted at {len(out)} of {n}')
        if rng.random() < .5:                                       # seen families, wider parameters
            f = rng.choice(C.SEEN)
            ps = {'lin': (rng.randint(1, 12), rng.randint(0, 12)), 'linneg': (lambda a: (a, rng.randint(1, a - 1)))(rng.randint(2, 12)),
                  'quad': tuple(sorted((rng.randint(0, 10), rng.randint(0, 10)))), 'quadc': (rng.randint(1, 9), rng.randint(0, 12)),
                  'cubic': tuple(sorted((rng.randint(0, 8), rng.randint(0, 8))))}[f]
            r = C.FAMILIES[f][1](*ps).replace('K', 'k')
        else:                                                       # products of 4-5 linear factors
            fs = [f'(k+{rng.randint(0, 6)})' for _ in range(rng.choice([4, 5]))]
            r = '*'.join(sorted(fs)).replace('(k+0)', 'k')
        r = E.canon(r)
        if r in seen: continue
        seen.add(r); out.append(r)
    return out

def heldout_blocks():
    sys.path.insert(0, str(ARCH)); from p5_data import load_premises
    P = load_premises()
    return {E.canon(C.FAMILIES[f][1](*ps).replace('K', 'k')) for s in ('heldout', 'unseen') for p in P[s] for f, ps in p['terms']}


def horner(c_e):
    """shorter training target for a POLY sum with non-negative coefficients: n*(a1 + n*(a2 + ...))."""
    c, e = c_e
    q = X.gexpand(e)
    if any(b != 1 for _, b in q) or any(v < 0 for v in q.values()) or q.get((0, 1)): return c, e
    deg = max(d for d, _ in q); t = None
    for d in range(deg, 0, -1):
        a = q.get((d, 1), 0)
        t = (D.num(a) if a else None) if t is None else (('*', 'n', t) if not a else ('+', D.num(a), ('*', 'n', t)))
    return c, ('*', 'n', t)

def load_model(path):
    import torch
    m, M, _ = E.proposer(); sd = torch.load(path)['model']
    M.MAX_OUT = sd['pout'].shape[0]                                 # 44 for the packaged proposer, 112 after Phase 11b
    m2 = M.Proposer(); m2.load_state_dict(sd); m2.eval(); return m2

def gen_products(seed, n, exclude):
    rng, out, seen = random.Random(seed), [], set(exclude); tries = 0
    while len(out) < n:
        tries += 1
        if tries > 10 ** 6: raise RuntimeError(f'generator exhausted at {len(out)} of {n}')
        r = E.canon('*'.join(sorted(f'(k+{rng.randint(0, 9)})' for _ in range(rng.choice([4, 5])))).replace('(k+0)', 'k'))
        if r in seen: continue
        seen.add(r); out.append(r)
    return out

def close(rules, id_base, tag, max_out):
    """class fit + Lean on blocks the proposer missed; returns training rows and counts (receipt-only)."""
    import p5_model as M
    M.MAX_OUT = max_out
    items, meta = [], []
    for i, r in enumerate(rules):
        b = dict(block_spec(r), id=id_base + i); cls = X.classify(lambda k: C.layer(b, k))
        got = X.class_fit(cls, lambda n: C.S(b, n), D.num)
        if not got or not C.holdout_ok(b, got[1], got[0]):
            E.mismatch('class_fit_refuted', block=r, cls=cls[0], evidence=f'environment {tag}'); continue
        E.mismatch('proposer_refuted', block=r, cls=cls[0], evidence=f'environment {tag}: 128 samples, none passed substrate n=8..14')
        items.append((b, got[0], got[1])); meta.append((r, cls[0]))
    C.PROOF = C._proof_poly; acc = {}
    for j in range(0, len(items), 100):
        a, h, _ = C.lean_batch(items[j:j + 100], f'{tag}_{j}'); acc.update(a)
    rows, too_long = [], 0
    for (b, c, e), (r, cls) in zip(items, meta):
        if not acc.get(b['id']):
            E.mismatch('kernel_rejected', block=r, evidence=f'environment {tag}, generic proof'); continue
        c2, e2 = horner((c, e))
        if not C.holdout_ok(b, e2, c2): c2, e2 = c, e
        if c2 > C.CMAX or M.enc_out(c2, C.prefix(e2)) is None: too_long += 1; continue
        rows.append(dict(id=b['id'], rule=r, cls=cls, c=c2, expr=C.prefix(e2), seq=C.seq(b, C.FIT_N)))
    return rows, dict(class_fit=len(items), lean_accepted=sum(acc.values()), too_long=too_long, new_examples=len(rows))

def probe(model, rules, K=128, seed=1):
    import torch
    _, M, _ = E.proposer(); out = {}
    for r in rules:
        b = block_spec(r); torch.manual_seed(seed); tgt = C.seq(b, C.FIT_N); ok = False
        for _, e in M.propose(model, tgt, K):
            miss, c = C.score(e, tgt)
            if miss == 0 and C.holdout_ok(b, e, c): ok = True; break
        out[r] = ok
    return out


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'env':
        ex = heldout_blocks()
        env = gen(20, 600, ex); fresh = gen(21, 200, ex | set(env))
        (OUT / 'blocks.json').write_text(json.dumps(dict(env=env, fresh=fresh, excluded=len(ex))))
        print('env', len(env), 'fresh', len(fresh), 'excluded held-out/unseen blocks', len(ex))
    elif cmd == 'mine':
        B = json.loads((OUT / 'blocks.json').read_text())
        cur = load_model(PKG / 'weights' / 'proposer.pt')
        t = time.time(); hit = probe(cur, B['env']); print('current proposer on env', sum(hit.values()), '/', len(hit), round(time.time() - t), 's', flush=True)
        miss = [r for r in B['env'] if not hit[r]]
        items, meta = [], []
        for i, r in enumerate(miss):
            b = dict(block_spec(r), id=20000 + i); cls = X.classify(lambda k: C.layer(b, k))
            got = X.class_fit(cls, lambda n: C.S(b, n), D.num)
            if not got or not C.holdout_ok(b, got[1], got[0]):
                E.mismatch('class_fit_refuted', block=r, cls=cls[0], evidence='environment mining'); continue
            E.mismatch('proposer_refuted', block=r, cls=cls[0], evidence='environment: 128 samples, none passed substrate n=8..14')
            items.append((b, got[0], got[1])); meta.append((r, cls[0]))
        C.PROOF = C._proof_poly; acc = {}
        for j in range(0, len(items), 100):
            a, h, _ = C.lean_batch(items[j:j + 100], f'g52_env_{j}'); acc.update(a)
        rows, too_long = [], 0
        import p5_model as M
        for (b, c, e), (r, cls) in zip(items, meta):
            if not acc.get(b['id']):
                E.mismatch('kernel_rejected', block=r, evidence='environment mining, generic proof'); continue
            c2, e2 = horner((c, e))
            if not C.holdout_ok(b, e2, c2): c2, e2 = c, e
            if c2 > C.CMAX or M.enc_out(c2, C.prefix(e2)) is None: too_long += 1; continue
            rows.append(dict(id=b['id'], rule=r, cls=cls, c=c2, expr=C.prefix(e2), seq=C.seq(b, C.FIT_N)))
        g37 = (ARCH / 'p7_run' / 'extra_train.jsonl').read_text()
        EXTRA.write_text(g37 + ''.join(json.dumps(r) + '\n' for r in rows))
        res = dict(env=len(B['env']), proposer_hits=sum(hit.values()), misses=len(miss), class_fit=len(items),
                   lean_accepted=sum(acc.values()), too_long=too_long, new_examples=len(rows))
        (OUT / 'mine.json').write_text(json.dumps(res, indent=1)); print(res)
    elif cmd == 'train':
        import torch, p5_model as M
        M.MAX_OUT = 44; M.CKPT = OUT / 'proposer_g52.pt'
        if not M.CKPT.exists():                                    # packaged weights carry no optimizer state: start a fresh one
            ck = torch.load(PKG / 'weights' / 'proposer.pt'); m = M.Proposer(); m.load_state_dict(ck['model'])
            ck.setdefault('opt', torch.optim.AdamW(m.parameters(), 3e-4, weight_decay=.01).state_dict()); ck.setdefault('step', 0)
            torch.save(ck, M.CKPT)
        M.cycle('g52', int(sys.argv[2]), float(sys.argv[3]), EXTRA)
    elif cmd == 'eval':
        B = json.loads((OUT / 'blocks.json').read_text())
        best = ARCH / 'p5_run' / 'proposer_g52_best.pt'
        res = {}
        for name, path in (('current', PKG / 'weights' / 'proposer.pt'), ('retrained', best)):
            m = load_model(path); h = probe(m, B['fresh']); res[name] = sum(h.values())
            res[name + '_by_kind'] = dict(products=sum(v for r, v in h.items() if r.count('(') + r.count('k*') >= 4),
                                          total=len(h))
            em = probe(m, B['env']); res[name + '_env'] = sum(em.values())
        res['fresh_n'] = len(B['fresh']); res['gain_points'] = round(100 * (res['retrained'] - res['current']) / len(B['fresh']), 1)
        res['PASS'] = res['gain_points'] >= 10
        (OUT / 'eval.json').write_text(json.dumps(res, indent=1)); print(res)
    # ---------------- Phase 11b: same goal, route changed (output 112 tokens, more product environment)
    elif cmd == 'env2':
        B = json.loads((OUT / 'blocks.json').read_text())
        env2 = gen_products(22, 2000, heldout_blocks() | set(B['env']) | set(B['fresh']))
        (OUT / 'blocks2.json').write_text(json.dumps(dict(env2=env2))); print('env2', len(env2))
    elif cmd == 'mine2':
        B = json.loads((OUT / 'blocks.json').read_text()); B2 = json.loads((OUT / 'blocks2.json').read_text())
        cur = load_model(PKG / 'weights' / 'proposer.pt')
        t = time.time(); hit = probe(cur, B2['env2']); print('current proposer on env2', sum(hit.values()), '/', len(hit), round(time.time() - t), 's', flush=True)
        prev = json.loads((OUT / 'mine.json').read_text())
        have = {json.loads(l).get('rule') for l in EXTRA.read_text().splitlines()}
        h1 = probe(cur, B['env'])                                              # G52 misses dropped at 44 tokens
        rows1, r1 = close([r for r in B['env'] if not h1[r] and r not in have], 40000, 'g52b_env', 112)
        rows2, r2 = close([r for r in B2['env2'] if not hit[r]], 50000, 'g52b_env2', 112)
        (OUT / 'extra_g52b.jsonl').write_text(EXTRA.read_text() + ''.join(json.dumps(r) + '\n' for r in rows1 + rows2))
        res = dict(env2=len(B2['env2']), proposer_hits_env2=sum(hit.values()), env_recheck=r1, env2_closed=r2,
                   rows=len(rows1) + len(rows2))
        (OUT / 'mine2.json').write_text(json.dumps(res, indent=1)); print(res)
    elif cmd == 'train2':
        import torch, p5_model as M
        M.MAX_OUT = 112; M.CKPT = OUT / 'proposer_g52b.pt'
        if not M.CKPT.exists():
            ck = torch.load(ARCH / 'p5_run' / 'proposer_g52_best.pt'); sd = ck['model']
            sd['pout'] = torch.cat([sd['pout'], torch.randn(112 - sd['pout'].shape[0], sd['pout'].shape[1]) * .02])
            m = M.Proposer(); m.load_state_dict(sd)
            torch.save(dict(model=sd, opt=torch.optim.AdamW(m.parameters(), 3e-4, weight_decay=.01).state_dict(), step=ck['step']), M.CKPT)
        M.cycle('g52b', int(sys.argv[2]), float(sys.argv[3]), OUT / 'extra_g52b.jsonl')
    elif cmd == 'eval2':
        B = json.loads((OUT / 'blocks.json').read_text()); res = {}
        for name, path in (('current', PKG / 'weights' / 'proposer.pt'), ('retrained', ARCH / 'p5_run' / 'proposer_g52b_best.pt')):
            m = load_model(path); h = probe(m, B['fresh']); res[name] = sum(h.values())
            res[name + '_products'] = sum(v for r, v in h.items() if r.count('*') >= 3)
        res['fresh_n'] = len(B['fresh']); res['gain_points'] = round(100 * (res['retrained'] - res['current']) / len(B['fresh']), 1)
        res['PASS'] = res['gain_points'] >= 10
        (OUT / 'eval2.json').write_text(json.dumps(res, indent=1)); print(res)
