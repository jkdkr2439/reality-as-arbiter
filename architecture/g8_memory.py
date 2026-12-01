"""G8: in-context accumulation vs external verified memory over a 10x longer run."""
import json, math, random, sys
from pathlib import Path
import torch, torch.nn as nn
HERE = Path(__file__).resolve().parent
torch.manual_seed(0); torch.set_num_threads(4)
NKEY, NVAL = 400, 16
KEY0, VAL0, TAG0 = 0, NKEY, NKEY + NVAL
VER, HYP, QRY = TAG0, TAG0 + 1, TAG0 + 2
VOCAB = TAG0 + 3

def history(n, rng, p_hyp=.25):
    keys = rng.sample(range(NKEY), n); facts = {k: rng.randrange(NVAL) for k in keys}
    seq = []
    for k in keys:
        items = [(k, facts[k], VER)]
        if rng.random() < p_hyp: items.append((k, rng.choice([v for v in range(NVAL) if v != facts[k]]), HYP))
        rng.shuffle(items)
        for kk, v, tag in items: seq += [KEY0 + kk, VAL0 + v, tag]
    q = rng.choice(keys)
    return seq + [QRY, KEY0 + q], facts[q], seq, facts, q

def sinus(L, d):
    pos = torch.arange(L)[:, None]; i = torch.arange(0, d, 2)
    pe = torch.zeros(L, d); pe[:, 0::2] = torch.sin(pos / 10000 ** (i / d)); pe[:, 1::2] = torch.cos(pos / 10000 ** (i / d)); return pe

class Reader(nn.Module):
    """one token per fact: emb(key) + emb(value) + emb(tag); query = emb(key) + emb(QRY)."""
    def __init__(s, d=64):
        super().__init__(); s.d = d; s.emb = nn.Embedding(VOCAB, d)
        s.enc = nn.TransformerEncoder(nn.TransformerEncoderLayer(d, 4, 128, 0.0, batch_first=True), 2)
        s.out = nn.Linear(d, NVAL)
    def forward(s, x):
        B, L = x.shape; facts = x[:, :L - 2].reshape(B, -1, 3)
        h = s.emb(facts).sum(2); q = (s.emb(x[:, -1]) + s.emb(x[:, -2]))[:, None]
        h = torch.cat([h, q], 1) + sinus(h.shape[1] + 1, s.d); return s.out(s.enc(h)[:, -1])

def batch(n, bs, rng):
    xs, ys = [], []
    for _ in range(bs):
        x, y, *_ = history(n, rng); xs.append(x); ys.append(y)
    L = max(map(len, xs)); xs = [[VER] * (L - len(x)) + x for x in xs]    # left-pad with a neutral tag
    return torch.tensor(xs), torch.tensor(ys)

if __name__ == '__main__':
    rng = random.Random(1); m = Reader(); opt = torch.optim.Adam(m.parameters(), 5e-4)
    STEPS = 12000; CK = HERE / 'g8_ckpt.pt'; start = 0
    if CK.exists():
        ck = torch.load(CK); m.load_state_dict(ck['m']); opt.load_state_dict(ck['o']); start = ck['step']; rng.seed(start)
    import time; t0 = time.time()
    for step in range(start, STEPS):
        if time.time() - t0 > 480:
            torch.save(dict(m=m.state_dict(), o=opt.state_dict(), step=step), CK); print('PAUSED at', step, flush=True); sys.exit(3)
        n = min(16, 2 + (14 * step) // (STEPS // 2)) if step < STEPS // 2 else rng.randint(2, 16)
        x, y = batch(n, 48, rng); loss = nn.functional.cross_entropy(m(x), y)
        opt.zero_grad(); loss.backward(); opt.step()
        if step % 1000 == 999:
            m.eval()
            with torch.no_grad():
                xv, yv = batch(16, 200, random.Random(step)); acc = (m(xv).argmax(1) == yv).float().mean().item()
            m.train(); print('step', step + 1, 'n', n, 'loss', round(loss.item(), 3), 'acc@16', round(acc, 3), flush=True)
            torch.save(dict(m=m.state_dict(), o=opt.state_dict(), step=step + 1), CK)
    m.eval(); res = {}
    trng = random.Random(99)
    for n in (16, 32, 64, 160):
        ok_a = ok_b = 0; N = 400
        with torch.no_grad():
            for i in range(0, N, 50):
                xs, ys, recs = [], [], []
                for _ in range(50):
                    x, y, seq, facts, q = history(n, trng); xs.append(x); ys.append(y)
                    store = {}
                    for j in range(0, len(seq), 3):                       # B: write only receipt-backed facts
                        if seq[j + 2] == VER: store[seq[j] - KEY0] = seq[j + 1] - VAL0
                    recs.append([KEY0 + q, VAL0 + store[q], VER, QRY, KEY0 + q] if q in store else [QRY, KEY0 + q])
                L = max(map(len, xs)); xa = torch.tensor([[VER] * (L - len(x)) + x for x in xs])
                ok_a += (m(xa).argmax(1) == torch.tensor(ys)).sum().item()
                Lb = max(map(len, recs)); xb = torch.tensor([[VER] * (Lb - len(r)) + r for r in recs])
                ok_b += (m(xb).argmax(1) == torch.tensor(ys)).sum().item()
        res[n] = dict(in_context=round(ok_a / N, 3), external_verified=round(ok_b / N, 3))
        print(f'{n:4d} facts ({n // 16}x): in-context {res[n]["in_context"]:.3f} | external verified memory {res[n]["external_verified"]:.3f}', flush=True)
    res['PASS'] = res[160]['in_context'] < res[16]['in_context'] and res[160]['external_verified'] >= res[16]['in_context']
    print('PASS', res['PASS'])
    (HERE / 'g8b_results.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
