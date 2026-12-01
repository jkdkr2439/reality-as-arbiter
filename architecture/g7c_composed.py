"""G7 attempt 3: I-IPOD (learned sensor reliability) composed with the learned G3 agent."""
import json, random, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parent / 'principle-dna'))
import torch
import r2a_compress as R, r2a_sweep as S, harsh as H, ctx as C
import g3_self_context as G3

NOISE = 0.0; RNG = random.Random(7); ST = dict(checked=0, err=0)
_read, _test = H.Env.read, H.Env.test
def noisy_read(self, i):
    v = self.real[i]
    if RNG.random() < NOISE: v = RNG.choice([x for x in range(1, 17) if x != v])
    if not hasattr(self, 'rv'): self.rv = {}
    self.rv[i] = v; self.known[i] = v; self.prov[i] = 'OBSERVED'; self.cost += H.READ; self.trace.append(('read', i, 'OBSERVED'))
def learning_test(self, rows):
    ok = _test(self, rows); rv = getattr(self, 'rv', {})
    if ok:
        for i, v in rv.items(): ST['checked'] += 1; ST['err'] += v != self.real[i]
    else:
        j = self.trace[-1][2]
        if j in rv and rv[j] != self.real[j]: ST['checked'] += 1; ST['err'] += 1
    return ok
_gated = G3.gated
def trusted_gate(env, rec):
    eps_up = (ST['err'] + 1) / (ST['checked'] + 20)
    return _gated(env, rec) or eps_up * env.h >= 0.02

if __name__ == '__main__':
    torch.manual_seed(0)
    rr = random.Random(32)
    tr32 = [(r, c, rr.randrange(c)) for r, c in ((rr.randint(1, 32), rr.randint(1, 32)) for _ in range(400))]
    t = R.solver(S.learn('B3', tr32, 32)[0])
    worlds = (1, 2, 3)
    train_s = {nd: C.tasks(random.Random(100 + nd), 250, nd) for nd in worlds}
    test_s = {nd: C.tasks(random.Random(300 + nd), 250, nd) for nd in worlds}
    X, Yc, Yw = [], [], []
    for nd in worlds:
        x, c, w = G3.collect(train_s[nd], t, nd, True); X += x; Yc += c; Yw += w
    m = G3.train(X, Yc, Yw)
    H.Env.read, H.Env.test, G3.gated = noisy_read, learning_test, trusted_gate
    res = {}
    for noise in (0.0, 0.05):
        NOISE = noise; ST.update(checked=0, err=0); RNG.seed(7)
        r = G3.evaluate(test_s, t, lambda nd, dev, m=m: G3.policy(m, None, True, nd, dev))
        r['learned_error_rate'] = round(ST['err'] / max(1, ST['checked']), 4)
        res[f'noise={noise}'] = r; print(f'noise={noise}', r, flush=True)
    a, b = res['noise=0.0'], res['noise=0.05']
    res['PASS'] = a['wrong_total'] == 0 and a['mean_cost'] <= 9.82 and b['wrong_total'] == 0
    print('PASS', res['PASS'])
    (HERE / 'g7c_results.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
