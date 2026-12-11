# Analysis deviations

## 2026-09-25: production timestep correction after frozen convergence audit

- Old production resolution: 24 cells and a 1.0-h timestep.
- Corrected production resolution: 24 cells and a 0.5-h timestep, the finest
  resolution in the frozen convergence grid.
- Reason: the selected uniform, continuous-joint, and mapped-joint designs
  failed the frozen four-metric 8% criterion at 1 h relative to 0.5 h.
- Preserved decisions: research question, outcomes and their definitions,
  weather totals, model equations, uniform grid, parameter ranges, constraints,
  population, generations, seeds, robustness distributions, and decision
  rules.
- Checkpoint rule: 1-h checkpoints are retained as historical evidence but are
  not reused. New 0.5-h checkpoints are isolated by timestep and carry
  configuration, weather-input, source-code, seed, Git-commit, and file-integrity
  metadata.
- Additional numerical sensitivity: representative selected designs are
  evaluated at 0.25 h after the 0.5-h production rerun. This post-freeze check
  does not recursively change production resolution.

## 2026-09-24: supplementary JMA temporal resolution and acquisition route

- Old rule: acquire hourly JMA observations through the bulk-download table
  endpoint and use hourly forcing.
- New rule: retain immutable monthly daily-table HTML from JMA's Historical
  Weather Data Search and use daily mean temperature, precipitation, snowfall
  depth, and ground snow depth for supplementary station-winter scenarios.
- Reason: repeated production requests to the official bulk endpoint returned
  the site's menu HTML rather than a data file, after one exploratory response
  that was not persisted. Continued retries risked inappropriate request load.
  The public daily pages were stable, could be acquired sequentially at a
  respectful rate, and preserve the required station-winter coverage.
- Timing: no JMA scenario result had been viewed. Synthetic baseline, convergence,
  and uniform-front results had been viewed.
- Consequence: daily forcing cannot resolve subdaily shedding events and is
  reported only as supplementary scenario evaluation, not empirical validation.
- Regenerated outputs: processed JMA observation table, JMA station-winter
  evaluations, tables, figures, manuscript, supplement, audits, and package.

## 2026-09-24: uniform adhesion-grid implementation correction

- Old implementation: 30 slope levels and 30 friction levels were evaluated,
  with one of seven adhesion levels assigned deterministically to each pair.
- Corrected implementation: evaluate the full frozen Cartesian map of 30 slope,
  30 friction, and seven adhesion levels (6,300 uniform designs).
- Reason: assigning only one adhesion to each slope-friction pair did not provide
  a fair optimized uniform reference for heterogeneous designs that optimize
  adhesion independently.
- Timing: preliminary uniform outputs had been viewed; completed heterogeneous
  fronts and all comparative downstream analyses had not been viewed.
- Regenerated outputs: uniform design space and frontier, JMA comparison,
  sensitivity, robustness, tables, figures, manuscript, audits, and package.

## 2026-09-24: final-revision targeted secondary audits

- Frozen primary analysis preserved: `L_max`, `S_max`, the reduced-order model,
  production configuration, complete uniform map, and heterogeneous optimizer
  runs are unchanged.
- Added scope: common-normalization and reference-point sensitivity,
  cross-front knee comparability, matched-objective and constrained-threshold
  summaries, objective-equivalent robustness, constructability interpretation,
  and paired JMA trade-off summaries.
- Reason: these prespecified final-revision checks address reviewer-facing
  interpretation vulnerabilities without searching for favorable results.
- Reporting rule: all additions are secondary analyses and cannot be used to
  claim universal superiority or roof-scale validation.

## R1 major revision (post-review, 2026-11) — reviewer-driven methodological changes
All changes below were made after peer review of CRST-D-26-01129 and are distinguishable from the submitted analysis (tag `crst-submitted-v1`). Original outputs are preserved; revised outputs live in `results/r1/`.

