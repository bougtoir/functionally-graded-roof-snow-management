# R2 Spatial Variability & Uniform-Gap Analysis (Phases 8–10)

## 1. Frozen Reference, Metric Definitions & Experimental Scope

- R1 uniform intermediate `L_max` reference bounds: `(91.86, 6416.97) kg m-1`; operational interior band with `1.0 kg m-1` boundary buffer and active shedding (`total_shed > 1.0 kg m-1`): `(92.86, 6415.97) kg m-1`; strict release ceiling: `S_event,max <= 91.86 kg m-1`.
- Four metric families are separated explicitly:
  - **(a) `L_max`-only intermediate band**: `L_max in (92.86, 6415.97) kg m-1` and `total_shed > 1.0 kg m-1`.
  - **(b) Strict joint attainment (`P_int`)**: (a) AND `S_event,max <= 91.86004078474303 kg m-1`.
  - **(c) Relaxed joint attainment**: (a) AND `S_event,max <= 250.0 kg m-1` (`P_int,250`, pre-specified in `R2_SPATIAL_VARIABILITY_ANALYSIS_PLAN.md`) and `S_event,max <= 200.0 kg m-1` (`P_int,200`, supplemental sensitivity).
  - **(d) Release-only marginal probability**: `S_event,max <= threshold` without `L_max` band filtering (trivially 1.000 for full-retention designs).
- Catalog evaluated under paired common random fields: **132 constructable uniform designs** + **185 unique R1 nondominated graded designs** = **317 designs** across **12 scenarios** (total `190,517` design-realization rows; `571,551` winter simulations; three-winter worst-case aggregation per design-realization).
- Maximum mass-balance error across all `571,551` winter simulations: `2.18e-11 kg m-1`.

## 2. Primary Finding, Exact Frozen Gate & Scientific Outcome

- **Scientific Outcome Classification**: **Outcome B (Nuanced / Partially Robust)**
- **Exact Frozen Branch B Reoptimization Gate** (`(C1 OR C2) AND C3` on `S5_combined_mid`): `NOT TRIGGERED`
  - `C1` (`max P_int_graded < max P_int_uniform + 0.10`): `0.590 < 0.100` -> `False`
  - `C2` (`median Q95 of 65 R1 intermediate graded > min Q95 of 26 R1 uniform shedding roofs`): `877.7 > 1367.8 kg m-1` -> `False`
  - `C3` (`> 50%` of 65 R1 intermediate graded designs exceed `91.86 kg m-1` in `> 25%` of realizations; eave-level proxy): `65/65 = 100.0% > 50%` -> `True`
  - Sensitivity with 68 open-interval R1 intermediate graded designs (incl. 3 full-retention boundary ties): `C2 = False`, `C3 = 65/68 = 95.6% (True)`, `branch_b_triggered = False`.

### Core Physical Mechanism (B vs D under `S5_combined_mid`, N = 100 paired realizations)

1. **Uniform roofs enter the `L_max`-only band under both S0 and S5**: `62/132` (`47.0%`) in `S0_homogeneous` and `6,160/13,200` (`46.7%`) under `S5_combined_mid` fall inside the interior `L_max`-only band (with `0.0 kg m-1` buffer: `6,201/13,200 = 47.0%`).
2. **However, uniform designs did not achieve strict joint low-release control**: `0` of `13200` paired design-realization entries (132 designs x 100 common-random-field realizations, NOT 13,200 independent Bernoulli trials; max design-level `P_int = 0.000` across all 12 scenarios; per-design exact one-sided 95% Monte Carlo upper bound `0.030` at `N = 100` independent realizations). Conditional realization-level `S_event,max` inside the `L_max` band has median `437.5 kg m-1` and Q95 `2646.4 kg m-1`.
3. **Deliberate spatial grading retains a substantial joint-attainment and median-release advantage, but is NOT immune to upper-tail variability**: best strict graded design reaches `P_int = 0.590` (`59/100`), pre-specified relaxed joint `P_int,250 = 0.970` vs `0.690` uniform, and supplemental relaxed joint `P_int,200 = 0.940` vs `0.480` uniform. Yet `100.0%` of the 65 R1 nominal shedding intermediate graded designs exceed `91.9 kg m-1` at Q95 (median Q95 = `877.7 kg m-1`).

## 3. Scenario-by-Scenario Summary

