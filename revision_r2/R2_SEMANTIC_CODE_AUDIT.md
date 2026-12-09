# R2 Semantic Code-to-Manuscript Audit

## 1. Scope
Verified one-to-one semantic correspondence between the R2 manuscript (`manuscript_R2_clean.docx`), the frozen R1 solver (`src/graded_roof/simulation_v2.py`, `src/graded_roof/simulation.py`), the R2 spatial variability module (`src/graded_roof/spatial_v2.py`), the C-accelerated kernel (`src/graded_roof/_sim_v2_fast.c`, `src/graded_roof/fast_v2.py`), and the analysis/figure scripts (`scripts/r2_spatial_experiment.py`, `scripts/r2_analyze_spatial.py`, `scripts/r2_figures.py`).

## 2. Critical Semantic Discrepancy Caught & Fixed
- **Entrainment condition in Section 2.1 (R1 manuscript vs `simulation_v2.py`)**:
  - **Found**: The R1 manuscript stated *"Mass resting in cells it crosses that are themselves at or above threshold is entrained inelastically."*
  - **Code (`src/graded_roof/simulation_v2.py`, lines 234–239)**: Entrains **all** resting snow (`if entrainment and mass[j] > 0:`) in traversed cells via perfectly inelastic momentum exchange (`v2 *= (moving / (moving + mass[j])) ** 2`).
  - **Fix**: Corrected Section 2.1 in R2 to *"Resting snow in traversed downslope cells (mj > 0) is entrained inelastically via momentum-conserving collision (v2 scaled by [m_moving / (m_moving + mj)]^2)."*

## 3. Additional Code-to-Text Clarifications Applied
- **Eq. (3) effective friction floor**: `src/graded_roof/simulation.py` line 27 applies `np.clip(..., 0.01, None)`. Added explicit statement in Section 2.1 (*"with effective friction bounded below at 0.01 to preserve positive resistance"*).
- **Declarations contamination**: Removed unrelated *"publicly available dispensing data"* statements in `Consent to participate` and `Consent to publish`, and changed plural *"The authors declare"* to single-author *"The author declares"*.
- **Internal revision-history wording**: Removed all internal submission/revision-round phrasing (`submitted`, `R1`, `revised metric`) from manuscript narrative and Figure 3 (`per-step S_step,max`).

## 4. R2 Spatial Module Semantic Checks
- **Zero variability identity**: `S0_homogeneous` reproduces R1 `simulate_v2` to `< 1e-12 kg m-1` (`tests/test_r2_spatial_v2.py::test_1_zero_variability_reproduces_r1_exactly`).
- **Snowfall mass conservation**: Area-weighted normalization enforces `|sum(A_i w_i) - sum(A_i)| < 1e-12` (`test_2_snowfall_redistribution_conserves_total_snowfall`).
- **Friction ordering**: Single lognormal multiplier shared by `mu_s` and `mu_k` preserves `mu_k < mu_s` and nominal `mu_k / mu_s` exactly (`test_4_mu_k_less_than_mu_s_always`).
- **Zero adhesion preservation**: Nominally zero adhesion (`c = 0`) remains strictly `0.0` (`test_3_friction_and_adhesion_physical_bounds`).
- **Common random fields**: Uniform and graded designs receive identical normalized spatial fields at identical physical coordinates (`test_7_uniform_and_graded_receive_paired_fields`).
- **Intermediate gap boundary exclusion**: `scripts/r2_analyze_spatial.py` enforces `91.86 + 1.0 < L_max < 6416.97 - 1.0` AND `total_shed > 1.0 kg m-1` so floating-point rounding on full-retention roofs (`L_max = 6416.968`, `total_shed = 0`) and lower-snowfall `S8` full-retention runs are never misclassified as intermediate retention-release states.
- **Hypervolume domain**: Graded hypervolume is computed on the full graded design space (`uniform U multi-segment`), matching the frozen R1 definition.
- **C-accelerated kernel equivalence**: `simulate_v2_fast` verified against pure-Python `simulate_v2` across 64 catalog designs × 3 winters under `S5_combined_mid` spatial heterogeneity: max `|dL| = 1.82e-12 kg m-1`, max `|dS_event,max| = 0.00`, max `|dS_window_1h| = 0.00`, max `|dEventCount| = 0`.
