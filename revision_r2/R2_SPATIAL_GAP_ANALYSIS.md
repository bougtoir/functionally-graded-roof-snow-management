# R2 Spatial Variability & Uniform-Gap Analysis (Phases 8–10)

## 1. Frozen Reference & Experimental Scope

- R1 uniform intermediate `L_max` gap: `(91.86, 6416.97) kg m-1`; uniform shedding reference ceiling: `S_event,max <= 91.86 kg m-1`.
- Catalog evaluated under paired common random fields: **132 constructable uniform designs** + **185 unique R1 nondominated graded designs** = **317 designs** across **12 scenarios** (total `190,517` design-realization rows; `571,551` winter simulations).
- Maximum mass-balance error across all `571,551` winter simulations: `2.18e-11 kg m-1`.

## 2. Primary Finding & Frozen Outcome Classification

- **Classified Outcome**: **Outcome B (Nuanced / Partially Robust)**
- **Branch B Reoptimization Gate**: `NOT TRIGGERED` (C1 `max P_int` collapse: `False`; C2 median graded Q95 > uniform shedding Q95: `False`; C3 >70% of R1 intermediate graded designs exceed strict ceiling at Q95: `True`).

### Core Physical Mechanism (B vs D under `S5_combined_mid`, N = 100 paired realizations)

1. **Uniform roofs DO enter the intermediate `L_max` band under natural spatial variability**: `46.7%` of uniform realizations fall inside `L_max in (91.9, 6417.0) kg m-1`.
2. **However, uniform intermediate `L_max` states do NOT achieve low-release intermediate control**: only `0` of `13200` uniform realizations (`0.00%`, max design-level `P_int = 0.000`) satisfy `S_event,max <= 91.86 kg m-1`. When uniform roofs occupy the `L_max` gap, their realization-level `S_event,max` has median `437.5 kg m-1` and Q95 `2646.4 kg m-1` (minimum design-level median `S_event,max = 185.0 kg m-1`, minimum design-level Q95 = `393.4 kg m-1`).
3. **Deliberate spatial grading retains a substantial advantage in both strict intermediate reliability and release containment, but is NOT immune to spatial variability**: best graded designs reach strict `P_int = 0.590` (and `P(S <= 200) = 0.940` vs `0.480` for uniform), with design-level median `S_event,max` down to `28.7 kg m-1` and Q95 down to `202.2 kg m-1`. Yet across all 185 R1 graded designs (and specifically the `65` R1 nominal intermediate graded designs), `100.0%` exceed the strict `91.9 kg m-1` ceiling at Q95 (median Q95 = `877.7 kg m-1`).

## 3. Scenario-by-Scenario Summary

| Scenario | N | U frac L-gap | U max P_int | G max P_int | U min S_med (L-gap) | G min S_med (L-gap) | U min S_Q95 (L-gap) | G min S_Q95 (L-gap) | HV delta (med) | HV delta (Q95) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `S0_homogeneous` | 1 | 0.470 | 0.000 | 1.000 | 98.6 | 11.5 | 98.6 | 11.5 | +0.0030 | +0.0030 |
| `S1_snow_mid` | 50 | 0.455 | 0.000 | 0.920 | 133.9 | 13.7 | 218.2 | 120.5 | +0.0034 | +0.0020 |
| `S2_friction_mid` | 50 | 0.520 | 0.000 | 1.000 | 109.8 | 13.4 | 124.2 | 57.6 | +0.0025 | +0.0008 |
| `S3_adhesion_mid` | 50 | 0.426 | 0.000 | 0.900 | 153.4 | 21.7 | 257.7 | 116.8 | +0.0029 | +0.0017 |
| `S4_interface_mid` | 50 | 0.474 | 0.000 | 0.680 | 157.3 | 25.8 | 306.8 | 148.7 | +0.0024 | +0.0018 |
| `S5_combined_low` | 50 | 0.485 | 0.000 | 0.940 | 130.5 | 19.5 | 171.2 | 88.8 | +0.0019 | +0.0008 |
| `S5_combined_mid` | 100 | 0.467 | 0.000 | 0.590 | 185.0 | 28.7 | 393.4 | 202.2 | +0.0035 | +0.0018 |
| `S5_combined_high` | 50 | 0.428 | 0.000 | 0.320 | 236.8 | 134.9 | 432.9 | 441.4 | +0.0012 | +0.0000 |
| `S6_corr_short` | 50 | 0.438 | 0.000 | 0.380 | 201.7 | 117.5 | 312.1 | 186.5 | +0.0023 | +0.0010 |
| `S6_corr_long` | 50 | 0.466 | 0.000 | 0.700 | 162.4 | 25.9 | 334.9 | 208.9 | +0.0025 | +0.0013 |
| `S7_interface_corr` | 50 | 0.454 | 0.000 | 0.580 | 204.1 | 44.3 | 412.2 | 243.1 | +0.0036 | +0.0017 |
| `S8_spatial_plus_global` | 50 | 0.438 | 0.000 | 0.380 | 217.6 | 77.3 | 473.5 | 306.2 | +0.0015 | +0.0020 |

