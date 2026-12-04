# Reality as Arbiter: Architecture, Tests, and Evidence

## Full Architecture, Tests, and Evidence

**Kevin T. N.**

**Evidence review: 4 December 2026**

This report describes the implemented system, its stored experimental evidence, and the tests rerun for this review. It covers the IPOD foundation, the `smodel` finite-sum solver, the Lean Olympiad solver, learning from failed proof attempts, and experiment infrastructure. Proposed extensions are separated from implemented capabilities.

**Main finding:** external checking and structure reuse have supporting evidence in the tested domains. The repaired Phase 19 pipeline raises G82 to 96.71%, but G85 gains only 3/500 problems and G86 saves only 1.78% of candidate attempts, both below their fixed thresholds. Seed 80 did not complete its fifth round. Passing software tests does not turn unmet research criteria into passes.

### Evidence labels

| Label | Meaning in this report |
|---|---|
| Rerun | A new command, log, and terminal result exist in this review's test evidence. |
| Artifact cross-check | Counts, hashes, or relationships were recomputed from saved artifacts without repeating the entire Lean computation. |
| Historical | A prior experiment's result, preserved with its original scope and limitations. |
| Inference | An interpretation supported by evidence, but not direct telemetry or an isolated causal measurement. |
| Proposed | Not implemented, or not yet evaluated against an acceptance criterion. |

PASS and FAIL always refer to a particular criterion. INCONCLUSIVE means that a measurement lacks required evidence. At candidate level, UNKNOWN means that no mathematical verdict is available, for example after memory or time exhaustion. [S01, S02]

## 1. System Scope and Trust Boundaries

The repository contains related research pipelines, rather than one deployed service integrating every mechanism. IPOD provides the Input, Process, Output, Data, and feedback framework. `smodel` solves classes of sums over point layers using structure recognition and proof. `olympiad` generates Lean proof candidates from a corpus; Phase 19 adds an event loop driven by failed attempts. Sandbox simulation, operator invention, and proposer training live in `architecture/`.

The shared rule is that a proposer does not decide truth. In the observation worlds, the substrate checks answers against data and a declared tolerance. In mathematics, Lean must accept a proof of the supplied formal statement. Formalization remains a separate trust boundary: proving a statement does not establish that it faithfully represents the original informal problem.

`VERIFIED` has different operational meanings across the pipelines. IPOD permits it for a substrate receipt or a complete record trusted by the reader. `smodel` requires Lean acceptance and rejection of a negative control. Olympiad checks theorem-local diagnostics and the axiom report, rejecting `sorryAx`. Sensor assumptions, parsing, the Lean environment, and the input statement must therefore accompany the label. [S03-S06]

![Figure 1. Three separately implemented pipelines. Candidate generation remains distinct from external checking; purple paths show retained evidence and reuse. IPOD also permits trusted complete records. The finite-sum route is simplified to show matching and fallback search; negative-control rejection is required. Dashed store growth is optional.](fig/review/system_map.png)

## 2. Implemented Component Map

| Component | Implemented responsibility | Main files |
|---|---|---|
| Substrate and worlds | Generate observations, test hypotheses, return the first counterexample | `substrate.py`, `ipod/worlds.py` |
| IPOD agent | Choose reads/tests, track budget, gate commitments, display evidence | `ipod/core.py`, `agent.py`, `components.py` |
| Foundation experiments | Context, calibration, sandbox, operators, theorem society | `architecture/g*.py`, `principle-dna/` |
| Trained proposer | Propose sum expressions; never accept them as true | `architecture/p5_model.py`, `p7_model.py` |
| Sum solver | Read and classify blocks, combine formulas, invoke Lean | `smodel/engine.py`, `ext.py`, `boundary.py` |
| Structure store | Constants H, slots V, contexts, matching, frames, composition | `smodel/structure.py`, `weights/structures.json` |
| Lean corpus and retrieval | Normalize, mine skeletons/hints, retrieve with TF-IDF, substitute names | `olympiad/corpus.py`, `structure.py` |
| Failure-learning loop | Bus, gates, residual subproblems, proof composition, route conditions | `olympiad/p19.py` |
| Checking and resource limits | Lean source generation, parser, cache, pool, Linux guard | `leancheck.py`, `lean_guard.py`, `modal_lean.py` |
| Experiment lifecycle | Modal driver, manifest, watcher, download, validation | `olympiad/modal_driver.py`; orchestration scripts in author archive |
| Audit and attribution | Recount results, audit G82, trace reused subproofs | `olympiad/audit_stream.py`; verification and attribution scripts in author archive |

Unprefixed files in the last three rows are under `olympiad/`. `run_all.py` is the historical IPOD/smodel regression harness. It does not include the new Phase 19 safety and contract tests. Its passing result is not a rerun of every research goal G1-G86. [S04-S08]

## 3. IPOD Contracts and Feedback

An `IPODNode` holds its name, children, data, and trace. `AgentNode` composes Reader, Belief, Gate, Display, and Memory. These are implemented Python components. The broader principle that every mechanism can be expanded into IPOD is a design framework; not every experiment script inherits the same node class.

