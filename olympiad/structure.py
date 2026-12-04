"""Phase 17: structures (H + V + C) mined from formal proofs, and the forward fill.
level 1  H = tactic skeleton of a proof, statement-bound names -> positional slots ($x1.., $h1..), hint lists -> holes
level 2  V = each hint inside a hole decomposed into a template (lemma + argument slots), opened by context (C: the
         target's variables and hypotheses of matching kind)."""
import json, os, re
from collections import Counter, defaultdict
from itertools import permutations
from pathlib import Path

HERE = Path(__file__).resolve().parent; RUNS = Path(os.environ.get('OLY_RUNS', HERE / 'runs'))
REL = re.compile(r'(≤|≥|<|>|=|≠|∣|↔|→|∧|∨|¬|∈|∉|⊆)')
SUB = '₀₁₂₃₄₅₆₇₈₉'


def _scan_binders(s):
    """'theorem name binders : goal' -> (list of (names, type, bracket), goal)."""
    m = re.match(r'(theorem|lemma)\s+\S+', s); i = m.end() if m else 0; out = []
    while True:
        while i < len(s) and s[i].isspace(): i += 1
        if i < len(s) and s[i] in '({[⦃':
            close = {'(': ')', '{': '}', '[': ']', '⦃': '⦄'}[s[i]]; depth = 0; j = i
            while j < len(s):
                if s[j] in '({[⦃': depth += 1
                elif s[j] in ')}]⦄':
                    depth -= 1
                    if depth == 0: break
                j += 1
            inner = s[i + 1:j]; k = _top_colon(inner)
            if k is not None: out.append((inner[:k].split(), inner[k + 1:].strip(), s[i]))
            i = j + 1
        else: break
    rest = s[i:].strip()
    goal = rest[1:].strip() if rest.startswith(':') else rest
    return out, goal


def _top_colon(t):
    d = 0
    for i, ch in enumerate(t):
        if ch in '([{': d += 1
        elif ch in ')]}': d -= 1
        elif ch == ':' and d == 0 and (i + 1 >= len(t) or t[i + 1] != '='): return i
    return None


def domain_of(ty):
    for d in ('ℝ', 'ℕ', 'ℤ', 'ℚ', 'ℂ'):
        if d in ty: return d
    return 'other'


def shape(goal):
    """top-level form of the goal: leading binders and the top connective (the context a skeleton's first step needs)."""
    g = goal.strip(); nb = 0
    while g.startswith('∀'):
        k = _top_comma(g)
        if k is None: break
        g = g[k + 1:].strip(); nb += 1
    top = 'atom'
    for sym, name in (('↔', 'iff'), ('→', 'imp'), ('∨', 'or'), ('∧', 'and')):
        if _at_depth0(g, sym): top = name; break
    else:
        if g.startswith('∃'): top = 'exists'
        elif g.startswith('¬'): top = 'not'
    return ('∀' if nb else '') + top


def _at_depth0(t, sym):
    d = 0
    for i, ch in enumerate(t):
        if ch in '([{⟨': d += 1
        elif ch in ')]}⟩': d -= 1
        elif d == 0 and t.startswith(sym, i): return True
    return False


def _top_comma(t):
    d = 0
    for i, ch in enumerate(t):
        if ch in '([{⟨': d += 1
        elif ch in ')]}⟩': d -= 1
        elif ch == ',' and d == 0: return i
    return None


def context(statement):
    """C: variables (name, domain), hypotheses (name, text), goal, meaning key."""
    binders, goal = _scan_binders(statement)
    vars_, hyps = [], []
    for names, ty, br in binders:
        if br == '[': continue
        for n in names:
            (hyps if REL.search(ty) else vars_).append((n, ty))
    dom = Counter(domain_of(t) for _, t in vars_).most_common(1)
    rel = REL.search(goal)
    feats = [f for f, pat in (('div', '/'), ('sqrt', '√|sqrt'), ('abs', '\\|'), ('sum', '∑|∏'), ('pow', '\\^'), ('trig', 'sin|cos|tan'),
                              ('log', 'log|exp'), ('mod', '%|∣|Mod|mod'), ('exists', '∃'), ('forall', '∀'), ('func', '→')) if re.search(pat, goal)]
    key = (dom[0][0] if dom else 'none', rel.group(1) if rel else 'none')
    return dict(vars=vars_, hyps=hyps, goal=goal, key=key, key3=key + (shape(goal),), feats=feats)


