# Substrate Math Lab — round 1 (2026-11-29)

Goal: test which simple architecture produces math that stays correct when checked against a spatial substrate,
especially OUTSIDE the sizes seen in training (where pure pattern-learning usually breaks).

## Anchor (fixed before any model)
- Substrate: 16x16 canvas, points laid as r full rows of c points plus q points in the next row (q < c), at a random offset.
- Symbol table: `1 + * ( )`. No digits, no human numerals. `*` is given only as a SPATIAL operation for the decoder:
  `(A)*(B)` = lay A rows of B points. `+Q` = Q more points in the next row.
- Decoder = the only judge: evaluate the expression to a count AND rebuild the layout; compare with the substrate.
- Teacher (for supervised arms): minimal-token expression `(E(r))*(E(c))+E(q)`, E(n) = shortest {1,+,*} form
  (integer complexity, Mahler-Popken 1953 / Guy 1986 — known math, used only to make labels).

## Splits
- IN: r, c <= 8.  OUT: max(r, c) in 9..12 (never seen in training).

## Decision tree (written before running)
T1 decoder round-trip on every teacher expression must be 100%. -> if not, fix anchor before anything else.
T2 four arms, same data:
  A1 MLP grid -> count (no symbols).
  A2 tiny transformer grid -> expression tokens (greedy).
  A3 A2 + anchor in the loop (sample k=32, keep the first that the decoder verifies).
  A4 structure reader: one shared row network sums cells per row, aggregator counts full rows / remainder;
     symbols assembled by E() and checked by the decoder.
  Outcomes:
   - A2 good IN, collapses OUT; A3 recovers part -> anchor helps only when the model can propose the right form.
   - A4 holds OUT -> reading spatial structure + symbolic composition is the direction for a "math model".
   - all collapse OUT -> need curriculum / size-free inputs (next round).
   - A1 vs A2/A4: does producing symbols help over producing a number?
T3 compression: tokens of unit-only form (1+1+...) vs minimal {1,+,*} vs layout form, per n. Where does * start to pay?
END: report as the tree with outcomes; next round chosen from what died/lived.

# Round 2 — sandbox (idea world) + substrate (reality), no teacher, no human math

Two layers.
- Substrate: same grids. Its only job: take an encoding, build the layout it claims, compare with the real grid,
  and return WHERE it broke (row index, expected vs built length, row-count mismatch). Each substrate test costs budget.
- Sandbox: the organism perceives the grid (it can read row lengths as 1+1+...), writes encodings, and may
  (a) name a sub-expression (macro, exact by definition),
  (b) abstract a repeated pattern into a function by anti-unification (F(X) = X+X+X),
  (c) generalise over the NUMBER of repetitions (REP(k, X)), proposing several readings of k
      (k copies, k-1, k+1): these are hypotheses about meaning, not given semantics.
  The sandbox can simulate its encodings with its own hypotheses for free; only the substrate decides truth.
- Start language: `1 + ( )` only. No `*`, no numerals. A row is a group `( ... )`; top level lists rows.
- Cost (MDL): library tokens (each definition paid once) + encoding tokens over the task family.
  A definition is kept only if it lowers the total (break-even r <= n*d).

Arms: B0 no sandbox (unit rows only); B1 macros only; B2 macros + functions; B3 B2 + REP hypotheses.
Measure: total description length on the training family (r,c <= 8); then OUT tasks (r or c 9..12) encoded with the
frozen library: substrate pass rate, tokens vs unit baseline; substrate tests spent; failure log (which REP readings died).

Decision tree:
- B1 compresses by naming row-constants (numeral-like names) but cost grows with every new size -> lookup, no rule.
- B2 finds F_k (times-k) functions; OUT needs new k -> partial generalisation.
- B3: if a REP reading survives the substrate and OUT tasks encode with no new definitions -> a general
  "repeat k times" (multiplication-as-layout) emerged from compression + reality test. If all REP readings die or
  never pay off -> generalisation needs another operator; record which.

## Round 2 correction (before any R2 code ran)
Readings of REP's count (k, k-1, k+1) are notational conventions: whichever is chosen, the organism writes a matching k,
so the substrate can never falsify a definition. Definitions cannot be wrong; only PREDICTIONS can. Split:
- R2a (compression -> abstraction): arms B0..B3 as above, REP = one generic length-generalisation operator (authored,
  declared), kept only if it lowers total description length. Every chosen encoding is printed and re-checked by an
  independent decoder on the real grid.
