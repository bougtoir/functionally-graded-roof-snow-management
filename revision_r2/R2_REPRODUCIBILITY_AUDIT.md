# R2 Reproducibility Audit

## 1. Environment & Verification
- Repository: `bougtoir/functionally-graded-roof-snow-management`
- Branch: `devin/1796800107-crst-r2-revision` (branched from R1 frozen commit `9f6bb5a`)
- Python: `.venv/bin/python` (Python 3.11) with `pyarrow 26.0.1`, `numpy`, `pandas`, `matplotlib`, `python-docx`, `pyyaml`, `pytest`, `ruff`
- Optional C accelerator: `src/graded_roof/_sim_v2_fast.c` compiled automatically via `gcc -O3 -shared -fPIC -lm` (falls back transparently to pure-Python `simulate_v2` if no compiler is present; verified to `< 1.82e-12 kg m-1`).
- Automated tests: `PYTHONPATH=src ./.venv/bin/python -m pytest -q` -> **50 passed** (including all 10 Phase 7 spatial tests + C-kernel exact equivalence test).
- Linter: `./.venv/bin/python -m ruff check` on all R2-touched files -> **All checks passed**.

## 2. Exact Reproduction Commands
1. **Run unit & spatial verification tests**:
   ```bash
   PYTHONPATH=src ./.venv/bin/python -m pytest -q
   ```
2. **Run targeted resolution verification under spatial heterogeneity**:
   ```bash
   PYTHONPATH=src ./.venv/bin/python scripts/r2_verify_spatial.py
   ```
3. **Run full 12-scenario paired spatial variability factorial (master seed `20261209`)**:
   ```bash
   PYTHONPATH=src ./.venv/bin/python scripts/r2_spatial_experiment.py --production --workers 2
   ```
   - Verified runtime: `236.8 s` (`190,517` rows, `571,551` winter simulations, scenario checkpoints in `results/r2/checkpoints/*.parquet`).
4. **Run gap analysis, Branch A/B gate, and Outcome A–D classification**:
   ```bash
   PYTHONPATH=src ./.venv/bin/python scripts/r2_analyze_spatial.py
   ```
5. **Generate all R2 publication figures (1000 dpi PNG, RGB LZW TIFF, PDF, SVG)**:
   ```bash
   PYTHONPATH=src ./.venv/bin/python scripts/r2_figures.py
   ```
6. **Build R2 clean/tracked manuscript, Highlights, and Cover Letter** (written to gitignored `private/r2_deliverables/`):
   ```bash
   PYTHONPATH=src ./.venv/bin/python scripts/r2_build_manuscript.py
   ```

## 3. Frozen R1 Integrity
No frozen R1 result files (`results/r1/*`), R1 optimization checkpoints, or R1 figures (`figures/r1/*`) were modified or overwritten.