| Scenario | N | U frac L-gap | U max P_int | G max P_int | U max P_int,250 | G max P_int,250 | U max P_int,200 | G max P_int,200 | U min S_med | G min S_med | U min S_Q95 | G min S_Q95 | HV delta (med) | HV delta (Q95) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `S0_homogeneous` | 1 | 0.470 | 0.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 98.6 | 11.5 | 98.6 | 11.5 | +0.0030 | +0.0030 |
| `S1_snow_mid` | 50 | 0.455 | 0.000 | 0.920 | 0.980 | 1.000 | 0.920 | 1.000 | 133.9 | 13.7 | 218.2 | 120.5 | +0.0034 | +0.0020 |
| `S2_friction_mid` | 50 | 0.520 | 0.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 109.8 | 13.4 | 124.2 | 57.6 | +0.0025 | +0.0008 |
| `S3_adhesion_mid` | 50 | 0.426 | 0.000 | 0.900 | 0.880 | 1.000 | 0.720 | 1.000 | 153.4 | 21.7 | 257.7 | 116.8 | +0.0029 | +0.0017 |
| `S4_interface_mid` | 50 | 0.474 | 0.000 | 0.680 | 0.840 | 1.000 | 0.680 | 0.980 | 157.3 | 25.8 | 306.8 | 148.7 | +0.0024 | +0.0018 |
| `S5_combined_low` | 50 | 0.485 | 0.000 | 0.940 | 1.000 | 1.000 | 0.960 | 1.000 | 130.5 | 19.5 | 171.2 | 88.8 | +0.0019 | +0.0008 |
| `S5_combined_mid` | 100 | 0.467 | 0.000 | 0.590 | 0.690 | 0.970 | 0.480 | 0.940 | 185.0 | 28.7 | 393.4 | 202.2 | +0.0035 | +0.0018 |
| `S5_combined_high` | 50 | 0.428 | 0.000 | 0.320 | 0.500 | 0.820 | 0.300 | 0.720 | 236.8 | 134.9 | 432.9 | 441.4 | +0.0012 | +0.0000 |
| `S6_corr_short` | 50 | 0.438 | 0.000 | 0.380 | 0.740 | 1.000 | 0.440 | 0.960 | 201.7 | 117.5 | 312.1 | 186.5 | +0.0023 | +0.0010 |
| `S6_corr_long` | 50 | 0.466 | 0.000 | 0.700 | 0.780 | 0.960 | 0.620 | 0.920 | 162.4 | 25.9 | 334.9 | 208.9 | +0.0025 | +0.0013 |
| `S7_interface_corr` | 50 | 0.454 | 0.000 | 0.580 | 0.660 | 0.940 | 0.400 | 0.880 | 204.1 | 44.3 | 412.2 | 243.1 | +0.0036 | +0.0017 |
| `S8_spatial_plus_global` | 50 | 0.438 | 0.000 | 0.380 | 0.600 | 0.740 | 0.400 | 0.640 | 217.6 | 77.3 | 473.5 | 306.2 | +0.0015 | +0.0020 |

## 4. Top Graded Designs vs Lowest-Release Uniform Designs (`S5_combined_mid`)

### Top 10 Graded Designs by Strict Joint Intermediate Reliability (`P_int`)

| Segments | Class | P_int (<=91.9) | P_int,250 (pre-spec) | P_int,200 (supp) | L_med (kg/m) | S_med (kg/m) | S_Q95 (kg/m) |
|---|---|---:|---:|---:|---:|---:|---:|
| `5x12d0;6x4d0;6x2d0;3x5d0;4x17d0` | geometry | 0.59 | 0.88 | 0.85 | 5312.3 | 28.7 | 316.8 |
| `20x5d0;4x16d0` | geometry | 0.54 | 0.66 | 0.64 | 5262.6 | 49.5 | 3600.9 |
| `3x10d0;3x13d0;4x5d1;4x15d2;3x23d2;4x14d2;3x20d0` | joint | 0.53 | 0.97 | 0.94 | 5595.5 | 89.1 | 202.2 |
| `21x20d2;3x20d0` | surface | 0.51 | 0.94 | 0.91 | 5590.9 | 90.9 | 264.6 |
| `4x19d0;4x12d0;4x8d0;4x8d1;4x9d2;4x20d0` | joint | 0.33 | 0.92 | 0.79 | 5322.4 | 126.7 | 268.0 |
| `20x20d2;4x20d0` | surface | 0.32 | 0.88 | 0.75 | 5321.0 | 130.5 | 316.6 |
| `5x20d0;3x8d0;3x7d0;3x2d0;5x14d0;5x10d0` | geometry | 0.28 | 0.66 | 0.65 | 3499.4 | 111.8 | 1241.6 |
| `7x9d2;6x20d0;8x22d2;3x28d1` | joint | 0.27 | 0.52 | 0.41 | 3437.4 | 240.3 | 954.3 |
| `3x13d0;4x4d2;6x3d1;6x9d2;5x20d0` | joint | 0.26 | 0.78 | 0.65 | 5053.9 | 161.8 | 327.0 |
| `19x20d2;5x20d0` | surface | 0.25 | 0.75 | 0.62 | 5052.0 | 163.5 | 389.4 |

### Lowest-Release Uniform Designs with Median `L_max` in Gap (`S5_combined_mid`)

| Segments | P_int (<=91.9) | P_int,250 (pre-spec) | P_int,200 (supp) | L_med (kg/m) | S_med (kg/m) | S_Q95 (kg/m) |
|---|---:|---:|---:|---:|---:|---:|
| `24x41d1` | 0.00 | 0.49 | 0.41 | 98.4 | 185.0 | 991.6 |
| `24x40d1` | 0.00 | 0.56 | 0.46 | 101.0 | 191.1 | 948.6 |
| `24x39d1` | 0.00 | 0.62 | 0.48 | 105.8 | 197.6 | 839.8 |
| `24x38d1` | 0.00 | 0.66 | 0.48 | 111.1 | 200.3 | 822.8 |
| `24x36d1` | 0.00 | 0.67 | 0.45 | 121.1 | 202.0 | 554.6 |
| `24x14d0` | 0.00 | 0.60 | 0.43 | 109.8 | 202.4 | 883.3 |
| `24x37d1` | 0.00 | 0.64 | 0.45 | 116.5 | 203.7 | 720.8 |
| `24x35d1` | 0.00 | 0.66 | 0.44 | 126.5 | 204.0 | 550.4 |
| `24x34d1` | 0.00 | 0.69 | 0.42 | 134.8 | 207.1 | 441.6 |
| `24x42d1` | 0.00 | 0.47 | 0.37 | 95.7 | 208.8 | 1018.4 |
