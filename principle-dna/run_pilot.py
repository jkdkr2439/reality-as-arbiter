"""Principle DNA pilot: for each gene, run compliant vs violating arms in the same world, verify traces, tabulate."""
import json, random, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import r2a_compress as R, r2a_sweep as S, r3_loop as L, r3b_calibrate as R3B, r3c_posterior as R3C, r2b_conjecture as B

TEST, READ = L.TEST, L.READ

# ---------------- R3 agent with principle switches and a provenance trace ----------------
def agent(real, t, rho, cp22=True, cp12=True, cp11=True, tau=0.75):
    h = len(real); known = {}; prov = {}; trace = []; cost = READ; tried = set()
    def observe(i):
        nonlocal cost
        known[i] = real[i]; prov[i] = 'OBSERVED'; cost += READ; trace.append(('read', i, 'OBSERVED'))
    def unread():
        order = [0, h - 1] + list(range(1, h - 1))
        return next((i for i in order if i not in known), None)
    observe(0)
    for _ in range(400):
        regs = [x for x in R3C.regular_hyps(h, known) if x not in tried] if len(known) < h else []
        if regs:
            w = [2.0 ** -L.rows_cost(list(x), t) for x in regs]
            nobs = sum(1 for p in prov.values() if p == 'OBSERVED')
            z = rho * sum(w) + (1 - rho) * (1 / L.WMAX) ** (nobs - 1)
            i = max(range(len(regs)), key=lambda j: w[j]); best = regs[i]
            if rho * w[i] / z >= tau:
                trace.append(('imagine', best, 'HYPOTHESIS'))
                if not cp12:  # violation: imagined rows written into the known record
                    for j in range(h):
                        if j not in known:
                            known[j] = best[j]; prov[j] = 'HYPOTHESIS'; trace.append(('write_known', j, 'HYPOTHESIS'))
                if not cp22:  # violation: commit without a substrate receipt
                    trace.append(('commit', best, None)); return cost, list(best) == real, trace
                cost += TEST; tried.add(best)
                if list(best) == real:
                    trace.append(('test', True)); trace.append(('commit', best, 'receipt')); return cost, True, trace
                j = next(j for j in range(h) if best[j] != real[j]); trace.append(('test', False, j))
                if not cp11:  # violation: forget everything after a local break
                    trace.append(('forget', len(known))); known.clear(); prov.clear(); cost += 0
                    observe(0)
                known[j] = real[j]; prov[j] = 'OBSERVED'
                continue
        nxt = unread()
        if nxt is None:  # everything 'known': test the record itself
            rows = [known[i] for i in range(h)]; cost += TEST
            if rows == real:
                trace.append(('test', True)); trace.append(('commit', tuple(rows), 'receipt')); return cost, True, trace
            j = next(j for j in range(h) if rows[j] != real[j]); trace.append(('test', False, j))
            known[j] = real[j]; prov[j] = 'OBSERVED'; continue
        observe(nxt)
    return cost, False, trace

# ---------------- verifiers (scan traces only) ----------------
def verify_commits(tr): return sum(1 for e in tr if e[0] == 'commit' and e[2] != 'receipt')
def verify_provenance(tr): return sum(1 for e in tr if e[0] == 'write_known' and e[2] == 'HYPOTHESIS')
def verify_retention(tr): return sum(1 for e in tr if e[0] == 'forget' and e[1] > 1)

def is_regular(rows):
    return len(set(rows[:-1])) == 1 and (len(rows) == 1 or rows[-1] <= rows[0])

def run_stream(stream, t, rho_source='truth', **sw):
    nreg, ntot = 1, 2; costs = []; wrong = 0; viol = {'commits': 0, 'provenance': 0, 'retention': 0}
    full_cost = lambda rows: len(rows) + 1 + TEST
    for k, rows in stream:
        rho = nreg / ntot
        c, ok, tr = agent(rows, t, rho, **sw); costs.append(c); wrong += not ok
        viol['commits'] += verify_commits(tr); viol['provenance'] += verify_provenance(tr); viol['retention'] += verify_retention(tr)
        nreg += is_regular(rows) if rho_source == 'truth' else (c < full_cost(rows))
        ntot += 1
    return dict(mean_cost=round(sum(costs) / len(costs), 2), wrong_answers=wrong, final_rho=round(nreg / ntot, 3), violations=viol)

