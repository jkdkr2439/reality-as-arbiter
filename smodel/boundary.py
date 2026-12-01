"""Phase 10: boundary diagnosis and tool-switch, after the author's Box-in-Sphere Atlas (Part V).
When the default route does not reach VERIFIED, the boundary type is read from cheap signals on the layer counts
(rules fixed in ARCHITECTURE.md before any run) and one switch is applied:
  dC -> larger family budget        dP -> alternative proof shape, or model-truth without a formal premise
  dL -> estimate (LIKELY)           dR -> representation change: log_b of the layer (LIKELY)
Usage: python -m smodel.boundary stuck      (oracle: every switch on every stuck case; G47/G48)"""
import json, math, random, sys, time
from smodel.engine import solve, make_premise, C, X, PKG

RANK = {'UNKNOWN': 1, 'LIKELY': 2, 'VERIFIED': 3}
SWITCH_OF = {'dC': 'C', 'dP': 'P', 'dL': 'L', 'dR': 'R'}


def layers(spec, upto=14):
    p = make_premise(spec, 0)
    if 'counts' in p: upto = min(upto, len(p['counts']))
    return [C.layer(p, k) for k in range(1, upto + 1)]

def signals(v):
    r = [v[i + 1] / v[i] if v[i] else float('inf') for i in range(len(v) - 1)]     # r[i] = v(k+1)/v(k), k = i+1
    r7, r13 = r[6], r[12]
    rising = all(r[i + 1] >= r[i] for i in range(6, 12))
    slope = math.log(v[13] / v[12]) / math.log(14 / 13) if v[12] > 0 and v[13] > 0 else float('inf')
    return dict(r7=round(r7, 3), r13=round(r13, 3), rising=rising, loglog_slope=round(slope, 3))

DEGREE_RULE = 'fdorder'          # G51 may replace it with the rule chosen on the environment data

def fd_order(v, maxd=12):
    for d in range(0, maxd + 1):
        if len(set(v)) == 1 and len(v) >= 2: return d
        v = [b - a for a, b in zip(v, v[1:])]
    return 99

def degree_signal(spec, rule):
    if rule == 'slope14':
        s = signals(layers(spec)); return s['loglog_slope'] > 5.5, f"log-log slope {s['loglog_slope']}"
    if rule == 'slope24':
        v = layers(spec, 24); sl = math.log(v[23] / v[22]) / math.log(24 / 23) if v[22] > 0 and v[23] > 0 else float('inf')
        return sl > 5.5, f'log-log slope at k = 23..24 {round(sl, 3)}'
    d = fd_order(layers(spec)); return d > 5, f'finite-difference order {d if d < 99 else ">12"}'

def diagnose(spec, entry, rule=None):
    rule = rule or DEGREE_RULE
    if 'counts' in spec: return 'dP', 'no formal premise (counts only)'
    if entry.get('lean_note'): return 'dP', 'substrate passed, kernel rejected the generic proof'
    s = signals(layers(spec))
    if s['rising'] and s['r13'] > 1.5 * s['r7']: return 'dL', f"super-exponential: ratio rises {s['r7']} -> {s['r13']}"
    if s['r13'] > 9.5: return 'dC', f"geometric base above the budget: ratio {s['r13']}"
    hi, why = degree_signal(spec, rule)
    if hi: return 'dC', f'polynomial degree above the budget: {why}'
    return 'dR', 'no class fits and growth is inside the budget'


# ---------------- switches
def switch_C(spec, pid):
    return solve(spec, pid=pid, budget='big')

def switch_P(spec, pid, entry):
    if 'counts' in spec:                                  # no axioms to change: model-truth, the status stays
        return dict(entry, note='model-truth: no formal premise, claim stays at its substrate status')
    return solve(spec, pid=pid, proof='alt')

def switch_L(spec, pid, entry):
    if 'counts' in spec: return dict(entry, note='estimate needs counts beyond n = 14')
    p = make_premise(spec, 0)
    ratios = [C.S(p, n) / C.layer(p, n) for n in range(10, 31)]
    if all(a >= b for a, b in zip(ratios, ratios[1:])) and ratios[-1] - 1 <= (ratios[0] - 1) / 2:   # (ratio - 1) falls toward 0
        return dict(entry, status='LIKELY', claim=f'S(n) / a(n) -> 1  (a(n) = layer n; ratio {ratios[-1]:.4f} at n = 30)',
                    evidence='substrate only: S(n)/a(n) - 1 decreasing on n = 10..30 and halved (an estimate, not a closed form)')
    return dict(entry, note='estimate refuted: S(n) / a(n) does not approach 1')

