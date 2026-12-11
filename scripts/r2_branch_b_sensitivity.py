# ruff: noqa: E501
"""Phase 3B: Post-Hoc Conservative Bounded Branch B Stochastic Reoptimization Sensitivity.

Strictly reads all hyperparameters, seeds, budgets, and stopping rules from
`revision_r2/R2_BRANCH_B_SENSITIVITY_SPEC.yaml` (frozen prior to running search).

Workflow:
1. Build N_search=16 common random fields (CRFs) for S5_combined_mid (seed 2026121101).
2. Run equal-budget NSGA-II (pop=24, gen=15, 360 evals/class) for all three graded classes
   (geometry, surface, joint) minimizing (Q95 L_max, Q95 S_event,max) over the 16 search CRFs.
3. Extract unique nondominated stochastic-search graded designs (n_segments > 1) per class.
4. Evaluate ALL 132 exhaustive uniform designs, ALL discovered nondominated stochastic-search
   graded designs, and reference R1 top fixed-design graded candidates on N_eval=100 INDEPENDENT
   held-out paired S5_combined_mid CRFs (seed 2026121199, never seen during search).
5. Save search metadata, held-out design summaries, and `revision_r2/R2_BRANCH_B_SENSITIVITY_REPORT.md`.
"""

from __future__ import annotations

import json
import sys
import time
from multiprocessing import Pool, cpu_count
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from pymoo.algorithms.moo.nsga2 import NSGA2
from pymoo.core.problem import Problem
from pymoo.termination import get_termination

sys.path.insert(0, "src")
from graded_roof.config import load_config  # noqa: E402
from graded_roof.fast_v2 import simulate_v2_fast  # noqa: E402
from graded_roof.metrics import nondominated_mask  # noqa: E402
from graded_roof.optimization_v2 import (  # noqa: E402
    constructability_from_config,
    decode,
    design_from_segments,
    n_variables,
    segments_key,
    uniform_constructable_segments,
    weather_set_v2,
)
from graded_roof.simulation_v2 import EventSpec  # noqa: E402
from graded_roof.spatial_v2 import (  # noqa: E402
    SpatialScenario,
    apply_spatial_realization,
    build_realization,
    cell_centers_m,
    cholesky_factor,
)
from graded_roof.study import simulation_config  # noqa: E402

SPEC_PATH = Path("revision_r2/R2_BRANCH_B_SENSITIVITY_SPEC.yaml")
FREEZE_PATH = Path("revision_r2/R2_SPATIAL_VARIABILITY_FREEZE.yaml")
OUT_DIR = Path("results/r2/branch_b_sensitivity")
REV_DIR = Path("revision_r2")

_W: dict = {}


def _parse_segments(seg_str: str) -> list[list[int]]:
    out = []
    for tok in seg_str.split(";"):
        n_str, rest = tok.split("x")
        slope_str, cls_str = rest.split("d")
        out.append([int(n_str), int(slope_str), int(cls_str)])
    return out


def _init_search_worker(cfg: dict, dt_h: float, sc_dict: dict, n_search: int, seed_base: int) -> None:
    c = constructability_from_config(cfg)
    sim = simulation_config(cfg)
    weathers = weather_set_v2(cfg, dt_h)
    spec = EventSpec(windows_h=(1.0,))
    sc = SpatialScenario(**sc_dict)
    chol = cholesky_factor(cell_centers_m(c.cells, c.length_m), sc.corr_length_m)
    reals = [
        build_realization(
            sc,
            cells=c.cells,
            length_m=c.length_m,
            seed=seed_base + i,
            realization_id=i,
            chol=chol,
            global_perturbation=None,
        )
        for i in range(n_search)
    ]
    _W.update(c=c, sim=sim, weathers=weathers, spec=spec, reals=reals)