- R2b (idea world -> reality): with its library, the sandbox "bends" expressions (swap, regroup, distribute, square a sum,
  drop a term...) to propose equalities it has never tested. The substrate builds both sides as point layouts and
  counts. Surviving laws need N random instances; falsified ones keep their counterexample. Budget of substrate tests is
  limited. Measure: which laws survive, how many tests to kill a false one, whether small instances alone mislead.

# Results (2026-11-29)
- T1: decoder round-trip 936/936 after fixing the layout read of left-associated sums.
- Round 1: A1 MLP count exact 99.8% IN, 85.5% OUT. A2/A3 trained (loss 0.085 after 40 epochs, 985 s CPU) but the run was
  KILLED by the host for low memory during k=32 sampling, before scoring; A4 not reached. Not restarted (needs user OK;
  next time: smaller batches for sampling, or run arms separately).
- R2a (results/r2a.json): B0 unit only. B1 named numerals 2..7 + block table (lookup), OUT 0.163 of unit cost.
  B2 numerals 2..8 + stack tables S2..S8 (a times-table), OUT 0.063 of unit, and factorised unseen sizes (12 = S2[S6[..]]).
  B3 = B2: REP never adopted at sizes <= 8. All encodings re-checked on the substrate: 100% IN and OUT.
- R2a sweep (results/r2a_sweep.json): REP added but unused at M=8,16; used in 62/400 tasks at M=24 and 68/400 at M=32,
  where OUT cost falls from 2472 (tables) to 2090. A general rule pays only once the world is wide enough; numerals kept.
- R2b (results/r2b.json): 600 bent conjectures, 189 true. Sound moves (swap, regroup, distribute, times-one) 100% true,
  unsound 0% (distribute-half 1/13 by coincidence). Testing only with all variables = 2 accepts 19.2% of false laws
  (2+2 = 2x2); small/wide/adaptive random tests accept 0%, ~1 test to kill. ~30% of true laws hold for COUNT but not SHAPE
  (a*b vs b*a): number is a lossy view of geometry.

# Round 3 — look, imagine, test (written before running)
The organism no longer sees the whole substrate. Reading one row length costs 1; a substrate test costs 3 and, if it
fails, reports the first broken row and its real length. In the sandbox it imagines the full layout: the hypothesis
with the cheapest encoding under ITS library (Occam: what its math makes short is what it expects), among layouts
consistent with what it has read (block+remainder, or any single deviating row). It tests only when the best hypothesis
beats the runner-up by >= 3 tokens; otherwise it reads another row (last row first, then top to bottom).
Libraries: L0 unit only; Ltab = tables learned on sizes <= 8 (R2a B2); Lrep = tables+REP learned on sizes <= 32.
Substrates: 80% regular (r x c + q), 20% irregular (random row lengths), sizes IN (<= 8) and OUT (9..16), width 16.
Decision tree:
- If Ltab/Lrep need far fewer reads+tests than L0 on regular substrates, IN and OUT -> the learned math works as a
  predictor of unseen reality (understanding = cheaper contact with reality).
- If they pay more on irregular substrates (wrong confident guesses) -> quantify the price of a strong prior.
- If L0's Occam prior guesses tiny rows (wrong) -> without structure, 'simplest' is the wrong simplest.
- Lrep vs Ltab on OUT: does the general rule predict sizes the table never saw better?
R3 outcome: regular substrates: libraries save reads (OUT 11.8 Ltab vs 14.5 L0); irregular: every library guesses
confidently and pays ~2.2x read-everything. TREE UPDATE R3b (before running): the confidence margin must be learned from
breaks. Keep one margin per organism across a mixed stream of 600 tasks: +2 after a failed test, -1 (floor 1) after a pass.
Compare fixed vs adaptive margin, per library. If adaptive keeps the regular saving and cuts the irregular loss ->
trust in one's own math must be calibrated by reality, not only the math itself.
R3b outcome: a single global margin (+2 per break, -1 per pass) ran away to ~100: the organism stopped trusting its math
everywhere and lost the regular saving (11.69 = read-everything) while irregular stayed above read-everything (18.1 vs 13.8).
TREE UPDATE R3c (before running): trust must be evidence-specific. Posterior over two classes: regular (block+remainder,
weighted 2^-cost under the library) with prior rho learned from past episodes, irregular (each unread row uniform 1..16).
Reads that repeat a row length are evidence for regular (irregular gives 1/16 per match). Test when P(best) >= 0.75.
Compare L0 / Ltab / Lrep. Expect: regular saving kept, irregular near read-everything.
R3c outcome (results/r3c.json), 600-task mixed stream, cost = reads + 3 x tests, read-everything 11.69 / 13.80 / 12.21:
  L0 (no math): never confident enough -> reads everything (11.69 / 13.80).
  Ltab, rho learned: regular 7.11, irregular 13.96, overall 8.80.
  Lrep, rho learned: regular 6.78 (-42%), irregular 13.97 (+1%), overall 8.55 (-30%).