def _name_re(n):
    return re.compile(r"(?<![\w" + SUB + r"'.])" + re.escape(n) + r"(?![\w" + SUB + r"'])")


def abstract(text, ctx):
    """statement-bound names -> positional slots; longest names first."""
    names = [(n, f'$x{i + 1}') for i, (n, _) in enumerate(ctx['vars'])] + [(n, f'$h{i + 1}') for i, (n, _) in enumerate(ctx['hyps'])]
    for n, slot in sorted(names, key=lambda x: -len(x[0])):
        text = _name_re(n).sub(slot, text)
    return text


def concretise(text, ctx):
    for i, (n, _) in reversed(list(enumerate(ctx['vars']))): text = text.replace(f'$x{i + 1}', n)
    for i, (n, _) in reversed(list(enumerate(ctx['hyps']))): text = text.replace(f'$h{i + 1}', n)
    return text


def split_top(s, sep=','):
    out, d, cur = [], 0, ''
    for ch in s:
        if ch in '([{⟨': d += 1
        elif ch in ')]}⟩': d -= 1
        if ch == sep and d == 0: out.append(cur.strip()); cur = ''
        else: cur += ch
    if cur.strip(): out.append(cur.strip())
    return out


HOLE = re.compile(r'\[((?:[^\[\]]|\[[^\[\]]*\])*)\]')


def skeleton(proof_abs):
    """(H with holes '[#k]', list of hole contents) from an abstracted proof."""
    holes = []
    def rep(m):
        holes.append(split_top(m.group(1))); return f'[#{len(holes) - 1}]'
    H = HOLE.sub(rep, proof_abs)
    H = re.sub(r'[ \t]+', ' ', H).strip()
    return H, holes


def hint_template(h):
    """'sq_nonneg ($x1 - $x2)' -> canonical template with slots renamed by first appearance: 'sq_nonneg ($a - $b)'."""
    order = []
    for m in re.finditer(r'\$[xh]\d+', h):
        if m.group(0) not in order: order.append(m.group(0))
    t = h
    for i, s in enumerate(order): t = re.sub(re.escape(s) + r'(?!\d)', '§' + 'abcdefghijklmnop'[i] + s[1], t)
    return t, len(order)


def instantiate(template, ctx, cap=60):
    """all assignments of the template's slots to the target's names of the right kind (x: variables, h: hypotheses)."""
    slots = []
    for m in re.finditer(r'§([a-p])([xh])', template):
        if (m.group(1), m.group(2)) not in slots: slots.append((m.group(1), m.group(2)))
    pools = {'x': [n for n, _ in ctx['vars']], 'h': [n for n, _ in ctx['hyps']]}
    out = []
    def rec(i, used, t):
        if len(out) >= cap: return
        if i == len(slots): out.append(t); return
        letter, kind = slots[i]
        for n in pools[kind]:
            if n in used: continue
            rec(i + 1, used | {n}, t.replace(f'§{letter}{kind}', n))
    rec(0, set(), template)
    return out


def mine(records):
    """train records -> store: per meaning key, skeleton counts; per (tactic, key) hint-template counts."""
    sk = defaultdict(Counter); sk3 = defaultdict(Counter); hints = defaultdict(Counter); verbatim = defaultdict(dict); n = 0
    for r in records:
        ctx = context(r['statement'])
        if not ctx['vars'] and not ctx['hyps']: continue
        pa = abstract(r['proof'], ctx); H, holes = skeleton(pa); n += 1
        sk[ctx['key']][H] += 1; sk3[ctx['key3']][H] += 1
        verbatim[ctx['key']].setdefault(H, holes)
        for m, hole in zip(re.finditer(r'(\w+)\s*\[#\d+\]', H), holes):
            for h in hole:
                t, _ = hint_template(h); hints[(m.group(1), ctx['key'])][t] += 1
    return dict(n=n, skeletons={str(k): v.most_common() for k, v in sk.items()}, skeletons3={str(k): v.most_common() for k, v in sk3.items()},
                hints={f'{t}|{k}': v.most_common(200) for (t, k), v in hints.items()},
                verbatim={str(k): v for k, v in verbatim.items()})


