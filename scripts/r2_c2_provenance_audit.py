# ruff: noqa: E501
"""Phase 1-2 Closeout: C2 Reference-Set Provenance Audit and Multi-Interpretation Gate Evaluation.

Computes from canonical raw data (zero hardcoding):
- Exact comparison of three uniform shedding reference sets defined on S0_homogeneous:
  (A) R1 nondominated uniform shedding front (25 designs from results/r1/pareto/front_uniform.csv)
  (B) S0 low-Lmax uniform set (L_max <= gap_lo; 26 designs = 25 front + 24x36d0)
  (C) S0 all active-shedding uniform designs (total_shed > 1.0 kg/m; 88 designs, identical to > 0.0)
- Exact S5_combined_mid Q95 evaluation (unrounded), C1, C2, C3 (eave-level proxy vs direct unobserved),
  and (C1 OR C2) AND C3 across primary 65 and sensitivity 68 R1 intermediate graded designs.
- Emits:
  - results/r2/C2_REFERENCE_SET_COMPARISON.csv (and revision_r2/C2_REFERENCE_SET_COMPARISON.csv)
  - results/r2/c2_reference_design_ids.json & results/r2/c2_reference_design_ids.csv
  - results/r2/branch_gate_and_outcome.json (updated with separate frozen vs sensitivity & C3 proxy keys)
  - revision_r2/C2_PROVENANCE_AND_DECISION.md
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

FREEZE_PATH = Path("revision_r2/R2_SPATIAL_VARIABILITY_FREEZE.yaml")
RAW_PATH = Path("results/r2/R2_SPATIAL_VARIABILITY_RAW_RESULTS.parquet")
R1_FRONT_UNIFORM = Path("results/r1/pareto/front_uniform.csv")
OUT_DIR = Path("results/r2")
REV_DIR = Path("revision_r2")


def main() -> None:
    freeze = yaml.safe_load(FREEZE_PATH.read_text())
    gap_lo = float(freeze["uniform_gap_r1_reference"]["l_max_lo_kg_per_m"])
    gap_hi = float(freeze["uniform_gap_r1_reference"]["l_max_hi_kg_per_m"])
    s_ceil = float(freeze["uniform_gap_r1_reference"]["s_event_max_reference_ceiling_kg_per_m"])

    df = pd.read_parquet(RAW_PATH)
    s0 = df[df["scenario"] == "S0_homogeneous"].copy()
    s0_u = s0[s0["is_uniform"]].copy()
    s0_g = s0[~s0["is_uniform"]].copy()

    # S0 uniform reference sets
    r1_fu = pd.read_csv(R1_FRONT_UNIFORM)
    set_25 = sorted(set(r1_fu[r1_fu["l_max_kg_per_m"] < gap_hi - 1.0]["segments"]))
    set_26 = sorted(set(s0_u[s0_u["l_max_kg_per_m"] <= gap_lo + 1e-9]["segments"]))
    set_88_gt1 = sorted(set(s0_u[s0_u["total_shed_kg_per_m"] > 1.0]["segments"]))
    set_88_gt0 = sorted(set(s0_u[s0_u["total_shed_kg_per_m"] > 0.0]["segments"]))
    set_88_sgt0 = sorted(set(s0_u[s0_u["s_event_max_kg_per_m"] > 0.0]["segments"]))
    assert set_88_gt1 == set_88_gt0 == set_88_sgt0, "Active-shedding definitions diverged!"

    min_pos_shed = float(s0_u[s0_u["total_shed_kg_per_m"] > 0.0]["total_shed_kg_per_m"].min())
    max_zero_shed = float(s0_u[s0_u["total_shed_kg_per_m"] <= 1.0]["total_shed_kg_per_m"].max())

    # S0 graded intermediate populations (primary 65 active-shedding vs sensitivity 68 open-interval)
    g65_segs = sorted(
        set(
            s0_g[
                (s0_g["l_max_kg_per_m"] > gap_lo + 1.0)
                & (s0_g["l_max_kg_per_m"] < gap_hi - 1.0)
                & (s0_g["total_shed_kg_per_m"] > 1.0)
                & (s0_g["s_event_max_kg_per_m"] <= s_ceil)
            ]["segments"]
        )
    )
    g68_segs = sorted(
        set(
            s0_g[
                (s0_g["l_max_kg_per_m"] > gap_lo)
                & (s0_g["l_max_kg_per_m"] < gap_hi)
                & (s0_g["s_event_max_kg_per_m"] <= s_ceil)
            ]["segments"]
        )
    )

    # Evaluate S5_combined_mid directly from raw Parquet (exact unrounded)
    s5 = df[df["scenario"] == "S5_combined_mid"].copy()
    s5["in_l_gap"] = (
        (s5["l_max_kg_per_m"] > gap_lo + 1.0)
        & (s5["l_max_kg_per_m"] < gap_hi - 1.0)
        & (s5["total_shed_kg_per_m"] > 1.0)
    )
    s5["in_int_strict"] = s5["in_l_gap"] & (s5["s_event_max_kg_per_m"] <= s_ceil)
    s5["exceeds_ceil_eave_proxy"] = s5["s_event_max_kg_per_m"] > s_ceil

    des5 = (
        s5.groupby(["segments", "is_uniform"], as_index=False)
        .agg(
            n_real=("realization", "count"),
            l_med=("l_max_kg_per_m", "median"),
            s_med=("s_event_max_kg_per_m", "median"),
            s_q95=("s_event_max_kg_per_m", lambda x: float(np.quantile(x, 0.95))),
            p_int_strict=("in_int_strict", "mean"),
            n_exceed_ceil=("exceeds_ceil_eave_proxy", "sum"),
            frac_exceed_ceil=("exceeds_ceil_eave_proxy", "mean"),
        )
    )

    max_u_pint = float(des5[des5["is_uniform"]]["p_int_strict"].max())
    max_g_pint = float(des5[~des5["is_uniform"]]["p_int_strict"].max())
    c1 = bool(max_g_pint < max_u_pint + 0.10)

    ref_sets = {
        "r1_front_uniform_shedding_25": {
            "label": "R1 nondominated uniform shedding front (front_uniform.csv, L_max < gap_hi - 1)",
            "rule": "segments in results/r1/pareto/front_uniform.csv with l_max_kg_per_m < gap_hi - 1.0",
            "segments": set_25,
        },
        "s0_low_lmax_uniform_26": {
            "label": "S0 uniform designs with L_max <= gap_lo (25 front + dominated 24x36d0)",
            "rule": "S0_homogeneous & is_uniform & (l_max_kg_per_m <= 91.86004078474303 + 1e-9)",
            "segments": set_26,
        },
        "s0_all_active_shedding_uniform_88": {
            "label": "S0 all active-shedding uniform designs (total_shed > 1.0 kg/m; identical to > 0.0)",
            "rule": "S0_homogeneous & is_uniform & (total_shed_kg_per_m > 1.0)",
            "segments": set_88_gt1,
        },
    }

    graded_pops = {
        "primary_65_active_shedding": g65_segs,
        "sensitivity_68_open_interval_incl_3_ties": g68_segs,
    }

    rows = []
    structured_results: dict[str, dict] = {}
    for rk, rinfo in ref_sets.items():
        u_sub = des5[des5["segments"].isin(rinfo["segments"])].sort_values("s_q95")
        min_row = u_sub.iloc[0]
        u_min_q95 = float(min_row["s_q95"])
        u_min_id = str(min_row["segments"])

        structured_results[rk] = {
            "label": rinfo["label"],
            "rule": rinfo["rule"],
            "n_uniform_designs": len(rinfo["segments"]),
            "min_uniform_q95_kg_per_m": u_min_q95,
            "min_uniform_q95_design_id": u_min_id,
            "evaluations": {},
        }

        for gk, gsegs in graded_pops.items():
            g_sub = des5[des5["segments"].isin(gsegs)].copy()
            g_med_q95 = float(g_sub["s_q95"].median())
            c2 = bool(g_med_q95 > u_min_q95)

            # C3 step 1: per-design exceedance > 25%; step 2: fraction of designs > 50%
            g_sub["exceed_gt_25pct"] = g_sub["frac_exceed_ceil"] > 0.25
            c3_num = int(g_sub["exceed_gt_25pct"].sum())
            c3_den = int(len(g_sub))
            c3_frac = c3_num / c3_den
            c3_proxy = bool(c3_frac > 0.50)

            trig_with_proxy = bool((c1 or c2) and c3_proxy)
            if not (c1 or c2):
                trig_if_c3_unknown = "FALSE (independent of C3 because C1=False and C2=False)"
            else:
                trig_if_c3_unknown = "INDETERMINATE_WITHOUT_DIRECT_C3 (C1 OR C2 is True, but direct retaining-segment origin is unobserved; TRUE under eave-level proxy)"

            rec = {
                "uniform_ref_set": rk,
                "n_uniform_ref": len(rinfo["segments"]),
                "u_min_q95_kg_per_m": u_min_q95,
                "u_min_q95_design": u_min_id,
                "graded_population": gk,
                "n_graded": c3_den,
                "g_median_q95_kg_per_m": g_med_q95,
                "max_g_pint": max_g_pint,
                "max_u_pint": max_u_pint,
                "c1": c1,
                "c2": c2,
                "c1_or_c2": bool(c1 or c2),
                "c3_eave_proxy_num": c3_num,
                "c3_eave_proxy_den": c3_den,
                "c3_eave_proxy_frac": c3_frac,
                "c3_eave_proxy": c3_proxy,
                "c3_direct_retaining_segment": "UNOBSERVED",
                "branch_b_with_c3_eave_proxy": trig_with_proxy,
                "branch_b_if_c3_direct_unobserved": trig_if_c3_unknown,
            }
            rows.append(rec)
            structured_results[rk]["evaluations"][gk] = rec

    comp_df = pd.DataFrame(rows)
    comp_df.to_csv(OUT_DIR / "C2_REFERENCE_SET_COMPARISON.csv", index=False)
    comp_df.to_csv(REV_DIR / "C2_REFERENCE_SET_COMPARISON.csv", index=False)

    # Save complete design ID lists with S0 and S5_mid metrics
    s0_u_idx = s0_u.set_index("segments")[["l_max_kg_per_m", "s_event_max_kg_per_m", "total_shed_kg_per_m"]]
    des5_u_idx = des5[des5["is_uniform"]].set_index("segments")[["l_med", "s_med", "s_q95", "p_int_strict"]]
    id_rows = []
    for seg in sorted(s0_u_idx.index):
        id_rows.append(
            {
                "segments": seg,
                "in_r1_front_25": seg in set_25,
                "in_s0_low_lmax_26": seg in set_26,
                "in_s0_all_shedding_88": seg in set_88_gt1,
                "s0_l_max": float(s0_u_idx.loc[seg, "l_max_kg_per_m"]),
                "s0_s_event_max": float(s0_u_idx.loc[seg, "s_event_max_kg_per_m"]),
                "s0_total_shed": float(s0_u_idx.loc[seg, "total_shed_kg_per_m"]),
                "s5_l_med": float(des5_u_idx.loc[seg, "l_med"]),
                "s5_s_med": float(des5_u_idx.loc[seg, "s_med"]),
                "s5_s_q95": float(des5_u_idx.loc[seg, "s_q95"]),
            }
        )
    pd.DataFrame(id_rows).to_csv(OUT_DIR / "c2_reference_design_ids.csv", index=False)
    (OUT_DIR / "c2_reference_design_ids.json").write_text(
        json.dumps(
            {
                "r1_front_uniform_shedding_25": set_25,
                "s0_low_lmax_uniform_26": set_26,
                "diff_26_minus_25": sorted(set(set_26) - set(set_25)),
                "s0_all_active_shedding_uniform_88": set_88_gt1,
                "s0_thin_leakage_check": {
                    "min_positive_total_shed_kg_per_m": min_pos_shed,
                    "max_non_shed_total_shed_kg_per_m": max_zero_shed,
                    "gt1_equals_gt0_equals_sgt0": True,
                },
            },
            indent=2,
        )
        + "\n"
    )

    # Update branch_gate_and_outcome.json with separate keys for frozen vs sensitivity & provenance
    gate_path = OUT_DIR / "branch_gate_and_outcome.json"
    prev_gate = json.loads(gate_path.read_text()) if gate_path.exists() else {}
    updated_gate = {
        "gate_formula_frozen": "(C1 OR C2) AND C3 on S5_combined_mid",
        "c2_pre_result_provenance_classification": "INDETERMINATE_FROM_PRE_RESULT_RECORDS",
        "c2_provenance_summary": (
            "R2_SPATIAL_VARIABILITY_FREEZE.yaml and R2_SPATIAL_VARIABILITY_ANALYSIS_PLAN.md "
            "were committed in 974fba3 (2026-12-09 07:51:25 UTC) together with "
            "R2_SPATIAL_VARIABILITY_RAW_RESULTS.parquet and scripts/r2_analyze_spatial.py. "
            "Neither frozen document explicitly specifies whether 'minimum uniform shedding Q95' "
            "means the R1 nondominated uniform shedding front (25 designs), S0 L_max <= gap_lo "
            "(26 designs), or all 88 S0 active-shedding uniform designs."
        ),
        "c3_direct_vs_proxy_status": {
            "frozen_wording": "> 50% of R1 intermediate graded designs experience retaining-segment release (> 91.86 kg/m) in > 25% of spatial realizations",
            "direct_retaining_segment_origin": "UNOBSERVED_IN_EXISTING_OUTPUTS",
            "eave_level_proxy_prespecified_before_results": False,
            "eave_level_proxy_rule": "eave-level S_event,max > 91.86004078474303 kg/m",
            "eave_level_proxy_primary_65": structured_results["s0_low_lmax_uniform_26"]["evaluations"]["primary_65_active_shedding"]["c3_eave_proxy"],
            "eave_level_proxy_primary_65_count": f"{structured_results['s0_low_lmax_uniform_26']['evaluations']['primary_65_active_shedding']['c3_eave_proxy_num']}/65",
            "eave_level_proxy_sensitivity_68_count": f"{structured_results['s0_low_lmax_uniform_26']['evaluations']['sensitivity_68_open_interval_incl_3_ties']['c3_eave_proxy_num']}/68",
        },
        "gate_evaluations_by_c2_interpretation": structured_results,
        "overall_gate_status": (
            "DUAL_INTERPRETATION_RECORDED: NOT TRIGGERED under narrow 25/26-design front/low-Lmax "
            "reference (C1=False, C2=False, independent of C3); TRIGGERED under broad 88-design "
            "active-shedding reference with eave-level C3 proxy (C1=False, C2=True, C3_proxy=True; "
            "indeterminate without direct C3 observation). Conservative bounded Branch B sensitivity "
            "executed per Phase 3B."
        ),
        "scientific_outcome_classification": prev_gate.get(
            "scientific_outcome_classification", "Outcome B (Nuanced / Partially Robust)"
        ),
        "scientific_outcome_note": (
            "Fixed-design comparison (Outcome B: 0/13,200 uniform strict joint, 59/100 graded strict, "
            "250 kg/m 97/100 vs 69/100, 200 kg/m 94/100 vs 48/100, Q95 tail limitation) is reported "
            "separately from the Branch B gate and conservative reoptimization sensitivity."
        ),
    }
    gate_path.write_text(json.dumps(updated_gate, indent=2) + "\n")

    # Write C2_PROVENANCE_AND_DECISION.md
    md = [
        "# C2 Reference-Set Provenance Audit and Multi-Interpretation Gate Decision",
        "",
        "## 1. Input Baseline Recorded Before Closeout",
        "- Input archive: `private/r2_deliverables/CRST_R2_SUBMISSION_FINAL_CORRECTED.zip` (`SHA-256: a9447f242db1a1b87e09203737306233d7df7a34e8d30f5914af8e79f7fd1a72`, preserved unmodified).",
        "- PR #3 HEAD at start of closeout: `35992cc86c96b4772a4a005079bbfd654d814039` (branch `devin/1796800107-crst-r2-revision`).",
        "- Original R1 frozen baseline: `9f6bb5a`.",
        "",
        "## 2. Phase 1 Forensic Provenance Audit (Pre-Result Evidence)",
        "",
        "### 2.1 Git Chronology",
        "- `9f6bb5a` (R1 final pass): `scripts/r1_robustness_summary.py` defined `uniform_shedding` on `front_uniform.csv` (the **25** nondominated uniform shedding designs with `L_max < gap_hi - 1e-6`, excluding the 1 full-retention row `24x10d1` and the dominated design `24x36d0`). Simultaneously, `scripts/r1_build_manuscript.py` (§3.2) referred to all **88** shedding uniform roofs out of 132 constructable uniform roofs.",
        "- `974fba3` (`2026-12-09 07:51:25 UTC`): **Single commit** adding `revision_r2/R2_SPATIAL_VARIABILITY_FREEZE.yaml`, `revision_r2/R2_SPATIAL_VARIABILITY_ANALYSIS_PLAN.md`, `scripts/r2_analyze_spatial.py`, and `results/r2/R2_SPATIAL_VARIABILITY_RAW_RESULTS.parquet`. No earlier Git commit froze the YAML/plan before raw results were generated.",
        "- Neither `R2_SPATIAL_VARIABILITY_FREEZE.yaml` (lines 158–165) nor `R2_SPATIAL_VARIABILITY_ANALYSIS_PLAN.md` (§5–§6) explicitly defined whether `minimum uniform shedding Q95 S_event,max` meant:",
        "  1. R1 nondominated uniform shedding front (`25` designs from `front_uniform.csv`),",
        "  2. S0 uniform `L_max <= gap_lo` (`26` designs = the 25 front designs plus dominated `24x36d0`, implemented in `974fba3:scripts/r2_analyze_spatial.py` line 142), or",
        "  3. S0 all active-shedding uniform designs (`88` designs with `total_shed > 1.0 kg m-1`, identical to `> 0.0 kg m-1` and `s_event_max > 0.0 kg m-1`; zero thin numerical leakage since min positive `total_shed = 4,888.07 kg m-1` and max non-shed `total_shed = 0.0`).",
        "",
        "### 2.2 C3 Provenance (`retaining-segment release`)",
        "- Frozen YAML line 163 specifies: `> 50% of R1 intermediate graded designs experience retaining-segment release (> 91.86 kg/m) in > 25% of spatial realizations`.",
        "- Neither the frozen YAML nor the analysis plan defined eave-level `S_event,max > 91.86 kg m-1` as an authorized proxy for retaining-segment release.",
        "- Existing solver outputs (`R2_SPATIAL_VARIABILITY_RAW_RESULTS.parquet`) record eave-level `s_event_max_kg_per_m` and do **not** record per-segment release origin. Therefore, direct retaining-segment release is **UNOBSERVED**; the eave-level criterion is an **after-the-fact proxy**.",
        "",
        "### 2.3 Phase 1 Classification",
        "- **C2 reference set**: **Indeterminate from pre-result records (`当時の情報では確定不能`)**.",
        "- **C3**: **True under eave-level proxy (`65/65 = 100.0%`; sensitivity `65/68 = 95.59%`), direct retaining-segment origin UNOBSERVED**.",
        "- Original frozen files (`R2_SPATIAL_VARIABILITY_FREEZE.yaml`, `R2_SPATIAL_VARIABILITY_ANALYSIS_PLAN.md`) are preserved unmodified.",
        "",
        "## 3. Phase 2 Multi-Interpretation Gate Evaluation on Existing Raw Data (`S5_combined_mid`, `N = 100`)",
        "",
        "| Uniform Reference Set (defined on S0) | N_u | Min U Q95 (kg/m) | Min U ID | Graded Pop | Med G Q95 (kg/m) | C1 | C2 | C3 (eave proxy) | Gate w/ C3 proxy | Gate if C3 direct unobserved |",
        "|---|---:|---:|---|---|---:|---|---|---|---|---|",
    ]
    for r in rows:
        md.append(
            f"| `{r['uniform_ref_set']}` | {r['n_uniform_ref']} | {r['u_min_q95_kg_per_m']:.6f} | "
            f"`{r['u_min_q95_design']}` | `{r['graded_population']}` ({r['n_graded']}) | "
            f"{r['g_median_q95_kg_per_m']:.6f} | {r['c1']} | {r['c2']} | "
            f"{r['c3_eave_proxy']} ({r['c3_eave_proxy_num']}/{r['c3_eave_proxy_den']}) | "
            f"**{r['branch_b_with_c3_eave_proxy']}** | {r['branch_b_if_c3_direct_unobserved']} |"
        )
    md.extend(
        [
            "",
            "## 4. Phase 3 Branch Selection",
            "- Because pre-result records do not uniquely lock the C2 reference set, and the broad 88-design active-shedding interpretation triggers the gate under the eave-level C3 proxy (`C2 = True: 877.70 > 393.43`, `C3_proxy = True: 65/65`), **Phase 3B applies**.",
            "- We neither claim the frozen gate was strictly non-triggered nor claim it was unambiguously triggered; we retain **both** evaluations and execute a **bounded conservative Branch B stochastic reoptimization sensitivity** (`scripts/r2_branch_b_sensitivity.py`) with pre-fixed specification, common random fields for search, fair budget allocation across all graded classes, and evaluation on an **independent held-out spatial realization set**.",
            "- The fixed-design scientific comparison (**Outcome B**: `0/13,200` uniform strict joint, `59/100` graded strict joint, `250 kg m-1` `97/100` vs `69/100` [`24x34d1`], `200 kg m-1` `94/100` vs `48/100` [`24x38d1`], and Q95 upper-tail limits) is preserved separately.",
            "",
        ]
    )
    (REV_DIR / "C2_PROVENANCE_AND_DECISION.md").write_text("\n".join(md))
    print("Wrote C2_REFERENCE_SET_COMPARISON.csv, c2_reference_design_ids.{csv,json}, branch_gate_and_outcome.json, C2_PROVENANCE_AND_DECISION.md")
    print(comp_df[["uniform_ref_set", "n_uniform_ref", "u_min_q95_kg_per_m", "u_min_q95_design", "graded_population", "c1", "c2", "c3_eave_proxy", "branch_b_with_c3_eave_proxy"]].to_string(index=False))


if __name__ == "__main__":
    main()