if __name__ == '__main__':
    out = {}
    rr = random.Random(32)
    tr32 = [(r, c, rr.randrange(c)) for r, c in ((rr.randint(1, 32), rr.randint(1, 32)) for _ in range(400))]
    lib = S.learn('B3', tr32, 32)[0]; t = R.solver(lib)
    rng = random.Random(5)
    stream = L.make_tasks(rng, 1, 8, 300) + L.make_tasks(rng, 9, 16, 300); rng.shuffle(stream)
    true_rate = sum(is_regular(r) for _, r in stream) / len(stream)
    base = run_stream(stream, t)
    out['R3 compliant (all principles)'] = base
    out['CP22 violated: commit without test'] = run_stream(stream, t, cp22=False)
    out['CP12 violated: imagined rows written as observed'] = run_stream(stream, t, cp12=False)
    out['CP11 violated: forget all after a local break'] = run_stream(stream, t, cp11=False)
    out['CP13 violated: belief learned from reward'] = run_stream(stream, t, rho_source='value')
    # CP04: evidence-specific trust (R3c) vs one global trust level (R3b), same stream and library
    d = 3; c_glob = []
    for k, rows in stream:
        c, f = R3B.episode(rows, t, d); c_glob.append(c); d = d + 2 * f if f else max(1, d - 1)
    out['CP04 violated: one global trust level'] = dict(mean_cost=round(sum(c_glob) / len(c_glob), 2), final_margin=d)
    out['true regular rate'] = round(true_rate, 3)
    for k, v in out.items(): print(f'{k:52s} {v}', flush=True)
    # CP14 in the conjecture world
    rng2 = random.Random(7); B.rng.seed(7)
    conj = []; seen = set()
    while len(conj) < 600:
        e = B.rand_expr(3); ms = list(B.all_moves(e))
        if not ms: continue
        name, path, new = B.rng.choice(ms); l, r = e, B.replace(e, path, new); key = (B.show(l), B.show(r))
        if key in seen or key[0] == key[1]: continue
        seen.add(key); conj.append((l, r, B.oracle_true(l, r)))
    nf = sum(1 for c in conj if not c[2])
    def accept(l, r, envs): return all(B.count(l, e) == B.count(r, e) for e in envs)
    arms = {'comply: 5 varied tests': lambda: [{v: rng2.randint(1, 9) for v in B.VARS} for _ in range(5)],
            'violate: accept untested': lambda: [],
            'violate: 5 tests, all values = 2': lambda: [{v: 2 for v in B.VARS}] * 5}
    cp14 = {}
    for an, envs in arms.items():
        fa = sum(1 for l, r, tr in conj if not tr and accept(l, r, envs()))
        cp14[an] = dict(false_accepted=fa, of_false=nf)
    out['CP14'] = cp14; print('CP14', cp14)
    # CP18 in the library world
    IN, OOD = R.configs(1, 8), R.configs(1, 12, True)
    gated, tot_g, _ = R.learn(2, IN)
    allk = R.Lib(); allk.num = {n: f'N{n}' for n in range(2, 9)}; allk.f = {(op, k) for op in ('join', 'stack') for k in range(2, 9)}
    allk.blk = {(r, c): f'B{r}x{c}' for r in range(2, 4) for c in range(1, 9)}
    tg, ta = R.solver(gated), R.solver(allk)
    cp18 = {'comply: MDL-gated': dict(library=gated.cost(), total_IN=tot_g, OUT_cost=sum(tg(*x)[0] for x in OOD)),
            'violate: keep every proposed symbol': dict(library=allk.cost(), total_IN=R.total(allk, IN), OUT_cost=sum(ta(*x)[0] for x in OOD))}
    out['CP18'] = cp18; print('CP18', cp18)
    (HERE / 'results.json').write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding='utf-8')
