"""G11: the one agent over every world."""
import json, random, sys, time
from pathlib import Path
from ipod.evaluate import run_world
from ipod.worlds import rect_family, ap_family, rect_tasks, ap_tasks, wur_windows

HERE = Path(__file__).resolve().parent
import os
SEED = int(os.environ.get('G11_SEED', '300'))
WORLDS = sys.argv[1].split(',') if len(sys.argv) > 1 else ['rect1', 'rect2', 'rect3', 'stair', 'wur', 'rect2noise']

def spec(w):
    if w.startswith('rect') and 'noise' not in w:
        nd = int(w[-1]); return dict(train=rect_tasks(random.Random(100 + nd), 300, nd), test=rect_tasks(random.Random(SEED + nd), 300, nd), kind='rect', family=rect_family)
    if w == 'rect2noise':
        return dict(train=rect_tasks(random.Random(102), 300, 2), test=rect_tasks(random.Random(SEED + 2), 300, 2), kind='rect', family=rect_family, noise=0.05)
    if w == 'stair':
        return dict(train=ap_tasks(random.Random(1), 300), test=ap_tasks(random.Random(SEED + 9), 300), kind='ap', family=ap_family)
    if w == 'wur':
        d = wur_windows(); return dict(train=d['train'], test=d['test'], kind='series', tol=d['tau'], tau=d['tau'], budgets=(2, 4, 6, 8, None))

if __name__ == '__main__':
    out = {}
    for w in WORLDS:
        t0 = time.time(); r = run_world(w, **spec(w)); r['seconds'] = round(time.time() - t0)
        out[w] = r
        print(json.dumps({k: v for k, v in r.items() if k != 'calibration'}), flush=True)
    f = HERE / 'results' / f"g11_{'_'.join(WORLDS)}.json"
    f.write_text(json.dumps(out, indent=1), encoding='utf-8')
