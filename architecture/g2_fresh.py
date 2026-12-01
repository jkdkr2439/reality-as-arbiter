"""G2 attempt 3: generative belief for the stated probability (rho, delta learned from training episodes)."""
import json, random, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parent / 'principle-dna'))
import r2a_compress as R, r2a_sweep as S, harsh as H, ctx as C, r3c_posterior as R3C, r3_loop as L
import g2_display as D

def stats(stream):
    near = [rows for k, rows in stream if k == 'near']
    rho = 1 - len(near) / len(stream)
    dev = sum(C.deviations(r) for r in near); n = sum(len(r) - 1 for r in near)
    return rho, dev / n

def belief(env, t, rho, delta):
    regs = R3C.regular_hyps(env.h, env.known)
    if not regs: return None, None
    w = [2.0 ** -L.rows_cost(list(x), t) for x in regs]; i = max(range(len(regs)), key=lambda j: w[j])
    share = w[i] / sum(w); h1 = env.h - 1
    nread = sum(1 for j, v in env.prov.items() if v == 'OBSERVED' and j < h1)
    post = (rho + (1 - rho) * (1 - delta) ** h1) / (rho + (1 - rho) * (1 - delta) ** nread)
    return regs[i], share * post

if __name__ == '__main__':
    rr = random.Random(32)
    tr32 = [(r, c, rr.randrange(c)) for r, c in ((rr.randint(1, 32), rr.randint(1, 32)) for _ in range(400))]
    t = R.solver(S.learn('B3', tr32, 32)[0])
    worlds = (1, 2, 3); budgets = (4, 8, 12, None)
    train_s = {nd: C.tasks(random.Random(100 + nd), 250, nd) for nd in worlds}
    test_s = {nd: C.tasks(random.Random(300 + nd), 250, nd) for nd in worlds}
    learned = {nd: stats(train_s[nd]) for nd in worlds}
    print('learned (rho, delta) per world from training:', {k: (round(a, 3), round(b, 3)) for k, (a, b) in learned.items()})
    st = []
    for nd, stream in test_s.items():
        rho, delta = learned[nd]; nreg, ntot = 1, 2
        for k, rows in stream:
            for B in budgets:
                env, cand, fin = D.run_with_budget(rows, t, nreg / ntot, B)
                w, ans, p = D.display(env, cand, fin, True)
                if w == 'LIKELY':
                    b, q = belief(env, t, rho, delta)
                    if b is None: w, ans, p = 'UNKNOWN', None, None
                    else: ans, p = b, q
                st.append((w, ans, p, rows))
            nreg += k == 'regular'; ntot += 1
    r = D.score(st); r['PASS'] = r['false_verified'] == 0 and r['worst_gap_bands_n20'] <= .10
    print('faithful generative + Bayes update', r, flush=True)
    (HERE / 'g2_fresh_confirm.json').write_text(json.dumps(r, indent=1), encoding='utf-8')
