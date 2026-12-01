# Reality as Arbiter: A Grounded Input–Process–Output–Data Architecture for Learning Agents and Mathematical Discovery

**Kevin T. N.** — Epistemologist

---

## Abstract

This paper describes an agent architecture in which every component is an input–process–output–data (IPOD) node
with its own feedback path, and in which truth is decided only by an external reality: a measurable substrate for
empirical claims and the Lean 4 proof kernel for mathematical claims. Learned components may propose; they never
accept. The architecture was built against a chain of 72 goals whose acceptance criteria were written down before
any test was run. When a test failed, the route changed and the goal did not. Each design choice is kept only with
the measurement that selected it.

The paper has seventeen parts.

1. **Introduction:** states the design principle.
2. **Architecture:** defines the node, the four roles (reader, process, output, data) and the two-layer reality.
3. **Method:** describes the worlds, costs, metrics and the goal protocol.
4. **Decision and display:** reports the measurements behind each component on synthetic layouts, a noisy sensor
   and a real photosynthesis dataset (0 wrong commitments, calibration gap 0.013 on held-out species, −17 % cost).
5. **Mathematics:** a population that proposes formulas, a substrate that filters them and Lean as the only
   acceptor. Shared discoveries prove 8 of 12 frozen problems against 5 for isolated populations. Operators
   invented by two generic meta-moves (inverse, iterate) unlock problems outside the original grammar.
6. **A trained proposer:** a 0.97M-parameter model inside the process node. It reaches 60 Lean-verified held-out
   theorems at about 161 evaluations each, against 9 at about 23,000 for evolution and 127 at about 417,000 for
   systematic enumeration. A self-training loop gave no measurable gain.
7. **A structural simulator:** a component that clones the pipeline and classifies the effect of structural edits
   per context instead of scoring them. It agrees with real runs on 96.7 % of cells while spending real tests on 10
   of 60, and it never selects the structure a scalar score selects (no commit gate: cheapest, 350 truth errors).
8. **Unblocking the proposer:** a bottleneck analysis by premise structure locates the loss at composite premises,
   whose blocks the reader summed away. Reading blocks separately, a library of verified block forms and retraining
   on what decomposition solved give 196 of 211 held-out theorems verified (from 127), and a whole-premise proposer
   at 81 and 78 (from 60 and 58). The result is packaged as a usable model.
9. **A reader that classifies:** each block is classified by its substrate signature before it is solved.
   Polynomial blocks that every proposer misses are read as their monomials; geometric blocks are routed to a grammar
   extended with the power operator invented in Part II. The packaged model then verifies 211 of 211 held-out
   premises, 40 of 40 premises of a family it was never trained on, and 40 of 40 premises with geometric blocks, with
   0 false statements.
10. **The class implies the answer's family:** the reader's class also states the family of the sum. Fitting that
    family exactly and leaving acceptance to the held-out counts and the kernel verifies 40 of 40 harder premises
    (degree 4–5, k^d · b^k, geometric and polynomial in one rule), returns UNKNOWN on all four controls without a
    closed form, and removes all 414 million enumeration lookups from the held-out run.
11. **Boundary diagnosis and tool-switch:** when the default route fails, the boundary type is read from cheap
    signals on the counts and one switch is applied. On 36 stuck premises the diagnosis names a switch that helps
    in 94 % of cases (majority label: 44 %). Diagnosed switching verifies 18 of 20 high-degree and large-base premises
    with 0 false, never verifies a super-exponential one, and spends 46 % of the switching time of trying every switch.
12. **An environment of mismatches:** every refuted prediction is kept with its evidence, and environments are
    generated around the mismatches. A degree rule chosen on such an environment diagnoses 100 % of a fresh stuck set
    (previous rule 97 %); the counts-only route with the class fit states 20 of 20 fresh sums true to the hidden rule.
    Retraining the proposer on 153 mismatches closed by the kernel raised its fresh solve rate by 3 points: 125 of the
    200 fresh blocks have sums longer than its output.
13. **Structures instead of instances:** receipts are compressed backward into templates with constant and variable
    slots and one parametric closed form, proved once in Lean for all slot values. Seven structures cover 99.5 % of
    2,619 receipts in 4 % of the bytes. Matching a new block by its layer counts and filling the slots solves 200 of
    200 fresh blocks with 0 false, where the trained proposer solved 42. A hidden family forms its structure after 11
    mismatches; the next 79 members are solved by matching alone.
14. **Where the constants end:** the boundary between constant and variable parts moves with the data. A slot held
    constant becomes a variable after 10 receipts disagree with it; structures grouped by meaning (the layer's
    coefficients as slots) cover every degree from 1 to 8 and verify a hidden family and degree 6–8 premises without
    a switch; a slot in an exponent splits the store by frame, one structure per base, and solves 40 of 40 fresh
    geometric blocks.
15. **Meaning across frames, and incubation:** the leading coefficient of the meaning structures becomes a variable
    after one disagreeing receipt per degree; meaning extends to layers with a polynomial and an exponential part
    (12 of 12 frames, 40 of 40 fresh blocks, half in written forms never seen); and with no template named, receipts
    attached to Name and Meaning nodes form a structure after 10 mismatches where Name nodes alone need 33.
16. **Edges between frames:** meaning reaches exponential parts with a polynomial factor (12 of 12 frames); frames of
    one shape are joined by making the base a slot, with the frame read from the counts, so bases never seen and
    beyond the class reader's range are solved (40 of 40 fresh, 10 of 10 stuck premises without a switch); the kernel
    rejected one such structure whose receipts did not vary their slots independently.
17. **Composition by linearity, and the edge of the language:** the frame is read as the roots of the layer's
    minimal linear recurrence; a layer whose parts are each stored but were never seen together is solved by adding
    the parts' structures (40 of 40 fresh blocks, each accepted by Lean as an instance); layers with no such
    recurrence are named outside the language (10 of 10 super-exponential premises, no in-language block named).

A short discussion states what the measurements say together.

---

## 1. Introduction

A learning system that judges its own output by its own probability has one source of error that no amount of
training removes: its confidence and its correctness come from the same place. When the context grows or the input
leaves the training range, the confidence does not fall with the correctness.

The design principle here is a separation of roles:

1. **Proposing** a candidate (an answer, a formula, a structural change) is the job of the system's internal process.
   It may be learned, heuristic or random.
2. **Accepting** a candidate as true is the job of something outside the system that does not share its errors: a
   measurement of the world, a test that reports the first broken place, or a formal proof kernel.
3. **Saying** something to the outside carries the evidence it rests on: *verified* (a receipt from reality),
   *likely* with a calibrated probability, or *unknown*.

The architecture applies this separation at every scale. A component is a node with input, process, output, retained
data and a feedback path from consequences. A component's internal parts are again such nodes. The reader that
observes the world is itself a node that learns its own error rate from receipts. The whole agent is a node whose
four parts are nodes.

The second commitment is about method. A design choice enters the architecture only when a measurement selects it
over a named alternative. The choices were developed against a fixed chain of goals with acceptance criteria locked
before testing; results could change the route to a goal, never the goal. Section 3 describes this protocol, and the
progress log of every route change is part of the record.

---

## 2. Architecture

![Grounded IPOD architecture](fig/fig1_architecture.png)

*Figure 1. The agent node (left) and the two-layer reality (right). Blue: paid reads and measured values. Gold:
candidates sent for checking. Red: receipts, accepted theorems and refutations returning from reality. Purple: learning
paths, which use verified material only.*

### 2.1 The node

A node holds five things:

- **input:** what it receives;
- **process:** how it transforms input;
- **output:** what it emits;
- **data:** what it retains between uses;
- **open unknowns:** quantities it has not yet measured.

It also has a feedback path: consequences of its output come back and update its data. One generic class implements
this, and every component below is an instance of it.

### 2.2 The four roles

| Role | Component | Input | Output | Data | Learns from |
|---|---|---|---|---|---|
| I | Reader | world, index of a row | an observation, paid per read | counts of checked and erroneous reads | receipts and located breaks |
| P | Belief | observations, reader error rate ε | best hypothesis and P(entirely right) | learned structure prior, distribution of deviation count K | verified outcomes only |
| P | Decision | hypothesis, P, unread count | READ or TEST | — | — |
| P | Simulator | belief, library | imagined worlds, invented operators | — | its prediction errors |
| P | Proposer | substrate readings | candidate expressions | trained weights | verified formulas and self-generated, substrate-checked examples |
| O | Gate | answer and its provenance | commit or refuse | — | — |
| O | Display | episode state | statement with evidence label | — | calibration audits |
| D | Memory | outcomes with a receipt | — | verified records only | — |
| D | Library | accepted theorems | operators usable by later problems | closed form and original form of each theorem | — |
| D | Principles | — | scoped design rules | rule, scope, evidence | measured contributions |

**Decision rule.** Test the best hypothesis if P(right) × (number of unread rows) exceeds the cost of a test;
otherwise read one more row. A test reports the first place where the hypothesis is wrong and its true value.

**Commit rule.** The gate commits an answer only with a receipt from a test, or with a fully read record that the
reader trusts. The reader trusts a record when the upper bound of its learned error rate times the record length is
below 0.02.

**Display rule.** A statement is VERIFIED only with a receipt or a trusted record. It is LIKELY with the belief's
probability, which is checked against outcomes in probability bands. It is UNKNOWN when there is no hypothesis.

### 2.3 Two-layer reality for mathematics

For mathematical claims, reality has two layers:

1. **The substrate.** The first layer counts actual points of a layered structure (for example the points of
   triangles stacked into a tetrahedron). It fits a candidate on n = 1..7, checks it on held-out n = 8..14, and
   refutes most candidates immediately.
