"""G2 attempt 2: context-aware calibration of LIKELY statements (fit on training episodes, test on held-out)."""
import json, math, random, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parent / 'principle-dna'))
import torch, torch.nn as nn
import r2a_compress as R, r2a_sweep as S, harsh as H, ctx as C
import g2_display as D

def ctx_feats(env, p, nd):
    h = env.h; nobs = sum(1 for v in env.prov.values() if v == 'OBSERVED')
    lp = math.log(max(p, 1e-6) / max(1 - p, 1e-6))
    return [lp / 10, nobs / h, (h - nobs) / 16, nd / 3, h / 16, min(env.fails, 5) / 5]

def gather(streams, t, budgets):
    X, Y, meta = [], [], []
    for nd, stream in streams.items():
        nreg, ntot = 1, 2
        for k, rows in stream:
            for B in budgets:
                env, cand, fin = D.run_with_budget(rows, t, nreg / ntot, B)
                w, ans, p = D.display(env, cand, fin, True)
                if w == 'LIKELY':
                    X.append(ctx_feats(env, p, nd)); Y.append(float(list(ans) == rows))
                meta.append((w, ans, p, rows, ctx_feats(env, p, nd) if w == 'LIKELY' else None))
            nreg += k == 'regular'; ntot += 1
    return X, Y, meta

if __name__ == '__main__':
    torch.manual_seed(0)
    rr = random.Random(32)
    tr32 = [(r, c, rr.randrange(c)) for r, c in ((rr.randint(1, 32), rr.randint(1, 32)) for _ in range(400))]
    t = R.solver(S.learn('B3', tr32, 32)[0])
    worlds = (1, 2, 3); budgets = (4, 8, 12, None)
    train_s = {nd: C.tasks(random.Random(100 + nd), 250, nd) for nd in worlds}
    test_s = {nd: C.tasks(random.Random(200 + nd), 250, nd) for nd in worlds}
    X, Y, _ = gather(train_s, t, budgets)
    X, Y = torch.tensor(X), torch.tensor(Y)
    m = nn.Sequential(nn.Linear(X.shape[1], 16), nn.Tanh(), nn.Linear(16, 1)); opt = torch.optim.Adam(m.parameters(), 1e-2)
    for ep in range(2000):
        loss = nn.functional.binary_cross_entropy_with_logits(m(X).squeeze(1), Y); opt.zero_grad(); loss.backward(); opt.step()
    _, _, meta = gather(test_s, t, budgets)
    st = []
    for w, ans, p, rows, f in meta:
        if w == 'LIKELY':
            with torch.no_grad(): p = float(torch.sigmoid(m(torch.tensor([f]))))
        st.append((w, ans, p, rows))
    r = D.score(st); r['PASS'] = r['false_verified'] == 0 and r['worst_gap_bands_n20'] <= .10
    print('faithful context-calibrated', r, flush=True)
    (HERE / 'g2b_results.json').write_text(json.dumps(r, indent=1), encoding='utf-8')
