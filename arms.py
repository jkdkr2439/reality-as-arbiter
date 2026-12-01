"""Round 1: four arms on the same substrate data; the decoder in substrate.py is the only judge."""
import json, math, random, time, sys
from pathlib import Path
import numpy as np
import torch, torch.nn as nn
from substrate import H, W, TOK, T2I, grid, teacher, check, configs

torch.manual_seed(0); random.seed(0); np.random.seed(0)
torch.set_num_threads(8)
OUT = {}
def say(*a):
    s = ' '.join(str(x) for x in a); print(s, flush=True); OUT.setdefault('log', []).append(s)

rng = random.Random(1)
IN, OOD = configs(1, 8), configs(1, 12, True)
train = [(x, grid(*x, rng=rng)) for x in IN for _ in range(12)]
test_in = [(x, grid(*x, rng=rng)) for x in IN for _ in range(2)]
test_out = [(x, grid(*x, rng=rng)) for x in OOD for _ in range(2)]
say(f'data: train {len(train)} (IN configs {len(IN)}), test IN {len(test_in)}, test OUT {len(test_out)}')

def G(batch):
    return torch.tensor(np.stack([g for _, g in batch]))

# ---------------- A1: MLP grid -> count ----------------
def arm_a1():
    m = nn.Sequential(nn.Flatten(), nn.Linear(H * W, 256), nn.ReLU(), nn.Linear(256, 256), nn.ReLU(), nn.Linear(256, 1))
    opt = torch.optim.Adam(m.parameters(), 1e-3)
    X = G(train).float(); y = torch.tensor([r * c + q for (r, c, q), _ in train]).float()[:, None]
    for ep in range(300):
        perm = torch.randperm(len(X))
        for i in range(0, len(X), 128):
            b = perm[i:i + 128]; loss = ((m(X[b]) - y[b]) ** 2).mean()
            opt.zero_grad(); loss.backward(); opt.step()
    def acc(ds):
        p = m(G(ds).float()).round().squeeze(1)
        t = torch.tensor([r * c + q for (r, c, q), _ in ds]).float()
        return (p == t).float().mean().item()
    return dict(count_in=acc(test_in), count_out=acc(test_out))

# ---------------- A2/A3: transformer grid -> expression ----------------
MAXT = 96
class Seq(nn.Module):
    def __init__(s, d=64):
        super().__init__()
        s.cell = nn.Embedding(2, d); s.pos = nn.Parameter(torch.randn(H * W, d) * .02)
        s.tok = nn.Embedding(len(TOK), d); s.tpos = nn.Parameter(torch.randn(MAXT, d) * .02)
        s.tr = nn.Transformer(d, 4, 2, 2, 128, 0.0, batch_first=True)
        s.out = nn.Linear(d, len(TOK))
    def forward(s, g, t):
        return s.dec(s.enc(g), t)
    def enc(s, g):
        return s.tr.encoder(s.cell(g.flatten(1)) + s.pos)
    def dec(s, mem, t):
        tgt = s.tok(t) + s.tpos[:t.shape[1]]
        mask = s.tr.generate_square_subsequent_mask(t.shape[1])
        return s.out(s.tr.decoder(tgt, mem, tgt_mask=mask))

def tgt_tensor(batch):
    seqs = [[T2I['<bos>']] + [T2I[t] for t in teacher(*x)] + [T2I['<eos>']] for x, _ in batch]
    L = max(map(len, seqs)); return torch.tensor([s + [0] * (L - len(s)) for s in seqs])