2. **The Lean 4 kernel.** The second layer is the only acceptor of proof. Every accepted theorem is checked with
   `#print axioms` (no `sorryAx`). Every accepted statement has a negative control (the same statement + 1), which
   must be rejected.

Survival in the substrate is evidence; acceptance by the kernel is proof.

![Mathematics pipeline](fig/fig2_pipeline.png)

*Figure 2. The mathematics pipeline as it stands at the end of Part XIV. Components propose in a fixed order (top; the
part that introduced each is marked); only reality accepts (bottom). Refuted predictions go to the mismatch ledger,
and kernel-closed receipts are compressed into new structures.*

### 2.4 A pipeline view

For structural analysis (Part 7) the agent is also written as a graph of stages with declared reads and writes:

| Stage | Reads | Writes |
|---|---|---|
| train belief | training layouts | prior |
| calibrate | training tasks, prior | ε |
| deploy | prior, ε, test tasks | answers, receipts |
| reader feedback | receipts | ε |
| memory update | receipts | prior |
| gate | answers, ε | commitment |

Two stages are **sequential** if one writes what the other reads, or both write the same quantity. Otherwise they are
**parallel**: reader feedback and memory update, train belief and the receipt hooks, gate and memory update.

---

## 3. Method

### 3.1 Worlds

- **Rectangle layouts.** A task is a column of rows; a regular task is c points per row for r rows plus an optional
  remainder row. A near-regular task has nd rows replaced by random values (nd = 1, 2, 3; half the tasks are
  near-regular). Heights 3–16.
- **Staircases.** Rows a + d·i (d in −2..2), half the tasks with two deviating rows.
- **Noisy sensor.** Rectangle layouts where each read returns a wrong value with probability 0.05 (0.15 in one
  context of Part 7).
- **Real series.** Wageningen LI-6800 photosynthesis time series (Javadi Asayesh et al.; nine species, net
  assimilation logged about every 10 s under light steps). Four species for training; five species never used
  before for testing. A task is a window of 16 points on a 30-s grid. The claim is that every point lies within a
  tolerance τ. τ was locked before any outcome as 2 × the 90th percentile of differences between consecutive
  readings on training species (τ = 1.327 µmol m⁻² s⁻¹, from 94,049 pairs).
- **Mathematical premises.**
  - A frozen benchmark of 12 layer-counting problems (Part 5).
  - A procedural set of 1,451 premises: 1,200 training, 211 held-out with the same families but unseen parameters,
    and 40 from a family never seen in training (Part 6).
  - Both sets were hashed (SHA-256) before any run.

### 3.2 Costs and metrics

A read costs 1; a test costs 6.

| Metric | Meaning |
|---|---|
| Wrong commitments | answers committed as final that are wrong |
| False VERIFIED | statements labelled verified that are wrong |
| Calibration gap | the largest difference between stated and actual accuracy over probability bands with at least 20 statements |
| Mean cost | mean cost per task, compared with the simplest truthful policy (read everything; under noise, test and repair until a receipt) |
| Naive display | the number of false facts that a display stating the best guess as fact would make on the same episodes |

Mathematical results count theorems accepted by Lean with the checks of Section 2.3.

### 3.3 Goal protocol

1. Goals and their acceptance criteria were written into a log before the first test of each goal.
2. A failed test produced a recorded diagnosis and a route change: a different mechanism, data source or search
   procedure.
3. A test set inspected repeatedly during route changes was replaced by fresh seeds or a fresh dataset for the
   accepting run.
4. Two goals in this record did not pass and are reported as such (G28, G31).
5. A single command (`run_all.py`) re-runs 12 acceptance jobs in parallel. It deletes stale result files first,
   records the SHA-256 of every source file, and exits with failure on any miss. The last run passed all 12 in
   225 s.

### 3.4 Authorship of components

**Authored by the designer:**
- the hypothesis families of each world;
- the substrate and its tolerance rule;
- the grammar of the mathematical organisms ({n, 1, +, ×, SQUARE} at the start);
- the two meta-moves for operator invention (inverse, iterate);
- the Lean translation of invented operators;
- the generic induction template;
- the premise generators.

**Produced by the system:**
- selections among hypotheses;
- learned priors and error rates;
- formulas, invented operators and their admission;
- the lemma chains used in proofs;
- the trained proposer's weights.

---

## 4. Part I — Decision and display

Each row names a design choice, the alternative measured against it, and the result.

| Choice | Alternative | Measurement |
|---|---|---|
| Read spatial structure, then compose symbols | a transformer mapping images to symbols | 100 % vs 0 % on sizes outside the training range |
| Truth as a structural commit gate; value optimised inside it | truth as a learned constraint; cost-only training | cost-only training learns to commit untested; learned constraint 8.78 cost and 0 wrong but no guarantee; structural gate 8.68, 0 wrong by construction (oracle rules 9.35) |
| Display probability from a generative belief | patching the probability after the fact | patched calibration gaps 0.15 and 0.21; generative belief with a Bayes update 0.028 on fresh seeds; naive display 278 false facts on the same episodes |
| Context inferred from the agent's own verified history | the true world label given | 8.34 mean cost vs locked limit 9.11 (true label 8.68 + 5 %), 0 wrong |
| Imagination that follows world statistics | imagination weighted by elegance (Occam) | Occam imagination optimistic by 0.31–1.26 cost units on three of four actions; flat imagination trained agent 8.25 vs 8.34 with real copies of the world |
| Evidence-specific trust | one global trust margin | +55 % cost with the global margin |
| Commit-with-receipt principle | removing it | 73 / 54 / 32 / 4 wrong answers across four worlds |
| Operators invented by anti-unification + minimum description length | supplied operators only | SQUARE, block + remainder and a base-10 operator invented; cost on out-of-range sizes 2,110 → 1,595 (−24 %) |
| Reader as a nested node learning its error rate | always reading twice | always reading twice: +56 % cost in a clean world (14.94 vs 9.82 limit); learned reliability 8.77 clean, 0 wrong at 5 % noise where single reads give 172 wrong |
| External memory of verified facts | memory held in context by attention | in-context reader 0.998 → 0.988 → 0.930 → 0.560 at 1×, 2×, 4×, 10× history length; external memory 1.000 at every length |
| Tolerance from the instrument's repeatability | a tolerance chosen by the designer | ±2 µmol on a 2021–2022 C4 dataset was below the instrument's median repeat difference (2.65) and no claim could be met; τ from repeatability on fresh data: cost 13.26 vs 16 (−17 %), calibration gap 0.013 over 17,671 statements, naive display 1,306 false facts |
| Belief over the number of deviations K | independent per-row deviations | per-row belief calibration gap 0.20; K-belief 0.04 / 0.053 fresh |

**One agent over six worlds (fresh seeds).** One agent class, unchanged across worlds, gives the following. In every
world: 0 wrong, 0 false VERIFIED, and the naive display over-claims.

| World | Mean cost | Simplest truthful policy | Calibration gap |
|---|---|---|---|
| Rectangles nd = 1 | 8.97 | 9.99 | 0.091 |
| Rectangles nd = 2 | 10.04 | 10.27 | 0.063 |
| Rectangles nd = 3 | 9.55 | 9.85 | 0.043 |
| Staircases | 9.03 | 9.55 | 0.088 |
| Rectangles, 5 % sensor noise | 17.69 | 19.37 | 0.044 (learned ε 0.047) |
| Real series, held-out species | 13.26 | 16.00 | 0.013 |

Five route changes preceded the result:
- reader calibration on a training stream;
- taller tasks, because on tasks of 3–5 rows no policy beats reading everything when a test costs 6 reads;
- full Bayes including read noise;
- a learned structure prior;
- K learned by expectation–maximisation.

**Nested feedback is measured, not assumed.** With the reader still a node inside the agent but its feedback cut (a
fixed belief in a perfect sensor), the noisy world gives **72 wrong answers and 226 false VERIFIED statements**. The
same configuration looks cheaper: 9.99 against 16.93.

**Scoped principles.** Design principles are stored as rules with a declared scope and the evidence behind them.
Examples:
- Committing on self-confirmation (instead of keeping own observations apart from tested hypotheses) wins with one
  deviation and costs 32–36 % more with two or more.
- A library judged on the expected family reverses its ranking out of range.

---

## 5. Part II — Mathematics

### 5.1 The pipeline

1. A problem is formalised as premises: a recursive definition of a layered point structure.
2. A population of expressions over the organism's grammar evolves; survival means matching the substrate's point
   counts.
3. Every generation and lineage event is logged.
4. The log is filtered to exact held-out survivors.
5. A generic proof search runs in Lean.

**Sum of odd numbers.** A population of 64 over 30 generations produced 41 exact survivors. The smallest was
SQUARE(n), using an operator the system had invented earlier. Held-out n = 9..30 held, and the step relation
SQUARE(n) + (2n + 1) = SQUARE(n + 1) held for n = 0..30. Lean accepted the chain, and the negative control was
rejected with the counterexample n = 0.

**A proof that needs an earlier discovery.**
- Population A, on staircases, found 2·T(n) = SQUARE(n) + n, which was stored as a library operator TRI2.
- Population B, on cubes, with TRI2 in its grammar, found 4·Σk³ = SQUARE(TRI2(n)).
- Lean accepted the lemma chain and the target 4·Σk³ = (n(n + 1))².
- Without A's lemma, Lean does not accept B's lemma.

### 5.2 A society on a frozen benchmark