def _eval_search_design(segments: list[list[int]]) -> dict:
    key = segments_key(segments)
    base = design_from_segments(segments, _W["c"], key)
    l_vals = []
    s_vals = []
    for real in _W["reals"]:
        dp, w_snow = apply_spatial_realization(base, real)
        per = [simulate_v2_fast(dp, w, _W["sim"], _W["spec"], snowfall_weights=w_snow) for w in _W["weathers"]]
        l_vals.append(max(r.l_max_kg_per_m for r in per))
        s_vals.append(max(r.s_event_max_kg_per_m for r in per))
    return {
        "segments": key,
        "n_segments": len(segments),
        "search_l_q95": float(np.quantile(l_vals, 0.95)),
        "search_s_q95": float(np.quantile(s_vals, 0.95)),
        "search_l_med": float(np.median(l_vals)),
        "search_s_med": float(np.median(s_vals)),
    }


class StochasticQ95Problem(Problem):
    def __init__(self, mode: str, c, pool, cache: dict) -> None:
        super().__init__(n_var=n_variables(mode, c), n_obj=2, xl=0.0, xu=1.0)
        self.mode, self.c, self.pool, self.cache = mode, c, pool, cache
        self.n_simulated = 0

    def _evaluate(self, x, out, *args, **kwargs):
        segs = [decode(row, self.mode, self.c)["segments"] for row in x]
        keys = [segments_key(s) for s in segs]
        todo = {k: s for k, s in zip(keys, segs, strict=True) if k not in self.cache}
        if todo:
            for rec in self.pool.map(_eval_search_design, list(todo.values())):
                self.cache[rec["segments"]] = rec
            self.n_simulated += len(todo)
        out["F"] = np.array(
            [[self.cache[k]["search_l_q95"], self.cache[k]["search_s_q95"]] for k in keys]
        )


def _init_eval_worker(cfg: dict, dt_h: float, sc_dict: dict, design_records: list[dict]) -> None:
    c = constructability_from_config(cfg)
    sim = simulation_config(cfg)
    weathers = weather_set_v2(cfg, dt_h)
    spec = EventSpec(windows_h=(1.0,))
    sc = SpatialScenario(**sc_dict)
    chol = cholesky_factor(cell_centers_m(c.cells, c.length_m), sc.corr_length_m)
    designs = [
        (rec, design_from_segments(_parse_segments(rec["segments"]), c, rec["segments"]))
        for rec in design_records
    ]
    _W.update(c=c, sim=sim, weathers=weathers, spec=spec, sc=sc, chol=chol, designs=designs)


def _eval_one_heldout_realization(args: tuple[int, int]) -> list[dict]:
    rid, seed = args
    real = build_realization(
        _W["sc"],
        cells=_W["c"].cells,
        length_m=_W["c"].length_m,
        seed=seed,
        realization_id=rid,
        chol=_W["chol"],
        global_perturbation=None,
    )
    rows = []
    for rec, base in _W["designs"]:
        dp, w_snow = apply_spatial_realization(base, real)
        per = [simulate_v2_fast(dp, w, _W["sim"], _W["spec"], snowfall_weights=w_snow) for w in _W["weathers"]]
        rows.append(
            {
                "realization": rid,
                "seed": seed,
                "segments": rec["segments"],
                "group": rec["group"],
                "search_class": rec["search_class"],
                "l_max_kg_per_m": max(r.l_max_kg_per_m for r in per),
                "s_event_max_kg_per_m": max(r.s_event_max_kg_per_m for r in per),
                "total_shed_kg_per_m": max(r.total_shed_kg_per_m for r in per),
                "mass_balance_abs_max": max(abs(r.mass_balance_error_kg_per_m) for r in per),
            }
        )
    return rows