6. **Transport and release model replaced** (`simulation_v2.py`): exact threshold-crossing release, Coulomb work–energy runout with inelastic entrainment, continuous routing for non-retaining cells. Reason: the submitted per-step transport made release mass a function of dt.
7. **Primary shedding endpoint replaced**: `S_event,max` (physical event mass; definition in `revision_r1/EVENT_METRIC_SPECIFICATION.md`), specified before any revised result. Submitted `S_max` retained as `legacy_s_step_max_kg_per_m` (diagnostic only).
8. **Forcing defined in continuous time** (`forcing_v2.py`); identical storms across dt.
9. **Constructability enforced inside optimisation** by feasible encoding (segments ≥ 3 cells, ≤ 6 transitions, integer slopes 2–45°, |Δslope| ≤ 12°, three discrete surface classes). Uniform reference evaluated exhaustively over the same constructable set (132 roofs); the 6,300-design continuous uniform map is re-run with the revised model as a sensitivity.
10. **Seeds increased** from 3 to 5 (1701, 2903, 4517, 6007, 8191); population 48 × 45 generations unchanged.
11. **Production dt = 1 h** selected by the pre-specified convergence rule (`revision_r1/NUMERICAL_CONVERGENCE_AUDIT.md`); nondominated designs re-checked at 0.0625 h and N = 48.

## R1 reviewer-comment analyses (2026-11-19) — added after receipt of the full reviewer comments

12. **Factor attribution** (`scripts/r1_review_analyses.py`): Spearman rank correlations of each design's 250 robustness draws with the five uncertainty factors, and comparison of draws with S_event,max > 10x nominal against other draws (Reviewer 1 M9, M10). Descriptive; uses the existing robustness runs.
13. **Roof-length sensitivity**: the constructable uniform set and all nondominated designs re-evaluated (not re-optimised) at 4 and 12 m with 24 cells; 8 m reproduces the base result exactly (Reviewer 1 L1).
14. **Search budgets and uniform threshold check**: evaluation counts and runtimes per search; shedding uniform roofs with L_max = S_event,max (Reviewer 1 M8, R2).
15. **Decision-scoring layer removed**: labour-scarcity, complexity- and transition-penalty selections and the scalar robustness score of the submitted analysis are not part of R1, because hard constraints and whole-front comparisons replace them (Reviewer 1 M11, M12, R2, R5).
16. **Baseline for the tracked manuscript** is the Editorial Manager file supplied by the author (title page excluded).

## R2 targeted revision (2026-12) — spatial variability extension

17. **Within-roof spatial variability module added** (`src/graded_roof/spatial_v2.py` and optional `snowfall_weights` argument in `simulate_v2`): extends the frozen R1 model with spatially correlated exponential-kernel lognormal fields for friction (`mu_s`, `mu_k` sharing one field to preserve `mu_k < mu_s`), adhesion (`c`), and area-conserving snowfall redistribution (`sum(A_i w_i) = sum(A_i)`). All R1 results, optimization checkpoints, convergence runs, robustness runs, and JMA runs remain frozen and unchanged; zero spatial variability reproduces R1 bit-for-bit. Frozen specification in `revision_r2/R2_SPATIAL_VARIABILITY_FREEZE.yaml` and `revision_r2/R2_SPATIAL_VARIABILITY_ANALYSIS_PLAN.md`.
18. **Exploratory spatial factorial experiment** (`scripts/r2_spatial_experiment.py`): evaluates all 132 constructable uniform designs and all 185 unique R1 nondominated graded designs under 12 paired spatial scenarios (including single-factor, combined low/mid/high, short/long correlation length, friction–adhesion cross-correlation, and combined spatial + R1 roof-wide uncertainty) using common random fields.
19. **Figure and editorial revisions**: Figure 1(a) updated to show a genuine multi-surface feasible design (or clearly labeled examples); Figure 2 rainfall axis/caption aligned to rainfall intensity (`mm h-1`) vs daily precipitation (`mm d-1`); internal revision-history wording removed from the manuscript narrative and Figure 3.

## R2 targeted audit corrections (2026-12-10) — post-audit alignment without altering frozen data or plans

