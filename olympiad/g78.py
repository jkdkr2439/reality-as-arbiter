"""G78: intermediate facts as sub-problems. For each problem left unsolved by the levels: candidate facts are solved as
their own problems; the target is re-solved with the proven facts as hypotheses; the composed proof is kernel-checked.
main(tag, seed, N, dedupe) reads the unsolved problems of an earlier g75 run with that tag."""
import json, os, random, re, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import leancheck as LC, structure as S

HERE = Path(__file__).resolve().parent; RUNS = Path(os.environ.get('OLY_RUNS', HERE / 'runs'))


def main(tag='g75', seed=75, N=400, dedupe=False, F=12, width=24, source='neighbors'):
    R = [json.loads(l) for l in open(RUNS / 'corpus.jsonl', encoding='utf-8')]
    train = [r for r in R if r['split'] == 'train']; held = [r for r in R if r['split'] == 'heldout']
    if dedupe:
        seen = {r['statement'].split(':', 1)[-1].strip() for r in train}
        held = [r for r in held if r['statement'].split(':', 1)[-1].strip() not in seen]
    probs = random.Random(seed).sample(held, N)
    store = S.mine(train); rt = S.Retriever(train); T = S.mine_fact_templates(train); del R
    solved = set()
    for f in RUNS.glob(f'{tag}_L*_results.json'):
        solved |= {k.rsplit('#', 1)[0] for k, v in json.loads(f.read_text(encoding='utf-8')).items() if v['ok']}
    todo = [p for p in probs if p['id'] not in solved]
    print(tag, 'unsolved', len(todo), flush=True)
    # stage A: each candidate fact as its own problem
    items, fmap = [], {}
    for p in todo:
        fps = rt.neighbor_facts(p['statement'], 16, F) if source == 'neighbors' else S.fact_problems(p['statement'], T, F)
        for j, (fact, st) in enumerate(fps):
            c = S.first_of(S.gen_all(st, store, rt)[:width])
            if c: items.append(((p['id'], j), st, c)); fmap[(p['id'], j)] = (fact, c)
    print('stage A facts', len(items), flush=True)
    resA = {}
    for r, _ in LC.check_many([(items[b:b + 20], f'{tag}_g78A_{b // 20}') for b in range(0, len(items), 20)], hb=2000000): resA.update(r)
    proven = {}
    for (pid, j), v in resA.items():
        if v['ok']: proven.setdefault(pid, []).append(fmap[(pid, j)])
    print('problems with >= 1 proven fact', len(proven), 'facts proven', sum(len(v) for v in proven.values()), flush=True)
    # stage B+C: target with proven facts as hypotheses; composed proof checked
    itemsB = []
    for p in todo:
        fs = proven.get(p['id'], [])[:6]
        if not fs: continue
        hyps = [(f'hF{i}', f) for i, (f, _) in enumerate(fs)]
        st2 = S.with_hyps(p['statement'], hyps)
        final = S.first_of(S.gen_all(st2, store, rt)[:width])
        if not final: continue
        haves = '\n'.join(f'have hF{i} : {f} := by\n  ' + pf.replace('\n', '\n  ') for i, (f, pf) in enumerate(fs))
        itemsB.append(((p['id'], 0), p['statement'], haves + '\n' + final))
    print('stage C composed', len(itemsB), flush=True)
    resB = {}
    for r, _ in LC.check_many([(itemsB[b:b + 10], f'{tag}_g78C_{b // 10}') for b in range(0, len(itemsB), 10)], hb=4000000): resB.update(r)
    new = sorted({pid for (pid, _), v in resB.items() if v['ok']})
    out = dict(tag=tag, seed=seed, sample=N, unsolved_before=len(todo), facts_tried=len(items), facts_proven=sum(len(v) for v in proven.values()),
               problems_with_fact=len(proven), composed=len(itemsB), solved_new=len(new), solved_ids=new,
               total_after=N - len(todo) + len(new), rate_after=round((N - len(todo) + len(new)) / N, 3))
    out['source'] = source
    (RUNS / f'{tag}_g78_{source}.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
    print(json.dumps({k: v for k, v in out.items() if k != 'solved_ids'}, indent=1))


if __name__ == '__main__':
    main()
