# C2 Reference-Set Provenance Audit and Multi-Interpretation Gate Decision

## 1. Input Baseline Recorded Before Closeout
- Input archive: `private/r2_deliverables/CRST_R2_SUBMISSION_FINAL_CORRECTED.zip` (`SHA-256: a9447f242db1a1b87e09203737306233d7df7a34e8d30f5914af8e79f7fd1a72`, preserved unmodified).
- PR #3 HEAD at start of closeout: `35992cc86c96b4772a4a005079bbfd654d814039` (branch `devin/1796800107-crst-r2-revision`).
- Original R1 frozen baseline: `9f6bb5a`.

## 2. Phase 1 Forensic Provenance Audit (Pre-Result Evidence)

### 2.1 Git Chronology
- `9f6bb5a` (R1 final pass): `scripts/r1_robustness_summary.py` defined `uniform_shedding` on `front_uniform.csv` (the **25** nondominated uniform shedding designs with `L_max < gap_hi - 1e-6`, excluding the 1 full-retention row `24x10d1` and the dominated design `24x36d0`). Simultaneously, `scripts/r1_build_manuscript.py` (§3.2) referred to all **88** shedding uniform roofs out of 132 constructable uniform roofs.
- `974fba3` (`2026-12-09 07:51:25 UTC`): **Single commit** adding `revision_r2/R2_SPATIAL_VARIABILITY_FREEZE.yaml`, `revision_r2/R2_SPATIAL_VARIABILITY_ANALYSIS_PLAN.md`, `scripts/r2_analyze_spatial.py`, and `results/r2/R2_SPATIAL_VARIABILITY_RAW_RESULTS.parquet`. No earlier Git commit froze the YAML/plan before raw results were generated.
- Neither `R2_SPATIAL_VARIABILITY_FREEZE.yaml` (lines 158–165) nor `R2_SPATIAL_VARIABILITY_ANALYSIS_PLAN.md` (§5–§6) explicitly defined whether `minimum uniform shedding Q95 S_event,max` meant:
  1. R1 nondominated uniform shedding front (`25` designs from `front_uniform.csv`),
  2. S0 uniform `L_max <= gap_lo` (`26` designs = the 25 front designs plus dominated `24x36d0`, implemented in `974fba3:scripts/r2_analyze_spatial.py` line 142), or
  3. S0 all active-shedding uniform designs (`88` designs with `total_shed > 1.0 kg m-1`, identical to `> 0.0 kg m-1` and `s_event_max > 0.0 kg m-1`; zero thin numerical leakage since min positive `total_shed = 4,888.07 kg m-1` and max non-shed `total_shed = 0.0`).

### 2.2 C3 Provenance (`retaining-segment release`)
- Frozen YAML line 163 specifies: `> 50% of R1 intermediate graded designs experience retaining-segment release (> 91.86 kg/m) in > 25% of spatial realizations`.
- Neither the frozen YAML nor the analysis plan defined eave-level `S_event,max > 91.86 kg m-1` as an authorized proxy for retaining-segment release.
- Existing solver outputs (`R2_SPATIAL_VARIABILITY_RAW_RESULTS.parquet`) record eave-level `s_event_max_kg_per_m` and do **not** record per-segment release origin. Therefore, direct retaining-segment release is **UNOBSERVED**; the eave-level criterion is an **after-the-fact proxy**.

### 2.3 Phase 1 Classification
- **C2 reference set**: **Indeterminate from pre-result records (`当時の情報では確定不能`)**.
- **C3**: **True under eave-level proxy (`65/65 = 100.0%`; sensitivity `65/68 = 95.59%`), direct retaining-segment origin UNOBSERVED**.
- Original frozen files (`R2_SPATIAL_VARIABILITY_FREEZE.yaml`, `R2_SPATIAL_VARIABILITY_ANALYSIS_PLAN.md`) are preserved unmodified.

## 3. Phase 2 Multi-Interpretation Gate Evaluation on Existing Raw Data (`S5_combined_mid`, `N = 100`)

| Uniform Reference Set (defined on S0) | N_u | Min U Q95 (kg/m) | Min U ID | Graded Pop | Med G Q95 (kg/m) | C1 | C2 | C3 (eave proxy) | Gate w/ C3 proxy | Gate if C3 direct unobserved |
|---|---:|---:|---|---|---:|---|---|---|---|---|
| `r1_front_uniform_shedding_25` | 25 | 1367.778287 | `24x20d0` | `primary_65_active_shedding` (65) | 877.701318 | False | False | True (65/65) | **False** | FALSE (independent of C3 because C1=False and C2=False) |
| `r1_front_uniform_shedding_25` | 25 | 1367.778287 | `24x20d0` | `sensitivity_68_open_interval_incl_3_ties` (68) | 861.368352 | False | False | True (65/68) | **False** | FALSE (independent of C3 because C1=False and C2=False) |
| `s0_low_lmax_uniform_26` | 26 | 1367.778287 | `24x20d0` | `primary_65_active_shedding` (65) | 877.701318 | False | False | True (65/65) | **False** | FALSE (independent of C3 because C1=False and C2=False) |
| `s0_low_lmax_uniform_26` | 26 | 1367.778287 | `24x20d0` | `sensitivity_68_open_interval_incl_3_ties` (68) | 861.368352 | False | False | True (65/68) | **False** | FALSE (independent of C3 because C1=False and C2=False) |
| `s0_all_active_shedding_uniform_88` | 88 | 393.430762 | `24x32d1` | `primary_65_active_shedding` (65) | 877.701318 | False | True | True (65/65) | **True** | INDETERMINATE_WITHOUT_DIRECT_C3 (C1 OR C2 is True, but direct retaining-segment origin is unobserved; TRUE under eave-level proxy) |
| `s0_all_active_shedding_uniform_88` | 88 | 393.430762 | `24x32d1` | `sensitivity_68_open_interval_incl_3_ties` (68) | 861.368352 | False | True | True (65/68) | **True** | INDETERMINATE_WITHOUT_DIRECT_C3 (C1 OR C2 is True, but direct retaining-segment origin is unobserved; TRUE under eave-level proxy) |

## 4. Phase 3 Branch Selection
- Because pre-result records do not uniquely lock the C2 reference set, and the broad 88-design active-shedding interpretation triggers the gate under the eave-level C3 proxy (`C2 = True: 877.70 > 393.43`, `C3_proxy = True: 65/65`), **Phase 3B applies**.
- We neither claim the frozen gate was strictly non-triggered nor claim it was unambiguously triggered; we retain **both** evaluations and execute a **bounded conservative Branch B stochastic reoptimization sensitivity** (`scripts/r2_branch_b_sensitivity.py`) with pre-fixed specification, common random fields for search, fair budget allocation across all graded classes, and evaluation on an **independent held-out spatial realization set**.
- The fixed-design scientific comparison (**Outcome B**: `0/13,200` uniform strict joint, `59/100` graded strict joint, `250 kg m-1` `97/100` vs `69/100` [`24x34d1`], `200 kg m-1` `94/100` vs `48/100` [`24x38d1`], and Q95 upper-tail limits) is preserved separately.