| Node | Input and output | Retained data / feedback | Required distinction |
|---|---|---|---|
| Reader | Requested index -> paid observation | Checked/error counts; receipts update reliability | A noisy observation is not ground truth merely because it was read. |
| Belief | Observations + reliability -> hypothesis and probability | Prior, deviation distribution, or distance-based calibration | Probability informs decisions and display, not proof acceptance. |
| Decision | Cost, unread items, probability -> READ/TEST | Episode budget | The current agent tests when `p * unread > TEST`. |
| Gate | Receipt or complete trusted record -> commitment | Reader determines full-record trust | Sensor trust and formal proof are different evidence types. |
| Display | Episode, hypothesis, probability -> evidence label | Calibration evaluation | Uncommitted answers remain LIKELY or UNKNOWN. |
| Memory | Outcome + provenance -> retain/reject | Accepts RECEIPT/TRUSTED_RECORD only | Guesses must not enter verified memory. |

A failed substrate test returns the first incorrect position and its true value. The agent incorporates that information, updates reader reliability when applicable, and decides again. If the remaining budget is insufficient, it returns without commitment. `verify_all` scores an outcome offline; it is not an oracle exposed to the policy before its decision.

Historical G2 reports a maximum calibration gap of 0.028 in sufficiently populated bands. G8b reports external-memory accuracy of 1.0, while its in-context model falls from 0.998 to 0.56 as sequence length grows from 16 to 160. These are measurements of the specific models and worlds used in those experiments. [S09]

## 4. smodel: From Layer Processes to Formulas

The `blocks` input specifies the points added at layer k. Its parser permits k, integer constants, and a restricted arithmetic language; calls, attribute access, and arbitrary names are rejected. The alternative `counts` input supplies only S(1)..S(14), with no formal generating premise from which to prove a formula for every n.

The implemented route is: read blocks -> library -> structure matching -> proposer where applicable -> class-implied fit -> enumeration or monomial decomposition where needed -> combine formulas -> check held-out counts -> prove the whole premise in Lean. Boundary diagnosis switches tools only after the default route fails to produce VERIFIED. Memory is updated after proof of the whole premise, not merely after a successful fit.

Counts-only inputs may receive LIKELY when a formula fits both fitting and checking ranges. The solver does not call Lean to upgrade finite observations into an unrestricted theorem. A new contract test exercises this boundary directly. Super-exponential cases outside the current expression families may remain UNKNOWN; that is a limitation of the current reader and language.

The approximately 0.97-million-parameter trained proposer belongs to the finite-sum pipeline. The current Olympiad pipeline does not train a new language model: it mines a corpus, retrieves, substitutes, and enumerates tactics. These are distinct meanings of learning and should not be conflated. [S05, S10]

## 5. Structures, Meaning, and Frames

A structure contains a fixed part H, variable slots V, an applicability context/class C, and evidence. Backward compression groups receipts by written template or class basis. Forward matching recognizes a class from counts, solves the slots, instantiates a formula, and checks it. A finite fit is only a proposal: the experimental admission route requires exact reconstruction of instances, a parametric Lean proof, and rejection of a negative control.

Implemented extensions include freeing constants when receipts violate H, grouping exponential families by base, edges between frames with the base as a slot, and linear composition of polynomial/exponential parts. The recurrence reader now uses 40 values and maximum order 16. Historical G71 initially used 30 and 12, incorrectly labeling three in-language cases as outside; the parameters were changed and the test rerun. The later pass must retain that route history.

| Historical measurement | Recorded result | Architectural implication |
|---|---|---|
| G55 receipt compression | 2,605/2,619 covered, seven structures; 925,922 -> 40,912 bytes | Compression was demonstrated within the observed families. |
| G56 matching, 200 fresh blocks | 200/200; no counterexample in the numerical audit | Appropriate stored structures can replace expression generation on this sample. |
| G57 hidden template | 11 mismatches before formation, then 79/79 matches | Store learning occurred in the designed streaming experiment. |
| G65 Name + Meaning | 10 mismatches versus 33 with Name alone | Meaning grouping accelerated convergence in that stream. |
| G70 composition | 40/40 after reader repair; each instance accepted by Lean with its negative rejected | Stored parts composed successfully on the tested families. |
| G71 language boundary | 10/10 super-exponential cases detected; 0/271 in-language blocks labeled outside | Result under the revised recurrence budget. |

The Phase 16 store contains 87 structures, including six edges. G68 exposes why proof remains necessary: a fit reproduced every receipt, but its design matrix had rank 20/21; Lean rejected the false generalization. This is evidence for the checking boundary, alongside the need to test identifiability before fitting.

Backward compression, mismatch environments, and H-to-V refinement exist as functions and experiments. There is not yet a general consumer that continuously reads `smodel/runs/mismatch.jsonl` and coordinates that entire loop inside the ordinary solve path. Some older design language describes a broader automation goal than the implemented system. [S05, S11]

## 6. Olympiad: Corpus, Retrieval, and Candidate Levels

The original corpus contains 29,750 Lean Workbook proofs and 27,503 DeepSeek-Prover-V1 proofs. The recorded split is 45,803 training and 11,450 held-out problems. Confirmation samples exclude held-out statements occurring verbatim in training. This does not remove every semantically equivalent theorem or closely related problem family.

