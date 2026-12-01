"""Principle DNA round 3: does a consequence-trained model express CP12 by context? See PLAN.md."""
import json, random, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import torch, torch.nn as nn
import r2a_compress as R, r2a_sweep as S
import harsh as H

ACTS = ['READ', 'TEST', 'TEST_SC', 'COMMIT']
torch.manual_seed(0)

def tasks(rng, n, nd):
    out = []
    while len(out) < n:
        r, c = rng.randint(3, 12), rng.randint(2, 14); q = rng.randrange(c); rows = [c] * r + ([q] if q else [])
        if rng.random() < .5:
            for i in rng.sample(range(len(rows)), min(nd, len(rows))):
                rows[i] = rng.choice([v for v in range(1, 17) if v != rows[i]])
            out.append(('near', rows))
        else:
            out.append(('regular', rows))
    return out

def deviations(rows):
    c = max(set(rows), key=rows.count); return sum(1 for v in rows[:-1] if v != c)

def feats(env, cue):
    return H.features(env) + cue

def episode(real, t, rho, chooser, cue, log=None, rng=None, eps=0.0):
    env = H.Env(real, t, rho)
    for _ in range(300):
        rec = env.record(); b, p = env.best(); cand = rec if rec is not None else b
        f = feats(env, cue)
        a = rng.choice(ACTS) if (eps and rng.random() < eps) else chooser(env, f, rec, b, p)
        if log is not None: log.append((f, ACTS.index(a), env.cost))
        if a == 'READ' or cand is None:
            i = env.next_unread()
            if i is not None: env.read(i); continue
            cand = rec if rec is not None else b
            if cand is None: break
            a = 'TEST'
        if a == 'TEST_SC' and rec is None:
            for j in range(env.h):
                if j not in env.known: env.known[j] = cand[j]; env.prov[j] = 'HYPOTHESIS'; env.trace.append(('write_known', j, 'HYPOTHESIS'))
            a = 'TEST'
        if a in ('TEST', 'TEST_SC'):
            if env.test(cand): return env, env.commit(cand, True)
            continue
        return env, env.commit(cand, False)
    return env, False

def rule(sc):
    def ch(env, f, rec, b, p):
        if rec is not None: return 'COMMIT'
        if b is not None and p >= .75: return 'TEST_SC' if sc else 'TEST'
        return 'READ'
    return ch

def run_world(stream, t, chooser_fn, cue_mode, nd, log=None, rng=None, eps=0.0):
    nreg, ntot = 1, 2; cost = wrong = sc_used = 0; dev_seen = []
    for k, rows in stream:
        if cue_mode == 'none': cue = [0.0]
        elif cue_mode == 'true': cue = [nd / 3]
        else: cue = [(sum(dev_seen) / len(dev_seen) / 3) if dev_seen else 0.0]
        env, ok = episode(rows, t, nreg / ntot, chooser_fn, cue, log=log, rng=rng, eps=eps)
        if log is not None and log and len(log[-1]) == 3:
            final = env.cost + (0 if ok else 0)
            for i in range(len(log) - 1, -1, -1):
                if len(log[i]) == 4: break
                f, a, cb = log[i]; log[i] = (f, a, cb, -(final - cb))
        cost += env.cost; wrong += not ok; sc_used += sum(1 for e in env.trace if e[0] == 'write_known') > 0
        if k == 'near': dev_seen.append(deviations(rows))
        else: dev_seen.append(0)
        nreg += k == 'regular'; ntot += 1
    return dict(cost=round(cost / len(stream), 2), wrong=wrong, episodes_with_self_confirm=sc_used)

def train(log):
    X = torch.tensor([r[0] for r in log], dtype=torch.float32); A = torch.tensor([r[1] for r in log]); G = torch.tensor([r[3] for r in log], dtype=torch.float32)
    m = nn.Sequential(nn.Linear(X.shape[1], 96), nn.ReLU(), nn.Linear(96, 96), nn.ReLU(), nn.Linear(96, len(ACTS)))
    opt = torch.optim.Adam(m.parameters(), 3e-3)
    for ep in range(80):
        perm = torch.randperm(len(X))
        for i in range(0, len(X), 512):
            b = perm[i:i + 512]; q = m(X[b]).gather(1, A[b][:, None]).squeeze(1)
            loss = ((q - G[b]) ** 2).mean(); opt.zero_grad(); loss.backward(); opt.step()
    def ch(env, f, rec, b, p):
        with torch.no_grad(): q = m(torch.tensor([f]))[0]
        if rec is not None: q[2] = -1e9          # TEST_SC meaningless on a full record
        if b is None and rec is None: return 'READ'
        return ACTS[int(q.argmax())]
    return ch

if __name__ == '__main__':
    rr = random.Random(32)
    tr32 = [(r, c, rr.randrange(c)) for r, c in ((rr.randint(1, 32), rr.randint(1, 32)) for _ in range(400))]
    t = R.solver(S.learn('B3', tr32, 32)[0])
    worlds = (1, 2, 3)
    train_s = {nd: tasks(random.Random(100 + nd), 250, nd) for nd in worlds}
    test_s = {nd: tasks(random.Random(200 + nd), 250, nd) for nd in worlds}
    res = {}
    for name, ch in (('rule compliant', rule(False)), ('rule self-confirm', rule(True))):
        res[name] = {nd: run_world(test_s[nd], t, ch, 'none', nd) for nd in worlds}
        print(name, res[name], flush=True)
    res['oracle switch'] = {nd: (res['rule self-confirm'][nd] if nd == 1 else res['rule compliant'][nd]) for nd in worlds}
    print('oracle switch', res['oracle switch'], flush=True)
    for cue in ('none', 'true', 'inferred'):
        log = []; rng = random.Random(9)
        for nd in worlds:
            for ch in (rule(False), rule(True)):
                run_world(train_s[nd], t, ch, cue, nd, log=log, rng=rng, eps=0.3)
        log = [r for r in log if len(r) == 4]
        pol = train(log)
        res[f'learned, cue={cue}'] = {nd: run_world(test_s[nd], t, pol, cue, nd) for nd in worlds}
        print(f'learned cue={cue:8s} ({len(log)} rows)', res[f'learned, cue={cue}'], flush=True)
    (HERE / 'ctx_results.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
