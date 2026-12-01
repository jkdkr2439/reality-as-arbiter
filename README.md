# Reality as Arbiter

**A grounded input–process–output–data architecture for learning agents and mathematical discovery.**

Kevin T. N. — Epistemologist

Every component is an input–process–output–data (IPOD) node with its own feedback path. Truth is decided only by an
external reality: a measurable substrate for empirical claims, and the Lean 4 proof kernel for mathematical claims.
Learned components may propose; they never accept. The architecture was built against a chain of 72 goals whose
acceptance criteria were written down before any test was run; when a test failed, the route changed and the goal did
not.

- Paper: [`paper/Reality_as_Arbiter.pdf`](paper/Reality_as_Arbiter.pdf) · source [`paper/Reality_as_Arbiter.md`](paper/Reality_as_Arbiter.md)
- Research log (every goal, criterion, failure and route change): [`docs/research_log.md`](docs/research_log.md)

![Architecture](paper/fig/fig1_architecture.png)

## Results at a glance

| Measurement | Result |
|---|---|
| held-out premises (211), library off | 211 VERIFIED, 0 false; every block solved by a stored structure, 0 model samples |
| unseen family (40), geometric (40), hard (40 + 4 controls) | 40, 40, 40 VERIFIED; controls UNKNOWN; 0 false |
| fresh blocks, structure matching alone | 200 / 200 (trained proposer alone: 42) |
| composite layers never seen as a whole (degree 4–8 + 1–2 exponential parts, bases 2–16) | 40 / 40 by composition, each accepted by Lean |
| super-exponential layers (k^k, 2^(k²)) | named outside the language 10 / 10; no in-language block named |
| structure store | 87 structures, each one parametric Lean theorem for all slot values |
| regression (`run_all.py`) | 18 / 18 jobs pass |

## The model

The proposer inside the process node is a small encoder–decoder Transformer trained from scratch (PyTorch,
`architecture/p5_model.py`): 969,933 parameters, width 128, 2 encoder and 2 decoder layers, 4 heads. Its input is the
substrate's layer readings (numeric features, not text); its output is a token sequence for a closed form (a
coefficient c and an expression e with c·S(n) = e). It is not a language model and is never trusted: every candidate
is checked on held-out counts, proved in Lean with a negative control, and audited. Since Part X most blocks are solved
by the structure store (matching by the layer's meaning, then filling slots) before the proposer is called.

## Layout

| Path | Contents |
|---|---|
| `smodel/` | the packaged model: engine, class reader, structure store, boundary diagnosis, selftests; `weights/` (proposer, block library, structure store) |
| `architecture/` | the goal experiments G1–G38 (decision and display, theorem society, operator invention, trained proposer, structural simulator, decomposition) with their result JSON |
| `ipod/`, `ipod_g11.py`, `ipod_g12.py`, `substrate.py` | the IPOD node package and its worlds |
| `principle-dna/`, `r2*.py`, `r3*.py`, `arms.py`, `results/` | early rounds that preceded the goal chain |
| `paper/` | the paper (Markdown + PDF), `figures.py`, `build.py` |
| `docs/` | research log, plan and specification |
| `data/` | where the two public real-data sets go (not redistributed; see `data/README.md`) |

## Reproduce

Requirements: Python 3.12, `pip install -r requirements.txt`, and Lean 4 (tested with `v4.34.0-rc1`; the `grind`
tactic is used). Point the code at Lean if it is not on `PATH`:

```
set LEAN_PATH=C:\path\to\lean.exe          # Windows
export LEAN_PATH=/path/to/lean             # Linux / macOS
```

Then:

```
python run_all.py                          # 18 acceptance jobs, about 5 minutes, exits non-zero on any failure
python -m smodel demo                      # the packaged model on 8 example premises
python -m smodel solve premises.json       # your own premises (see smodel/README.md)
python -m smodel.selftest heldout          # 211 held-out premises
python -m smodel.structure g70 fresh       # composition on 40 fresh composite blocks
python paper/figures.py && python paper/build.py   # figures and PDF (PDF needs Chrome or Edge)
```

Each phase's experiments are listed with their commands in `smodel/README.md` and `docs/research_log.md`. Result
files carry the SHA-256 of every Lean file they rely on.

## License

- **Code, model weights and data files** (everything outside `paper/` and `docs/`): [PolyForm Noncommercial 1.0.0](LICENSE).
  Free for research, teaching, personal and other noncommercial use.
- **Paper, figures and documentation** (`paper/`, `docs/`): [CC BY-NC 4.0](paper/LICENSE). Share and adapt with
  attribution, for noncommercial purposes.
- **Commercial use** of any part requires a separate license from the author: **jkdkr2439@gmail.com**.
- `ipod/wur_cache.json` is derived from the Wageningen data set (CC BY-NC 4.0); see `data/README.md`.

## Citation

```
Kevin T. N. Reality as Arbiter: A Grounded Input–Process–Output–Data Architecture for Learning Agents and
Mathematical Discovery. 2026.
```