Level 4 retrieves using TF-IDF over abstracted statements: names become slots and numerals are generalized. Substituting target names into a neighbor's proof produces a candidate; Lean decides whether it works. A larger store changes ranking and the capped candidate list, so it can lose previously found solutions as well as gain new ones.

| Level / mechanism | Variable being explored | Status in repaired Phase 19 |
|---|---|---|
| L1-L3 | Skeletons, hints, domain and goal shape | Included in initial candidate generation. |
| L4 | Eight neighboring proofs with name substitution | Included; supplies the traced terminal subproofs. |
| L5 | Refilled neighboring skeletons | Looks at 24 neighbors; p19 keeps at most 12 candidates. |
| L6 | `first` over up to 40 widened alternatives | Included; classified as heavy work. |
| L7 | Introduction and shape-based goal decomposition | Applied to root problems, with bounded depth. |
| Historical L8-L9 | Constant substitution / added closing tactic | Not called as two independent levels by current p19. |
| L10 | Existential witnesses from a finite value set | Applied to root problems. |
| p19 L11 | A prefix before the failing line, checked again | Different from the earlier L11 hint experiment. |
| p19 L12 | Parent candidate composed with residual proofs | Every composed parent is checked again by Lean. |
| Exploratory L13 | Hypothesis roles and combinations | Exists in development history; not added by this repair batch. |

Level numbers are runner-dependent. A reproducible configuration therefore needs the runner, source hash, parameters, and tag, rather than only a phrase such as “L11/L12 enabled.” [S06-S08, S12]

## 7. Phase 19: Round-Based Event Processing

`Bus` appends JSONL events containing `id`, `kind`, `round`, and kind-specific fields. `take(gate, kind, condition)` scans an in-memory list. The `(gate, event_id)` stamp prevents that gate from taking the same event again during the process lifetime; another gate may still consume it. This is a simple production-rule loop, not an implemented Rete network or message broker.

Each round first generates its current jobs, checks the batches, collects their results, and then emits attempt events and runs the gates. With growth enabled, the store is rebuilt at the end of the round. It is not updated immediately after every theorem within a batch. If checking exceeds the run deadline, raw batch results may already exist while that round has no complete attempt set in the event stream.

![Figure 2. Phase 19 overview and mechanism detail. (a) Bounded candidate checking with optional inter-round store growth. (b) Residual subproblems and prefix candidates create new work; composed parents are checked again after all children are accepted. (c) Contrasting root outcomes can yield a route condition; backend UNKNOWN is excluded. Panel groupings explain mechanisms, not independent asynchronous services.](fig/review/phase19_loop.png)

| Gate | Actual activation condition | Action and bound |
|---|---|---|
| G-attempt | Untaken problem/subproblem/prefix/composed event | Generate or schedule candidates for the next checking round. |
| G-receipt | attempt_ok for an unsolved pid | Record the proof; append to extra only if grow=true. |
| G-residual | break=-1, one to three residuals, unsolved parent | Open subproblems; normally three failures/root/round, maximum depth two. |
| G-break | Failure inside the body, break line >=1 | At most two prefixes/pid/round; skip several syntactically incomplete endings. |
| G-compose | Every subproblem from one attempt is solved | Compose parent and subproofs; emit an L12 candidate for another kernel check. |
| G-contrast | Both outcomes for a route across >=6 root problems | Gain >0.1; observed success is zero with the selected feature and positive without it; retain a skip condition. |
| G-level | A class contributes >=20% of counted residual failures | Raise its residual cap to eight; do not invent a new tactic or level. |

G-level uses the first feature in the sorted feature list of the first residual. Its share is measured over the collected failed attempts carrying residuals, not unique problems. A problem with many failures can contribute repeatedly. Learned conditions are statistical associations in the observed log; they are not proven tactic preconditions or isolated causal relationships.

G-residual reconstructs a statement and submits it for solving. It does not run a separate successful elaboration gate before every subproblem event. The independent post-stream G82 audit measures which reconstructed statements actually elaborate. Creating a subproblem therefore does not certify its validity. [S07, S13]

## 8. Failure Passports and Proof Soundness

The parser distinguishes statement errors, failures inside the proof body, and goals left open at the end. The repair recognizes tagged diagnostics such as `error(lean...)` as well as `error:`. Pretty-printing preserves numeric types, binder/let information, full names, and context details needed for reconstruction. Raw residuals are retained. The error string in an event is still truncated to 120 characters, so diagnosis must also consult raw/backend logs.

Inaccessible names are replaced consistently, including dependent references and field projections. Let definitions retain their scope through a `let ...; forall ...` telescope. A subproof explicitly opens the recorded context. Composition removes exactly that recorded opening and restores the renamed context with `rename_i` before replaying the proof inside its parent.

Contexts containing unsupported metavariables, elisions, or other unhandled forms are rejected conservatively. Non-Prop targets such as Nat or Real cannot become valid `theorem` statements through this route. They still contribute to the G82 denominator when their failures satisfy the criterion's inclusion rule; difficult cases are not silently removed to improve the score.