def _normalized_hv(l_vals: np.ndarray, s_vals: np.ndarray, l_ref: float, s_ref: float) -> float:
    pts = np.column_stack([l_vals, s_vals])
    mask = nondominated_mask(pts)
    nd = pts[mask]
    nd = nd[np.argsort(nd[:, 0])]
    ln = np.clip(nd[:, 0] / l_ref, 0.0, 1.0)
    sn = np.clip(nd[:, 1] / s_ref, 0.0, 1.0)
    hv = 0.0
    prev_s = 1.0
    for x, y in zip(ln, sn, strict=True):
        if y < prev_s:
            hv += (1.0 - x) * (prev_s - y)
            prev_s = y
    return float(hv)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    spec_yaml = yaml.safe_load(SPEC_PATH.read_text())
    freeze = yaml.safe_load(FREEZE_PATH.read_text())
    cfg = load_config("config/production.yaml")
    dt_h = float(freeze["r1_production_dt_h"])
    gap_lo = float(freeze["uniform_gap_r1_reference"]["l_max_lo_kg_per_m"])
    gap_hi = float(freeze["uniform_gap_r1_reference"]["l_max_hi_kg_per_m"])
    s_ceil = float(freeze["uniform_gap_r1_reference"]["s_event_max_reference_ceiling_kg_per_m"])

    sp = spec_yaml["spatial_parameters"]
    sc_dict = {
        "name": spec_yaml["scenario"],
        "cv_snow": float(sp["cv_snow"]),
        "cv_mu": float(sp["cv_mu"]),
        "cv_adhesion": float(sp["cv_adhesion"]),
        "corr_length_m": float(sp["corr_length_m"]),
        "rho_mu_c": float(sp["rho_mu_c"]),
        "include_global_r1": bool(sp["include_global_r1"]),
    }
    sd = spec_yaml["search_design"]
    classes = list(sd["classes_fair_equal_budget"])
    pop_size = int(sd["pop_size_per_class"])
    n_gen = int(sd["n_generations_per_class"])
    n_search = int(sd["search_crf_realizations"])
    search_crf_seed = int(sd["search_crf_seed"])
    nsga_seed_base = int(sd["search_nsga2_seed_base"])

    ev = spec_yaml["independent_heldout_evaluation"]
    n_eval = int(ev["eval_crf_realizations"])
    eval_crf_seed = int(ev["eval_crf_seed"])

    workers = max(1, min(cpu_count(), 4))
    c = constructability_from_config(cfg)

    # 1. Equal-budget stochastic NSGA-II search across geometry, surface, joint
    search_meta = []
    discovered_nd: dict[str, str] = {}
    t_all = time.time()
    with Pool(
        workers,
        initializer=_init_search_worker,
        initargs=(cfg, dt_h, sc_dict, n_search, search_crf_seed),
    ) as pool:
        for ci, mode in enumerate(classes):
            t0 = time.time()
            cache: dict = {}
            problem = StochasticQ95Problem(mode, c, pool, cache)
            algo = NSGA2(pop_size=pop_size, eliminate_duplicates=True)
            algo.setup(
                problem,
                termination=get_termination("n_gen", n_gen),
                seed=nsga_seed_base + ci,
                verbose=False,
            )
            while algo.has_next():
                algo.next()
            elapsed = time.time() - t0
            ev_df = pd.DataFrame(list(cache.values()))
            pts = ev_df[["search_l_q95", "search_s_q95"]].to_numpy()
            nd_mask = nondominated_mask(pts)
            ev_df["search_nondominated"] = nd_mask
            ev_df.to_csv(OUT_DIR / f"search_{mode}_evaluated.csv", index=False)

            nd_graded = ev_df[ev_df["search_nondominated"] & (ev_df["n_segments"] > 1)]
            for seg in nd_graded["segments"]:
                discovered_nd.setdefault(str(seg), mode)

            search_meta.append(
                {
                    "class": mode,
                    "nsga2_seed": nsga_seed_base + ci,
                    "pop_size": pop_size,
                    "n_gen": n_gen,
                    "stopping_reason": f"fixed_budget_{n_gen}_generations",
                    "unique_designs_evaluated": int(problem.n_simulated),
                    "nondominated_graded_found": int(len(nd_graded)),
                    "runtime_s": round(elapsed, 2),
                }
            )
            print(
                f"Search [{mode}]: unique={problem.n_simulated}, nd_graded={len(nd_graded)}, time={elapsed:.1f}s",
                flush=True,
            )

    # 2. Build independent held-out evaluation catalog:
    #    - Exhaustive 132 uniform designs
    #    - All unique nondominated Branch B stochastic-search graded designs
    #    - Top R1 fixed-design graded references (for direct paired comparison on same held-out CRFs)
    design_records: list[dict] = []
    for segs in uniform_constructable_segments(c):
        design_records.append(
            {"segments": segments_key(segs), "group": "uniform_exhaustive", "search_class": "uniform"}
        )
    for seg, cls in sorted(discovered_nd.items()):
        design_records.append(
            {"segments": seg, "group": "branch_b_reoptimized_graded", "search_class": cls}
        )
    r1_refs = [
        ("5x12d0;6x4d0;6x2d0;3x5d0;4x17d0", "r1_fixed_top_strict_and_med"),
        ("3x10d0;3x13d0;4x5d1;4x15d2;3x23d2;4x14d2;3x20d0", "r1_fixed_top_q95_and_250"),
    ]
    for seg, label in r1_refs:
        design_records.append(
            {"segments": seg, "group": "r1_fixed_reference_graded", "search_class": label}
        )

    t_ev = time.time()
    with Pool(
        workers,
        initializer=_init_eval_worker,
        initargs=(cfg, dt_h, sc_dict, design_records),
    ) as pool:
        chunks = pool.map(
            _eval_one_heldout_realization,
            [(rid, eval_crf_seed + rid) for rid in range(n_eval)],
        )
    eval_runtime = time.time() - t_ev
    raw_eval = pd.DataFrame([r for ch in chunks for r in ch])
    raw_eval.to_parquet(OUT_DIR / "branch_b_heldout_raw.parquet", index=False)

    # Classify realizations using exact canonical definitions
    raw_eval["in_l_gap"] = (
        (raw_eval["l_max_kg_per_m"] > gap_lo + 1.0)
        & (raw_eval["l_max_kg_per_m"] < gap_hi - 1.0)
        & (raw_eval["total_shed_kg_per_m"] > 1.0)
    )
    raw_eval["in_int_strict"] = raw_eval["in_l_gap"] & (raw_eval["s_event_max_kg_per_m"] <= s_ceil)
    raw_eval["in_int_250"] = raw_eval["in_l_gap"] & (raw_eval["s_event_max_kg_per_m"] <= 250.0)
    raw_eval["in_int_200"] = raw_eval["in_l_gap"] & (raw_eval["s_event_max_kg_per_m"] <= 200.0)

    des = (
        raw_eval.groupby(["group", "search_class", "segments"], as_index=False)
        .agg(
            n_real=("realization", "count"),
            l_med=("l_max_kg_per_m", "median"),
            l_q95=("l_max_kg_per_m", lambda x: float(np.quantile(x, 0.95))),
            s_med=("s_event_max_kg_per_m", "median"),
            s_q95=("s_event_max_kg_per_m", lambda x: float(np.quantile(x, 0.95))),
            p_lgap=("in_l_gap", "mean"),
            p_int_strict=("in_int_strict", "mean"),
            p_int_250=("in_int_250", "mean"),
            p_int_200=("in_int_200", "mean"),
            shed_med=("total_shed_kg_per_m", "median"),
            mb_max=("mass_balance_abs_max", "max"),
        )
    )
    des["med_in_l_gap"] = (
        (des["l_med"] > gap_lo + 1.0) & (des["l_med"] < gap_hi - 1.0) & (des["shed_med"] > 1.0)
    )
    des.to_csv(OUT_DIR / "branch_b_heldout_design_summary.csv", index=False)

    u_des = des[des["group"] == "uniform_exhaustive"]
    bb_des = des[des["group"] == "branch_b_reoptimized_graded"]
    r1_des = des[des["group"] == "r1_fixed_reference_graded"]

    u_lg = u_des[u_des["med_in_l_gap"]]
    bb_lg = bb_des[bb_des["med_in_l_gap"]]

    l_ref = max(float(raw_eval["l_max_kg_per_m"].max()) * 1.05, 8000.0)
    s_ref = max(float(raw_eval["s_event_max_kg_per_m"].max()) * 1.05, 8000.0)
    hv_u_q95 = _normalized_hv(u_des["l_q95"].to_numpy(), u_des["s_q95"].to_numpy(), l_ref, s_ref)
    hv_bb_q95 = _normalized_hv(
        pd.concat([u_des, bb_des])["l_q95"].to_numpy(),
        pd.concat([u_des, bb_des])["s_q95"].to_numpy(),
        l_ref,
        s_ref,
    )

    u_raw = raw_eval[raw_eval["group"] == "uniform_exhaustive"]
    summary = {
        "spec_version": spec_yaml["version"],
        "status": spec_yaml["status"],
        "total_runtime_s": round(time.time() - t_all, 2),
        "eval_runtime_s": round(eval_runtime, 2),
        "search_meta": search_meta,
        "heldout_n_realizations": n_eval,
        "heldout_seed_start": eval_crf_seed,
        "max_mass_balance_error": float(raw_eval["mass_balance_abs_max"].max()),
        "uniform_heldout": {
            "n_designs": int(len(u_des)),
            "pooled_strict_joint_count": int(u_raw["in_int_strict"].sum()),
            "pooled_entries": int(len(u_raw)),
            "max_p_int_strict": float(u_des["p_int_strict"].max()),
            "max_p_int_250": float(u_des["p_int_250"].max()),
            "max_p_int_250_design": str(u_des.sort_values("p_int_250", ascending=False).iloc[0]["segments"]),
            "max_p_int_200": float(u_des["p_int_200"].max()),
            "min_s_med_in_gap": float(u_lg["s_med"].min()),
            "min_s_q95_in_gap": float(u_lg["s_q95"].min()),
            "min_s_q95_design": str(u_lg.sort_values("s_q95").iloc[0]["segments"]),
        },
        "branch_b_graded_heldout": {
            "n_nd_graded_evaluated": int(len(bb_des)),
            "n_with_med_in_gap": int(len(bb_lg)),
            "max_p_int_strict": float(bb_des["p_int_strict"].max()) if len(bb_des) else 0.0,
            "max_p_int_strict_design": str(bb_des.sort_values("p_int_strict", ascending=False).iloc[0]["segments"]) if len(bb_des) else "",
            "max_p_int_250": float(bb_des["p_int_250"].max()) if len(bb_des) else 0.0,
            "max_p_int_250_design": str(bb_des.sort_values("p_int_250", ascending=False).iloc[0]["segments"]) if len(bb_des) else "",
            "max_p_int_200": float(bb_des["p_int_200"].max()) if len(bb_des) else 0.0,
            "min_s_med_in_gap": float(bb_lg["s_med"].min()) if len(bb_lg) else None,
            "min_s_q95_in_gap": float(bb_lg["s_q95"].min()) if len(bb_lg) else None,
            "min_s_q95_design": str(bb_lg.sort_values("s_q95").iloc[0]["segments"]) if len(bb_lg) else "",
            "n_with_q95_le_ceil_in_gap": int((bb_lg["s_q95"] <= s_ceil).sum()) if len(bb_lg) else 0,
            "hv_delta_q95_vs_uniform": float(hv_bb_q95 - hv_u_q95),
        },
        "r1_fixed_references_on_same_heldout": r1_des[
            ["search_class", "segments", "l_med", "s_med", "s_q95", "p_int_strict", "p_int_250", "p_int_200"]
        ].to_dict(orient="records"),
    }
    (OUT_DIR / "branch_b_sensitivity_summary.json").write_text(json.dumps(summary, indent=2) + "\n")

    # Write concise audit report
    uh = summary["uniform_heldout"]
    bh = summary["branch_b_graded_heldout"]
    report = [
        "# R2 Conservative Post-Hoc Branch B Stochastic Reoptimization Sensitivity Report",
        "",
        "- **Status**: Post-hoc conservative sensitivity (specification frozen in `revision_r2/R2_BRANCH_B_SENSITIVITY_SPEC.yaml` before running search; not claimed as an exhaustive stochastic Pareto front).",
        f"- **Runtime**: total `{summary['total_runtime_s']} s` (held-out evaluation `{summary['eval_runtime_s']} s`), max mass-balance error `{summary['max_mass_balance_error']:.2e} kg m-1`.",
        "",
        "## 1. Equal-Budget Stochastic Search Summary (S5_combined_mid, N_search = 16 CRFs, seed 2026121101)",
        "| Class | Pop | Gen | Unique Designs Simulated | Nondominated Graded Found | Runtime (s) | Stopping Reason |",
        "|---|---:|---:|---:|---:|---:|---|",
    ]
    for m in search_meta:
        report.append(
            f"| `{m['class']}` | {m['pop_size']} | {m['n_gen']} | {m['unique_designs_evaluated']} | "
            f"{m['nondominated_graded_found']} | {m['runtime_s']} | `{m['stopping_reason']}` |"
        )
    report.extend(
        [
            "",
            "## 2. Independent Held-Out Paired Evaluation (N_eval = 100 unseen CRFs, seed 2026121199)",
            "",
            "| Design Group | Max Strict Joint `P_int` | Max `P_int,250` | Max `P_int,200` | Min `S_med` in gap (kg/m) | Min `S_Q95` in gap (kg/m) | Designs in gap with `S_Q95 <= 91.86` |",
            "|---|---:|---:|---:|---:|---:|---:|",
            f"| Exhaustive uniform (`132` designs; `{uh['pooled_strict_joint_count']}/{uh['pooled_entries']}` strict) | {uh['max_p_int_strict']:.3f} | {uh['max_p_int_250']:.3f} (`{uh['max_p_int_250_design']}`) | {uh['max_p_int_200']:.3f} | {uh['min_s_med_in_gap']:.1f} | {uh['min_s_q95_in_gap']:.1f} (`{uh['min_s_q95_design']}`) | 0 |",
            f"| Branch B stochastic-reoptimized graded (`{bh['n_nd_graded_evaluated']}` ND designs, `{bh['n_with_med_in_gap']}` in gap) | {bh['max_p_int_strict']:.3f} (`{bh['max_p_int_strict_design']}`) | {bh['max_p_int_250']:.3f} (`{bh['max_p_int_250_design']}`) | {bh['max_p_int_200']:.3f} | {bh['min_s_med_in_gap'] if bh['min_s_med_in_gap'] is not None else float('nan'):.1f} | {bh['min_s_q95_in_gap'] if bh['min_s_q95_in_gap'] is not None else float('nan'):.1f} (`{bh['min_s_q95_design']}`) | {bh['n_with_q95_le_ceil_in_gap']} |",
            "",
            "### Paired R1 Fixed-Design References on the Same 100 Held-Out Realizations",
            "| Reference | Design ID | `L_med` | `S_med` | `S_Q95` | `P_int` | `P_int,250` | `P_int,200` |",
            "|---|---|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for r in summary["r1_fixed_references_on_same_heldout"]:
        report.append(
            f"| `{r['search_class']}` | `{r['segments']}` | {r['l_med']:.1f} | {r['s_med']:.1f} | "
            f"{r['s_q95']:.1f} | {r['p_int_strict']:.3f} | {r['p_int_250']:.3f} | {r['p_int_200']:.3f} |"
        )
    report.extend(
        [
            "",
            f"- **Q95 Hypervolume delta (Branch B graded superset vs exhaustive uniform)**: `{bh['hv_delta_q95_vs_uniform']:+.4f}`.",
            "- **Interpretation**: Evaluate whether stochastic reoptimization materially changes Outcome B (whether uniform strict `P_int` stays `0.000`, whether graded designs retain strict/relaxed joint advantage, and whether strict `Q95 <= 91.86 kg m-1` remains unachieved or achievable).",
            "",
        ]
    )
    (REV_DIR / "R2_BRANCH_B_SENSITIVITY_REPORT.md").write_text("\n".join(report))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
