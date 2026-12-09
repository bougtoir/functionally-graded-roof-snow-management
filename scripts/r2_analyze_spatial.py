"""Phase 8-10: Analyze R2 paired spatial variability factorial results.

Computes:
- Scenario-level summary (`revision_r2/R2_SPATIAL_VARIABILITY_SUMMARY.csv`)
- Design-level summary (`results/r2/design_level_summary.csv`)
- Realization-level vs expected/median design-level vs Q95 design-level gap analysis
- Frozen Branch A / Branch B reoptimization gate evaluation
- Frozen Outcome A / B / C / D classification
- Narrative report (`revision_r2/R2_SPATIAL_GAP_ANALYSIS.md`)
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

FREEZE_PATH = Path("revision_r2/R2_SPATIAL_VARIABILITY_FREEZE.yaml")
RAW_PATH = Path("results/r2/R2_SPATIAL_VARIABILITY_RAW_RESULTS.parquet")
OUT_DIR = Path("results/r2")
REV_DIR = Path("revision_r2")


def _pareto_mask(l_vals: np.ndarray, s_vals: np.ndarray) -> np.ndarray:
    """True for nondominated (min L, min S) points."""
    n = len(l_vals)
    keep = np.ones(n, dtype=bool)
    order = np.lexsort((s_vals, l_vals))
    best_s = np.inf
    for idx in order:
        if s_vals[idx] < best_s - 1e-9:
            best_s = s_vals[idx]
        else:
            keep[idx] = False
    return keep


def _normalized_hv(l_vals: np.ndarray, s_vals: np.ndarray, l_ref: float, s_ref: float) -> float:
    if len(l_vals) == 0:
        return 0.0
    mask = _pareto_mask(l_vals, s_vals)
    ln = np.clip(l_vals[mask] / l_ref, 0.0, 1.0)
    sn = np.clip(s_vals[mask] / s_ref, 0.0, 1.0)
    order = np.argsort(ln)
    ln, sn = ln[order], sn[order]
    hv = 0.0
    prev_s = 1.0
    for x, y in zip(ln, sn, strict=True):
        if y < prev_s:
            hv += (1.0 - x) * (prev_s - y)
            prev_s = y
    return float(hv)


def main() -> None:
    freeze = yaml.safe_load(FREEZE_PATH.read_text())
    df = pd.read_parquet(RAW_PATH)

    gap_lo = float(freeze["uniform_gap_r1_reference"]["l_max_lo_kg_per_m"])
    gap_hi = float(freeze["uniform_gap_r1_reference"]["l_max_hi_kg_per_m"])
    s_ceil = float(freeze["uniform_gap_r1_reference"]["s_event_max_reference_ceiling_kg_per_m"])

    # Reference point for normalized hypervolume (common across all scenarios)
    l_ref = max(float(df["l_max_kg_per_m"].max()) * 1.05, 8000.0)
    s_ref = max(float(df["s_event_max_kg_per_m"].max()) * 1.05, 8000.0)

    # Strictly interior intermediate L_max band (1 kg/m tolerance around R1 endpoints,
    # and excluding zero-shedding full-retention realizations where total_shed <= 1 kg/m,
    # which would otherwise falsely count lower-snowfall S8 full-retention runs as intermediate).
    df["in_l_gap"] = (
        (df["l_max_kg_per_m"] > gap_lo + 1.0)
        & (df["l_max_kg_per_m"] < gap_hi - 1.0)
        & (df["total_shed_kg_per_m"] > 1.0)
    )
    df["in_int_strict"] = df["in_l_gap"] & (df["s_event_max_kg_per_m"] <= s_ceil)
    df["in_int_200"] = df["in_l_gap"] & (df["s_event_max_kg_per_m"] <= 200.0)
    df["in_int_500"] = df["in_l_gap"] & (df["s_event_max_kg_per_m"] <= 500.0)

    # Identify R1 nominal intermediate graded designs (from S0_homogeneous)
    s0 = df[df["scenario"] == "S0_homogeneous"]
    r1_int_graded = set(s0[(~s0["is_uniform"]) & s0["in_int_strict"]]["segments"])

    # Design-level aggregation per scenario
    des = (
        df.groupby(["scenario", "segments", "is_uniform", "primary_class"], as_index=False)
        .agg(
            n_real=("realization", "count"),
            l_mean=("l_max_kg_per_m", "mean"),
            l_med=("l_max_kg_per_m", "median"),
            l_q95=("l_max_kg_per_m", lambda x: float(np.quantile(x, 0.95))),
            l_sd=("l_max_kg_per_m", "std"),
            s_mean=("s_event_max_kg_per_m", "mean"),
            s_med=("s_event_max_kg_per_m", "median"),
            s_q95=("s_event_max_kg_per_m", lambda x: float(np.quantile(x, 0.95))),
            s_sd=("s_event_max_kg_per_m", "std"),
            w1h_med=("s_window_1h_kg_per_m", "median"),
            w1h_q95=("s_window_1h_kg_per_m", lambda x: float(np.quantile(x, 0.95))),
            p_lgap=("in_l_gap", "mean"),
            p_int_strict=("in_int_strict", "mean"),
            p_int_200=("in_int_200", "mean"),
            p_int_500=("in_int_500", "mean"),
            shed_med=("total_shed_kg_per_m", "median"),
            mb_max=("mass_balance_abs_max", "max"),
        )
        .fillna({"l_sd": 0.0, "s_sd": 0.0})
    )
    des["is_r1_int_graded"] = des["segments"].isin(r1_int_graded)
    des["med_in_l_gap"] = (
        (des["l_med"] > gap_lo + 1.0) & (des["l_med"] < gap_hi - 1.0) & (des["shed_med"] > 1.0)
    )
    des["med_in_int_strict"] = des["med_in_l_gap"] & (des["s_med"] <= s_ceil)
    des["med_in_int_200"] = des["med_in_l_gap"] & (des["s_med"] <= 200.0)
    des["q95_in_l_gap"] = (
        (des["l_q95"] > gap_lo + 1.0) & (des["l_q95"] < gap_hi - 1.0) & (des["shed_med"] > 1.0)
    )
    des["q95_in_int_strict"] = des["q95_in_l_gap"] & (des["s_q95"] <= s_ceil)
    des["q95_in_int_200"] = des["q95_in_l_gap"] & (des["s_q95"] <= 200.0)
    des.to_csv(OUT_DIR / "design_level_summary.csv", index=False)

    # Scenario-level summary table
    sc_order = list(freeze["scenarios"].keys())
    summary_rows = []
    for sc in sc_order:
        sub = df[df["scenario"] == sc]
        dsub = des[des["scenario"] == sc]
        u_raw = sub[sub["is_uniform"]]
        g_raw = sub[~sub["is_uniform"]]
        u_des = dsub[dsub["is_uniform"]]
        g_des = dsub[~dsub["is_uniform"]]
        g_r1_int = g_des[g_des["is_r1_int_graded"]]

        # Realization-level in L_max gap S_event,max quantiles
        u_lg = u_raw[u_raw["in_l_gap"]]
        g_lg = g_raw[g_raw["in_l_gap"]]

        # Design-level intermediate S_event,max (for designs whose median L is in gap)
        u_d_lg = u_des[u_des["med_in_l_gap"]]
        g_d_lg = g_des[g_des["med_in_l_gap"]]

        # Uniform shedding Q95 (designs with S0 L_max <= gap_lo)
        u_shed_segs = set(s0[s0["is_uniform"] & (s0["l_max_kg_per_m"] <= gap_lo)]["segments"])
        u_shed_q95_min = float(u_des[u_des["segments"].isin(u_shed_segs)]["s_q95"].min())

        # Hypervolume on median and Q95 design-level fronts
        # Graded design space is the superset (uniform U multi-segment), matching R1 definition
        hv_u_med = _normalized_hv(
            u_des["l_med"].to_numpy(), u_des["s_med"].to_numpy(), l_ref, s_ref
        )
        hv_g_med = _normalized_hv(dsub["l_med"].to_numpy(), dsub["s_med"].to_numpy(), l_ref, s_ref)
        hv_u_q95 = _normalized_hv(
            u_des["l_q95"].to_numpy(), u_des["s_q95"].to_numpy(), l_ref, s_ref
        )
        hv_g_q95 = _normalized_hv(dsub["l_q95"].to_numpy(), dsub["s_q95"].to_numpy(), l_ref, s_ref)

        # Matched-L comparison: for uniform designs with median L in gap, find nearest graded
        # design with median L <= u_l_med + 50 kg/m and compute S_med / S_q95 ratio
        s_med_ratios = []
        s_q95_ratios = []
        for _, ur in u_d_lg.iterrows():
            cand = g_des[g_des["l_med"] <= ur["l_med"] + 50.0]
            if len(cand):
                s_med_ratios.append(float(cand["s_med"].min()) / max(float(ur["s_med"]), 1e-6))
                s_q95_ratios.append(float(cand["s_q95"].min()) / max(float(ur["s_q95"]), 1e-6))

        summary_rows.append(
            {
                "scenario": sc,
                "n_realizations": int(sub["realization"].nunique()),
                "u_real_frac_lgap": float(u_raw["in_l_gap"].mean()),
                "g_real_frac_lgap": float(g_raw["in_l_gap"].mean()),
                "u_real_frac_int_strict": float(u_raw["in_int_strict"].mean()),
                "g_real_frac_int_strict": float(g_raw["in_int_strict"].mean()),
                "u_real_int_strict_count": int(u_raw["in_int_strict"].sum()),
                "g_real_int_strict_count": int(g_raw["in_int_strict"].sum()),
                "u_real_lgap_s_min": float(u_lg["s_event_max_kg_per_m"].min())
                if len(u_lg)
                else np.nan,
                "u_real_lgap_s_med": float(u_lg["s_event_max_kg_per_m"].median())
                if len(u_lg)
                else np.nan,
                "u_real_lgap_s_q95": (
                    float(np.quantile(u_lg["s_event_max_kg_per_m"], 0.95)) if len(u_lg) else np.nan
                ),
                "g_real_lgap_s_min": float(g_lg["s_event_max_kg_per_m"].min())
                if len(g_lg)
                else np.nan,
                "g_real_lgap_s_med": float(g_lg["s_event_max_kg_per_m"].median())
                if len(g_lg)
                else np.nan,
                "g_real_lgap_s_q95": (
                    float(np.quantile(g_lg["s_event_max_kg_per_m"], 0.95)) if len(g_lg) else np.nan
                ),
                "u_des_max_p_int_strict": float(u_des["p_int_strict"].max()),
                "g_des_max_p_int_strict": float(g_des["p_int_strict"].max()),
                "u_des_count_p_int_ge_0p5": int((u_des["p_int_strict"] >= 0.5).sum()),
                "g_des_count_p_int_ge_0p5": int((g_des["p_int_strict"] >= 0.5).sum()),
                "u_des_max_p_int_200": float(u_des["p_int_200"].max()),
                "g_des_max_p_int_200": float(g_des["p_int_200"].max()),
                "u_des_med_in_int_strict": int(u_des["med_in_int_strict"].sum()),
                "g_des_med_in_int_strict": int(g_des["med_in_int_strict"].sum()),
                "u_des_med_in_int_200": int(u_des["med_in_int_200"].sum()),
                "g_des_med_in_int_200": int(g_des["med_in_int_200"].sum()),
                "u_des_q95_in_int_strict": int(u_des["q95_in_int_strict"].sum()),
                "g_des_q95_in_int_strict": int(g_des["q95_in_int_strict"].sum()),
                "u_des_q95_in_int_200": int(u_des["q95_in_int_200"].sum()),
                "g_des_q95_in_int_200": int(g_des["q95_in_int_200"].sum()),
                "u_des_lgap_min_s_med": float(u_d_lg["s_med"].min()) if len(u_d_lg) else np.nan,
                "g_des_lgap_min_s_med": float(g_d_lg["s_med"].min()) if len(g_d_lg) else np.nan,
                "u_des_lgap_min_s_q95": float(u_d_lg["s_q95"].min()) if len(u_d_lg) else np.nan,
                "g_des_lgap_min_s_q95": float(g_d_lg["s_q95"].min()) if len(g_d_lg) else np.nan,
                "g_r1_int_med_s_q95": float(g_r1_int["s_q95"].median())
                if len(g_r1_int)
                else np.nan,
                "g_r1_int_frac_q95_gt_ceil": (
                    float((g_r1_int["s_q95"] > s_ceil).mean()) if len(g_r1_int) else np.nan
                ),
                "u_shed_min_s_q95": u_shed_q95_min,
                "hv_u_med": hv_u_med,
                "hv_g_med": hv_g_med,
                "hv_delta_med": hv_g_med - hv_u_med,
                "hv_u_q95": hv_u_q95,
                "hv_g_q95": hv_g_q95,
                "hv_delta_q95": hv_g_q95 - hv_u_q95,
                "matched_l_s_med_ratio_med": float(np.median(s_med_ratios))
                if s_med_ratios
                else np.nan,
                "matched_l_s_q95_ratio_med": float(np.median(s_q95_ratios))
                if s_q95_ratios
                else np.nan,
                "mass_balance_abs_max": float(sub["mass_balance_abs_max"].max()),
            }
        )

    sum_df = pd.DataFrame(summary_rows)
    sum_df.to_csv(OUT_DIR / "R2_SPATIAL_VARIABILITY_SUMMARY.csv", index=False)
    sum_df.to_csv(REV_DIR / "R2_SPATIAL_VARIABILITY_SUMMARY.csv", index=False)

    # Evaluate frozen Branch B gate on S5_combined_mid
    s5 = sum_df[sum_df["scenario"] == "S5_combined_mid"].iloc[0]
    gate_c1 = bool(s5["g_des_max_p_int_strict"] <= s5["u_des_max_p_int_strict"] + 0.15)
    gate_c2 = bool(s5["g_r1_int_med_s_q95"] > s5["u_shed_min_s_q95"])
    gate_c3 = bool(s5["g_r1_int_frac_q95_gt_ceil"] > 0.70)
    branch_b_triggered = bool(gate_c1 or (gate_c2 and gate_c3))

    # Outcome classification (A/B/C/D)
    s5_p_u = float(s5["u_des_max_p_int_strict"])
    s5_p_g = float(s5["g_des_max_p_int_strict"])
    if s5_p_g >= 0.80 and s5_p_u <= 0.10:
        outcome = "Outcome A (Strongly Robust)"
    elif s5_p_g > s5_p_u + 0.15:
        outcome = "Outcome B (Nuanced / Partially Robust)"
    elif s5_p_g > s5_p_u + 0.05:
        outcome = "Outcome C (Substantially Weakened)"
    else:
        outcome = "Outcome D (Not Retained)"

    decision = {
        "primary_scenario": "S5_combined_mid",
        "u_des_max_p_int_strict": s5_p_u,
        "g_des_max_p_int_strict": s5_p_g,
        "g_r1_int_med_s_q95": float(s5["g_r1_int_med_s_q95"]),
        "u_shed_min_s_q95": float(s5["u_shed_min_s_q95"]),
        "g_r1_int_frac_q95_gt_ceil": float(s5["g_r1_int_frac_q95_gt_ceil"]),
        "gate_c1_p_int_collapse": gate_c1,
        "gate_c2_med_q95_gt_u_shed": gate_c2,
        "gate_c3_frac_q95_gt_ceil_gt_0p70": gate_c3,
        "branch_b_triggered": branch_b_triggered,
        "outcome": outcome,
    }
    (OUT_DIR / "branch_gate_and_outcome.json").write_text(json.dumps(decision, indent=2) + "\n")

    # Best designs under S5_combined_mid
    d5 = des[des["scenario"] == "S5_combined_mid"]
    top_g = (
        d5[~d5["is_uniform"]]
        .sort_values(["p_int_strict", "s_q95"], ascending=[False, True])
        .head(10)
    )
    top_u = d5[d5["is_uniform"] & d5["med_in_l_gap"]].sort_values("s_med").head(10)

    # Write R2_SPATIAL_GAP_ANALYSIS.md  # noqa: E501
    md = [
        "# R2 Spatial Variability & Uniform-Gap Analysis (Phases 8–10)",
        "",
        "## 1. Frozen Reference & Experimental Scope",
        "",
        f"- R1 uniform intermediate `L_max` gap: `({gap_lo:.2f}, {gap_hi:.2f}) kg m-1`; "
        f"uniform shedding reference ceiling: `S_event,max <= {s_ceil:.2f} kg m-1`.",
        "- Catalog evaluated under paired common random fields: **132 constructable uniform "
        "designs** + **185 unique R1 nondominated graded designs** = **317 designs** across "
        f"**12 scenarios** (total `{len(df):,}` design-realization rows; "
        f"`{len(df) * 3:,}` winter simulations).",
        f"- Maximum mass-balance error across all `{len(df) * 3:,}` winter simulations: "
        f"`{df['mass_balance_abs_max'].max():.2e} kg m-1`.",
        "",
        "## 2. Primary Finding & Frozen Outcome Classification",
        "",
        f"- **Classified Outcome**: **{outcome}**",
        f"- **Branch B Reoptimization Gate**: "
        f"`{'TRIGGERED' if branch_b_triggered else 'NOT TRIGGERED'}` "
        f"(C1 `max P_int` collapse: `{gate_c1}`; C2 median graded Q95 > uniform shedding Q95: "
        f"`{gate_c2}`; C3 >70% of R1 intermediate graded designs exceed strict ceiling at Q95: "
        f"`{gate_c3}`).",
        "",
        "### Core Physical Mechanism (B vs D under `S5_combined_mid`, N = 100 paired realizations)",
        "",
        "1. **Uniform roofs DO enter the intermediate `L_max` band under natural spatial "
        f"variability**: `{s5['u_real_frac_lgap'] * 100:.1f}%` of uniform realizations fall "
        f"inside `L_max in ({gap_lo:.1f}, {gap_hi:.1f}) kg m-1`.",
        "2. **However, uniform intermediate `L_max` states do NOT achieve low-release "
        f"intermediate control**: only `{int(s5['u_real_int_strict_count'])}` of "
        f"`{int(132 * s5['n_realizations'])}` uniform realizations "
        f"(`{s5['u_real_frac_int_strict'] * 100:.2f}%`, max design-level `P_int = {s5_p_u:.3f}`) "
        f"satisfy `S_event,max <= {s_ceil:.2f} kg m-1`. When uniform roofs occupy the `L_max` "
        f"gap, their realization-level `S_event,max` has median `{s5['u_real_lgap_s_med']:.1f} "
        f"kg m-1` and Q95 `{s5['u_real_lgap_s_q95']:.1f} kg m-1` (minimum design-level median "
        f"`S_event,max = {s5['u_des_lgap_min_s_med']:.1f} kg m-1`, minimum design-level Q95 = "
        f"`{s5['u_des_lgap_min_s_q95']:.1f} kg m-1`).",
        "3. **Deliberate spatial grading retains a substantial advantage in both strict "
        "intermediate reliability and release containment, but is NOT immune to spatial "
        f"variability**: best graded designs reach strict `P_int = {s5_p_g:.3f}` (and "
        f"`P(S <= 200) = {s5['g_des_max_p_int_200']:.3f}` vs `{s5['u_des_max_p_int_200']:.3f}` "
        f"for uniform), with design-level median `S_event,max` down to "
        f"`{s5['g_des_lgap_min_s_med']:.1f} kg m-1` and Q95 down to "
        f"`{s5['g_des_lgap_min_s_q95']:.1f} kg m-1`. Yet across all 185 R1 graded designs "
        f"(and specifically the `{len(r1_int_graded)}` R1 nominal intermediate graded designs), "
        f"`{s5['g_r1_int_frac_q95_gt_ceil'] * 100:.1f}%` exceed the strict `{s_ceil:.1f} kg m-1` "
        f"ceiling at Q95 (median Q95 = `{s5['g_r1_int_med_s_q95']:.1f} kg m-1`).",
        "",
        "## 3. Scenario-by-Scenario Summary",
        "",
        "| Scenario | N | U frac L-gap | U max P_int | G max P_int | U min S_med (L-gap) | "
        "G min S_med (L-gap) | U min S_Q95 (L-gap) | G min S_Q95 (L-gap) | "
        "HV delta (med) | HV delta (Q95) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for _, r in sum_df.iterrows():
        md.append(
            f"| `{r['scenario']}` | {int(r['n_realizations'])} | {r['u_real_frac_lgap']:.3f} | "
            f"{r['u_des_max_p_int_strict']:.3f} | {r['g_des_max_p_int_strict']:.3f} | "
            f"{r['u_des_lgap_min_s_med']:.1f} | {r['g_des_lgap_min_s_med']:.1f} | "
            f"{r['u_des_lgap_min_s_q95']:.1f} | {r['g_des_lgap_min_s_q95']:.1f} | "
            f"{r['hv_delta_med']:+.4f} | {r['hv_delta_q95']:+.4f} |"
        )

    md.extend(
        [
            "",
            "## 4. Top Graded Designs vs Lowest-Release Uniform Designs (`S5_combined_mid`)",
            "",
            "### Top 10 Graded Designs by Strict Intermediate Reliability (`P_int`)",
            "",
            "| Segments | Class | P_int (<=91.9) | P(<=200) | "
            "L_med (kg/m) | S_med (kg/m) | S_Q95 (kg/m) |",
            "|---|---|---:|---:|---:|---:|---:|",
        ]
    )
    for _, r in top_g.iterrows():
        md.append(
            f"| `{r['segments']}` | {r['primary_class']} | {r['p_int_strict']:.2f} | "
            f"{r['p_int_200']:.2f} | {r['l_med']:.1f} | {r['s_med']:.1f} | {r['s_q95']:.1f} |"
        )

    md.extend(
        [
            "",
            "### Lowest-Release Uniform Designs with Median `L_max` in Gap (`S5_combined_mid`)",
            "",
            "| Segments | P_int (<=91.9) | P(<=200) | L_med (kg/m) | S_med (kg/m) | S_Q95 (kg/m) |",
            "|---|---:|---:|---:|---:|---:|",
        ]
    )
    for _, r in top_u.iterrows():
        md.append(
            f"| `{r['segments']}` | {r['p_int_strict']:.2f} | {r['p_int_200']:.2f} | "
            f"{r['l_med']:.1f} | {r['s_med']:.1f} | {r['s_q95']:.1f} |"
        )

    (REV_DIR / "R2_SPATIAL_GAP_ANALYSIS.md").write_text("\n".join(md) + "\n")
    print(json.dumps(decision, indent=2))
    print(f"Wrote {REV_DIR / 'R2_SPATIAL_VARIABILITY_SUMMARY.csv'} and gap report")


if __name__ == "__main__":
    main()
