# R2 Final Handoff (C2 Gate Closeout & Submission Package Finalized)

- **Manuscript**: `CRST-D-26-01129` (*Cold Regions Science and Technology*, Round 2 Revision)
- **Branch / PR**: `devin/1796800107-crst-r2-revision` ([PR #3](https://github.com/bougtoir/functionally-graded-roof-snow-management/pull/3), open, not merged)

## 0. Separated Closeout Status (**READY FOR AUTHOR SUBMISSION**)
- **Scientific open points (including C2 provenance & Branch B sensitivity)**: **PASS**
- **Public repository reproducibility (fresh clean-clone verified at `2f9c932` / fixed computation commit `575debc`)**: **PASS (CANDIDATE BRANCH; NOT YET MERGED TO `main`)**
- **Tracked-change DOCX baseline**: **CONFIRMED BY AUTHOR (LOCAL DIFF WORKFLOW)** — author confirmed using the previous R1 version (`manuscript_R1_author_year_citations_ONLY.docx`, `SHA-256: 6262bd7917dac79bfc8eb04afca8450453de7c42e31eabe618f5ad9a94767441`) and will generate the tracked diff locally. Clean R2 manuscript (`manuscript_R2_clean_FINAL.docx`) is in `01_submission/`; an optional reference tracked DOCX (`196` `<w:ins>`, `163` `<w:del>`, `0` accepted-text mismatches) is kept under `02_internal_audit/reference_tracked/`.
- **Author declarations (affiliation, funding, COI, AI disclosure, submission date)**: **AUTHOR FINAL CHECK** — existing confirmed declarations preserved; cover letter date left as `[Submission Date — December 2026]` for author adjustment on submission day.

## 1. C2 Provenance Audit & Conservative Bounded Branch B Sensitivity (Closeout)
- **Pre-result C2 provenance classification**: **`INDETERMINATE_FROM_PRE_RESULT_RECORDS`（当時の情報では確定不能）** (`revision_r2/C2_PROVENANCE_AND_DECISION.md`, `results/r2/C2_REFERENCE_SET_COMPARISON.csv`).
  - `R2_SPATIAL_VARIABILITY_FREEZE.yaml`, `R2_SPATIAL_VARIABILITY_ANALYSIS_PLAN.md`, `scripts/r2_analyze_spatial.py`, and `results/r2/R2_SPATIAL_VARIABILITY_RAW_RESULTS.parquet` were committed together in `974fba3` (`2026-12-09 07:51:25 UTC`). Neither the YAML nor the plan explicitly defined whether C2 meant the 25-design R1 nondominated uniform shedding front, the 26-design S0 low-retention set (`L_max <= gap_lo`), or all 88 S0 active-shedding uniform designs (`total_shed > 1.0`).
  - C3 direct `'retaining-segment release'` is **UNOBSERVED** in `simulate_v2` outputs; eave-level `S_event,max > 91.86 kg m-1` is an un-prespecified proxy (`65/65 = 100.0%`, sensitivity `65/68 = 95.59%`).
- **Dual C2 evaluation (using raw Parquet, unrounded)**:
  - **25-design R1 front / 26-design S0 low-retention**: `min uniform Q95 = 1367.78 kg m-1` (`24x20d0`) -> `877.70 > 1367.78` is **False** -> `(C1 OR C2) AND C3 = False` (under eave proxy; also False regardless of C3).
  - **88-design S0 all active-shedding**: `min uniform Q95 = 393.43 kg m-1` (`24x32d1`) -> `877.70 > 393.43` is **True** -> `(C1 OR C2) AND C3 = True` under eave proxy (indeterminate if direct C3 unobserved).
- **Conservative post-hoc bounded Branch B sensitivity** (`revision_r2/R2_BRANCH_B_SENSITIVITY_SPEC.yaml`, `revision_r2/R2_BRANCH_B_SENSITIVITY_REPORT.md`):
  - Fixed before search; equal budget (`24 pop x 15 gen`) across `geometry`, `surface`, `joint` minimizing `Q95 L_max` and `Q95 S_event,max` over 16 common random fields under `S5_combined_mid`; evaluated on **100 independent unseen paired realizations** alongside all 132 uniform designs.
  - Exhaustive uniform held-out: **`0/13,200`** strict joint (`max P_int = 0.000`, `min S_Q95 = 334.4 kg m-1` for `24x33d1`).
  - Bounded stochastic graded held-out: **3/35** discovered intermediate graded designs achieved `S_Q95 <= 91.9 kg m-1` (best: `5x13d1;4x13d2;8x13d1;4x13d2;3x13d0`, `P_int = 0.990`, `S_med = 24.8 kg m-1`, `S_Q95 = 39.3 kg m-1`, Q95 HV delta `+0.0094`). Reported explicitly as a post-hoc heuristic sensitivity (does not claim exhaustive true Pareto coverage).

## 2. Preserved Fixed-Design R2 Results (`S5_combined_mid`, N=100 paired)
- `L_max`-only band: uniform `6,160/13,200 = 46.67%` (`1.0 kg m-1` buffer); `6,201/13,200 = 46.98%` (`0` buffer).
- Strict joint (`<= 91.86 kg m-1`): graded max `59/100 = 0.590` (`5x12d0;6x4d0;6x2d0;3x5d0;4x17d0`) vs uniform `0/13,200` paired entries (`P_int = 0.000` across `S0`–`S8`; per-design exact 95% upper bound `0.030`; invalid pooled bound `0.00023` removed).
- **Pre-specified** relaxed joint (`<= 250 kg m-1`): graded max `97/100 = 0.970` (`3x10d0;3x13d0;4x5d1;4x15d2;3x23d2;4x14d2;3x20d0`) vs uniform `69/100 = 0.690` (**`24x34d1`**; `0.690` zero-buffer).
- **Supplemental** relaxed joint (`<= 200 kg m-1`): graded max `94/100 = 0.940` vs uniform `48/100 = 0.480` (`24x39d1`; `0.500` zero-buffer).
- Fixed-design scientific verdict remains **Outcome B (Nuanced / Partially Robust)**; `65/65` nominal R1 intermediate graded designs exceed `91.9 kg m-1` at Q95, and Q95 gains vanish in `S5_high`.
- Additional Phase 4 targeted fixes: Methods §2.8 release-only wording corrected to `'release-only probability of meeting the release cap without Lmax filtering'`; §2.9 states actual public repository URL and candidate-branch status; `R1-C10` makes no assertion about unconfirmed submitted R1 text.

## 3. Deliverables & Author Actions
- Prior archives preserved untouched:
  - `private/r2_deliverables/CRST_R2_SUBMISSION_FINAL.zip`
  - `private/r2_deliverables/CRST_R2_SUBMISSION_FINAL_CORRECTED.zip` (`SHA-256: a9447f242db1a1b87e09203737306233d7df7a34e8d30f5914af8e79f7fd1a72`)
  - `private/r2_deliverables/CRST_R2_SUBMISSION_CLOSEOUT.zip` (`SHA-256: 1819e9220560df736ad634a313b6fad15d6296aac337f974f2e4cccb902cc156`)
  - `private/r2_deliverables/CRST_R2_SUBMISSION_AUTHOR_CHECK.zip` (`SHA-256: 9d3bcc999e585a592620fd0f667bb5d843c5067709b101341ea722e5bfdc4bfb`)
- Final submission archive: `private/r2_deliverables/CRST_R2_SUBMISSION_READY.zip` (`01_submission/` [clean manuscript, response letter, highlights, cover letter, Figures 1–9 TIFF + vector PDF, `SUBMISSION_FILE_LIST.txt`] + `02_internal_audit/` [internal matrix, audits, and optional `reference_tracked/manuscript_R2_tracked_FINAL.docx`] + `MANIFEST_SHA256.txt`)
- **Author actions**: (1) Generate the tracked diff DOCX locally against the confirmed previous R1 version (`manuscript_R1_author_year_citations_ONLY.docx`, `SHA-256: 6262bd7917dac79bfc8eb04afca8450453de7c42e31eabe618f5ad9a94767441`) if needed; (2) Confirm Cover Letter submission date and single-author Declarations; (3) Review/merge PR #3 onto `main`, run the post-merge verification command, and upload via Editorial Manager.
