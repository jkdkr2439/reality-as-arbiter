"""G29: Lean verification of held-out solutions (model vs evolution vs systematic search), negatives, audit.
Model results must already exist (p5_run/model_<tag>_K512.json)."""
import json, sys
import p5_core as C
from p5_data import load_premises, RUN

def rows_of(path, key=None):
    d = json.loads(path.read_text())
    return d[key] if key else d

if __name__ == '__main__':
    tag = sys.argv[1] if len(sys.argv) > 1 else 'g27best'
    P = {p['id']: p for k, v in load_premises().items() for p in v}
    methods = {'model': rows_of(RUN / f'model_{tag}_K512.json'),
               'evolution': rows_of(RUN / 'evo_baseline.json', 'heldout'),
               'search': [json.loads(l) for l in (RUN / 'data_heldout.jsonl').read_text().splitlines() if l.strip()]}
    res = {}
    for name, rows in methods.items():
        items = [(P[r['id']], r['c'], C.from_prefix(r['expr'])) for r in rows if r['expr']]
        acc, h, _ = C.lean_batch(items, f'verify_{name}') if items else ({}, None, '')
        neg, _, _ = C.lean_batch(items, f'verify_{name}_neg', negative=True) if items else ({}, None, '')
        audit = [i for i, (p, c, e) in zip(acc, items)
                 if acc[i] and not all(sum(v * n ** d for d, v in C.expand(e).items()) == c * C.S(p, n) for n in range(0, 31))]
        evals = [r.get('evals', r.get('lookups')) for r in rows]
        res[name] = dict(substrate_passed=len(items), lean_verified=sum(acc.values()), negatives_accepted=sum(neg.values()),
                         false_verified=audit, mean_evaluations=round(sum(evals) / len(evals)), lean_sha256=h)
        print(name, res[name], flush=True)
    m, e = res['model'], res['evolution']
    res['PASS'] = bool(m['lean_verified'] >= e['lean_verified'] and m['mean_evaluations'] * 40 <= e['mean_evaluations']
                       and not m['false_verified'] and m['negatives_accepted'] == 0 and e['negatives_accepted'] == 0)
    (RUN.parent / 'p5_results.json').write_text(json.dumps(res, indent=1))
    print('PASS', res['PASS'])
