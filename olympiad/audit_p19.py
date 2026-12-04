"""Measure G82 from the full event log, checking restated statements in Lean.

Statement-only checks use sorry solely to test elaboration; they are never counted
as solved problems or added to a proof store. G82's denominator is every recorded
attempt_failed event whose first error contains 'unsolved goals'.
"""
from collections import Counter, defaultdict
import argparse
import hashlib
import json
from pathlib import Path

import leancheck as LC
from watch_run import keep_awake, write_json

HERE = Path(__file__).resolve().parent
RUNS = HERE / 'runs'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--isolate-rejected', action='store_true',
                        help='Reuse the batch audit and recheck rejected statements one per file')
    args = parser.parse_args()
    source = RUNS / 'p19s79_events.jsonl'
    events = [json.loads(line) for line in source.open(encoding='utf-8') if line.strip()]
    assert [e['id'] for e in events] == list(range(len(events))), 'Missing/duplicate event IDs'
    counts = Counter(e['kind'] for e in events)
    failures = [e for e in events if e['kind'] == 'attempt_failed']
    unsolved = [e for e in failures if 'unsolved goals' in (e.get('error') or '')]
    by_attempt = {e['akey']: e for e in failures}
    sub_statements, next_sub = {}, Counter()
    for e in events:
        if e['kind'] == 'subproblem':
            parent = e['parent']
            sub_statements[e['pid']] = by_attempt[parent]['residual'][next_sub[parent]]['statement']
            next_sub[parent] += 1
    statements = sorted({r['statement'] for e in unsolved for r in e['residual']} | set(sub_statements.values()))
    indexed = {f's{i}': statement for i, statement in enumerate(statements)}
    if args.isolate_rejected:
        assert json.loads((RUNS / 'p19_g82_statements.json').read_text(encoding='utf-8')) == indexed
    else:
        write_json(RUNS / 'p19_g82_statements.json', indexed)
    items = [(key, statement, None) for key, statement in indexed.items()]
    # Include controls for the statement-elaboration interpretation itself.
    items += [('control_valid', 'theorem ControlValid (x : Nat) : x = x', None),
              ('control_invalid', 'theorem ControlInvalid : DefinitelyMissingTypeForG82', None)]
    files = [(items[i:i + 50], f'p19_g82_elab_{i // 50}') for i in range(0, len(items), 50)]
    LC.FULL = False
    if args.isolate_rejected:
        results = json.loads((RUNS / 'p19_g82_elaboration.json').read_text(encoding='utf-8'))
        write_json(RUNS / 'p19_g82_elaboration_batched.json', results)
        files = [([(key, indexed[key], None)], f'p19_g82_isolated_{key}')
                 for key, rec in results.items() if key in indexed and rec['elaborates'] is not True]
    else:
        results = {}
    print(json.dumps({'event': 'G82_isolated_checks' if args.isolate_rejected else 'G82_statement_checks',
                      'unique_statements': len(statements), 'files': len(files),
                      'unsolved_failures': len(unsolved)}), flush=True)
    with keep_awake():
        for result, _ in LC.check_many(files, backend='modal'):
            results.update(result)
    assert results['control_valid']['elaborates'] is True, 'Positive elaboration control failed'
    assert results['control_invalid']['elaborates'] is False, 'Negative elaboration control failed'
    write_json(RUNS / 'p19_g82_elaboration.json', results)
    by_statement = {statement: results[key]['elaborates'] for key, statement in indexed.items()}
    denominator = len(unsolved)
    covered = sum(bool(e['residual']) for e in unsolved)
    valid_any = sum(any(by_statement[r['statement']] is True for r in e['residual']) for e in unsolved)
    possible_any = sum(any(by_statement[r['statement']] is not False for r in e['residual']) for e in unsolved)
    valid_all_restated = sum(bool(e['residual']) and all(by_statement[r['statement']] is True for r in e['residual'])
                             for e in unsolved)
    status = 'PASS' if valid_any / denominator >= .95 else ('FAIL' if possible_any / denominator < .95 else 'INCONCLUSIVE')
    sub_events = [e for e in events if e['kind'] in ('attempt_ok', 'attempt_failed') and e['pid'] in sub_statements]
    attempted = {e['pid'] for e in sub_events}
    proved = {e['pid'] for e in sub_events if e['kind'] == 'attempt_ok'}
    body_errors = [e for e in sub_events if e['kind'] == 'attempt_failed'
                   and isinstance(e.get('break_line'), int) and e['break_line'] >= 0]
    result = json.loads((RUNS / 'p19s79_result.json').read_text(encoding='utf-8'))
    round_events = [{k: e[k] for k in ('round', 'jobs', 'roots_solved', 'subs', 'subs_solved', 'seconds')}
                    for e in events if e['kind'] == 'round_done']
    assert round_events == result['rounds'], 'Event/result round mismatch'
    assert counts['attempt_ok'] + counts['attempt_failed'] == result['candidates_checked']
    required_gates = ('G-receipt', 'G-residual', 'G-break', 'G-compose', 'G-contrast', 'G-level')
    report = {
        'source': str(source), 'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
        'rejected_statements_checked_in_isolation': args.isolate_rejected,
        'G82': {
            'status': status, 'threshold': .95, 'unsolved_goal_failures': denominator,
            'with_restated_residual': covered, 'restatement_rate': covered / denominator,
            'with_at_least_one_lean_elaborating_residual': valid_any,
            'verified_rate': valid_any / denominator, 'upper_bound_including_unknown': possible_any / denominator,
            'all_logged_restated_residuals_elaborate': valid_all_restated,
            'all_logged_restated_rate': valid_all_restated / denominator,
            'unique_statements_checked': len(statements),
            'unique_elaborating': sum(v is True for v in by_statement.values()),
            'unique_rejected': sum(v is False for v in by_statement.values()),
            'unique_unknown': sum(v is None for v in by_statement.values()),
            'subproblems_created': len(sub_statements), 'subproblems_attempted_in_stream': len(attempted),
            'subproblems_proved_in_stream': len(proved),
            'subproblem_attempts_with_error_in_body': len(body_errors),
            'subproblems_with_error_in_body': len({e['pid'] for e in body_errors}),
            'subproblems_elaborating_in_statement_audit': sum(by_statement[s] is True for s in sub_statements.values()),
            'rejected_examples': [{'statement': indexed[k], 'error': v.get('error')}
                                  for k, v in results.items() if k in indexed and v['elaborates'] is False][:10],
        },
        'G83': {'status': 'PASS' if all(result['gates_fired'].get(g, 0) > 0 for g in required_gates) else 'FAIL',
                'gate_counts': result['gates_fired'], 'event_counts': dict(counts), 'event_ids_contiguous': True},
        'G84': {'status': 'PASS' if result['solved'] >= 788 else 'FAIL', 'baseline': 768,
                'solved': result['solved'], 'sample': 1000, 'gain_percentage_points': (result['solved'] - 768) / 10,
                'kernel_control_log': 'olympiad/runs/lean/p19_kernel_controls_20261202.log'},
    }
    write_json(RUNS / 'p19_g82_g84_report.json', report)
    print(json.dumps(report, ensure_ascii=True, indent=2), flush=True)


if __name__ == '__main__':
    main()
