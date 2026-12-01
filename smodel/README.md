# smodel — a grounded proposer–verifier model

Give it a stack of layers of points; it returns a closed form for the total number of points, and says how sure it
is. A small trained model proposes; the substrate (actual point counts) and the Lean 4 kernel decide.

## Use

```
python -m smodel demo                                   # 8 example premises
python -m smodel solve my_premises.json                 # your premises
python -m smodel solve my_premises.json --json out.json # also write the ledger as JSON
python -m smodel solve my_premises.json --no-lean       # substrate only (no proof, statuses stay LIKELY)
python -m smodel solve my_premises.json --no-switch     # no boundary diagnosis / tool-switch after a failure
python -m smodel.boundary stuck                         # 40 stuck premises: every switch vs the diagnosed one
python -m smodel.boundary g51                           # degree rule chosen on an environment, tested on a fresh stuck set
python -m smodel.boundary g53                           # counts-only premises, checked against the hidden rule
python -m smodel.envlearn env|mine|train|eval           # proposer environment: mismatches closed by class fit + Lean
python -m smodel.selftest demo                          # acceptance test (also run by run_all.py)
python -m smodel.selftest heldout                       # 211 held-out premises, library off
python -m smodel.selftest unseen                        # 40 premises of a family never trained on
python -m smodel.selftest geometric                     # 40 premises with blocks a*b^(k-1)
python -m smodel.selftest hard                          # 40 harder premises + 4 controls without a closed form
```

Premise file (one object or a list):

```json
[
 {"name": "two blocks", "blocks": ["k*(k+1)", "3*k+2"]},
 {"name": "totals only", "counts": [3, 11, 26, 50, 85, 133, 196, 276, 375, 495, 638, 806, 1001, 1225]}
]
```

- `blocks`: each block is the number of points it adds to layer k (k = 1, 2, …). The allowed symbols are k,
  integers, `+ - * ^` and parentheses (k may stand in an exponent, e.g. `3*2^(k-1)`). The block must not be negative
  for k = 1..14.
- `counts`: totals S(1)..S(14) only, with no formal premise. A proof is impossible, so the best status is LIKELY.

## Output: a ledger, not a list of suggestions

```
VERIFIED  two blocks with a cubic
          36 * S(n) = 9n^4 + 114n^3 + 207n^2 + 138n
          reader: block classes POLY 3, POLY 2
          blocks solved by: model, model
          evidence: Lean 4 kernel accepted (axiom check, no sorry); negative control (+1) rejected
          lean: .../smodel_3_....lean  sha256 ec852109...
          cost: 161 model samples, 0 enumeration lookups, 1.9 s
```

| Status | Meaning |
|---|---|
| VERIFIED | the Lean kernel accepted an induction proof of the claim (`#print axioms` shows no `sorryAx`), and the same claim + 1 was rejected |
| LIKELY | the claim fits the counts for n = 1..7 and held-out n = 8..14, but there is no proof |
| UNKNOWN | no form was found; the reason is stated |

## When the default route fails: boundary and switch

| Boundary (read from the layer counts) | Switch |
|---|---|
| dC: ratio > 9.5, or finite-difference order > 5 (beyond the class budget) | larger family budget (POLY ≤ 9, base ≤ 20) |
| dP: counts only, or the kernel rejected the proof | alternative proof shape; without a formal premise the status stays |
| dL: the ratio between layers keeps rising (super-exponential) | estimate S(n)/a(n) → 1 (LIKELY) |
| dR: anything else | classify log_b of the layer (LIKELY) |

The ledger line reads, e.g. `boundary: dC (polynomial degree above the budget: log-log slope 7.07); switch C: UNKNOWN -> VERIFIED`.

## Inside (one IPOD agent)

