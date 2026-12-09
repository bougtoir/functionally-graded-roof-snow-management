# R2 Spatial Variability Analysis Plan (Frozen Before Comparative Inspection)

- **Manuscript:** CRST-D-26-01129 (Round 2 Revision)
- **Date frozen (UTC):** 2026-12-09
- **Authoritative R1 code baseline:** branch `devin/1794200841-crst-major-revision`, commit `9f6bb5a`
- **Primary R2 scientific question:** Does deliberately designed spatial grading retain a meaningful advantage in the availability or reliability of intermediate retention–release options when nominally uniform roofs are also exposed to naturally occurring spatial variability?

## 1. Preserved R1 Scientific Framework

All accepted R1 components remain unchanged:
- `simulate_v2` Coulomb–adhesion threshold-crossing release, work–energy runout with inelastic entrainment, continuous stream routing, and `segment_events` (`q_min = 1.0 kg m-1 h-1`, `tau_sep = 1.0 h`).
- Continuous-time synthetic winters (`cold_persistent`, `maritime_warming`, `severe_inland`; 336 h, `dt = 1.0 h`, `N = 24` cells, `L = 8.0 m`).
- Worst-case aggregation across the three synthetic winters for `L_max` and `S_event,max`.
- Exhaustive constructable uniform set (132 designs) and R1 nondominated graded sets (`geometry`: 82 graded, `surface`: 24 graded, `joint`: 80 graded; 185 unique graded designs across all fronts; 317 total designs).

## 2. Four-Way Conceptual Distinction

We distinguish explicitly between:
- **A.** Nominally uniform design with homogeneous physical conditions (R1 reference).
- **B.** Nominally uniform design with naturally heterogeneous physical conditions.
- **C.** Deliberately graded design with homogeneous conditions within each surface class (R1 reference).
- **D.** Deliberately graded design with naturally heterogeneous physical conditions superimposed on designed grading.

The primary new comparison is **B versus D** under **paired common random fields** applied at identical physical roof coordinates `x_i`.

## 3. Exploratory Spatial Variability Model

Because no empirical dataset directly measures the joint within-roof spatial covariance of snowfall deposition, snow–roof friction, and shear adhesion on full-scale roofs (`R2_SPATIAL_PARAMETER_PROVENANCE.csv`), all scenarios are explicitly labeled **exploratory spatial variability scenarios**.

1. **Interface variability (fixed within each simulated winter):**
   - Static and kinetic friction share the same correlated positive lognormal field around nominal class means, preserving `mu_k < mu_s` everywhere without clipping.
   - Shear adhesion uses a correlated positive lognormal field around nominal class means (`c_i = 0` when nominal `c = 0`).
2. **Spatial correlation:**
   - 1D exponential kernel `Corr(Z_i, Z_j) = exp(-|x_i - x_j| / ell)` expressed in physical metres (`ell = 2.0 m` primary = `0.25 L`; `0.5 m` short = `0.0625 L`; `6.0 m` long = `0.75 L`).
3. **Snowfall redistribution:**
   - Local snowfall `P_i(t) = P(t) * w_i` with `w_i` normalized so `sum(A_i * w_i) = sum(A_i)` to machine precision, isolating spatial redistribution from total snowfall changes.
4. **Separation from R1 roof-wide uncertainty:**
   - Scenarios `S1`–`S7` isolate within-roof spatial variability with roof-wide nominal parameters held fixed.
   - Scenario `S8_spatial_plus_global` superimposes `S5_combined_mid` on the R1 roof-wide parameter/forcing draws to quantify combined variability without double-counting.

## 4. Experimental Design and Sample Size

See `R2_SPATIAL_VARIABILITY_FREEZE.yaml` for the exact 12-scenario factorial (S0 homogeneous reference, S1–S4 single-factor and interface-only at intermediate level, S5 combined at low/mid/high, S6 short/long correlation length, S7 friction–adhesion cross-correlation `rho = 0.5`, S8 combined spatial + global).
- A 20-realization pilot on `S5_combined_mid` verifies runtime and Monte Carlo stability before launching production.
- Production sample sizes are frozen at `N = 100` for `S5_combined_mid` and `N = 50` for all other stochastic scenarios (total 601 spatial realizations × 317 designs = 190,517 design-realization evaluations, checkpointed per scenario).

## 5. Evaluation Metrics (Realized vs. Designable Options)

For every scenario, we evaluate separately:
1. **Realization-level outcomes:** Within each paired realization `r`, compare the uniform outcome set vs. graded outcome set, check whether uniform designs enter the R1 intermediate gap (`91.86 < L_max < 6416.97 kg/m`, `S_event,max <= 91.86 kg/m`), compute realization-specific uniform gap boundaries, and compute paired common-reference hypervolume and additive epsilon.
2. **Design-level expected outcomes:** Mean and median `(L_max, S_event,max)` per fixed design (explicitly reported as distributional summaries, not necessarily jointly realized points).
3. **Design-level upper-tail outcomes:** Marginal Q95 `(L_max, S_event,max)` per fixed design (explicitly noting marginal Q95 is not a jointly realized event).
4. **Design-level reliability:** For each fixed design, the empirical probability `P_int` across realizations of attaining the fixed R1 intermediate region (`91.86 < L_max < 6416.97 kg/m` and `S_event,max <= 91.86 kg/m`), plus an expanded-release intermediate region (`91.86 < L_max < 6416.97 kg/m` and `S_event,max <= 250 kg/m`) to distinguish existence of intermediate load from strict release containment.

## 6. Pre-Specified Gates

- **Fairness / Reoptimization Gate (Phase 10):** See `branch_b_reoptimization_gate` in `R2_SPATIAL_VARIABILITY_FREEZE.yaml`.
- **Scientific Interpretation Gate (Phase 12):** Classify results strictly into Outcome A (Gap persists), Outcome B (Gap narrows), Outcome C (Gap disappears), or Outcome D (Both classes unreliable) without modifying frozen assumptions.