Prefixes are inferred from lines before an error and checked again. There is no stored sequence of tactic states produced by a Lean REPL. A `reduction` event is a proposed reduction inferred from a diagnostic, not an independently serialized Lean certificate. The decisive evidence is the later kernel check of the composed parent proof.

Statement-only audits use `sorry` to test elaboration and inspect `elaborates`; they do not create receipts or count as proofs. Proof acceptance requires an axiom report without `sorryAx`. The current checker is not a general allowlist for every possible additional axiom. Corpus contents, prelude, environment, and formal statements remain part of the trust boundary. [S08, S13, S14]

## 9. Resource Bounds and Backend Failure Semantics

| Layer | Frozen p19v2 configuration |
|---|---|
| Lean process | Direct invocation using Lake-derived LEAN_PATH; maximum 180 seconds wall time; 16 MiB output. |
| Linux guard | 32 GiB address-space cap; 10 GiB process-group RSS guard; 50 ms polling; terminate the group and reap descendants. |
| Modal worker | Hard two-core CPU allocation; memory request 12 GiB / hard cap 16 GiB; 240-second function timeout; at most 16 workers; zero application retries. |
| Caller | Get deadline at most 300 seconds and bounded by remaining run time; request cancellation of the newly owned call on timeout. |
| run19 driver | Hard four-core CPU allocation; memory request 16 GiB / hard cap 24 GiB; 11,400-second timeout. |
| Full measurement | 10,800-second dispatch budget; comparator drivers run sequentially. |
| Batches | Twenty light or five heavy candidates; an exhausted memory/wall/output batch splits once into individual candidates. |
| Pool | Originals and split children share the same 16-worker pool; no nested pools or recursive splitting of individual failures. |

RSS is sampled, so measured peaks can slightly exceed 10 GiB before termination. The hard container cap is a separate layer. Resource exhaustion is not a mathematical counterexample. memory_limit, wall_timeout, output_limit, call_timeout, process_error, and environment_error produce `elaborates=None`; partial axiom output from a failed batch cannot establish proof success. G-contrast excludes backend failures from learned mathematical failure conditions.

Cache identity includes the source SHA256, policy, and budget. Resource outcomes can also be reused under that cache policy. Changing source or budget defines a different measurement. The hash does not itself encode every environment dependency; Lean/Mathlib versions must accompany deployment and policy metadata.

The old batch observed approximately 122/122/236 GiB RSS because a memory request was not a hard limit. Initial repair canaries v1/v2 failed the positive control because their limits prevented loading Mathlib; no full run was admitted under them. Canary v3 passed its controls, and three old slow files terminated with memory_limit in roughly 62-81 seconds. This demonstrates bounded handling of those failures, not guaranteed completion of every problem. [S14-S16]

## 10. Persistence, Recovery, and Reproducibility

| Artifact | Contents | Verification purpose |
|---|---|---|
| `TAG_result.json` | Sample, solved IDs, candidates, rounds, backend, inputs, hashes | Completed result and run configuration. |
| `TAG_events.jsonl` | Contiguous event IDs and typed records | Recount attempts, receipts, rounds, and parent/child links. |
| `TAG_driver.log` | Progress and exceptions caught by the driver | A returning cloud function is not automatically a successful experiment. |
| `TAG_receipts.jsonl` | Statements and proofs in the extra store | Transfer evidence and provenance analysis. |
| `TAG_conditions.json` | Route-to-feature conditions | Audit learned pruning rules. |
| Call/backend/cache files | Call ID, source hash, status, raw output | Trace checking operations and recover completed evidence. |
| Manifest and frozen sources | Call IDs, arguments, states, source/input hashes | Avoid duplicate launches when a watcher disconnects. |
| Reports and verifications | Recomputed metrics and criteria | Separate measurement from interpretation. |

The manifest records launch intent and the resulting call ID. Uncertain launch state requires inspection, not automatic respawning. The watcher checks the FunctionCall and demands a matching tag and round count. Since run19 can catch an exception into its returned log, the watcher must inspect the traceback and final artifacts. Its keep-awake behavior lasts only while the watcher process lives; it does not override shutdown, closing the application, or manual sleep.

The event log is not yet a complete restart checkpoint for the solver. Stamps, several linkage tables, and candidate text reside in memory or auxiliary artifacts. A receipt event itself records pid, level, and sub, rather than the complete statement/proof schema described in some planning prose. There is no complete checkpoint capable of resuming seed 80's fifth round at the exact interrupted state.

Reproduction requires the corpus, split/cohort, source, resource policy, cache conditions, seed, round ordering, and transfer inputs. A new seed does not imply a disjoint sample. Candidate counts, cold/warm-cache time, aggregate checker time, wall time, and monetary cost are different quantities. [S07, S08, S17]

## 11. Evidence from the Foundation through Phase 18

The following are historical measurements checked against repository evidence. Section 15 identifies which tests were rerun now. Results from different samples or variants are not combined into an overall solve rate.