def candidates(statement, store, level=2, K=6, M=12):
    """forward: meaning key -> top skeletons -> holes filled (level 1: the most frequent instance verbatim; level 2:
    top hint templates instantiated over the target's context)."""
    ctx = context(statement); key = str(ctx['key'])
    if level == 3:
        out = []
        for H, cnt in store['skeletons3'].get(str(ctx['key3']), [])[:K]:
            for lv in (1, 2):
                for c in _fill(H, key, ctx, store, lv, M):
                    if c not in out: out.append(c)
        return out
    out = []
    for H, cnt in store['skeletons'].get(key, [])[:K]:
        out += _fill(H, key, ctx, store, level, M)
    return out


def _fill(H, key, ctx, store, level, M):
    out = []
    if True:
        def fill(m):
            i = int(m.group(1))
            tac = re.findall(r'(\w+)\s*\[#' + str(i) + r'\]', H)
            if level == 1:
                if H not in store['verbatim'].get(key, {}): raise KeyError(H)
                hole = store['verbatim'][key][H][i]
                return '[' + ', '.join(hole) + ']'
            temps = store['hints'].get(f'{tac[0] if tac else "?"}|{ctx["key"]}', [])
            inst = []; seen = set()
            for t, c in temps:
                for x in instantiate(t, ctx, cap=12):
                    loose = {w for w in re.findall(r"(?<![\w.])h[\w₀-₉']*", x)} - {n for n, _ in ctx['hyps']}
                    if loose: continue                                   # a proof-local name of another problem
                    sig = (t, tuple(sorted(n for n, _ in ctx['vars'] + ctx['hyps'] if _name_re(n).search(x))))
                    if x not in inst and sig not in seen: inst.append(x); seen.add(sig)
                if len(inst) >= M: break
            return '[' + ', '.join(inst[:M]) + ']'
        try: body = re.sub(r'\[#(\d+)\]', fill, H)
        except KeyError: return out
        if '$x' in body or '$h' in body:
            body = concretise(body, ctx)
            if re.search(r'\$[xh]\d', body): return out                  # slot beyond the target's context
        out.append(body)
    return out


# ---------------- level 4: match by the statement's structure (nearest stored problems), fill their skeletons
def statement_signature(statement):
    """the statement with its own names as positional slots and numerals as '#': what stays when constants vary."""
    ctx = context(statement)
    s = abstract(statement.split(':', 1)[1] if ':' in statement else statement, ctx)
    s = re.sub(r'\b\d+(\.\d+)?\b', '#', s)
    return ctx, ' '.join(re.findall(r'\$[xh]\d+|#|[^\s\w]|\w+', s))


class Retriever:
    def __init__(self, records):
        from sklearn.feature_extraction.text import TfidfVectorizer
        self.recs = []; docs = []
        for r in records:
            ctx, sig = statement_signature(r['statement'])
            if not ctx['vars'] and not ctx['hyps']: continue
            self.recs.append((r, ctx)); docs.append(sig)
        self.vec = TfidfVectorizer(token_pattern=r'\S+', ngram_range=(1, 3), min_df=2, sublinear_tf=True)
        self.X = self.vec.fit_transform(docs)

    def candidates(self, statement, k=8):
        """skeletons of the k nearest stored problems, filled with their own hole contents mapped to the target's names."""
        ctx, sig = statement_signature(statement)
        sims = (self.X @ self.vec.transform([sig]).T).toarray().ravel()
        out = []
        for i in sims.argsort()[::-1][:k]:
            r, rctx = self.recs[i]
            body = abstract(r['proof'], rctx)                      # source names -> slots
            body = concretise(body, ctx)                             # slots -> target names
            if re.search(r'\$[xh]\d', body): continue
            if body not in out: out.append(body)
        return out

    def candidates_fill(self, statement, store, k=24, M=12):
        """level 5: skeletons of the k nearest stored problems, holes filled with level-2 templates for the target."""
        ctx, sig = statement_signature(statement); key = str(ctx['key'])
        sims = (self.X @ self.vec.transform([sig]).T).toarray().ravel()
        out = []
        for i in sims.argsort()[::-1][:k]:
            r, rctx = self.recs[i]
            H, holes = skeleton(abstract(r['proof'], rctx))
            if not holes: continue                                   # nothing to re-fill (level 4 covered it)
            for c in _fill(H, key, ctx, store, 2, M):
                if c not in out: out.append(c)
        return out


