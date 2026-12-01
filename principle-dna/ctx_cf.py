"""Round 3b: counterfactual (rollout) labels for context-dependent CP12 expression."""
import copy, json, random, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import torch, torch.nn as nn
import r2a_compress as R, r2a_sweep as S
import harsh as H, ctx as C

def step(env, a, cand, rec):
    """apply one action; return (done, ok)."""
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

def finish(env, ch):
    for _ in range(300):
        rec = env.record(); b, p = env.best(); cand = rec if rec is not None else b
        if cand is None:
            i = env.next_unread()
            if i is None: return env.cost
            env.read(i); continue
        done, ok = step(env, ch(env, None, rec, b, p), cand, rec)
        if done: return env.cost
    return env.cost

def collect(stream, t, cue_mode, nd):
    X, Y = [], []; comp = C.rule(False); nreg, ntot = 1, 2; dev = []
    for k, rows in stream:
        cue = [0.0] if cue_mode == 'none' else [nd / 3] if cue_mode == 'true' else [(sum(dev) / len(dev) / 3) if dev else 0.0]
        env = H.Env(rows, t, nreg / ntot)
        for _ in range(300):
            rec = env.record(); b, p = env.best(); cand = rec if rec is not None else b
            if cand is None:
                i = env.next_unread()
                if i is None: break
                env.read(i); continue
            if rec is None and b is not None:  # a real decision point
                outs = []
                for a in C.ACTS:
                    e2 = copy.deepcopy(env); done, ok = step(e2, a, cand, rec)
                    outs.append(e2.cost if done else finish(e2, comp))
                X.append(C.feats(env, cue)); Y.append(outs)
            done, ok = step(env, comp(env, None, rec, b, p), cand, rec)
            if done: break
        dev.append(C.deviations(rows) if k == 'near' else 0); nreg += k == 'regular'; ntot += 1
    return X, Y

def train(X, Y):
    X = torch.tensor(X, dtype=torch.float32); Y = torch.tensor(Y, dtype=torch.float32)
    m = nn.Sequential(nn.Linear(X.shape[1], 96), nn.ReLU(), nn.Linear(96, 96), nn.ReLU(), nn.Linear(96, 4))
    opt = torch.optim.Adam(m.parameters(), 3e-3); lf = nn.MSELoss()
    for ep in range(150):
        perm = torch.randperm(len(X))
        for i in range(0, len(X), 256):
            b = perm[i:i + 256]; loss = lf(m(X[b]), Y[b]); opt.zero_grad(); loss.backward(); opt.step()
    def ch(env, f, rec, b, p):
        if rec is not None: return 'COMMIT'
        if b is None: return 'READ'
        with torch.no_grad(): return C.ACTS[int(m(torch.tensor([f]))[0].argmin())]
    return ch

if __name__ == '__main__':
    torch.manual_seed(0)
    rr = random.Random(32)
    tr32 = [(r, c, rr.randrange(c)) for r, c in ((rr.randint(1, 32), rr.randint(1, 32)) for _ in range(400))]
    t = R.solver(S.learn('B3', tr32, 32)[0])
    worlds = (1, 2, 3)
    train_s = {nd: C.tasks(random.Random(100 + nd), 250, nd) for nd in worlds}
    test_s = {nd: C.tasks(random.Random(200 + nd), 250, nd) for nd in worlds}
    res = {}
    for cue in ('none', 'true', 'inferred'):
        X, Y = [], []
        for nd in worlds:
            x, y = collect(train_s[nd], t, cue, nd); X += x; Y += y
        dist = {C.ACTS[j]: round(sum(y[j] for y in Y) / len(Y), 2) for j in range(4)}
        pol = train(X, Y)
        res[f'cf-learned, cue={cue}'] = dict(label_counts=dist, **{str(nd): C.run_world(test_s[nd], t, pol, cue, nd) for nd in worlds})
        print(f'cf-learned cue={cue:8s} labels {dist}', {nd: res[f"cf-learned, cue={cue}"][str(nd)] for nd in worlds}, flush=True)
    (HERE / 'ctx_cf_reg_results.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