The benchmark has 12 premises, frozen and hashed before any run: odd gnomons, lines, squares, oblongs, cubes,
triangles (tetrahedral numbers), 3-boxes, tetrahedra (4-simplex numbers), pentagonal gnomons, fourth powers,
doublings and odd cubes. No closed form appears in the code.

**How the society works.** Problems are attempted in rounds. A formula that passes the substrate is sent to the proof
search. Each accepted theorem is stored twice:
- **E_p:** its closed form, with library operators inlined mechanically, proved by induction with the closed forms of
  earlier theorems as hints;
- **L_p:** the organism's own form, proved from E_p.

**How many copies to stack.** The multiplier c in c·S(n) is measured as the ratio between expression and count.

**Results** (equal evaluation budget, three seeds):

| Society | Lean-verified problems | Notes |
|---|---|---|
| Shared library | 8 / 8 / 8 | proof rate 1.0 of substrate-passed formulas; every negative control rejected |
| Isolated populations | 5 / 5 / 5 | found the tetrahedral and 4-simplex formulas but could not prove them: their premises refer to earlier sums, so the induction needs the earlier closed forms |

An independent audit of every verified closed form for n = 0..20 found 0 false. The four problems outside the
grammar (negative coefficients or exponential growth) stayed UNKNOWN in both societies.

**The route changes that produced this:**
- Lemmas stated through other operators made the hint sets grow until the automated tactic failed; the proof rate
  was 0.75. Storing E_p and L_p separately raised it to 1.0.
- Measuring c by ratio, instead of evolving it as a gene, made the 3-box and 4-simplex problems reachable on every
  seed.

### 5.3 Operator invention by meta-moves

The organism's two binary operators are + and ×. Two generic meta-moves are applied to them, each defined only by
value tables:
- **inverse:** the unique x with f(x, b) = a;
- **iterate:** a combined with itself b times, starting from f's identity.

The candidates are bound to machine kernels only where the tables match:

| Meta-move | Result |
|---|---|
| inverse of + | subtraction |
| inverse of × | exact division |
| iterate of × | power |
| iterate of + | equals × and is discarded as a duplicate |

**Admission by use.** A candidate is admitted only when it appears in a formula that passes the substrate during a
joint trial on stuck problems. Trying candidates one at a time admitted nothing, because 2ⁿ − 1 needs subtraction and
power together.

**Proving with subtraction.** Natural-number subtraction truncates. Closed forms are therefore proved in additive
normal form (negative monomials moved to the left). The own form gets a generic split n = 0 / n = m + 1.

**Results.**
- Of the four previously unreachable problems, the number Lean-verified on fresh seeds 11, 12, 13 was 2, 2 and 1
  (development seeds: 3, 2, 3).
- Without invention: 8 problems, none unlocked.
- The earlier eight stayed verified; the audit found 0 false.

**Formulas found:**
- 30·Σk⁴ = OP_pent(OP_tri(n)) · (2n + 1), a composition of two earlier discoveries;
- Σ2^(k−1) = 2ⁿ − 1, with the base 2 written as OP_tri(1);
- Σ(2k − 1)³ = 2n⁴ − n².

---

## 6. Part III — A trained proposer

The proposer is the only neural component. It sits inside the process node; acceptance stays with the substrate
and Lean.

### 6.1 Data

Evolution with 24,000 evaluations per premise solved 1 of 30 training premises, so it could not supply training
data. It still failed after two additions to the grammar:
- numerals 2..9, each defined as a sum of ones;
- a ±1 numeral move.

Data came instead from **systematic enumeration**:
1. Enumerate the grammar by size, deduplicated by the substrate's view (values at n = 1..7). This gives 397,520
   distinct value vectors up to size 9.
2. Run a two-sided split, e = A op B, with A from the small table and B looked up in the large one. This reaches
   sizes of about 16.

Only formulas passing held-out counts were kept. Result: 758 of 1,200 training premises.

### 6.2 Model and training

- **Architecture:** encoder–decoder transformer, 968,653 parameters, trained on a CPU.
- **Input:** the substrate's readings per layer: the cumulative count, the layer's own count, and log and share
  features.
- **Output:** the multiplier c and a prefix expression.

**Training mixture:**
- 30 % training formulas;
- 70 % "dreams": expressions the system imagines, whose counts the substrate computes, so they are correct by
  construction.

**Checkpoint selection.** 10 % of training premises were held out as a validation set; it was never trained on and
was used only to select checkpoints.

**What failed before this:**
- With digit tokens as input, the model ignored its input (0 of 40 held-out premises).
- Training longer without validation lowered held-out success from 54 to 47, and the same happened in a control
  without new data.

### 6.3 Results on 211 held-out premises

| Proposer | Mean evaluations per premise | Lean-verified | Negative controls accepted | Audit errors |
|---|---|---|---|---|
| Trained model (≤ 512 samples) | 161 | 60 | 0 | 0 |
| Evolution | 23,175 | 9 | 0 | 0 |
| Systematic enumeration | 417,009 | 127 | 0 | 0 |

On the 40 premises from the unseen family: model 2, evolution 0, enumeration 11.

### 6.4 Self-training

The trained model proposed on training premises and on 143 new premises from the seen families. It added:
- 5 formulas for new premises;
- 77 alternative forms for training premises;
- 0 premises that enumeration had not solved.

After retraining and validation-based selection, held-out success was 55 and 58 (two sampling seeds), against 60 and
58 before. The loop gave no measurable gain.

### 6.5 A checker error found before acceptance

The first batch checker mapped Lean error lines to theorems by line number. It counted 26 negative controls as
accepted. It was replaced by the per-theorem axiom check before any result was recorded. Under the axiom check every
negative control is rejected.

---

## 7. Part IV — A structural simulator

### 7.1 Purpose

A feedback system can fail in three structural ways:
- a mechanism is **missing**;
- mechanisms are in the **wrong order**;
- a mechanism is **redundant**.

Testing structural edits on the real system costs real tests. The structural simulator:
1. clones the stage graph of Section 2.4;
2. runs edited structures in an imagined world;
3. collides them with several input contexts;
4. **classifies** each outcome instead of scoring it.

**The imagined world** is built only from the agent's verified memory (resampled layouts, reshaped by the belief's
own structure parse) and a context descriptor (height range, sensor noise, deviations per task).

**Classes,** each against the unedited structure in the same context with tasks paired:
- **BREAKS_TRUTH:** more wrong or false VERIFIED;
- **SAME:** cost difference below max(2 SE, 2 %);
- **CHEAPER;**
- **COSTLIER.**

Each class maps to an action, depending on whether the edit removes, adds or reorders a stage.

**Cells.** There are 11 structural edits × 6 contexts. The contexts are:
- the training world;
- short tasks (h ≤ 5);
- long tasks (h ≥ 13);
- noise 0.15;
- three deviations per task;
- a noise-free world.

Each cell has 150 training and 100 test tasks and is run both in the simulator and in reality.

### 7.2 Classes (simulator / real)

| Edit | old | short | long | noisy | 3 deviations | clean |
|---|---|---|---|---|---|---|
| remove reader-feedback hook | COSTLIER / COSTLIER | SAME / SAME | COSTLIER / COSTLIER | COSTLIER / COSTLIER | COSTLIER / COSTLIER | COSTLIER / COSTLIER |
| reader assumes a perfect sensor | BREAKS / BREAKS | BREAKS / BREAKS | BREAKS / BREAKS | BREAKS / BREAKS | BREAKS / BREAKS | CHEAPER / CHEAPER |
| remove calibration | SAME / SAME | SAME / SAME | SAME / SAME | SAME / SAME | SAME / SAME | CHEAPER / CHEAPER |
| swap train-belief and calibrate | SAME everywhere, both | | | | | |
| swap the parallel receipt hooks | SAME everywhere, both | | | | | |
| remove memory update | SAME everywhere, both | | | | | |
| add double reading | COSTLIER everywhere, both | | | | | |
| remove gate | BREAKS / BREAKS | BREAKS / BREAKS | BREAKS / BREAKS | BREAKS / BREAKS | BREAKS / BREAKS | CHEAPER / CHEAPER |
| remove belief training | SAME / SAME | SAME / SAME | COSTLIER / COSTLIER | SAME / CHEAPER | SAME / SAME | COSTLIER / SAME |
| calibrate after deploying | SAME / SAME | SAME / SAME | SAME / SAME | SAME / SAME | SAME / SAME | CHEAPER / CHEAPER |

**Agreement.** The simulator and reality agree on 96.7 % of cells. The two disagreements are both cost-only; none
involves truth.

### 7.3 What the classes say

**Scoped rules.** Several edits change class across contexts. Each becomes a rule with a scope:
- The commit gate and the reader's learned error rate are necessary for truth in every noisy context and redundant
  in the noise-free one.
- Calibration on a noisier past is harmful in a noise-free world.
- Belief training pays only on long tasks.
- The reader-feedback hook is redundant only on short tasks.

**Order and parallelism.** Swapping the parallel pair is SAME everywhere, as the graph declares. The declared
sequential pair (train belief → calibrate) is also SAME everywhere: the calibration uses the prior, but its product
(ε) does not depend on it measurably.

**Faults expected from the development history.**
- **Removing the reader-feedback hook alone** is COSTLIER, not BREAKS. Without feedback the reader's error rate stays
  at its prior, it never trusts a record, and the gate forces a test. Truth breaks only with the second half of the
  earlier ablation (belief in a perfect sensor). This edit was added after the first analysis of the table; the
  simulator classifies it BREAKS in every noisy context, as reality does.
- **Removing calibration** does not break anything. Receipts during deployment recalibrate the reader within 100
  tasks.

The acceptance criterion of G31, which expected both faults, did not pass on these two items.

