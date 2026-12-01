"""G7: I.read as a nested IPOD under sensor noise."""
import json, random, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parent / 'principle-dna'))
import r2a_compress as R, r2a_sweep as S, harsh as H, ctx as C

def noisy_read(env, i, noise, rng):
    v = env.real[i]
    if rng.random() < noise: v = rng.choice([x for x in range(1, 17) if x != v])
    env.cost += H.READ; return v

def agent(real, t, rho, noise, nested, rng):
    env = H.Env(real, t, rho); env.cost = 0; env.known = {}; env.prov = {}; conf = {}
    def read(i):
        v = noisy_read(env, i, noise, rng)
        if nested:
            b, p = env.best()
            expect = b[i] if b is not None and i < len(b) else None
            v2 = noisy_read(env, i, noise, rng)                 # second look: the sub-IPOD's own test
            if v2 != v:
                v3 = noisy_read(env, i, noise, rng); v = max({v, v2, v3}, key=[v, v2, v3].count)
            conf[i] = True
        else:
            conf[i] = False
        env.known[i] = v; env.prov[i] = 'OBSERVED'; env.trace.append(('read', i, 'OBSERVED'))
    read(0)
    for _ in range(300):
        rec = env.record(); b, p = env.best(); cand = rec if rec is not None else b
        if rec is not None:
            if all(conf.get(i) for i in range(env.h)) or not nested:
                ok = env.commit(rec, False); return env, ok, ('VERIFIED' if (nested and all(conf.values())) or not nested else 'LIKELY')
            if env.test(rec): return env, env.commit(rec, True), 'VERIFIED'
            continue
        if cand is not None and p >= .75:
            if env.test(cand): return env, env.commit(cand, True), 'VERIFIED'
            j = env.trace[-1][2]; conf[j] = True; continue        # substrate report is exact
        i = env.next_unread()
        if i is None: break
        read(i)
    return env, False, 'UNKNOWN'

def main1():
    rr = random.Random(32)
    tr32 = [(r, c, rr.randrange(c)) for r, c in ((rr.randint(1, 32), rr.randint(1, 32)) for _ in range(400))]
    t = R.solver(S.learn('B3', tr32, 32)[0])
    res = {}
    for noise in (0.0, 0.05):
        for nested in (False, True):
            rng = random.Random(7); cost = wrong = false_ver = n = 0
            for nd in (1, 2, 3):
                nreg, ntot = 1, 2
                for k, rows in C.tasks(random.Random(300 + nd), 250, nd):
                    env, ok, word = agent(rows, t, nreg / ntot, noise, nested, rng)
                    cost += env.cost; wrong += not ok; false_ver += (word == 'VERIFIED' and not ok); n += 1
                    nreg += k == 'regular'; ntot += 1
            key = f'noise={noise} {"nested I-IPOD" if nested else "flat single reads"}'
            res[key] = dict(mean_cost=round(cost / n, 2), wrong=wrong, false_verified=false_ver)
            print(key, res[key], flush=True)
    a = res['noise=0.0 nested I-IPOD']; b = res['noise=0.05 nested I-IPOD']; f = res['noise=0.05 flat single reads']
    res['PASS'] = a['wrong'] == 0 and a['mean_cost'] <= 9.82 and b['wrong'] == 0 and b['false_verified'] == 0 and f['wrong'] > 0
    print('PASS', res['PASS'])
    (HERE / 'g7_results.json').write_text(json.dumps(res, indent=1), encoding='utf-8')

def agent2(real, t, rho, noise, rng, st):
    """I-IPOD with learned sensor reliability (st carries checked/errors across episodes)."""
    env = H.Env(real, t, rho); env.cost = 0; env.known = {}; env.prov = {}
    read_vals = {}
    def read(i):
        v = noisy_read(env, i, noise, rng); read_vals[i] = v
        env.known[i] = v; env.prov[i] = 'OBSERVED'; env.trace.append(('read', i, 'OBSERVED'))
    def trust_record():
        eps_up = (st['err'] + 1) / (st['checked'] + 20)
        return eps_up * env.h < 0.02
    def learn_from_receipt(rows):
        for i, v in read_vals.items():
            st['checked'] += 1; st['err'] += v != rows[i]
    read(0)
    for _ in range(300):
        rec = env.record(); b, p = env.best(); cand = rec if rec is not None else b
        if rec is not None:
            if trust_record():
                return env, env.commit(rec, False), 'VERIFIED'
            if env.test(rec):
                learn_from_receipt(rec); return env, env.commit(rec, True), 'VERIFIED'
            j = env.trace[-1][2]
            if j in read_vals: st['checked'] += 1; st['err'] += 1
            continue
        if cand is not None and p >= .75:
            if env.test(cand):
                learn_from_receipt(cand); return env, env.commit(cand, True), 'VERIFIED'
            j = env.trace[-1][2]
            if j in read_vals and read_vals[j] != env.real[j]: st['checked'] += 1; st['err'] += 1
            continue
        i = env.next_unread()
        if i is None: break
        read(i)
    return env, False, 'UNKNOWN'

def main2():
    rr = random.Random(32)
    tr32 = [(r, c, rr.randrange(c)) for r, c in ((rr.randint(1, 32), rr.randint(1, 32)) for _ in range(400))]
    t = R.solver(S.learn('B3', tr32, 32)[0])
    res = {}
    for noise in (0.0, 0.05):
        rng = random.Random(7); st = dict(checked=0, err=0); cost = wrong = false_ver = n = 0
        for nd in (1, 2, 3):
            nreg, ntot = 1, 2
            for k, rows in C.tasks(random.Random(300 + nd), 250, nd):
                env, ok, word = agent2(rows, t, nreg / ntot, noise, rng, st)
                cost += env.cost; wrong += not ok; false_ver += (word == 'VERIFIED' and not ok); n += 1
                nreg += k == 'regular'; ntot += 1
        key = f'noise={noise} I-IPOD learned reliability'
        res[key] = dict(mean_cost=round(cost / n, 2), wrong=wrong, false_verified=false_ver,
                        learned_error_rate=round(st['err'] / max(1, st['checked']), 4))
        print(key, res[key], flush=True)
    a, b = res['noise=0.0 I-IPOD learned reliability'], res['noise=0.05 I-IPOD learned reliability']
    res['PASS'] = a['wrong'] == 0 and a['mean_cost'] <= 9.82 and b['wrong'] == 0 and b['false_verified'] == 0
    print('PASS (flat at 5% noise had 172 wrong)', res['PASS'])
    (HERE / 'g7b_results.json').write_text(json.dumps(res, indent=1), encoding='utf-8')

if __name__ == '__main__':
    main2()