def switch_R(spec, pid, entry):
    v = layers(spec, 14)
    for b in range(2, 10):
        w = [round(math.log(x, b)) if x > 0 else None for x in v]
        if None in w or any(b ** e != x for e, x in zip(w, v)): continue
        cls = X.classify(lambda k: w[k - 1])
        if cls[0].startswith('POLY') and ' + ' not in cls[0]:
            return dict(entry, status='LIKELY', claim=f'log_{b} a(k) is of class {cls[0]} (law of the layer; no closed form for S)',
                        evidence=f'substrate only: representation log_{b} of the layer, fit k = 1..7, predicted k = 8..14')
    return dict(entry, note='no representation log_b (b = 2..9) of the layer falls in a class')

def apply_switch(name, spec, pid, entry):
    if name == 'C': return switch_C(spec, pid)
    if name == 'P': return switch_P(spec, pid, entry)
    if name == 'L': return switch_L(spec, pid, entry)
    return switch_R(spec, pid, entry)

def solve_with_switch(spec, pid=0, lean=True):
    """default route; on failure, diagnose the boundary and apply its switch (G46). Ledger keeps both."""
    e = solve(spec, pid=pid, lean=lean)
    if e['status'] == 'VERIFIED' or not lean: return e
    b, why = diagnose(spec, e)
    out = apply_switch(SWITCH_OF[b], spec, pid, e)
    if RANK[out['status']] < RANK[e['status']]: out = e
    out = dict(out, boundary=b, boundary_signal=why, switch=SWITCH_OF[b], status_before_switch=e['status'])
    return out


# ---------------- G47 stuck set (fixed seed 10)
def stuck_set(seed=10):
    rng, out, seen = random.Random(seed), [], set()
    def add(kind, spec):
        key = json.dumps(spec, sort_keys=True)
        if key in seen: return False
        seen.add(key); out.append(dict(spec, kind=kind)); return True
    def seen_rule():
        f = rng.choice(C.SEEN); return C.FAMILIES[f][1](*C.FAMILIES[f][0](rng)).replace('K', 'k')
    n = 0
    while n < 10:                                         # degree 6-8
        fs = [f'(k+{rng.randint(0, 3)})' for _ in range(rng.randint(6, 8))]
        r = '*'.join(sorted(fs)).replace('(k+0)', 'k'); n += add('degree 6-8', dict(name=f'degree 6-8: {r}', blocks=[r]))
    n = 0
    while n < 10:                                         # base 10-16, 5 alone and 5 with a seen polynomial block
        a, b = rng.randint(1, 3), rng.randint(10, 16)
        g = (f'{a}*' if a > 1 else '') + f'{b}^(k-1)'
        bl = [g] if n < 5 else [g, seen_rule()]
        n += add('base 10-16', dict(name='base 10-16: ' + ' + '.join(bl), blocks=bl))
    n = 0
    while n < 10:                                         # super-exponential
        t = rng.choice(['(k+{a})^k', 'k^(k+{a})', '{b}^(k*k)', '(k+{a})^k+k', '{b}^(k*k-k)'])
        r = t.format(a=rng.randint(0, 3), b=rng.randint(2, 3))
        n += add('super-exponential', dict(name=f'super-exponential: {r}', blocks=[r]))
    n = 0
    while n < 10:                                         # counts only (no formal premise)
        bl = [seen_rule()] if rng.random() < .6 else [f'{rng.randint(1, 3)}*{rng.randint(2, 5)}^(k-1)', seen_rule()]
        p = make_premise(dict(blocks=bl), 0)
        n += add('counts only', dict(name='counts only (' + ' + '.join(bl) + ')', counts=[C.S(p, k) for k in range(1, 15)]))
    return out


