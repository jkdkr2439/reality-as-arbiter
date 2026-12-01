"""G4: learn from imagined counterfactuals (sandbox) instead of copies of the real world."""
import copy, json, random, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parent / 'principle-dna'))
import torch
import r2a_compress as R, r2a_sweep as S, harsh as H, ctx as C, r3c_posterior as R3C, r3_loop as L
import g1_two_axis as G1, g3_self_context as G3
FLAT = "--flat" in sys.argv

def imagine(env, t, rho, delta, rng):
    """sample a full layout consistent with the agent's OBSERVED rows, from its own belief."""
    obs = {j: v for j, v in env.known.items() if env.prov.get(j) == 'OBSERVED'}
    regs = R3C.regular_hyps(env.h, obs)
    if not regs: return None
    base = list(rng.choice(regs)) if FLAT else list(rng.choices(regs, weights=[2.0 ** -L.rows_cost(list(x), t) for x in regs])[0])
    if rng.random() > rho:                                   # near-regular world: unread rows may deviate
        for j in range(env.h - 1):
            if j not in obs and rng.random() < delta:
                base[j] = rng.choice([v for v in range(1, 17) if v != base[j]])
    return base

def collect(stream, t, rng, K=4):
    X, Yc, Yw = [], [], []; nreg, ntot = 1, 2; dev = []; nnear = 0
    for k, rows in stream:
        rho = 1 - nnear / max(1, len(dev)) if dev else 0.5
        delta = (sum(dev) / max(1, nnear)) if nnear else 0.1
        env = H.Env(rows, t, nreg / ntot)
        for _ in range(300):
            rec = env.record(); b, p = env.best(); cand = rec if rec is not None else b
            if cand is None:
                i = env.next_unread()
                if i is None: break
                env.read(i); continue
            if rec is None and b is not None:
                cs, ws = [0.0] * 4, [0.0] * 4; n = 0
                for _k in range(K):
                    fake = imagine(env, t, rho, delta, rng)
                    if fake is None: continue
                    n += 1
                    for ai, a in enumerate(C.ACTS):
                        e2 = copy.deepcopy(env); e2.real = fake
                        done, ok = G1.step(e2, a, cand, rec, True)
                        if not done: c, ok = G1.cont_rule(e2, True)
                        else: c = e2.cost
                        cs[ai] += c; ws[ai] += 0.0 if ok else 1.0
                if n:
                    X.append(C.feats(env, G3.est([d for d in dev]))); Yc.append([c / n for c in cs]); Yw.append([w / n for w in ws])
            a = 'COMMIT' if rec is not None else ('TEST' if p >= .75 else 'READ')
            done, ok = G1.step(env, a, cand, rec, True)
            if done: break
        d = C.deviations(rows) / max(1, len(rows) - 1)   # known after verification
        dev.append(d); nnear += d > 0; nreg += k == 'regular'; ntot += 1
    return X, Yc, Yw

if __name__ == '__main__':
    torch.manual_seed(0); rng = random.Random(4)
    rr = random.Random(32)
    tr32 = [(r, c, rr.randrange(c)) for r, c in ((rr.randint(1, 32), rr.randint(1, 32)) for _ in range(400))]
    t = R.solver(S.learn('B3', tr32, 32)[0])
    worlds = (1, 2, 3)
    train_s = {nd: C.tasks(random.Random(100 + nd), 250, nd) for nd in worlds}
    test_s = {nd: C.tasks(random.Random(300 + nd), 250, nd) for nd in worlds}
    X, Yc, Yw = [], [], []
    for nd in worlds:
        x, c, w = collect(train_s[nd], t, rng); X += x; Yc += c; Yw += w
    m = G1.train(X, Yc, Yw)
    r = G3.evaluate(test_s, t, lambda nd, dev, m=m: G3.policy(m, None, True, nd, dev))
    r['PASS'] = r['wrong_total'] == 0 and r['mean_cost'] <= 8.76
    print('G4 sandbox-trained', r, flush=True)
    (HERE / ('g4_flat_results.json' if FLAT else 'g4_results.json')).write_text(json.dumps(r, indent=1), encoding='utf-8')