def first_of(cands):
    """level 6: alternatives in one theorem: first | c1 | c2 ... (each a tactic sequence)."""
    if not cands: return None
    return 'first\n' + '\n'.join('  | ' + c.replace('\n', '\n    ') for c in cands)


# ---------------- levels 6-7: wide alternatives in one theorem; decomposition of the goal into sub-goals
def gen_all(statement, store, rt, wide=False):
    out = []
    for L in (1, 2, 3):
        out += S_candidates_safe(statement, store, L, 12 if wide else 4)
    out += rt.candidates(statement, k=24 if wide else 8)
    out += rt.candidates_fill(statement, store, k=32 if wide else 24)[:20]
    seen, u = set(), []
    for c in out:
        if c not in seen: seen.add(c); u.append(c)
    return u


def S_candidates_safe(statement, store, level, K):
    try: return candidates(statement, store, level=level, K=K)
    except Exception: return []


def _split_top(t, sym):
    parts, d, cur, i = [], 0, '', 0
    while i < len(t):
        ch = t[i]
        if ch in '([{⟨': d += 1
        elif ch in ')]}⟩': d -= 1
        if d == 0 and t.startswith(sym, i): parts.append(cur.strip()); cur = ''; i += len(sym); continue
        cur += ch; i += 1
    parts.append(cur.strip()); return parts


def decompose(statement):
    """goal shape -> (proof prefix pattern, list of derived statements).  imp/forall: intro; and/iff: constructor."""
    m = re.match(r'(theorem|lemma)\s+\S+', statement)
    binders, goal = _scan_binders(statement)
    head = statement[:len(statement) - len(statement.lstrip())] + (m.group(0) if m else 'theorem t')
    k = statement.rfind(goal) if goal else -1
    pre = statement[:k].rstrip().rstrip(':').rstrip() if k > 0 else head
    g = goal.strip(); intro_names, new_binders = [], []
    while g.startswith('∀'):
        c = _top_comma(g)
        if c is None: break
        bnd = g[1:c].strip().strip('()')
        if ':' not in bnd: break
        names, ty = bnd.split(':', 1)
        for n in names.split():
            intro_names.append(n); new_binders.append(f'({n} : {ty.strip()})')
        g = g[c + 1:].strip()
    parts = _split_top(g, '→')
    if len(parts) > 1:
        for j, P in enumerate(parts[:-1]):
            n = f'hI{j}'; intro_names.append(n); new_binders.append(f'({n} : {P})')
        g = parts[-1]
    if intro_names:
        return 'intro ' + ' '.join(intro_names), [pre + ' ' + ' '.join(new_binders) + ' : ' + g]
    for sym in ('↔', '∧'):
        ps = _split_top(g, sym)
        if len(ps) == 2:
            if sym == '∧': return 'constructor', [pre + ' : ' + ps[0], pre + ' : ' + ps[1]]
            return 'constructor', [pre + f' (hI : {ps[0]}) : ' + ps[1], pre + f' (hI : {ps[1]}) : ' + ps[0]]
    return None