def oracle():
    import os
    os.environ['SMODEL_NO_LIBRARY'] = '1'
    from smodel.selftest import audit
    rows = []
    for i, case in enumerate(stuck_set()):
        spec = {k: v for k, v in case.items() if k != 'kind'}; pid = 9500 + i
        t = time.time(); e0 = solve(spec, pid=pid); t0 = time.time() - t
        row = dict(name=case['name'], kind=case['kind'], default=e0['status'], default_seconds=round(t0, 1))
        if e0['status'] != 'VERIFIED':
            b, why = diagnose(spec, e0); row.update(boundary=b, signal=why, predicted=SWITCH_OF[b])
            res = {}
            for sw in 'CPLR':
                t = time.time(); e = apply_switch(sw, spec, pid, e0); dt = time.time() - t
                ok = e['status'] != 'VERIFIED' or audit(spec, e)
                res[sw] = dict(status=e['status'], seconds=round(dt, 1), audit_ok=ok, claim=e.get('claim'))
            row['switches'] = res
            best = max(RANK[r['status']] for r in res.values())
            row['gold'] = sorted(sw for sw, r in res.items() if RANK[r['status']] == best) if best > RANK[e0['status']] else ['none']
            pred = 'none' if (b == 'dP' and 'counts' in spec) else row['predicted']
            row['prediction'] = pred
            row['correct'] = pred in row['gold']
            if not row['correct']:
                from smodel.engine import mismatch
                mismatch('diagnosis_mismatch', premise=case['name'], predicted=pred, gold=row['gold'], signal=why,
                         evidence='oracle: every switch run; ' + ', '.join(f"{k}={v['status']}" for k, v in res.items()))
            row['diagnosed_status'] = res[row['predicted']]['status'] if pred != 'none' else e0['status']
            row['diagnosed_seconds'] = round(t0 + (res[row['predicted']]['seconds'] if pred != 'none' else 0), 1)
            row['blind_seconds'] = round(t0 + sum(r['seconds'] for r in res.values()), 1)
        rows.append(row)
        print(i, row['kind'], row['default'], row.get('boundary'), row.get('gold'), row.get('correct'), flush=True)
    st = [r for r in rows if 'gold' in r]
    golds = [g for r in st for g in r['gold']]
    majority = max(set(golds), key=golds.count) if golds else None
    res = dict(n=len(rows), stuck=len(st), default_verified=len(rows) - len(st),
               accuracy=round(sum(r['correct'] for r in st) / len(st), 3) if st else None,
               majority_label=majority, majority_accuracy=round(sum(majority in r['gold'] for r in st) / len(st), 3) if st else None,
               by_kind={k: dict(n=sum(r['kind'] == k for r in st), correct=sum(r['correct'] for r in st if r['kind'] == k),
                                diagnosed_verified=sum(r['diagnosed_status'] == 'VERIFIED' for r in st if r['kind'] == k))
                        for k in sorted({r['kind'] for r in rows})},
               confusion={f"{r['boundary']}->{'/'.join(r['gold'])}": 0 for r in st},
               false_verified=[r['name'] for r in st for sw, x in r['switches'].items() if not x['audit_ok']],
               super_exponential_verified=sum(1 for r in st if r['kind'] == 'super-exponential'
                                              for x in r['switches'].values() if x['status'] == 'VERIFIED'),
               diagnosed_seconds=round(sum(r['diagnosed_seconds'] for r in st), 1),
               blind_seconds=round(sum(r['blind_seconds'] for r in st), 1), rows=rows)
    t0 = sum(r['default_seconds'] for r in st)                # G48 compares switching time (default run excluded)
    res['diagnosed_switch_seconds'] = round(res['diagnosed_seconds'] - t0, 1)
    res['blind_switch_seconds'] = round(res['blind_seconds'] - t0, 1)
    for r in st: res['confusion'][f"{r['boundary']}->{'/'.join(r['gold'])}"] += 1
    dv = sum(r['diagnosed_status'] == 'VERIFIED' for r in st if r['kind'] in ('degree 6-8', 'base 10-16'))
    res['degree_base_verified'] = dv + sum(1 for r in rows if 'gold' not in r and r['kind'] in ('degree 6-8', 'base 10-16'))
    res['PASS'] = bool(st) and res['accuracy'] >= .8 and res['accuracy'] >= res['majority_accuracy'] + .2 \
        and res['degree_base_verified'] >= 18 and not res['false_verified'] and res['super_exponential_verified'] == 0 \
        and res['diagnosed_switch_seconds'] <= .5 * res['blind_switch_seconds']
    (PKG / 'runs' / 'boundary_stuck.json').write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != 'rows'}, indent=1))
    return res


# ---------------- G51: the degree rule chosen on environment data, tested on a fresh stuck set
def neighbours(seed=30, n=40):
    rng, out, seen = random.Random(seed), [], set()
    while len(out) < n:                                   # neighbours of the mismatches: degree 6-8, offsets 0-6
        fs = [f'(k+{rng.randint(0, 6)})' for _ in range(rng.randint(6, 8))]
        r = '*'.join(sorted(fs)).replace('(k+0)', 'k')
        if r not in seen: seen.add(r); out.append(dict(name=f'degree 6-8: {r}', blocks=[r], kind='degree 6-8'))
    return out