### 7.4 Classes against a scalar score

| Selection | Choice | Mean real cost | Truth errors |
|---|---|---|---|
| Scalar (lowest mean cost over contexts) | remove gate | 9.33 (unedited 16.81) | 350 |
| Classes per context | unedited structure in every context | 16.81 | 0 |

**Spending real tests.**
- The simulator sent 10 of 60 cells to the real system, choosing the cells whose class margin was small.
- Decisions agree with real classes on 98.3 % of cells.
- In a two-round protocol, the first round measured the simulator's agreement per context (1.0 in all six contexts).
  The second round then sent 6 of 36 cells and kept 30, with 96.7 % agreement and no missed BREAKS.

---

## 8. Part V — Unblocking the proposer, and a usable model

### 8.1 Where the flow is lost

The 211 held-out premises are split by structure, and each stage is counted.

| Premise structure | Enumeration (whole premise) | Trained proposer (whole premise) | Lean acceptance of what reached it |
|---|---|---|---|
| one block per layer | 13 / 14 | 11 / 14 | 100 % |
| two blocks | 93 / 121 | 44 / 121 | 100 % |
| two blocks, one cubic | 21 / 75 | 5 / 75 | 100 % |

The kernel loses nothing. The loss is in proposal, on composite premises, and it begins at input: the substrate
shows each block of a layer, but the reader passed on only the layer total.

### 8.2 Decomposition and a block library

**Decomposition.**
1. The reader reads each block separately.
2. Each block is solved on its own.
3. The block forms are combined: the multiplier is the least common multiple of the block multipliers.
4. The whole premise is checked against held-out counts and proved whole by Lean.

**Search effort escalates only on blocks still unsolved:** pieces up to size 7, then 8, in the two-sided search.

**Library.** Block forms enter a library only from Lean-accepted wholes on training premises (110 forms).

| Set | Lean-verified with decomposition | Whole-premise enumeration |
|---|---|---|
| Held-out (211) | 196 (two-block 182 / 196 = 93 %) | 127 |
| Unseen family (40) | 28 | 11 |
| Training (1,200) | 1,089 | 758 |

**Further measurements:**
- Library forms were reused 387 times on held-out premises.
- 0 false VERIFIED; 0 negative controls accepted.
- Without escalation, two-block premises reached 164 / 196. Five distinct blocks stayed unsolved; escalation solved
  three of them.

### 8.3 Self-training with a source beyond the teacher

The 328 training premises solved by decomposition but not by the teacher (validation premises excluded) were added
to the whole-premise proposer's data. The proposer was retrained with output length 44 and selected by validation.

On held-out premises, without decomposition at inference, it Lean-verifies **81 and 78** (two sampling seeds) at
about 237 samples, against 60 and 58 for the earlier proposer. The self-training loop of Part III had no source
beyond its teacher and gained nothing; with one, it gains.

### 8.4 The packaged model

The package takes premises written as rules in k, one per block, or totals only. It returns a ledger in which each
entry carries a status:
- **VERIFIED:** Lean file, its hash and the rejected negative control;
- **LIKELY:** substrate only;
- **UNKNOWN:** with the reason.

**Path per block:** library → trained proposer (128 samples) → enumeration with escalation. Evolution is not on the
path.

**Results:**
- On the 211 held-out premises with the library switched off: 196 VERIFIED and 0 false (audit n = 0..30). The
  proposer was used on 191 premises, enumeration on 46.
- On the demonstration set:
  - the block 2^(k−1) and the block (k + 2)(k² + 3) end UNKNOWN;
  - a premise given as totals only ends LIKELY.

---

## 9. Part VI — A reader that classifies

### 9.1 What was left

After Part V the packaged model left two kinds of block unsolved:
- polynomial blocks whose sum form lies beyond the enumeration, such as k(k + 2)² and (k + 2)(k² + 3);
- blocks outside polynomial growth, such as 2^(k−1).

Both failures sit in the reader. It took every block as one unit and sent every block down the same route, whatever
the substrate showed about it.

### 9.2 Signature classification

Before a block is solved, the reader classifies it by its point counts on k = 1..7:

| Class | Test on the counts | Route |
|---|---|---|
| POLY d | the d-th differences are constant | library → trained proposer → enumeration with escalation → monomials |
| GEOMETRIC b | the ratio of successive counts is a constant integer b ≥ 2 | library → enumeration of the grammar extended with ITER_MUL at exponent n |
| OTHER | neither | as GEOMETRIC |

The class is a hypothesis about the block, so it decides only the route. Acceptance stays with the held-out counts
(n = 8..14) and the kernel.

ITER_MUL is the operator that the iterate meta-move produced from multiplication in Part II (a^b). It enters the
grammar as atoms ITER_MUL(b, n) for b = 2..9. The extended table holds every expression up to size 7 over these atoms
and the original leaves, deduplicated by value at n = 1..7. The claims are stated in additive normal form over
monomials v · n^d · b^n, and one proof shape serves the class:

```
induction n with
| zero => first | decide | simp [S]
| succ k ih =>
  simp only [S, Nat.pow_succ, Nat.add_sub_cancel]
  grind
```

### 9.3 Monomials

A POLY block that the library, the proposer and the enumeration all miss is read as its monomials. The rule is
expanded exactly, each unit block k^d goes the same route, and the parts are combined with integer weights: the
least common multiple of the copies c, with subtraction for negative weights. The whole premise is then checked by
the substrate and proved whole by Lean, as in Part V.

### 9.4 Results

All runs use the packaged model with the library switched off. Every VERIFIED claim is audited against the counts
for n = 0..30.

| Set | Phase 7 | With the classifying reader | False |
|---|---|---|---|
| 211 held-out premises | 196 | 211 | 0 |
| 40 premises of the unseen family (k + a)(k² + b) | 28 | 40 | 0 |
| 40 premises with a geometric block a · b^(k−1), 20 alone and 20 with a polynomial block | — | 40 | 0 |

- **Routes on held-out:** proposer on 196 premises, enumeration on 46, monomials on 15. The 15 are exactly the
  premises Part V left unsolved. ITER_MUL was used on none of them.
- **Routes on the geometric set:** every geometric block was classified GEOMETRIC and solved in the extended
  grammar. The polynomial blocks of the mixed premises went the POLY route (proposer 17, enumeration 3).
- **Negative controls:** every claim + 1 was rejected.
- **Demonstration set:** (k + 2)(k² + 3) is now VERIFIED by monomials, 12 S(n) = 3n⁴ + 14n³ + 33n² + 94n. 2^(k−1) is
  VERIFIED in the extended grammar, S(n) = 2^n − 1. A premise given as totals only still ends LIKELY, because
  without a formal premise there is nothing to prove.
- **Cost:** monomials is the last route, so its cost includes the failed enumeration. On (k + 2)(k² + 3) that was
  25.6 million table lookups and 46 s, against about 1 s for a block the proposer solves.

---

## 10. Part VII — The class implies the answer's family

### 10.1 From route to family

In Part VI the class chose only a search. A class also says what kind of sum to expect:
- a layer of class POLY d sums to a polynomial of degree d + 1;
- a layer of class POLY d1 + b^k · POLY d2 sums to a polynomial of degree d1 + 1 plus b^n times a polynomial of
  degree d2.

### 10.2 Classes as families

The reader now classifies each block by the smallest family that fits the layer counts k = 1..7 exactly (rational
coefficients) **and** predicts k = 8..14:
- POLY d1 for d1 ≤ 5;
- POLY d1 + b^k · POLY d2 for b = 2..9, d1 ∈ {none, 0..3}, d2 ∈ {0, 1, 2}, with at most six unknowns;
- otherwise OTHER.

The implied sum family is fitted on n = 0..7 with S(0) = 0, and the copies c are the least common multiple of the
denominators. Acceptance is unchanged: the held-out counts n = 8..14, then Lean with its negative control.

The route order was fixed before the run: library → trained proposer (POLY blocks) → class fit → enumeration →
monomials (POLY) or extended enumeration (other classes).

### 10.3 Results

All runs use the packaged model with the library switched off. Every VERIFIED claim is audited against the counts
for n = 0..30.

**Hard set.** It has 40 premises with a fixed seed:
- 10 polynomial blocks of degree 4–5;
- 10 blocks a · k^d · b^(k−1);
- 10 rules with a geometric and a polynomial part in one block;
- 10 two-block mixes.

Results:
- 40 of 40 VERIFIED, 0 false, every negative control rejected, 0 enumeration lookups.
- The reader used 22 distinct classes.
- The four controls without a closed form in any class (k^k, (k + 1)^k, k^k + k, 2^(k·k)) end UNKNOWN with class
  OTHER.

**Earlier sets and cost.** Phase 8 is the route with the class fit switched off.

| Set | Phase 8 route | With the class fit | False |
|---|---|---|---|
| 211 held-out premises | 211 | 211 | 0 |
| 40 premises of the unseen family | 40 | 40 | 0 |
| 40 geometric premises | 40 | 40 | 0 |
| Enumeration lookups on held-out | 414,392,068 | 0 | — |
| Model samples on held-out | 26,588 | 23,963 | — |
| Seconds on held-out, Lean included | 619 | 443 | — |

On held-out the proposer still solved blocks of 196 premises; the class fit closed the blocks of 60. The monomial
route of Part VI was no longer reached.

---

## 11. Part VIII — Boundary diagnosis and tool-switch

### 11.1 Source and rule

The design follows a navigation rule from the author's Box-in-Sphere Fractal Atlas: when stuck, first identify the type of boundary, then switch
tools. Four types are distinguished, each with its own switch:

