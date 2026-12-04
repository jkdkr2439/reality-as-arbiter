# Reality as Arbiter

**Grounded learning and mathematical discovery, with external verification.**

Kevin T. N. — Epistemologist

Learned components propose; an external checker determines acceptance. The implementation contains three related
research pipelines: IPOD observation tasks, a finite-sum solver with a trained proposer and reusable structures,
and an untrained retrieval-based Lean proof-search system. They are not one integrated autonomous service.

## Read the research

- **Current architecture and evidence review (4 December 2026):** [PDF](paper/Architecture_and_Evidence.pdf) · [Markdown](paper/Architecture_and_Evidence.md).
- **Foundational paper, through G72:** [PDF](paper/Reality_as_Arbiter.pdf) · [Markdown](paper/Reality_as_Arbiter.md). This is the earlier research snapshot, not the current Phase 19 result.
- [Evidence and reproduction limits](docs/evidence/README.md) · [historical research log](docs/research_log.md).

![Implemented pipelines and their acceptance boundaries](paper/fig/review/system_map.png)

## Current results and limits

| Measurement | Observed result | Interpretation |
|---|---|---|
| G82, reconstructed residual statements | 4,710 / 4,870 = 96.7146% | PASS against 95%; elaboration validity, not proof of every statement. |
| G85, growth comparison | 416 / 500 versus 413 / 500 fixed | FAIL: +3 solves, below the required +5. |
| G86, condition filtering | 35,121 versus 35,759 candidate attempts; both solve 416 / 500 | FAIL: 1.7842% saved, below the required 20%. |
| New seed 80 | Four of five rounds completed; last completed round 405 / 500 | INCONCLUSIVE. No final five-round score; 34 roots overlap the earlier cohort. |
| Historical regression rerun for the review | 18 / 18 jobs pass | Software regression scope; does not override failed research criteria. |
| Offline safety and architecture contracts | 6 + 12 tests pass in the review | Parser, receipt gates, UNKNOWN handling, cache and timeout contracts. |

The three complete comparators use the same 500 roots and checking policy. The old transfer artifacts were reused;
this comparison does not isolate the causal effect of cross-run transfer. Resource errors are UNKNOWN, not
mathematical counterexamples. Kernel acceptance is relative to the supplied formal statement and its assumptions.
No claim of novel mathematics or broad generalization is made.

## Earlier finite-sum results

The foundational study reports 211 / 211 held-out premises solved with the block library disabled, 200 / 200 fresh
blocks solved by structure matching, and 40 / 40 fresh compositions accepted by Lean. These are bounded generated
families, not unrestricted competition mathematics. The historical structure store contains 87 parametric structures.
See the foundational paper for controls, failed routes and the scope of each result.

The finite-sum proposer is an encoder-decoder Transformer trained from scratch: 969,933 parameters, width 128,
two encoder and two decoder layers, four heads. It proposes closed forms from numeric layer readings. The Olympiad
pipeline uses retrieval, proof templates and checked residuals; it does not train that model on competition proofs.

## Repository layout

| Path | Contents |
|---|---|
| `ipod/`, `substrate.py` | Input, process, output and data nodes; observation worlds. |
| `smodel/` | Finite-sum solver, structure store, weights and selftests. |
| `architecture/` | Earlier experiments, trained proposer and historical result files. |
| `olympiad/` | Lean checking, residual reconstruction, retrieval, Phase 19 loop and dependency lock. |
| `tests/` | Offline architecture contracts; remote calls are mocked. |
| `paper/` | Current review, foundational paper, figure sources and PDF builders. |
| `docs/evidence/` | Aggregate results, environments, source hashes and availability notes. |
| `tools/check_publication.py` | Packaged evidence arithmetic, link, syntax and privacy-pattern checks. |
| `principle-dna/`, `results/`, `r2*.py`, `r3*.py` | Earlier research rounds and retained measurements. |

## Reproduce

Use Python 3.12. Install the base dependencies with `python -m pip install -r requirements.txt`.
For the Olympiad code and offline contract tests, also install `requirements-research.txt`.
Lean experiments use Lean 4.34.0-rc1; the Olympiad Mathlib revision is pinned in `olympiad/lean/`.
Place Lean on PATH. Optional overrides are `LEAN_PATH` (finite-sum executable) and `LEAN_BIN` (Olympiad binary directory).

```sh
python -m unittest discover -s olympiad -p test_lean_safety.py -v
python -m unittest discover -s tests -p test_architecture_contracts.py -v
python -m smodel demo
```

Run `python run_all.py` in a disposable checkout: it writes result files and may update learned stores.
The 18-job historical timing depends on machine, cache and scheduling. The review rerun was sequential.

See [Olympiad setup](olympiad/README.md) for corpus preparation and optional cloud execution. This release does not
bundle downloaded proof corpora or raw Phase 19 event logs; the full cloud comparison cannot be replayed from the
aggregate JSON alone. An event hash is a provenance identifier, not a replacement for the event stream.

## Build and check the documents

Install `requirements-publication.txt`, then:

```sh
python paper/build_review.py
python tools/check_publication.py
```

The current review builder uses ReportLab and the Cambria fonts supplied with Windows; Consolas is used for code.
It writes the paper PDF and vector PDF/SVG figures with PNG previews; page previews and validation records go under
ignored `tmp/`. See the [figure design and editable sources](docs/figure_design.md).
The foundational paper retains its original build path: `python paper/figures.py` followed by `python paper/build.py`
(the latter uses Chrome or Edge). Building either document does not launch experiments.

## License

- **Code, model weights and data files** outside `paper/` and `docs/`: [PolyForm Noncommercial 1.0.0](LICENSE).
- **Paper, figures and documentation** in `paper/` and `docs/`: [CC BY-NC 4.0](paper/LICENSE).
- Commercial use requires a separate license from the author: **jkdkr2439@gmail.com**.
- Third-party datasets retain their upstream terms. See [data notes](data/README.md) and [Olympiad setup](olympiad/README.md).

## Citation

Kevin T. N. *Reality as Arbiter: A Grounded Input–Process–Output–Data Architecture for Learning Agents and
Mathematical Discovery.* 2026. Current architecture and evidence review: 4 December 2026.