| Role | What it does |
|---|---|
| I | reads each block of a layer separately (the substrate shows the blocks) and classifies it by the smallest family that fits its counts on k = 1..7 exactly and predicts k = 8..14: POLY d (d ≤ 5), POLY d1 + b^k·POLY d2 (b = 2..9), or OTHER |
| P | POLY block: library of verified block forms → trained proposer (0.97M-parameter transformer, 128 samples) → class fit (the sum family the class implies, fitted exactly) → systematic enumeration with escalation → monomials. Other classes: library → class fit → enumeration of the grammar extended with ITER_MUL (power, invented earlier by the iterate meta-move) at exponent n |
| O | combines the block forms (least common multiple of the copies c), checks the whole against held-out counts, proves the whole in Lean, writes the ledger entry |
| D | adds block forms to `weights/library.json` only after a Lean-accepted whole (receipt-only memory) |

The grammar is n, numerals 1–9, +, ×, SQUARE and subtraction, which was invented earlier by an inverse meta-move;
non-polynomial blocks add ITER_MUL(b, n) = b^n.

## Measured

| Measurement | Result |
|---|---|
| 211 held-out premises, library off | 211 VERIFIED, 0 false (audit n = 0..30); routes: model 196, enumeration 46, monomials 15 premises |
| 40 premises of the unseen family (k+a)(k^2+b), library off | 40 VERIFIED, 0 false |
| 40 geometric premises (a*b^(k-1), alone or with a polynomial block) | 40 VERIFIED, 0 false |
| hard set: degree 4–5, a*k^d*b^(k-1), geometric + polynomial in one rule, two-block mixes | 40 VERIFIED, 0 false; controls k^k, (k+1)^k, k^k+k, 2^(k*k) UNKNOWN |
| cost on held-out with / without the class fit | 0 / 414 M enumeration lookups; 443 / 619 s |
| stuck set (36 stuck premises) | the diagnosis names a helping switch in 94 % (majority label 44 %); degree 6–8 / base 10–16: 18 / 20 VERIFIED; super-exponential: never VERIFIED |
| Whole-premise model alone (no blocks), two sampling seeds | 81 and 78 VERIFIED at about 237 samples (earlier model: 60 and 58) |
| Demo | 7 VERIFIED (incl. (k+2)(k²+3) by monomials and 2^(k−1) by ITER_MUL); the totals-only premise ends LIKELY |

## Mismatch ledger

Every refuted prediction is appended to `runs/mismatch.jsonl` with its evidence: proposer refuted (no candidate
passed the substrate), class fit refuted (held-out counts), kernel rejected, diagnosis mismatch (oracle).

| Environment run | Result |
|---|---|
| degree rule chosen on 80 generated cases | finite-difference order: 100 % on the environment and on a fresh stuck set (log-log slope 74 % / 97 %) |
| counts-only premises with the class fit | 20 / 20 LIKELY, all true to the hidden rule on n = 0..30 |
| proposer retrained on 153 kernel-closed mismatches | fresh 42 → 48 / 200; 125 fresh blocks have sums longer than the 44-token output; packaged proposer kept |

## Structures instead of instances (Phase 12)

`weights/structures.json` holds structures: a template (constants turned into slots), the variable slots, and one
parametric closed form proved in Lean for all slot values. A new block is matched by its layer counts, its slots are
solved, and the form is filled; the substrate and the kernel still check the result. Path name: `structure <template>`.

```
python -m smodel.structure g55     # compress receipts into structures (lossless + Lean theorem + negative control)
python -m smodel.structure g56     # matching + filling alone on the 200 fresh blocks
python -m smodel.structure g57     # a hidden family: mismatches until its structure forms, then matching
SMODEL_NO_STRUCT=1 python -m smodel solve ...   # without the structure route
```

| Measurement | Result |
|---|---|
| receipts → structures | 2,619 → 7 structures, 99.5 % covered, 925,922 → 40,912 bytes |
| fresh 200 blocks, matching alone | 200 / 200, 0 false (trained proposer alone: 42) |
| hidden family | structure formed after 11 mismatches; next 79 solved by matching |
| held-out with the structure route | 211 / 211 VERIFIED, 0 model samples, 234 s |

