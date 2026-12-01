"""G9b route 4: fresh real data (Wageningen LI-6800 time series), tolerance from measured repeatability."""
import os, shutil
import bisect, json, math, re, time
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path, PurePosixPath
from zipfile import ZipFile
HERE = Path(__file__).resolve().parent
WUR = Path(os.environ.get('SUBSTRATE_DATA', Path(__file__).resolve().parents[1] / 'data')) / 'wur'
TRAIN = ('Arabdopsis', 'Basil', 'Cucumber', 'Frenchbean'); TEST = ('Lettuce', 'Strawberry', 'Sweetpepper', 'Tomato', 'Wheat')
READ, TEST_COST, NPTS, STEP = 1, 6, 16, 30.0
ROW = re.compile(rb'<row\b[^>]*>(.*?)</row>', re.S)
CELL = re.compile(rb'<c r="([A-Z]+)\d+"([^>]*?)(?<!/)><v>([^<]+)</v></c>')

def series(species):
    """yield (rep name, [(elapsed, A)]) for gas-only records."""
    with ZipFile(WUR / f'Gas Exchange and CF Data - {species}.xlsx') as z:
        sst = ET.fromstring(z.read('xl/sharedStrings.xml'))
        strings = [''.join(n.text or '' for n in si.findall('.//{*}t')) for si in sst]
        def val(attrs, v):
            if b't="s"' in attrs: return strings[int(v)]
            try: return float(v)
            except ValueError: return v.decode()
        rel = {n.attrib['Id']: n.attrib['Target'] for n in ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))}
        for sh in ET.fromstring(z.read('xl/workbook.xml')).findall('.//{*}sheet'):
            if not sh.attrib['name'].lower().strip().startswith('rep'): continue
            rid = next(v for k, v in sh.attrib.items() if k.endswith('}id')); tg = rel[rid]
            f = tg.lstrip('/') if tg.startswith('/') else str(PurePosixPath('xl') / tg)
            rows = ROW.finditer(z.read(f)); hdr = {}
            for row in rows:
                hdr = {c.decode(): val(a, v) for c, a, v in CELL.findall(row[1])}
                if 'elapsed' in hdr.values() and 'A' in hdr.values(): break
            cols = {c: n for c, n in hdr.items() if n in ('elapsed', 'A', 'LightAdaptedID')}
            sub = re.compile(rb'<c r="(' + b'|'.join(c.encode() for c in cols) + rb')\d+"([^>]*?)(?<!/)><v>([^<]+)</v></c>')
            data = []; last_flash = -1e9
            for row in rows:
                d = {cols[c.decode()]: val(a, v) for c, a, v in sub.findall(row[1])}
                if not (isinstance(d.get('elapsed'), float) and isinstance(d.get('A'), float)): continue
                if str(d.get('LightAdaptedID', '-')).startswith('RECT'): last_flash = d['elapsed']; continue
                if d['elapsed'] - last_flash <= 22: continue          # flash artefact window (as in AL41)
                data.append((d['elapsed'], d['A']))
            yield sh.attrib['name'], data

def windows(data):
    """16-point windows on a 30-s grid (nearest reading within 3 s), non-overlapping."""
    if not data: return []
    ts = [t for t, _ in data]; out = []; t0 = ts[0]
    def at(t):
        i = bisect.bisect_left(ts, t)
        best = min((j for j in (i - 1, i) if 0 <= j < len(ts)), key=lambda j: abs(ts[j] - t))
        return data[best][1] if abs(ts[best] - t) <= 3 else None
    while t0 + STEP * (NPTS - 1) <= ts[-1]:
        w = [at(t0 + STEP * k) for k in range(NPTS)]
        if all(v is not None for v in w): out.append(w)
        t0 += STEP * NPTS
    return out

def make_order():
    o = [0, NPTS - 1]; q = [(0, NPTS - 1)]
    while q:
        a, b = q.pop(0)
        if b - a > 1:
            m = (a + b) // 2; o.append(m); q += [(a, m), (m, b)]
    return o
ORDER = make_order()

def predict(known):
    ks = sorted(known); out = []
    for i in range(NPTS):
        if i in known: out.append(known[i]); continue
        lo = [k for k in ks if k < i]; hi = [k for k in ks if k > i]
        if lo and hi:
            a, b = lo[-1], hi[0]; out.append(known[a] + (known[b] - known[a]) * (i - a) / (b - a))
        else:
            out.append(known[lo[-1]] if lo else known[hi[0]])
    return out

def key(known, i):
    g = min(abs(i - k) for k in known); return (min(len(known), 5), min(g, 4))

