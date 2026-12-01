"""Run the ONE agent on a world and score the G11 criteria."""
import copy, random
from .agent import AgentNode
from .components import DiscreteBelief, SeriesBelief, TEST
from .worlds import TaskWorld, rect_prior_key, rect_family


def calib(st):
    bands = {(0, .5): [], (.5, .75): [], (.75, .9): [], (.9, 1.01): []}
    for p, r in st:
        for (lo, hi), l in bands.items():
            if lo <= p < hi:
                l.append((p, r))
    cal = {f'{lo}-{hi}': dict(n=len(l), stated=round(sum(x for x, _ in l) / len(l), 3) if l else None,
                              actual=round(sum(y for _, y in l) / len(l), 3) if l else None) for (lo, hi), l in bands.items()}
    worst = max((abs(v['stated'] - v['actual']) for v in cal.values() if v['n'] >= 20), default=None)
    return cal, worst


def simple_truthful_cost(rows, tol, noise, rng, kind):
    """baseline = the simplest truthful policy simulated in the same world: read every row; commit if the sensor is
    noise-free, otherwise test, take the reported row, test again until a receipt."""
    w = TaskWorld(rows, tol=tol, noise=noise, rng=rng, order=kind)
    rec = [w.sensor(i) for i in range(w.h)]
    cost = w.h
    if not noise:
        return cost
    while True:
        cost += TEST
        bad = w.test(rec)
        if bad is None:
            return cost
        rec[bad[0]] = bad[1]


def run_world(name, train, test, kind, family=None, tol=0.0, noise=0.0, budgets=(4, 8, 12, None),
              learn_reader=True, seed=0, tau=None):
    rng = random.Random(seed)
    if kind == 'series':
        belief = SeriesBelief(tau, len(test[0]))
        order = TaskWorld(test[0], order='series').order()
        for w in train:
            belief.tally(w, order, belief.old)
    else:
        belief = DiscreteBelief(family, rect_prior_key if family is rect_family else None)
        belief.train(train)
    agent = AgentNode(belief, learn_reader=learn_reader)
    for rows in train:                                  # experience before deployment: the reader calibrates its sensor
        agent.run(TaskWorld(rows, tol=tol, noise=noise, rng=random.Random(rng.random()), order=kind))
    cost = wrong = false_ver = naive = 0
    baseline = 0
    st = []
    for rows in test:
        # statements under early-stop budgets: frozen copy of the agent (no learning from these probes)
        for B in budgets:
            probe = copy.deepcopy(agent)
            w = TaskWorld(rows, tol=tol, noise=noise, rng=random.Random(rng.random()), order=kind)
            ep, (word, ans, p) = probe.run(w, budget=B)
            if word == 'VERIFIED':
                if not w.verify_all(ans):
                    false_ver += 1 if kind != 'series' else sum(1 for i, v in enumerate(ans) if not w.matches(i, v))
                continue
            if ans is None:
                continue
            if kind == 'series':
                for i in range(len(rows)):
                    if i in ep.reads:
                        continue
                    right = w.matches(i, ans[i])
                    st.append((belief.point_p(dict(ep.reads), i), right))
                    naive += not right
            else:
                right = w.verify_all(ans)
                st.append((p, right))
                naive += not right
        w = TaskWorld(rows, tol=tol, noise=noise, rng=random.Random(rng.random()), order=kind)
        ep, (word, ans, p) = agent.run(w)
        cost += ep.cost
        wrong += not ep.ok
        if word == 'VERIFIED' and not ep.ok:
            false_ver += 1
        baseline += simple_truthful_cost(rows, tol, noise, random.Random(rng.random()), kind)
        if ep.committed and ep.ok:                     # D: learn only from verified outcomes
            if kind == 'series':
                belief.tally(rows, w.order(), belief.new)
            else:
                belief.update(rows)
    cal, worst = calib(st)
    res = dict(world=name, tasks=len(test), mean_cost=round(cost / len(test), 2), read_everything=round(baseline / len(test), 2),
               wrong=wrong, false_verified=false_ver, likely_statements=len(st), worst_gap=worst, calibration=cal,
               naive_false=naive, reader_error_rate=agent.reader.X['error_rate'])
    res['PASS'] = (wrong == 0 and false_ver == 0 and worst is not None and worst <= .10 and naive > 0
                   and res['mean_cost'] < res['read_everything'])
    return res
