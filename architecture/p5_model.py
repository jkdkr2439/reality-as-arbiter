"""G27/G28: the Proposer. Small encoder-decoder transformer: input = counts S(1..7) as digit tokens, output = copies c
and an expression (prefix tokens of the organism's grammar). Trained on filtered lineage data plus dreams
(expressions the organism imagines, whose counts the substrate computes - verified by construction).
Usage: python p5_model.py train <minutes> | python p5_model.py sample <split> <K>"""
import json, math, pickle, random, sys, time
from pathlib import Path
import torch, torch.nn as nn
import p5_core as C
from p5_data import load_premises, RUN

torch.set_num_threads(4)
IN_VOCAB = ['<pad>', '<sep>'] + list('0123456789')
OUT_VOCAB = ['<pad>', '<bos>', '<eos>'] + [f'c{c}' for c in range(1, C.CMAX + 1)] + list(C.OPS) + C.LEAVES
II = {t: i for i, t in enumerate(IN_VOCAB)}; OI = {t: i for i, t in enumerate(OUT_VOCAB)}
MAX_IN, MAX_OUT = 48, 34
CKPT = RUN / 'proposer.pt'


NF = 6
def enc_in(seq):
    """what the substrate shows per layer n: total count S(n), the layer's own count p(n), their logs and shares."""
    p = [seq[0]] + [b - a for a, b in zip(seq, seq[1:])]
    sl = lambda x: math.copysign(math.log1p(abs(x)), x) / 10
    return [[sl(s), sl(q), sl(s / seq[-1]) * 10, sl(q / max(1, abs(p[-1]))) * 10,
             (n + 1) / 7, sl(s) / math.log1p(n + 1)] for n, (s, q) in enumerate(zip(seq, p))]

def enc_out(c, prefix):
    toks = ['<bos>', f'c{c}'] + prefix + ['<eos>']
    if len(toks) > MAX_OUT: return None
    return [OI[t] for t in toks] + [0] * (MAX_OUT - len(toks))


class Proposer(nn.Module):
    def __init__(self, d=128, layers=2, heads=4):
        super().__init__()
        self.ein = nn.Sequential(nn.Linear(NF, d), nn.GELU(), nn.Linear(d, d)); self.eout = nn.Embedding(len(OUT_VOCAB), d)
        self.pin = nn.Parameter(torch.randn(7, d) * .02); self.pout = nn.Parameter(torch.randn(MAX_OUT, d) * .02)
        self.tf = nn.Transformer(d, heads, layers, layers, 4 * d, 0.1, batch_first=True)
        self.head = nn.Linear(d, len(OUT_VOCAB))
    def forward(self, x, y):
        L = y.shape[1]
        mask = torch.triu(torch.full((L, L), float('-inf')), 1)
        h = self.tf(self.ein(x) + self.pin, self.eout(y) + self.pout[:L], tgt_mask=mask,
                    tgt_key_padding_mask=(y == 0))
        return self.head(h)


