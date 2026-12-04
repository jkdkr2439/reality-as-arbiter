"""G74-G76: structures mined from train proofs, filled forward on held-out problems, level by level.
python olympiad/g75.py [N]   (held-out sample of N, seed 75)"""
import json, os, random, re, sys, time
from collections import Counter
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import leancheck as LC, structure as S

HERE = Path(__file__).resolve().parent; RUNS = Path(os.environ.get('OLY_RUNS', HERE / 'runs'))


def error_kind(e):
    if e is None: return 'none'
    for k, pat in (('linarith failed', 'linarith failed'), ('heartbeats', 'heartbeats|maximum recursion|timeout'),
                   ('unknown identifier', 'unknown (identifier|constant)'), ('unsolved goals', 'unsolved goals'),
                   ('type mismatch', 'type mismatch|application type mismatch'), ('simp failed', 'simp made no progress|simp failed'),
                   ('omega failed', 'omega could not'), ('ring failed', 'ring failed|ring_nf failed'),
                   ('statement', 'unexpected token|expected')):
        if re.search(pat, e): return k
    return 'other'


RT = {}
def run_level(probs, store, level, tag, K=4, batch=60):
    if level >= 6: batch = 15
    if level == 13: batch = 10
    items = []
    if level == 4: gen = lambda st: RT['rt'].candidates(st, k=8)
    elif level == 5: gen = lambda st: RT['rt'].candidates_fill(st, store, k=24)[:12]
    elif level == 6: gen = lambda st: [c for c in [S.first_of(S.gen_all(st, store, RT['rt'], wide=True)[:40])] if c]
    elif level == 7: gen = lambda st: [c for c in [S.decomposed_candidate(st, store, RT['rt'])] if c]
    elif level == 8: gen = lambda st: RT['rt'].candidates_numbers(st, k=24)[:8]
    elif level == 10: gen = lambda st: S.witness_candidates(st)
    elif level == 13: gen = lambda st: S.ipod_candidates(st, store, RT.get('rt'))
    elif level == 11: gen = lambda st: S.fact_candidates(st, store, RT['facts'])
    elif level == 9: gen = lambda st: [S.with_closers(b, st, RT['closers'], store) for b in RT['partial'].get(st, [])[:6]]
    else: gen = lambda st: S.candidates(st, store, level=level, K=K)
    for p in probs:
        for j, body in enumerate(gen(p['statement'])):
            items.append(((p['id'], j), p['statement'], body))
    res = {}; t = time.time(); todo = []
    for b in range(0, len(items), batch):
        cache = RUNS / 'batches' / f'{tag}_L{level}_{b // batch}.json'; cache.parent.mkdir(exist_ok=True)
        chunk = items[b:b + batch]; sig = [list(k) + [body] for k, _, body in chunk]
        if cache.exists() and json.loads(cache.read_text(encoding='utf-8'))['sig'] == sig:      # resume: same candidates
            res.update({tuple(k): v for k, v in json.loads(cache.read_text(encoding='utf-8'))['res']})
        else:
            todo.append((chunk, f'{tag}_L{level}_{b // batch}', cache, sig))
    print(tag, 'L', level, len(items), 'candidates,', len(todo), 'batches to check', flush=True)
    for (chunk, name, cache, sig), (r, sec) in zip(todo, LC.check_many([(c, n) for c, n, _, _ in todo], hb=(4000000 if level == 13 else 2000000) if level >= 6 else 400000)):
        res.update(r)
        if not any((v['error'] or '').startswith('backend:') for v in r.values()):
            cache.write_text(json.dumps(dict(sig=sig, res=[[list(k), v] for k, v in r.items()])), encoding='utf-8')
        print(tag, 'L', level, name, sum(v['ok'] for v in r.values()), '/', len(r), flush=True)
    solved = {pid for (pid, j), v in res.items() if v['ok']}
    errs = Counter(error_kind(v['error']) for v in res.values() if not v['ok'])
    return solved, errs, len(items), round(time.time() - t), res


def main(N=400, levels='1234', seed=75, tag='g75', dedupe=False):
    global LEVELS
    LEVELS = tuple(int(x) for x in (levels.split(',') if ',' in levels else levels))
    R = [json.loads(l) for l in open(RUNS / 'corpus.jsonl', encoding='utf-8')]
    train = [r for r in R if r['split'] == 'train']; held = [r for r in R if r['split'] == 'heldout']
    t = time.time(); store = S.mine(train); mine_s = round(time.time() - t, 1)
    if set(LEVELS) & {4, 5, 6, 7, 8}: RT['rt'] = S.Retriever(train)
    (RUNS / 'store_l12.json').write_text(json.dumps(store), encoding='utf-8')
    if dedupe:                                            # drop held-out problems whose statement text occurs in train
        seen = {r['statement'].split(':', 1)[-1].strip() for r in train}
        held = [r for r in held if r['statement'].split(':', 1)[-1].strip() not in seen]
    pool = len(held); probs = random.Random(seed).sample(held, N)
    # variant set: held-out problems whose own proof skeleton is stored under the same meaning key
    def own_skel(p):
        ctx = S.context(p['statement']); return str(ctx['key']), S.skeleton(S.abstract(p['proof'], ctx))[0]
    stored = {k: {h for h, _ in v} for k, v in store['skeletons'].items()}
    variant = {p['id'] for p in probs if own_skel(p)[1] in stored.get(own_skel(p)[0], set())}
    ntrain = len(train); train_keep = train if (9 in LEVELS or 11 in LEVELS) else []; del R, train, held; import gc; gc.collect()
    out = dict(seed=seed, dedupe=dedupe, held_pool=pool, train=ntrain, mined=store['n'], mine_seconds=mine_s, sample=N, variant_set=len(variant), levels={})
    if 11 in LEVELS: RT['facts'] = S.mine_facts(train_keep)
    if 9 in LEVELS:                                       # partial candidates (stopped with goals left) from earlier levels
        RT['closers'] = S.mine_closers(train_keep)
        part = {}
        stmt = {p['id']: p['statement'] for p in probs}
        for f in sorted((RUNS / 'batches').glob(f'{tag}_L[1-8]_*.json')):
            c = json.loads(f.read_text(encoding='utf-8')); res = {tuple(k): v for k, v in c['res']}
            for pid, j, body in c['sig']:
                v = res.get((pid, j))
                if v and not v['ok'] and error_kind(v['error']) == 'unsolved goals' and pid in stmt:
                    part.setdefault(stmt[pid], []).append(body)
        RT['partial'] = part
    remaining = probs; solved_all = set()
    for level in LEVELS:
        sv, errs, n_items, sec, res = run_level(remaining, store, level, tag)
        solved_all |= sv
        out['levels'][level] = dict(attempted=len(remaining), candidates=n_items, solved=len(sv), cumulative=len(solved_all),
                                    seconds=sec, stuck_kinds=errs.most_common())
        remaining = [p for p in remaining if p['id'] not in sv]
        (RUNS / f'{tag}_L{level}_results.json').write_text(json.dumps({f'{k[0]}#{k[1]}': v for k, v in res.items()}), encoding='utf-8')
    out['solved'] = len(solved_all); out['rate'] = round(len(solved_all) / N, 3)
    out['variant_solved'] = len(solved_all & variant); out['variant_rate'] = round(len(solved_all & variant) / max(1, len(variant)), 3)
    out['nonvariant_solved'] = len(solved_all - variant)
    (RUNS / f'{tag}_levels.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 400, sys.argv[2] if len(sys.argv) > 2 else '1234')
