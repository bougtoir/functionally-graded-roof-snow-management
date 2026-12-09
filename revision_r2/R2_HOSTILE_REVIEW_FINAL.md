# R2 Hostile Review (Adversarial Pre-Submission Critique)

## 1. Major Strengths Verified
- **Direct, fair test of Reviewer 1's core physical objection**: Uniform and graded roofs receive identical paired normalized spatial fields at identical physical coordinates across 12 scenarios (`S0`–`S8`), eliminating any deterministic-vs-stochastic asymmetry.
- **Genuine scientific honesty (Outcome B)**: Rather than hiding degradation or tuning parameters to force Outcome A, the manuscript reports clearly that (a) 46.7% of uniform realizations enter the intermediate `L_max` band, (b) 100% of R1 nominal intermediate graded designs exceed `91.9 kg m-1` at Q95 under `S5_combined_mid`, and (c) worst-case Q95 advantages vanish under `S5_combined_high`.
- **Clean physical mechanism**: Uniform roofs entering the intermediate `L_max` band still suffer large episodic slides (`median 437.5 kg m-1`, `Q95 2,646.4 kg m-1`, `P_int = 0.000` in all 12 scenarios), whereas deliberate grading decouples upslope retention from a bounded eave release zone (`P_int` up to `0.590`, `P(<=200)` up to `0.940`, min median `28.7 kg m-1`).
- **Zero semantic or editorial contamination**: Caught and fixed the R1 entrainment wording bug, Eq. (3) friction floor, `"publicly available dispensing data"` contamination, plural author declarations, internal revision-history phrasing, and all 35 bibliographic entries.

## 2. Residual Vulnerabilities & How They Are Addressed
1. **Exploratory spatial parameter distributions**: Joint meter-scale covariance of snowfall, friction, and adhesion on full-scale roofs is unmeasured. *Mitigation*: Explicitly labeled exploratory in Abstract, Methods 2.8, Limitations 4.2, and `R2_SPATIAL_PARAMETER_PROVENANCE.csv`, with wide sensitivity sweeps (`S1`–`S8`, `ell = 0.5–6.0 m`, low/mid/high CV, `rho = 0 / +0.5`, `+R1 UQ`).
2. **Stationary within-winter spatial fields**: Real wind drift and melt-refreeze heterogeneity evolve storm-to-storm. *Mitigation*: Explicitly acknowledged in Limitations 4.2; holding fields stationary within a winter tests persistent structural/topographic heterogeneity and avoids introducing uncalibrated temporal autocorrelation parameters.
3. **Single-realization grid sensitivity on threshold-sensitive designs**: Under spatial heterogeneity, `N = 24` vs `N = 48` median relative difference in `S_event,max` reaches `0.21–0.24` on threshold-sensitive designs (`R2_SPATIAL_MODEL_VERIFICATION.md`), while mass conservation holds to `1.6e-11 kg m-1`. *Mitigation*: Consistent with R1 threshold-crossing physics and documented transparently in `R2_SPATIAL_MODEL_VERIFICATION.md`.

## 3. Blocking Items Required Before Final Submission Verdict (`READY` NOT YET ISSUED)
- **`reviewers comments new.docx` (2026-12-04)** has NOT yet been provided by the user. Therefore:
  - `R2_PHASE_00_SUBMITTED_STATE.md` (exact submitted R1 baseline verification),
  - `R2_REVIEWER_RESPONSE_MATRIX.xlsx` (Reviewer 1 general assessment + all 12 verbatim comments + Reviewer 2 ACCEPT),
  - `response_to_reviewers_R2.docx` (point-by-point traceable responses to all 12 comments),
  - final diff verification of `manuscript_R2_tracked.docx` against the exact submitted R1 DOCX,
  - and `CRST_R2_SUBMISSION_FINAL.zip`
  remain **PENDING user input**.
- **Current Verdict**: **CONDITIONALLY READY ON TECHNICAL/SCIENTIFIC WORK; BLOCKED ON VERBATIM REVIEWER COMMENTS & SUBMITTED R1 DOCX CONFIRMATION.**
