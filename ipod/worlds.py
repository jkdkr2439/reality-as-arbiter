"""World adapters: every world exposes the same substrate interface to the one agent."""
import json, random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class TaskWorld:
    """substrate for one task: sensor (maybe noisy), test (first broken place), offline scoring."""

    def __init__(self, rows, tol=0.0, noise=0.0, rng=None, order='rect'):
        self.real, self.h, self.tol, self.noise = list(rows), len(rows), tol, noise
        self.rng = rng or random.Random(0)
        self.kind = order

    def sensor(self, i):
        v = self.real[i]
        if self.noise and self.rng.random() < self.noise:
            v = self.rng.choice([x for x in range(1, 17) if x != v])
        return v

    def matches(self, i, v):
        return abs(v - self.real[i]) <= self.tol

    def test(self, hyp):
        for j in range(self.h):
            if not self.matches(j, hyp[j]):
                return j, self.real[j]
        return None

    def verify_all(self, ans):
        return all(self.matches(i, v) for i, v in enumerate(ans))

    def order(self):
        h = self.h
        if self.kind == 'series':
            o, q = [0, h - 1], [(0, h - 1)]
            while q:
                a, b = q.pop(0)
                if b - a > 1:
                    m = (a + b) // 2
                    o.append(m)
                    q += [(a, m), (m, b)]
            return o
        if self.kind == 'ap':
            return [0, 1, h - 1] + list(range(2, h - 1))
        return [0, h - 1] + list(range(1, h - 1))


# ---------------- hypothesis families (D.library content per world)
def rect_family(h, known, maxmis):
    out = []
    for c in range(1, 17):
        cands = [[c] * h] + [[c] * (h - 1) + [q] for q in range(1, c)]
        for r in cands:
            mis = sum(1 for i, v in known.items() if r[i] != v)
            if mis <= maxmis:
                out.append((mis, r))
    return out


def rect_prior_key(rows):
    """structure key for the learned prior: (columns c, has a remainder row); q is uniform among c-1 options."""
    c = rows[0]; rem = len(rows) > 1 and rows[-1] != c
    return (c, rem), (max(1, c - 1) if rem else 1)


def ap_family(h, known, maxmis):
    out = []
    for a in range(1, 17):
        for d in range(-2, 3):
            r = [max(1, a + d * i) for i in range(h)]
            mis = sum(1 for i, v in known.items() if r[i] != v)
            if mis <= maxmis:
                out.append((mis, r))
    return out


# ---------------- task generators
def rect_tasks(rng, n, nd):
    out = []
    while len(out) < n:
        r, c = rng.randint(3, 15), rng.randint(2, 14)
        q = rng.randrange(c)
        rows = [c] * r + ([q] if q else [])
        if rng.random() < .5:
            for i in rng.sample(range(len(rows)), min(nd, len(rows))):
                rows[i] = rng.choice([v for v in range(1, 17) if v != rows[i]])
        out.append(rows)
    return out


def ap_tasks(rng, n):
    out = []
    while len(out) < n:
        a, d, h = rng.randint(1, 10), rng.choice([-2, -1, 0, 1, 2]), rng.randint(3, 16)
        rows = [max(1, a + d * i) for i in range(h)]
        if rng.random() < .5:
            for i in rng.sample(range(h), 2):
                rows[i] = rng.choice([v for v in range(1, 17) if v != rows[i]])
        out.append(rows)
    return out


def wur_windows():
    """cached Wageningen windows (built once from the raw workbooks by architecture/g9b_wur.py's parser)."""
    cache = ROOT / 'ipod' / 'wur_cache.json'
    if not cache.exists():
        import sys
        sys.path.insert(0, str(ROOT / 'architecture'))
        import g9b_wur as W
        data = {sp: [d for _, d in W.series(sp)] for sp in W.TRAIN + W.TEST}
        diffs = sorted(abs(d[k][1] - d[k + 1][1]) for sp in W.TRAIN for d in data[sp] for k in range(len(d) - 1)
                       if d[k + 1][0] - d[k][0] <= 12)
        tau = 2 * diffs[int(.9 * len(diffs))]
        train = [w for sp in W.TRAIN for d in data[sp] for w in W.windows(d)]
        test = [w for sp in W.TEST for d in data[sp] for w in W.windows(d)]
        cache.write_text(json.dumps(dict(tau=tau, train=train, test=test)), encoding='utf-8')
    return json.loads(cache.read_text(encoding='utf-8'))
