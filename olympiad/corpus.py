"""Phase 17 corpus: formal problems with Lean 4 proofs -> records (id, source, header, statement, proof).
python olympiad/corpus.py  -> olympiad/runs/corpus.jsonl + split (seed 73)"""
import json, random, re
from pathlib import Path

HERE = Path(__file__).resolve().parent; DATA = HERE / 'data'; RUNS = HERE / 'runs'; RUNS.mkdir(exist_ok=True)


def strip_comments(s):
    s = re.sub(r'/-.*?-/', '', s, flags=re.S)
    return '\n'.join(l.split('--')[0].rstrip() for l in s.split('\n'))


def split_theorem(src):
    """(header, statement up to ':= by', proof body) or None."""
    src = strip_comments(src)
    m = re.search(r'^(theorem|lemma)\s', src, re.M)
    if not m: return None
    header, rest = src[:m.start()], src[m.start():]
    k = rest.find(':= by')
    if k < 0: return None
    body = rest[k + len(':= by'):]
    lines = [l for l in body.split('\n') if l.strip()]
    if not lines: return None
    ind = min(len(l) - len(l.lstrip()) for l in lines)
    return header.strip(), rest[:k].strip(), '\n'.join(l[ind:] for l in lines)


def load():
    import pyarrow.parquet as pq
    out = []
    for r in pq.read_table(DATA / 'goedel_wb_proofs.parquet').to_pylist():
        t = split_theorem(r['full_proof'])
        if t: out.append(dict(id=r['problem_id'], source='lean_workbook_goedel', header=t[0], statement=t[1], proof=t[2]))
    for i, l in enumerate(open(DATA / 'deepseek_prover_v1.jsonl', encoding='utf-8')):
        d = json.loads(l)
        t = split_theorem(d['header'] + '\n' + d['formal_statement'] + d['formal_proof'])
        if t: out.append(dict(id=f"dsp1_{d['name']}_{i}", source='deepseek_prover_v1', header=t[0], statement=t[1], proof=t[2]))
    return out


if __name__ == '__main__':
    recs = load()
    rng = random.Random(73); idx = list(range(len(recs))); rng.shuffle(idx)
    held = set(idx[: len(idx) // 5])
    with open(RUNS / 'corpus.jsonl', 'w', encoding='utf-8') as f:
        for i, r in enumerate(recs): f.write(json.dumps(dict(r, split='heldout' if i in held else 'train'), ensure_ascii=False) + '\n')
    print(len(recs), 'records;', len(held), 'held-out')
