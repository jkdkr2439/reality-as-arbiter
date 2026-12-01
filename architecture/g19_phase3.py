"""G16-G19 acceptance in one job: frozen benchmark hash, shared vs isolated society (seed 1), independent audit of
every VERIFIED claim against substrate counts n = 0..20 (beyond the held-out range), Lean sources free of sorry/axiom."""
import hashlib, json, re
from pathlib import Path
import g16_benchmark as B
import g17_society as G

HERE = Path(__file__).resolve().parent
UNREACHABLE_BY_GRAMMAR = ['pent', 'quart', 'geom', 'oddcube']   # negative coefficients / exponential: outside +,*,SQUARE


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
    res = {}
    frozen = (HERE / 'g16_benchmark.sha256').read_text().split()[0]
    res['benchmark_unchanged'] = hashlib.sha256((HERE / 'g16_benchmark.py').read_bytes()).hexdigest() == frozen
    sh, iso = G.run('shared', 1), G.run('isolated', 1)
    false_verified = []
    for r in (sh, iso):
        for p, s in r['status'].items():
            if s['status'] != 'VERIFIED': continue
            poly = parse(s['closed_form'])
            if not all(G.ev(poly, n, {}) == s['c'] * G.S(p, n) for n in range(0, 21)): false_verified.append((r['mode'], p))
    lean_text = ''.join(f.read_text(encoding='utf-8') for f in (HERE / 'g17_run').rglob('*.lean'))
    res.update(shared_verified=sh['verified'], isolated_verified=iso['verified'], shared_list=sh['verified_list'],
               isolated_list=iso['verified_list'], proofs_needing_library=sh['needed_library'],
               shared_proof_rate=sh['proof_rate'], negatives_rejected=sh['negatives_all_rejected'] and iso['negatives_all_rejected'],
               false_verified=false_verified,
               unreachable_stayed_unknown=all(r['status'][p]['status'] == 'UNKNOWN' for r in (sh, iso) for p in UNREACHABLE_BY_GRAMMAR),
               no_sorry=not re.search(r'\bsorry\b|\baxiom\b', lean_text),
               statuses={r['mode']: {p: s['status'] for p, s in r['status'].items()} for r in (sh, iso)})
    res['PASS'] = bool(res['benchmark_unchanged'] and res['shared_verified'] > res['isolated_verified'] and res['proofs_needing_library']
                       and res['shared_proof_rate'] >= .8 and res['negatives_rejected'] and not false_verified
                       and res['unreachable_stayed_unknown'] and res['no_sorry'])
    print(json.dumps(res, indent=1))
    (HERE / 'g19_results.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
