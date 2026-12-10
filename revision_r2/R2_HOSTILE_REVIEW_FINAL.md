# R2 Hostile Review (Independent Final Pre-Submission Audit)

## 1. Scientific & Methodological Verdict
- **Core Question**: Does deliberate spatial grading retain a meaningful advantage when nominally uniform and graded roofs face identical natural within-roof spatial variability?
- **Independent Audit Confirmation**: Raw Parquet recomputation (`190,517` rows; `571,551` winters) confirms **Outcome B (Nuanced / Partially Robust)** and Branch B gate **NOT TRIGGERED** under the exact frozen rule (`C1 = False`, `C2 = False`, `C3 = True`).
- **Critical Nuances Enforced**:
  1. **S0 vs S5 uniform `L_max`-band distinction**: `47.0%` of feasible uniform designs already enter the `L_max`-only band under homogeneous S0 via large episodic slides (`46.7%` under `S5_combined_mid`). The manuscript no longer implies natural variability newly creates intermediate `L_max` states absent in all homogeneous uniform designs; instead it cleanly separates `L_max`-only occupancy from joint low-release control (`0/13,200`, `P_int = 0.000` across S0–S8, exact 95% upper bound `0.030`/design).
  2. **Denominator reconciliation**: `211` R1 nondominated designs = `26` uniform unique front pairs + `185` unique graded nondominated designs; `68` raw nominal intermediate graded designs = `65` shedding intermediate designs + `3` full-retention boundary ties (`L_max = 6416.968`, `S = 0`); `26` = unique graded objective pairs in the gap.
  3. **No fictitious single best design**: Min median (`28.7` vs `185.0 kg m-1`) and min Q95 (`202.2` vs `393.4 kg m-1`) are explicitly attributed to their respective distinct designs (`5x12d0;6x4d0;6x2d0;3x5d0;4x17d0` vs `3x10d0;...;3x20d0`; uniform `24x41d1` vs `24x32d1`), with Wilson 95% CIs and selection-bias caveats.
  4. **Numerical Exception Gate passed with transparent residual caveat**: Held-out `N = 20` paired check shows `100%` timestep (`0.25 h`) classification agreement and `90%–100%` grid (`48` cells) classification agreement (`P_int = 0.65 / 0.60` graded vs `0.00` uniform at both 24 and 48 cells), while transparently reporting `5.6%–12.3%` median point-wise `S_event,max` sensitivity near discrete failure thresholds (no claim of full point-wise spatial grid convergence).

## 2. Residual Nonfatal Limitations & Open Author Action
1. **Unconfirmed Editorial Manager R1 DOCX baseline**: `manuscript_R2_tracked_FINAL.docx` is diffed against `manuscript_R1_author_year_citations_ONLY.docx` (`SHA-256: 6262bd79...`). Because Reviewer 1 cited Section 3.5 for Roof length and quoted an obsolete Section 3.8 knee phrase absent from `manuscript_R1_author_year_citations_ONLY.docx`, the author must confirm whether `manuscript_R1_author_year_citations_ONLY.docx` was the exact Editorial Manager R1 upload (or supply the exact uploaded file to re-generate the tracked diff).
2. **Public `main` branch**: Intentionally untouched until author review/merge of the R2 PR (`public-main` reproducibility gate marked PENDING MERGE).
3. **Physical modeling scope**: Exploratory stationary spatial covariance, 1D strip without 3D wind drift or slab fragmentation, 4 m / 12 m transfer rather than re-optimization, and no full-scale roof experiments — all explicitly stated in Abstract, Methods, Discussion, Limitations, Conclusions, and Response Matrix.

## 3. Final Verdict
**CONDITIONAL READY** — Scientific, numerical, response-completeness, and formatting gates pass; final submission awaits author confirmation of the exact submitted R1 DOCX baseline (for tracked diff), single-author declarations, and PR merge to `main`.
