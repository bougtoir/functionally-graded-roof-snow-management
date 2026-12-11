# R2 Spatial Variability Module Verification (Phase 7)

## 1. Automated Unit & Mathematical Tests (`tests/test_r2_spatial_v2.py`)

All 10 required Phase 7 tests pass under `pytest`:
1. Zero spatial variability reproduces R1 `simulate_v2` to `< 1e-12`.
2. Spatial snowfall redistribution conserves total roof snowfall (`|sum(A_i w_i) - sum(A_i)| < 1e-12`).
3. Realized friction (`> 0`) and adhesion (`>= 0`, zero remains strictly zero) satisfy physical bounds without clipping.
4. Static and kinetic friction order (`mu_k < mu_s`) and nominal ratio `mu_k / mu_s` are preserved exactly.
5. Empirical spatial covariance (3,000 draws) matches `exp(-|x_i - x_j| / ell)` and specified cross-correlation `rho_mu_c`.
6. Random seeds reproduce bit-for-bit identical spatial realizations.
7. Uniform and graded designs receive identical paired normalized spatial fields at identical physical coordinates.
8. Mass conservation error remains `< 1e-6 kg m-1` across high-variability realizations.
9. Joint `(N=24, N=48)` Gaussian-process draws match exact theoretical cross-resolution correlation (`0.979`).
10. Event reconstruction under spatially heterogeneous inputs matches R1 `segment_events` exactly.

## 2. Targeted Numerical-Resolution Check Under Spatial Heterogeneity

Evaluated 6 representative designs across 5 paired `S5_combined_mid` realizations (`cv_snow=0.20`, `cv_mu=0.15`, `cv_adhesion=0.25`, `ell=2.0 m`), comparing production `(N=24, dt=1.0 h)` against `(N=24, dt=0.0625 h)` and `(N=48, dt=0.25 h)` using paired continuous-GP fields.

- Maximum mass-balance error across all 90 runs: `1.64e-11 kg m-1`.

| Design role | Segments | Median rel diff `L_max` (dt=1 vs 0.0625 h) | Median rel diff `S_event,max` (dt=1 vs 0.0625 h) | Median rel diff `L_max` (N=24 vs 48) | Median rel diff `S_event,max` (N=24 vs 48) | Max mass balance err (kg/m) |
|---|---|---:|---:|---:|---:|---:|
| uniform_shedding | `24x35d0` | 0.0003 | 0.0002 | 0.0568 | 0.0194 | 1.02e-12 |
| uniform_retention | `24x5d2` | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 1.46e-11 |
| uniform_threshold_sensitive | `24x28d2` | 0.0000 | 0.0365 | 0.1177 | 0.2065 | 3.18e-12 |
| geometry_intermediate | `4x13d0;4x6d0;4x2d0;3x6d0;5x18d0;4x20d0` | 0.0003 | 0.0083 | 0.0145 | 0.2445 | 1.23e-11 |
| surface_intermediate | `11x20d2;4x20d0;3x20d2;6x20d0` | 0.0001 | 0.0006 | 0.0027 | 0.0537 | 1.18e-11 |
| joint_intermediate | `6x2d0;5x8d1;4x20d0;4x21d1;5x9d1` | 0.0000 | 0.0079 | 0.0000 | 0.1261 | 1.64e-11 |

## 3. Verification Verdict

Production resolution `(N=24, dt=1.0 h)` shows no new numerical instability under spatial heterogeneity. As in R1, threshold-sensitive designs near a failure boundary exhibit larger single-realization differences when a marginal cell crosses or misses failure across resolutions, whereas mass conservation holds to machine precision throughout.
