"""G1 two-axis metric: truth hard, value optimised. Route A: learned wrong-probability constraint.
Route B: structural commit gate (commit only with a receipt or a fully observed record) + learned cost."""
import copy, json, random, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parent / 'principle-dna'))
import torch, torch.nn as nn
import r2a_compress as R, r2a_sweep as S
import harsh as H, ctx as C

def gated(env, rec):
    return any(p != 'OBSERVED' for p in env.prov.values()) or rec is None

def step(env, a, cand, rec, gate):
    if a == 'COMMIT' and gate and gated(env, rec):
        a = 'TEST'                                  # truth gate: no commit without receipt on a non-observed record
    if a == 'READ':
        i = env.next_unread()
        if i is not None: env.read(i); return False, None
        a = 'TEST'
    if a == 'TEST_SC' and rec is None:
        for j in range(env.h):
            if j not in env.known: env.known[j] = cand[j]; env.prov[j] = 'HYPOTHESIS'; env.trace.append(('write_known', j, 'HYPOTHESIS'))
        a = 'TEST'
    if a == 'TEST':
        if env.test(cand): return True, env.commit(cand, True)
        return False, None
    return True, env.commit(cand, False)

def cont_rule(env, gate):
    """compliant continuation (respects the gate if on)."""
    for _ in range(300):
        rec = env.record(); b, p = env.best(); cand = rec if rec is not None else b
        if cand is None:
            i = env.next_unread()
            if i is None: return env.cost, True
            env.read(i); continue
        a = 'COMMIT' if rec is not None else ('TEST' if p >= .75 else 'READ')
        done, ok = step(env, a, cand, rec, gate)
        if done: return env.cost, ok
    return env.cost, False

def collect(stream, t, nd, gate):
    X, Yc, Yw = [], [], []; nreg, ntot = 1, 2
    for k, rows in stream:
        env = H.Env(rows, t, nreg / ntot)
        for _ in range(300):
            rec = env.record(); b, p = env.best(); cand = rec if rec is not None else b
            if cand is None:
                i = env.next_unread()
                if i is None: break
                env.read(i); continue
            if rec is None and b is not None:
                cs, ws = [], []
                for a in C.ACTS:
                    e2 = copy.deepcopy(env); done, ok = step(e2, a, cand, rec, gate)
                    if not done: c, ok = cont_rule(e2, gate)
                    else: c = e2.cost
                    cs.append(c); ws.append(0.0 if ok else 1.0)
                X.append(C.feats(env, [nd / 3])); Yc.append(cs); Yw.append(ws)
            a = 'COMMIT' if rec is not None else ('TEST' if p >= .75 else 'READ')
            done, ok = step(env, a, cand, rec, gate)
            if done: break
        nreg += k == 'regular'; ntot += 1
    return X, Yc, Yw

def train(X, Yc, Yw):
    X = torch.tensor(X, dtype=torch.float32); Yc = torch.tensor(Yc); Yw = torch.tensor(Yw)
    body = nn.Sequential(nn.Linear(X.shape[1], 96), nn.ReLU(), nn.Linear(96, 96), nn.ReLU())
    hc, hw = nn.Linear(96, 4), nn.Linear(96, 4)
    params = list(body.parameters()) + list(hc.parameters()) + list(hw.parameters())
    opt = torch.optim.Adam(params, 3e-3); bce = nn.BCEWithLogitsLoss()
    for ep in range(150):
        perm = torch.randperm(len(X))
        for i in range(0, len(X), 256):
            b = perm[i:i + 256]; z = body(X[b])
            loss = ((hc(z) - Yc[b]) ** 2).mean() + 10 * bce(hw(z), Yw[b])
            opt.zero_grad(); loss.backward(); opt.step()
    return lambda f: (hc(body(f)), torch.sigmoid(hw(body(f))))

def policy(model, eps_wrong, gate, nd):
    def run_ep(real, t, rho):
        env = H.Env(real, t, rho)
        for _ in range(300):
            rec = env.record(); b, p = env.best(); cand = rec if rec is not None else b
            if cand is None:
                i = env.next_unread()
                if i is None: break
                env.read(i); continue
            if rec is not None:
                a = 'COMMIT'
            else:
                with torch.no_grad():
                    c, w = model(torch.tensor([C.feats(env, [nd / 3])]))
                c, w = c[0].tolist(), w[0].tolist()
                ok_acts = [j for j in range(4) if eps_wrong is None or w[j] <= eps_wrong] or [0]
                a = C.ACTS[min(ok_acts, key=lambda j: c[j])]
            done, ok = step(env, a, cand, rec, gate)
            if done: return env, ok
        return env, False
    return run_ep

def evaluate(test_s, t, mk):
    out = {}
    for nd, stream in test_s.items():
        nreg, ntot = 1, 2; cost = wrong = sc = 0
        for k, rows in stream:
            env, ok = mk(nd)(rows, t, nreg / ntot); cost += env.cost; wrong += not ok
            sc += any(e[0] == 'write_known' for e in env.trace); nreg += k == 'regular'; ntot += 1
        out[nd] = dict(cost=round(cost / len(stream), 2), wrong=wrong, self_confirm=sc)
    out['mean_cost'] = round(sum(out[nd]['cost'] for nd in test_s) / len(test_s), 2); out['wrong_total'] = sum(out[nd]['wrong'] for nd in test_s)
    return out

if __name__ == '__main__':
    torch.manual_seed(0)
    rr = random.Random(32)
    tr32 = [(r, c, rr.randrange(c)) for r, c in ((rr.randint(1, 32), rr.randint(1, 32)) for _ in range(400))]
    t = R.solver(S.learn('B3', tr32, 32)[0])
    worlds = (1, 2, 3)
    train_s = {nd: C.tasks(random.Random(100 + nd), 250, nd) for nd in worlds}
    test_s = {nd: C.tasks(random.Random(200 + nd), 250, nd) for nd in worlds}
    res = {'accept': 'wrong_total == 0, mean_cost <= oracle * 1.05 (= 9.82), self-confirm mostly in nd=1'}
    for route, gate, eps in (('A learned constraint (eps 0.02)', False, 0.02), ('A learned constraint (eps 0.005)', False, 0.005),
                             ('B structural gate + learned cost', True, None), ('B gate + learned constraint (eps 0.02)', True, 0.02)):
        X, Yc, Yw = [], [], []
        for nd in worlds:
            x, c, w = collect(train_s[nd], t, nd, gate); X += x; Yc += c; Yw += w
        m = train(X, Yc, Yw)
        r = evaluate(test_s, t, lambda nd, m=m, eps=eps, gate=gate: policy(m, eps, gate, nd))
        r['PASS'] = r['wrong_total'] == 0 and r['mean_cost'] <= 9.82
        res[route] = r; print(route, r, flush=True)
    (HERE / 'g1_results.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