=> learned math pays as a predictor of unseen reality only together with evidence-specific, reality-calibrated trust;
   a global trust level either over-guesses (R3) or collapses to reading everything (R3b). The general rule (REP)
   predicts better than the times-table.
Round 1 completed (rerun, memory-lean): A2 transformer greedy: IN count 42.9%, layout 10.9%; OUT count 20.1%, layout 0%.
A3 (same model, 32 samples, substrate keeps the first that verifies): IN 93.1% verified, OUT 0.2%.
A4 shared row reader + symbols: 100% IN and OUT. A1 MLP count: 99.8% IN, 85.5% OUT.
=> the substrate in the loop rescues a probabilistic model only where it can already propose the right form (IN);
   it cannot create what the model never proposes (OUT). Spatial reading + symbolic composition extrapolates.

# Principle DNA pilot (2026-11-29, written before running)
Turn Pete principles into data with three layers: gene record (principle-dna/genes.json), verifier (scans a trace for
violations), contrast generator (same world, compliant arm vs violating arm). Source of principles:
pete_test/research/identities/pete-cognition-library/CORE_PRINCIPLES.md (read in full).
Worlds: R3 look-imagine-test (CP22, CP12, CP11, CP04, CP13), R2b conjectures (CP14), R2a library (CP18).
Decision tree per principle:
- compliant arm better on the declared metric, verifier counts violations only in the violating arm -> principle
  "makes a measured difference" in this world (keep as gene with evidence).
- no difference -> inert in this world (OPEN: needs a richer world), not deleted.
- violating arm better -> find the boundary condition; narrow the principle's scope.
Principle DNA pilot outcome (principle-dna/results.json, interaction.json). Same 600-task mixed stream, Lrep library.
| gene | compliant | violating | verifier hits (violating arm) | verdict |
| CP22 commit needs receipt | cost 8.55, 0 wrong | cost 6.49, 13 wrong / 600 | 386 commits without receipt | difference: buys correctness at +32% cost |
| CP12 no self-confirmation | 8.55 | 8.69 (+1.6%), 0 wrong | 2277 hypothesis writes | weak here: substrate tests catch it; adds nothing when CP22 is also violated |
| CP11 keep H, reopen X | 8.55 | 8.61 (+0.7%) | 13 forgets | near-inert: local breaks are rare in this world |
| CP13 truth vs value | rho 0.748 = true rate | rho 0.611, cost +1.3% | (belief bias) | belief distorted; small cost effect |
| CP04 conditional trust | 8.55 | 13.27 (+55%) | global margin -> 100 | strong difference |
| CP14 imagination != knowledge | 0/411 false accepted | untested 411/411; all-twos 79/411 | - | strong difference |
| CP18 keep symbol only if it pays | total IN 1596, OUT 5786 | total IN 1738, OUT 5498 (-5%) | - | REVERSED on OUT: gating on seen tasks under-values future reuse -> narrow scope: judge reuse on the expected task family, not only the seen one |

