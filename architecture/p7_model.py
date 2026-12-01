"""G37: the whole-premise proposer retrained with a new information source: premises solved by decomposition beyond
the teacher (enumeration). Same model family as G27 (p5_model), output length 44 tokens, own checkpoint.
Usage: python p7_model.py prep | cycle <minutes> | eval <seed>"""
import json, os, sys
from pathlib import Path
import p5_model as M
import p5_core as C
from p5_data import load_premises, RUN

OUT = C.HERE / 'p7_run'
M.MAX_OUT = 44
M.CKPT = OUT / 'proposer_g37.pt'
EXTRA = OUT / 'extra_train.jsonl'

if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'prep':
        P = {p['id']: p for p in load_premises()['train']}
        teacher = {json.loads(l)['id'] for l in (RUN / 'data_train.jsonl').read_text().splitlines() if json.loads(l)['expr']}
        rows = json.loads((OUT / 'decomp_train.json').read_text())['rows']
        n = 0
        with open(EXTRA, 'w') as f:
            for r in rows:
                if r['expr'] and r['id'] not in teacher and not M.is_val(r['id']):
                    f.write(json.dumps(dict(id=r['id'], c=r['c'], expr=r['expr'], seq=C.seq(P[r['id']], C.FIT_N))) + '\n'); n += 1
        print('new whole-premise examples beyond the teacher (validation premises excluded):', n)
    elif cmd == 'cycle':
        M.cycle('g37', 1, float(sys.argv[2]), EXTRA)
    elif cmd == 'eval':
        import torch
        torch.save(torch.load(RUN / 'proposer_g37_best.pt'), M.CKPT)
        os.environ['P5_SEED'] = sys.argv[2]
        M.sample('heldout', 512, tag=f'g37_s{sys.argv[2]}')
