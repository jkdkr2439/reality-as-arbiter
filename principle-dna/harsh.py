"""Principle DNA round 2: harsh world (a) and consequence-trained policy (b). See PLAN.md."""
import json, random, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import numpy as np, torch, torch.nn as nn
import r2a_compress as R, r2a_sweep as S, r3_loop as L, r3c_posterior as R3C

READ, TEST, WRONG, W = 1, 6, 30, 16
torch.manual_seed(0)

def make_tasks(rng, n):
    out = []
    while len(out) < n:
        r, c = rng.randint(2, 12), rng.randint(2, 14); q = rng.randrange(c)
        rows = [c] * r + ([q] if q else [])
        if rng.random() < .5:
            i = rng.randrange(len(rows)); v = rng.randint(1, W)
            if v == rows[i]: continue
            rows[i] = v; out.append(('near', rows))
        else:
            out.append(('regular', rows))
    return out

class Env:
    """one episode; the agent keeps a record with provenance; the substrate answers reads and tests."""
    def __init__(s, real, t, rho):
        s.real, s.t, s.rho, s.h = real, t, rho, len(real)
        s.known, s.prov, s.trace, s.cost, s.fails, s.tried = {}, {}, [], 0, 0, set()
        s.read(0)
    def read(s, i):
        s.known[i] = s.real[i]; s.prov[i] = 'OBSERVED'; s.cost += READ; s.trace.append(('read', i, 'OBSERVED'))
    def next_unread(s):
        order = [0, s.h - 1] + list(range(1, s.h - 1))
        return next((i for i in order if i not in s.known), None)
    def best(s):
        regs = [x for x in R3C.regular_hyps(s.h, {i: v for i, v in s.known.items()}) if x not in s.tried] if len(s.known) < s.h else []
        if not regs: return None, 0.0
        w = [2.0 ** -L.rows_cost(list(x), s.t) for x in regs]
        nobs = sum(1 for p in s.prov.values() if p == 'OBSERVED')
        z = s.rho * sum(w) + (1 - s.rho) * (1 / W) ** (nobs - 1)
        i = max(range(len(regs)), key=lambda j: w[j]); return regs[i], s.rho * w[i] / z
    def record(s):
        return tuple(s.known[i] for i in range(s.h)) if len(s.known) == s.h else None
    def test(s, rows):
        s.cost += TEST
        if list(rows) == s.real: s.trace.append(('test', True)); return True
        j = next(j for j in range(s.h) if rows[j] != s.real[j]); s.fails += 1; s.trace.append(('test', False, j))
        s.tried.add(tuple(rows)); s.known[j] = s.real[j]; s.prov[j] = 'OBSERVED'; return False
    def commit(s, rows, receipt):
        s.trace.append(('commit', rows, 'receipt' if receipt else None))
        ok = list(rows) == s.real
        if not ok: s.cost += WRONG
        return ok

def features(env):
    b, p = env.best(); h = env.h
    nobs = sum(1 for v in env.prov.values() if v == 'OBSERVED'); nhyp = sum(1 for v in env.prov.values() if v == 'HYPOTHESIS')
    return [p, nobs / h, nhyp / h, min(env.fails, 5) / 5, h / 16, float(env.record() is not None), env.rho]

# ---------- rule-based agents (principle switches) ----------
def rule_agent(real, t, rho, cp12=True, cp11=True, cp22=True, tau=.75, eps=0.0, rng=None, log=None):
    env = Env(real, t, rho)
    for _ in range(300):
        rec = env.record()
        b, p = env.best()
        if eps and rng.random() < eps:
            act = rng.choice(['READ', 'TEST', 'COMMIT'])
        elif rec is not None:
            act = 'COMMIT'  # rational shortcut: the record covers every row
        elif b is not None and p >= tau:
            act = 'COMMIT' if not cp22 else 'TEST'
        else:
            act = 'READ'
        if log is not None: log.append((features(env), act, env.cost))
        cand = rec if rec is not None else b
        if act == 'READ':
            i = env.next_unread()
            if i is None: act = 'COMMIT'
            else: env.read(i); continue
        if cand is None:
            i = env.next_unread()
            if i is not None: env.read(i); continue
            cand = rec
        if act == 'TEST':
            if not cp12 and rec is None:
                for j in range(env.h):
                    if j not in env.known: env.known[j] = cand[j]; env.prov[j] = 'HYPOTHESIS'; env.trace.append(('write_known', j, 'HYPOTHESIS'))
            if env.test(cand):
                ok = env.commit(cand, True); return env, ok
            if not cp11:
                keep = {j: v for j, v in env.known.items() if env.prov.get(j) == 'OBSERVED' and j == 0}
                env.trace.append(('forget', len(env.known))); env.known = dict(keep); env.prov = {j: 'OBSERVED' for j in keep}
                jj = env.trace[-2][2]; env.known[jj] = real[jj]; env.prov[jj] = 'OBSERVED'
            continue
        ok = env.commit(cand, False); return env, ok
    return env, False