# Principle DNA round 2 (written before running)
(a) Harsh world: test costs 6 (was 3), a wrong commit costs 30, commit is allowed without a test. Substrates: 50% regular,
50% near-regular (one deviating row at a random place -> local breaks are frequent). Rational shortcut for every arm:
when the agent's record covers every row, it commits without testing (the record is supposed to be observation).
Arms: compliant; CP12 violated (imagined rows written as observed -> the shortcut fires on a false record);
CP11 violated (forget after a local break); CP22 violated (commit when confident, never test).
Tree: if CP12 / CP11 now cost clearly more -> they were inert only because the old world was mild (scope = world type).
(b) Tier 3, principles as consequence data: actions READ / TEST / COMMIT. Collect episodes from compliant and violating
behaviours plus 20% random actions; label every (state, action) by return-to-go (-remaining cost - 30 x wrong).
Train a small MLP Q-model; act greedily; run the SAME verifiers on its traces. The model never sees principle text or
compliance labels. Tree: if it learns to test before committing (CP22) and its cost approaches the compliant agent ->
principles became behaviour through consequence data. If it commits without receipt where that is cheaper -> the data
says the principle is not optimal there; record the boundary (e.g. very high posterior).
Round 2 outcome (principle-dna/harsh_results.json, cp12_deviations.json). Harsh world: test 6, wrong commit 30.
(a) compliant 9.44 / 0 wrong. CP11 violated 9.98 (+5.7%, was +0.7% in the mild world: scope = worlds with frequent
    local breaks). CP22 violated 11.51 (+22%), 104 wrong / 400. CP12 violated 8.18 (CHEAPER, 0 wrong) — checked:
    with ONE deviating row the imagined record is right after one correction, so self-confirmation is a winning gamble;
    with 2 deviations: 12.94 vs 9.49 (+36%), 58 wrong; 3 deviations: 12.32 vs 9.35 (+32%), 49 wrong.
    Verifier refined: 'commit without receipt' was too strict (it flagged commits on fully observed records);
    'commit on a record containing unobserved rows' flags exactly the risky commits (0 in compliant arms).
(b) Consequence-trained MLP (6719 state-action-return rows from 4 behaviours + 20% random; no principle text, no
    compliance labels): cost 10.76, 12 wrong; tests before committing at every probed posterior 0.5..0.999 (CP22-like
    behaviour learned from consequences) but not as good as the compliant rule agent (9.44, 0 wrong).

# Principle DNA round 3 — context-dependent expression (written before running)
Worlds differ by how many rows deviate from the regular pattern in irregular tasks: nd = 1, 2, 3 (50% of tasks).
Actions: READ, TEST, TEST_SC (write the imagined rows into the record = CP12 violated, then test), COMMIT.
Policies: rule-compliant (never TEST_SC); rule-self-confirm (always TEST_SC); oracle switch (TEST_SC iff nd = 1);
learned Q-models trained on consequence data from all three worlds with the world cue: (i) none, (ii) true nd,
(iii) inferred: running mean of deviations the agent itself counted in previous episodes of that world.
Tree: if (ii)/(iii) use TEST_SC in nd=1 and avoid it in nd>=2, with cost near the oracle in each world ->
the gene is expressed by context learned from consequences. If (i) settles on one fixed behaviour -> without a cue the
model must average worlds (show the loss). If (iii) ~ (ii) -> the context can be learned from the agent's own experience.
Round 3 outcome (principle-dna/ctx_results.json): oracle switch = rules per world (8.87 / 9.81 / 9.38).
Learned (Monte-Carlo labels from mixed behaviour): cue none -> never self-confirms, cost 11.28/10.43/10.35;
cue true -> self-confirms only in nd=1 (35 episodes vs oracle 171), none in nd=2,3 (direction right, weak);
cue inferred -> barely (5 / 0 / 2). All learned policies cost more than the rules: the learner is the bottleneck.
TREE UPDATE round 3b (before running): counterfactual labels. At each decision point copy the state, take each of the
4 actions, continue with the compliant rule, measure the real outcome; train a classifier for the best action given
features + cue. If the context switch now matches the oracle -> the earlier weakness was the learner, not the signal.
Round 3b outcome (ctx_cf_results.json): WORSE (cost ~19-21, 110-123 wrong). Bug in my labels: argmin over the realised
outcome of each task = hindsight. 'Commit untested' is labelled best whenever it happened to be right, so the classifier
learns to gamble. Fix (3c, before running): regress the counterfactual cost of all 4 actions (MSE) and act on the lowest
PREDICTED cost, so risk is averaged over states that look alike.
Round 3c outcome (ctx_cf_reg_results.json), cost per world nd=1/2/3, wrong answers:
  oracle rules: 8.87/9.81/9.38 (0 wrong).
  learned cue=true: 9.14/8.63/8.26, wrong 0/10/21; self-confirm ONLY in nd=1 (71 episodes) -> context switch learned;
    mean cost 8.68 < oracle 9.35 because it also learned to commit untested when the expected penalty (30) is smaller
    than a test (6) -> under a cost metric CP22 is not optimal; it buys truth. Metric choice decides whether a
    principle survives (CP13: truth vs value).
  learned cue=inferred: 10.24/9.42/8.69, wrong 5/10/25, self-confirm 29 in nd=1 -> partly learns context from own history.
  learned cue=none: 12.12/9.14/7.99, wrong 41/11/4 -> without a cue it averages worlds and pays in nd=1.
