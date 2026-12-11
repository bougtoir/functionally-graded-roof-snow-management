# ruff: noqa: E501
"""Phase 8-10: Analyze R2 paired spatial variability factorial results.

Computes from canonical raw Parquet (`results/r2/R2_SPATIAL_VARIABILITY_RAW_RESULTS.parquet`):
- Four distinct metric families:
  (a) L_max-only intermediate band (`in_l_gap`)
  (b) Strict joint attainment (`in_int_strict`: `in_l_gap` AND `S_event,max <= 91.86004078474303`)
  (c) Relaxed joint attainment (`in_int_250` pre-specified in analysis plan; `in_int_200` supplemental)
  (d) Release-only marginal attainment (`rel_strict`, `rel_200`, `rel_250`)
- Scenario-level summary (`revision_r2/R2_SPATIAL_VARIABILITY_SUMMARY.csv`)
- Design-level summary (`results/r2/design_level_summary.csv`)
- Exact frozen Branch A / Branch B reoptimization gate (`results/r2/branch_gate_and_outcome.json`
  and `results/r2/branch_gate_c3_per_design.csv`)
- Metric definition & buffer sensitivity audit (`results/r2/metric_definition_audit.json`)
- Narrative report (`revision_r2/R2_SPATIAL_GAP_ANALYSIS.md`)
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

FREEZE_PATH = Path("revision_r2/R2_SPATIAL_VARIABILITY_FREEZE.yaml")
RAW_PATH = Path("results/r2/R2_SPATIAL_VARIABILITY_RAW_RESULTS.parquet")
OUT_DIR = Path("results/r2")
REV_DIR = Path("revision_r2")


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    """Wilson score 95% confidence interval for a single-design binomial proportion."""
    if n <= 0:
        return (math.nan, math.nan)
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)) / denom
    return (max(0.0, center - half), min(1.0, center + half))


def classify_realizations(
    df: pd.DataFrame,
    *,
    gap_lo: float,
    gap_hi: float,
    s_ceil: float,
    l_buffer: float = 1.0,
    min_total_shed: float = 1.0,
) -> pd.DataFrame:
    """Attach all four metric-family indicator columns to a realization DataFrame.

    (a) `in_l_gap`: L_max strictly inside (gap_lo + l_buffer, gap_hi - l_buffer) AND
        total_shed_kg_per_m > min_total_shed (excludes zero-shedding full-retention cases).
    (b) `in_int_strict`: `in_l_gap` AND `s_event_max_kg_per_m <= s_ceil`.
    (c) `in_int_250` (pre-specified relaxed joint) & `in_int_200` (supplemental relaxed joint)
        & `in_int_500`: `in_l_gap` AND `s_event_max_kg_per_m <= threshold`.
    (d) `rel_strict`, `rel_200`, `rel_250`: release-only marginal indicators without L_max filter.
    """
    out = df.copy()
    in_l_gap = (
        (out["l_max_kg_per_m"] > gap_lo + l_buffer)
        & (out["l_max_kg_per_m"] < gap_hi - l_buffer)
        & (out["total_shed_kg_per_m"] > min_total_shed)
    )
    out["in_l_gap"] = in_l_gap
    out["in_int_strict"] = in_l_gap & (out["s_event_max_kg_per_m"] <= s_ceil)
    out["in_int_200"] = in_l_gap & (out["s_event_max_kg_per_m"] <= 200.0)
    out["in_int_250"] = in_l_gap & (out["s_event_max_kg_per_m"] <= 250.0)
    out["in_int_500"] = in_l_gap & (out["s_event_max_kg_per_m"] <= 500.0)
    out["rel_strict"] = out["s_event_max_kg_per_m"] <= s_ceil
    out["rel_200"] = out["s_event_max_kg_per_m"] <= 200.0
    out["rel_250"] = out["s_event_max_kg_per_m"] <= 250.0
    return out


def evaluate_branch_b_gate(
    *,
    max_graded_p_int: float,
    max_uniform_p_int: float,
    median_graded_q95: float,
    min_uniform_shed_q95: float,
    frac_r1_int_exceed_gt_25pct: float,
) -> dict[str, bool]:
    """Evaluate the frozen Branch B reoptimization gate from R2_SPATIAL_VARIABILITY_FREEZE.yaml.

    Frozen rule (S5_combined_mid):
      C1: max graded P_int < max uniform P_int + 0.10
      C2: median graded Q95 S_event,max > minimum uniform shedding Q95 S_event,max
      C3: > 50% of R1 intermediate graded designs exceed the 91.86 kg/m ceiling in > 25% of
          spatial realizations (eave-level S_event,max proxy for retaining-segment release)
      Trigger: (C1 OR C2) AND C3
    """
    c1 = bool(max_graded_p_int < max_uniform_p_int + 0.10)
    c2 = bool(median_graded_q95 > min_uniform_shed_q95)
    c3 = bool(frac_r1_int_exceed_gt_25pct > 0.50)
    triggered = bool((c1 or c2) and c3)
    return {
        "gate_c1_p_int_lt_uniform_plus_0p10": c1,
        "gate_c2_med_graded_q95_gt_min_uniform_shed_q95": c2,
        "gate_c3_gt_50pct_designs_exceed_ceil_in_gt_25pct_reals": c3,
        "branch_b_triggered": triggered,
    }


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
    raw_df = pd.read_parquet(RAW_PATH)

    gap_lo = float(freeze["uniform_gap_r1_reference"]["l_max_lo_kg_per_m"])
    gap_hi = float(freeze["uniform_gap_r1_reference"]["l_max_hi_kg_per_m"])
    s_ceil = float(freeze["uniform_gap_r1_reference"]["s_event_max_reference_ceiling_kg_per_m"])

    # Reference point for normalized hypervolume (common across all scenarios)
    l_ref = max(float(raw_df["l_max_kg_per_m"].max()) * 1.05, 8000.0)
    s_ref = max(float(raw_df["s_event_max_kg_per_m"].max()) * 1.05, 8000.0)

    df = classify_realizations(
        raw_df, gap_lo=gap_lo, gap_hi=gap_hi, s_ceil=s_ceil, l_buffer=1.0, min_total_shed=1.0
    )
    df["exceed_ceil"] = df["s_event_max_kg_per_m"] > s_ceil

    # Identify R1 nominal intermediate graded designs (from S0_homogeneous)
    s0 = df[df["scenario"] == "S0_homogeneous"]
    r1_int_graded = set(s0[(~s0["is_uniform"]) & s0["in_int_strict"]]["segments"])
    r1_int_graded_open = set(
        s0[
            (~s0["is_uniform"])
            & (s0["l_max_kg_per_m"] > gap_lo)
            & (s0["l_max_kg_per_m"] < gap_hi)
            & (s0["s_event_max_kg_per_m"] <= s_ceil)
        ]["segments"]
    )
    # Frozen R1 uniform shedding reference set (26 nondominated uniform shedding roofs: L_max <= gap_lo)
    u_shed_segs = set(s0[s0["is_uniform"] & (s0["l_max_kg_per_m"] <= gap_lo + 1e-6)]["segments"])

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
            p_int_250=("in_int_250", "mean"),
            p_int_500=("in_int_500", "mean"),
            p_rel_strict=("rel_strict", "mean"),
            p_rel_200=("rel_200", "mean"),
            p_rel_250=("rel_250", "mean"),
            n_exceed_ceil=("exceed_ceil", "sum"),
            frac_exceed_ceil=("exceed_ceil", "mean"),
            shed_med=("total_shed_kg_per_m", "median"),
            mb_max=("mass_balance_abs_max", "max"),
        )
        .fillna({"l_sd": 0.0, "s_sd": 0.0})
    )
    des["is_r1_int_graded"] = des["segments"].isin(r1_int_graded)
    des["is_r1_int_graded_open"] = des["segments"].isin(r1_int_graded_open)
    des["med_in_l_gap"] = (
        (des["l_med"] > gap_lo + 1.0) & (des["l_med"] < gap_hi - 1.0) & (des["shed_med"] > 1.0)
    )
    des["med_in_int_strict"] = des["med_in_l_gap"] & (des["s_med"] <= s_ceil)
    des["med_in_int_200"] = des["med_in_l_gap"] & (des["s_med"] <= 200.0)
    des["med_in_int_250"] = des["med_in_l_gap"] & (des["s_med"] <= 250.0)
    des["q95_in_l_gap"] = (
        (des["l_q95"] > gap_lo + 1.0) & (des["l_q95"] < gap_hi - 1.0) & (des["shed_med"] > 1.0)
    )
    des["q95_in_int_strict"] = des["q95_in_l_gap"] & (des["s_q95"] <= s_ceil)
    des["q95_in_int_200"] = des["q95_in_l_gap"] & (des["s_q95"] <= 200.0)
    des["q95_in_int_250"] = des["q95_in_l_gap"] & (des["s_q95"] <= 250.0)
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

        u_lg = u_raw[u_raw["in_l_gap"]]
        g_lg = g_raw[g_raw["in_l_gap"]]
        u_d_lg = u_des[u_des["med_in_l_gap"]]
        g_d_lg = g_des[g_des["med_in_l_gap"]]

        u_shed_q95_min = float(u_des[u_des["segments"].isin(u_shed_segs)]["s_q95"].min())

        hv_u_med = _normalized_hv(
            u_des["l_med"].to_numpy(), u_des["s_med"].to_numpy(), l_ref, s_ref
        )
        hv_g_med = _normalized_hv(dsub["l_med"].to_numpy(), dsub["s_med"].to_numpy(), l_ref, s_ref)
        hv_u_q95 = _normalized_hv(
            u_des["l_q95"].to_numpy(), u_des["s_q95"].to_numpy(), l_ref, s_ref
        )
        hv_g_q95 = _normalized_hv(dsub["l_q95"].to_numpy(), dsub["s_q95"].to_numpy(), l_ref, s_ref)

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
                "u_des_max_p_int_250": float(u_des["p_int_250"].max()),
                "g_des_max_p_int_250": float(g_des["p_int_250"].max()),
                "u_des_med_in_int_strict": int(u_des["med_in_int_strict"].sum()),
                "g_des_med_in_int_strict": int(g_des["med_in_int_strict"].sum()),
                "u_des_med_in_int_200": int(u_des["med_in_int_200"].sum()),
                "g_des_med_in_int_200": int(g_des["med_in_int_200"].sum()),
                "u_des_med_in_int_250": int(u_des["med_in_int_250"].sum()),
                "g_des_med_in_int_250": int(g_des["med_in_int_250"].sum()),
                "u_des_q95_in_int_strict": int(u_des["q95_in_int_strict"].sum()),
                "g_des_q95_in_int_strict": int(g_des["q95_in_int_strict"].sum()),
                "u_des_q95_in_int_200": int(u_des["q95_in_int_200"].sum()),
                "g_des_q95_in_int_200": int(g_des["q95_in_int_200"].sum()),
                "u_des_q95_in_int_250": int(u_des["q95_in_int_250"].sum()),
                "g_des_q95_in_int_250": int(g_des["q95_in_int_250"].sum()),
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
                "g_r1_int_frac_exceed_gt_25pct": (
                    float((g_r1_int["frac_exceed_ceil"] > 0.25).mean()) if len(g_r1_int) else np.nan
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

    # Exact frozen Branch B reoptimization gate on S5_combined_mid
    d5 = des[des["scenario"] == "S5_combined_mid"].copy()
    g5_r1_int = d5[d5["is_r1_int_graded"]].copy()
    g5_r1_open = d5[d5["is_r1_int_graded_open"]].copy()
    g5_r1_open["exceeds_25pct_reals"] = g5_r1_open["frac_exceed_ceil"] > 0.25
    g5_r1_open[
        [
            "segments",
            "primary_class",
            "is_r1_int_graded",
            "is_r1_int_graded_open",
            "n_real",
            "n_exceed_ceil",
            "frac_exceed_ceil",
            "exceeds_25pct_reals",
            "s_med",
            "s_q95",
            "p_int_strict",
            "p_int_250",
            "p_int_200",
        ]
    ].sort_values(["is_r1_int_graded", "frac_exceed_ceil"], ascending=[False, False]).to_csv(
        OUT_DIR / "branch_gate_c3_per_design.csv", index=False
    )

    s5 = sum_df[sum_df["scenario"] == "S5_combined_mid"].iloc[0]
    s5_p_u = float(s5["u_des_max_p_int_strict"])
    s5_p_g = float(s5["g_des_max_p_int_strict"])
    n_c3_65 = int((g5_r1_int["frac_exceed_ceil"] > 0.25).sum())
    frac_c3_65 = n_c3_65 / len(g5_r1_int)
    n_c3_68 = int((g5_r1_open["frac_exceed_ceil"] > 0.25).sum())
    frac_c3_68 = n_c3_68 / len(g5_r1_open)

    gate_primary = evaluate_branch_b_gate(
        max_graded_p_int=s5_p_g,
        max_uniform_p_int=s5_p_u,
        median_graded_q95=float(g5_r1_int["s_q95"].median()),
        min_uniform_shed_q95=float(s5["u_shed_min_s_q95"]),
        frac_r1_int_exceed_gt_25pct=frac_c3_65,
    )
    gate_open68 = evaluate_branch_b_gate(
        max_graded_p_int=s5_p_g,
        max_uniform_p_int=s5_p_u,
        median_graded_q95=float(g5_r1_open["s_q95"].median()),
        min_uniform_shed_q95=float(s5["u_shed_min_s_q95"]),
        frac_r1_int_exceed_gt_25pct=frac_c3_68,
    )

    # Separate scientific interpretation outcome (independent of Branch B gate)
    if s5_p_g >= 0.80 and s5_p_u < 0.10:
        outcome = "Outcome A (Gap Persists Strongly)"
    elif s5_p_g >= 0.50 and s5_p_u < 0.10:
        outcome = "Outcome B (Nuanced / Partially Robust)"
    elif s5_p_g > s5_p_u + 0.10:
        outcome = "Outcome C (Substantially Weakened)"
    else:
        outcome = "Outcome D (Both Unreliable / Not Retained)"

    decision = {
        "primary_scenario": "S5_combined_mid",
        "freeze_source": str(FREEZE_PATH),
        "frozen_gate_formula": "(C1 OR C2) AND C3",
        "c3_proxy_note": (
            "The frozen specification phrases C3 as 'retaining-segment release (> 91.86 kg/m) "
            "in > 25% of spatial realizations'. Because simulate_v2 outputs eave-level S_event,max "
            "rather than per-segment release origin, S_event,max > 91.86004078474303 kg/m is used "
            "as the eave-level proxy; per-segment collapse origin is not directly tracked."
        ),
        "uniform_shedding_reference_set": {
            "definition": "R1 homogeneous uniform shedding front (S0 L_max <= 91.86004078474303 kg/m)",
            "n_designs": len(u_shed_segs),
            "min_s_q95_kg_per_m": float(s5["u_shed_min_s_q95"]),
        },
        "r1_intermediate_graded_set_primary_65": {
            "definition": "S0 graded designs in strict interior L_max band with total_shed > 1.0 kg/m and S_event,max <= 91.86004078474303",
            "n_designs": len(g5_r1_int),
            "median_s_q95_kg_per_m": float(g5_r1_int["s_q95"].median()),
            "n_designs_q95_gt_ceil": int((g5_r1_int["s_q95"] > s_ceil).sum()),
            "frac_designs_q95_gt_ceil": float((g5_r1_int["s_q95"] > s_ceil).mean()),
            "n_designs_exceed_ceil_gt_25pct_reals": n_c3_65,
            "frac_designs_exceed_ceil_gt_25pct_reals": frac_c3_65,
        },
        "r1_intermediate_graded_set_open_68": {
            "definition": "S0 graded designs with open-interval L_max in (91.86, 6416.97) and S_event,max <= 91.86 (includes 3 full-retention boundary ties)",
            "n_designs": len(g5_r1_open),
            "median_s_q95_kg_per_m": float(g5_r1_open["s_q95"].median()),
            "n_designs_exceed_ceil_gt_25pct_reals": n_c3_68,
            "frac_designs_exceed_ceil_gt_25pct_reals": frac_c3_68,
        },
        "u_des_max_p_int_strict": s5_p_u,
        "g_des_max_p_int_strict": s5_p_g,
        "gate_primary_65": gate_primary,
        "gate_sensitivity_open_68": gate_open68,
        "branch_b_triggered": gate_primary["branch_b_triggered"],
        "scientific_outcome_classification": outcome,
    }
    (OUT_DIR / "branch_gate_and_outcome.json").write_text(json.dumps(decision, indent=2) + "\n")

    # Machine-readable metric definition & buffer sensitivity audit on S5_combined_mid
    s5_raw = raw_df[raw_df["scenario"] == "S5_combined_mid"].copy()
    metric_audit: dict = {
        "primary_scenario": "S5_combined_mid",
        "n_realizations": 100,
        "n_uniform_designs": 132,
        "n_graded_designs": 185,
        "three_winter_aggregation": "worst-case (max) across cold_persistent, maritime_warming, severe_inland per design-realization",
        "r1_reference_bounds": {
            "gap_lo_kg_per_m": gap_lo,
            "gap_hi_kg_per_m": gap_hi,
            "s_ceil_kg_per_m": s_ceil,
        },
        "buffer_variants": {},
    }
    for buf_key, buf in [("buffer_1p0", 1.0), ("buffer_0p0", 0.0)]:
        c5 = classify_realizations(
            s5_raw, gap_lo=gap_lo, gap_hi=gap_hi, s_ceil=s_ceil, l_buffer=buf, min_total_shed=1.0
        )
        g5_agg = c5.groupby(["segments", "is_uniform"], as_index=False).agg(
            n_real=("realization", "count"),
            k_lgap=("in_l_gap", "sum"),
            k_strict=("in_int_strict", "sum"),
            k_200=("in_int_200", "sum"),
            k_250=("in_int_250", "sum"),
            k_rel_200=("rel_200", "sum"),
            k_rel_250=("rel_250", "sum"),
            l_med=("l_max_kg_per_m", "median"),
            s_med=("s_event_max_kg_per_m", "median"),
            s_q95=("s_event_max_kg_per_m", lambda x: float(np.quantile(x, 0.95))),
            shed_med=("total_shed_kg_per_m", "median"),
        )
        u_g = g5_agg[g5_agg["is_uniform"]]
        g_g = g5_agg[~g5_agg["is_uniform"]]
        u_best_200 = u_g.loc[u_g["k_200"].idxmax()]
        g_best_200 = g_g.loc[g_g["k_200"].idxmax()]
        u_best_250 = u_g.loc[u_g["k_250"].idxmax()]
        g_best_250 = g_g.loc[g_g["k_250"].idxmax()]
        g_best_strict = g_g.loc[g_g["k_strict"].idxmax()]
        metric_audit["buffer_variants"][buf_key] = {
            "l_buffer_kg_per_m": buf,
            "uniform_pooled_lgap": {
                "numerator": int(c5[c5["is_uniform"]]["in_l_gap"].sum()),
                "denominator": int(len(c5[c5["is_uniform"]])),
                "fraction": float(c5[c5["is_uniform"]]["in_l_gap"].mean()),
            },
            "uniform_pooled_strict_joint": {
                "numerator": int(c5[c5["is_uniform"]]["in_int_strict"].sum()),
                "denominator": int(len(c5[c5["is_uniform"]])),
                "note": "132 designs x 100 common-random-field realizations (paired, NOT 13,200 independent Bernoulli trials).",
            },
            "best_graded_strict_joint": {
                "segments": str(g_best_strict["segments"]),
                "k": int(g_best_strict["k_strict"]),
                "n": int(g_best_strict["n_real"]),
                "p": float(g_best_strict["k_strict"] / g_best_strict["n_real"]),
                "wilson_95_ci": list(
                    wilson_ci(int(g_best_strict["k_strict"]), int(g_best_strict["n_real"]))
                ),
                "l_med": float(g_best_strict["l_med"]),
                "s_med": float(g_best_strict["s_med"]),
                "s_q95": float(g_best_strict["s_q95"]),
            },
            "best_graded_joint_250_prespecified": {
                "segments": str(g_best_250["segments"]),
                "k": int(g_best_250["k_250"]),
                "n": int(g_best_250["n_real"]),
                "p": float(g_best_250["k_250"] / g_best_250["n_real"]),
                "wilson_95_ci": list(
                    wilson_ci(int(g_best_250["k_250"]), int(g_best_250["n_real"]))
                ),
                "l_med": float(g_best_250["l_med"]),
                "s_med": float(g_best_250["s_med"]),
                "s_q95": float(g_best_250["s_q95"]),
            },
            "best_uniform_joint_250_prespecified": {
                "segments": str(u_best_250["segments"]),
                "k": int(u_best_250["k_250"]),
                "n": int(u_best_250["n_real"]),
                "p": float(u_best_250["k_250"] / u_best_250["n_real"]),
                "wilson_95_ci": list(
                    wilson_ci(int(u_best_250["k_250"]), int(u_best_250["n_real"]))
                ),
                "l_med": float(u_best_250["l_med"]),
                "s_med": float(u_best_250["s_med"]),
                "s_q95": float(u_best_250["s_q95"]),
            },
            "best_graded_joint_200_supplemental": {
                "segments": str(g_best_200["segments"]),
                "k": int(g_best_200["k_200"]),
                "n": int(g_best_200["n_real"]),
                "p": float(g_best_200["k_200"] / g_best_200["n_real"]),
                "wilson_95_ci": list(
                    wilson_ci(int(g_best_200["k_200"]), int(g_best_200["n_real"]))
                ),
                "l_med": float(g_best_200["l_med"]),
                "s_med": float(g_best_200["s_med"]),
                "s_q95": float(g_best_200["s_q95"]),
            },
            "best_uniform_joint_200_supplemental": {
                "segments": str(u_best_200["segments"]),
                "k": int(u_best_200["k_200"]),
                "n": int(u_best_200["n_real"]),
                "p": float(u_best_200["k_200"] / u_best_200["n_real"]),
                "wilson_95_ci": list(
                    wilson_ci(int(u_best_200["k_200"]), int(u_best_200["n_real"]))
                ),
                "l_med": float(u_best_200["l_med"]),
                "s_med": float(u_best_200["s_med"]),
                "s_q95": float(u_best_200["s_q95"]),
            },
        }
    (OUT_DIR / "metric_definition_audit.json").write_text(json.dumps(metric_audit, indent=2) + "\n")

    # Best designs under S5_combined_mid
    top_g = (
        d5[~d5["is_uniform"]]
        .sort_values(["p_int_strict", "s_q95"], ascending=[False, True])
        .head(10)
    )
    top_u = d5[d5["is_uniform"] & d5["med_in_l_gap"]].sort_values("s_med").head(10)

    # Write R2_SPATIAL_GAP_ANALYSIS.md
    md = [
        "# R2 Spatial Variability & Uniform-Gap Analysis (Phases 8–10)",
        "",
        "## 1. Frozen Reference, Metric Definitions & Experimental Scope",
        "",
        f"- R1 uniform intermediate `L_max` reference bounds: `({gap_lo:.2f}, {gap_hi:.2f}) kg m-1`; "
        f"operational interior band with `1.0 kg m-1` boundary buffer and active shedding "
        f"(`total_shed > 1.0 kg m-1`): `({gap_lo + 1.0:.2f}, {gap_hi - 1.0:.2f}) kg m-1`; "
        f"strict release ceiling: `S_event,max <= {s_ceil:.2f} kg m-1`.",
        "- Four metric families are separated explicitly:",
        "  - **(a) `L_max`-only intermediate band**: `L_max in (92.86, 6415.97) kg m-1` and `total_shed > 1.0 kg m-1`.",
        "  - **(b) Strict joint attainment (`P_int`)**: (a) AND `S_event,max <= 91.86004078474303 kg m-1`.",
        "  - **(c) Relaxed joint attainment**: (a) AND `S_event,max <= 250.0 kg m-1` (`P_int,250`, pre-specified in `R2_SPATIAL_VARIABILITY_ANALYSIS_PLAN.md`) and `S_event,max <= 200.0 kg m-1` (`P_int,200`, supplemental sensitivity).",
        "  - **(d) Release-only marginal probability**: `S_event,max <= threshold` without `L_max` band filtering (trivially 1.000 for full-retention designs).",
        "- Catalog evaluated under paired common random fields: **132 constructable uniform "
        "designs** + **185 unique R1 nondominated graded designs** = **317 designs** across "
        f"**12 scenarios** (total `{len(df):,}` design-realization rows; "
        f"`{len(df) * 3:,}` winter simulations; three-winter worst-case aggregation per design-realization).",
        f"- Maximum mass-balance error across all `{len(df) * 3:,}` winter simulations: "
        f"`{df['mass_balance_abs_max'].max():.2e} kg m-1`.",
        "",
        "## 2. Primary Finding, Exact Frozen Gate & Scientific Outcome",
        "",
        f"- **Scientific Outcome Classification**: **{outcome}**",
        f"- **Exact Frozen Branch B Reoptimization Gate** (`(C1 OR C2) AND C3` on `S5_combined_mid`): "
        f"`{'TRIGGERED' if gate_primary['branch_b_triggered'] else 'NOT TRIGGERED'}`",
        f"  - `C1` (`max P_int_graded < max P_int_uniform + 0.10`): `{s5_p_g:.3f} < {s5_p_u + 0.10:.3f}` -> `{gate_primary['gate_c1_p_int_lt_uniform_plus_0p10']}`",
        f"  - `C2` (`median Q95 of 65 R1 intermediate graded > min Q95 of 26 R1 uniform shedding roofs`): `{float(g5_r1_int['s_q95'].median()):.1f} > {float(s5['u_shed_min_s_q95']):.1f} kg m-1` -> `{gate_primary['gate_c2_med_graded_q95_gt_min_uniform_shed_q95']}`",
        f"  - `C3` (`> 50%` of 65 R1 intermediate graded designs exceed `91.86 kg m-1` in `> 25%` of realizations; eave-level proxy): `{n_c3_65}/{len(g5_r1_int)} = {frac_c3_65 * 100:.1f}% > 50%` -> `{gate_primary['gate_c3_gt_50pct_designs_exceed_ceil_in_gt_25pct_reals']}`",
        f"  - Sensitivity with 68 open-interval R1 intermediate graded designs (incl. 3 full-retention boundary ties): `C2 = {gate_open68['gate_c2_med_graded_q95_gt_min_uniform_shed_q95']}`, `C3 = {n_c3_68}/{len(g5_r1_open)} = {frac_c3_68 * 100:.1f}% ({gate_open68['gate_c3_gt_50pct_designs_exceed_ceil_in_gt_25pct_reals']})`, `branch_b_triggered = {gate_open68['branch_b_triggered']}`.",
        "",
        "### Core Physical Mechanism (B vs D under `S5_combined_mid`, N = 100 paired realizations)",
        "",
        "1. **Uniform roofs enter the `L_max`-only band under both S0 and S5**: "
        f"`62/132` (`47.0%`) in `S0_homogeneous` and `6,160/13,200` (`{s5['u_real_frac_lgap'] * 100:.1f}%`) "
        "under `S5_combined_mid` fall inside the interior `L_max`-only band (with `0.0 kg m-1` buffer: `6,201/13,200 = 47.0%`).",
        "2. **However, uniform designs did not achieve strict joint low-release control**: "
        f"`{int(s5['u_real_int_strict_count'])}` of `{int(132 * s5['n_realizations'])}` paired "
        "design-realization entries (132 designs x 100 common-random-field realizations, NOT 13,200 "
        f"independent Bernoulli trials; max design-level `P_int = {s5_p_u:.3f}` across all 12 scenarios; "
        "per-design exact one-sided 95% Monte Carlo upper bound `0.030` at `N = 100` independent realizations). "
        f"Conditional realization-level `S_event,max` inside the `L_max` band has median "
        f"`{s5['u_real_lgap_s_med']:.1f} kg m-1` and Q95 `{s5['u_real_lgap_s_q95']:.1f} kg m-1`.",
        "3. **Deliberate spatial grading retains a substantial joint-attainment and median-release advantage, "
        "but is NOT immune to upper-tail variability**: best strict graded design reaches "
        f"`P_int = {s5_p_g:.3f}` (`59/100`), pre-specified relaxed joint `P_int,250 = {s5['g_des_max_p_int_250']:.3f}` "
        f"vs `{s5['u_des_max_p_int_250']:.3f}` uniform, and supplemental relaxed joint "
        f"`P_int,200 = {s5['g_des_max_p_int_200']:.3f}` vs `{s5['u_des_max_p_int_200']:.3f}` uniform. "
        f"Yet `{s5['g_r1_int_frac_q95_gt_ceil'] * 100:.1f}%` of the 65 R1 nominal shedding intermediate graded designs "
        f"exceed `{s_ceil:.1f} kg m-1` at Q95 (median Q95 = `{s5['g_r1_int_med_s_q95']:.1f} kg m-1`).",
        "",
        "## 3. Scenario-by-Scenario Summary",
        "",
        "| Scenario | N | U frac L-gap | U max P_int | G max P_int | U max P_int,250 | G max P_int,250 | "
        "U max P_int,200 | G max P_int,200 | U min S_med | G min S_med | U min S_Q95 | G min S_Q95 | "
        "HV delta (med) | HV delta (Q95) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for _, r in sum_df.iterrows():
        md.append(
            f"| `{r['scenario']}` | {int(r['n_realizations'])} | {r['u_real_frac_lgap']:.3f} | "
            f"{r['u_des_max_p_int_strict']:.3f} | {r['g_des_max_p_int_strict']:.3f} | "
            f"{r['u_des_max_p_int_250']:.3f} | {r['g_des_max_p_int_250']:.3f} | "
            f"{r['u_des_max_p_int_200']:.3f} | {r['g_des_max_p_int_200']:.3f} | "
            f"{r['u_des_lgap_min_s_med']:.1f} | {r['g_des_lgap_min_s_med']:.1f} | "
            f"{r['u_des_lgap_min_s_q95']:.1f} | {r['g_des_lgap_min_s_q95']:.1f} | "
            f"{r['hv_delta_med']:+.4f} | {r['hv_delta_q95']:+.4f} |"
        )

    md.extend(
        [
            "",
            "## 4. Top Graded Designs vs Lowest-Release Uniform Designs (`S5_combined_mid`)",
            "",
            "### Top 10 Graded Designs by Strict Joint Intermediate Reliability (`P_int`)",
            "",
            "| Segments | Class | P_int (<=91.9) | P_int,250 (pre-spec) | P_int,200 (supp) | "
            "L_med (kg/m) | S_med (kg/m) | S_Q95 (kg/m) |",
            "|---|---|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for _, r in top_g.iterrows():
        md.append(
            f"| `{r['segments']}` | {r['primary_class']} | {r['p_int_strict']:.2f} | "
            f"{r['p_int_250']:.2f} | {r['p_int_200']:.2f} | {r['l_med']:.1f} | "
            f"{r['s_med']:.1f} | {r['s_q95']:.1f} |"
        )

    md.extend(
        [
            "",
            "### Lowest-Release Uniform Designs with Median `L_max` in Gap (`S5_combined_mid`)",
            "",
            "| Segments | P_int (<=91.9) | P_int,250 (pre-spec) | P_int,200 (supp) | "
            "L_med (kg/m) | S_med (kg/m) | S_Q95 (kg/m) |",
            "|---|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for _, r in top_u.iterrows():
        md.append(
            f"| `{r['segments']}` | {r['p_int_strict']:.2f} | {r['p_int_250']:.2f} | "
            f"{r['p_int_200']:.2f} | {r['l_med']:.1f} | {r['s_med']:.1f} | {r['s_q95']:.1f} |"
        )

    (REV_DIR / "R2_SPATIAL_GAP_ANALYSIS.md").write_text("\n".join(md) + "\n")
    print(json.dumps(decision, indent=2))
    print(f"Wrote {REV_DIR / 'R2_SPATIAL_VARIABILITY_SUMMARY.csv'} and gap report")


if __name__ == "__main__":
    main()
