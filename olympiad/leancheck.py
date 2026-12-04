"""Batch Lean check with Mathlib: many theorems per file (one import), errors mapped back to each theorem,
acceptance = no error in its range and '#print axioms' without sorryAx.
backend 'local' (this machine) or 'modal' (olympiad-lean app, many files in parallel)."""
import os, re, subprocess, time, json, hashlib, shutil
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from lean_guard import POLICY, MAX_SECONDS
from pathlib import Path

HERE = Path(__file__).resolve().parent; PROJ = HERE / 'lean'; WORK = Path(os.environ.get('OLY_RUNS', HERE / 'runs')) / 'lean'; WORK.mkdir(parents=True, exist_ok=True)
BIN = Path(os.environ['LEAN_BIN']) if os.environ.get('LEAN_BIN') else None
def lean_executable(name):
    if BIN is not None:
        return str(BIN / (name + ('.exe' if os.name == 'nt' else '')))
    resolved = shutil.which(name)
    if not resolved:
        raise RuntimeError(f'{name} is not on PATH; install Lean or set LEAN_BIN')
    return resolved
PRELUDE = "import Mathlib\nimport Aesop\n\nset_option maxHeartbeats {hb}\nset_option maxErrors 1000000\nset_option pp.numericTypes true\nset_option pp.natLit false\nset_option pp.funBinderTypes true\nset_option pp.piBinderTypes true\nset_option pp.letVarTypes true\nset_option pp.fullNames true\nset_option pp.proofs true\nset_option pp.deepTerms true\nset_option pp.coercions.types true\n\nopen BigOperators Real Nat Topology Rat\n\n"
BACKEND = os.environ.get('LEAN_BACKEND', 'local')
FULL = False                                   # Phase 19: return the full failure passport
REMOTE_DEADLINE = None
REMOTE_STATS = dict(batches=0, cache_hits=0, uncached_seconds=0.0, peak_rss_mib=0.0, statuses={})


def _save_json(path, value):
    import tempfile
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, delete=False) as f:
        json.dump(value, f, ensure_ascii=False)
        temp = f.name
    os.replace(temp, path)


def _remote_log(src, tag, seconds):
    import modal
    digest = hashlib.sha256(src.encode()).hexdigest()
    cache = WORK / 'cache' / f'{POLICY}-{seconds}-{digest}.json'
    if cache.exists():
        result = json.loads(cache.read_text(encoding='utf-8'))
        if result.get('source_sha256') != digest or result.get('policy') != POLICY:
            raise ValueError('Mismatched Lean cache identity')
        return dict(result, cache_hit=True)
    if time.monotonic() >= REMOTE_DEADLINE:
        raise RuntimeError('Lean run budget exhausted before dispatch')
    # Record each newly submitted call; a client deadline also bounds platform
    # crash retries, which are not governed by Modal's application retries=0.
    call = modal.Function.from_name('olympiad-lean', 'check').spawn(src, seconds)
    _save_json(WORK / f'{tag}.call.json', dict(call_id=call.object_id, source_sha256=digest, policy=POLICY))
    try:
        result = call.get(timeout=min(seconds + 120, max(1, REMOTE_DEADLINE - time.monotonic())))
    except TimeoutError:
        call.cancel(terminate_containers=True)
        return dict(policy=POLICY, source_sha256=digest, status='call_timeout', log='')
    if not isinstance(result, dict) or result.get('source_sha256') != digest or result.get('policy') != POLICY:
        raise ValueError('Unversioned or mismatched Lean backend result')
    _save_json(cache, result)
    _save_json(WORK / f'{tag}.backend.json', result)
    (WORK / f'{tag}.log').write_text(result['log'], encoding='utf-8')
    return dict(result, cache_hit=False)