# ---------------- dreams: imagined expressions, counted by the substrate
def dream(T_items, rng):
    while True:
        e = rng.choice(T_items)
        if rng.random() < .5:                                      # compose two imagined pieces
            o = rng.choice(['+', '*', 'INV_ADD']); e = (o, e, rng.choice(T_items))
        try: V = [C.ev(e, n) for n in C.FIT_N]
        except C.Undefined: continue
        if min(V) <= 0 or V[-1] > 10 ** 7 or C.size(e) > 30: continue
        c = rng.choice([1, 1, 2, 3, 4, 6, 12, 24])
        if any(v % c for v in V): c = 1
        return [v // c for v in V], c, e


def batches(real, T_items, rng, bs=64, dream_frac=.7):
    while True:
        X, Y = [], []
        while len(X) < bs:
            if rng.random() < dream_frac:
                S_, c, e = dream(T_items, rng)
            else:
                S_, c, e = rng.choice(real)
            y = enc_out(c, C.prefix(e))
            if y: X.append(enc_in(S_)); Y.append(y)
        yield torch.tensor(X, dtype=torch.float32), torch.tensor(Y)


def is_val(i): return i % 10 == 0           # validation premises: never trained on; used only to pick checkpoints

def real_data(split='train', extra=None):
    d = {p['id']: p for p in load_premises()[split]}
    rows = [json.loads(l) for l in (RUN / f'data_{split}.jsonl').read_text().splitlines() if l.strip()]
    out = [(C.seq(d[r['id']], C.FIT_N), r['c'], C.from_prefix(r['expr'])) for r in rows if r['expr'] and not is_val(r['id'])]
    if extra and extra.exists():
        out += [(r['seq'], r['c'], C.from_prefix(r['expr'])) for r in map(json.loads, extra.read_text().splitlines()) if r.get('seq')]
    return out


def train(minutes, extra=None):
    rng = random.Random(0); torch.manual_seed(0)
    T = pickle.load(open(RUN / 'enum_table.pkl', 'rb'))
    T_items = [e for e in T.values() if 3 <= C.size(e) <= 8]; del T
    real = real_data('train', extra)
    m = Proposer(); opt = torch.optim.AdamW(m.parameters(), 3e-4, weight_decay=.01)
    step = 0
    if CKPT.exists():
        ck = torch.load(CKPT); m.load_state_dict(ck['model']); opt.load_state_dict(ck['opt']); step = ck['step']
    print('params', sum(p.numel() for p in m.parameters()), 'real', len(real), 'start step', step, flush=True)
    m.train(); t0 = time.time(); lossf = nn.CrossEntropyLoss(ignore_index=0); run = 0
    for X, Y in batches(real, T_items, rng):
        logits = m(X, Y[:, :-1]); loss = lossf(logits.reshape(-1, logits.shape[-1]), Y[:, 1:].reshape(-1))
        opt.zero_grad(); loss.backward(); nn.utils.clip_grad_norm_(m.parameters(), 1.0); opt.step()
        step += 1; run = .98 * run + .02 * loss.item() if step > 1 else loss.item()
        if step % 200 == 0: print('step', step, 'loss', round(run, 3), round(time.time() - t0), 's', flush=True)
        if time.time() - t0 > minutes * 60: break
    torch.save(dict(model=m.state_dict(), opt=opt.state_dict(), step=step), CKPT)


@torch.no_grad()
def propose(m, S_, K, temp=1.0):
    """K sampled candidates (c, expression) for one premise; returns unique parsable ones."""
    x = torch.tensor([enc_in(S_)] * K, dtype=torch.float32)
    y = torch.full((K, 1), OI['<bos>'])
    done = torch.zeros(K, dtype=torch.bool)
    for _ in range(MAX_OUT - 1):
        logits = m(x, y)[:, -1] / temp
        nxt = torch.multinomial(torch.softmax(logits, -1), 1).squeeze(1)
        nxt[done] = 0
        y = torch.cat([y, nxt[:, None]], 1); done |= nxt == OI['<eos>']
        if done.all(): break
    out = {}
    for row in y.tolist():
        toks = [OUT_VOCAB[i] for i in row[1:]]
        if '<eos>' not in toks: continue
        toks = toks[:toks.index('<eos>')]
        if not toks or not toks[0].startswith('c'): continue
        try: e = C.from_prefix(toks[1:])
        except (ValueError, StopIteration, RuntimeError, KeyError): continue
        out.setdefault(C.show(e), (int(toks[0][1:]), e))
    return list(out.values())


def sample(split, K, ids=None, tag=None):
    m = Proposer(); m.load_state_dict(torch.load(CKPT)['model']); m.eval(); torch.manual_seed(int(__import__("os").environ.get("P5_SEED", "1")))
    prem = load_premises()[split]
    if ids is not None: prem = [p for p in prem if p['id'] in ids]
    rows = []; t0 = time.time()
    for p in prem:
        cands = propose(m, C.seq(p, C.FIT_N), K)
        best = None
        for c, e in cands:                      # c is re-measured by the substrate, never trusted from the model
            miss, c2 = C.score(e, C.seq(p, C.FIT_N))
            if miss == 0 and C.holdout_ok(p, e, c2) and (best is None or C.size(e) < C.size(best[1])): best = (c2, e)
        rows.append(dict(id=p['id'], c=best[0] if best else None, expr=C.prefix(best[1]) if best else None, evals=len(cands)))
    print(split, 'K', K, 'solved', sum(r['expr'] is not None for r in rows), '/', len(rows), round(time.time() - t0), 's', flush=True)
    (RUN / f"model_{tag or split}_K{K}.json").write_text(json.dumps(rows))
    return rows


def validate(K=128):
    rows = [json.loads(l) for l in (RUN / 'data_train.jsonl').read_text().splitlines() if l.strip()]
    ids = {r['id'] for r in rows if is_val(r['id']) and r['expr']}
    return sum(r['expr'] is not None for r in sample('train', K, ids=ids, tag='val'))


def cycle(tag, segments, minutes, extra=None):
    bf = RUN / f'best_{tag}.json'
    best = json.loads(bf.read_text())['val'] if bf.exists() else -1
    for _ in range(segments):
        train(minutes, extra)
        v = validate()
        print(tag, 'validation solved', v, flush=True)
        if v > best:
            best = v; torch.save(torch.load(CKPT), RUN / f'proposer_{tag}_best.pt')
            bf.write_text(json.dumps(dict(val=v, step=torch.load(CKPT)['step'])))
    return best


if __name__ == '__main__':
    if sys.argv[1] == 'cycle': cycle(sys.argv[2], int(sys.argv[3]), float(sys.argv[4]), Path(sys.argv[5]) if len(sys.argv) > 5 else None)
    elif sys.argv[1] == 'train': train(float(sys.argv[2]), Path(sys.argv[3]) if len(sys.argv) > 3 else None)
    else: sample(sys.argv[2], int(sys.argv[3]))
