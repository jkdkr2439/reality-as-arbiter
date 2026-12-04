"""G80: PutnamBench problems with an answer slot. Candidate answers (never the reference answer in the file's comment):
Prop -> True / False; ℕ, ℤ, ℝ -> the statement's constants, small integers, simple fractions. Each answer is put into
the solution definition and the theorem is attempted with the levels; the kernel accepts answer and proof together."""
import json, os, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import leancheck as LC, structure as S, g77

HERE = Path(__file__).resolve().parent; RUNS = Path(os.environ.get('OLY_RUNS', HERE / 'runs'))
SMALL = [str(v) for v in range(0, 11)] + ['-1', '-2', '1/2', '1/3', '2/3', '3/2', '1/4']


def answers(ty, statement):
    ty = re.sub(r'\s+', ' ', ty).strip()
    if ty == 'Prop': return ['True', 'False']
    if ty in ('ℕ', 'ℤ', 'ℝ', 'ℚ'):
        vals = list(dict.fromkeys(S.statement_numbers(statement) + SMALL))
        if ty == 'ℕ': vals = [v for v in vals if re.fullmatch(r'\d+', v)]
        if ty == 'ℤ': vals = [v for v in vals if re.fullmatch(r'-?\d+', v)]
        return vals[:12]
    return []


def main(width=20):
    R = [json.loads(l) for l in open(RUNS / 'corpus.jsonl', encoding='utf-8')]
    if (RUNS / 'corpus_numina.jsonl').exists(): R += [json.loads(l) for l in open(RUNS / 'corpus_numina.jsonl', encoding='utf-8')]
    store = S.mine(R); rt = S.Retriever(R); del R
    probs = [p for p in g77.putnam() if p['needs_answer']]
    jobs, meta = [], {}
    for p in probs:
        m = re.search(r'abbrev\s+(\S+_solution)\s*:\s*(.+?)\s*:=\s*sorry', p['preamble'], re.S)
        if not m: continue
        name, ty = m.group(1), m.group(2)
        avs = answers(ty, p['statement'])
        if not avs: continue
        pf = S.first_of(S.gen_all(p['statement'], store, rt)[:width]) or 'norm_num'
        pf = 'first\n  | (simp [' + name + '])\n  | (norm_num [' + name + '])\n  | (unfold ' + name + '\n     ' + pf.replace('\n', '\n     ') + ')'
        rest = p['preamble'][:m.start()] + p['preamble'][m.end():]
        for i, v in enumerate(avs):
            pre = rest + f'\nabbrev {name} : {ty} := {v}\n'
            jobs.append(([((p['id'], v), p['statement'], pf)], f"g80_{p['id']}_{i}", pre))
            meta[(p['id'], v)] = ty
    print(len(probs), 'answer problems,', len(jobs), 'files', flush=True)
    res = {}
    for r, _ in LC.check_many(jobs, hb=2000000): res.update(r)
    ok = sorted({f'{pid} = {v}' for (pid, v), r in res.items() if r['ok']})
    out = dict(problems=len(probs), tried=len({pid for pid, _ in meta}), files=len(jobs), verified=ok,
               types={t: sum(1 for (_, _), tt in meta.items() if tt == t) for t in set(meta.values())})
    (RUNS / 'g80_putnam_answers.json').write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding='utf-8')
    print(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == '__main__':
    main()
