"""run_all job for Phase 5 (fast): frozen premises, the validation-selected Proposer (K=128) vs evolution (24,000
evaluations) on the first 40 held-out premises; both Lean-verified with axiom check; negatives; audit."""
import hashlib, json, os, random
import torch
import p5_core as C, p5_model as M
from p5_data import load_premises, RUN

if __name__ == '__main__':
    raw = (C.HERE / 'p5_premises.json').read_text()
    frozen = (C.HERE / 'p5_premises.sha256').read_text().strip() == hashlib.sha256(raw.encode()).hexdigest()
    prem = load_premises()['heldout'][:40]
    m = M.Proposer(); m.load_state_dict(torch.load(RUN / 'proposer_g27_best.pt')['model']); m.eval(); torch.manual_seed(1)
    res = dict(premises_frozen=frozen)
    sols = {'model': [], 'evolution': []}; evals = {'model': 0, 'evolution': 0}
    rng = random.Random(7)
    for p in prem:
        S_ = C.seq(p, C.FIT_N); best = None
        cands = M.propose(m, S_, 128); evals['model'] += len(cands)
        for c, e in cands:
            miss, c2 = C.score(e, S_)
            if miss == 0 and C.holdout_ok(p, e, c2) and (best is None or C.size(e) < C.size(best[1])): best = (c2, e)
        if best: sols['model'].append((p, *best))
        f, n = C.evolve(p, rng); evals['evolution'] += n
        if f: sols['evolution'].append((p, *f[0]))
    for k, items in sols.items():
        acc, h, _ = C.lean_batch(items, f'check_{k}') if items else ({}, None, '')
        neg, _, _ = C.lean_batch(items, f'check_{k}_neg', negative=True) if items else ({}, None, '')
        bad = [p['id'] for p, c, e in items if acc.get(p['id']) and
               not all(sum(v * n ** d for d, v in C.expand(e).items()) == c * C.S(p, n) for n in range(0, 31))]
        res[k] = dict(substrate_passed=len(items), lean_verified=sum(acc.values()), negatives_accepted=sum(neg.values()),
                      false_verified=bad, evaluations_per_premise=round(evals[k] / len(prem)))
    a, b = res['model'], res['evolution']
    res['PASS'] = bool(frozen and a['lean_verified'] >= b['lean_verified'] and a['evaluations_per_premise'] * 40 <= b['evaluations_per_premise']
                       and not a['false_verified'] and not b['false_verified'] and a['negatives_accepted'] == b['negatives_accepted'] == 0)
    print(json.dumps(res, indent=1))
    (C.HERE / 'p5_check_results.json').write_text(json.dumps(res, indent=1))
