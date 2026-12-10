# R2 Hostile Scientific Review Audit (Targeted Corrections Synchronized)

## 1. Attack Surface & Resolution Summary

1. **Design-range & segment-count inconsistency (`0–20°`, `0–45°`, `up to 8 segments`, class names)**
   - *Resolution*: Reconciled directly against `config/production.yaml` and `src/graded_roof/optimization_v2.py`: `8 m`, `24 cells`, integer slopes `2–45°`, `3` discrete classes (`smooth metal`, `aged coated metal`, `rough retention`), `<= 6` transitions / `<= 7` segments `>= 3 cells (1.0 m)`, `|dtheta| <= 12°`. Section 3.2 corrected to `20–45°` smooth-metal front (`26` pairs) and qualified to the homogeneous nondominated front (`62/132` feasible uniform designs enter the `L_max`-only band as dominated large-release designs). Abstract tightened to `238` words.
2. **Conflating joint attainment with release-only marginal probability, and 200 vs 250 kg/m threshold provenance**
   - *Resolution*: Separated all four metric families (`L_max`-only, strict joint `P_int`, pre-specified relaxed joint `P_int,250`, supplemental relaxed joint `P_int,200`, release-only marginal) across code, JSON audit, Figure 9, Table 4, Abstract, Methods, Results, Conclusions, Highlights, Cover Letter, and Reviewer Responses. Zero-buffer sensitivity disclosed (`6,201/13,200 = 47.0%`, uniform `P_int,200 = 0.500`, uniform `P_int,250 = 0.690`, strict uniform `0/13,200`). Deviation documented in `analysis_deviations.md` (#20).
3. **Invalid pooled binomial upper bound (`0.00023`) on correlated common-random-field entries**
   - *Resolution*: Removed `0.00023` everywhere. Explicitly state `0/13,200` are `132 designs × 100 paired common-random-field realizations` (not independent Bernoulli trials); retained per-design exact one-sided 95% Monte Carlo upper bound `0.030` conditioned on `N = 100` independent realizations for a given design, explicitly noting zero observations do not prove impossibility.
4. **Frozen Branch B gate mis-implementation**
   - *Resolution*: Re-implemented exact frozen `(C1 OR C2) AND C3` in `scripts/r2_analyze_spatial.py` with 11 unit tests (`tests/test_r2_spatial_metrics_and_gate.py`). `C1 = False` (`0.590 < 0.100`), `C2 = False` (`877.70 > 1367.78` against the frozen 26 S0 uniform front shedding designs), `C3 = True` (`65/65 = 100%`; sensitivity `65/68 = 95.59%`, eave-level `S_event,max > 91.86` proxy explicitly disclosed) -> `branch_b_triggered = False`. Per-design C3 evidence saved in `results/r2/branch_gate_c3_per_design.csv`; prior bug logged in `analysis_deviations.md` (#21).
5. **Overclaimed terminology (`worst-case Q95`, `timestep-independent`, joint vs single-factor held-out checks)**
   - *Resolution*: Replaced `worst-case Q95` with `upper-tail (95th-percentile, Q95)` (explicitly noting Q95 is neither a maximum nor a worst-case guarantee); replaced `timestep-independent` with `event-based physical release metric (defined without direct dependence on timestep width)`; explicitly described the two separate single-factor held-out checks (`48 cells @ dt=1.0h` and `dt=0.25h @ 24 cells`); noted that distinct designs achieve best `S_med` vs best `S_Q95`.
6. **Tracked-change baseline provenance**
   - *Resolution*: Marked `基準確認待ち` (pending author confirmation of exact Editorial Manager submitted R1 DOCX). Candidate baseline `manuscript_R1_author_year_citations_ONLY.docx` (`SHA-256: 6262bd7917dac79b...`) produces 0 accepted-text mismatches against clean R2, but unconditional READY is withheld until author confirms or supplies the exact submitted R1 file.

## 2. Verdict
- **CONDITIONAL READY** (zero unresolved scientific or internal-consistency defects; Tracked DOCX baseline confirmation and PR merge remain author actions).