def decomposed_candidate(statement, store, rt, depth=2, width=16):
    """one proof: shape step, then on each sub-goal 'first' over its own candidates (recursively)."""
    d = decompose(statement)
    if d is None or depth == 0:
        c = gen_all(statement, store, rt)[:width]
        return first_of(c) if c else None
    step, subs = d
    blocks = []
    for sub in subs:
        b = decomposed_candidate(sub, store, rt, depth - 1, width)
        if b is None: return None
        blocks.append(b)
    if step.startswith('intro'):
        if 'hI' in step and subs:                                 # iff mp/mpr hyps are introduced per branch below
            pass
        return step + '\n' + blocks[0]
    if len(subs) == 2 and '(hI :' in subs[0]:
        return 'constructor\n' + '\n'.join('· intro hI\n  ' + b.replace('\n', '\n  ') for b in blocks)
    return 'constructor\n' + '\n'.join('· ' + b.replace('\n', '\n  ') for b in blocks)


# ---------------- level 8: constants of the statement become slots too (numerals mapped by position)
NUM = re.compile(r'(?<![\w.₀-₉$])\d+(?:\.\d+)?(?![\w.])')


def statement_numbers(statement):
    body = statement.split(':', 1)[1] if ':' in statement else statement
    return NUM.findall(body)


def map_numbers(proof, src_nums, dst_nums):
    """numerals of the source proof that are statement constants (unique value) -> the target's constant at the same position."""
    if len(src_nums) != len(dst_nums) or src_nums == dst_nums: return None
    m = {}
    for a, b in zip(src_nums, dst_nums):
        if a in m and m[a] != b: return None                      # one source value used for two target values
        m[a] = b
    m = {a: b for a, b in m.items() if a != b and a not in ('0', '1')}
    if not m: return None
    return NUM.sub(lambda x: m.get(x.group(0), x.group(0)), proof)


def _candidates_numbers(self, statement, k=24):
    ctx, sig = statement_signature(statement)
    sims = (self.X @ self.vec.transform([sig]).T).toarray().ravel()
    dst = statement_numbers(statement); out = []
    for i in sims.argsort()[::-1][:k]:
        r, rctx = self.recs[i]
        body = map_numbers(r['proof'], statement_numbers(r['statement']), dst)
        if body is None: continue
        body = concretise(abstract(body, rctx), ctx)
        if re.search(r'\$[xh]\d', body) or body in out: continue
        out.append(body)
    return out


Retriever.candidates_numbers = _candidates_numbers


# ---------------- level 9: where a candidate stopped with goals left, the closing step is the variable
def mine_closers(records, top=12):
    """per meaning key: most frequent last tactic lines (abstracted), the closing steps of stored proofs."""
    c = defaultdict(Counter)
    for r in records:
        ctx = context(r['statement'])
        lines = [l.strip() for l in abstract(r['proof'], ctx).split('\n') if l.strip()]
        if not lines: continue
        last = re.sub(r'^(<;>\s*)', '', lines[-1])
        c[str(ctx['key'])][last] += 1
    return {k: [t for t, _ in v.most_common(top)] for k, v in c.items()}


GENERIC_CLOSERS = ['linarith', 'nlinarith', 'norm_num', 'simp_all', 'omega', 'positivity', 'ring_nf', 'field_simp', 'aesop']


def with_closers(body, statement, closers, store):
    ctx = context(statement); key = str(ctx['key']); cl = []
    for t in closers.get(key, []) + GENERIC_CLOSERS:
        x = concretise(t, ctx)
        if re.search(r'\$[xh]\d', x): continue
        if '[#' in x or x.count('[') != x.count(']') or x.count('(') != x.count(')') or not re.match(r'[a-z_]+', x): continue
        if x not in cl: cl.append(x)
    hints = _fill('nlinarith [#0]', key, ctx, store, 2, 12)
    cl = hints + cl
    return body + '\nall_goals\n  first\n' + '\n'.join('  | ' + c.replace('\n', '\n    ') for c in cl[:16])


# ---------------- exploratory (after the stop rule): a witness for an existential is a value
CLOSE_W = ['norm_num', 'simp', 'decide', 'constructor <;> norm_num', 'refine ⟨by norm_num, by norm_num⟩', 'norm_num [Nat.Prime] <;> decide',
           'constructor <;> linarith', 'linarith', 'nlinarith', 'omega', 'ring_nf', 'simp <;> norm_num', 'exact ⟨by norm_num, by norm_num⟩']


