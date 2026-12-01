"""Generic fractal IPOD node. Every component (and the agent itself) is an IPODNode:
input -> process -> output, with retained data, a feedback path and open unknowns X."""


class IPODNode:
    def __init__(self, name, children=None):
        self.name = name
        self.data = {}          # D: retained structure that changes later turns
        self.X = {}             # open unknowns of this node (what it does not know yet)
        self.children = children or {}
        self.trace = []         # external log (never read back as evidence by the node itself)

    # the four roles; subclasses override what they need
    def input(self, x):
        return x

    def process(self, packet):
        return packet

    def output(self, result):
        return result

    def feedback(self, observed):
        """consequences from the substrate update D (and possibly close X)."""

    def run(self, x):
        o = self.output(self.process(self.input(x)))
        self.trace.append((self.name, 'run'))
        return o

    def log(self, *event):
        self.trace.append((self.name,) + event)
