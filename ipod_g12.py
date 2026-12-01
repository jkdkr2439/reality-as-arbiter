"""G12: fractal core check + ablation of the reader node's feedback."""
import json, random
from pathlib import Path
from ipod.core import IPODNode
from ipod.agent import AgentNode
from ipod.components import ReaderNode, DiscreteBelief
from ipod.evaluate import run_world
from ipod.worlds import rect_family, rect_tasks

ag = AgentNode(DiscreteBelief(rect_family))
structure = dict(agent_is_node=isinstance(ag, IPODNode), reader_is_node=isinstance(ag.children['I'], IPODNode),
                 reader_inside_agent=ag.children['I'] is ag.reader, components={k: type(v).__name__ for k, v in ag.children.items()})
train, test = rect_tasks(random.Random(102), 300, 2), rect_tasks(random.Random(602), 300, 2)
full = run_world('rect2noise full reader node', train, test, 'rect', family=rect_family, noise=0.05)
cut = run_world('rect2noise reader feedback cut', train, test, 'rect', family=rect_family, noise=0.05, learn_reader=False)
res = dict(structure=structure, full={k: full[k] for k in ('mean_cost', 'wrong', 'false_verified', 'worst_gap', 'reader_error_rate')},
           cut={k: cut[k] for k in ('mean_cost', 'wrong', 'false_verified', 'worst_gap', 'reader_error_rate')})
res['PASS'] = all(v for k, v in structure.items() if k != 'components') and full['wrong'] == 0 and full['false_verified'] == 0 \
    and (cut['wrong'] > 0 or cut['false_verified'] > 0)
print(json.dumps(res, indent=1))
(Path('results') / 'g12.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
