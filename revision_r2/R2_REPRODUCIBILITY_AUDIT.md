# R2 Reproducibility Audit (Fresh Clean-Clone Verified)

## 1. Repository & Commit Provenance
- **Public repository**: `https://github.com/bougtoir/functionally-graded-roof-snow-management`
- **Candidate branch / PR**: `devin/1796800107-crst-r2-revision` ([PR #3](https://github.com/bougtoir/functionally-graded-roof-snow-management/pull/3), base `main`, open, **NOT YET MERGED to `main`**; branched from R1 frozen commit `9f6bb5a`)
- **Fixed computation commit (cited in manuscript Data & code availability)**: `575debca912b07a956b815e5eef00aafb9741c76` (`https://github.com/bougtoir/functionally-graded-roof-snow-management/tree/575debca912b07a956b815e5eef00aafb9741c76`) — contains all simulation code, frozen specifications, public raw-data snapshots, raw simulation Parquets, Branch B sensitivity outputs, and result tables.
- **Fresh clean-clone verified commit (including final manuscript-builder sync)**: `2f9c932182f031b69d2737645bbfbd3bf7a83a9d`
- **No external archive/DOI**: No Zenodo or external repository DOI has been minted yet; none is claimed.
- **Public vs private input boundary**:
  - **Publicly reproducible from the fixed commit alone**: All R1/R2 simulation code, frozen specifications (`revision_r2/R2_SPATIAL_VARIABILITY_FREEZE.yaml`, `revision_r2/R2_SPATIAL_VARIABILITY_ANALYSIS_PLAN.md`, `revision_r2/R2_BRANCH_B_SENSITIVITY_SPEC.yaml`), raw simulation Parquets, analysis scripts (`scripts/r2_analyze_spatial.py`, `scripts/r2_c2_provenance_audit.py`, `scripts/r2_branch_b_sensitivity.py`), figure scripts (`scripts/r2_figures.py`), and all 61 automated tests.
  - **Private / excluded from public Git** (`private/` gitignored): Confidential peer-review comments (`reviewers comments new.docx`), reviewer response builder (`private/r2_deliverables/r2_build_responses.py`), unconfirmed R1 baseline DOCX (`manuscript_R1_author_year_citations_ONLY.docx`), and compiled R2 DOCX/ZIP submission deliverables.

## 2. Fresh Clean-Clone Verification Log (2026-12-11, Commit `2f9c932182f031b69d2737645bbfbd3bf7a83a9d`)
- Cloned `devin/1796800107-crst-r2-revision` at `2f9c932182f031b69d2737645bbfbd3bf7a83a9d` into a fresh `/tmp/r2_final_sub_clean_clone` directory with zero `private/` files.
- Commands executed (zero-recomputation reproduction path from committed public raw Parquets):
  1. `pytest -q` -> **61 passed** (0 failures, including 11 metric/gate tests, 10 spatial tests, and C-kernel equivalence test).
  2. `python scripts/r2_analyze_spatial.py` -> completed cleanly.
  3. `python scripts/r2_c2_provenance_audit.py` -> completed cleanly.
  4. `python scripts/r2_figures.py` -> regenerated all 36 figure files in `figures/r2/{png,tiff,vector}/` cleanly.
  5. `git diff --stat -- '*.csv' '*.json' '*.md'` -> **0 diffs** (exact byte-level deterministic reproduction of all derived CSV/JSON/MD tables and audits).
- Linter: `ruff check src tests scripts/r2_build_manuscript.py` -> **All checks passed!**.

## 3. Verified Public Input & Binary Artifact SHA-256 Checksums
| File | SHA-256 |
|---|---|
| `results/r2/R2_SPATIAL_VARIABILITY_RAW_RESULTS.parquet` | `c7199e02a93f615171ae4c8e273ea5e17bd77969ab581f4db5cecb5c26b280a6` |
| `results/r2/branch_b_sensitivity/branch_b_heldout_raw.parquet` | `90538b642f75763fac1211faf2ba835edb551dbb09a1fb91e0f936aaa2614ea6` |
| `results/r2/branch_b_sensitivity/branch_b_sensitivity_summary.json` | `8222124a6c322c24fdeb1709da2c29d36b7d5eccf9a04b7b09e7dad16c57da5e` |
| `revision_r2/R2_SPATIAL_VARIABILITY_FREEZE.yaml` | `4ecd236dc06de9e544f1d1090b1d1ba1014d7fb57a3a4ad237a8f4c31d7a658f` |
| `revision_r2/R2_BRANCH_B_SENSITIVITY_SPEC.yaml` | `7cad0669a9222245d6f2d2fc860aece8967d883a6226e6c98f85374ed2692c6f` |

## 4. Two Reproduction Paths
- **Path A — Zero-recomputation verification (from committed public raw Parquets; ~30 s)**:
  ```bash
  PYTHONPATH=src python -m pytest -q
  PYTHONPATH=src python scripts/r2_analyze_spatial.py
  PYTHONPATH=src python scripts/r2_c2_provenance_audit.py
  PYTHONPATH=src python scripts/r2_figures.py
  ```
- **Path B — Full from-scratch simulation re-run (~5 min total on 2 workers)**:
  ```bash
  PYTHONPATH=src python scripts/r2_verify_spatial.py
  PYTHONPATH=src python scripts/r2_spatial_experiment.py --production --workers 2
  PYTHONPATH=src python scripts/r2_branch_b_sensitivity.py --workers 2
  ```
  followed by Path A.

## 5. Post-Merge Author Verification Command (after merging PR #3 onto `main`)
```bash
git clone https://github.com/bougtoir/functionally-graded-roof-snow-management.git /tmp/verify_main && cd /tmp/verify_main && git checkout main && PYTHONPATH=src python -m pytest -q && PYTHONPATH=src python scripts/r2_analyze_spatial.py && PYTHONPATH=src python scripts/r2_c2_provenance_audit.py && git diff --stat -- '*.csv' '*.json' '*.md'
```

## 6. Frozen R1 Integrity
No frozen R1 result files (`results/r1/*`), R1 optimization checkpoints, or R1 figures (`figures/r1/*`) were modified or overwritten.
