"""Offline integration contracts. No Modal request or experiment is submitted."""
import json
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import Mock, patch

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'olympiad')]
import leancheck as LC
import p19
from ipod.agent import AgentNode, Episode
from ipod.components import DisplayNode, MemoryNode
from ipod.worlds import TaskWorld
from smodel import engine as E


class ArchitectureContracts(unittest.TestCase):
    def test_unverified_memory_rejected(self):
        memory=MemoryNode()
        self.assertFalse(memory.write([1,2],'GUESS'))
        self.assertEqual(memory.data['verified'],[])
        self.assertTrue(memory.write([1,2],'RECEIPT'))
        self.assertEqual(memory.data['verified'],[[1,2]])

    def test_display_downgrades_uncommitted_guess(self):
        display=DisplayNode(); ep=Episode()
        self.assertEqual(display.say(ep,.99,[1])[0],'LIKELY')
        self.assertEqual(display.say(ep,0,None)[0],'UNKNOWN')

    def test_zero_budget_does_not_commit_or_write_memory(self):
        belief=Mock(); belief.hypothesis.return_value=([1,1,1],.9)
        agent=AgentNode(belief)
        episode,statement=agent.run(TaskWorld([1,7,1]),budget=0)
        self.assertFalse(episode.committed)
        self.assertEqual(episode.cost,0)
        self.assertEqual(statement[0],'LIKELY')
        self.assertEqual(agent.memory.data['verified'],[])

    def test_substrate_returns_actual_first_counterexample(self):
        self.assertEqual(TaskWorld([2,4,6]).test([2,5,7]),(1,4))
        self.assertIsNone(TaskWorld([2,4,6]).test([2,4,6]))

    def test_rule_parser_rejects_calls_names_and_noninteger_literals(self):
        for source in ('__import__("os")','k.x','x+1','1.5*k','[k]'):
            with self.subTest(source=source),self.assertRaises((E.RuleError,SyntaxError)):
                E._compile(source)

    def test_counts_only_remain_likely_without_calling_kernel(self):
        # Exact sums of a constant layer. Use the real output gate; isolate expensive search.
        with patch.object(E,'tables',return_value=({},{})), patch.object(E,'load_library',return_value={}), \
             patch.object(E,'match_structure',return_value=(1,'n','test-constant')), \
             patch.object(E.C,'lean_batch') as kernel:
            answer=E.solve({'name':'counts-only contract','counts':list(range(1,15))})
        self.assertEqual(answer['status'],'LIKELY')
        kernel.assert_not_called()

    def test_gate_stamp_is_per_gate_and_event(self):
        with tempfile.TemporaryDirectory() as folder:
            bus=p19.Bus(Path(folder)/'events.jsonl');bus.round=0
            bus.emit('problem',pid='a');bus.emit('problem',pid='b')
            self.assertEqual(len(bus.take('A','problem',lambda e:e['pid']=='a')),1)
            self.assertEqual(len(bus.take('A','problem')),1)
            self.assertEqual(bus.take('A','problem'),[])
            self.assertEqual(len(bus.take('B','problem')),2)
            rows=[json.loads(x) for x in bus.path.read_text().splitlines()]
            self.assertEqual([x['id'] for x in rows],[0,1])

    def test_conditions_skip_only_matching_route_feature(self):
        rt=Mock();rt.candidates.return_value=[];rt.candidates_fill.return_value=[]
        with patch.object(p19.S,'candidates',return_value=['rfl']),patch.object(p19.S,'gen_all',return_value=[]), \
             patch.object(p19.S,'first_of',return_value=''),patch.object(p19,'features',return_value=['has-div']), \
             patch.object(p19,'route',return_value='r'):
            skipped=[0]
            self.assertEqual(p19.candidates('s',{},rt,False,{'r':'has-div'},skipped),[])
            self.assertEqual(skipped,[1])
            self.assertEqual(p19.candidates('s',{},rt,False,{},[0]),[(1,'rfl')])

    def test_infrastructure_outcomes_are_unknown(self):
        _,ranges=LC.build([('x','theorem A : True','trivial')])
        for status in ('memory_limit','wall_timeout','call_timeout','output_limit','process_error','environment_error'):
            with self.subTest(status=status):
                got=LC._backend_verdict({'status':status,'log':"'T0' does not depend on any axioms"},ranges,[])['x']
                self.assertFalse(got['ok']);self.assertIsNone(got['elaborates'])
                self.assertEqual(got['error'],'backend: '+status)

    def test_corrupted_cache_identity_is_rejected(self):
        import hashlib
        source='theorem A : True := by trivial'
        with tempfile.TemporaryDirectory() as folder,patch.object(LC,'WORK',Path(folder)):
            cache=Path(folder)/'cache';cache.mkdir()
            (cache/f'{LC.POLICY}-180-{hashlib.sha256(source.encode()).hexdigest()}.json').write_text(json.dumps({'source_sha256':'wrong','policy':LC.POLICY}))
            with patch('modal.Function.from_name') as remote,self.assertRaises(ValueError):
                LC._remote_log(source,'bad-cache',180)
            remote.assert_not_called()

    def test_expired_budget_does_not_dispatch(self):
        with tempfile.TemporaryDirectory() as folder,patch.object(LC,'WORK',Path(folder)),patch.object(LC,'REMOTE_DEADLINE',0):
            with patch('modal.Function.from_name') as remote,self.assertRaises(RuntimeError):
                LC._remote_log('theorem A : True := by trivial','deadline',180)
            remote.assert_not_called()

    def test_owned_call_timeout_requests_cancellation(self):
        call=Mock();call.object_id='test-only';call.get.side_effect=TimeoutError()
        with tempfile.TemporaryDirectory() as folder,patch.object(LC,'WORK',Path(folder)), \
             patch.object(LC,'REMOTE_DEADLINE',time.monotonic()+500), \
             patch('modal.Function.from_name') as remote:
            remote.return_value.spawn.return_value=call
            result=LC._remote_log('theorem A : True := by trivial','owned-timeout',180)
            self.assertEqual(result['status'],'call_timeout')
            call.cancel.assert_called_once_with(terminate_containers=True)
            record=json.loads((Path(folder)/'owned-timeout.call.json').read_text())
            self.assertEqual(record['call_id'],'test-only')


if __name__=='__main__': unittest.main()
