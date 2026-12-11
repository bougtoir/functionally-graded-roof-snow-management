# R2 Conservative Post-Hoc Branch B Stochastic Reoptimization Sensitivity Report

- **Status**: Post-hoc conservative sensitivity (specification frozen in `revision_r2/R2_BRANCH_B_SENSITIVITY_SPEC.yaml` before running search; not claimed as an exhaustive stochastic Pareto front).
- **Runtime**: total `37.45 s` (held-out evaluation `23.19 s`), max mass-balance error `8.19e-12 kg m-1`.

## 1. Equal-Budget Stochastic Search Summary (S5_combined_mid, N_search = 16 CRFs, seed 2026121101)
| Class | Pop | Gen | Unique Designs Simulated | Nondominated Graded Found | Runtime (s) | Stopping Reason |
|---|---:|---:|---:|---:|---:|---|
| `geometry` | 24 | 15 | 254 | 31 | 5.6 | `fixed_budget_15_generations` |
| `surface` | 24 | 15 | 171 | 13 | 3.13 | `fixed_budget_15_generations` |
| `joint` | 24 | 15 | 271 | 57 | 5.32 | `fixed_budget_15_generations` |

## 2. Independent Held-Out Paired Evaluation (N_eval = 100 unseen CRFs, seed 2026121199)

| Design Group | Max Strict Joint `P_int` | Max `P_int,250` | Max `P_int,200` | Min `S_med` in gap (kg/m) | Min `S_Q95` in gap (kg/m) | Designs in gap with `S_Q95 <= 91.86` |
|---|---:|---:|---:|---:|---:|---:|
| Exhaustive uniform (`132` designs; `0/13200` strict) | 0.000 | 0.730 (`24x36d1`) | 0.520 | 181.8 | 334.4 (`24x33d1`) | 0 |
| Branch B stochastic-reoptimized graded (`101` ND designs, `35` in gap) | 0.990 (`5x13d1;4x13d2;8x13d1;4x13d2;3x13d0`) | 1.000 (`11x11d0;6x11d2;7x11d0`) | 1.000 | 18.7 | 39.3 (`5x13d1;4x13d2;8x13d1;4x13d2;3x13d0`) | 3 |

### Paired R1 Fixed-Design References on the Same 100 Held-Out Realizations
| Reference | Design ID | `L_med` | `S_med` | `S_Q95` | `P_int` | `P_int,250` | `P_int,200` |
|---|---|---:|---:|---:|---:|---:|---:|
| `r1_fixed_top_q95_and_250` | `3x10d0;3x13d0;4x5d1;4x15d2;3x23d2;4x14d2;3x20d0` | 5642.8 | 73.8 | 179.0 | 0.600 | 1.000 | 0.980 |
| `r1_fixed_top_strict_and_med` | `5x12d0;6x4d0;6x2d0;3x5d0;4x17d0` | 5392.4 | 26.7 | 308.8 | 0.680 | 0.910 | 0.890 |

- **Q95 Hypervolume delta (Branch B graded superset vs exhaustive uniform)**: `+0.0094`.
- **Interpretation**: Evaluate whether stochastic reoptimization materially changes Outcome B (whether uniform strict `P_int` stays `0.000`, whether graded designs retain strict/relaxed joint advantage, and whether strict `Q95 <= 91.86 kg m-1` remains unachieved or achievable).
