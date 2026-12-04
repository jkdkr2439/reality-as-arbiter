"""Phase 19: gates on events. One command starts a stream; every mechanism is a gate (condition on an event's passport +
action); actions emit new events; nothing else is started by hand.

events:  problem, attempt_ok, attempt_failed (passport: break line, residual goals, features), subproblem, prefix,
         composed, receipt, round_done
gates:   G-receipt   attempt_ok                           -> receipt; the store absorbs it at the round's end
         G-residual  attempt_failed, residual at the end   -> subproblems (one per residual goal)
         G-break     attempt_failed, break inside the body -> the anchored prefix as an attempt (its end state is read next)
         G-compose   every subproblem of one attempt solved -> composed proof of the parent, kernel-checked
         G-contrast  a route with both outcomes on >= 6 problems -> learned condition (route skipped where it fails)
         G-level     round_done, one residual class >= 20 % of the unsolved -> more subproblems for that class
"""
import hashlib, json, math, os, random, re, sys, time
from collections import Counter, defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import leancheck as LC, structure as S

HERE = Path(__file__).resolve().parent; RUNS = Path(os.environ.get('OLY_RUNS', HERE / 'runs'))
LC.FULL = True


# ---------------- event log with stamps
class Bus:
    def __init__(self, path):
        self.path = path; self.events = []; self.stamps = set(); self.fired = Counter()
        path.write_text('', encoding='utf-8')

    def emit(self, kind, **kw):
        e = {'id': len(self.events), 'kind': kind, 'round': self.round}; e.update(kw); self.events.append(e)
        with open(self.path, 'a', encoding='utf-8') as f: f.write(json.dumps(e, ensure_ascii=False) + '\n')
        return e

    def take(self, gate, kind, cond=lambda e: True):
        """events of a kind not yet stamped by this gate and satisfying the condition; stamps them."""
        out = []
        for e in self.events:
            if e['kind'] == kind and (gate, e['id']) not in self.stamps and cond(e):
                self.stamps.add((gate, e['id'])); out.append(e)
        self.fired[gate] += len(out)
        return out


# ---------------- features of a statement (for contrast) and the route of a candidate
def features(statement):
    ctx = S.context(statement); f = {f'key:{ctx["key3"]}', f'nv:{min(len(ctx["vars"]), 4)}', f'nh:{min(len(ctx["hyps"]), 4)}'}
    f |= {f'feat:{x}' for x in ctx['feats']}
    if ctx['goal'].strip() == 'False': f.add('target:False')
    return sorted(f)


def route(statement, body):
    ctx = S.context(statement)
    return S.skeleton(S.abstract(body, ctx))[0][:300]


def info_gain(rows, f):
    """rows: [(features, ok)] -> information gain of the binary feature f about ok."""
    def H(xs):
        n = len(xs); p = sum(xs) / n if n else 0
        return 0 if p in (0, 1) else -(p * math.log2(p) + (1 - p) * math.log2(1 - p))
    ys = [ok for _, ok in rows]; a = [ok for fs, ok in rows if f in fs]; b = [ok for fs, ok in rows if f not in fs]
    if not a or not b: return 0, None
    g = H(ys) - (len(a) * H(a) + len(b) * H(b)) / len(ys)
    return g, (sum(a) / len(a), sum(b) / len(b))


# ---------------- the stream
def candidates(statement, store, rt, root, conds, skipped):
    out = []
    try:
        for L in (1, 2, 3): out += [(L, c) for c in S.candidates(statement, store, level=L, K=4)]
        out += [(4, c) for c in rt.candidates(statement, k=8)]
        out += [(5, c) for c in rt.candidates_fill(statement, store, k=24)[:12]]
        c6 = S.first_of(S.gen_all(statement, store, rt, wide=True)[:40])
        if c6: out.append((6, c6))
        if root:
            c7 = S.decomposed_candidate(statement, store, rt)
            if c7: out.append((7, c7))
            out += [(10, c) for c in S.witness_candidates(statement)]
    except Exception:
        pass
    fs = set(features(statement)); seen, u = set(), []
    for L, c in out:
        if c in seen: continue
        seen.add(c)
        r = route(statement, c)
        bad = conds.get(r)
        if bad and bad in fs: skipped[0] += 1; continue           # learned: this route fails where the feature holds
        u.append((L, c))
    return u