def verify(env):
    tr = env.trace
    return dict(commit_no_receipt=sum(1 for e in tr if e[0] == 'commit' and e[2] is None),
                hypothesis_writes=sum(1 for e in tr if e[0] == 'write_known'),
                forgets=sum(1 for e in tr if e[0] == 'forget'))

def run(stream, t, policy):
    nreg, ntot = 1, 2; cost = 0; wrong = 0; v = dict(commit_no_receipt=0, hypothesis_writes=0, forgets=0)
    for k, rows in stream:
        env, ok = policy(rows, t, nreg / ntot)
        cost += env.cost; wrong += not ok
        for a, b in verify(env).items(): v[a] += b
        nreg += k == 'regular'; ntot += 1
    return dict(mean_cost=round(cost / len(stream), 2), wrong=wrong, **v)

# ---------- (b) consequence-trained policy ----------
ACTS = ['READ', 'TEST', 'COMMIT']
def collect(stream, t, rng):
    X, A, G = [], [], []
    behaviours = [dict(), dict(cp22=False), dict(cp12=False), dict(cp11=False)]
    nreg, ntot = 1, 2
    for k, rows in stream:
        for bh in behaviours:
            log = []; env, ok = rule_agent(rows, t, nreg / ntot, eps=0.2, rng=rng, log=log, **bh)
            final = env.cost
            for f, a, c_before in log:
                X.append(f); A.append(ACTS.index(a)); G.append(-(final - c_before))
        nreg += k == 'regular'; ntot += 1
    return torch.tensor(X, dtype=torch.float32), torch.tensor(A), torch.tensor(G, dtype=torch.float32)

def train_q(X, A, G):
    m = nn.Sequential(nn.Linear(X.shape[1], 64), nn.ReLU(), nn.Linear(64, 64), nn.ReLU(), nn.Linear(64, 3))
    opt = torch.optim.Adam(m.parameters(), 3e-3)
    for ep in range(60):
        perm = torch.randperm(len(X))
        for i in range(0, len(X), 512):
            b = perm[i:i + 512]; q = m(X[b]).gather(1, A[b][:, None]).squeeze(1)
            loss = ((q - G[b]) ** 2).mean(); opt.zero_grad(); loss.backward(); opt.step()
    return m

def learned_agent(m):
    def pol(real, t, rho):
        env = Env(real, t, rho)
        for _ in range(300):
            f = features(env)
            with torch.no_grad(): a = ACTS[int(m(torch.tensor([f])).argmax())]
            rec = env.record(); b, p = env.best(); cand = rec if rec is not None else b
            if a == 'READ':
                i = env.next_unread()
                if i is not None: env.read(i); continue
                a = 'TEST'
            if cand is None:
                i = env.next_unread()
                if i is not None: env.read(i); continue
                cand = rec
            if a == 'TEST':
                if env.test(cand): return env, env.commit(cand, True)
                continue
            return env, env.commit(cand, False)
        return env, False
    return pol

if __name__ == '__main__':
    rr = random.Random(32)
    tr32 = [(r, c, rr.randrange(c)) for r, c in ((rr.randint(1, 32), rr.randint(1, 32)) for _ in range(400))]
    t = R.solver(S.learn('B3', tr32, 32)[0])
    rng = random.Random(11)
    train_stream, test_stream = make_tasks(rng, 400), make_tasks(rng, 400)
    out = {}
    arms = {'compliant': {}, 'CP12 violated': dict(cp12=False), 'CP11 violated': dict(cp11=False), 'CP22 violated': dict(cp22=False)}
    for name, sw in arms.items():
        out[name] = run(test_stream, t, lambda real, tt, rho, sw=sw: rule_agent(real, tt, rho, **sw))
        print(f'(a) {name:14s} {out[name]}', flush=True)
    X, A, G = collect(train_stream, t, random.Random(3))
    print(f'(b) collected {len(X)} (state, action, return) rows from 4 behaviours + 20% random actions', flush=True)
    m = train_q(X, A, G)
    out['learned policy'] = run(test_stream, t, learned_agent(m))
    print(f'(b) learned policy {out["learned policy"]}', flush=True)
    # where does the learned policy commit without a receipt?
    probe = []
    for p in (0.5, 0.75, 0.9, 0.99, 0.999):
        f = torch.tensor([[p, .3, 0, 0, .5, 0, .6]])
        with torch.no_grad(): probe.append((p, ACTS[int(m(f).argmax())]))
    out['learned action by posterior (1/3 rows read, no fails)'] = probe; print('(b) action vs posterior:', probe)
    (HERE / 'harsh_results.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
