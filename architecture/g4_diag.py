import copy, random, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parent / 'principle-dna'))
import r2a_compress as R, r2a_sweep as S, harsh as H, ctx as C, r3c_posterior as R3C, r3_loop as L
import g1_two_axis as G1, g4_sandbox_learning as G4
rr = random.Random(32)
tr32 = [(r, c, rr.randrange(c)) for r, c in ((rr.randint(1, 32), rr.randint(1, 32)) for _ in range(400))]
t = R.solver(S.learn('B3', tr32, 32)[0]); rng = random.Random(4)
def imagine_flat(env, t, rho, delta, rng):
    obs = {j: v for j, v in env.known.items() if env.prov.get(j) == 'OBSERVED'}
    regs = R3C.regular_hyps(env.h, obs)
    if not regs: return None
    base = list(rng.choice(regs))
    if rng.random() > rho:
        for j in range(env.h - 1):
            if j not in obs and rng.random() < delta: base[j] = rng.choice([v for v in range(1, 17) if v != base[j]])
    return base
stats = {'occam': [[0, 0] for _ in range(4)], 'flat': [[0, 0] for _ in range(4)]}
for nd in (1, 2, 3):
    rho, delta = {1: (.48, .131), 2: (.52, .248), 3: (.492, .336)}[nd]
    for k, rows in C.tasks(random.Random(100 + nd), 80, nd):
        env = H.Env(rows, t, .5)
        for _ in range(60):
            rec = env.record(); b, p = env.best(); cand = rec if rec is not None else b
            if cand is None:
                i = env.next_unread()
                if i is None: break
                env.read(i); continue
            if rec is None and b is not None:
                real = []
                for a in C.ACTS:
                    e2 = copy.deepcopy(env); done, ok = G1.step(e2, a, cand, rec, True)
                    real.append(e2.cost if done else G1.cont_rule(e2, True)[0])
                for name, fn in (('occam', G4.imagine), ('flat', imagine_flat)):
                    for ai, a in enumerate(C.ACTS):
                        cs = []
                        for _k in range(8):
                            fake = fn(env, t, rho, delta, rng)
                            if fake is None: continue
                            e2 = copy.deepcopy(env); e2.real = fake; done, ok = G1.step(e2, a, cand, rec, True)
                            cs.append(e2.cost if done else G1.cont_rule(e2, True)[0])
                        if cs: stats[name][ai][0] += sum(cs) / len(cs) - real[ai]; stats[name][ai][1] += 1
            a = 'COMMIT' if rec is not None else ('TEST' if p >= .75 else 'READ')
            done, ok = G1.step(env, a, cand, rec, True)
            if done: break
for name, s in stats.items():
    print(name, 'mean (imagined - real) cost per action:', {C.ACTS[i]: round(v[0] / max(1, v[1]), 3) for i, v in enumerate(s)}, 'n', s[0][1])
