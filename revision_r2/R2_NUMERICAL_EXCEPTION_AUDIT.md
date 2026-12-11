# R2 Numerical Exception Gate Audit (Paired Fine-Grid & Fine-Timestep Stability)

## 1. Purpose & Prespecified Protocol
Earlier single-realization spatial resolution diagnostics (`R2_SPATIAL_MODEL_VERIFICATION.md`) showed median relative `S_event,max` differences of `0.21–0.24` on threshold-sensitive designs between `N = 24` and `N = 48` cells. Because mass balance alone does not guarantee classification stability, a prespecified bounded Numerical Exception Gate (`scripts/r2_numerical_exception_gate.py`) was frozen and executed on an **independent held-out sample** (`N = 20` paired physical realizations under `S5_combined_mid`, fresh seed stream `20261209 + 90000 + r`) comparing:
1. **Baseline**: `N = 24` cells, `dt = 1.0 h`
2. **Fine grid**: `N = 48` cells, `dt = 1.0 h` (exact same continuous Gaussian spatial fields via `build_paired_resolution_realizations`)
3. **Fine timestep**: `N = 24` cells, `dt = 0.25 h` (exact same spatial fields)

Six prespecified designs were tested: the two top graded candidates (`5x12d0;6x4d0;6x2d0;3x5d0;4x17d0` and `3x10d0;3x13d0;4x5d1;4x15d2;3x23d2;4x14d2;3x20d0`), one threshold-sensitive graded design (`20x5d0;4x16d0`), and three matched intermediate uniform comparators (`24x41d1`, `24x32d1`, `24x38d1`).

## 2. Quantitative Results (`N = 20` Held-Out Paired Realizations, `S5_combined_mid`)

| Design | Mode | `L_med` (kg m-1) | `S_med` (kg m-1) | `S_Q95` (kg m-1) | `P_int` (`<=91.9`) | `P(<=200)` | Max MB err |
|---|---|---:|---:|---:|---:|---:|---:|
| Graded best `P_int` (`5x12d0;6x4d0;6x2d0;3x5d0;4x17d0`) | `24c, 1.0h` | 5393.8 | 26.8 | 636.5 | **0.65** | 0.75 | 4.5e-12 |
| Graded best `P_int` | `48c, 1.0h` | 5371.7 | 25.7 | 552.3 | **0.65** | 0.80 | 6.8e-12 |
| Graded best `P_int` | `24c, 0.25h` | 5394.4 | 26.8 | 633.7 | **0.65** | 0.75 | 1.0e-11 |
| Graded best `Q95` (`3x10d0;...;3x20d0`) | `24c, 1.0h` | 5668.3 | 67.0 | 167.9 | **0.60** | **1.00** | 3.6e-12 |
| Graded best `Q95` | `48c, 1.0h` | 5654.4 | 84.3 | 173.8 | **0.60** | **1.00** | 6.8e-12 |
| Graded best `Q95` | `24c, 0.25h` | 5668.5 | 69.7 | 171.6 | **0.60** | **1.00** | 9.1e-12 |
| Graded threshold-sensitive (`20x5d0;4x16d0`) | `24c, 1.0h` | 5286.3 | 360.1 | 3161.2 | 0.40 | 0.45 | 4.5e-12 |
| Graded threshold-sensitive | `48c, 1.0h` | 5281.5 | 199.4 | 3120.4 | 0.45 | 0.50 | 8.6e-12 |
| Graded threshold-sensitive | `24c, 0.25h` | 5296.0 | 383.1 | 3194.4 | 0.40 | 0.45 | 7.3e-12 |
| Uniform min `S_med` (`24x41d1`) | `24c, 1.0h` | 100.7 | 251.7 | 1149.4 | **0.00** | 0.40 | 2.3e-12 |
| Uniform min `S_med` | `48c, 1.0h` | 92.6 | 283.7 | 1210.6 | **0.00** | 0.35 | 3.2e-12 |
| Uniform min `S_med` | `24c, 0.25h` | 100.8 | 251.6 | 1149.3 | **0.00** | 0.40 | 5.9e-12 |
| Uniform min `S_Q95` (`24x32d1`) | `24c, 1.0h` | 146.1 | 239.6 | 482.4 | **0.00** | 0.15 | 2.7e-12 |
| Uniform min `S_Q95` | `48c, 1.0h` | 138.6 | 254.7 | 477.5 | **0.00** | 0.15 | 8.2e-12 |
| Uniform min `S_Q95` | `24c, 0.25h` | 145.9 | 239.6 | 705.8 | **0.00** | 0.15 | 6.8e-12 |
| Uniform max `P_200` (`24x38d1`) | `24c, 1.0h` | 106.6 | 184.7 | 1110.6 | **0.00** | 0.50 | 2.7e-12 |
| Uniform max `P_200` | `48c, 1.0h` | 103.8 | 200.5 | 1170.4 | **0.00** | 0.35 | 5.0e-12 |
| Uniform max `P_200` | `24c, 0.25h` | 109.3 | 184.7 | 1098.4 | **0.00** | 0.50 | 5.9e-12 |