def _record_backend(log):
    REMOTE_STATS['batches'] += 1
    REMOTE_STATS['cache_hits'] += bool(log.get('cache_hit'))
    if not log.get('cache_hit'): REMOTE_STATS['uncached_seconds'] += log.get('seconds', 0)
    REMOTE_STATS['peak_rss_mib'] = max(REMOTE_STATS['peak_rss_mib'], log.get('peak_rss_mib', 0))
    status = log['status']; REMOTE_STATS['statuses'][status] = REMOTE_STATS['statuses'].get(status, 0) + 1


def _backend_verdict(log, ranges, items):
    _record_backend(log)
    if log['status'] != 'completed':
        return {r[0]:dict(ok=False, elaborates=None, error='backend: ' + log['status']) for r in ranges}
    return passport(log['log'], ranges, items) if FULL else parse(log['log'], ranges)


def modernise(t):
    """old big-operator syntax '∑ i in s, f' -> '∑ i ∈ s, f' (Mathlib renamed it)."""
    return re.sub(r'([∑∏]\s*[^,∈]*?)\s+in\s+', r'\1 ∈ ', t)


def rename(statement, new):
    statement = modernise(statement)
    return re.sub(r'^(theorem|lemma)\s+\S+', f'theorem {new}', statement, count=1, flags=re.M)


def build(items, hb=400000, preamble=''):
    src = PRELUDE.format(hb=hb) + (preamble + chr(10) * 2 if preamble else ''); ranges = []
    for i, (key, st, pf) in enumerate(items):
        name = f'T{i}'; body = modernise(pf) if pf is not None else 'sorry'
        body = '\n'.join('  ' + l for l in body.split('\n'))
        start = src.count('\n') + 1
        src += rename(st, name) + ' := by\n' + body + '\n\n'
        ranges.append((key, name, start, src.count('\n'), pf is None))
    for r in ranges: src += f'#print axioms {r[1]}\n'
    return src, ranges


def parse(log, ranges):
    errs = [(int(m.group(1)), m.group(2)) for m in re.finditer(r'\.lean:(\d+):\d+: error(?:\([^\n)]*\))?: (.*)', log)]
    axioms = {m.group(1): m.group(2) for m in re.finditer(r"'(T\d+)' depends on axioms: \[([^\]]*)\]", log)}
    nodep = set(re.findall(r"'(T\d+)' does not depend on any axioms", log))
    out = {}
    for key, name, a, b, stmt_only in ranges:
        e = [msg for ln, msg in errs if a <= ln <= b]
        stmt_err = [msg for ln, msg in errs if ln == a]
        has_ax = name in axioms or name in nodep
        ok = not e and has_ax and 'sorryAx' not in axioms.get(name, '')
        out[key] = dict(ok=ok, elaborates=has_ax and not (e if stmt_only else stmt_err), error=e[0][:200] if e else None)
    return out


def _local(src, tag, timeout):
    f = WORK / f'{tag}.lean'; f.write_text(src, encoding='utf-8')
    env = dict(os.environ)
    if BIN is not None: env['PATH'] = str(BIN) + os.pathsep + env.get('PATH', '')
    p = subprocess.run([lean_executable('lake'), 'env', lean_executable('lean'), '-DmaxErrors=1000000', str(f)], cwd=PROJ, capture_output=True,
                       text=True, encoding='utf-8', errors='replace', timeout=timeout, env=env)
    return p.stdout + p.stderr


def check(items, tag, hb=400000, timeout=3600):
    """items: list of (key, statement, proof or None). -> ({key: dict(ok, elaborates, error)}, seconds)"""
    return check_many([(items, tag)], hb, timeout)[0]