## 4. Top Graded Designs vs Lowest-Release Intermediate Uniform Designs (`S5_combined_mid`)

### Top 10 Graded Designs by Strict Intermediate Reliability (`P_int`)

| Segments | Class | P_int (<=91.9) | P(<=200) | L_med (kg/m) | S_med (kg/m) | S_Q95 (kg/m) |
|---|---|---:|---:|---:|---:|---:|
| `5x12d0;6x4d0;6x2d0;3x5d0;4x17d0` | geometry | 0.59 | 0.85 | 5312.3 | 28.7 | 316.8 |
| `20x5d0;4x16d0` | geometry | 0.54 | 0.64 | 5262.6 | 49.5 | 3600.9 |
| `3x10d0;3x13d0;4x5d1;4x15d2;3x23d2;4x14d2;3x20d0` | joint | 0.53 | 0.94 | 5595.5 | 89.1 | 202.2 |
| `21x20d2;3x20d0` | surface | 0.51 | 0.91 | 5590.9 | 90.9 | 264.6 |
| `4x19d0;4x12d0;4x8d0;4x8d1;4x9d2;4x20d0` | joint | 0.33 | 0.79 | 5322.4 | 126.7 | 268.0 |
| `20x20d2;4x20d0` | surface | 0.32 | 0.75 | 5321.0 | 130.5 | 316.6 |
| `5x20d0;3x8d0;3x7d0;3x2d0;5x14d0;5x10d0` | geometry | 0.28 | 0.65 | 3499.4 | 111.8 | 1241.6 |
| `7x9d2;6x20d0;8x22d2;3x28d1` | joint | 0.27 | 0.41 | 3437.4 | 240.3 | 954.3 |
| `3x13d0;4x4d2;6x3d1;6x9d2;5x20d0` | joint | 0.26 | 0.65 | 5053.9 | 161.8 | 327.0 |
| `19x20d2;5x20d0` | surface | 0.25 | 0.62 | 5052.0 | 163.5 | 389.4 |

### Lowest-Release Uniform Designs with Median `L_max` in the R1 Gap (`S5_combined_mid`)

| Segments | P_int (<=91.9) | P(<=200) | L_med (kg/m) | S_med (kg/m) | S_Q95 (kg/m) |
|---|---:|---:|---:|---:|---:|
| `24x41d1` | 0.00 | 0.41 | 98.4 | 185.0 | 991.6 |
| `24x40d1` | 0.00 | 0.46 | 101.0 | 191.1 | 948.6 |
| `24x39d1` | 0.00 | 0.48 | 105.8 | 197.6 | 839.8 |
| `24x38d1` | 0.00 | 0.48 | 111.1 | 200.3 | 822.8 |
| `24x36d1` | 0.00 | 0.45 | 121.1 | 202.0 | 554.6 |
| `24x14d0` | 0.00 | 0.43 | 109.8 | 202.4 | 883.3 |
| `24x37d1` | 0.00 | 0.45 | 116.5 | 203.7 | 720.8 |
| `24x35d1` | 0.00 | 0.44 | 126.5 | 204.0 | 550.4 |
| `24x34d1` | 0.00 | 0.42 | 134.8 | 207.1 | 441.6 |
| `24x42d1` | 0.00 | 0.37 | 95.7 | 208.8 | 1018.4 |