| Pipeline / goals | Recorded measurement | Interpretation boundary |
|---|---|---|
| G1-G10: evidence-gated agent | G1 mean cost 8.68, zero wrong commits; G2 gap 0.028; G8b external memory 100% | Specific worlds/models; earlier failed routes remain in the log. |
| G11-G15: unified agent, nesting, proofs | Six worlds; reader ablation yields 72 wrong and 226 false VERIFIED; two proof controls | Distinguish substrate acceptance from kernel acceptance. |
| G16-G20: theorem society | Shared 8/12 versus isolated 5/12 across three historical seeds | Twelve frozen premises; four beyond the initial grammar. |
| G21-G24: operator invention | Fresh seeds 11/12/13 unlock 2/2/1 of four problems | Meta-moves and their Lean translations are authored. |
| G25-G29: small proposer | 60 verified versus evolution 9 and systematic search 127 on 211 held-out premises | Initial G28 self-training did not pass; fewer evaluations do not imply most solutions. |
| G30-G34: structural sandbox | G31 meets only two of four requirements; G34 explicitly has a weak validation test | Do not label the entire sandbox phase successful. |
| G35-G45: blocks and class fits | G37 whole-premise scores 81/78 for two seeds; later selftests reach 211/211 and 40/40 | The trained model's role shrinks when structures cover the sample. |
| G46-G54: diagnosis and mismatch environments | G52 retraining 42 -> 48/200, +3 percentage points versus +10 required; counts-only 20/20 LIKELY | Longer-output retraining later reaches 43/200; neither retraining route meets G52. |
| G55-G72: structure store | 200/200 matching, 40/40 composition, 87 structures | Bounded expression families and revised recurrence-reader parameters. |
| G73-G77: Olympiad | Seed 76: 702/1,000; seed 77: 750 then 764/1,000; miniF2F test 86/244, valid 104/244 | Development duplicates and stale warm-module caveats affect interpretation. |
| G78: intermediate facts | 754 -> 759/1,000, +0.5 percentage points | FAIL against +2 percentage points. |
| G79: Numina expansion | miniF2F test 92/244, valid 102/244 | FAIL against test >=96; union=96 is not the prescribed evaluation procedure. |
| G80: Putnam answers | Zero verified across 1,393 answer/proof attempts | FAIL; tested full Putnam configurations remain at 0/672. |

Two documentation discrepancies matter. The old `ARCHITECTURE_SPEC.md` introduction describes 12 regression jobs in 225 seconds; the latest pre-review regression artifact contains 18 jobs in 287 seconds. Also, older prose describes matching as faster than class fitting, but the currently saved G56 artifact records 0.0049 seconds/block versus 0.0008 for class fitting. Its 200/200 matching result stands; the earlier timing comparison is not used as a current performance claim. [S09-S12, S18]

## 12. Phase 19 Criteria and Final Outcomes

G82 requires at least 95% of “unsolved goals” failures to carry at least one reconstructed residual that elaborates. Its denominator counts failures, not unique statements. G83 requires the gates to fire within the stream. G84 requires at least two percentage points over the same-sample 1,000-problem baseline. G85 requires at least one percentage point on the second 500-problem half, equivalent to five additional solves. G86 requires candidate attempts per solved problem at most 80% of the unfiltered comparator, with equal or higher solve count.

| Measurement | Result | Correct conclusion |
|---|---|---|
| Original G82 | 13,218/14,354 = 92.0858%; 4,765 unique statements | FAIL, preserved unchanged. |
| Original G83 | 98,871 events; all required gates fired | PASS for the activation criterion. |
| Original G84 | 805/1,000 versus 768; +3.7 percentage points | PASS under the original producer/policy. |
| Original G85/G86 | h1g timed out after 24 hours; four of five rounds, interim 400/500 | INCONCLUSIVE; completed h1f=402 and h1n=403 cannot substitute for h1g. |
| Repaired G82, grown | 4,710/4,870 = 96.7146%; 2,101 statements, zero backend-unknown statements | PASS on a completed new stream. |
| Repaired G85 | 416 versus 413; +3/500 = +0.6 percentage points | FAIL against the required +5 solves. |
| Repaired G86 | Both solve 416; cost ratio 0.982158, saving 1.7842% | FAIL against the required 20% saving. |
| New seed 80 | 381 -> 381 -> 387 -> 405 after four rounds; fifth incomplete | INCONCLUSIVE; 405 is not a final five-round score. |
| G82 on partial seed 80 | 3,946/4,117 = 95.8465%; 1,942 statements, zero backend-unknown statements | PASS on the four-round partial stream only. |

The three new comparators share the same 500 roots, runtime source hashes, and policy, and all complete five rounds. Fixed checks 38,791 candidates, solves 413, and retains 19 candidate timeout UNKNOWNs. Grown+filtered checks 35,121, solves 416, and retains 38 UNKNOWNs. Grown unfiltered checks 35,759, solves 416, and retains 22 UNKNOWNs. These are candidate-level unknown outcomes after splitting, not counts of failed physical batches.

The two roots lost by grown relative to fixed have no recorded backend errors anywhere in their root/subproblem trees; the observed losses cannot be directly attributed to those errors. Fixed still runs residual, prefix, and composition gates; it disables store growth and conditions. Thus +3 measures an increment over a comparator already performing multi-round residual search, not the whole value of residual search.

