"""I, P, O, D components of the grounded agent, each an IPODNode."""
import math
from collections import defaultdict
from math import comb
from .core import IPODNode

READ, TEST = 1, 6


# ----------------------------------------------------------------- I: reader with learned reliability
class ReaderNode(IPODNode):
    """I-IPOD: input = raw sensor value; process = record with provenance; output = observation;
    data = counts of checked vs erroneous reads learned from substrate receipts; X = sensor error rate."""

    def __init__(self, learn=True):
        super().__init__('reader')
        self.learn = learn
        self.data = dict(checked=0, err=0)
        self.X = dict(error_rate='unknown')

    def read(self, world, i, episode):
        v = world.sensor(i)
        episode.cost += READ
        episode.reads[i] = v
        self.log('read', i)
        return v

    def trust_record(self, h):
        if not self.learn:
            return True                       # ablation: assumes a perfect sensor, never learns
        eps_up = (self.data['err'] + 1) / (self.data['checked'] + 20)
        return eps_up * h < 0.02

    def p_record(self, h):
        """posterior-mean probability that a fully read record of h rows is right."""
        if not self.learn:
            return 1.0
        return (1 - self.eps()) ** h

    def eps(self):
        if not self.learn:
            return 0.0
        return (self.data['err'] + 1) / (self.data['checked'] + 2)

    def feedback(self, observed):
        """observed = (reads, true_values) after a receipt or a located break."""
        if not self.learn:
            return
        reads, truth = observed
        for i, v in reads.items():
            if i in truth:
                self.data['checked'] += 1
                self.data['err'] += not truth[i]
        n = self.data['checked']
        self.X['error_rate'] = round(self.data['err'] / n, 4) if n else 'unknown'


# ----------------------------------------------------------------- P: beliefs (discrete layouts, series)
class DiscreteBelief(IPODNode):
    """Generative belief over layouts: a hypothesis family + learned distribution of the NUMBER of deviating rows K.
    P(answer right) = Occam-flat share x P(K = m | m mismatches among n_read of h rows), hypergeometric placement."""

    def __init__(self, family, prior_key=None):
        super().__init__('belief')
        self.family = family
        self.prior_key = prior_key          # structure -> (key, number of equivalent variants) for a learned prior
        self.data = dict(K=defaultdict(float), n=0.0, S=defaultdict(float), ns=0.0)

    def train(self, layouts, em_rounds=3):
        for rows in layouts:
            self.update(rows, w=1.0)
        for _ in range(em_rounds):                       # EM: replace min-mismatch counts by posterior expected K
            pk = self.PK(); newK = defaultdict(float)
            for rows in layouts:
                for k, w in self.posterior_K(rows, pk).items():
                    newK[k] += w
            self.data['K'] = newK; self.data['n'] = float(len(layouts))

    def posterior_K(self, rows, pk):
        h = len(rows); post = defaultdict(float)
        for b, r in self.family(h, dict(enumerate(rows)), h):
            for K in range(b, b + 1):                   # fully observed: the deviations are exactly the mismatches
                post[K] += self.prior(r) * max(pk.get(K, 0.0), 1e-6) * (1 / 15) ** b / comb(h, K)
        z = sum(post.values())
        return {k: v / z for k, v in post.items()}

    def update(self, rows, w=1.0):
        fits = self.family(len(rows), dict(enumerate(rows)), len(rows))
        k = min(m for m, _ in fits)
        self.data['K'][k] += w
        self.data['n'] += w
        if self.prior_key:
            key, _ = self.prior_key(next(r for m, r in fits if m == k))
            self.data['S'][key] += w
            self.data['ns'] += w

    def prior(self, rows):
        if not self.prior_key:
            return 1.0
        key, variants = self.prior_key(rows)
        return (self.data['S'][key] + 0.5) / (self.data['ns'] + 0.5 * 64) / variants

    def PK(self):
        return {k: v / self.data['n'] for k, v in self.data['K'].items()}

    def hypothesis(self, h, known, eps=0.0):
        """full Bayes over structures theta (flat prior), deviation count K (learned) and placements; read rows may be
        noisy with rate eps. Deviant value ~ uniform over 15 alternatives; a noisy read shows a uniform wrong value.
        Returns the answer (reads + theta's unread rows) with the highest probability of being entirely right."""
        n = len(known)
        if n == 0:
            return None, 0.0
        PK = self.PK(); Z = 0.0; right = {}
        for b, rows in self.family(h, known, h):
            a = n - b
            for K, pk in PK.items():
                for dm in range(0, b + 1):
                    if dm > K or K - dm > h - n:
                        continue
                    noise = b - dm
                    if noise and eps <= 0:
                        continue
                    L = self.prior(rows) * pk * comb(b, dm) * comb(h - n, K - dm) / comb(h, K) * (1 / 15) ** dm * (eps / 15) ** noise * (1 - eps) ** a
                    Z += L
                    if K == dm and noise == 0:
                        key = tuple(rows[i] for i in range(h) if i not in known)
                        right[key] = right.get(key, 0.0) + L * (1 - eps) ** dm
        if not right or Z == 0:
            return None, 0.0
        key = max(right, key=right.get)
        it = iter(key)
        hyp = [known[i] if i in known else next(it) for i in range(h)]
        return hyp, right[key] / Z