## 3. Point-Wise Agreement vs Baseline (`24c, 1.0h`)

| Design | Comparison | Median rel `dS` | Q95 rel `dS` | Strict `P_int` agreement | `P(<=200)` agreement |
|---|---|---:|---:|---:|---:|
| Graded best `P_int` | `48c, 1.0h` | 0.106 | 1.133 | **0.90** | **0.95** |
| Graded best `P_int` | `24c, 0.25h` | 0.0006 | 0.007 | **1.00** | **1.00** |
| Graded best `Q95` | `48c, 1.0h` | 0.123 | 0.645 | **0.90** | **1.00** |
| Graded best `Q95` | `24c, 0.25h` | 0.0008 | 0.109 | **1.00** | **1.00** |
| Graded threshold-sensitive | `48c, 1.0h` | 0.064 | 0.978 | **0.95** | **0.95** |
| Graded threshold-sensitive | `24c, 0.25h` | 0.0004 | 0.135 | **1.00** | **1.00** |
| Uniform min `S_med` | `48c, 1.0h` | 0.097 | 0.931 | **1.00** | 0.85 |
| Uniform min `S_med` | `24c, 0.25h` | 0.0003 | 0.019 | **1.00** | **1.00** |
| Uniform min `S_Q95` | `48c, 1.0h` | 0.056 | 0.260 | **1.00** | **1.00** |
| Uniform min `S_Q95` | `24c, 0.25h` | 0.0003 | 0.030 | **1.00** | **1.00** |
| Uniform max `P_200` | `48c, 1.0h` | 0.079 | 1.162 | **1.00** | 0.85 |
| Uniform max `P_200` | `24c, 0.25h` | 0.0003 | 0.004 | **1.00** | **1.00** |

## 4. Gate Verdict
- **Timestep refinement (`1.0 h` -> `0.25 h`)**: **100% classification agreement** across all 6 designs (`med rel dS <= 0.08%`).
- **Grid refinement (`24` -> `48` cells)**: **90%–100% strict `P_int` agreement**; `P_int` is unchanged for both top graded designs (`0.65`, `0.60`) and all three uniform comparators (`0.00`), and the graded-vs-uniform median and Q95 release advantages remain intact (in fact slightly wider at 48 cells).
- **Held-out validation check**: Because this test used an independent held-out seed stream (`N = 20`), it also confirms that the top graded designs retain `P_int = 0.60–0.65` and `P(<=200) = 0.75–1.00` out-of-sample, whereas matched uniform comparators remain at `P_int = 0.00`.
- **Residual sensitivity**: Individual realizations near discrete failure thresholds still show point-wise `S_event,max` jumps (`med rel dS = 5.6%–12.3%`, `Q95 rel dS = 26%–116%`) when cells are subdivided. Therefore, the manuscript **does not claim full point-wise spatial grid convergence**, and frames quantitative release magnitudes as discretization-sensitive exploratory estimates while confirming stability of comparative Outcome B conclusions.
- **Verdict**: **PASS (NO SCIENTIFIC HOLD)** — comparative conclusions are robust; point-wise grid sensitivity is transparently documented in Methods 2.8, Results 3.9, and Limitations 4.2.
