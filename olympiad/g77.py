"""G76 side measurements: miniF2F (test, valid) and PutnamBench with the structure store mined from the whole corpus.
python olympiad/g77.py   (LEAN_BACKEND=modal)"""
import json, os, re, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import leancheck as LC, structure as S

HERE = Path(__file__).resolve().parent; RUNS = Path(os.environ.get('OLY_RUNS', HERE / 'runs'))
DATA = Path(os.environ.get('OLY_DATA', HERE / 'data'))


ALL_LEVELS = False


def gen(statement, store, rt):
    out = []
    for L in (1, 2, 3):
        for c in S.candidates(statement, store, level=L, K=4):
            if c not in out: out.append((L, c))
    for c in rt.candidates(statement, k=8): out.append((4, c))
    for c in rt.candidates_fill(statement, store, k=24)[:12]: out.append((5, c))
    if ALL_LEVELS:
        for L, f in ((6, lambda st: [S.first_of(S.gen_all(st, store, rt, wide=True)[:40])]), (7, lambda st: [S.decomposed_candidate(st, store, rt)]),
                     (10, S.witness_candidates)):
            try: out += [(L, c) for c in f(statement) if c]
            except Exception: pass
    seen, uniq = set(), []
    for L, c in out:
        if c not in seen: seen.add(c); uniq.append((L, c))
    return uniq


def minif2f():
    out = []
    for split in ('Test', 'Valid'):
        for f in sorted((DATA / 'minif2f' / 'MiniF2F' / split).glob('*.lean')):
            m = re.search(r'^theorem[\s\S]*?:=\s*by\s+sorry', f.read_text(encoding='utf-8'), re.M)
            if m: out.append(dict(id=f'{split}/{f.stem}', split=split, statement=re.sub(r':=\s*by\s+sorry\s*$', '', m.group(0)).strip(), preamble=''))
    return out


def putnam():
    out = []
    for f in sorted((DATA / 'putnambench' / 'lean4' / 'src').glob('*.lean')):
        s = '\n'.join(l for l in f.read_text(encoding='utf-8').split('\n') if not l.startswith('import '))
        m = re.search(r'^theorem\s', s, re.M)
        if not m: continue
        pre, th = s[:m.start()], s[m.start():]
        th = re.sub(r'/--[\s\S]*?-/', '', th)
        k = th.rfind(':=')
        out.append(dict(id=f.stem, split='putnam', statement=th[:k].strip(), preamble=re.sub(r'/--[\s\S]*?-/', '', pre).strip(),
                        needs_answer='sorry' in pre))
    return out


