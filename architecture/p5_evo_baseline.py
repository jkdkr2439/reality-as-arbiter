"""G29 baseline: evolution (pop 200 x gens 120 = 24,000 evaluations max) on held-out and unseen premises."""
import json, random, sys, time
import p5_core as C
from p5_data import load_premises, RUN
if __name__ == '__main__':
    d = load_premises(); rng = random.Random(7); t0 = time.time(); out = {}
    for split in ('heldout', 'unseen'):
        rows = []
        for p in d[split]:
            f, n = C.evolve(p, rng)
            rows.append(dict(id=p['id'], c=f[0][0] if f else None, expr=C.prefix(f[0][1]) if f else None, evals=n))
        out[split] = rows
        print(split, 'solved', sum(r['expr'] is not None for r in rows), '/', len(rows), round(time.time() - t0), 's', flush=True)
    (RUN / 'evo_baseline.json').write_text(json.dumps(out))