The two grown runs reuse 600 receipts and conditions from the old h0 producer, with input hashes checked. h0 was not regenerated under the repaired producer. Original G84 and repaired G85/G86 use different policies and must not be merged into a single causal comparison.

![New comparators under the same cohort and resource policy](fig/review/comparison.png)

Seed 80's N500 sample was chosen before launch to fit the three-hour budget, replacing an initial internal N1,000 estimate. It overlaps seed79-half1 on 34 problems. At 11:25:14 on 4 December 2026, it stopped with `Lean run budget exhausted before dispatch`. The four complete rounds contain 38,623 events and 31,090 attempts, checked independently. The budget was not extended and the experiment was not respawned to obtain a different outcome. [S19-S23]

## 13. Reuse Evidence and Donor Attribution

Grown gains five roots and loses two relative to fixed, for a net gain of three. All five gains use L12 composed proofs; their terminal subproofs are L4 candidates. Composition events identify included child receipts. Exact replay of the retriever's name substitution across eligible donors yields a unique earlier-current-stream donor for four terminal subproofs.

| Gained root | Inferred donor for the terminal subproof |
|---|---|
| `dsp1_thm_13157_13117` | `dsp1_thm_16613_16570#149`, an L6 receipt accepted in round 1 |
| `dsp1_thm_23024_22977` | `dsp1_thm_25504_25456#92`, an L6 receipt accepted in round 1 |
| `dsp1_thm_25673_25625` | The same `#92` donor |
| `dsp1_thm_5440_5415` | The same `#92` donor |
| `dsp1_thm_26924_26876` | Matches two base-training records; no unique donor |

This is attribution inferred from candidate text and temporal eligibility, not a donor ID recorded by the retriever at selection time. None of the five terminal candidates directly matches an h0 candidate exactly. That does not exclude indirect h0 effects on retrieval ranking or earlier receipt generation.

G85 measures a package of changes: h0 receipts/conditions plus within-h1 growth/filtering against fixed. It does not isolate h0 transfer from within-h1 learning. G86 retains the same transfer input while toggling conditions. Equal solve counts hide a change in solved sets: each side has two exclusive roots. The supported conclusion is useful within-stream reuse with a net gain below the prescribed threshold, rather than attributing all three additional solves to an unisolated component. [S24]

## 14. Design Intent versus Implemented Capability

| Potential overstatement | Observed implementation |
|---|---|
| “A step-wise Lean REPL is implemented.” | No; batch diagnostics supply break lines/residuals and prefixes are checked again. |
| “Complete event sourcing permits restart at any point.” | Append logs and in-memory stamps exist; call recovery exists, complete solver checkpoints do not. |
| “G-level invents a new search level.” | It raises the subproblem cap for a dominant residual class. |
| “Every residual is validated before opening a subproblem.” | Reconstruction precedes solving; elaboration can fail and is audited by G82. |
| “Growing the store can only help.” | Ranking and candidate caps change; G85 shows five gains and two losses. |
| “Conditions are causal laws.” | They are features associated with observed route outcomes, not proven preconditions. |
| “Every mismatch automatically builds a new structure.” | The general smodel ledger consumer is not connected. |
| “A different seed is an independent holdout.” | Samples overlap; seed80 and seed79-half1 share 34 roots. |
| “Fewer candidates imply the same proportional bill reduction.” | Cache, imports, splitting, and per-candidate cost differ. |
| “Kernel acceptance makes the entire system infallible.” | Acceptance is relative to formal statements/axioms and a checking chain whose parser and provenance need auditing. |
| “All software tests passing means G1-G86 pass.” | Regression covers a subset of behavior; unmet research criteria remain unmet. |

Current p19 candidate generation broadly catches exceptions and silently continues. Missing telemetry can therefore obscure the distinction between no available candidate and a generation error. Cache checks source/policy identity, but there is not yet an all-experiment deployment manifest covering binaries, dependencies, and corpus versions. Some historical development runs differed in candidate counts. The new deterministic feature tiebreaker fixes one known source of variation, not proven end-to-end determinism. [S07, S08, S12, S25]

Authored components include the grammar, tactic templates, features, thresholds, meta-moves, and translation into Lean. Within that framework, the system selects or learns slots, formulas, rankings, new receipts, and route conditions. Selection within an authored search space is not evidence that the system autonomously designed its entire architecture.

## 15. Tests Performed for This Review

Tests ran on 4 December 2026. The 18 historical jobs were executed sequentially in `tmp/architecture_review/`, preserving their seeds and original acceptance criteria. The review used sequential scheduling and explicit resource caps; timings are not compared with the historical four-process run as a speed benchmark. Each job had a 900-second wall cap and 1,536 MiB process-tree RSS cap. Resource-cap termination would be reported as INCONCLUSIVE, not a mathematical FAIL.

The six existing Lean safety tests cover tagged errors, sorryAx, dependent residual names, let scope, partial output from exhausted batches, and concurrent bounded splitting. Twelve new contracts cover memory provenance, evidence display, zero budget, substrate counterexamples, rule parsing, counts-only claims, gate/event stamps, route-feature filtering, backend UNKNOWNs, cache identity, expired dispatch budget, and owned-call cancellation. Modal interactions in these contracts are mocked; no cloud computation is submitted.