20. **Relaxed joint threshold reconciliation (`250 kg m-1` pre-specified vs `200 kg m-1` supplemental)**: `revision_r2/R2_SPATIAL_VARIABILITY_ANALYSIS_PLAN.md` pre-specified a relaxed joint intermediate criterion (`91.86 < L_max < 6416.97 kg m-1` AND `S_event,max <= 250 kg m-1`). The initial R2 post-processing script implemented `200 kg m-1` (`p_int_200`) instead of `250 kg m-1` and informally labeled it `P(S_event,max <= 200 kg m-1)` without stating the joint `L_max`-band condition. Without altering the frozen analysis plan or raw simulation Parquet, `scripts/r2_analyze_spatial.py` now computes and reports BOTH the pre-specified joint metric (`P_int,250`: max graded `0.970` vs uniform `0.690` in `S5_combined_mid`) and the supplemental stricter joint metric (`P_int,200`: max graded `0.940` vs uniform `0.480` with `1.0 kg m-1` boundary buffer; `0.940` vs `0.500` with `0.0 kg m-1` buffer), alongside release-only marginal probabilities. Conclusions are invariant across both thresholds and boundary buffers.
21. **Frozen Branch B reoptimization gate implementation correction**: `revision_r2/R2_SPATIAL_VARIABILITY_FREEZE.yaml` specifies Branch B trigger `(C1 OR C2) AND C3` on `S5_combined_mid`, where `C1` is `max graded P_int < max uniform P_int + 0.10`, `C2` is `median graded Q95 > min uniform shedding Q95`, and `C3` is `> 50%` of R1 intermediate graded designs exceeding `91.86 kg m-1` in `> 25%` of realizations. An earlier version of `scripts/r2_analyze_spatial.py` used `<= +0.15`, `C1 OR (C2 AND C3)`, and a `Q95 > ceiling for > 70%` proxy for `C3`. The script was corrected to match the frozen YAML formula `(C1 OR C2) AND C3`.
22. **C2 reference-set provenance closeout and conservative post-hoc Branch B sensitivity (2026-12-11)**: Forensic Git-history audit (`revision_r2/C2_PROVENANCE_AND_DECISION.md`, `scripts/r2_c2_provenance_audit.py`) established that `R2_SPATIAL_VARIABILITY_FREEZE.yaml`, `R2_SPATIAL_VARIABILITY_ANALYSIS_PLAN.md`, `scripts/r2_analyze_spatial.py`, and `results/r2/R2_SPATIAL_VARIABILITY_RAW_RESULTS.parquet` were committed together in `974fba3`, and neither the YAML nor the analysis plan explicitly defined whether C2's `'minimum uniform shedding Q95'` referred to the 25-design R1 nondominated shedding front (`min Q95 = 1367.78 kg m-1`, `24x20d0`), the 26-design S0 low-retention set (`min Q95 = 1367.78 kg m-1`, `24x20d0`), or all 88 S0 active-shedding uniform designs (`min Q95 = 393.43 kg m-1`, `24x32d1`). Furthermore, direct `'retaining-segment release'` in C3 is unobserved in `simulate_v2` outputs (eave-level `S_event,max > 91.86 kg m-1` is an un-prespecified proxy). Provenance was therefore classified as `INDETERMINATE_FROM_PRE_RESULT_RECORDS`. Under the eave proxy, C2 is `False` (gate not triggered) for the 25/26-design sets and `True` (gate triggered) for the 88-design set. Conservatively executing a pre-specified post-hoc bounded stochastic NSGA-II Q95 sensitivity (`revision_r2/R2_BRANCH_B_SENSITIVITY_SPEC.yaml`, `scripts/r2_branch_b_sensitivity.py`) evaluated on 100 independent unseen paired realizations under `S5_combined_mid` showed exhaustive uniform roofs remained at `0/13,200` strict joint attainment (`min S_Q95 = 334.4 kg m-1`, `24x33d1`), whereas 3 discovered graded designs achieved `S_Q95 <= 91.9 kg m-1` (best: `5x13d1;4x13d2;8x13d1;4x13d2;3x13d0`, `P_int = 0.990`, `S_Q95 = 39.3 kg m-1`, Q95 HV gain `+0.0094`). Primary fixed-design metrics (`0/13,200`, `59/100`, `97/100` vs `69/100` [`24x34d1`], `94/100` vs `48/100`) and raw Parquet remain untouched; the bounded stochastic reoptimization is reported explicitly as a post-hoc sensitivity that does not claim exhaustive Pareto coverage.

