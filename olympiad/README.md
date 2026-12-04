# Lean proof search and Phase 19

This pipeline retrieves and instantiates proof candidates; it does not train a model. Lean checks the supplied
formal statement. Parser and axiom checks reject admitted proofs; resource failures return UNKNOWN.

The current outcomes, denominators and limitations are in the [architecture review](../paper/Architecture_and_Evidence.md).
The repaired comparison is G82 PASS, G85 FAIL, G86 FAIL; the seed80 confirmation is INCONCLUSIVE.

## Offline tests

Install `requirements-research.txt` from the repository root. The safety and contract suites require no corpus,
no Modal credentials and no cloud job. Remote calls in the contract suite are mocked.

```sh
python -m unittest discover -s olympiad -p test_lean_safety.py -v
python -m unittest discover -s tests -p test_architecture_contracts.py -v
```

## Local Lean environment

`lean/lean-toolchain` pins Lean 4.34.0-rc1. `lean/lakefile.toml` and `lean/lake-manifest.json` pin Mathlib and its dependencies.
Install Lean through elan and make `lean` and `lake` available on PATH; alternatively set `LEAN_BIN` to their directory.
From `olympiad/lean`, use `lake update` and `lake exe cache get` to prepare the dependencies, preserving the pinned revision.
The checker selects the local backend unless `LEAN_BACKEND=modal` is set.

The optional Linux guard uses process-group RSS, address-space, wall-time and output bounds. Its process behavior is
covered by archived Linux canaries; the offline tests do not reproduce those canaries. Local Lean/Mathlib runs require
substantial free memory. Exact requirements depend on the theorem and environment.

## Data availability

Downloaded corpora and benchmark checkouts are intentionally excluded. To use the corpus builder, obtain the source
data under its upstream terms and prepare these paths:

| Path under `olympiad/data/` | Source / expected content |
|---|---|
| `goedel_wb_proofs.parquet` | `Goedel-LM/Lean-workbook-proofs`; rows containing `problem_id`, `full_proof`. |
| `deepseek_prover_v1.jsonl` | `deepseek-ai/DeepSeek-Prover-V1`; records with `name`, `header`, `formal_statement`, `formal_proof`. |
| `minif2f/MiniF2F/` | Lean 4 miniF2F benchmark checkout with `Test` and `Valid` statements. |
| `putnambench/lean4/src/` | PutnamBench Lean 4 statements. |
| `numina_lean.parquet` | Optional NuminaMath-LEAN input for `corpus_numina.py`. |

The included builders define the exact expected schemas. Source datasets are not redistributed or relicensed by this
repository. Dataset revisions and overlap filtering matter: removing verbatim duplicates does not prove absence of
semantic contamination. The old corpus split contained 45,803 training and 11,450 held-out records.

`python olympiad/corpus.py` creates the base records and split under ignored `olympiad/runs/`.
Phase 19 consumes those records and optional receipts/conditions; inspect `p19.main` for its explicit arguments.
The published aggregate comparison is an author-audited record, not enough input for a full replay.

## Optional cloud backend

`modal_lean.py` and `modal_driver.py` define the checking worker and experiment driver. Deployment requires your own
Modal account, credentials configured outside the repository, and the data expected by the driver image. No credentials,
account-specific call IDs, live deployment configuration or raw run logs are included. App/volume names in the source
are reproducible defaults, not account credentials.

Do not interpret a successful driver exit as a complete experiment: inspect terminal exceptions, expected round count
and the final result artifact. The event loop catches some failures into logs. A partial run remains INCONCLUSIVE.

## Publication source adjustment

The published checker resolves Lean binaries from PATH or `LEAN_BIN`. This replaces the reviewed machine-specific
path; `g73.py` uses the same resolver. The [source manifest](../docs/evidence/review/source_provenance.json) records both
reviewed and published SHA256 values. Some files also differ only in newline encoding; the manifest identifies these
separately. Algorithmic measurements refer to the reviewed frozen source.
