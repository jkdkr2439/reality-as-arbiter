"""python -m smodel solve <premises.json> [--no-lean] [--no-switch] [--json out.json]
   python -m smodel demo
Without --no-switch, a premise that does not reach VERIFIED gets a boundary diagnosis and one tool-switch."""
import json, sys
from pathlib import Path
from .engine import solve, render, PKG
from .boundary import solve_with_switch

def main(argv):
    if not argv or argv[0] not in ('solve', 'demo'):
        print(__doc__); return 2
    path = PKG / 'examples' / 'demo.json' if argv[0] == 'demo' else Path(argv[1])
    lean = '--no-lean' not in argv
    specs = json.loads(Path(path).read_text(encoding='utf-8'))
    if isinstance(specs, dict): specs = [specs]
    ledger = []
    for i, s in enumerate(specs):
        e = solve(s, pid=i, lean=lean) if '--no-switch' in argv else solve_with_switch(s, pid=i, lean=lean)
        ledger.append(e)
        print(render(e), flush=True); print()
    counts = {k: sum(e['status'] == k for e in ledger) for k in ('VERIFIED', 'LIKELY', 'UNKNOWN')}
    print('ledger:', counts)
    if '--json' in argv:
        Path(argv[argv.index('--json') + 1]).write_text(json.dumps(ledger, indent=1, default=str), encoding='utf-8')
    return 0

sys.exit(main(sys.argv[1:]))
