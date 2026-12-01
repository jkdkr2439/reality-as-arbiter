"""The grounded agent: one IPODNode composed of I (reader), P (belief + expected-value decision),
O (gate + display) and D (verified memory). The same class runs every world through an adapter."""
from .core import IPODNode
from .components import ReaderNode, GateNode, DisplayNode, MemoryNode, READ, TEST


class Episode:
    def __init__(self):
        self.cost = 0
        self.reads = {}
        self.committed = False
        self.answer = None
        self.ok = None
        self.tests = 0


class AgentNode(IPODNode):
    def __init__(self, belief, learn_reader=True):
        self.reader = ReaderNode(learn=learn_reader)
        self.belief = belief
        self.gate = GateNode(self.reader)
        self.display = DisplayNode()
        self.memory = MemoryNode()
        super().__init__('agent', dict(I=self.reader, P=self.belief, O=self.gate, display=self.display, D=self.memory))

    def run(self, world, budget=None):
        """one task; returns (episode, statement)."""
        ep = Episode()
        h = world.h
        order = world.order()
        while True:
            known = dict(ep.reads)
            if len(known) == h and self.gate.may_commit_record(h, len(known)):
                ep.committed, ep.answer = True, [known[i] for i in range(h)]
                ep.ok = world.verify_all(ep.answer)            # scored offline; not visible to the agent
                self.memory.write(ep.answer, 'TRUSTED_RECORD')
                return ep, self.display.say(ep, 1.0, ep.answer)
            hyp, p = self.belief.hypothesis(h, known, self.reader.eps())
            unread = h - len(known)
            if len(known) == h:                                # full record but the reader does not trust it
                hyp, p, act = [known[i] for i in range(h)], self.reader.p_record(h), 'TEST'
            else:
                act = 'TEST' if (hyp is not None and p * unread > TEST) else 'READ'
            need = TEST if act == 'TEST' else READ
            if budget is not None and ep.cost + need > budget:
                return ep, self.display.say(ep, p, hyp)
            if act == 'READ':
                i = next(i for i in order if i not in known)
                self.reader.read(world, i, ep)
                continue
            ep.cost += TEST
            ep.tests += 1
            bad = world.test(hyp)                              # substrate: first broken place, or None
            if bad is None:
                ep.committed, ep.answer, ep.ok = True, list(hyp), True
                truth = {i: world.matches(i, v) for i, v in ep.reads.items()}
                self.reader.feedback((ep.reads, truth))
                self.memory.write(ep.answer, 'RECEIPT')
                return ep, self.display.say(ep, 1.0, ep.answer)
            j, true_v = bad
            if j in ep.reads:
                self.reader.feedback(({j: ep.reads[j]}, {j: world.matches(j, ep.reads[j])}))
            ep.reads[j] = true_v                               # the substrate's report is exact
