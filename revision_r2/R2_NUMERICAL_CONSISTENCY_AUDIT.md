# R2 Numerical Consistency Audit

## 1. Canonical Sources
- Raw factorial outputs: `results/r2/R2_SPATIAL_VARIABILITY_RAW_RESULTS.parquet` (`190,517` design-realization rows; `571,551` winter simulations)
- Scenario summary: `revision_r2/R2_SPATIAL_VARIABILITY_SUMMARY.csv`
- Design-level summary: `results/r2/design_level_summary.csv`
- Branch gate & outcome verdict: `results/r2/branch_gate_and_outcome.json`
- Reference audit: `revision_r2/R2_REFERENCE_AUDIT.csv`

## 2. Exact Number Cross-Check (Manuscript, Table 4, Figure 9, Highlights, Cover Letter)

| Metric | Canonical CSV/Parquet Value | Manuscript / Table 4 / Highlights | Status |
|---|---:|---:|---|
| Constructable uniform designs | `132` | `132` | MATCH |
| Unique R1 nondominated graded designs | `185` | `185` | MATCH |
| Total evaluated catalog | `317` | `317` | MATCH |
| Scenarios | `12` (`S0`–`S8`) | `12` (`S0`–`S8`) | MATCH |
| Design-realization rows | `190,517` | `190,517` | MATCH |
| Winter simulations | `571,551` | `571,551` | MATCH |
| Max mass-balance error | `2.18e-11 kg m-1` | `2.18e-11 kg m-1` | MATCH |
| `S5_combined_mid` uniform frac in `L_max` gap | `0.467` (`46.7%`) | `46.7%` / `0.467` | MATCH |
| `S5_combined_mid` uniform strict intermediate count | `0 / 13,200` (`0.00%`) | `0 of 13,200` / `0%` | MATCH |
| Uniform max `P_int` across all 12 scenarios | `0.000` (all 12) | `0.000` | MATCH |
| `S5_combined_mid` uniform realization median / Q95 `S_event,max` in `L_max` gap | `437.5` / `2,646.4 kg m-1` | `437.5` / `2,646.4 kg m-1` | MATCH |
| `S5_combined_mid` uniform min design median / Q95 `S_event,max` in `L_max` gap | `185.0` / `393.4 kg m-1` | `185.0` / `393.4 kg m-1` | MATCH |
| `S5_combined_mid` graded max `P_int` (strict `<=91.9`) | `0.590` | `0.590` | MATCH |
| `S5_combined_mid` graded max `P(S <= 200)` vs uniform | `0.940` vs `0.480` | `0.940` vs `0.480` | MATCH |
| `S5_combined_mid` graded min design median / Q95 `S_event,max` in `L_max` gap | `28.7` / `202.2 kg m-1` | `28.7` / `202.2 kg m-1` | MATCH |
| R1 nominal intermediate graded designs exceeding `91.9 kg m-1` at Q95 (`S5_mid`) | `65 / 65` (`100.0%`, median Q95 `877.7 kg m-1`) | `100%` of `65`, median Q95 `877.7 kg m-1` | MATCH |
| `S5_combined_high` graded vs uniform min Q95 & HV delta Q95 | `441.4` vs `432.9 kg m-1`; `+0.0000` | `441.4` vs `432.9 kg m-1`; `+0.0000` | MATCH |
| `S6_corr_short` vs `S6_corr_long` graded max `P_int` | `0.380` vs `0.700` | `0.380` vs `0.700` | MATCH |
| `S8_spatial_plus_global` graded max `P_int`, min med / Q95 vs uniform | `0.380`; `77.3 / 306.2` vs `217.6 / 473.5` | `0.380`; `77.3 / 306.2` vs `217.6 / 473.5` | MATCH |
| Crossref-verified DOIs / total references | `26 / 26` DOIs + `9` official URLs = `35` | `35` references | MATCH |
| Highlights character lengths | `[82, 84, 79, 81, 74]` (all `<= 85`) | All 5 `<= 85` chars | MATCH |