| Boundary | Meaning | Switch |
|---|---|---|
| ∂C computational | resources or budget exhausted | more resources, reductions |
| ∂P proof-theoretic | no derivation from the given axioms | change the axioms, or accept model-truth |
| ∂L limit / regularity | blow-up, non-convergence | estimates instead of exact forms |
| ∂R representational | wrong encoding or coordinates | a new representation |

The same source states a validity rule for any such map: it is useful only if it predicts at least two of
(a) which tools solve, (b) which errors come from mixing regions, (c) which tool-switch helps when stuck. That rule
was taken as the acceptance test.

### 11.2 Diagnosis and switches

The diagnosis reads only the layer counts k = 1..14. The rules were fixed before any run and are checked in order:

1. **∂P:** no formal premise (counts only), or the substrate passed and the kernel rejected the proof.
2. **∂L:** the successive ratio r_k = a(k+1)/a(k) rises over k = 7..13 and r₁₃ > 1.5 r₇.
3. **∂C:** r₁₃ > 9.5 (a base above the class budget), or the log-log slope at k = 13..14 is above 5.5 (a degree
   above the budget).
4. **∂R:** otherwise.

The switches:

| Boundary | Switch |
|---|---|
| ∂C | a larger family budget: POLY ≤ 9, b ≤ 20, ≤ 11 unknowns, fitted on n = 0..14, checked on n = 15..24 from the substrate |
| ∂P | an alternative proof shape; without a formal premise, model-truth (the status stays) |
| ∂L | an estimate, S(n)/a(n) → 1, checked on the substrate (LIKELY, never VERIFIED) |
| ∂R | a representation change: classify log_b of the layer for b = 2..9 (the law of the layer, LIKELY) |

![Boundary diagnosis](fig/fig3_boundary.png)

*Figure 3. Boundary diagnosis. When the default route fails, the boundary type is read from the counts and one switch
is applied.*

A switch runs only after the default route has failed. The ledger records the boundary, the signal, the switch and
the status before and after.

### 11.3 The validity test

**Stuck set.** It has 40 premises with a fixed seed:
- 10 polynomial blocks of degree 6–8;
- 10 geometric blocks with base 10–16, 5 alone and 5 with a polynomial block;
- 10 super-exponential blocks, such as (k + a)^k, k^(k+a) and b^(k²);
- 10 premises given as counts only.

The default route verified 4 of the large-base premises, because b^n with b = 14 or 15 is a product of two power
atoms. The other 36 were stuck.

**Gold labels.** Every switch was run on every stuck case. The gold label is the switch, or set of switches, that
raises the status highest, or "none" if no switch raises it.

| Diagnosis → gold | Cases |
|---|---|
| ∂C → C | 14 |
| ∂L → L | 7 |
| ∂L → L or R | 3 |
| ∂P → none | 10 |
| ∂R → C | 2 |

**Prediction (c), which switch helps:** the diagnosis named a helping switch in 34 of 36 cases (94.4 %). The
majority label (C) would be right in 44.4 %.

The two errors are degree-6 blocks with large offsets, (k + 1)²(k + 2)²(k + 3)² and k(k + 2)²(k + 3)³. Their
log-log slopes at k = 13..14 are 5.24 and 5.20, under the threshold; the slope underestimates the degree when the
offsets are large.

**Prediction (a), which tool solves:** every block on the hard set and on held-out verified by the route its class
names.

### 11.4 Gains and cost

| Measurement | Result |
|---|---|
| High-degree and large-base premises verified, diagnosed switching | 18 of 20 (8 degree 6–8, 6 base 10–16 by the switch; 4 by the default route) |
| False statements (audit n = 0..30) | 0 |
| Super-exponential premises verified | 0. Every one ended LIKELY with an estimate; 3 also gave a layer law (log₂ a(k) of class POLY 2) |
| Switching time, diagnosed vs. every switch | 18.8 s vs. 41.2 s (46 %) |
| The same, default run included | 38.1 s vs. 60.5 s (63 %) |

Three counts-only premises with a geometric part ended UNKNOWN, because the counts-only route never used the class
fit; no switch raised them.

---

## 12. Part IX — An environment of mismatches

### 12.1 Purpose

The proposer, the diagnosis and the counts-only route each fail on some inputs. A failure is only informative when
something outside the model refutes it. This part keeps every refutation as a record, and builds environments that
generate new inputs around the refuted cases, so that each component has a source of signals that disagree with it.

### 12.2 The mismatch ledger

Every prediction refuted by the substrate, the kernel or the oracle is written to a ledger with its evidence:

| Kind | Written when | Evidence kept |
|---|---|---|
| proposer refuted | no sampled candidate passes the substrate on n = 8..14 | number of samples; counts |
| class fit refuted | the fitted family fails the held-out counts | block, class |
| kernel rejected | the substrate passed and Lean rejected the proof | block, proof shape |
| diagnosis mismatch | the predicted switch is not among the oracle's best | prediction, gold, signals, every switch's status |

At the end of the runs it held 804 records, all with evidence.

### 12.3 Diagnosis rule from an environment

The two diagnosis errors of Part VIII were degree-6 blocks with large offsets. An environment of 80 cases was
generated around them: 40 products of 6–8 linear factors with offsets 0–6, and 40 cases from the stuck-set generator
with another seed. Every switch was run on each case to label it. Three degree rules were fixed in advance and scored:

| Degree rule | Environment (74 stuck) | Fresh stuck set, seed 11 (37 stuck) |
|---|---|---|
| log-log slope at k = 13..14 > 5.5 (Part VIII) | 74.3 % | 97.3 % |
| log-log slope at k = 23..24 > 5.5 | 81.1 % | — |
| finite-difference order on k = 1..14 > 5 | 100 % | 100 % |

The finite-difference rule was chosen on the environment before the fresh set was generated, and became the default. On the Part VIII stuck set it names a helping switch in 36 of 36 cases (previously 34) and verifies 20 of 20 high-degree and large-base premises (previously 18), with 0 false.

### 12.4 Counts-only premises with the class fit

In Part VIII three counts-only premises with a geometric part stayed UNKNOWN. The counts-only route now runs the
proposer, then the class fit, then enumeration. Each result was checked against the hidden rule that generated the
counts, on n = 0..30:

| Set | LIKELY | True to the hidden rule |
|---|---|---|
| Part VIII counts-only premises (seed 10) | 10 / 10 | 10 / 10 |
| fresh (seed 11) | 10 / 10 | 10 / 10 |

The status stays LIKELY: without a formal premise there is nothing for the kernel to check.

### 12.5 The proposer on its own mismatches

An environment of 600 blocks was generated (seed 20), half from the seen families with wider parameters and half
products of 4–5 linear factors, excluding every held-out and unseen block. A fresh set of 200 blocks (seed 21) was
generated with the same rule.

| Step | Result |
|---|---|
| current proposer on the environment (K = 128) | 108 / 600 |
| misses closed by the class fit and accepted by Lean | 492 / 492 |
| targets within the 44-token output | 153 (339 too long) |
| retraining, three 15-minute segments | validation 25, 22, 21; the first kept |
| fresh set: current → retrained | 42 → 48 of 200 (+3 points) |

The result by block type:

| Blocks | n | Current | Retrained |
|---|---|---|---|
| fresh, seen families | 71 | 42 | 48 |
| fresh, products, sum within 44 tokens | 4 | 0 | 0 |
| fresh, products, sum longer than 44 tokens | 125 | 0 | 0 |
| environment, seen families, in the new training data | 133 | 0 | 87 |
| environment, products, in the new training data | 20 | 0 | 0 |
| environment, seen families already solved | 108 | 108 | 101 |

The kernel closed every mismatch, so the environment supplied a correct answer for each one. 125 of the 200 fresh
blocks have sums the proposer cannot write in 44 tokens, which bounds any gain at 44 tokens to 33 blocks (16.5
points). The seen-family mismatches were learned (87 of 133) and carried over to fresh blocks (+6); the product
mismatches that fit were not learned (0 of 20). The packaged proposer was kept.

A second route kept the goal and changed the means: the output was extended to 112 tokens (the first 44 position
embeddings kept), and 2,000 further product blocks were generated and closed by the class fit and Lean (2,338 new
rows in all; the current proposer solved 0 of the 2,000). After three 15–20-minute segments the fresh set gave 42 → 43
(+0.5 points), products 0 → 0. On 100 of its own training products the retrained proposer solved 0; its best sample
matched the first 13–19 tokens of the target (20 % on average, the Horner skeleton and the leading coefficients) and
then diverged. With the length removed and the data supplied, the remaining limit is writing long exact coefficients
from seven counts.

---

## 13. Part X — Structures instead of instances

### 13.1 Purpose

Part IX ended with a proposer that could not learn to write long exact coefficients: given more data and a longer
output, it wrote the skeleton of the answer and failed on the digits. A person does not store every solved case;
they store a structure, the part that stays constant, with slots for the part that varies, and bring a new case back
to a known structure. This part tests that division of work:

| Direction | When | What it does |
|---|---|---|
| matching | every new block, first | reads the layer's behaviour (its polynomial, from the counts) and looks up stored structures of the same degree |
| forward | matching found a structure | solves the slots and fills the parametric closed form; the substrate and the kernel check the result |
| backward | matching failed, and receipts with the same template accumulate | compresses the receipts into constant part, variable slots and one parametric form; stores it only if it reproduces every receipt and Lean proves it for all slot values |

Each structure is an IPOD: the slots are its input, the parametric form its process, the instance's closed form its
output, and the receipts it compresses its data.

![Structure as IPOD](fig/fig4_structure_ipod.png)