def check_many(jobs, hb=400000, timeout=3600, backend=None):
    """jobs: list of (items, tag). Runs them (in parallel on Modal) -> list of (result, seconds)."""
    global REMOTE_DEADLINE
    backend = backend or BACKEND
    if not jobs: return []
    built = [build(j[0], hb, j[2] if len(j) > 2 else '') for j in jobs]
    items_of = {id(r): j[0] for (_, r), j in zip(built, jobs)}
    t = time.time()
    for (src, _), (_, tag, *_r) in zip(built, jobs):
        (WORK / f'{tag}.lean').write_text(src, encoding='utf-8')
    if backend == 'modal':
        if REMOTE_DEADLINE is None:
            REMOTE_DEADLINE = time.monotonic() + int(os.environ.get('LEAN_RUN_SECONDS', '5400'))
        with ThreadPoolExecutor(max_workers=16) as pool:
            seconds = min(timeout, MAX_SECONDS)
            pending = {pool.submit(_remote_log, src, job[1], seconds):(i,None)
                       for i,((src,_),job) in enumerate(zip(built,jobs))}
            logs = [None] * len(jobs)
            remaining_parts, completed = {}, 0
            try:
                while pending:
                    ready, _ = wait(pending, return_when=FIRST_COMPLETED)
                    for f in ready:
                        i, part = pending.pop(f)
                        result = f.result()
                        if part is None:
                            items, tag, *rest = jobs[i]
                            if len(items)>1 and result['status'] in ('memory_limit','wall_timeout','output_limit'):
                                parts = []; logs[i] = dict(status='split',original=result,parts=parts)
                                remaining_parts[i] = len(items)
                                # Share the same bounded pool. Never nest pools or
                                # recursively split a single-candidate failure.
                                for j,item in enumerate(items):
                                    src,ranges = build([item],hb,rest[0] if rest else '')
                                    subtag = f'{tag}_split{j}'
                                    (WORK/f'{subtag}.lean').write_text(src,encoding='utf-8')
                                    entry = [ranges,[item],None]; parts.append(entry)
                                    pending[pool.submit(_remote_log,src,subtag,seconds)] = (i,entry)
                                continue
                            logs[i] = result
                        else:
                            part[2] = result
                            remaining_parts[i] -= 1
                            if remaining_parts[i]: continue
                        completed += 1
                        if completed % 50 == 0 or completed == len(jobs):
                            print(json.dumps(dict(stage='lean_batches',done=completed,total=len(jobs))),flush=True)
            except Exception:
                for f in pending: f.cancel()
                raise
        if time.monotonic() >= REMOTE_DEADLINE:
            raise RuntimeError('Lean run budget exhausted; no complete measurement')
    else:
        logs = []
        for (src, _), (_, tag, *_r) in zip(built, jobs):
            try: logs.append(_local(src, tag, timeout))
            except subprocess.TimeoutExpired as e: logs.append(e)
    sec = (time.time() - t) / max(1, len(jobs)); out = []
    for (src, ranges), (_, tag, *_r), log in zip(built, jobs, logs):
        (WORK / f'{tag}.lean').write_text(src, encoding='utf-8')
        if isinstance(log, BaseException):
            out.append(({r[0]: dict(ok=False, elaborates=None, error=f'backend: {type(log).__name__}') for r in ranges}, sec)); continue
        if isinstance(log, dict):
            if log['status']=='split':
                _record_backend(log['original']); merged = {}
                for subranges, subitems, sublog in log['parts']:
                    merged.update(_backend_verdict(sublog, subranges, subitems))
                out.append((merged, sec))
            else:
                out.append((_backend_verdict(log, ranges, items_of[id(ranges)]), sec))
            continue
        (WORK / f'{tag}.log').write_text(log[-20000:], encoding='utf-8')
        out.append((passport(log, ranges, items_of[id(ranges)]) if FULL else parse(log, ranges), sec))
    return out


# ---------------- Phase 19: the full failure passport
MSG = re.compile(r'^(?:[A-Za-z]:)?[^\n:]*\.lean:(\d+):(\d+): (error|warning|info)(?:\([^\n)]*\))?: ', re.M)


def messages(log):
    """[(line, col, severity, text)] with the full multi-line text of every Lean message."""
    out, ms = [], list(MSG.finditer(log))
    for i, m in enumerate(ms):
        end = ms[i + 1].start() if i + 1 < len(ms) else len(log)
        out.append((int(m.group(1)), int(m.group(2)), m.group(3), log[m.end():end].rstrip()))
    return out


