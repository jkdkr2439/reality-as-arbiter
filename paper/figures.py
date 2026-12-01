"""Figures for Reality_as_Arbiter (python paper/figures.py -> paper/fig/*.png and *.svg)."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

ROOT = Path(__file__).resolve().parent; OUT = ROOT / 'fig'; OUT.mkdir(exist_ok=True)
RUNS = ROOT.parent / 'smodel' / 'runs'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9, 'svg.fonttype': 'path'})

INK = '#1f2933'; MUTE = '#52606d'; LINE = '#9aa5b1'
C = dict(I=('#e3edf7', '#2f5d8a'), P=('#e6f2e6', '#3b7a3b'), O=('#fbeee2', '#a8612a'), D=('#efe9f6', '#6b4c9a'),
         R=('#f8e4e4', '#9b2c2c'), N=('#f5f5f2', '#52606d'), Y=('#fdf6dc', '#9a7b12'), W=('#ffffff', '#52606d'))
BLUE, GREEN, ORANGE, PURPLE, RED, GOLD = '#2f5d8a', '#3b7a3b', '#a8612a', '#6b4c9a', '#9b2c2c', '#9a7b12'


def canvas(w=12, h=7, X=120, Y=70):
    fig, ax = plt.subplots(figsize=(w, h)); ax.set_xlim(0, X); ax.set_ylim(0, Y); ax.axis('off')
    fig.subplots_adjust(0, 0, 1, 1); return fig, ax


def box(ax, x, y, w, h, title=None, lines=(), kind='N', ts=10.5, fs=8.6, lw=1.3, dy=2.5, title_pad=2.6, bold=True, align='left'):
    fc, ec = C[kind]
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0,rounding_size=1.0', fc=fc, ec=ec, lw=lw, zorder=2))
    tx = x + 1.4 if align == 'left' else x + w / 2; ha = 'left' if align == 'left' else 'center'
    ty = y + h - title_pad
    if title:
        ax.text(tx, ty, title, fontsize=ts, fontweight='bold' if bold else 'normal', color=INK, va='center', ha=ha, zorder=3)
        ty -= dy + 0.6
    for ln in lines:
        ax.text(tx, ty, ln, fontsize=fs, color=MUTE, va='center', ha=ha, zorder=3); ty -= dy
    return (x, y, w, h)


def arrow(ax, p, q, color=INK, label=None, lpos=None, rad=0.0, lw=1.4, ls='-', fs=8, ha='center', style='-|>'):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=style, mutation_scale=11, color=color, lw=lw, ls=ls,
                                 connectionstyle=f'arc3,rad={rad}', zorder=4, shrinkA=1, shrinkB=1))
    if label:
        lx, ly = lpos if lpos else ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2 + 1.2)
        ax.text(lx, ly, label, fontsize=fs, color=color, ha=ha, va='center', zorder=5,
                bbox=dict(fc='white', ec='none', pad=0.6, alpha=.9))


def save(fig, name):
    fig.savefig(OUT / f'{name}.png', dpi=220, facecolor='white'); fig.savefig(OUT / f'{name}.svg', facecolor='white')
    plt.close(fig); print('wrote', name)


# ------------------------------------------------------------ Figure 1: architecture
def fig_architecture():
    fig, ax = canvas(13, 8.2, 130, 82)
    box(ax, 1, 58, 17, 12, 'Task / premise', ['formal rules', 'or counts only'], 'N')
    box(ax, 1, 10, 17, 14, 'Outside', ['every statement', 'carries its evidence:', 'VERIFIED / LIKELY /', 'UNKNOWN'], 'N')
    # agent node
    ax.add_patch(FancyBboxPatch((22, 3), 70, 76, boxstyle='round,pad=0,rounding_size=1.4', fc='white', ec=INK, lw=2, zorder=1))
    ax.text(24, 76.5, 'Agent node (IPOD)', fontsize=12.5, fontweight='bold', color=INK, va='center')
    box(ax, 25, 63, 64, 10, 'I · Reader (nested node)', ['reads the substrate at a price per read; learns its own error rate ε from receipts;',
                                                         'classifies each block by its layer counts (class, degree, frame)'], 'I')
    ax.add_patch(FancyBboxPatch((25, 34), 64, 27, boxstyle='round,pad=0,rounding_size=1.0', fc=C['P'][0], ec=C['P'][1], lw=1.3, zorder=2))
    ax.text(26.4, 58.6, 'P · Process', fontsize=10.5, fontweight='bold', color=INK, va='center')
    w = 15.2
    box(ax, 26.2, 36, w, 19.5, 'Belief', ['Bayes over', 'hypotheses;', 'learned prior,', 'K by EM'], 'W', ts=9.5, fs=8)
    box(ax, 26.2 + (w + .8), 36, w, 19.5, 'Decision', ['READ or TEST:', 'test when', 'P x unread', '> test cost'], 'W', ts=9.5, fs=8)
    box(ax, 26.2 + 2 * (w + .8), 36, w, 19.5, 'Simulator', ['clones the', 'pipeline; classes', 'structural edits;', 'invents operators'], 'W', ts=9.5, fs=8)
    box(ax, 26.2 + 3 * (w + .8), 36, w, 19.5, 'Proposer', ['0.97M-param', 'model; structure', 'matching first;', 'class fit'], 'Y', ts=9.5, fs=8)
    ax.add_patch(FancyBboxPatch((25, 20), 64, 12, boxstyle='round,pad=0,rounding_size=1.0', fc=C['O'][0], ec=C['O'][1], lw=1.3, zorder=2))
    ax.text(26.4, 29.6, 'O · Output', fontsize=10.5, fontweight='bold', color=INK, va='center')
    box(ax, 26.2, 21, 30, 6.6, 'Gate', ['commits only with a receipt'], 'W', ts=9.5, fs=8, title_pad=2.0, dy=2.3)
    box(ax, 57.8, 21, 30, 6.6, 'Display', ['VERIFIED · LIKELY (p) · UNKNOWN'], 'W', ts=9.5, fs=8, title_pad=2.0, dy=2.3)
    ax.add_patch(FancyBboxPatch((25, 5), 64, 13, boxstyle='round,pad=0,rounding_size=1.0', fc=C['D'][0], ec=C['D'][1], lw=1.3, zorder=2))
    ax.text(26.4, 15.6, 'D · Data', fontsize=10.5, fontweight='bold', color=INK, va='center')
    dw = 15.2
    for i, (t, l) in enumerate([('Library', ['verified block forms']), ('Structure store', ['H + V + one Lean', 'theorem each']),
                                ('Principles', ['scoped rules', 'with evidence']), ('Mismatch ledger', ['refuted predictions', 'with evidence'])]):
        box(ax, 26.2 + i * (dw + .8), 6, dw, 8.2, t, l, 'W', ts=9, fs=7.8, title_pad=2.0, dy=2.2)
    # reality
    ax.add_patch(FancyBboxPatch((99, 3), 30, 76, boxstyle='round,pad=0,rounding_size=1.4', fc='#fdf6f6', ec=RED, lw=2, zorder=1))
    ax.text(101, 76.5, 'Reality (arbiter)', fontsize=12.5, fontweight='bold', color=RED, va='center')
    box(ax, 101, 44, 26, 29, 'Layer 1 · Substrate', ['counts the real points', 'of a layered structure;', 'fit on n = 1..7,', 'check on n = 8..14;',
                                                       'refutes most candidates', '', 'survival = evidence'], 'R')
    box(ax, 101, 6, 26, 33, 'Layer 2 · Lean 4 kernel', ['the only acceptor', 'of proof;', '#print axioms:', 'no sorryAx;', 'negative control',
                                                          '(statement + 1)', 'must be rejected', '', 'acceptance = proof'], 'R')
    arrow(ax, (114, 44), (114, 39.2), RED, 'passed', (118.5, 41.6))
    # arrows
    arrow(ax, (18, 64), (25, 66), INK)
    arrow(ax, (25, 21.5), (18, 18), INK)
    arrow(ax, (89, 70), (101, 70), BLUE, 'paid read', (95, 72))
    arrow(ax, (101, 66), (89, 66), BLUE, 'measured value', (95, 64))
    arrow(ax, (89, 48), (101, 52), GOLD, 'candidates', (95, 52.6))
    arrow(ax, (101, 24), (89, 24.5), RED, 'receipt', (95, 26.2))
    arrow(ax, (101, 12), (89, 12), RED, 'new theorem', (95, 13.8))
    arrow(ax, (101, 46), (89, 8), RED, 'refuted', (95.5, 36), ls='--', lw=1.1)
    # learning loops
    arrow(ax, (57.5, 18), (57.5, 20.6), RED)
    ax.plot([23.5, 23.5], [10, 58], color=PURPLE, lw=1.3, zorder=1)
    arrow(ax, (25.8, 10), (23.5, 10), PURPLE, style='-'); arrow(ax, (23.5, 37.5), (26.0, 37.5), PURPLE)
    ax.text(22.4, 48, 'learns from verified only', rotation=90, fontsize=7.4, color=PURPLE, va='center', ha='center')
    save(fig, 'fig1_architecture')


# ------------------------------------------------------------ Figure 2: mathematics pipeline
def fig_pipeline():
    fig, ax = canvas(13, 6.4, 130, 64)
    stages = [('Layer counts', ['a(k), k = 1..14', 'from the substrate'], 'I', 'II'),
              ('Class reader', ['degree, base,', 'frame by recurrence'], 'I', 'VI, XIV'),
              ('Library', ['verified block', 'forms'], 'D', 'V'),
              ('Structure match', ['Name · Meaning ·', 'edge · composition'], 'D', 'X–XIV'),
              ('Proposer', ['0.97M model,', '≤ K samples'], 'Y', 'III, V'),
              ('Class fit', ['the class implies', "the sum's family"], 'P', 'VII'),
              ('Enumeration', ['bounded grammar', '+ invented ops'], 'P', 'II')]
    x0, w, gap, y = 2, 15.6, 2.4, 38
    for i, (t, l, k, part) in enumerate(stages):
        x = x0 + i * (w + gap); box(ax, x, y, w, 13, t, l, k, ts=9.6, fs=8, align='center')
        ax.text(x + w / 2, y + 14.6, f'Part {part}', fontsize=7.6, color=MUTE, ha='center', style='italic')
        if i: arrow(ax, (x - gap, y + 6.5), (x, y + 6.5), INK)
    ax.text(2, 57.5, 'Propose (in order; the first candidate that survives moves on)', fontsize=10.5, fontweight='bold', color=INK)
    ax.text(2, 31.5, 'Accept (reality only)', fontsize=10.5, fontweight='bold', color=RED)
    acc = [('Held-out counts', ['the candidate must', 'predict n = 8..14'], 'R'),
           ('Lean 4 kernel', ['proof by induction;', 'no sorryAx'], 'R'),
           ('Negative control', ['statement + 1', 'must be rejected'], 'R'),
           ('Audit', ['true on n = 0..30', '(selftests)'], 'R')]
    for i, (t, l, k) in enumerate(acc):
        x = 20 + i * 20.5; box(ax, x, 16, 17.5, 12, t, l, k, ts=9.6, fs=8, align='center')
        if i: arrow(ax, (x - 3, 22), (x, 22), RED)
    arrow(ax, (127 - w / 2 - 1, 38), (28, 28.3), RED, 'candidate (c, e)', (75, 33.2), rad=0.0)
    box(ax, 104, 16, 24, 12, 'Status', ['VERIFIED · LIKELY ·', 'UNKNOWN (with reason)'], 'O', ts=9.6, fs=8, align='center')
    arrow(ax, (99.5, 22), (104, 22), RED)
    box(ax, 20, 1.5, 58, 10, 'Mismatch ledger → environment → receipts', ['every refuted prediction is kept with its evidence; environments are generated',
                                                                          'around it; kernel-closed receipts are compressed backward into structures'], 'D', ts=9.4, fs=8)
    arrow(ax, (28, 16), (28, 11.6), PURPLE, 'refuted', (32, 13.8))
    arrow(ax, (59.5, 11.6), (59.5, 38), PURPLE, 'new structure', (59.5, 31.5))
    save(fig, 'fig2_pipeline')


# ------------------------------------------------------------ Figure 3: structure as IPOD
def fig_structure():
    fig, ax = canvas(13, 6.8, 130, 68)
    ax.text(2, 65, 'A structure is an IPOD node: constants H, variable slots V, one parametric form, one theorem', fontsize=10.5, fontweight='bold', color=INK)
    box(ax, 2, 31, 30, 29, 'D · receipts', ['(k+0)(k+1)(k+3)   closed by fit + Lean', '(k+0)(k+2)(k+5)   closed by fit + Lean',
                                            '(k+0)(k+4)(k+4)   closed by fit + Lean', '  …  37 receipts', '',
                                            'each: an instance closed form', 'proved once, for one rule'], 'D', fs=8)
    box(ax, 46, 42, 36, 18, 'I · template (Name)', ['(k + #)(k + #)(k + #)', 'H: slots constant over all receipts (a = 0)', 'V: slots that vary (b, c)',
                                                    'Meaning: layer coefficients as slots'], 'I', fs=8)
    box(ax, 46, 18, 36, 20, 'P · parametric form', ['L·S(n) = Σ_j P_j(V) · n^j  (or n^j b^n)', 'smallest total degree in V that', 'reproduces every receipt exactly',
                                                    'float proposal, exact acceptance'], 'P', fs=8)
    box(ax, 96, 31, 32, 29, 'O · one Lean theorem', ['theorem T (v₁ … : Int) (n : Nat) :', '  L · S v n = P(v, n)', '', 'for all slot values and all n;',
                                                       'negative control (+1) rejected;', 'stored only if lossless on', 'every receipt for n = 0..30'], 'R', fs=8)
    arrow(ax, (32, 46), (46, 50), PURPLE, 'backward: compress', (38.5, 51.5))
    arrow(ax, (64, 42), (64, 38.2), INK)
    arrow(ax, (82, 30), (96, 40), RED, 'prove once', (88.5, 31.8))
    # forward
    box(ax, 2, 3, 30, 22, 'New block (counts only)', ['a(k) = 6, 24, 60, 120, …', 'layer read as a polynomial', 'class POLY 3'], 'N', fs=8)
    box(ax, 46, 3, 36, 11, 'Matching (by meaning)', ['factor the layer over Z → slots b, c; check H', 'no match: ledger → fit + Lean → new receipt (D)'], 'Y', fs=8)
    box(ax, 96, 3, 32, 22, 'Forward: fill', ['closed form = P(V = slots)', 'checked on held-out counts;', 'covered by the theorem'], 'O', fs=8)
    arrow(ax, (32, 9), (46, 9), GOLD, 'match', (39, 10.8))
    arrow(ax, (82, 9), (96, 12), GOLD, 'slots', (88.5, 12.5))
    arrow(ax, (64, 14), (64, 18), GOLD)
    save(fig, 'fig4_structure_ipod')


# ------------------------------------------------------------ Figure 4: Name / Meaning / Frame and incubation
def fig_nmf():
    fig = plt.figure(figsize=(13, 5.6))
    ax = fig.add_axes([0, 0, .56, 1]); ax.set_xlim(0, 70); ax.set_ylim(0, 56); ax.axis('off')
    ax.text(1.5, 53, '(a) one receipt attaches to two nodes', fontsize=10.5, fontweight='bold', color=INK)
    forms = ['a·6^(k−1) + (k+u)(k+v)', 'a·6^(k−1) + (c·k² + e)', 'a·6^(k−1) + (c·k² + d·k + e)']
    for i, f in enumerate(forms):
        y = 38 - i * 14
        box(ax, 1.5, y, 26, 10, f'Name node {i + 1}', [f, 'needs its own 9–10 receipts'], 'I', ts=9.2, fs=7.8, title_pad=2.2, dy=2.4)
        arrow(ax, (27.5, y + 5), (41, 26), PURPLE)
    box(ax, 41, 17, 27.5, 18, 'Meaning node', ['#+#·k+#·k²+#·6^(k−1)', 'frame: base 6', 'fed by all three forms', 'forms after 10 receipts'], 'D', ts=9.6, fs=8)
    ax.text(54.7, 12.5, 'Frame = the class label (base b)', fontsize=8, color=MUTE, ha='center', style='italic')
    ax.text(54.7, 9.5, 'Name = written template', fontsize=8, color=MUTE, ha='center', style='italic')
    ax.text(54.7, 6.5, 'Meaning = layer coefficients in the frame', fontsize=8, color=MUTE, ha='center', style='italic')
    ax2 = fig.add_axes([.62, .14, .35, .72])
    r = json.loads((RUNS / 'g65_incubation.json').read_text())
    for key, lab, col in (('name_and_meaning', 'Name + Meaning nodes', PURPLE), ('name_only', 'Name nodes only', BLUE)):
        log = sorted(r[key]['log'], key=lambda x: x['i']); cum, ys = 0, []
        for x in log: cum += x['via'] != 'matching'; ys.append(cum)
        ax2.step(range(1, len(ys) + 1), ys, where='post', color=col, lw=2, label=f'{lab}: {ys[-1]} mismatches')
    ax2.set_xlabel('arrival (60 blocks of a new frame, three written forms)'); ax2.set_ylabel('cumulative mismatches')
    ax2.set_title('(b) mismatches before the stream is covered', fontsize=10.5, fontweight='bold', loc='left', color=INK)
    for s in ('top', 'right'): ax2.spines[s].set_visible(False)
    ax2.grid(alpha=.25); ax2.legend(frameon=False, loc='lower right')
    save(fig, 'fig5_nmf_incubation')


# ------------------------------------------------------------ Figure 5: frames, edges, composition
def fig_frames():
    fig, ax = canvas(13, 7.4, 130, 74)
    ax.text(2, 71, '(a) edge: frames of one shape share one structure with the base as a slot', fontsize=10.5, fontweight='bold', color=INK)
    for i, b in enumerate((2, 3, 4, 5)):
        box(ax, 2 + i * 15.5, 52, 13.5, 13, f'frame b = {b}', ['POLY 2 + b^k', '15–30 receipts'], 'I', ts=9, fs=7.8, align='center')
        arrow(ax, (8.75 + i * 15.5, 52), (31, 44.6), PURPLE, lw=1.1)
    box(ax, 12, 32, 40, 12.5, 'Edge structure (b is a slot)', ['(b − 1)·L·S(n) = P(c₀, c₁, c₂, a, b, n, bⁿ)', 'one Lean theorem over Int, all b'], 'D', ts=9.6, fs=8, align='center')
    box(ax, 12, 16, 40, 11, 'Unseen bases 7..16', ['40 / 40 solved, 0 false; 27 of them', 'were OTHER for the class reader'], 'O', ts=9.4, fs=8, align='center')
    arrow(ax, (32, 32), (32, 27.2), GOLD, 'fill b', (36, 29.6))
    box(ax, 2, 1.5, 60, 10, 'Identifiability check before Lean', ['the kernel refused a form exact on 60 receipts where c₁(c₂ − 1) = 0 on every row;',
                                                                     'rank 20 of 21 → ledger → 30 general receipts → stored'], 'R', ts=9.2, fs=7.8)
    # composition
    ax.text(68, 71, '(b) frame by recurrence, composition by linearity', fontsize=10.5, fontweight='bold', color=INK)
    box(ax, 68, 52, 60, 15, 'Layer counts a(1..40)', ['minimal linear recurrence (Berlekamp–Massey, order ≤ 16)',
                                                      'characteristic roots: 1 (×7), 3 (×2), 11 (×1)',
                                                      'no recurrence → "outside" (k^k, 2^(k²): 10 / 10, 0 false alarms)'], 'I', ts=9.6, fs=8, align='center')
    parts = [('POLY 6 part', 'meaning structure, degree 6'), ('k·3^(k−1) part', 'edge  b^k·POLY 1, b = 3'), ('11^(k−1) part', 'edge  GEOMETRIC, b = 11')]
    for i, (t, s) in enumerate(parts):
        x = 68 + i * 20.5; box(ax, x, 33, 18.5, 14, t, [s.split(',')[0], s.split(',')[1].strip() if ',' in s else ''], 'D', ts=9, fs=7.6, align='center')
        arrow(ax, (98, 52), (x + 9.25, 47.2), INK, lw=1.1)
        arrow(ax, (x + 9.25, 33), (98, 26.2), INK, lw=1.1)
    box(ax, 80, 14, 36, 12, 'Sum of the parts\' closed forms', ['the sum is linear in the layer'], 'P', ts=9.4, fs=8, align='center')
    box(ax, 72, 1.5, 52, 9, 'Lean instance + negative control', ['fresh 40 / 40 composed, 40 / 40 accepted, 0 false'], 'R', ts=9.2, fs=8, align='center')
    arrow(ax, (98, 14), (98, 10.6), RED)
    save(fig, 'fig6_frames_edges_composition')


# ------------------------------------------------------------ Figure 6: boundary diagnosis
def fig_boundary():
    fig, ax = canvas(13, 5.2, 130, 52)
    box(ax, 2, 20, 20, 13, 'Default route fails', ['no candidate survives', 'the substrate + kernel'], 'N', ts=9.6, fs=8, align='center')
    box(ax, 28, 16, 26, 21, 'Diagnosis (counts only)', ['r_k = a(k+1)/a(k), k = 7..13', 'log-log slope at k = 13..14', 'formal premise present?',
                                                        'rules fixed before any run'], 'I', ts=9.6, fs=8, align='center')
    arrow(ax, (22, 26.5), (28, 26.5), INK)
    rows = [('∂C computational', 'larger family budget', 'O'), ('∂L limit / regularity', 'estimate S(n)/a(n) → 1 (LIKELY)', 'O'),
            ('∂P proof-theoretic', 'alternative proof shape / model-truth', 'O'), ('∂R representational', 'classify log_b of the layer', 'O')]
    for i, (t, s, k) in enumerate(rows):
        y = 40 - i * 11
        box(ax, 62, y, 24, 8.5, t, [], 'R', ts=9.2, title_pad=4.25, align='center')
        box(ax, 92, y, 36, 8.5, None, [s], 'P', fs=8.4, align='center', title_pad=4.25)
        ax.texts[-1].set_position((110, y + 4.25))
        arrow(ax, (54, 26.5), (62, y + 4.25), INK, lw=1.1)
        arrow(ax, (86, y + 4.25), (92, y + 4.25), INK, lw=1.1)
    ax.text(2, 48.5, 'One switch, chosen by the boundary type (Part VIII)', fontsize=10.5, fontweight='bold', color=INK)
    for i, t in enumerate(['Validity test: the map is kept only if it predicts which', 'switch helps: 94 % of 36 stuck premises (majority label',
                           '44 %). Later parts moved the degree 6–8 and base 10–16', 'premises into the default route.']):
        ax.text(2, 12 - i * 3, t, fontsize=8.4, color=MUTE)
    save(fig, 'fig3_boundary')


# ------------------------------------------------------------ Figure 7: results across parts
def fig_results(final_store=87, final_hard=40):
    fig, axs = plt.subplots(1, 3, figsize=(13, 4.2)); fig.subplots_adjust(left=.06, right=.95, bottom=.2, top=.84, wspace=.42)
    a = axs[0]
    lab = ['proposer\n(III)', 'enumer-\nation (II)', 'decompo-\nsition (V)', 'classifier\n(VI)', 'structures\n(X)']
    val = [60, 127, 196, 211, 211]; cols = [GOLD, LINE, GREEN, BLUE, PURPLE]
    a.bar(range(5), val, color=cols, width=.66)
    for i, v in enumerate(val): a.text(i, v + 4, str(v), ha='center', fontsize=8.5, color=INK)
    a.set_xticks(range(5)); a.set_xticklabels(lab, fontsize=7.6); a.set_ylim(0, 235); a.axhline(211, color=MUTE, lw=.8, ls=':')
    a.set_title('(a) held-out premises VERIFIED (of 211)', fontsize=10, fontweight='bold', loc='left', color=INK)
    b = axs[1]
    lab2 = ['proposer', 'evolution', 'enumeration']; v2 = [161, 23000, 417000]
    b.bar(range(3), v2, color=[GOLD, ORANGE, LINE], width=.6); b.set_yscale('log')
    for i, v in enumerate(v2): b.text(i, v * 1.35, f'{v:,}', ha='center', fontsize=8.5, color=INK)
    b.set_xticks(range(3)); b.set_xticklabels(lab2, fontsize=8); b.set_ylim(50, 3e6)
    b.set_title('(b) evaluations per verified theorem', fontsize=10, fontweight='bold', loc='left', color=INK)
    c = axs[2]
    parts = ['X', 'XI', 'XII', 'XIII', 'XIV']; store = [7, 21, 43, 73, final_store]; hard = [None, 20, 30, 37, final_hard]
    c.plot(parts, store, marker='o', color=PURPLE, lw=2, label='structures in the store')
    for x, y in zip(parts, store): c.text(x, y + 4, str(y), ha='center', fontsize=8, color=PURPLE)
    c2 = c.twinx(); hx = [p for p, h in zip(parts, hard) if h is not None]; hy = [h for h in hard if h is not None]
    c2.plot(hx, hy, marker='s', color=BLUE, lw=2, ls='--', label='hard-set blocks by structure (of 40)'); c2.set_ylim(0, 44); c2.set_ylabel('hard-set blocks by structure', color=BLUE, fontsize=8)
    c.set_ylim(0, max(store) * 1.25); c.set_xlabel('part'); c.set_title('(c) store growth and coverage', fontsize=10, fontweight='bold', loc='left', color=INK)
    h1, l1 = c.get_legend_handles_labels(); h2, l2 = c2.get_legend_handles_labels(); c.legend(h1 + h2, l1 + l2, frameon=False, fontsize=7.6, loc='upper left')
    for x in (a, b, c):
        for s in ('top', 'right'): x.spines[s].set_visible(False)
    c2.spines['top'].set_visible(False)
    save(fig, 'fig7_results')


if __name__ == '__main__':
    import sys
    fig_architecture(); fig_pipeline(); fig_structure(); fig_nmf(); fig_frames(); fig_boundary()
    fig_results(*(int(x) for x in sys.argv[1:3])) if len(sys.argv) > 2 else fig_results()