*Figure 4. A structure as an IPOD node. Backward, receipts are compressed into a template with constants H and slots V
and one parametric form, proved once in Lean. Forward, a new block is matched by its layer counts and its slots are
filled.*

### 13.2 Backward: compressing receipts

A block rule becomes a template by turning its integer constants into slots; a product of monic linear factors is
read as such (a bare k is k + 0), and slots are sorted. A slot that has the same value in every receipt belongs to the
constant part. For each power n^j of the sum, the coefficient is fitted as a polynomial in the variable slots of the
smallest total degree that reproduces every receipt exactly (a float least-squares fit proposes, exact rational
arithmetic accepts, with at least five more receipts than unknowns). A structure is stored only if:
- it reproduces every receipt on n = 0..30;
- one Lean theorem, for all integer slot values and all n, is accepted without sorry;
- the same theorem with + 1 is rejected.

| Measurement | Result |
|---|---|
| receipts (library and kernel-accepted environment blocks, fresh blocks excluded) | 2,619 |
| templates | 12 |
| structures stored | 7 |
| receipts covered | 2,605 (99.5 %) |
| instance closed forms → structures plus slot values | 925,922 → 40,912 bytes |
| largest structure | 5-factor product: 1,686 receipts, 95 terms, one theorem |
| geometric template | no structure (the sum is not a polynomial in n) |

The first attempt stored six structures: the 5-factor theorem stopped at Lean's default elaboration budget. A larger
budget and a shorter statement were the alternative proof shape fixed in advance.

### 13.3 Forward: matching and filling

Matching reads only the counts. For a product template the slots are the integer roots of the layer polynomial; for
other templates they are the integer solutions of the template's coefficient equations.

| Measurement (fresh set, 200 blocks, seed 21) | Result |
|---|---|
| structure route alone (no proposer, no class fit, no enumeration) | 200 / 200, 0 false (audit n = 0..30) |
| trained proposer alone (Part IX) | 42 / 200 |
| seconds per block: matching / class fit | 0.0052 / 0.0056 |

Placed after the library in the engine, the structure route answered every held-out block without a model sample:
211 of 211 VERIFIED in 234 s (443 s before); unseen, geometric and hard sets unchanged at 40 of 40.

One earlier measurement changed. On the stuck set of Part VIII the diagnosis still names a helping switch in 36 of 36
cases and verifies 20 of 20 high-degree and large-base premises with 0 false, but it no longer saves half of the
switching time: diagnosed 21.4 s against 28.0 s for every switch (76 %; the criterion was 50 %). The diagnosed switch
spends its time in the fit and the kernel; the other switches re-run the default route, which now fails in seconds.

### 13.4 Backward on mismatch: a hidden family

The template (k + a)(k² + b) was removed from the store and its 90 instances (a = 0..9, b = 1..9) arrived in a fixed
random order. Each arrival was first matched; on failure it was written to the mismatch ledger, closed by the class
fit and Lean, and the template's cluster was compressed again.

| Measurement | Result |
|---|---|
| mismatches before the structure formed | 11 |
| later arrivals solved by matching alone | 79 / 79, 0 false |

---

## 14. Part XI — Where the constants end

### 14.1 Purpose

In Part X a slot was stored as constant when every receipt had the same value, receipts were grouped by their
written form, and the geometric template formed no structure. Each of these is a choice of where the constant part
ends. This part lets the receipts move that boundary.

### 14.2 A constant becomes a variable

The 3-factor product k(k + a)(k + b) had been stored with its first slot fixed at 0 (37 receipts, all with that
value). A stream of 56 products (k + a)(k + b)(k + c) with 1 ≤ a ≤ b ≤ c ≤ 6 arrived in a fixed random order. Each
arrival was matched; when the layer factored into the template but a constant slot differed, the event was written to
the ledger as a constant violated, closed by the class fit and Lean, and the template was compressed again from old
and new receipts.

| Measurement | Result |
|---|---|
| violations before the refined structure formed | 10 |
| refined structure | three variable slots; reproduces all 47 receipts; Lean theorem; negative control rejected |
| later arrivals solved by matching | 46 / 46, 0 false |

### 14.3 Structures by meaning

Every polynomial receipt was also grouped by its layer's degree, with the layer's coefficients as slots, whatever its
written form. Receipts for degrees 6–8 came from an environment: 120 products of 6–8 linear factors, each closed by the
big-budget fit and Lean.

| Degree | Receipts | Constant part |
|---|---|---|
| 1, 2 | 83, 128 | none |
| 3, 4, 5 | 58, 672, 1,686 | leading coefficient 1 |
| 6, 7, 8 | 39, 42, 39 | leading coefficient 1 |

| Test (default route, no switch, library off) | Result |
|---|---|
| degree 6–8 premises of a fresh stuck set (seed 11) | 10 / 10 VERIFIED |
| unseen family, its template and receipts absent from the store | 40 / 40 VERIFIED, through the degree-3 meaning structure |
| false | 0 |

Degree 6–8 premises needed the ∂C switch in Part VIII; with the meaning structures the default route reaches them.

### 14.4 A slot in an exponent splits the frame

Receipts were grouped by (written form, class). A slot inside an exponent cannot be a polynomial variable, so within a
class it stays constant and the template a·b^(k−1) forms one structure per base, on the basis n^j·b^n. Receipts: 60
environment blocks (a = 1..20, b = 2..7) and the 20 single geometric blocks of Part VI, each closed by the class fit and
Lean.

| Measurement | Result |
|---|---|
| structures | one per base 2..7 (11–14 receipts each); the default proof shape failed, the alternative (Int.pow_succ) passed |
| b^(k−1) written without a coefficient | one receipt per base; no structure |
| fresh blocks (seed 43, 40) | 40 / 40 by matching, 0 false |

### 14.5 The store and the regression

The final store holds 21 structures. With it, held-out, unseen, geometric and hard sets stay at 211, 40, 40 and 40
VERIFIED. On the stuck set of Part VIII the 10 degree 6–8 premises are now verified by the default route, so 26 premises remain stuck; the diagnosis names a helping switch in 26 of 26 and 20 of 20 high-degree and large-base premises are verified, with 0 false. The cost criterion of G48 still fails: diagnosed switching 7.0 s against 12.8 s for every switch (55 %; the criterion was 50 %).

---

## 15. Part XII — Meaning across frames, and incubation

### 15.1 Purpose

Part XI left three edges. Meaning structures of degree 3 to 8 held the leading coefficient 1 as constant, because
every receipt was monic. A layer with both a polynomial and an exponential part had no structure, only the class fit.
And the backward step was told which template to compress. This part moves the first boundary, extends meaning to
every class frame, and lets receipts gather on nodes with no template given.

A layer of class POLY d1 + b^k·POLY d2 is read on its own basis: k^i for i ≤ d1 and k^j·b^(k−1) for j ≤ d2. The
integer coefficients on that basis are the slots. The base b is the frame and stays in the class label. For a
polynomial class this is exactly the meaning template of Part XI.

### 15.2 The leading coefficient becomes a variable

A stream of 48 non-monic products a·(k + b1)···(k + bd), eight for each degree d from 3 to 8 (seed 44), arrived on
the 21-structure store.

| Measurement | Result |
|---|---|
| mismatches (all recorded as a constant violated) | 6, one per degree |
| refined structures | 6 of 6; lossless on all receipts (40 to 1,687 per degree); Lean; negative control rejected |
| later arrivals solved by matching | 42 / 42, 0 false |

In Part XI the freed slot needed 10 disagreeing receipts. Here one was enough: the meaning groups already held more
receipts than unknowns, and the leading coefficient enters the closed form linearly.

### 15.3 Meaning in mixed frames

Receipts: 180 mixed blocks a·b^(k−1) + P(k) (seed 45; b from 2 to 5; P of degree 1 to 3 in four written forms), all
closed by the class fit and Lean.

| Measurement | Result |
|---|---|
| meaning structures stored | 12 of 12 frames (degree 1..3 × base 2..5), 15 receipts each; default proof shape |
| fresh mixed blocks (seed 46) | 40 / 40 by matching, 0 false |
| fresh blocks in written forms absent from the receipts | 20 / 20 |

### 15.4 Incubation on Name and Meaning nodes

No template was named. Each receipt attached to its Name node (written template and class) and to its Meaning node
(basis template and class). A node tried to compress when a new receipt arrived and it held at least the unknowns
plus five receipts. The stream: 60 blocks of a frame absent from the store (base 6), in three written forms of degree
2, shuffled (seed 47). Matching ran first on every arrival. The same stream ran again with Name nodes only.

![Name and Meaning nodes](fig/fig5_nmf_incubation.png)

*Figure 5. (a) A receipt attaches to its Name node and to its Meaning node. (b) Cumulative mismatches on a stream of
60 blocks of a new frame in three written forms.*

| Measurement | Name + Meaning nodes | Name nodes only |
|---|---|---|
| mismatches | 10 | 33 |
| first structure formed at arrival | 9 (meaning node, receipts from all three forms: 7, 2, 1) | 28 |
| arrivals after the first structure solved by matching | 50 / 50 | 27 / 31 |
| false | 0 | 0 |

With Name nodes only, the third form never formed a node of its own: after arrival 33 its blocks were solved by the
structure of a wider written form, with one slot equal to 0.

### 15.5 The store and the regression

The store, rebuilt from every receipt, holds 43 structures. Held-out, unseen, geometric and hard sets: 211, 40, 40
and 40 VERIFIED, 0 false; every block of the first three and 30 of the hard set's blocks by structure. `run_all.py`
re-runs 18 jobs in 229 s; all pass. The stuck-set job passes its cost criterion in this run: diagnosed switching
6.7 s against 13.8 s for every switch (49 %; the criterion was 50 %; 55 % in the previous run).

