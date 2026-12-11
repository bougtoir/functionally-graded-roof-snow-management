# R2 Reproducibility Audit (Clean-Clone Closeout Verified)

## 1. Repository & Branch Status
- **Public repository**: `https://github.com/bougtoir/functionally-graded-roof-snow-management`
- **Candidate branch / PR**: `devin/1796800107-crst-r2-revision` ([PR #3](https://github.com/bougtoir/functionally-graded-roof-snow-management/pull/3), open, **NOT YET MERGED to `main`**; branched from R1 frozen commit `9f6bb5a`)
- **Clean-clone verified candidate commit**: `575debca912b07a956b815e5eef00aafb9741c76`
- **Public vs private input boundary**:
  - **Publicly reproducible from the repository alone**: All R1/R2 simulation code, frozen specifications (`revision_r2/R2_SPATIAL_VARIABILITY_FREEZE.yaml`, `revision_r2/R2_SPATIAL_VARIABILITY_ANALYSIS_PLAN.md`, `revision_r2/R2_BRANCH_B_SENSITIVITY_SPEC.yaml`), raw simulation Parquets, analysis scripts (`scripts/r2_analyze_spatial.py`, `scripts/r2_c2_provenance_audit.py`, `scripts/r2_branch_b_sensitivity.py`), figure scripts (`scripts/r2_figures.py`), and all 61 automated tests.
  - **Private / excluded from public Git** (`private/` gitignored): Confidential peer-review comments (`reviewers comments new.docx`), reviewer response builder (`private/r2_deliverables/r2_build_responses.py`), unconfirmed R1 baseline DOCX (`manuscript_R1_author_year_citations_ONLY.docx`), and compiled DOCX/ZIP submission deliverables.

## 2. Clean-Clone Verification Log (2026-12-11)
- Cloned `devin/1796800107-crst-r2-revision` at `575debca912b07a956b815e5eef00aafb9741c76` into a fresh directory with zero `private/` files.
- Commands executed:
  1. `pytest -q` -> **61 passed** (0 failures, including 11 metric/gate tests, 10 spatial tests, and C-kernel equivalence test).
  2. `python scripts/r2_analyze_spatial.py` -> completed cleanly.
  3. `python scripts/r2_c2_provenance_audit.py` -> completed cleanly.
  4. `git status --short && git diff --stat` -> **0 diffs** (exact byte-level deterministic reproduction of all derived CSV/JSON/MD outputs).
- Linter: `ruff check src tests scripts/r2_analyze_spatial.py scripts/r2_c2_provenance_audit.py scripts/r2_branch_b_sensitivity.py scripts/r2_build_manuscript.py` -> **All checks passed!**.

## 3. Verified Public Input SHA-256 Checksums
| File | SHA-256 |
|---|---|
| `results/r2/R2_SPATIAL_VARIABILITY_RAW_RESULTS.parquet` | `c7199e02a93f615171ae4c8e273ea5e17bd77969ab581f4db5cecb5c26b280a6` |
| `results/r2/branch_b_sensitivity/branch_b_heldout_raw.parquet` | `90538b642f75763fac1211faf2ba835edb551dbb09a1fb91e0f936aaa2614ea6` |
| `revision_r2/R2_SPATIAL_VARIABILITY_FREEZE.yaml` | `4ecd236dc06de9e544f1d1090b1d1ba1014d7fb57a3a4ad237a8f4c31d7a658f` |
| `revision_r2/R2_BRANCH_B_SENSITIVITY_SPEC.yaml` | `7cad0669a9222245d6f2d2fc860aece8967d883a6226e6c98f85374ed2692c6f` |

## 4. Exact Reproduction Commands
1. `PYTHONPATH=src python -m pytest -q` (61 tests)
2. `PYTHONPATH=src python scripts/r2_verify_spatial.py`
3. `PYTHONPATH=src python scripts/r2_spatial_experiment.py --production --workers 2` (`236.8 s`, `190,517` rows, `571,551` winter simulations)
4. `PYTHONPATH=src python scripts/r2_analyze_spatial.py`
5. `PYTHONPATH=src python scripts/r2_c2_provenance_audit.py`
6. `PYTHONPATH=src python scripts/r2_branch_b_sensitivity.py --workers 2` (`37.5 s`, post-hoc bounded stochastic sensitivity)
7. `PYTHONPATH=src python scripts/r2_figures.py`

## 5. Frozen R1 Integrity
No frozen R1 result files (`results/r1/*`), R1 optimization checkpoints, or R1 figures (`figures/r1/*`) were modified or overwritten.
