"""G21-G23 acceptance in one job (seed 11): invention by meta-moves, unlock, no regression, independent audit."""
import hashlib, json, re
from pathlib import Path
import g21_invent as G

HERE = Path(__file__).resolve().parent
EARLIER = ['odd', 'tri', 'sq', 'oblong', 'cube', 'tet', 'box3', 'simp4']


def parse(s):
    s = s.strip()
    if s in ('n', '1'): return s
    i = s.index('('); op, body = s[:i], s[i + 1:-1]
    parts, depth, cur = [], 0, ''
    for ch in body:
        if ch == ',' and depth == 0: parts.append(cur); cur = ''; continue
        depth += ch == '('; depth -= ch == ')'; cur += ch
    parts.append(cur)
    return (op,) + tuple(parse(p) for p in parts)


if __name__ == '__main__':
    frozen = (HERE / 'g16_benchmark.sha256').read_text().split()[0]
    r = G.run(11)
    inv = {}
    for ev_ in r['invention']: inv.update(ev_['admitted'])
    false_verified = []
    for p, s in r['status'].items():
        if s['status'] != 'VERIFIED': continue
        poly = parse(s['closed_form'])
        for n in range(1, 21):
            try:
                if G.ev(poly, n, {}, inv) != s['c'] * G.S(p, n): false_verified.append(p); break
            except G.Undefined:
                false_verified.append(p); break
    lean_text = ''.join(f.read_text(encoding='utf-8') for f in (HERE / 'g21_run' / 'invent_11').glob('*.lean'))
    res = dict(benchmark_unchanged=hashlib.sha256((HERE / 'g16_benchmark.py').read_bytes()).hexdigest() == frozen,
               admitted_operators=inv, invention_events=[dict(round=e['round'], trials=e['trials']) for e in r['invention']],
               verified_list=r['verified_list'], unlocked=r['unlocked'],
               earlier_still_verified=all(r['status'][p]['status'] == 'VERIFIED' for p in EARLIER),
               negatives_rejected=r['negatives_all_rejected'], false_verified=false_verified,
               no_sorry=not re.search(r'\bsorry\b|\baxiom\b', lean_text),
               formulas={p: (s['status'], s.get('formula'), s.get('c'), s.get('statement')) for p, s in r['status'].items()})
    res['PASS'] = bool(res['benchmark_unchanged'] and len(res['unlocked']) >= 2 and res['earlier_still_verified']
                       and res['negatives_rejected'] and not false_verified and res['no_sorry'] and inv)
    print(json.dumps(res, indent=1))
    (HERE / 'g23_results.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
