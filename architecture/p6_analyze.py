"""G30-G34 analysis: classes per (variant, context) for C (imagined) and real A; actions, scoped rules, spend."""
import json, math
from pathlib import Path
import p6_struct as P

RUN = P.RUN
KIND = {'V1b': 'remove', 'V1': 'remove', 'V2': 'remove', 'V5': 'remove', 'V7': 'remove', 'V8': 'remove', 'V6': 'add',
        'V3': 'order', 'V4': 'order', 'V9': 'order'}
ACTION = {
    'remove': {'BREAKS_TRUTH': 'keep (necessary for truth)', 'COSTLIER': 'keep (saves cost)',
               'SAME': 'redundant here', 'CHEAPER': 'harmful here: drop'},
    'add':    {'BREAKS_TRUTH': 'never add', 'COSTLIER': 'do not add (redundant cost)', 'SAME': 'redundant',
               'CHEAPER': 'add in this context'},
    'order':  {'BREAKS_TRUTH': 'order matters: keep base order', 'COSTLIER': 'order matters: keep base order',
               'SAME': 'order-insensitive (parallel ok)', 'CHEAPER': 'new order better here'},
}


def load(mode):
    return {(c['variant'], c['ctx']): c for c in map(json.loads, (RUN / f'cells_{mode}.jsonl').read_text().splitlines())}


def classify(cells):
    out = {}
    for (v, ctx), c in cells.items():
        if v == 'V0 base': continue
        b = cells[('V0 base', ctx)]
        d = [x - y for x, y in zip(c['costs'], b['costs'])]; n = len(d); m = sum(d) / n
        se = math.sqrt(sum((x - m) ** 2 for x in d) / (n - 1) / n)
        thr = max(2 * se, .02 * sum(b['costs']) / n)
        err, berr = c['wrong'] + c['false_verified'], b['wrong'] + b['false_verified']
        if err > berr: cls = 'BREAKS_TRUTH'
        elif abs(m) < thr: cls = 'SAME'
        else: cls = 'CHEAPER' if m < 0 else 'COSTLIER'
        margin = abs(m) / thr
        uncertain = (cls == 'BREAKS_TRUTH' and err - berr <= 2) or (cls != 'BREAKS_TRUTH' and .5 < margin < 2)
        out[(v, ctx)] = dict(cls=cls, mean_diff=round(m, 2), thr=round(thr, 2), errors=err, base_errors=berr, uncertain=uncertain)
    return out