## Where the constants end (Phase 13)

- A slot stored as constant becomes a variable when receipts disagree with it (ledger kind `structure_H_violated`).
- Polynomial receipts are also grouped by meaning: the layer's coefficients are the slots (degrees 1..8 stored).
- A slot in an exponent splits the store by frame: `a*b^(k-1)` has one structure per base.

```
python -m smodel.structure g59 | g60 | g61   # constant -> variable; meaning structures; frame split
python -m smodel.structure rebuild           # rebuild weights/structures.json from every receipt
```

| Measurement | Result |
|---|---|
| constant -> variable | after 10 violations; next 46 / 46 by matching |
| degree 6-8 stuck premises, default route | 10 / 10 VERIFIED (needed the dC switch before) |
| unseen family without its template or receipts | 40 / 40 VERIFIED via the degree-3 meaning structure |
| fresh geometric blocks | 40 / 40 by matching (one structure per base 2..7) |

## Meaning across frames, and incubation (Phase 14)

- Meaning slots are the layer's integer coefficients on its frame's basis: k^i and k^j*b^(k-1) (`layer_coeffs`).
- The leading coefficient of degree 3..8 meaning structures became a variable after one non-monic receipt per degree.
- Receipts attach to Name and Meaning nodes; a node compresses when it holds enough receipts (`incubate`).

```
python -m smodel.structure g63 | g64 | g65   # leading coefficient; mixed frames; incubation
```

| Measurement | Result |
|---|---|
| non-monic stream (48) | 6 mismatches, then 42 / 42 by matching |
| mixed frames (degree 1..3 x base 2..5) | 12 / 12 stored; fresh 40 / 40 (20 / 20 in unseen written forms) |
| new frame, three written forms, no template named | 10 mismatches with Meaning nodes vs 33 with Name nodes only |
| store | 43 structures; run_all 18 / 18 in 229 s |

## Edges between frames (Phase 15)

- Meaning slots cover exponential parts with a polynomial factor (k^j*b^(k-1)).
- Edge structures: frames of one shape share one structure with the base b as a slot; `(b-1)*L*S(n)` is polynomial.
- The frame is read from the counts (`read_frame`): the smallest difference order that is geometric gives degree and base.
- Edge fits are checked for independent slots before Lean (ledger kind `structure_not_identifiable`).

```
python -m smodel.structure g67 | g68 | g68b   # k^j*b^k frames; edges; identifiability + environment
python -m smodel.structure rebuild            # now also builds the edge structures
```

| Measurement | Result |
|---|---|
| frames with k^j*b^(k-1) | 12 / 12 stored; fresh 40 / 40 |
| fresh bases 7..16 never in receipts (27 OTHER for the class reader) | 40 / 40 by edge structures |
| stuck base 10-16, default route | 10 / 10 VERIFIED |
| store | 73 structures (4 edges); run_all 18 / 18 in 279 s |

## Composition by linearity (Phase 16)

- The frame is read as the roots of the layer's minimal linear recurrence (`read_recurrence`, Berlekamp-Massey, 40 values, order <= 16).
- Each part (polynomial, b^k·POLY d2) is filled into a stored structure; the closed forms are added (`match_compose`).
- No recurrence -> the layer is named outside the language (ledger kind `outside_language`).

```
python -m smodel.structure g70 [fresh] | g71   # composition; outside the language
```

| Measurement | Result |
|---|---|
| fresh composite blocks (degree 4..8 + one or two exponential parts, bases 2..16) | 40 / 40, each accepted by Lean as an instance |
| super-exponential named outside / in-language named outside | 10 / 10 / 0 of 271 |
| store | 87 structures (6 edges); every selftest block by structure; run_all 18 / 18 in 287 s |
