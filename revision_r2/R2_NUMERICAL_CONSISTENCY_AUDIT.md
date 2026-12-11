# R2 Numerical Consistency Audit (Targeted Corrections Synchronized)

## 1. Canonical Sources
- Raw factorial outputs: `results/r2/R2_SPATIAL_VARIABILITY_RAW_RESULTS.parquet` (`190,517` design-realization rows; `571,551` winter simulations)
- Scenario summary: `revision_r2/R2_SPATIAL_VARIABILITY_SUMMARY.csv`
- Design-level summary: `results/r2/design_level_summary.csv`
- Metric definition & buffer sensitivity audit: `results/r2/metric_definition_audit.json`
- Branch gate & outcome verdict: `results/r2/branch_gate_and_outcome.json`
- C3 per-design exceedance table: `results/r2/branch_gate_c3_per_design.csv`
- Reference audit: `revision_r2/R2_REFERENCE_AUDIT.csv`

## 2. Exact Number Cross-Check (Manuscript, Table 4, Figure 9, Highlights, Cover Letter, Responses)

| Metric | Canonical Raw/JSON Value | Manuscript / Table 4 / Fig. 9 / Highlights | Status |
|---|---|---|---|
| Design space bounds (decoder/config) | `8 m`, `24 cells`, integer `2–45°`, `3` classes (`smooth_metal`, `aged_coated_metal`, `rough_retention`), `<=6` transitions / `<=7` segments `>=3 cells (1.0 m)`, `|dtheta|<=12°` | Exact match in Abstract, Sec. 2.4, Fig. 1, Sec. 3.2 | MATCH |
| Abstract length | `238` words (target `<=250`; not asserted as official CRST rule) | `238` words | MATCH |
| Constructable uniform / unique ND graded / total | `132` / `185` / `317` | `132` / `185` / `317` | MATCH |
| Scenarios / design-realization rows / winter sims | `12` (`S0`–`S8`) / `190,517` / `571,551` | `12` / `190,517` / `571,551` | MATCH |
| Max mass-balance error | `2.18e-11 kg m-1` | `2.18e-11 kg m-1` | MATCH |
| `S0` feasible uniform in `L_max`-only band / on ND front | `62/132` (`47.0%`) / `0` on ND front | `62 of 132 (47.0%)` / `0%` on front | MATCH |
| `S5_mid` uniform pooled `L_max`-only band (1 kg/m buffer / 0 buffer) | `6,160/13,200` (`46.67%`) / `6,201/13,200` (`46.98%`) | `46.7%` (`6,160 of 13,200`; `47.0%` zero-buffer) | MATCH |
| `S5_mid` uniform strict joint (`<=91.86`) | `0/13,200` paired entries (not independent trials); max `P_int = 0.000` across `S0`–`S8`; per-design 95% upper bound `0.030` | Exact match; invalid pooled `0.00023` removed | MATCH |
| `S5_mid` uniform conditional `S_event,max` in `L_max` gap (med / Q95) | `437.5` / `2,646.4 kg m-1` | `437.5` / `2,646.4 kg m-1` | MATCH |
| `S5_mid` uniform min design `S_med` / `S_Q95` in gap (distinct designs) | `185.0` (`24x41d1`) / `393.4` (`24x32d1`) | `185.0` / `393.4 kg m-1` | MATCH |
| `S5_mid` graded max strict joint `P_int` | `59/100 = 0.590` (`5x12d0;6x4d0;6x2d0;3x5d0;4x17d0`; CI `0.492–0.681`) | `0.590` (`59/100`) | MATCH |
| `S5_mid` **pre-specified** relaxed joint `P_int,250` (graded vs uniform) | `97/100 = 0.970` vs `69/100 = 0.690` (`0.690` zero-buffer) | `0.970` vs `0.690` (Abstract, Sec. 3.9, Table 4, Fig. 9b, Highlights, Cover Letter) | MATCH |
| `S5_mid` **supplemental** relaxed joint `P_int,200` (graded vs uniform) | `94/100 = 0.940` vs `48/100 = 0.480` (`0.500` zero-buffer) | `0.940` vs `0.480` (`0.500` zero-buffer) (Sec. 2.8, 3.9, 5, Cover Letter) | MATCH |
| `S5_mid` graded min design `S_med` / `S_Q95` in gap (distinct designs) | `28.7` (`5x12d0...`) / `202.2` (`3x10d0...`) | `28.7` / `202.2 kg m-1` | MATCH |
| Frozen Branch B gate `(C1 OR C2) AND C3` (`S5_mid`) | `C1: 0.590 < 0.100 (F)`, `C2: 877.70 > 1367.78 (F; 26 S0 uniform front shedding designs)`, `C3: 65/65 = 100.0% > 50% (T; 65/68 = 95.59% incl. 3 boundary ties; eave-level proxy)` -> `NOT TRIGGERED` | Recorded in `branch_gate_and_outcome.json`, `branch_gate_c3_per_design.csv`, `R2_SPATIAL_GAP_ANALYSIS.md`, `analysis_deviations.md` | MATCH |
| `S5_high` graded vs uniform min Q95 & HV delta Q95 | `441.4` vs `432.9 kg m-1`; `+0.0000` (reported precision) | `441.4` vs `432.9 kg m-1`; `+0.0000` | MATCH |
| `S6_short` vs `S6_long` graded max `P_int` | `0.380` vs `0.700` | `0.380` vs `0.700` | MATCH |
| `S8_spatial_plus_global` graded max `P_int`, min med / Q95 vs uniform | `0.380`; `77.3 / 306.2` vs `217.6 / 473.5` | `0.380`; `77.3 / 306.2` vs `217.6 / 473.5` | MATCH |
| Highlights character lengths | `[80, 81, 78, 79, 81]` (all `<= 85`) | All 5 `<= 85` chars | MATCH |