def tally(w, tau, counts):
    for n in range(1, NPTS):
        kn = {i: w[i] for i in ORDER[:n]}; p = predict(kn)
        for i in range(NPTS):
            if i not in kn:
                k = key(kn, i); counts[k][0] += abs(p[i] - w[i]) <= tau; counts[k][1] += 1

def episode(w, belief, tau, budget=None):
    known = {}; cost = 0
    while True:
        if len(known) == NPTS: return dict(cost=cost, committed=True, ok=True, known=known, pred=list(w))
        pred = predict(known) if known else None
        unread = [i for i in range(NPTS) if i not in known]
        p_all = math.prod(belief(known, i) for i in unread) if known else 0.0
        act = 'TEST' if known and p_all * len(unread) > TEST_COST else 'READ'
        need = TEST_COST if act == 'TEST' else READ
        if budget is not None and cost + need > budget:
            return dict(cost=cost, committed=False, ok=None, known=known, pred=pred)
        if act == 'READ':
            i = next(i for i in ORDER if i not in known); known[i] = w[i]; cost += READ; continue
        cost += TEST_COST; bad = [i for i in unread if abs(pred[i] - w[i]) > tau]
        if not bad: return dict(cost=cost, committed=True, ok=True, known=known, pred=pred)
        known[bad[0]] = w[bad[0]]

if __name__ == '__main__':
    t0 = time.time(); data = {}
    for sp in TRAIN + TEST:
        data[sp] = list(series(sp))
        print(sp, len(data[sp]), 'reps', sum(len(d) for _, d in data[sp]), 'records', f'{time.time() - t0:.0f}s', flush=True)
    diffs = sorted(abs(d[k][1] - d[k + 1][1]) for sp in TRAIN for _, d in data[sp] for k in range(len(d) - 1) if d[k + 1][0] - d[k][0] <= 12)
    tau = 2 * diffs[int(.9 * len(diffs))]
    print('tau locked from train repeatability:', round(tau, 3), 'from', len(diffs), 'consecutive pairs', flush=True)
    trainW = [w for sp in TRAIN for _, d in data[sp] for w in windows(d)]
    testW = [(sp, w) for sp in TEST for _, d in data[sp] for w in windows(d)]
    counts = defaultdict(lambda: [0, 0])
    for w in trainW: tally(w, tau, counts)
    newc = defaultdict(lambda: [0, 0])
    def belief(known, i):
        k = key(known, i); o, n = counts[k], newc[k]
        return (0.2 * o[0] + n[0] + 1) / (0.2 * o[1] + n[1] + 2)
    eps, st, false_ver, naive_false = [], [], 0, 0
    for sp, w in testW:
        eps.append(episode(w, belief, tau))
        for B in (2, 4, 6, 8, None):
            e = episode(w, belief, tau, B)
            if e['committed']:
                false_ver += sum(1 for i in range(NPTS) if abs(e['pred'][i] - w[i]) > tau); continue
            if e['pred'] is None: continue
            for i in range(NPTS):
                if i in e['known']: continue
                right = abs(e['pred'][i] - w[i]) <= tau; st.append((belief(e['known'], i), right)); naive_false += not right
        tally(w, tau, newc)                                # learn from this verified window afterwards
    bands = {(0, .5): [], (.5, .75): [], (.75, .9): [], (.9, 1.01): []}
    for p, r in st:
        for (lo, hi), l in bands.items():
            if lo <= p < hi: l.append((p, r))
    cal = {f'{lo}-{hi}': dict(n=len(l), stated=round(sum(x for x, _ in l) / len(l), 3) if l else None,
                              actual=round(sum(y for _, y in l) / len(l), 3) if l else None) for (lo, hi), l in bands.items()}
    worst = max((abs(v['stated'] - v['actual']) for v in cal.values() if v['n'] >= 20), default=None)
    res = dict(tau=round(tau, 3), train_windows=len(trainW), test_windows=len(testW),
               G1=dict(mean_cost=round(sum(e['cost'] for e in eps) / len(eps), 2), wrong=sum(1 for e in eps if not e['ok']), read_everything=NPTS),
               G2=dict(false_verified=false_ver, likely_point_statements=len(st), calibration=cal, worst_gap=worst, naive_false_facts=naive_false))
    res['PASS'] = res['G1']['wrong'] == 0 and res['G1']['mean_cost'] < NPTS and false_ver == 0 and worst is not None and worst <= .10 and naive_false > 0
    print(json.dumps(res, indent=1))
    (HERE / 'g9b_wur_results.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