def arm_a2a3():
    m = Seq(); opt = torch.optim.Adam(m.parameters(), 1e-3); lossf = nn.CrossEntropyLoss(ignore_index=0)
    t0 = time.time()
    ck = Path('results/a2_model.pt')
    for ep in range(0 if ck.exists() else 40):
        rng.shuffle(train)
        for i in range(0, len(train), 64):
            b = train[i:i + 64]; T = tgt_tensor(b)
            logit = m(G(b), T[:, :-1]); loss = lossf(logit.reshape(-1, len(TOK)), T[:, 1:].reshape(-1))
            opt.zero_grad(); loss.backward(); opt.step()
        if ep % 10 == 9:
            say(f'  A2 epoch {ep + 1}: loss {loss.item():.4f} ({time.time() - t0:.0f}s)')
    if ck.exists():
        m.load_state_dict(torch.load(ck)); say('  A2 model loaded from', ck)
    else:
        Path('results').mkdir(exist_ok=True); torch.save(m.state_dict(), ck)
    m.eval()
    @torch.no_grad()
    def gen(ds, temp=None, k=1):
        res = []
        bs = 64 if k == 1 else 4
        for i in range(0, len(ds), bs):
            b = ds[i:i + bs]; mem = m.enc(G(b)).repeat_interleave(k, 0)
            t = torch.full((len(mem), 1), T2I['<bos>'])
            done = torch.zeros(len(mem), dtype=torch.bool)
            for _ in range(MAXT - 1):
                lg = m.dec(mem, t)[:, -1]
                nx = lg.argmax(-1) if temp is None else torch.multinomial(torch.softmax(lg / temp, -1), 1).squeeze(1)
                nx[done] = 0; t = torch.cat([t, nx[:, None]], 1); done |= nx == T2I['<eos>']
                if done.all(): break
            for j in range(len(mem)):
                toks = []
                for v in t[j, 1:].tolist():
                    if v in (0, T2I['<eos>']): break
                    toks.append(TOK[v] if TOK[v] not in ('<bos>',) else '?')
                res.append(toks)
        return res
    def score(ds, outs, k=1):
        cn = lay = ln = 0; verified_any = 0
        for i, (x, _) in enumerate(ds):
            cands = outs[i * k:(i + 1) * k]
            if k == 1:
                c, l = check(cands[0], *x); cn += c; lay += l; ln += len(cands[0]) / len(teacher(*x))
            else:
                ok = [cd for cd in cands if all(check(cd, *x))]
                verified_any += bool(ok)
        n = len(ds)
        return dict(count=cn / n, layout=lay / n, len_ratio=ln / n) if k == 1 else dict(verified=verified_any / n)
    r = {}
    for name, ds in (('in', test_in), ('out', test_out)):
        g1 = gen(ds); r[f'A2_{name}'] = score(ds, g1)
        gk = gen(ds, temp=1.0, k=32); r[f'A3_{name}'] = score(ds, gk, 32)
        # one witness of failure
        for i, (x, _) in enumerate(ds):
            if not all(check(g1[i], *x)):
                r[f'A2_{name}_witness'] = dict(cfg=x, got=''.join(g1[i]), want=''.join(teacher(*x))); break
    return r

# ---------------- A4: shared row reader + symbolic composer ----------------
def arm_a4():
    row = nn.Linear(W, 1)  # one shared network per row, size-free across rows
    opt = torch.optim.Adam(row.parameters(), 1e-2)
    X = G(train).float()
    y = X.sum(2, keepdim=True)  # row counts: the substrate itself supplies them (counting one row = 1+1+...)
    for ep in range(400):
        loss = ((row(X) - y) ** 2).mean(); opt.zero_grad(); loss.backward(); opt.step()
    from substrate import E
    def compose(g):
        rc = row(torch.tensor(g).float()).round().squeeze(1).int().tolist()
        nz = [v for v in rc if v > 0]
        c = max(nz); r = sum(1 for v in nz if v == c); rest = [v for v in nz if v != c]
        q = rest[0] if rest else 0
        t = ['('] + E(r) + [')', '*', '('] + E(c) + [')'] + (['+'] + E(q) if q else [])
        return t
    def score(ds):
        ok = [check(compose(g), *x) for x, g in ds]
        return dict(count=np.mean([a for a, _ in ok]), layout=np.mean([b for _, b in ok]))
    w = row.weight.detach().numpy().round(3).tolist()[0]
    return dict(A4_in=score(test_in), A4_out=score(test_out), learned_row_weights=w[:4] + ['...'], bias=round(row.bias.item(), 4))

if __name__ == '__main__':
    t0 = time.time(); which = sys.argv[1]
    if which == 'a1': say('A1 MLP grid -> count'); OUT['A1'] = arm_a1(); say(' ', OUT['A1'])
    if which == 'a2': say('A2/A3 transformer grid -> expression (+ anchor sampling k=32)'); OUT['A2A3'] = arm_a2a3(); say(' ', json.dumps(OUT['A2A3']))
    if which == 'a4': say('A4 shared row reader + symbolic composer'); OUT['A4'] = arm_a4(); say(' ', OUT['A4'])
    say(f'total {time.time() - t0:.0f}s')
    Path('results').mkdir(exist_ok=True)
    Path(f'results/round1_{which}.json').write_text(json.dumps(OUT, indent=1, default=str), encoding='utf-8')
