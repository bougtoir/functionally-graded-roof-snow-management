"""Phase 6 & 8: Paired spatial variability factorial experiment for CRST-D-26-01129 R2.

Reads the frozen specification from revision_r2/R2_SPATIAL_VARIABILITY_FREEZE.yaml,
evaluates all 132 constructable uniform designs and all 185 unique R1 nondominated
graded designs under common random fields, checkpoints each scenario to Parquet,
and writes results/r2/R2_SPATIAL_VARIABILITY_RAW_RESULTS.parquet.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import replace
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, "scripts")
from r1_analyze import parse  # noqa: E402

from graded_roof.fast_v2 import simulate_v2_fast  # noqa: E402
from graded_roof.optimization_v2 import (  # noqa: E402
    constructability_from_config,
    design_from_segments,
    weather_set_v2,
)
from graded_roof.simulation_v2 import EventSpec  # noqa: E402
from graded_roof.spatial_v2 import (  # noqa: E402
    GlobalPerturbation,
    SpatialScenario,
    apply_spatial_realization,
    build_realization,
    cell_centers_m,
    cholesky_factor,
)
from graded_roof.study import simulation_config  # noqa: E402

FREEZE_PATH = Path("revision_r2/R2_SPATIAL_VARIABILITY_FREEZE.yaml")
OUT_DIR = Path("results/r2")
CKPT_DIR = OUT_DIR / "checkpoints"
_W: dict = {}


def load_design_catalog() -> pd.DataFrame:
    uni = pd.read_csv("results/r1/optimization/uniform_constructable_evaluated.csv")
    fronts = {
        name: set(pd.read_csv(f"results/r1/pareto/front_{name}.csv")["segments"])
        for name in ("uniform", "geometry", "surface", "joint", "combined")
    }
    uni_set = set(uni["segments"])
    all_graded = sorted(
        (fronts["geometry"] | fronts["surface"] | fronts["joint"] | fronts["combined"]) - uni_set
    )
    rows = []
    for seg in sorted(uni_set):
        rows.append(
            {
                "segments": seg,
                "is_uniform": True,
                "in_front_uniform": seg in fronts["uniform"],
                "in_front_geometry": seg in fronts["geometry"],
                "in_front_surface": seg in fronts["surface"],
                "in_front_joint": seg in fronts["joint"],
                "in_front_combined": seg in fronts["combined"],
                "primary_class": "uniform",
                "n_segments": 1,
            }
        )
    for seg in all_graded:
        if seg in fronts["joint"]:
            pclass = "joint"
        elif seg in fronts["geometry"]:
            pclass = "geometry"
        elif seg in fronts["surface"]:
            pclass = "surface"
        else:
            pclass = "joint"
        rows.append(
            {
                "segments": seg,
                "is_uniform": False,
                "in_front_uniform": False,
                "in_front_geometry": seg in fronts["geometry"],
                "in_front_surface": seg in fronts["surface"],
                "in_front_joint": seg in fronts["joint"],
                "in_front_combined": seg in fronts["combined"],
                "primary_class": pclass,
                "n_segments": seg.count(";") + 1,
            }
        )
    return pd.DataFrame(rows)


def _lognormal(rng: np.random.Generator, cv: float, n: int) -> np.ndarray:
    sigma = np.sqrt(np.log1p(cv * cv))
    return rng.lognormal(-0.5 * sigma * sigma, sigma, n)


def global_r1_draws(cfg: dict, n: int, seed: int) -> list[GlobalPerturbation]:
    cv = cfg["robustness"]["coefficient_of_variation"]
    rng = np.random.default_rng(seed)
    ff = _lognormal(rng, cv["friction"], n)
    af = _lognormal(rng, cv["adhesion"], n)
    df = _lognormal(rng, cv["fresh_snow_density"], n)
    sf = _lognormal(rng, cv["snowfall"], n)
    to = rng.normal(0.0, cv["temperature_sd_c"], n)
    return [
        GlobalPerturbation(
            friction_factor=float(ff[i]),
            adhesion_factor=float(af[i]),
            density_factor=float(df[i]),
            snowfall_factor=float(sf[i]),
            temperature_offset_c=float(to[i]),
        )
        for i in range(n)
    ]


def _init_worker(cfg: dict, dt_h: float, catalog_records: list[dict]) -> None:
    c = constructability_from_config(cfg)
    sim = simulation_config(cfg)
    weathers = weather_set_v2(cfg, dt_h)
    spec = EventSpec(windows_h=(1.0,))
    designs = [
        (rec, design_from_segments(parse(rec["segments"]), c, rec["segments"]))
        for rec in catalog_records
    ]
    _W.update(cfg=cfg, dt_h=dt_h, c=c, sim=sim, weathers=weathers, spec=spec, designs=designs)


def _run_one_realization(args: tuple) -> list[dict]:
    sc_dict, rid, seed, gp_dict = args
    sc = SpatialScenario(**sc_dict)
    gp = GlobalPerturbation(**gp_dict) if gp_dict is not None else None
    c = _W["c"]
    sim = _W["sim"]
    weathers = _W["weathers"]
    spec = _W["spec"]

    if gp is not None:
        sim = replace(sim, initial_density_kg_m3=sim.initial_density_kg_m3 * gp.density_factor)
        weathers = weather_set_v2(
            _W["cfg"],
            _W["dt_h"],
            snowfall_factor=gp.snowfall_factor,
            temperature_offset_c=gp.temperature_offset_c,
        )

    chol = cholesky_factor(cell_centers_m(c.cells, c.length_m), sc.corr_length_m)
    real = build_realization(
        sc,
        cells=c.cells,
        length_m=c.length_m,
        seed=seed,
        realization_id=rid,
        chol=chol,
        global_perturbation=gp,
    )

    rows = []
    for rec, base_design in _W["designs"]:
        dp, w_snow = apply_spatial_realization(base_design, real)
        per = [simulate_v2_fast(dp, w, sim, spec, snowfall_weights=w_snow) for w in weathers]
        row = {
            "scenario": sc.name,
            "realization": rid,
            "seed": seed,
            "segments": rec["segments"],
            "primary_class": rec["primary_class"],
            "is_uniform": rec["is_uniform"],
            "in_front_geometry": rec["in_front_geometry"],
            "in_front_surface": rec["in_front_surface"],
            "in_front_joint": rec["in_front_joint"],
            "in_front_combined": rec["in_front_combined"],
            "n_segments": rec["n_segments"],
            "roof_length_m": c.length_m,
            "l_max_kg_per_m": max(r.l_max_kg_per_m for r in per),
            "s_event_max_kg_per_m": max(r.s_event_max_kg_per_m for r in per),
            "s_window_1h_kg_per_m": max(r.s_window_max_kg_per_m[1.0] for r in per),
            "total_shed_kg_per_m": max(r.total_shed_kg_per_m for r in per),
            "residual_max_kg_per_m": max(r.residual_mass_kg_per_m for r in per),
            "event_count_max": max(r.event_count for r in per),
            "mass_balance_abs_max": max(abs(r.mass_balance_error_kg_per_m) for r in per),
        }
        for r, w in zip(per, weathers, strict=True):
            row[f"l_max__{w.name}"] = r.l_max_kg_per_m
            row[f"s_event_max__{w.name}"] = r.s_event_max_kg_per_m
        rows.append(row)
    return rows


def run_scenario(
    name: str,
    sc_cfg: dict,
    n_real: int,
    master_seed: int,
    sc_index: int,
    cfg: dict,
    dt_h: float,
    catalog: pd.DataFrame,
    workers: int,
) -> pd.DataFrame:
    sc_dict = {
        "name": name,
        "cv_snow": float(sc_cfg["cv_snow"]),
        "cv_mu": float(sc_cfg["cv_mu"]),
        "cv_adhesion": float(sc_cfg["cv_adhesion"]),
        "corr_length_m": float(sc_cfg["corr_length_m"]),
        "rho_mu_c": float(sc_cfg["rho_mu_c"]),
        "include_global_r1": bool(sc_cfg["include_global_r1"]),
    }
    gdraws = (
        global_r1_draws(cfg, n_real, seed=cfg["robustness"]["seed"])
        if sc_dict["include_global_r1"]
        else [None] * n_real
    )
    # Use identical base realization seeds across scenarios that share the same
    # spatial noise basis, offset only by realization id so cross-scenario comparisons
    # also enjoy common random numbers.
    tasks = []
    for rid in range(n_real):
        seed = master_seed + rid
        gp_dict = (
            {
                "friction_factor": gdraws[rid].friction_factor,
                "adhesion_factor": gdraws[rid].adhesion_factor,
                "density_factor": gdraws[rid].density_factor,
                "snowfall_factor": gdraws[rid].snowfall_factor,
                "temperature_offset_c": gdraws[rid].temperature_offset_c,
            }
            if gdraws[rid] is not None
            else None
        )
        tasks.append((sc_dict, rid, seed, gp_dict))

    t0 = time.perf_counter()
    cat_records = catalog.to_dict("records")
    if workers > 1 and len(tasks) > 1:
        with Pool(workers, initializer=_init_worker, initargs=(cfg, dt_h, cat_records)) as pool:
            chunks = pool.map(_run_one_realization, tasks)
    else:
        _init_worker(cfg, dt_h, cat_records)
        chunks = [_run_one_realization(t) for t in tasks]
    rows = [r for chunk in chunks for r in chunk]
    df = pd.DataFrame(rows)
    elapsed = time.perf_counter() - t0
    print(
        f"[{name}] {n_real} realizations x {len(catalog)} designs = {len(df)} rows "
        f"in {elapsed:.1f}s ({len(df) / max(elapsed, 1e-6):.1f} eval/s)",
        flush=True,
    )
    return df


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pilot", action="store_true", help="Run 20-realization pilot only")
    parser.add_argument("--production", action="store_true", help="Run full frozen factorial")
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--scenarios", nargs="*", default=None)
    args = parser.parse_args()

    freeze = yaml.safe_load(FREEZE_PATH.read_text())
    cfg = yaml.safe_load(open("config/production.yaml"))
    dt_h = float(freeze["r1_production_dt_h"])
    master_seed = int(freeze["spatial_field_model"]["master_seed"])
    catalog = load_design_catalog()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    CKPT_DIR.mkdir(parents=True, exist_ok=True)
    catalog.to_csv(OUT_DIR / "design_catalog.csv", index=False)

    if args.pilot:
        sc_name = freeze["pilot_and_stopping_rule"]["pilot_scenario"]
        n_pilot = int(freeze["pilot_and_stopping_rule"]["pilot_realizations"])
        df = run_scenario(
            sc_name,
            freeze["scenarios"][sc_name],
            n_pilot,
            master_seed,
            0,
            cfg,
            dt_h,
            catalog,
            args.workers,
        )
        df.to_parquet(OUT_DIR / "pilot_S5_combined_mid.parquet", index=False)
        gap_lo = float(freeze["uniform_gap_r1_reference"]["l_max_lo_kg_per_m"])
        gap_hi = float(freeze["uniform_gap_r1_reference"]["l_max_hi_kg_per_m"])
        s_ceil = float(freeze["uniform_gap_r1_reference"]["s_event_max_reference_ceiling_kg_per_m"])
        in_int = (
            (df["l_max_kg_per_m"] > gap_lo)
            & (df["l_max_kg_per_m"] < gap_hi)
            & (df["s_event_max_kg_per_m"] <= s_ceil)
        )
        df = df.assign(in_r1_intermediate=in_int)
        by_des = df.groupby(["is_uniform", "segments"])["in_r1_intermediate"].mean().reset_index()
        for is_u, label in ((True, "uniform"), (False, "graded")):
            sub = by_des[by_des["is_uniform"] == is_u]["in_r1_intermediate"]
            max_p = float(sub.max())
            se_100 = float(np.sqrt(max_p * (1.0 - max_p) / 100.0))
            se_50 = float(np.sqrt(max_p * (1.0 - max_p) / 50.0))
            print(
                f"Pilot [{label}]: max P_int={max_p:.3f}, count(P_int>0)={(sub > 0).sum()}, "
                f"projected SE@100={se_100:.3f}, SE@50={se_50:.3f}"
            )
        return

    if args.production:
        t_start = time.perf_counter()
        meta_rows = []
        all_dfs = []
        sc_items = list(freeze["scenarios"].items())
        if args.scenarios:
            sc_items = [(k, v) for k, v in sc_items if k in set(args.scenarios)]
        for idx, (sc_name, sc_cfg) in enumerate(sc_items):
            ckpt = CKPT_DIR / f"{sc_name}.parquet"
            n_real = int(sc_cfg["target_realizations"])
            if ckpt.exists():
                df = pd.read_parquet(ckpt)
                if len(df) == n_real * len(catalog):
                    print(f"[{sc_name}] loaded valid checkpoint ({len(df)} rows)", flush=True)
                    all_dfs.append(df)
                    meta_rows.append(
                        {
                            "scenario": sc_name,
                            "realizations": n_real,
                            "rows": len(df),
                            "cached": True,
                        }
                    )
                    continue
            t_sc = time.perf_counter()
            df = run_scenario(
                sc_name, sc_cfg, n_real, master_seed, idx, cfg, dt_h, catalog, args.workers
            )
            df.to_parquet(ckpt, index=False)
            all_dfs.append(df)
            meta_rows.append(
                {
                    "scenario": sc_name,
                    "realizations": n_real,
                    "rows": len(df),
                    "cached": False,
                    "runtime_s": round(time.perf_counter() - t_sc, 2),
                }
            )
        full = pd.concat(all_dfs, ignore_index=True)
        full.to_parquet(OUT_DIR / "R2_SPATIAL_VARIABILITY_RAW_RESULTS.parquet", index=False)
        meta = {
            "total_rows": int(len(full)),
            "total_runtime_s": round(time.perf_counter() - t_start, 2),
            "scenarios": meta_rows,
        }
        (OUT_DIR / "run_metadata.json").write_text(json.dumps(meta, indent=2) + "\n")
        print(
            f"Wrote R2_SPATIAL_VARIABILITY_RAW_RESULTS.parquet ({len(full)} rows) "
            f"in {meta['total_runtime_s']:.1f}s",
            flush=True,
        )


if __name__ == "__main__":
    main()