def witness_candidates(statement, cap=24):
    """∃ x, P x  ->  use v; close, for v from the statement's constants, small integers and simple fractions."""
    binders, goal = _scan_binders(statement)
    g = goal.strip()
    if not g.startswith('∃'): return []
    nb = len(re.findall(r'∃', g.split(',')[0])) or 1
    nums = list(dict.fromkeys(statement_numbers(statement)))
    vals = nums + [str(v) for v in range(-3, 13)] + ['1/2', '1/3', '2/3', '3/2']
    vals = list(dict.fromkeys(vals))[:cap]
    close = 'first\n' + '\n'.join('  | ' + c for c in CLOSE_W)
    return ['use ' + v + '\n' + close for v in vals]


# ---------------- exploratory: intermediate facts (have-lines) as hint terms
HAVE = re.compile(r'^\s*have\s+[^\s:]+\s*:\s*(.+?)\s*:=\s*(.+?)\s*$')


def mine_facts(records, top=60):
    c = defaultdict(Counter)
    for r in records:
        ctx = context(r['statement'])
        for line in abstract(r['proof'], ctx).split('\n'):
            m = HAVE.match(line)
            if not m: continue
            stmt, pf = m.group(1), m.group(2)
            if pf.startswith('by') and len(pf) > 120: continue
            if stmt.count('(') != stmt.count(')') or pf.count('(') != pf.count(')'): continue
            if pf == 'by' or re.search(r'(?<![\w$])h[\w₀-₉\']*', pf.replace('$h', '§')): continue   # local names of that proof
            term = f'({pf} : {stmt})' if pf.startswith('by ') else f'({pf} : {stmt})'
            t, _ = hint_template(term)
            c[str(ctx['key'])][t] += 1
    return {k: [t for t, _ in v.most_common(top)] for k, v in c.items()}


def fact_candidates(statement, store, facts, M=12):
    ctx = context(statement); key = str(ctx['key'])
    fs = []; seen = set()
    for t in facts.get(key, []):
        for x in instantiate(t, ctx, cap=4):
            sig = (t, tuple(sorted(n for n, _ in ctx['vars'] + ctx['hyps'] if _name_re(n).search(x))))
            if x not in fs and sig not in seen: fs.append(x); seen.add(sig)
        if len(fs) >= M: break
    if not fs: return []
    hints = _fill('nlinarith [#0]', key, ctx, store, 2, 12)
    base = hints[0][len('nlinarith ['):-1] if hints else ''
    out = [f'nlinarith [{", ".join(fs)}{", " + base if base else ""}]', f'nlinarith [{", ".join(fs[:6])}]']
    return out


# ---------------- G78: intermediate facts as sub-problems
HAVE_HEAD = re.compile(r'^\s*have\s+[^\s:]+\s*:\s*(.+?)\s*:=')


def mine_fact_templates(records, top=80):
    """'have h : STMT := ...' statements of train proofs, as templates over the statement's slots, per meaning key."""
    c = defaultdict(Counter)
    for r in records:
        ctx = context(r['statement'])
        for line in abstract(r['proof'], ctx).split('\n'):
            m = HAVE_HEAD.match(line)
            if not m: continue
            st = m.group(1)
            if st.count('(') != st.count(')') or not re.search(r'\$x\d', st): continue
            if re.search(r"(?<![\w$])h[\w₀-₉']*", st.replace('$h', '§')): continue
            t, _ = hint_template(st)
            c[str(ctx['key'])][t] += 1
    return {k: [t for t, _ in v.most_common(top)] for k, v in c.items()}


def with_hyps(statement, hyps):
    """the statement with extra hypotheses (name, prop) inserted before the goal."""
    binders, goal = _scan_binders(statement)
    k = statement.rfind(goal)
    pre = statement[:k].rstrip().rstrip(':').rstrip()
    return pre + ' ' + ' '.join(f'({n} : {p})' for n, p in hyps) + ' : ' + goal