def goal_blocks(text):
    """goal states in a message: [(hyp lines, target)]; a block ends at its '⊢' line (plus indented continuation)."""
    lines = text.split('\n')[1:]; blocks, cur, i = [], [], 0
    while i < len(lines):
        l = lines[i]
        if l.startswith('⊢'):
            tgt = [l[1:].strip()]; i += 1
            while i < len(lines) and lines[i].startswith(' ') and not lines[i].strip().startswith('⊢'):
                tgt.append(lines[i].strip()); i += 1
            hyps = []
            for h in cur:
                if h.startswith('case ') or not h.strip(): continue
                if h.startswith(' ') and hyps: hyps[-1] += ' ' + h.strip()
                else: hyps.append(h.strip())
            blocks.append((hyps, ' '.join(tgt))); cur = []
            continue
        cur.append(l); i += 1
    return blocks


def residual_info(hyps, target, name='R'):
    """a goal state -> a theorem statement (hypotheses as binders); None for forms that cannot be restated."""
    if any(re.search(r'\?|⋯|\bsorry\b', x) for x in [target, *hyps]): return None
    binders, replacements, renames = [], {}, []
    telescope, intro_names = [], []
    def renamed(text):
        for old, new in replacements.items():
            text = re.sub(r"(?<![\w'.₀-₉])" + re.escape(old) + r"(?![\w'₀-₉✝])", new, text)
        return text
    occupied = set(re.findall(r"[\w'.₀-₉]+", ' '.join([*hyps, target])))
    for h in hyps:
        if ' : ' not in h: return None
        names, ty = h.split(' : ', 1)
        definition = None
        if ' := ' in ty:
            ty, definition = ty.split(' := ', 1)
        elif ':=' in ty: return None
        ns = []
        for n in names.split():
            if '✝' in n:
                k = len(renames)
                while f'hR{k}' in occupied: k += 1
                fresh = f'hR{k}'; occupied.add(fresh)
                replacements[n] = fresh; renames.append(fresh); n = fresh
            elif not re.match(r"^[\w'.₀-₉]+$", n):
                return None
            ns.append(n)
        binder = f"({' '.join(ns)} : {renamed(ty)})"
        if definition is not None:
            if len(ns) != 1: return None
            telescope.append(f"let {ns[0]} : {renamed(ty)} := {renamed(definition)}; ")
            intro_names.extend(ns)
        elif telescope:
            telescope.append(f'∀ {binder}, ')
            intro_names.extend(ns)
        else:
            binders.append(binder)
    return dict(statement=f"theorem {name} {' '.join(binders)} : {''.join(telescope)}{renamed(target)}",
                renames=renames, intro_names=intro_names)


def residual_statement(hyps, target, name='R'):
    info = residual_info(hyps, target, name)
    return info['statement'] if info else None


def passport(log, ranges, items):
    """per candidate: ok, error kind text, break line inside the body (0-based), residual goals at the end or at the break."""
    ms = messages(log)
    axioms = {m.group(1): m.group(2) for m in re.finditer(r"'(T\d+)' depends on axioms: \[([^\]]*)\]", log)}
    nodep = set(re.findall(r"'(T\d+)' does not depend on any axioms", log))
    out = {}
    for (key, name, a, b, stmt_only), (_, st, pf) in zip(ranges, items):
        errs = [(ln, txt) for ln, col, sev, txt in ms if sev == 'error' and a <= ln <= b]
        has_ax = name in axioms or name in nodep
        ok = not errs and has_ax and 'sorryAx' not in axioms.get(name, '')
        body_start = a + rename(st, name).count('\n') + 1                 # first line of the proof body
        rec = dict(ok=ok, error=errs[0][1][:200] if errs else None)
        if errs:
            ln, txt = errs[0]
            rec['break_line'] = max(-1, ln - body_start)              # -1: reported on the statement (proof ended with goals)
            rec['message'] = txt[:4000]
            rec['residual'] = [dict(hyps=h, target=t) for h, t in goal_blocks(txt)][:4]
        out[key] = rec
    return out
