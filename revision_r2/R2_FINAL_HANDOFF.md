# R2 Final Handoff (Targeted Corrections Synchronized)

- **Manuscript**: `CRST-D-26-01129` (*Cold Regions Science and Technology*, Round 2 Revision)
- **Overall Verdict**: **CONDITIONAL READY** (pending author confirmation of exact Editorial Manager submitted R1 DOCX baseline [`基準確認待ち`], single-author declarations review, and PR #3 merge)
- **Branch / PR**: `devin/1796800107-crst-r2-revision` ([PR #3](https://github.com/bougtoir/functionally-graded-roof-snow-management/pull/3), open, not merged)

## 1. Summary of the 4 Targeted Corrections Applied

1. **Design range & Abstract**
   - Reconciled against `config/production.yaml` and `src/graded_roof/optimization_v2.py`: `8 m`, `1 m` width, `24 cells`, integer slopes `2–45°`, `3` surface classes (`smooth metal`, `aged coated metal`, `rough retention`), `<= 6` transitions / `<= 7` segments `>= 3 cells (1.0 m)`, `|dtheta| <= 12°`; `4 m` and `12 m` are transfer checks, not re-optimizations.
   - Corrected §3.2 (`20–45°` smooth-metal front; `62/132 = 47.0%` feasible uniform enter `L_max`-only band as dominated designs), Figure 1 caption, and Reviewer Responses (`R1-C1`, `R1-C6`).
   - Tightened Abstract to **238 words** (target `<= 250` words; not asserted as an official CRST limit).
2. **Joint attainment metrics, 250 vs 200 kg/m thresholds, and invalid pooled bound**
   - Recomputed all four metric families directly from `results/r2/R2_SPATIAL_VARIABILITY_RAW_RESULTS.parquet` (`results/r2/metric_definition_audit.json`):
     - `L_max`-only band (`S5_mid`): `6,160/13,200 = 46.67%` (1 kg/m buffer); `6,201/13,200 = 46.98%` (0 buffer).
     - Strict joint (`<= 91.86 kg m-1`): graded max `59/100 = 0.590` (`5x12d0;6x4d0;6x2d0;3x5d0;4x17d0`), uniform `0/13,200` paired entries (`P_int = 0.000` across `S0`–`S8`, both buffers).
     - **Pre-specified** relaxed joint (`<= 250 kg m-1`, per frozen analysis plan): graded max `97/100 = 0.970` (`3x10d0;3x13d0;4x5d1;4x15d2;3x23d2;4x14d2;3x20d0`) vs uniform `69/100 = 0.690` (`24x39d1`; `0.690` zero-buffer).
     - **Supplemental** relaxed joint (`<= 200 kg m-1`): graded max `94/100 = 0.940` vs uniform `48/100 = 0.480` (`24x38d1`; `0.500` zero-buffer).
   - Removed the independence-invalid pooled binomial bound `0.00023`; retained per-design exact 95% Monte Carlo upper bound `0.030` (`N = 100`).
   - Synchronized Figure 9 (PNG/TIFF/PDF/SVG + CSV), Table 4, Abstract, Methods, Results, Conclusions, Highlights, Cover Letter, Reviewer Responses, and `analysis_deviations.md` (#20).
3. **Frozen Branch B reoptimization gate**
   - Re-implemented exact frozen `(C1 OR C2) AND C3` in `scripts/r2_analyze_spatial.py` with 11 unit tests (`tests/test_r2_spatial_metrics_and_gate.py`).
   - `C1`: `0.590 < 0.000 + 0.10` -> **False**; `C2`: `877.70 > 1367.78` (frozen 26 S0 uniform front shedding designs) -> **False**; `C3`: `65/65 = 100.0% > 50%` (sensitivity `65/68 = 95.59%`; eave-level `S_event,max > 91.86` proxy disclosed) -> **True**; **`branch_b_triggered = False`**.
   - Saved `results/r2/branch_gate_and_outcome.json` and `results/r2/branch_gate_c3_per_design.csv`; logged prior bug in `analysis_deviations.md` (#21).
4. **Claim qualification & Tracked DOCX baseline**
   - Qualified §3.2, §4 (`model-derived` vs physical), §5 (`event-based` metric; `upper-tail Q95`, not worst-case guarantee), and two separate single-factor held-out checks (`48c @ dt=1.0h` and `dt=0.25h @ 24c`).
   - Tracked DOCX (`manuscript_R2_tracked_FINAL.docx`) verified at `0` accepted-text mismatches against clean R2 (`189` `<w:ins>`, `160` `<w:del>`), but baseline `manuscript_R1_author_year_citations_ONLY.docx` (`SHA-256: 6262bd7917dac79b...`) remains **`基準確認待ち`** pending author confirmation.

## 2. Reanalysis Scope
- **No** full spatial re-simulation, NSGA-II re-run, JMA re-fetch, or held-out re-run was required or performed. Only postprocessing (`r2_analyze_spatial.py`), Figure 9 (`r2_figures.py`), manuscript/response builders, unit tests, audits, and packaging were updated from existing canonical raw data.

## 3. Deliverables & Author Actions
- Original archive preserved untouched: `private/r2_deliverables/CRST_R2_SUBMISSION_FINAL.zip`
- New corrected archive: `private/r2_deliverables/CRST_R2_SUBMISSION_FINAL_CORRECTED.zip` (`01_submission/` + `02_internal_audit/` + `MANIFEST_SHA256.txt`)
- **Author actions**: (1) Confirm whether `manuscript_R1_author_year_citations_ONLY.docx` is the exact Editorial Manager submitted R1 file (if not, supply the exact file so Tracked DOCX can be regenerated); (2) Final check of single-author Declarations & Cover Letter; (3) Review/merge PR #3 and submit via Editorial Manager.
