"""G82 statement audit on a named immutable stream; never accepts sorry as proof."""
from collections import Counter
import json
from pathlib import Path
import sys
import leancheck as LC
from watch_run import keep_awake, write_json

RUNS = Path(__file__).resolve().parent / 'runs'


def audit(tag):
    events = [json.loads(line) for line in (RUNS / f'{tag}_events.jsonl').open(encoding='utf-8')]
    assert [e['id'] for e in events] == list(range(len(events)))
    failures = [e for e in events if e['kind']=='attempt_failed' and 'unsolved goals' in (e.get('error') or '')]
    statements = sorted({g['statement'] for e in failures for g in e['residual']})
    indexed = {f's{i}':s for i,s in enumerate(statements)}
    write_json(RUNS / f'{tag}_g82_statements.json', indexed)
    items = [(k,s,None) for k,s in indexed.items()]
    items += [('valid','theorem V (x : Nat) : x = x',None), ('invalid','theorem F : MissingTypeForAudit',None)]
    LC.FULL = False; LC.REMOTE_DEADLINE = None
    with keep_awake():
        results = {}
        for r,_ in LC.check_many([(items[i:i+30],f'{tag}_audit_{i//30}') for i in range(0,len(items),30)], backend='modal'):
            results.update(r)
    assert results['valid']['elaborates'] is True and results['invalid']['elaborates'] is False
    write_json(RUNS / f'{tag}_g82_elaboration.json', results)
    by_statement = {s:results[k]['elaborates'] for k,s in indexed.items()}
    valid = sum(any(by_statement[g['statement']] is True for g in e['residual']) for e in failures)
    upper = sum(any(by_statement[g['statement']] is not False for g in e['residual']) for e in failures)
    n = len(failures)
    status = ('PASS' if valid/n >= .95 else 'FAIL' if upper/n < .95 else 'INCONCLUSIVE') if n else 'INCONCLUSIVE'
    report = dict(tag=tag, status=status, threshold=.95, denominator=n, verified=valid,
                  verified_rate=valid/n if n else None, upper_bound=upper/n if n else None,
                  unique_statements=len(statements), unknown_statements=sum(v is None for v in by_statement.values()),
                  rejected_examples=[s for s,v in by_statement.items() if v is False][:20])
    write_json(RUNS / f'{tag}_g82_report.json', report)
    print(json.dumps(report,ensure_ascii=True,indent=2),flush=True)
    return report


if __name__=='__main__':
    audit(sys.argv[1])