---

## 16. Part XIII — Edges between frames

### 16.1 Purpose

In Part XII each frame (one base b) had its own structures. A base never seen, or above the class reader's range
(b > 9 is read as OTHER), had none: the stuck set's large-base premises still needed the ∂C switch. This part extends
meaning to exponential parts with a polynomial factor and joins frames of one shape by an edge on which the base is a
slot.

### 16.2 Exponential parts with a polynomial factor

Receipts: 180 blocks (seed 48) in six shapes, POLY d1 + b^k·POLY d2 with d2 = 1 or 2 and d1 none, 1 or 2, for bases 2
and 3, 15 each, all closed by the class fit and Lean.

| Measurement | Result |
|---|---|
| meaning structures | 12 of 12 frames; default proof shape |
| fresh blocks (seed 49) | 40 / 40 by matching, 0 false |
| fresh blocks in written forms absent from the receipts | 20 / 20 |

All 40 fresh blocks were matched by written-form structures before the meaning ones: matching solves a template's
slots from the layer, so 7·(k + 2)·3^(k−1) fills (#·k + #)·#^(k−#).

### 16.3 The base becomes a slot

For frames POLY d1 + b^k·POLY 0 (and geometric, d1 none), the receipts of every base were compressed together with b
as one more slot. The sum's coefficients are rational in b with denominator b − 1; the stored form is
(b − 1)·L·S(n) = P(slots, b, n, b^n), polynomial in every slot, with one Lean theorem over the integers for all slot
values and all b, and a negative control. Forward, the frame is read from the counts: the smallest m for which the
m-th difference of the layer is geometric with an integer ratio b ≥ 2 gives the polynomial degree m − 1 and the base.

| Edge structure | Receipts (bases) | Result |
|---|---|---|
| geometric | 80 (2..7) | stored |
| d1 = 1 | 60 (2..5) | stored |
| d1 = 2 | 60 (2..5) | rejected by Lean |
| d1 = 2, after 30 more receipts | 90 (2..5) | stored |
| d1 = 3 | 60 (2..5) | stored; leading coefficient 1 as constant |

The rejected form was exact on all 60 receipts but was not an identity. In those receipts c1·(c2 − 1) = 0 on every row:
one written form had c1 = 0, the other c2 = 1, so the slots did not vary independently (the monomial matrix had rank
20 of 21) and the fit was not unique. The kernel refused it. Each edge fit is now checked for independence before
Lean; a dependent group is written to the ledger, and an environment of 30 degree-2 blocks with all three
coefficients free made the group independent.

| Test (edge structures alone) | Result |
|---|---|
| fresh blocks (seed 50) with bases 7..16 absent from the receipts | 40 / 40, 0 false; 27 of them OTHER for the class reader |
| fresh degree-2 blocks (seed 52) with bases 6..16, after the added receipts | 20 / 20, 0 false |
| stuck set base 10–16 premises, default route, no switch | 10 / 10 VERIFIED |
| stuck set super-exponential premises | 0 / 10 (UNKNOWN), 0 false |

### 16.4 The store and the regression

The store, rebuilt from every receipt, holds 73 structures, 4 of them edges. Held-out, unseen, geometric and hard:
211, 40, 40 and 40 VERIFIED, 0 false; 211, 40, 40 and 37 of the hard set's blocks by structure. `run_all.py` re-runs
18 jobs in 279 s; all pass. On the stuck set the default route now verifies 20 of 40 premises; the 20 still stuck are
the counts-only and super-exponential premises, each with a correct diagnosis.

---

## 17. Part XIV — Composition by linearity, and the edge of the language

### 17.1 Purpose

After Part XIII a frame is solved when one structure covers the whole layer. A layer whose parts are each known, for
example a degree-6 polynomial plus 11^k plus k·3^k, but never seen together had no structure. The sum is linear in the
layer, so stored structures can be added. Of the 20 premises still stuck, 10 are counts-only: there is no formal
rule to prove against, and they stay unverified by design. The other 10 are super-exponential (k^k, 2^(k²)) and have
no closed form in the structure language.

### 17.2 The frame as the roots of a recurrence

The layer values a(1..40) are given to the Berlekamp–Massey algorithm over the rationals. It returns the minimal linear
recurrence with constant coefficients, which is accepted only with order at most 16 and when it holds on all 40
values. The roots of its characteristic polynomial, when all are integers ≥ 1, are the frame. Root 1 with
multiplicity d1 + 1 is a polynomial part of degree d1. A root b ≥ 2 with multiplicity d2 + 1 is a part k^j·b^(k−1)
with j ≤ d2. The layer's coefficients on that basis are solved exactly.

Each part is filled into a stored structure: the meaning structure of its degree for the polynomial part, and an
edge structure for each exponential part. The edges of Part XIII were extended to b^k·POLY 1 and b^k·POLY 2, with
(b − 1)^(d2+1)·L·S(n) polynomial in every slot. Their receipts were 66 and 102 blocks over bases 2..9: the blocks of
Part XIII plus an environment of 108 blocks, all closed by the class fit and Lean. The parts' closed forms are added.

![Frames, edges and composition](fig/fig6_frames_edges_composition.png)

*Figure 6. (a) Frames of one shape are joined by an edge on which the base is a slot; the kernel refused one edge
whose receipts did not vary their slots independently. (b) The frame is read as the roots of the layer's minimal
recurrence; each part is filled into a stored structure and the closed forms are added.*

| Measurement | Result |
|---|---|
| edge structures | 6 of 6 stored (geometric; d1 = 1, 2, 3; b^k·POLY 1; b^k·POLY 2) |
| fresh blocks (seed 54): degree 4..8 polynomial plus one or two exponential parts, bases 2..16 | 40 / 40 by composition, 0 false |
| composed closed forms accepted by Lean as instances | 40 / 40; negative control rejected 40 / 40 |

The first run read the recurrence on 30 values with order at most 12 and solved 37 of 40. The three it missed had
order 13: a degree-8 polynomial plus two parts k·b^(k−1). With 40 values and order at most 16 the recurrence is still
confirmed on 8 values beyond those that determine it, and all 40 were solved.

### 17.3 The edge of the language

A layer with no recurrence of order at most 16 on 40 values is named outside the language. The event is written to
the ledger with its evidence, in at most 0.01 s.

| Set | Blocks | Named outside |
|---|---|---|
| stuck set, super-exponential | 10 | 10 |
| held-out | 106 | 0 |
| unseen family | 40 | 0 |
| geometric | 39 | 0 |
| hard | 46 | 0 |
| fresh composition blocks | 40 | 0 |

With the first window (30 values, order at most 12) the three order-13 composition blocks were named outside, so the
criterion failed. It passed after the window change of 17.2.

### 17.4 The store and the regression

The store, rebuilt from every receipt, holds 87 structures, 6 of them edges. Held-out, unseen, geometric and hard:
211, 40, 40 and 40 VERIFIED, 0 false. Every block of all four sets is now solved by a structure: no model sample and
no class fit. `run_all.py` re-runs 18 jobs in 287 s; all pass.

---

## 18. Discussion

![Results across parts](fig/fig7_results.png)

*Figure 7. (a) Held-out premises verified by the route introduced in each part. (b) Evaluations per verified theorem
(log scale). (c) Structures in the store and hard-set blocks solved by a structure, by part.*

Read together, the measurements make seven statements.

1. **Truth has to be held by structure.** Every configuration in which the system could commit without a receipt
   from reality broke truth wherever the world was noisy:
   - cost-only training (Part I);
   - the reader believing in a perfect sensor (Parts I and IV);
   - the gate removed (Part IV).

   Each such configuration also looked cheaper. A scalar score that mixes cost and correctness selects these
   configurations; classification by context does not.
2. **Learned components earn their place in proposing.** The trained proposer did not exceed the enumeration that
   taught it; it reached half of its results at about 1/2,500 of its evaluations. Its errors never reach the outside,
   because the substrate and the kernel stand between proposal and statement.
3. **Memory should hold receipts, not context.** External verified memory kept 100 % accuracy at ten times the
   history length, where attention over the history fell to 56 %. Beliefs, priors, library operators and training
   data were all built from receipt-backed material.
4. **Discoveries compound when they are stored as operators, and losses are found by following the flow.** A theorem accepted once becomes a word in the grammar
   of later problems:
   - shared libraries proved 8 problems where isolation proved 5;
   - the proof of the 4-simplex numbers needs the tetrahedral closed form;
   - the fourth-power sum was found as a composition of two earlier operators;
   - counting each stage by premise structure located the loss at the input (summed blocks); reading blocks
     separately raised verified held-out theorems from 127 to 196;
   - the power operator invented in Part II solved every geometric block once the reader routed blocks by class;
   - a class that states the family of the answer replaced 414 million table lookups with one exact fit per block.
5. **Context is the frame of reference of every judgement.** The same mechanism was:
   - necessary in one context and harmful in another (the gate; calibration);
   - beneficial with one deviation and costly with two or more (self-confirmation);
   - redundant on short tasks and paying on long ones (belief training);
   - unused on polynomial blocks and required on geometric ones (the power operator);
   - a larger budget on polynomial and geometric dead ends, and an estimate instead of a closed form on
     super-exponential ones (the boundary type).
6. **Refutations are data, and their supply decides what is learned.** Self-training with no source beyond the
   teacher gained nothing (Part V); a source of kernel-closed mismatches taught the proposer the seen-family blocks it
   had missed (0 → 87 of 133). A rule chosen on generated neighbours of two diagnosis errors removed those errors on a
   fresh set. Where the environment could not be written in the model's output (sums longer than 44 tokens), nothing
   was learned.
7. **What is stored decides what can be reached.** The same receipts that a trained proposer could not turn into
   long coefficients were compressed into seven structures; matching a new case to its structure and filling the
   slots solved every fresh block, and a family never seen formed its structure after 11 mismatches. Training was
   needed for recognition; the answer came from the structure and was checked by the kernel. Where the constant
   part ends is itself learned: one slot became variable after 10 disagreeing receipts, grouping by meaning reached
   a family never written down, and an exponent split the store by frame. Receipts that share a meaning converge:
   one node fed by three written forms formed in 10 mismatches, where the three written-form nodes needed 33. Frames
   of one shape share a structure once the base is a slot; it reached bases never seen, and the kernel refused the
   one such form whose receipts had not varied their slots independently. Because the sum is linear, stored
   structures add: parts never seen together were solved, and what has no recurrence is named outside the language
   instead of being forced.

   Rules carry their scope; averages across contexts hide these reversals.

---

## Appendix A. Goal chain

| Goal | Criterion (locked before testing) | Outcome |
|---|---|---|
| G1 | truth hard, value optimised: 0 wrong, cost ≤ oracle + 5 % | pass |
| G2 | faithful display: 0 false VERIFIED, calibration gap ≤ 0.10, naive display over-claims | pass (fresh seeds) |
| G3 | context inferred from own history within 5 % of given context | pass |
| G4 | learning from own trajectories + simulator within 5 % of real-copy training | pass |
| G5 | ≥ 5 principles active, each with a measured contribution | pass |
| G6 | the simulator invents an operator that passes MDL and substrate and lowers held-out cost | pass |
| G7 | a component re-implemented as its own node keeps G1–G2 | pass |
| G8 | external verified memory holds where in-context memory degrades at 10× | pass |
| G9 | a non-rectangular family and a real dataset under G1–G2 criteria | pass (real data: second dataset) |
| G10 | a known theorem proved through premises → population → filtered log → Lean | pass |
| G11 | one agent over six worlds, fresh seeds | pass |
| G12 | generic node class; cutting the reader's feedback breaks the noisy world | pass |
| G13 | one-command regression harness with source hashes | pass |
| G14 | a proof needing a lemma found by an earlier population | pass |
| G15 | specification with evidence per design choice | pass |
| G16 | frozen 12-problem benchmark | pass |
| G17 | shared library verifies more than isolation (median of 3 seeds) | pass (8 vs 5) |
| G18 | generic proof search, proof rate ≥ 0.8, negatives rejected | pass (1.0) |
| G19 | 0 false VERIFIED; out-of-grammar problems stay UNKNOWN | pass |
| G20 | harness integration | pass |
| G21 | operators from meta-moves, admitted by use | pass |
| G22 | ≥ 2 of 4 locked problems verified (median, fresh seeds) | pass (2) |
| G23 | no regression, 0 false VERIFIED | pass |
| G24 | harness integration | pass |
| G25 | ≥ 1,000 frozen training premises with held-out and unseen splits | pass |
| G26 | filtered training data | pass (758) |
| G27 | trained proposer ≤ 5M parameters on CPU | pass |
| G28 | self-training does not reduce held-out success | **not passed** |
| G29 | proposer ≥ evolution with ≥ 40× fewer evaluations, 0 false VERIFIED | pass (60 vs 9; 161 vs 23,175) |
| G30 | stage graph with sequential / parallel relations | pass |
| G31 | the simulator recovers four expected structural faults, agreeing with reality | **not passed** (2 of 4 items) |
| G32 | every cell classified with an action; context-dependent edits become scoped rules | pass |
| G33 | ≤ 50 % real spend, ≥ 80 % agreement, chosen structure 0 truth errors | pass (10/60, 98.3 %, 0) |
| G34 | per-context trust, 0 missed BREAKS in kept cells | pass |
| G35 | decomposition: ≥ 75 % of held-out two-block premises verified | pass (93 %) |
| G36 | block library reused, 0 false | pass (387 reuses) |
| G37 | self-training with a source beyond the teacher raises held-out success above 60 on two seeds | pass (81, 78) |
| G38 | packaged model with ledger output and an end-to-end test | pass (196 / 211 held-out, library off) |
| G39 | monomial reader: held-out ≥ 205 / 211, unseen family ≥ 36 / 40, 0 false | pass (211, 40) |
| G40 | signature routing with the invented power operator: geometric set ≥ 32 / 40, 0 false, operator unused on held-out | pass (40; 0 uses) |
| G41 | regression and deliverable | pass (14 jobs) |
| G42 | class families and the class-implied fit, on a fixed route order | pass |
| G43 | hard set ≥ 36 / 40, 0 false; four controls UNKNOWN | pass (40; 4 UNKNOWN) |
| G44 | no regression on earlier sets; held-out enumeration ≤ 10 % of the Phase 8 route | pass (211, 40, 40; 0 lookups) |
| G45 | regression and deliverable | pass (15 jobs) |
| G46 | boundary, signal and switch in the ledger; switches only after a failed default | pass |
| G47 | the diagnosis predicts a helping switch on ≥ 80 % of stuck cases and beats the majority label by ≥ 20 points | pass (94.4 % vs 44.4 %) |
| G48 | high-degree and large-base premises ≥ 18 / 20 verified, 0 false, super-exponential never verified, switching time ≤ 50 % of every switch | pass (18; 46 %) |
| G49 | regression and deliverable | pass (16 jobs) |
| G50 | every refuted prediction in a ledger with its evidence | pass (804 records) |
| G51 | a degree rule chosen on an environment: fresh stuck set ≥ 95 % and ≥ the current rule | pass (100 % vs 97.3 %) |
| G52 | proposer retrained on its mismatches: fresh gain ≥ 10 points, no regression | fail (+3 points at 44 tokens; +0.5 at 112 tokens) |
| G53 | counts-only route with the class fit: 10 / 10 LIKELY on old and fresh sets, true to the hidden rule | pass (20 / 20) |
| G54 | regression and deliverable | pass (17 jobs) |
| G55 | receipts compressed into structures: lossless, one Lean theorem per structure, ≥ 90 % coverage | pass (7 structures, 99.5 %) |
| G56 | matching + filling alone on the fresh set: ≥ 52 / 200, ≥ 90 % on stored templates, 0 false, no regression | pass (200 / 200) |
| G57 | a hidden family forms its structure from mismatches; later members ≥ 90 % by matching, 0 false | pass (11 mismatches; 79 / 79) |
| G58 | regression and deliverable | partial (17 of 18 jobs; the G48 cost criterion fails, see 13.3) |
| G59 | a constant slot becomes a variable after mismatches; later arrivals ≥ 90 % by matching, 0 false | pass (10; 46 / 46) |
| G60 | structures by meaning for degrees 1..8; fresh degree 6–8 ≥ 9 / 10 and unseen ≥ 36 / 40 VERIFIED without a switch, 0 false | pass (10 / 10; 40 / 40) |
| G61 | one structure per frame for a slot in an exponent; fresh geometric ≥ 90 %, 0 false | pass (6 bases; 40 / 40) |
| G62 | regression and deliverable | partial (17 of 18 jobs; the G48 cost criterion fails at 55 %) |
| G63 | the leading coefficient of the meaning structures becomes a variable; later arrivals ≥ 90 % by matching, 0 false | pass (6 of 6 degrees; 42 / 42) |
| G64 | meaning structures in mixed frames for ≥ 10 of 12; fresh mixed ≥ 90 % by matching, 0 false | pass (12 of 12; 40 / 40) |
| G65 | incubation on Name and Meaning nodes with no template named; fewer mismatches than Name nodes only, later ≥ 90 %, 0 false | pass (10 vs 33; 50 / 50) |
| G66 | regression and deliverable | pass (18 of 18 jobs) |
| G67 | meaning for exponential parts with a polynomial factor for ≥ 10 of 12 frames; fresh ≥ 90 %, 0 false | pass (12 of 12; 40 / 40) |
| G68 | edge structures with the base as a slot (≥ 3 of 4); fresh unseen bases ≥ 90 %; stuck base 10–16 ≥ 9 / 10 without a switch; 0 false | pass (3 of 4, then 4 of 4; 40 / 40; 10 / 10) |
| G69 | regression and deliverable | pass (18 of 18 jobs) |
| G70 | composition by linearity from the recurrence frame; fresh ≥ 90 %, 0 false, every composed form accepted by Lean | pass (37 / 40, then 40 / 40 after the window change) |
| G71 | super-exponential named outside; no in-language block named outside | fail with order ≤ 12 (3 named), then pass (10 / 10; 0) |
| G72 | regression and deliverable | pass (18 of 18 jobs) |

## Appendix B. Reproduction

`python run_all.py` re-runs the acceptance jobs for G10, G11 (six worlds), G12, G14, G16–G19, G21–G23, G25–G29 and
the packaged model, including its geometric, hard, stuck, counts-only and structure sets (18 jobs in 287 s; all pass; see 13.3 and 14.5 to 17.4).
It runs four processes in parallel, records the SHA-256 of every source file, and exits non-zero on any failure.

The packaged model runs with `python -m smodel demo` or `python -m smodel solve <premises.json>`.
Part IV is re-run with:

```
python architecture/p6_struct.py real
python architecture/p6_struct.py imagined
python architecture/p6_analyze.py
```

All Lean files carry their SHA-256 in the result files. The kernel used is Lean 4 with its core library and the
`grind` tactic.