class SeriesBelief(IPODNode):
    """Belief for measured series: interpolation library + per-point P(|error| <= tau) keyed by (reads, gap),
    learned on training data and updated online from verified windows (old evidence down-weighted)."""

    def __init__(self, tau, n_pts, w_old=0.2):
        super().__init__('belief')
        self.tau, self.n, self.w_old = tau, n_pts, w_old
        self.old = defaultdict(lambda: [0, 0])
        self.new = defaultdict(lambda: [0, 0])

    def predict(self, known):
        ks = sorted(known)
        out = []
        for i in range(self.n):
            if i in known:
                out.append(known[i])
                continue
            lo = [k for k in ks if k < i]
            hi = [k for k in ks if k > i]
            if lo and hi:
                a, b = lo[-1], hi[0]
                out.append(known[a] + (known[b] - known[a]) * (i - a) / (b - a))
            else:
                out.append(known[lo[-1]] if lo else known[hi[0]])
        return out

    def key(self, known, i):
        g = min(abs(i - k) for k in known)
        return (min(len(known), 5), min(g, 4))

    def point_p(self, known, i):
        k = self.key(known, i)
        o, nw = self.old[k], self.new[k]
        return (self.w_old * o[0] + nw[0] + 1) / (self.w_old * o[1] + nw[1] + 2)

    def tally(self, rows, order, table):
        for m in range(1, self.n):
            kn = {i: rows[i] for i in order[:m]}
            p = self.predict(kn)
            for i in range(self.n):
                if i not in kn:
                    k = self.key(kn, i)
                    table[k][0] += abs(p[i] - rows[i]) <= self.tau
                    table[k][1] += 1

    def hypothesis(self, h, known, eps=0.0):
        if not known:
            return None, 0.0
        hyp = self.predict(known)
        return hyp, math.prod(self.point_p(known, i) for i in range(h) if i not in known)


# ----------------------------------------------------------------- O: gate and display
class GateNode(IPODNode):
    """O: truth is a structural constraint. Commit only with a substrate receipt, or with a fully read record
    that the reader node trusts."""

    def __init__(self, reader):
        super().__init__('gate')
        self.reader = reader

    def may_commit_record(self, h, n_read):
        return n_read == h and self.reader.trust_record(h)


class DisplayNode(IPODNode):
    """O: every statement carries an evidence word: VERIFIED (receipt or trusted full record),
    LIKELY with the belief's probability, UNKNOWN."""

    def __init__(self):
        super().__init__('display')

    def say(self, ep, belief_p, hyp):
        if ep.committed:
            return ('VERIFIED', ep.answer, 1.0)
        if hyp is None:
            return ('UNKNOWN', None, None)
        return ('LIKELY', hyp, belief_p)


# ----------------------------------------------------------------- D: verified memory
class MemoryNode(IPODNode):
    """D: external store holding only receipt-backed outcomes; beliefs learn from it, never from guesses."""

    def __init__(self):
        super().__init__('memory')
        self.data = dict(verified=[])

    def write(self, rows, provenance):
        if provenance in ('RECEIPT', 'TRUSTED_RECORD'):
            self.data['verified'].append(list(rows))
            return True
        return False