The Linux guard itself was not rerun as a Linux process on Windows during this documentation task. Its real-execution evidence is the archived v3 canary. New client/parser tests check how its outcomes are handled. The foundational proof jobs in the regression use the real Windows Lean executable.

Artifact audits independently recount events, root receipts, round records, and G82 from saved elaboration verdicts. Syntax, JSON parsing, and SHA256 checks establish integrity; they do not prove every log statement or recheck every Lean proof.

<!-- REVIEW_TEST_RESULTS_START -->
| Test group | Review result | Scope |
|---|---|---|
| Lean safety | 6/6 tests pass | Parser, sorry, context, UNKNOWN, bounded splitting; not a full-corpus rerun. |
| New architecture contracts | 12/12 tests pass | IPOD, counts-only, events/gates, cache, deadline, cancellation; cloud calls mocked. |
| Historical regression | 18/18 jobs PASS | Original job criteria preserved; sequential execution in a copied workspace. |
| Event/result consistency | 11 complete runs and 2 partial streams pass audit | Partial streams remain incomplete experiments. |
| G82 recounts | 5 reports match | Includes a pilot whose gate failed; consistency does not change the gate outcome. |
| Frozen evidence | p19v2 source/input and historical regression source hashes match | Artifact identity does not establish independence of every measurement. |

The final inventory covers **13,066 files**, including 608 JSON, 50 JSONL, and 109 Python files, with no format/syntax failures in that set. Log and Lean files were indexed and hashed; not every proof was rechecked. The missing archived h0 log was retrieved to complete the audit. No new Modal computation was launched.

### Individual regression reruns

| Job / original test scope | Status | Seconds |
|---|---|---|
| legacy_01: G16-G19 theorem society (shared vs isolated) | PASS | 229.7 |
| legacy_02: G21-G23 operator invention (seed 11) | PASS | 94.8 |
| legacy_03: G25-G29 trained Proposer vs evolution | PASS | 48.8 |
| legacy_04: G35-G38 smodel end-to-end (demo) | PASS | 16.4 |
| legacy_05: G40 smodel geometric set (40) | PASS | 95.4 |
| legacy_06: G43 smodel hard set (40 + 4 controls) | PASS | 82.7 |
| legacy_07: G47-G48 boundary diagnosis (stuck set) | PASS | 53.3 |
| legacy_08: G53 counts-only route (20, hidden-rule check) | PASS | 2.8 |
| legacy_09: G56 structure matching (fresh 200) | PASS | 2.3 |
| legacy_10: G11 rect1 | PASS | 47.5 |
| legacy_11: G11 rect2 | PASS | 49.2 |
| legacy_12: G11 rect3 | PASS | 53.0 |
| legacy_13: G11 stair | PASS | 24.6 |
| legacy_14: G11 rect2noise | PASS | 65.6 |
| legacy_15: G11 wur | PASS | 7.6 |
| legacy_16: G12 fractal ablation | PASS | 88.7 |
| legacy_17: G10 proof sum of odds | PASS | 8.1 |
| legacy_18: G14 proof with intermediate lemma | PASS | 3.8 |

The publication includes aggregate test outcomes in `docs/evidence/review/test_summary.json` and dependency versions and input hashes in `environment.json` in the same directory. Per-job raw logs remain in the author archive. The 18-job regression describes the audited workspace; the release checkout receives a separate offline contract check.

**Coverage limits:** this review did not retrain every historical model or repeat full miniF2F/Putnam and cloud G82-G86 experiments. Mock timeout/cancellation tests validate client behavior; real resource-bound evidence comes from the archived canary. G28, G31, G52, G78-G80, G85-G86, and seed80 retain their separate research outcomes.
<!-- REVIEW_TEST_RESULTS_END -->

## 16. Reproduction and Evidence Availability

The public repository includes the finite-sum solver, the Phase 19 implementation, the Lean project dependency lock, offline safety/contract tests, and aggregate evidence. Commands run from the repository root:

```text
python -m unittest discover -s olympiad -p test_lean_safety.py -v
python -m unittest discover -s tests -p test_architecture_contracts.py -v
python tools/check_publication.py
python paper/build_review.py
```

Install the root requirements and the optional research and publication requirements documented in the repository. The offline tests mock remote calls and do not submit cloud jobs. The publication checker verifies packaged totals, fixed criteria, source hashes, and links; it does not independently re-prove the archived theorem corpus.

The original 18-job regression is available through `python run_all.py`. It writes results and may update stores, so use a disposable checkout. Its historical timing is not a performance guarantee.

Raw event streams, generated proof caches, infrastructure identifiers, private orchestration notes, and downloaded third-party corpora are not distributed in this release. Dataset sources and setup requirements are documented in `olympiad/README.md`. Aggregate reports retain counts, denominators, thresholds, failure outcomes, and event hashes, but hashes alone do not permit independent replay of absent logs. The 11 full-stream audits, two partial-stream audits, and five G82 recounts are author-performed checks of archived artifacts. This availability limitation applies to the claims that depend on them.

