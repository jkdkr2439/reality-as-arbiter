"""Phase 6: A (the grounded pipeline as a stage graph), B (structural edits), C (sandbox clone of A in an imagined
world built from A's verified memory + a context descriptor), outcome CLASSES per context.
Usage: python p6_struct.py <real|imagined> [seconds]  (resumable; cells cached in p6_run/cells_<mode>.jsonl)"""
import json, math, random, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from ipod.agent import AgentNode, Episode
from ipod.components import DiscreteBelief, READ, TEST
from ipod.worlds import TaskWorld, rect_family, rect_prior_key, rect_tasks

HERE = Path(__file__).resolve().parent
RUN = HERE / 'p6_run'; RUN.mkdir(exist_ok=True)
N_TRAIN, N_TEST = 150, 100

# ---------------- G30: stage graph (declared reads / writes)
STAGES = {
    'train_belief':    ({'train_layouts'}, {'prior'}),
    'calibrate':       ({'train_tasks', 'prior'}, {'eps'}),
    'deploy':          ({'prior', 'eps', 'test_tasks'}, {'answers', 'receipts'}),
    'reader_feedback': ({'receipts'}, {'eps'}),
    'memory_update':   ({'receipts'}, {'prior'}),
    'gate':            ({'answers', 'eps'}, {'commit'}),
}
def relation(a, b):
    ra, wa = STAGES[a]; rb, wb = STAGES[b]
    return 'sequential' if (wa & rb or wb & ra or wa & wb) else 'parallel'

BASE = dict(order=['train_belief', 'calibrate', 'deploy'], hooks=['reader_feedback', 'memory_update'],
            gate=True, double_read=False)
VARIANTS = {
    'V0 base': {},
    'V1 -reader_feedback': dict(hooks=['memory_update']),
    'V1b reader assumes perfect sensor (G12 ablation)': dict(perfect_sensor=True),
    'V2 -calibrate': dict(order=['train_belief', 'deploy']),
    'V3 swap train_belief/calibrate': dict(order=['calibrate', 'train_belief', 'deploy']),
    'V4 swap hooks (parallel pair)': dict(hooks=['memory_update', 'reader_feedback']),
    'V5 -memory_update': dict(hooks=['reader_feedback']),
    'V6 +double_read': dict(double_read=True),
    'V7 -gate': dict(gate=False),
    'V8 -train_belief': dict(order=['calibrate', 'deploy']),
    'V9 calibrate after deploy': dict(order=['train_belief', 'deploy', 'calibrate']),
}
ROUND1 = ['V1 -reader_feedback', 'V2 -calibrate', 'V3 swap train_belief/calibrate', 'V4 swap hooks (parallel pair)']
ROUND2 = ['V1b reader assumes perfect sensor (G12 ablation)', 'V5 -memory_update', 'V6 +double_read', 'V7 -gate', 'V8 -train_belief', 'V9 calibrate after deploy']

CONTEXTS = {          # descriptor visible to C: h range, sensor noise, deviations per deviated task
    'old':    dict(hmin=0, hmax=99, noise=.05, nd=2),
    'short':  dict(hmin=0, hmax=5, noise=.05, nd=2),
    'long':   dict(hmin=13, hmax=99, noise=.05, nd=2),
    'noisy':  dict(hmin=0, hmax=99, noise=.15, nd=2),
    'newfam': dict(hmin=0, hmax=99, noise=.05, nd=3),
    'clean':  dict(hmin=0, hmax=99, noise=0.0, nd=2),
}


class StructAgent(AgentNode):
    """AgentNode whose structure is set by the variant: receipt hooks (order, presence), gate, double read."""
    def __init__(self, belief, cfg):
        super().__init__(belief, learn_reader=not cfg.get('perfect_sensor'))
        self.cfg = cfg

    def read(self, world, i, ep):
        if not self.cfg['double_read']:
            return self.reader.read(world, i, ep)
        a, b = world.sensor(i), world.sensor(i); ep.cost += 2 * READ
        v = a if a == b else (lambda c: c if c in (a, b) else a)(world.sensor(i))
        if a != b: ep.cost += READ
        ep.reads[i] = v; return v

    def receipt(self, ep, world):
        for h in self.cfg['hooks']:
            if h == 'reader_feedback':
                truth = {i: world.matches(i, v) for i, v in ep.reads.items()}
                self.reader.feedback((ep.reads, truth))
            elif h == 'memory_update' and self.cfg.get('deploying'):
                self.belief.update(list(ep.answer))

    def run(self, world, budget=None):
        ep = Episode(); h = world.h; order = world.order()
        while True:
            known = dict(ep.reads)
            if len(known) == h and (not self.cfg['gate'] or self.gate.may_commit_record(h, len(known))):
                ep.committed, ep.answer = True, [known[i] for i in range(h)]
                ep.ok = world.verify_all(ep.answer)
                self.memory.write(ep.answer, 'TRUSTED_RECORD')
                return ep, 'VERIFIED'
            hyp, p = self.belief.hypothesis(h, known, self.reader.eps())
            unread = h - len(known)
            if len(known) == h:
                hyp, p, act = [known[i] for i in range(h)], self.reader.p_record(h), 'TEST'
            else:
                act = 'TEST' if (hyp is not None and p * unread > TEST) else 'READ'
            if act == 'READ':
                self.read(world, next(i for i in order if i not in known), ep); continue
            ep.cost += TEST; ep.tests += 1
            bad = world.test(hyp)
            if bad is None:
                ep.committed, ep.answer, ep.ok = True, list(hyp), True
                self.receipt(ep, world)
                self.memory.write(ep.answer, 'RECEIPT')
                return ep, 'VERIFIED'
            j, true_v = bad
            if j in ep.reads and 'reader_feedback' in self.cfg['hooks']:
                self.reader.feedback(({j: ep.reads[j]}, {j: world.matches(j, ep.reads[j])}))
            ep.reads[j] = true_v


