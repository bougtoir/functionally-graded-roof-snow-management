"""Prespecified Numerical Exception Gate (Item 4): paired fine-grid and fine-timestep check.

Tests representative best graded candidates, matched uniform comparators, and a
threshold-sensitive graded case across N = 20 paired physical realizations under
S5_combined_mid at:
  1. Baseline:  N = 24 cells, dt = 1.0 h
  2. Fine grid: N = 48 cells, dt = 1.0 h (same physical fields via paired coarse/fine sampler)
  3. Fine dt:   N = 24 cells, dt = 0.25 h (same physical fields)

Evaluates both point-wise relative differences AND stability of strict joint
classification (P_int <= 91.86 kg m-1), P(S <= 200), and graded-vs-uniform ordering.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from graded_roof.fast_v2 import simulate_v2_fast
from graded_roof.optimization_v2 import (
    constructability_from_config,
    design_from_segments,
    weather_set_v2,
)
from graded_roof.simulation_v2 import EventSpec
from graded_roof.spatial_v2 import (
    SpatialScenario,
    apply_spatial_realization,
    build_paired_resolution_realizations,
)
from graded_roof.study import simulation_config

GAP_LO = 91.86004078474303
GAP_HI = 6416.968009642465
S_CEIL = 91.86004078474303

# Prespecified sample (frozen before running):
# - 2 top graded designs (max P_int/min S_med, and min S_q95/max P_200)
# - 1 threshold-sensitive graded design (low median, huge Q95)
# - 3 matched uniform comparators (min S_med, min S_q95, max P_200)
PRESPECIFIED_DESIGNS = [
    ("graded_best_pint", "5x12d0;6x4d0;6x2d0;3x5d0;4x17d0", False),
    ("graded_best_q95", "3x10d0;3x13d0;4x5d1;4x15d2;3x23d2;4x14d2;3x20d0", False),
    ("graded_thresh_sens", "20x5d0;4x16d0", False),
    ("uniform_min_med", "24x41d1", True),
    ("uniform_min_q95", "24x32d1", True),
    ("uniform_max_p200", "24x38d1", True),
]
N_REALIZATIONS = 20
MASTER_SEED = 20261209
SCENARIO = SpatialScenario(
    name="S5_combined_mid",
    cv_snow=0.20,
    cv_mu=0.15,
    cv_adhesion=0.25,
    corr_length_m=2.0,
)


def _parse_segs(seg_str: str, scale: int = 1) -> list[tuple[int, float, int]]:
    out = []
    for tok in seg_str.split(";"):
        n_part, rest = tok.split("x")
        ang_part, surf_part = rest.split("d")
        out.append((int(n_part) * scale, float(ang_part), int(surf_part)))
    return out


def _eval_one(design, weathers, sim_cfg, spec, w_snow):
    per = [simulate_v2_fast(design, w, sim_cfg, spec, snowfall_weights=w_snow) for w in weathers]
    return {
        "l_max": max(r.l_max_kg_per_m for r in per),
        "s_event_max": max(r.s_event_max_kg_per_m for r in per),
        "total_shed": max(r.total_shed_kg_per_m for r in per),
        "mb_err": max(abs(r.mass_balance_error_kg_per_m) for r in per),
    }


def main() -> None:
    cfg = yaml.safe_load(Path("config/production.yaml").read_text())
    c24 = constructability_from_config(cfg)
    cfg48 = json.loads(json.dumps(cfg))
    cfg48["roof"]["cells"] = 48
    c48 = constructability_from_config(cfg48)

    sim = simulation_config(cfg)
    w_1h = weather_set_v2(cfg, 1.0)
    w_025h = weather_set_v2(cfg, 0.25)
    spec = EventSpec(windows_h=(1.0,))

    rows = []
    for r_idx in range(N_REALIZATIONS):
        seed = MASTER_SEED + 90000 + r_idx
        r24, r48 = build_paired_resolution_realizations(
            SCENARIO,
            cells_coarse=24,
            cells_fine=48,
            length_m=c24.length_m,
            seed=seed,
            realization_id=r_idx,
        )
        for label, seg_str, is_u in PRESPECIFIED_DESIGNS:
            d24 = design_from_segments(_parse_segs(seg_str, 1), c24, label)
            d48 = design_from_segments(_parse_segs(seg_str, 2), c48, label)
            d24_p, w24 = apply_spatial_realization(d24, r24)
            d48_p, w48 = apply_spatial_realization(d48, r48)

            res_base = _eval_one(d24_p, w_1h, sim, spec, w24)
            res_fine_grid = _eval_one(d48_p, w_1h, sim, spec, w48)
            res_fine_dt = _eval_one(d24_p, w_025h, sim, spec, w24)

            for mode, res in [
                ("base_24c_1h", res_base),
                ("fine_48c_1h", res_fine_grid),
                ("fine_24c_025h", res_fine_dt),
            ]:
                in_lgap = (
                    (res["l_max"] > GAP_LO + 1.0)
                    and (res["l_max"] < GAP_HI - 1.0)
                    and (res["total_shed"] > 1.0)
                )
                rows.append(
                    {
                        "label": label,
                        "segments": seg_str,
                        "is_uniform": is_u,
                        "realization": r_idx,
                        "mode": mode,
                        "l_max": res["l_max"],
                        "s_event_max": res["s_event_max"],
                        "in_l_gap": in_lgap,
                        "in_int_strict": in_lgap and (res["s_event_max"] <= S_CEIL),
                        "in_int_200": in_lgap and (res["s_event_max"] <= 200.0),
                        "mb_err": res["mb_err"],
                    }
                )

    df = pd.DataFrame(rows)
    out_dir = Path("results/r2/verification")
    out_dir.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_dir / "numerical_exception_gate_raw.csv", index=False)

    # Summary by (label, mode)
    summary = (
        df.groupby(["label", "segments", "is_uniform", "mode"], sort=False)
        .agg(
            l_med=("l_max", "median"),
            s_med=("s_event_max", "median"),
            s_q95=("s_event_max", lambda x: float(np.quantile(x, 0.95))),
            p_int=("in_int_strict", "mean"),
            p_200=("in_int_200", "mean"),
            mb_max=("mb_err", "max"),
        )
        .reset_index()
    )
    summary.to_csv(out_dir / "numerical_exception_gate_summary.csv", index=False)

    # Point-wise agreement vs baseline
    piv = df.pivot(
        index=["label", "realization"],
        columns="mode",
        values=["s_event_max", "l_max", "in_int_strict", "in_int_200"],
    )
    agree_rows = []
    for label, _, _ in PRESPECIFIED_DESIGNS:
        sub = piv.loc[label]
        for cmp_mode in ("fine_48c_1h", "fine_24c_025h"):
            s0 = sub[("s_event_max", "base_24c_1h")].to_numpy()
            s1 = sub[("s_event_max", cmp_mode)].to_numpy()
            rel = np.abs(s1 - s0) / np.maximum(s0, 1.0)
            cls_agree = float(
                np.mean(sub[("in_int_strict", "base_24c_1h")] == sub[("in_int_strict", cmp_mode)])
            )
            cls200_agree = float(
                np.mean(sub[("in_int_200", "base_24c_1h")] == sub[("in_int_200", cmp_mode)])
            )
            agree_rows.append(
                {
                    "label": label,
                    "comparison": cmp_mode,
                    "med_rel_s_diff": float(np.median(rel)),
                    "q95_rel_s_diff": float(np.quantile(rel, 0.95)),
                    "strict_class_agreement": cls_agree,
                    "p200_class_agreement": cls200_agree,
                }
            )
    adf = pd.DataFrame(agree_rows)
    adf.to_csv(out_dir / "numerical_exception_gate_agreement.csv", index=False)

    print("=== SUMMARY ===")
    print(summary.to_string(index=False))
    print("\n=== AGREEMENT VS BASELINE ===")
    print(adf.to_string(index=False))


if __name__ == "__main__":
    main()
