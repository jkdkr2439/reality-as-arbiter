"""G79: NuminaMath-LEAN proofs -> records, minus every problem that matches a miniF2F or PutnamBench statement.
python olympiad/corpus_numina.py -> runs/corpus_numina.jsonl, runs/g79_contamination.json"""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import corpus as K, structure as S, g77

HERE = Path(__file__).resolve().parent; RUNS = HERE / 'runs'; DATA = HERE / 'data'


def norm(statement):
    body = statement.split(':', 1)[1] if ':' in statement else statement
    body = re.sub(r'^\s*(theorem|lemma)\s+\S+', '', statement)
    return re.sub(r'\s+', '', body)


def main():
    import pyarrow.parquet as pq
    recs = []
    for r in pq.read_table(DATA / 'numina_lean.parquet').to_pylist():
        if not r['formal_proof']: continue
        t = K.split_theorem(r['formal_proof'])
        if t: recs.append(dict(id='numina_' + r['uuid'], source='numina_' + (r['source'] or ''), exam=r['exam'], header=t[0],
                               statement=t[1], proof=t[2], split='train'))
    bench = [p['statement'] for p in g77.minif2f()] + [p['statement'] for p in g77.putnam()]
    bnorm = {norm(s) for s in bench}
    exact = [r for r in recs if norm(r['statement']) in bnorm]
    from sklearn.feature_extraction.text import TfidfVectorizer
    sig = lambda s: S.statement_signature(s)[1]
    vec = TfidfVectorizer(token_pattern=r'\S+', ngram_range=(1, 3), min_df=1, sublinear_tf=True)
    X = vec.fit_transform([sig(r['statement']) for r in recs]); B = vec.transform([sig(s) for s in bench])
    sim = (X @ B.T).max(axis=1).toarray().ravel()
    near = {i for i, v in enumerate(sim) if v >= 0.9}
    drop = {r['id'] for r in exact} | {recs[i]['id'] for i in near}
    keep = [r for r in recs if r['id'] not in drop]
    with open(RUNS / 'corpus_numina.jsonl', 'w', encoding='utf-8') as f:
        for r in keep: f.write(json.dumps(r, ensure_ascii=False) + '\n')
    rep = dict(with_proof=len(recs), exact_match_dropped=len(exact), near_dropped=len(near), kept=len(keep),
               examples=[recs[i]['statement'][:160] for i in sorted(near)[:5]])
    (RUNS / 'g79_contamination.json').write_text(json.dumps(rep, indent=1, ensure_ascii=False), encoding='utf-8')
    print(json.dumps(rep, indent=1, ensure_ascii=False))


if __name__ == '__main__':
    main()
