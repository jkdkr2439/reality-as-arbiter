# Grounded IPOD Architecture — specification (2026-11-29)

A model is an IPOD node: Input -> Process -> Output, with retained Data, a feedback path from consequences and open
unknowns X. Every component is itself an IPOD node (fractal). Truth is decided by a substrate (reality) or a formal
kernel, never by the model's own probability. Every design choice below carries the measurement that selected it;
`python run_all.py` re-runs the evidence (12 jobs, all PASS, 225 s).

## 1. Module map

```
AgentNode (ipod/agent.py)                                   IPODNode
 ├─ I  ReaderNode        reads the substrate at a price; learns its own sensor error rate from receipts
 │                       (a nested IPOD: input raw value -> process provenance -> output observation -> data counts)
 ├─ P  Belief            DiscreteBelief: full Bayes over structures (learned prior), deviation count K (EM-learned)
 │                       and placements, with read noise eps from the reader.  SeriesBelief: interpolation library,
 │                       per-point reliability keyed by distance to the nearest read, updated online.
 │     Decision          expected value: test the best hypothesis iff P(right) x unread > test cost, else read.
 │     Sandbox           (architecture/) imagination from the belief, operator invention by anti-unification + MDL.
 ├─ O  GateNode          commit only with a substrate receipt, or a fully read record the reader trusts.
 │     DisplayNode       every statement carries VERIFIED (receipt / trusted record), LIKELY p, or UNKNOWN.
 └─ D  MemoryNode        external store of receipt-backed outcomes only; beliefs learn from it, never from guesses.
World adapters (ipod/worlds.py): one substrate interface — sensor(i), test(hypothesis) -> first broken place,
offline verify_all — for rectangles, staircases, noisy rectangles and measured photosynthesis series.
Mathematics: a two-layer reality — substrate (count points, find counterexamples) and Lean 4 kernel (only acceptor
of proof). Proof pipeline: premises -> population over the organism's own grammar -> filtered log -> lemma chain -> Lean.
```

## 2. Interfaces

| Node | Input | Output | Data | Feedback | X |
|---|---|---|---|---|---|
| ReaderNode | world, row index | observation (paid) | checked / err counts | receipts and located breaks | sensor error rate |
| Belief | observations so far, eps | best answer + P(entirely right) | K distribution, structure prior / per-point table | verified outcomes only | structure of the current task |
| GateNode | answer, provenance | commit / refuse | — | — | — |
| DisplayNode | episode state | (word, answer, p) | — | calibration audits | — |
| MemoryNode | verified rows | — | verified list | — | — |
| AgentNode | one task (world) | committed answer + statement | all children | all of the above | — |

## 3. Design choices and their evidence