def main_extra(which='minif2f,putnam', batch=15):
    """levels 6, 7, 10 on the problems levels 1-5 left unsolved."""
    R = [json.loads(l) for l in open(RUNS / 'corpus.jsonl', encoding='utf-8')]
    store = S.mine(R); rt = S.Retriever(R); del R
    prev = json.loads((RUNS / 'g77_benchmarks.json').read_text(encoding='utf-8'))
    done = {i for v in prev.values() for i in v['solved_ids']}
    probs = (minif2f() if 'minif2f' in which else []) + [p for p in (putnam() if 'putnam' in which else []) if not p['needs_answer']]
    probs = [p for p in probs if p['id'] not in done]
    jobs, meta = [], []
    for p in probs:
        cands = []
        for L, f in ((6, lambda st: [S.first_of(S.gen_all(st, store, rt, wide=True)[:40])]), (7, lambda st: [S.decomposed_candidate(st, store, rt)]),
                     (10, S.witness_candidates)):
            try: cands += [(L, c) for c in f(p['statement']) if c]
            except Exception: pass
        p['levels'] = [L for L, _ in cands]
        if p.get('preamble'):
            jobs.append(([((p['id'], i), p['statement'], c) for i, (L, c) in enumerate(cands)], f"g77x_{p['id']}", p['preamble']))
        else:
            meta += [((p['id'], i), p['statement'], c) for i, (L, c) in enumerate(cands)]
    for b in range(0, len(meta), batch): jobs.append((meta[b:b + batch], f'g77x_m_{b // batch}'))
    print(len(probs), 'unsolved problems', len(jobs), 'files', flush=True)
    res = {}
    for r, sec in LC.check_many(jobs, hb=2000000): res.update(r)
    by_id = {p['id']: p for p in probs}; solved = {}
    for (pid, i), v in res.items():
        if v['ok']: solved[pid] = min(solved.get(pid, 99), by_id[pid]['levels'][i])
    out = {}
    for name in prev:
        sp = {'minif2f_test': 'Test/', 'minif2f_valid': 'Valid/'}.get(name)
        new = sorted(i for i in solved if (sp and i.startswith(sp)) or (not sp and i.startswith('putnam')))
        if name == 'putnam_all' or name == 'putnam_no_answer': new = sorted(i for i in solved if i.startswith('putnam'))
        out[name] = dict(n=prev[name]['n'], levels_1_5=prev[name]['solved'], added_6_7_10=len(new),
                         by_level={L: sum(solved[i] == L for i in new) for L in (6, 7, 10)}, new_ids=new)
        out[name]['solved'] = out[name]['levels_1_5'] + len(new); out[name]['rate'] = round(out[name]['solved'] / out[name]['n'], 3)
    (RUNS / 'g77_benchmarks_extra.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != 'new_ids'} for k, v in out.items()}, indent=1))


def main(which='minif2f,putnam', batch=60, numina=False, out_name='g77_benchmarks.json'):
    R = [json.loads(l) for l in open(RUNS / 'corpus.jsonl', encoding='utf-8')]
    if numina: R += [json.loads(l) for l in open(RUNS / 'corpus_numina.jsonl', encoding='utf-8')]
    store = S.mine(R); rt = S.Retriever(R); del R
    probs = (minif2f() if 'minif2f' in which else []) + (putnam() if 'putnam' in which else [])
    jobs, meta = [], []
    for p in probs:
        cands = gen(p['statement'], store, rt)
        if p.get('preamble'):                              # one file per problem (its own definitions)
            for b in range(0, len(cands), batch):
                ch = cands[b:b + batch]
                jobs.append(([((p['id'], i + b), p['statement'], c) for i, (L, c) in enumerate(ch)], f"{out_name[:3]}_{p['id']}_{b}", p['preamble']))
        else:
            meta += [((p['id'], i), p['statement'], c) for i, (L, c) in enumerate(cands)]
        p['levels'] = [L for L, _ in cands]
    if ALL_LEVELS: batch = 20
    for b in range(0, len(meta), batch): jobs.append((meta[b:b + batch], f'{out_name[:3]}_m_{b // batch}'))
    print(len(probs), 'problems', len(jobs), 'files', flush=True)
    res = {}
    for r, sec in LC.check_many(jobs, hb=2000000 if ALL_LEVELS else 400000): res.update(r)
    solved = {}
    for (pid, i), v in res.items():
        if v['ok']:
            p = next(q for q in probs if q['id'] == pid); L = p['levels'][i]
            solved[pid] = min(solved.get(pid, 9), L)
    out = {}
    for name, sel in (('minif2f_test', lambda p: p['split'] == 'Test'), ('minif2f_valid', lambda p: p['split'] == 'Valid'),
                      ('putnam_all', lambda p: p['split'] == 'putnam'), ('putnam_no_answer', lambda p: p['split'] == 'putnam' and not p['needs_answer'])):
        g = [p for p in probs if sel(p)]
        if not g: continue
        out[name] = dict(n=len(g), solved=sum(p['id'] in solved for p in g),
                         by_level={L: sum(solved.get(p['id']) == L for p in g) for L in (1, 2, 3, 4, 5, 6, 7, 10)},
                         solved_ids=sorted(p['id'] for p in g if p['id'] in solved))
        out[name]['rate'] = round(out[name]['solved'] / len(g), 3)
    (RUNS / out_name).write_text(json.dumps(out, indent=1), encoding='utf-8')
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != 'solved_ids'} for k, v in out.items()}, indent=1))


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'minif2f,putnam')