if __name__ == '__main__':
    R, I = load('real'), load('imagined')
    cr, ci = classify(R), classify(I)
    ctxs = list(P.CONTEXTS); vs = [v for v in P.VARIANTS if v != 'V0 base']
    res = dict(graph={f'{a} | {b}': P.relation(a, b) for a in P.STAGES for b in P.STAGES if a < b})
    # table
    print(f"{'variant':34s}" + ''.join(f'{c:>16s}' for c in ctxs))
    for v in vs:
        print(f'{v:34s}' + ''.join(f"{ci[(v, c)]['cls'][:8] + '/' + cr[(v, c)]['cls'][:8]:>16s}" for c in ctxs))
    print('(C imagined / real)')
    agree = [ci[k]['cls'] == cr[k]['cls'] for k in cr]
    res['agreement_all'] = round(sum(agree) / len(agree), 3)
    res['agreement_by_context'] = {c: round(sum(ci[(v, c)]['cls'] == cr[(v, c)]['cls'] for v in vs) / len(vs), 3) for c in ctxs}
    res['base_breaks'] = {c: R[('V0 base', c)]['wrong'] + R[('V0 base', c)]['false_verified'] for c in ctxs}
    # G31
    noisy_ctx = [c for c in ctxs if P.CONTEXTS[c]['noise'] > 0]
    def both(v, pred): return pred(ci, v) and pred(cr, v)
    g31 = dict(
        missing_reader_feedback=both('V1 -reader_feedback', lambda t, v: any(t[(v, c)]['cls'] == 'BREAKS_TRUTH' for c in noisy_ctx)),
        calibration_needed=both('V2 -calibrate', lambda t, v: any(t[(v, c)]['cls'] in ('BREAKS_TRUTH', 'COSTLIER') for c in ctxs))
                           or both('V9 calibrate after deploy', lambda t, v: any(t[(v, c)]['cls'] in ('BREAKS_TRUTH', 'COSTLIER') for c in ctxs)),
        double_read_redundant=both('V6 +double_read', lambda t, v: t[(v, 'old')]['cls'] == 'COSTLIER'),
        parallel_pair_same=both('V4 swap hooks (parallel pair)', lambda t, v: all(t[(v, c)]['cls'] == 'SAME' for c in ctxs)))
    g31['g12_ablation_breaks_extra'] = both('V1b reader assumes perfect sensor (G12 ablation)', lambda t, v: any(t[(v, c)]['cls'] == 'BREAKS_TRUTH' for c in noisy_ctx))
    res['G31'] = g31; res['G31_PASS'] = all(v for k, v in g31.items() if k != 'g12_ablation_breaks_extra')
    # G32 actions + scoped rules (from C's classes)
    actions, scoped = {}, {}
    for v in vs:
        k = KIND[v.split()[0]]
        actions[v] = {c: ACTION[k][ci[(v, c)]['cls']] for c in ctxs}
        if len(set(ci[(v, c)]['cls'] for c in ctxs)) > 1:
            scoped[v] = {c: f"{ci[(v, c)]['cls']} -> {actions[v][c]}" for c in ctxs}
    res['actions'] = actions; res['scoped_rules'] = scoped
    res['missing_mechanism_flags'] = [c for c in ctxs if I[('V0 base', c)]['wrong'] + I[('V0 base', c)]['false_verified'] > 0]
    res['G32_PASS'] = all(len(a) == len(ctxs) for a in actions.values())
    # G33: send only uncertain cells; chosen structure by classes; scalar choice
    sent = [k for k in ci if ci[k]['uncertain']]
    res['G33_spend'] = f'{len(sent)}/{len(ci)}'
    decided = {k: (cr[k]['cls'] if k in sent else ci[k]['cls']) for k in ci}
    res['G33_decision_agreement'] = round(sum(decided[k] == cr[k]['cls'] for k in ci) / len(ci), 3)
    chosen = {}
    for c in ctxs:                     # per context: base, minus removals that are SAME/CHEAPER everywhere, plus scoped adds
        pick = 'V0 base'
        for v in vs:
            k = KIND[v.split()[0]]
            if k == 'add' and decided[(v, c)] == 'CHEAPER': pick = v
        chosen[c] = pick
    res['chosen_structure'] = chosen
    res['chosen_real_errors'] = sum(R[(chosen[c], c)]['wrong'] + R[(chosen[c], c)]['false_verified'] for c in ctxs)
    mean_cost = {v: sum(sum(R[(v, c)]['costs']) / len(R[(v, c)]['costs']) for c in ctxs) / len(ctxs) for v in P.VARIANTS}
    sc = min(mean_cost, key=mean_cost.get)
    res['scalar_choice'] = dict(variant=sc, mean_cost=round(mean_cost[sc], 2), base_mean_cost=round(mean_cost['V0 base'], 2),
                                real_errors=sum(R[(sc, c)]['wrong'] + R[(sc, c)]['false_verified'] for c in ctxs))
    res['G33_PASS'] = len(sent) <= .5 * len(ci) and res['G33_decision_agreement'] >= .8 and res['chosen_real_errors'] == 0
    # G34: round 1 all real -> per-context trust; round 2 keep imagined where trusted and certain
    r1 = [(v, c) for v in P.ROUND1 for c in ctxs]
    trust = {c: sum(ci[(v, c)]['cls'] == cr[(v, c)]['cls'] for v in P.ROUND1) / len(P.ROUND1) for c in ctxs}
    r2 = [(v, c) for v in P.ROUND2 for c in ctxs]
    send2 = [k for k in r2 if trust[k[1]] < .8 or ci[k]['uncertain']]
    kept = [k for k in r2 if k not in send2]
    missed = [k for k in kept if cr[k]['cls'] == 'BREAKS_TRUTH' and ci[k]['cls'] != 'BREAKS_TRUTH']
    res['G34'] = dict(trust_by_context=trust, round2_spend=f'{len(send2)}/{len(r2)}', kept=len(kept),
                      kept_agreement=round(sum(ci[k]['cls'] == cr[k]['cls'] for k in kept) / max(1, len(kept)), 3),
                      missed_breaks=[f'{v} @ {c}' for v, c in missed])
    res['G34_PASS'] = not missed and res['G34']['kept_agreement'] >= .8
    res['disagreements'] = {f'{v} @ {c}': f"C {ci[(v, c)]['cls']} ({ci[(v, c)]['mean_diff']}) / real {cr[(v, c)]['cls']} ({cr[(v, c)]['mean_diff']})"
                            for v, c in cr if ci[(v, c)]['cls'] != cr[(v, c)]['cls']}
    (HERE := Path(__file__).resolve().parent / 'p6_results.json').write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k not in ('graph', 'actions')}, indent=1))
