import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch
import leancheck as lc


class LeanSafetyTests(unittest.TestCase):
    def test_residual_renaming_preserves_dependencies(self):
        ri = lc.residual_info(['a✝ b✝ : Nat', 'h : a✝ = b✝'], 'a✝ = b✝')
        self.assertEqual(ri['renames'], ['hR0', 'hR1'])
        self.assertEqual(ri['statement'], 'theorem R (hR0 hR1 : Nat) (h : hR0 = hR1) : hR0 = hR1')
        self.assertIsNone(lc.residual_info([], 'sorry () = 3'))
        self.assertIsNone(lc.residual_info([], 'f ⋯ = 3'))
        self.assertIn('hR0.succ', lc.residual_info(['m✝ : Nat'], 'm✝.succ > 0')['statement'])

    def test_tagged_error_cannot_be_accepted(self):
        items = [('x', 'theorem X : 1 = 1', 'rfl')]
        _, ranges = lc.build(items)
        line = ranges[0][2]
        log = f'/tmp/a.lean:{line}:0: error(lean.unknownIdentifier): missing\n\'T0\' does not depend on any axioms\n'
        self.assertFalse(lc.parse(log, ranges)['x']['ok'])
        self.assertFalse(lc.passport(log, ranges, items)['x']['ok'])
        self.assertIn('missing', lc.messages(log)[0][3])

    def test_let_context_preserves_definition_and_scope(self):
        ri = lc.residual_info(['x : Nat', 'y✝ : Nat := x + 1', 'h : y✝ > x'], 'y✝ > x')
        self.assertEqual(ri['statement'], 'theorem R (x : Nat) : let hR0 : Nat := x + 1; ∀ (h : hR0 > x), hR0 > x')
        self.assertEqual(ri['intro_names'], ['hR0', 'h'])
        self.assertEqual(ri['renames'], ['hR0'])

    def test_resource_failure_never_uses_partial_axioms(self):
        items = [('x', 'theorem X : 1 = 1', 'rfl')]
        result = dict(status='memory_limit', log="'T0' does not depend on any axioms")
        with tempfile.TemporaryDirectory() as folder, patch.object(lc, 'WORK', Path(folder)), patch.object(lc, '_remote_log', return_value=result):
            got = lc.check_many([(items, 'failure')], backend='modal')[0][0]['x']
        self.assertFalse(got['ok'])
        self.assertIsNone(got['elaborates'])
        self.assertEqual(got['error'], 'backend: memory_limit')

    def test_exhausted_batch_splits_once_and_checks_each_candidate(self):
        items = [('good','theorem A : True','trivial'),('bad','theorem B : False','trivial')]
        _, ranges = lc.build([items[1]])
        bad_log = f"x.lean:{ranges[0][2]}:0: error: unsolved goals\n'T0' depends on axioms: [sorryAx]"
        barrier = threading.Barrier(2, timeout=3)
        def respond(src,tag,seconds):
            if 'theorem T1' in src: return dict(status='memory_limit',log='')
            barrier.wait()  # Both split checks must share available worker capacity.
            return dict(status='completed',log=bad_log if ': False' in src else "'T0' does not depend on any axioms")
        with tempfile.TemporaryDirectory() as folder, patch.object(lc,'WORK',Path(folder)), patch.object(lc,'_remote_log',side_effect=respond) as remote:
            got=lc.check_many([(items,'split')],backend='modal')[0][0]
        self.assertEqual(remote.call_count,3)
        self.assertTrue(got['good']['ok'])
        self.assertFalse(got['bad']['ok'])

    def test_sorry_axiom_never_counts_as_proof(self):
        _, ranges = lc.build([('x', 'theorem X : False', 'sorry')])
        self.assertFalse(lc.parse("'T0' depends on axioms: [sorryAx]", ranges)['x']['ok'])


if __name__ == '__main__':
    unittest.main()