def label(cases, base_pid):
    """default route + every switch on every case -> gold labels (the environment's signal)."""
    rows = []
    for i, case in enumerate(cases):
        spec = {k: v for k, v in case.items() if k != 'kind'}; pid = base_pid + i
        e0 = solve(spec, pid=pid)
        row = dict(spec=spec, kind=case['kind'], default=e0['status'], lean_note=bool(e0.get('lean_note')))
        if e0['status'] != 'VERIFIED':
            res = {sw: apply_switch(sw, spec, pid, e0)['status'] for sw in 'CPLR'}
            best = max(RANK[v] for v in res.values())
            row['gold'] = sorted(sw for sw, v in res.items() if RANK[v] == best) if best > RANK[e0['status']] else ['none']
        rows.append(row); print(i, case['kind'], row['default'], row.get('gold'), flush=True)
    return rows

def score(rows, rule):
    st = [r for r in rows if 'gold' in r]; ok = 0
    for r in st:
        b, _ = diagnose(r['spec'], dict(lean_note=r['lean_note']) if r['lean_note'] else {}, rule)
        pred = 'none' if (b == 'dP' and 'counts' in r['spec']) else SWITCH_OF[b]
        ok += pred in r['gold']
    return round(ok / len(st), 3) if st else None, len(st)

def g51():
    import os
    os.environ['SMODEL_NO_LIBRARY'] = '1'
    env = neighbours() + [c for c in stuck_set(30) if True][:40]
    env_rows = label(env, 30000)
    pool = {r: score(env_rows, r) for r in ('slope14', 'slope24', 'fdorder')}
    chosen = max(pool, key=lambda r: (pool[r][0], r == 'slope14'))       # ties keep the current rule
    fresh_rows = label(stuck_set(11), 31000)                              # generated after the choice
    fresh = {r: score(fresh_rows, r) for r in ('slope14', chosen)}
    res = dict(env_cases=len(env), env_accuracy=pool, chosen=chosen, fresh_accuracy=fresh,
               PASS=fresh[chosen][0] >= .95 and fresh[chosen][0] >= fresh['slope14'][0])
    (PKG / 'runs' / 'g51_diagnosis_rule.json').write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1))


# ---------------- G53: counts-only premises, fresh set, truth checked against the hidden rule on n = 0..30
def g53(seeds=(10, 11)):
    import os
    os.environ['SMODEL_NO_LIBRARY'] = '1'
    from smodel.selftest import audit
    out = {}
    for seed in seeds:
        rows = []
        for i, case in enumerate(c for c in stuck_set(seed) if c['kind'] == 'counts only'):
            body, parts, depth, cur = case['name'][len('counts only ('):-1], [], 0, ''
            for i2, ch in enumerate(body):                    # split on ' + ' at bracket depth 0 only
                depth += (ch == '(') - (ch == ')')
                if depth == 0 and body[i2:i2 + 3] == ' + ': parts.append(cur); cur = ''; continue
                cur += ch
            parts.append(cur); hidden = dict(blocks=[p.strip(' +') for p in parts])
            e = solve(dict(name=case['name'], counts=case['counts']), pid=32000 + 100 * seed + i)
            true = bool(e.get('formula')) and audit(hidden, e)
            rows.append(dict(name=case['name'], status=e['status'], route=e.get('route'), claim=e.get('claim'), true_to_hidden_rule=true))
            print(seed, i, e['status'], true, case['name'], flush=True)
        out[seed] = dict(n=len(rows), likely=sum(r['status'] == 'LIKELY' for r in rows),
                         true=sum(r['true_to_hidden_rule'] for r in rows), rows=rows)
    res = dict(sets=out, PASS=all(v['likely'] == v['n'] == v['true'] for v in out.values()))
    (PKG / 'runs' / 'g53_counts_only.json').write_text(json.dumps(res, indent=1))
    print(json.dumps({s: {k: v for k, v in d.items() if k != 'rows'} for s, d in out.items()}), res['PASS'])


if __name__ == '__main__':
    if sys.argv[1] == 'stuck': oracle()
    if sys.argv[1] == 'g51': g51()
    if sys.argv[1] == 'g53': g53()