The published Lean checker discovers executables on PATH or through `LEAN_BIN`, replacing a machine-specific default. Historical measurements used the frozen source; the source provenance manifest distinguishes those hashes from the published files. This release does not claim a new full cloud replication.

Before a new experiment, freeze source, inputs, cohort, and policy; preserve the original criteria; and require complete rounds and a final result artifact. Resource errors remain UNKNOWN. The figures explain implemented mechanisms and saved measurements; they are illustrations, not learned outputs. [S26]

## 17. Proposed Next Steps and Acceptance Evidence

These are proposed follow-up tasks, not launched experiments. Historical G82-G86 thresholds remain unchanged. A failed result must not be relabeled by changing its goal after observing it.

| Priority | Proposed work | Required acceptance evidence |
|---|---|---|
| 1 | Record direct retrieval provenance: donor ID, corpus/version, rank, score, name substitution, candidate hash | Every accepted L4 candidate has an explicit source or explicit missing-source status; no reliance on inferred text matching. |
| 2 | Checkpoint rounds, pending candidates, and solver state | An intentional interruption/resume produces no duplicate attempts or receipts and agrees with an uninterrupted run under a frozen configuration. |
| 3 | Separate transfer, growth, and filter effects | Prespecified ablations with identical cohorts, budgets, and cache policy; report per-problem gains and losses. |
| 4 | Preserve useful prior candidates when the store grows | Evaluate a candidate-mixing rule on development data, freeze it, then confirm on a new sample; do not use posthoc run union as the primary score. |
| 5 | Repair remaining residual failures | Classify non-Prop targets, complex contexts, and unsupported forms; preserve G82's denominator and positive/negative controls. |
| 6 | Complete bounded confirmation | Prespecify sample, rounds, and budget; require all rounds. The existing seed80 result stays INCONCLUSIVE. |
| 7 | Implement a mismatch consumer or step-wise Lean REPL | Give each new mechanism explicit input/output/trigger contracts and tests; do not describe it as already deployed. |

Additional search levels should follow evidence about these mechanisms' contributions. New mechanisms need cost measurements, negative controls, soundness checks, and a locked evaluation sample. Adding a mechanism is a research hypothesis, not evidence of improvement.

## 18. Source Register and Publication Scope

Paths below are repository-relative. "Archive" means reviewed by the author but not distributed here. Historical documents remain snapshots of their original experiment scope; the current review records later corrections and negative results.

| ID | Source / availability | Use in this report |
|---|---|---|
| S01 | Original principle and method notes (archive); `docs/research_log.md` (public historical log) | Fixed criteria and separation of proposal from acceptance. |
| S02 | Experiment lifecycle and completion records (archive) | Terminal state and incomplete-run handling. |
| S03 | `docs/architecture_spec.md` | Historical design specification. |
| S04 | `ipod/` | Implemented node contracts. |
| S05 | `smodel/` | Sum solving, structures and boundaries. |
| S06 | `olympiad/corpus.py`, `olympiad/structure.py` | Corpus processing and candidate levels. |
| S07 | `olympiad/p19.py` | Event schema, gate order and round loop. |
| S08 | `olympiad/leancheck.py` | Parser, cache and UNKNOWN semantics. |
| S09 | `architecture/`, `results/` | Historical IPOD measurements. |
| S10 | `architecture/p5_results.json`, `architecture/p5_check_results.json` | Proposer evidence; additional verification records in archive. |
| S11 | `smodel/runs/`, `smodel/weights/structures.json` | Structural learning and composition. |
| S12 | `docs/research_log.md`; later Phase 17-19 logs (archive) | Experiment chronology and failed routes. |
| S13 | `olympiad/audit_stream.py`, `olympiad/audit_p19.py` | G82 audit definition; raw inputs not bundled. |
| S14 | `olympiad/lean_guard.py`, `olympiad/modal_lean.py`, `olympiad/modal_driver.py` | Resource policy and deployment code. |
| S15 | Canary and pilot reports (archive) | Admission controls and resource failures. |
| S16 | Original timeout diagnostics (archive) | Earlier infrastructure failure. |
| S17 | Orchestration and watcher records (archive) | Run lifecycle. |
| S18 | `results/run_all.json`, `run_all.py` | Historical regression. |
| S19 | Original G82-G84 report (archive); public crosscheck summary | Original criteria and gate counts. |
| S20 | `docs/evidence/review/phase19_comparison.json` | Fixed/grown/unfiltered comparison, seed80 limits. |
| S21 | `docs/evidence/review/source_provenance.json`; frozen input manifests (archive) | Reviewed versus published source identity. |
| S22 | Result counts and event hashes in public comparison; raw streams (archive) | Run/round/attempt evidence and its availability limit. |
| S23 | `docs/evidence/review/p19v2_grown_g82_report.json`, `p19v2_seed80_g82_report.json` in the same directory | Full and partial G82 denominators. |
| S24 | Retrieval replay and per-proof attribution records (archive) | Inferred donor attribution, not direct telemetry. |
| S25 | Current implementation; trigger notes (archive) | Implemented and missing mechanisms. |
| S26 | `docs/evidence/review/`; `tests/`; `tools/check_publication.py` | Packaged test outcomes, environment, checksums and release checks. |
