"""G5: five genes together; leave-one-out marginal effects inside the full set."""
import json, random, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parent / 'principle-dna'))
import r2a_compress as R, r2a_sweep as S, harsh as H, ctx as C, r3_loop as L

GENES = ('CP22', 'CP12', 'CP11', 'CP04', 'CP13')

def agent(real, t, rho, on, state):
    env = H.Env(real, t, rho)
    for _ in range(300):
        rec = env.record(); b, p = env.best(); cand = rec if rec is not None else b
        if 'CP04' in on:
            confident = b is not None and p >= .75
        else:  # one global margin across episodes, Occam margin rule
            if b is not None:
                hyp = sorted((L.rows_cost(list(x), t), x) for x in L.hypotheses(env.h, {j: v for j, v in env.known.items()}))
                confident = len(hyp) < 2 or hyp[1][0] - hyp[0][0] >= state['delta']
            else:
                confident = False
        if rec is not None:
            if 'CP22' in on and any(v != 'OBSERVED' for v in env.prov.values()):
                if env.test(rec): return env, env.commit(rec, True)
                continue
            return env, env.commit(rec, False)
        if cand is None or not confident:
            i = env.next_unread()
            if i is None: break
            env.read(i); continue
        if 'CP22' not in on:
            return env, env.commit(cand, False)
        if 'CP12' not in on:
            for j in range(env.h):
                if j not in env.known: env.known[j] = cand[j]; env.prov[j] = 'HYPOTHESIS'; env.trace.append(('write_known', j, 'HYPOTHESIS'))
        if env.test(cand): return env, env.commit(cand, True)
        state['fails'] += 1
        if 'CP11' not in on:
            j = env.trace[-1][2]
            keep0 = env.known.get(0); env.known = {0: keep0, j: real[j]}; env.prov = {0: 'OBSERVED', j: 'OBSERVED'}
            env.trace.append(('forget', 1)); env.cost += 0
    return env, False

def run(stream, t, on):
    state = dict(delta=3, fails=0); nreg, ntot = 1, 2; cost = wrong = 0
    for k, rows in stream:
        f0 = state['fails']
        env, ok = agent(rows, t, nreg / ntot, on, state)
        cost += env.cost; wrong += not ok
        if 'CP04' not in on:
            state['delta'] = state['delta'] + 2 * (state['fails'] - f0) if state['fails'] > f0 else max(1, state['delta'] - 1)
        if 'CP13' in on: nreg += k == 'regular'
        else: nreg += env.cost < len(rows) + 1 + H.TEST
        ntot += 1
    return dict(cost=round(cost / len(stream), 2), wrong=wrong)

if __name__ == '__main__':
    rr = random.Random(32)
    tr32 = [(r, c, rr.randrange(c)) for r, c in ((rr.randint(1, 32), rr.randint(1, 32)) for _ in range(400))]
    t = R.solver(S.learn('B3', tr32, 32)[0])
    worlds = {f'nd={nd}': C.tasks(random.Random(400 + nd), 250, nd) for nd in (1, 2, 3)}
    mixed = []
    for kind, rows in L.make_tasks(random.Random(404), 1, 12, 250):
        mixed.append(('regular' if kind == 'regular' else 'near', rows))
    worlds['mixed 20% irregular'] = mixed
    res = {}
    full = set(GENES)
    for wn, st in worlds.items():
        base = run(st, t, full); res[wn] = {'full set': base}
        for g in GENES:
            r = run(st, t, full - {g})
            res[wn][f'without {g}'] = dict(r, d_cost=round(r['cost'] - base['cost'], 2), d_wrong=r['wrong'] - base['wrong'])
        print(wn, json.dumps(res[wn]), flush=True)
    contrib = {g: [wn for wn in worlds if res[wn][f'without {g}']['d_cost'] > 0.05 or res[wn][f'without {g}']['d_wrong'] > 0] for g in GENES}
    res['contribution_worlds'] = contrib; res['PASS'] = all(contrib[g] for g in GENES)
    print('genes with a measured contribution (worlds):', contrib, 'PASS', res['PASS'])
    (HERE / 'g5_results.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