| Choice | Alternative measured | Evidence |
|---|---|---|
| Read spatial structure, compose symbols | transformer image -> symbols | 100% vs 0% out of range (R1) |
| Truth as a structural gate | learned constraint; cost-only training | cost-only learns to commit untested (3c); gate: 0 wrong by construction (G1) |
| Display from a calibrated generative belief | patch the probability afterwards | patches gap .15-.21; generative + Bayes .028 fresh (G2); naive display 278-1306 false facts |
| Trust per case (posterior), not one global level | global margin | +55% cost (CP04, G5) |
| Imagination follows world statistics | Occam (elegant) imagination | optimistic by .3-1.3 cost units per action (G4) |
| Learned structure prior and EM-learned K | flat prior; min-mismatch counts | calibration .235 -> .034 (rect1); .105 -> .063 fresh (rect2) (G11) |
| Reader learns its reliability (nested IPOD) | always double-read; fixed belief | +56% cost for nothing (G7); feedback cut: 72 wrong, 226 false VERIFIED (G12) |
| Tolerance from the substrate's repeatability | a tolerance chosen by the designer | +-2 below instrument repeatability made every claim impossible (G9b); tau from repeatability: -17% cost, gap .013 |
| External verified memory | in-context history | 99.8% -> 56% at 10x length vs 100% (G8) |
| Operators invented by anti-unification + MDL | supplied operators only | SQUARE, block+remainder, base-10; -24% out-of-range cost (G6) |
| Principles as scoped genes | universal rules | CP12 wins with 1 deviation, loses 32-36% with >= 2; CP18 reversed out of range (principle-dna) |
| Library carries discoveries across problems | each problem from scratch | cubes proof needs the staircase lemma; Lean rejects it without (G14); 12-problem benchmark: shared 8 VERIFIED vs isolated 5, 3 seeds (G17) |
| Each discovery stored as closed form E_p + own form L_p | lemmas stated through other operators | hint sets explode (grind fails); with E/L: proof rate .75 -> 1.0 (G18) |
| Operators invented by meta-moves (inverse, iterate) and admitted by usage | operators handed in; one-at-a-time trials | one-at-a-time: 0 admitted; joint + usage credit: subtraction, division, power; 1-3 of 4 out-of-grammar problems VERIFIED (G21-G22) |
| Closed form E_p separate from own form L_p; additive normal form | prove the own form directly with Nat subtraction | own form fails on truncated subtraction; additive E accepted (G22) |
| Proposer = small trained model; truth still substrate + Lean | evolution as proposer | held-out: 60 VERIFIED at ~161 evaluations vs 9 at ~23,000; systematic search 127 at ~417,000 (G29) |
| Model input = per-layer substrate readings, checkpoint by validation | digit tokens; train longer | digits: model ignores input (0/40); longer training: 54 -> 47 (G27) |
| Copies c measured as ratio expression/count | c as a random gene | box3, simp4 never found -> found on every seed (G17) |

## 4. Verified results (run_all.py, fresh seeds)

| Test | Result |
|---|---|
| Rectangles nd 1/2/3 | cost 8.97/10.04/9.55 vs read-everything 9.99/10.27/9.85; gaps .091/.063/.043; 0 wrong; 0 false VERIFIED |
| Staircases | 9.03 vs 9.55; gap .088 |
| Rectangles, 5% sensor noise | 17.69 vs simulated truthful baseline 19.37; gap .044; learned eps .047 |
| Real series (Wageningen, 5 held-out species) | 13.26 vs 16 (-17%); 17,671 LIKELY statements, gap .013 |
| Fractal ablation | reader feedback cut -> 72 wrong, 226 false VERIFIED |
| Theorem society (12 frozen premises) | shared 8/12 VERIFIED, isolated 5/12; 4 outside the grammar stay UNKNOWN; audit n=0..20: 0 false VERIFIED |
| Operator invention (fresh seeds 11-13) | 2/2/1 of 4 previously unreachable VERIFIED (geom, oddcube, pent, quart seen); 0 false VERIFIED |
| Proofs | sum of odds = n^2; 4*sum of cubes = (n(n+1))^2 via a lemma from an earlier population; negative controls rejected |

## 5. Open limits (not solved by this architecture)

- Worlds are small; one real dataset passes (the C4 2022 set failed for a tolerance reason, recorded).
- Short tasks with expensive tests: reading everything is optimal; structure pays only on longer tasks.
- Hypothesis families, the sandbox moves, the step-relation search and the induction template are authored;
  emergent parts are selections, formulas, invented operators and proof paths inside that frame.
- The trained Proposer is bounded by its teacher (systematic search solves 127 vs 60); self-training gave no
  measurable gain (G28 open). Its value here is cost: ~1000x fewer evaluations than search for half the solutions.
- The in-context degradation (G8) mixes attention dilution with position extrapolation; small models only.
- Proofs so far are classical summation identities; no novelty claimed. The grammar has no subtraction, division or
  exponent, so 4/12 problems needed invented operators; the meta-moves (inverse, iterate) and the Lean translation of invented
  operators are authored. Unlocking is seed-dependent (median 2 of 4 on fresh seeds). Next: premises beyond sums
  (recurrences, inequalities), and proofs that need lemma search rather than one generic induction.