def fact_problems(statement, templates, F=12):
    """instantiated candidate facts of the target, each as its own problem (same binders, the fact as goal)."""
    ctx = context(statement); key = str(ctx['key']); facts = []; seen = set()
    for t in templates.get(key, []):
        for x in instantiate(t, ctx, cap=3):
            sig = (t, tuple(sorted(n for n, _ in ctx['vars'] if _name_re(n).search(x))))
            if x in facts or sig in seen: continue
            facts.append(x); seen.add(sig)
        if len(facts) >= F: break
    binders, goal = _scan_binders(statement); k = statement.rfind(goal)
    pre = statement[:k].rstrip().rstrip(':').rstrip()
    return [(f, pre + ' : ' + f) for f in facts]


def _neighbor_facts(self, statement, k=16, F=12):
    """'have' statements of the k nearest stored problems, names mapped to the target (facts specific to the problem kind)."""
    ctx, sig = statement_signature(statement)
    sims = (self.X @ self.vec.transform([sig]).T).toarray().ravel()
    out = []
    for i in sims.argsort()[::-1][:k]:
        r, rctx = self.recs[i]
        for line in abstract(r['proof'], rctx).split('\n'):
            m = HAVE_HEAD.match(line)
            if not m: continue
            f = concretise(m.group(1), ctx)
            if re.search(r'\$[xh]\d', f) or f.count('(') != f.count(')'): continue
            if re.search(r"(?<![\w.])h[\w₀-₉']*", f) and not any(_name_re(n).search(f) for n, _ in ctx['hyps']): continue
            if f not in out: out.append(f)
        if len(out) >= F: break
    binders, goal = _scan_binders(statement); kk = statement.rfind(goal)
    pre = statement[:kk].rstrip().rstrip(':').rstrip()
    return [(f, pre + ' : ' + f) for f in out[:F]]


Retriever.neighbor_facts = _neighbor_facts


# ---------------- level 13: imagination anchored by IPOD roles
CLOSERS13 = ['linarith', 'nlinarith', 'norm_num', 'simp_all', 'omega', 'positivity', 'ring_nf', 'field_simp', 'aesop',
             'nlinarith [sq_nonneg (§a - §b)]']


def ipod_candidates(statement, store, rt, per_block=12):
    """known pieces (hypotheses) tried in each role, composed vertically (role step then closers) and horizontally
    (pairs of hypotheses combined); systematic enumeration; returned as 'first' blocks."""
    ctx = context(statement); hyps = [n for n, _ in ctx['hyps']]; vs = [n for n, _ in ctx['vars']]
    closers = []
    for c in CLOSERS13:
        if '§' in c:
            closers += [c.replace('§a', a).replace('§b', b) for i, a in enumerate(vs) for b in vs[i + 1:]][:4]
        else: closers.append(c)
    steps = []
    for h in hyps:                                            # one piece, each role
        steps += [f'rw [{h}]', f'rw [← {h}]', f'simp only [{h}]', f'subst {h}' if True else '', f'field_simp [{h}]']   # P
        steps += [f'have hI := {h}', f'nlinarith [{h}]', f'linarith [{h}]']                                       # I
        steps += [f'rw [{h}] at *', f'norm_num at {h}']                                                           # P on data
    for i, a in enumerate(hyps):                              # horizontal: two pieces combined
        for b in hyps[i + 1:]:
            steps += [f'nlinarith [{a}, {b}, mul_pos {a} {b}]', f'nlinarith [{a}, {b}, mul_nonneg {a}.le {b}.le]',
                      f'linarith [{a}, {b}]', f'rw [{a}] at {b}']
    goal = ctx['goal']
    if _at_depth0(goal, '∧') or _at_depth0(goal, '↔'): steps.insert(0, 'constructor')                           # O: split the target
    if goal.lstrip().startswith('∃'): steps += [f'use {v}' for v in statement_numbers(statement)[:4]]           # O: witness
    steps = [s for s in dict.fromkeys(steps) if s]
    close = 'all_goals first\n' + '\n'.join('  | ' + c for c in closers)
    cands = [s + '\n' + close for s in steps]
    cands += [s1 + '\n' + s2 + '\n' + close for s1 in steps[:6] for s2 in steps[:6] if s1 != s2][:24]          # vertical, 2 steps
    blocks = [first_of(cands[i:i + per_block]) for i in range(0, len(cands), per_block)]
    return [b for b in blocks if b][:6]