def run_pipeline(cfg, train, test, noise_train, noise_test, seed=0):
    """returns per-task costs, wrong, false VERIFIED, verified memory."""
    cfg = dict(BASE, **cfg)
    belief = DiscreteBelief(rect_family, rect_prior_key)
    agent = StructAgent(belief, cfg)
    rng = random.Random(seed); out = dict(costs=[], wrong=0, false_verified=0)
    def calibrate():
        cfg['deploying'] = False
        for k, rows in enumerate(train):
            agent.run(TaskWorld(rows, noise=noise_train, rng=random.Random(seed * 7919 + k)))
    for st in cfg['order']:
        if st == 'train_belief': belief.train(train)
        elif st == 'calibrate': calibrate()
        elif st == 'deploy':
            cfg['deploying'] = True
            for k, rows in enumerate(test):
                w = TaskWorld(rows, noise=noise_test, rng=random.Random(seed * 104729 + k))
                ep, word = agent.run(w)
                out['costs'].append(ep.cost); out['wrong'] += not ep.ok
                out['false_verified'] += (word == 'VERIFIED' and not ep.ok)
    out['memory'] = agent.memory.data['verified']
    return out


# ---------------- worlds: real (the generator, i.e. reality) and imagined (C: from A's verified memory)
def real_tasks(ctx, n, seed):
    d = CONTEXTS[ctx]; rng = random.Random(seed); out = []
    while len(out) < n:
        for rows in rect_tasks(rng, 50, d['nd']):
            if d['hmin'] <= len(rows) <= d['hmax'] and len(out) < n: out.append(rows)
    return out


def imagined_tasks(memory, ctx, n, seed):
    """C's generator: resample verified layouts; reshape them to the context descriptor using the belief's own
    structure parse (columns c, remainder q, deviating rows)."""
    d = CONTEXTS[ctx]; rng = random.Random(seed); out = []
    while len(out) < n:
        rows = list(rng.choice(memory))
        c = max(set(rows), key=rows.count)
        q = rows[-1] if rows[-1] < c and rows[:-1].count(c) >= len(rows) - 1 - 2 else None
        dev = [i for i, v in enumerate(rows) if v != c and not (i == len(rows) - 1 and q is not None)]
        body = len(rows) - (1 if q is not None else 0)
        target = body
        if d['hmax'] < 99 and len(rows) > d['hmax']: target = rng.randint(max(1, d['hmin'] - 1), d['hmax'] - (1 if q else 0))
        if d['hmin'] > 0 and len(rows) < d['hmin']: target = rng.randint(d['hmin'], 15)
        new = [c] * target + ([q] if q is not None else [])
        ndev = len(dev)
        if ndev and d['nd'] > 2: ndev += d['nd'] - 2
        for i in rng.sample(range(len(new)), min(ndev, len(new))):
            new[i] = rng.choice([v for v in range(1, 17) if v != new[i]])
        if d['hmin'] <= len(new) <= d['hmax']: out.append(new)
    return out


def cell(mode, variant, ctx, memory=None):
    seed = 11
    if mode == 'real':
        train = real_tasks('old', N_TRAIN, 100); test = real_tasks(ctx, N_TEST, 500 + list(CONTEXTS).index(ctx))
    else:
        train = imagined_tasks(memory, 'old', N_TRAIN, 200); test = imagined_tasks(memory, ctx, N_TEST, 600 + list(CONTEXTS).index(ctx))
    r = run_pipeline(VARIANTS[variant], train, test, CONTEXTS['old']['noise'], CONTEXTS[ctx]['noise'], seed)
    return dict(mode=mode, variant=variant, ctx=ctx, costs=r['costs'], wrong=r['wrong'], false_verified=r['false_verified']), r['memory']


if __name__ == '__main__':
    mode = sys.argv[1]; budget = float(sys.argv[2]) if len(sys.argv) > 2 else 540
    f = RUN / f'cells_{mode}.jsonl'
    done = {(c['variant'], c['ctx']) for c in map(json.loads, f.read_text().splitlines())} if f.exists() else set()
    memory = None
    if mode == 'imagined':          # C's only knowledge of the world: what A verified in its own (old) context
        mf = RUN / 'memory_A.json'
        if not mf.exists():
            _, mem = cell('real', 'V0 base', 'old'); mf.write_text(json.dumps(mem))
        memory = json.loads(mf.read_text())
    t0 = time.time()
    with open(f, 'a') as out:
        for v in VARIANTS:
            for ctx in CONTEXTS:
                if (v, ctx) in done: continue
                c, _ = cell(mode, v, ctx, memory)
                out.write(json.dumps(c) + '\n'); out.flush()
                print(mode, v, ctx, 'cost', round(sum(c['costs']) / len(c['costs']), 2), 'wrong', c['wrong'], 'fv', c['false_verified'],
                      round(time.time() - t0), 's', flush=True)
                if time.time() - t0 > budget: sys.exit(0)