def main(tag='p19', seed=79, N=1000, rounds=4, half=None, use_conditions=True, grow=True, base_store_extra=(), conds_from=None):
    LC.REMOTE_DEADLINE = time.monotonic() + int(os.environ.get('LEAN_RUN_SECONDS', '5400'))
    LC.REMOTE_STATS = dict(batches=0, cache_hits=0, uncached_seconds=0.0, peak_rss_mib=0.0, statuses={})
    stmt_rename.clear()
    stmt_open.clear()
    R = [json.loads(l) for l in open(RUNS / 'corpus.jsonl', encoding='utf-8')]
    train = [r for r in R if r['split'] == 'train']; held = [r for r in R if r['split'] == 'heldout']
    seen = {r['statement'].split(':', 1)[-1].strip() for r in train}
    held = [r for r in held if r['statement'].split(':', 1)[-1].strip() not in seen]
    probs = random.Random(seed).sample(held, N)
    if half is not None: probs = probs[:N // 2] if half == 0 else probs[N // 2:]
    extra = list(base_store_extra); bus = Bus(RUNS / f'{tag}_events.jsonl'); bus.round = 0
    inputs = dict(use_conditions=use_conditions, grow=grow, transfer_receipts=len(extra),
                  transfer_sha256=hashlib.sha256(json.dumps(extra,sort_keys=True).encode()).hexdigest(),
                  conditions_sha256=hashlib.sha256(json.dumps(conds_from or {},sort_keys=True).encode()).hexdigest())
    stmt = {p['id']: p['statement'] for p in probs}; root = set(stmt); solved = {}
    sub_parent = {}                       # sub id -> (parent attempt key, index)
    attempt_text = {}                     # attempt key -> (problem id, candidate text, residual count, rename list)
    sub_proof = {}; conds = dict(conds_from or {}); cap = defaultdict(lambda: 3); stats = []; skipped = [0]
    for p in probs: bus.emit('problem', pid=p['id'])
    def build_store():
        recs = train + extra
        return S.mine(recs), S.Retriever(recs)
    store, rt = build_store()
    for rnd in range(rounds):
        bus.round = rnd; t0 = time.time()
        # ---- attempts for open problems and sub-problems (gate: problem / subproblem / prefix events)
        jobs = []
        for e in bus.take('G-attempt', 'problem') + bus.take('G-attempt', 'subproblem'):
            pid = e['pid']
            if pid in solved: continue
            for j, (L, c) in enumerate(candidates(stmt[pid], store, rt, pid in root, conds if use_conditions else {}, skipped)):
                c = stmt_open.get(pid, '') + c
                jobs.append(((pid, f'r{rnd}c{j}', L), stmt[pid], c))
        for e in bus.take('G-attempt', 'prefix') + bus.take('G-attempt', 'composed'):
            if e['pid'] in solved: continue
            jobs.append(((e['pid'], e['akey'], e.get('level', 0)), stmt[e['pid']], e['text']))
        if not jobs: break
        def is_heavy(j):
            return j[0][2] in (6, 7, 12, 13) or 'first' in j[2] or len(j[2]) > 2000
        heavy = [j for j in jobs if is_heavy(j)]; light = [j for j in jobs if not is_heavy(j)]
        files = [(light[b:b + 20], f'{tag}_r{rnd}_l{b // 20}') for b in range(0, len(light), 20)]
        files += [(heavy[b:b+5], f'{tag}_r{rnd}_h{b//5}') for b in range(0,len(heavy),5)]
        res = {}
        for r, _ in LC.check_many(files, hb=2000000):
            res.update(r)
        text = {k: c for k, _, c in jobs}
        for (pid, ak, L), v in res.items():
            key = f'{pid}|{ak}'; attempt_text[key] = (pid, text[(pid, ak, L)])
            if v['ok']: bus.emit('attempt_ok', pid=pid, akey=key, level=L, route=route(stmt[pid], text[(pid, ak, L)]))
            else:
                resid = []
                for g in v.get('residual', []):
                    ri = LC.residual_info(g['hyps'], g['target'])
                    if ri: resid.append(dict(statement=ri['statement'], rename=ri['renames'], intro_names=ri['intro_names'],
                                             features=features(ri['statement'])))
                bus.emit('attempt_failed', pid=pid, akey=key, level=L, route=route(stmt[pid], text[(pid, ak, L)]),
                         break_line=v.get('break_line'), error=(v.get('error') or '')[:120], residual=resid,
                         raw_residual=v.get('residual', []))
                if v.get('break_line') == -1 and resid:          # hindsight: a correct reduction A => residuals (kernel-checked prefix)
                    bus.emit('reduction', pid=pid, akey=key, route=route(stmt[pid], text[(pid, ak, L)]), features=features(stmt[pid]),
                             residual=[g['statement'] for g in resid])
        # ---- G-receipt
        for e in bus.take('G-receipt', 'attempt_ok'):
            pid = e['pid']
            if pid in solved: continue
            solved[pid] = attempt_text[e['akey']][1]
            bus.emit('receipt', pid=pid, level=e['level'], sub=pid in sub_parent)
            if grow: extra.append(dict(id=f'rcpt_{pid}', statement=stmt[pid], proof=solved[pid], split='train'))
            if pid in sub_parent: sub_proof[pid] = solved[pid]
        # ---- G-compose: all sub-problems of one failed attempt solved -> composed parent proof
        groups = defaultdict(list)
        for sid, (akey, i) in sub_parent.items(): groups[akey].append(sid)
        for akey, sids in groups.items():
            if ('G-compose', akey) in bus.stamps or not all(s in sub_proof for s in sids): continue
            bus.stamps.add(('G-compose', akey)); bus.fired['G-compose'] += 1
            ppid, ptext = attempt_text[akey]
            parts = []
            for s in sorted(sids, key=lambda s: sub_parent[s][1]):
                ren = stmt_rename.get(s, []); pre = ('rename_i ' + ' '.join(ren) + '\n') if ren else ''
                body = sub_proof[s]
                opening = stmt_open.get(s, '')
                assert body.startswith(opening)
                parts.append(pre + body[len(opening):])
            glue = parts[0] if len(parts) == 1 else 'all_goals first\n' + '\n'.join('  | ' + p.replace('\n', '\n    ') for p in parts)
            bus.emit('composed', pid=ppid, akey=akey + '+c', text=ptext + '\n' + glue, level=12)
        # ---- G-residual: failure with goals left at the end -> one sub-problem per goal
        per = Counter()
        for e in bus.take('G-residual', 'attempt_failed', lambda e: e['break_line'] == -1 and e['residual'] and len(e['residual']) <= 3
                          and e['pid'] not in solved):
            top = e['pid'].split('#')[0]
            cls = e['residual'][0]['features'][0] if e['residual'][0]['features'] else ''
            if per[top] >= cap[cls] or e['pid'].count('#') >= 2: continue  # depth limit: sub-problems of sub-problems once
            per[top] += 1
            for i, g in enumerate(e['residual']):
                sid = f"{e['pid']}#{len(sub_parent)}"
                stmt[sid] = g['statement']; sub_parent[sid] = (e['akey'], i); stmt_rename[sid] = g['rename']
                stmt_open[sid] = ('intro ' + ' '.join(g['intro_names']) + '\n') if g['intro_names'] else ''
                bus.emit('subproblem', pid=sid, parent=e['akey'], features=g['features'])
        # ---- G-break: failure inside the body -> its anchored prefix becomes an attempt (its end state is read next round)
        perb = Counter()
        for e in bus.take('G-break', 'attempt_failed', lambda e: (e['break_line'] or 0) >= 1 and e['pid'] not in solved):
            if perb[e['pid']] >= 2: continue
            lines = attempt_text[e['akey']][1].split('\n')[:e['break_line']]
            if not lines or lines[-1].rstrip().endswith((',', '<;>', 'by', '(')): continue
            perb[e['pid']] += 1
            bus.emit('prefix', pid=e['pid'], akey=e['akey'] + '+p', text='\n'.join(lines), level=11)
        # ---- G-contrast: learned route conditions from both outcomes
        byroute = defaultdict(dict)
        for e in bus.events:
            if e['kind'] in ('attempt_ok', 'attempt_failed') and not e['pid'].count('#') and not (e.get('error') or '').startswith('backend:'):
                byroute[e['route']][e['pid']] = byroute[e['route']].get(e['pid'], False) or e['kind'] == 'attempt_ok'
        for r, outc in byroute.items():
            if len(outc) < 6 or len(set(outc.values())) < 2 or ('G-contrast', r) in bus.stamps: continue
            rows = [(set(features(stmt[p])), ok) for p, ok in outc.items()]
            best = max(((info_gain(rows, f), f) for f in set().union(*[fs for fs, _ in rows])), key=lambda x: (x[0][0], x[1]))
            (g, rates), f = best
            if g > 0.1 and rates and rates[0] == 0 and rates[1] > 0:  # where f holds the route never succeeded
                bus.stamps.add(('G-contrast', r)); bus.fired['G-contrast'] += 1; conds[r] = f
                bus.emit('condition', route=r, feature=f, gain=round(g, 3), n=len(rows))
        # ---- G-level: dominant residual class among the unsolved -> more sub-problems for it next round
        cls = Counter()
        for e in bus.events:
            if e['kind'] == 'attempt_failed' and e['round'] == rnd and e['pid'] in root and e['pid'] not in solved and e['residual']:
                cls[(e['residual'][0]['features'] or [''])[0]] += 1
        unsolved = len([p for p in root if p not in solved])
        for c, n in cls.most_common(3):
            if unsolved and n / max(1, sum(cls.values())) >= 0.2 and ('G-level', c, rnd) not in bus.stamps:
                bus.stamps.add(('G-level', c, rnd)); bus.fired['G-level'] += 1; cap[c] = 8
                bus.emit('level_open', cls=c, share=round(n / sum(cls.values()), 3))
        roots_solved = len([p for p in root if p in solved])
        stats.append(dict(round=rnd, jobs=len(jobs), roots_solved=roots_solved, subs=len(sub_parent),
                          subs_solved=len(sub_proof), seconds=round(time.time() - t0)))
        bus.emit('round_done', **stats[-1]); print(json.dumps(stats[-1]), flush=True)
        if grow and extra: store, rt = build_store()
    by_level = Counter()
    for e in bus.events:
        if e['kind'] == 'receipt' and not e['sub']: by_level[e['level']] += 1
    out = dict(tag=tag, seed=seed, half=half, sample=len(probs), solved=len([p for p in root if p in solved]),
               rate=round(len([p for p in root if p in solved]) / len(probs), 3), by_level=dict(by_level),
               gates_fired=dict(bus.fired), conditions=len(conds), skipped_by_conditions=skipped[0],
               candidates_checked=sum(s['jobs'] for s in stats), rounds=stats, solved_ids=sorted(p for p in root if p in solved),
               backend=dict(policy=LC.POLICY, **LC.REMOTE_STATS), inputs=inputs,
               code_sha256={f:hashlib.sha256((HERE/f).read_bytes()).hexdigest() for f in ('p19.py','leancheck.py','lean_guard.py','structure.py')})
    (RUNS / f'{tag}_result.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
    (RUNS / f'{tag}_conditions.json').write_text(json.dumps(conds, ensure_ascii=False), encoding='utf-8')
    if grow: (RUNS / f'{tag}_receipts.jsonl').write_text('\n'.join(json.dumps(r, ensure_ascii=False) for r in extra), encoding='utf-8')
    print(json.dumps({k: v for k, v in out.items() if k not in ('solved_ids',)}, indent=1))
    return out


stmt_rename = {}
stmt_open = {}

if __name__ == '__main__':
    main()
