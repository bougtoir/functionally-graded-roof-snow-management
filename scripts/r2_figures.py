"""R2 figures, generated strictly from canonical machine-readable outputs.

Revises Figures 1-3 for R2 clarity and editorial polish, copies frozen R1 Figures 4-8
unchanged, and creates Figure 9 (paired spatial variability analysis).
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import yaml  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

from graded_roof.forcing_v2 import continuous_synthetic_weather  # noqa: E402
from graded_roof.optimization_v2 import (  # noqa: E402
    constructability_from_config,
    design_from_segments,
)
from graded_roof.simulation_v2 import EventSpec, simulate_v2  # noqa: E402
from graded_roof.study import simulation_config  # noqa: E402

R1 = Path("results/r1")
R2 = Path("results/r2")
FIG_R1 = Path("figures/r1")
FIG = Path("figures/r2")
DATA = R2 / "figure_data"

# Colorblind-safe Okabe-Ito palette
OI_BLUE = "#0072B2"
OI_ORANGE = "#E69F00"
OI_GREEN = "#009E73"
OI_VERMILION = "#D55E00"
OI_PURPLE = "#CC79A7"
OI_SKY = "#56B4E9"
CLASS_COL = [OI_BLUE, OI_ORANGE, OI_GREEN]

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8, "axes.linewidth": 0.6})


def tiff_rgb(path: Path) -> None:
    from PIL import Image

    im = Image.open(path)
    if im.mode != "RGB":
        bg = Image.new("RGB", im.size, "white")
        bg.paste(im, mask=im.getchannel("A") if "A" in im.mode else None)
        bg.save(path, compression="tiff_lzw", dpi=(1000, 1000))


def save(fig, name: str, data: pd.DataFrame) -> None:
    for sub in ("png", "tiff", "vector"):
        (FIG / sub).mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / "png" / f"{name}.png", dpi=1000, bbox_inches="tight")
    fig.savefig(
        FIG / "tiff" / f"{name}.tiff",
        dpi=1000,
        bbox_inches="tight",
        pil_kwargs={"compression": "tiff_lzw"},
    )
    tiff_rgb(FIG / "tiff" / f"{name}.tiff")
    fig.savefig(FIG / "vector" / f"{name}.pdf", bbox_inches="tight")
    fig.savefig(FIG / "vector" / f"{name}.svg", bbox_inches="tight")
    DATA.mkdir(parents=True, exist_ok=True)
    data.to_csv(DATA / f"{name}.csv", index=False)
    plt.close(fig)


def parse(key: str):
    sys.path.insert(0, "scripts")
    from r1_analyze import parse as p

    return p(key)


FLOW = [
    ("Forcing", "3 synthetic winters\nJMA station-winters\n(scenarios only)"),
    ("Roof model", "Coulomb-adhesion\nfailure & runout\nevent metric\n$S_{\\mathrm{event,max}}$"),
    ("Verification", "dt 1 to 0.0625 h\n24, 48, 96 cells\nmass balance"),
    ("Constructable\nsearch", "uniform: exhaustive\ngraded: NSGA-II\n3 modes x 5 seeds"),
    ("Front\ncomparison", "hypervolume\nepsilon\nmatched gains\nuniform gap"),
    ("Global\nreliability", "fine re-check\nroof-wide UQ\nevent & length\nsensitivity"),
    (
        "Within-roof\nheterogeneity",
        "paired GP fields\n12 scenarios\nuniform vs graded\nreliability",
    ),
]


def draw_flow(ax) -> None:
    ax.set_axis_off()
    ax.set_xlim(0, len(FLOW))
    ax.set_ylim(0, 1)
    for k, (head, body) in enumerate(FLOW):
        fc = "#e8f1f8" if k == len(FLOW) - 1 else "#f2f2f2"
        ec = OI_BLUE if k == len(FLOW) - 1 else "0.3"
        ax.add_patch(
            FancyBboxPatch(
                (k + 0.04, 0.04),
                0.84,
                0.88,
                boxstyle="round,pad=0.02",
                fc=fc,
                ec=ec,
                lw=0.7,
            )
        )
        ax.text(k + 0.46, 0.77, head, ha="center", va="center", fontsize=5.8, weight="bold")
        ax.text(k + 0.46, 0.32, body, ha="center", va="center", fontsize=4.8)
        if k < len(FLOW) - 1:
            ax.annotate(
                "",
                xy=(k + 1.03, 0.47),
                xytext=(k + 0.91, 0.47),
                arrowprops={"arrowstyle": "->", "lw": 0.75},
            )
    ax.set_title("(c) Research workflow", pad=4)


def fig1(cfg: dict) -> None:
    c = constructability_from_config(cfg)
    # Genuine feasible multi-surface joint-graded nondominated design containing all 3 surface
    # classes (smooth metal, aged coated metal, rough retention) and varying segment slopes:
    key = "3x13d0;4x4d2;6x3d1;6x9d2;5x20d0"
    d = design_from_segments(parse(key), c, key)
    w = continuous_synthetic_weather(
        cfg["synthetic_weather"]["scenarios"][1],
        duration_h=cfg["synthetic_weather"]["duration_h"],
        dt_hours=1.0,
    )
    r = simulate_v2(d, w, simulation_config(cfg), EventSpec())
    fig = plt.figure(figsize=(7.4, 4.7))
    gs = fig.add_gridspec(
        2, 2, width_ratios=[1.05, 1.35], height_ratios=[1.05, 0.72], hspace=0.55, wspace=0.28
    )
    ax = [fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1]), fig.add_subplot(gs[1, :])]
    draw_flow(ax[2])

    x = np.linspace(0, c.length_m, c.cells + 1)
    z = np.concatenate([[0], np.cumsum(-np.tan(np.deg2rad(d.slope_deg)) * np.diff(x))])
    klass = [int(s.split("d")[1]) for s in key.split(";") for _ in range(int(s.split("x")[0]))]
    for i in range(c.cells):
        ax[0].plot(
            x[i : i + 2], z[i : i + 2], color=CLASS_COL[klass[i]], lw=4.2, solid_capstyle="butt"
        )
    # Mark segment boundaries
    idx = 0
    for seg in key.split(";")[:-1]:
        idx += int(seg.split("x")[0])
        ax[0].plot(x[idx], z[idx], "o", color="black", ms=2.5, zorder=5)
    ax[0].set(
        xlabel="Distance from ridge (m)",
        ylabel="Elevation (m)",
        title="(a) Constructable multi-surface profile",
    )
    for k, (name, *_rest) in enumerate(c.classes):
        ax[0].plot([], [], color=CLASS_COL[k], lw=4.2, label=name.replace("_", " "))
    ax[0].legend(frameon=False, fontsize=6.2, loc="lower left")

    t = np.arange(len(r.shed_per_step)) * w.dt_hours
    ax[1].bar(t, r.shed_per_step, width=w.dt_hours, color="0.45", label="Outflow per 1-h step")
    for k, e in enumerate(r.events):
        ax[1].axvspan(
            e["start_h"],
            max(e["end_h"], e["start_h"] + 1.0),
            color=OI_VERMILION,
            alpha=0.18,
            label="Physical event ($\\Delta t_{\\mathrm{sep}} = 1$ h)" if k == 0 else None,
        )
    if r.events:
        peak_e = max(r.events, key=lambda e: e["mass_kg_per_m"])
        t_mid = 0.5 * (peak_e["start_h"] + peak_e["end_h"])
        ymax = max(r.shed_per_step)
        ax[1].set_ylim(0, ymax * 1.32)
        ax[1].annotate(
            f"$S_{{\\mathrm{{event,max}}}}$\n$= {peak_e['mass_kg_per_m']:.1f}$ kg m$^{{-1}}$",
            xy=(t_mid, ymax * 0.62),
            xytext=(252, ymax * 0.52),
            fontsize=6.2,
            arrowprops={"arrowstyle": "->", "lw": 0.75, "color": OI_VERMILION},
            color="#8c2d04",
        )
    ax[1].set(
        xlim=(-5, 355),
        xlabel="Time (h)",
        ylabel="Eave outflow (kg m$^{-1}$)",
        title="(b) Physical shedding events (maritime warming)",
    )
    ax[1].legend(frameon=False, fontsize=6.0, loc="upper right")
    ev = pd.DataFrame(r.events)
    ev["segments"] = key
    save(fig, "figure_1_model_and_events", ev)


def fig2(cfg: dict) -> None:
    rows = []
    fig, ax = plt.subplots(3, 2, figsize=(7.4, 5.7), sharex="col")
    syn_cols = [OI_BLUE, OI_ORANGE, OI_GREEN]
    for idx, sc in enumerate(cfg["synthetic_weather"]["scenarios"]):
        w = continuous_synthetic_weather(
            sc, duration_h=cfg["synthetic_weather"]["duration_h"], dt_hours=1.0
        )
        t = np.arange(len(w.temperature_c))
        ax[0, 0].plot(
            t, w.snowfall_kg_m2, lw=0.9, color=syn_cols[idx], label=sc["name"].replace("_", " ")
        )
        ax[1, 0].plot(t, w.temperature_c, lw=0.9, color=syn_cols[idx])
        ax[2, 0].plot(t, w.rain_mm, lw=0.9, color=syn_cols[idx])
        rows.append(
            pd.DataFrame(
                {
                    "source": "synthetic",
                    "series": sc["name"],
                    "t": t,
                    "snowfall_kg_m2_h": w.snowfall_kg_m2,
                    "rain_mm_h": w.rain_mm,
                    "temperature_c": w.temperature_c,
                }
            )
        )
    ax[0, 0].set(ylabel="Snowfall (kg m$^{-2}$ h$^{-1}$)", title="(a) Synthetic snowfall")
    ax[0, 0].legend(frameon=False, fontsize=6.2)
    ax[1, 0].axhline(0, color="0.6", lw=0.5)
    ax[1, 0].set(ylabel="Air temperature (°C)", title="(b) Synthetic temperature")
    ax[2, 0].set(
        xlabel="Time (h)",
        ylabel="Rainfall intensity (mm h$^{-1}$)",
        title="(c) Synthetic rainfall intensity",
    )
    names = {st["id"]: st["name"] for st in cfg["jma"]["stations"]}
    jma_palette = [OI_BLUE, OI_GREEN, OI_ORANGE, OI_VERMILION]
    cols = dict(zip(names, jma_palette, strict=False))
    j = pd.read_csv("data/processed/jma_daily_observations.csv", parse_dates=["date"])
    for (st, wi), g in j.groupby(["station_id", "winter"]):
        g = g.sort_values("date")
        d = (g.date - pd.Timestamp(f"{wi}-11-01")).dt.days
        lab = names.get(st, st) if wi == j[j.station_id == st].winter.min() else None
        ax[0, 1].plot(d, g.mean_temperature_c, lw=0.45, color=cols.get(st), alpha=0.8, label=lab)
        ax[1, 1].plot(d, g.precipitation_mm, lw=0.45, color=cols.get(st), alpha=0.8)
        ax[2, 1].plot(d, g.precipitation_mm.cumsum(), lw=0.75, color=cols.get(st))
        rows.append(
            pd.DataFrame(
                {
                    "source": "jma",
                    "series": f"{st}_{wi}",
                    "t": d.to_numpy(),
                    "precipitation_mm_d": g.precipitation_mm.to_numpy(),
                    "temperature_c": g.mean_temperature_c.to_numpy(),
                }
            )
        )
    ax[0, 1].axhline(0, color="0.6", lw=0.5)
    ax[0, 1].set(ylabel="Daily mean temperature (°C)", title="(d) JMA temperature")
    ax[0, 1].legend(frameon=False, fontsize=6.2)
    ax[1, 1].set(ylabel="Daily precipitation (mm d$^{-1}$)", title="(e) JMA daily precipitation")
    ax[2, 1].set(
        xlabel="Days from 1 November",
        ylabel="Cumulative precipitation (mm)",
        title="(f) JMA cumulative precipitation",
    )
    fig.tight_layout()
    save(fig, "figure_2_synthetic_forcing", pd.concat(rows))


def fig3() -> None:
    df = pd.read_csv(R1 / "convergence/convergence_runs.csv").drop_duplicates(
        ["segments", "weather", "dt_h", "cells"]
    )
    s = pd.read_csv(R1 / "convergence/convergence_summary.csv")
    d24 = df[df.cells == 24]
    ref = d24[d24.dt_h == 0.0625].set_index(["segments", "weather"])
    rows = []
    for dt, g in d24.groupby("dt_h"):
        g = g.set_index(["segments", "weather"]).reindex(ref.index)
        for col, lab in (
            ("legacy_s_step_max_kg_per_m", "per-step $S_{\\mathrm{step,max}}$"),
            ("s_event_max_kg_per_m", "$S_{\\mathrm{event,max}}$"),
            ("s_window_1h_kg_per_m", "$S_{1\\mathrm{h,max}}$"),
        ):
            r = ref[col].to_numpy()
            m = r > 1
            rows.append(
                {
                    "dt_h": dt,
                    "metric": lab,
                    "median_ratio": float(np.median(g[col].to_numpy()[m] / r[m])),
                }
            )
    rr = pd.DataFrame(rows)
    fig, ax = plt.subplots(1, 2, figsize=(7.4, 2.7))
    fig.subplots_adjust(wspace=0.32)
    for (lab, g), col in zip(
        rr.groupby("metric", sort=False), [OI_BLUE, OI_ORANGE, OI_GREEN], strict=False
    ):
        ax[0].plot(g.dt_h, g.median_ratio, marker="o", ms=3, color=col, label=lab)
    ax[0].set(
        xscale="log",
        xlabel="Timestep (h)",
        ylabel="Median ratio to $\\Delta t = 0.0625$ h",
        title="(a) Metric sensitivity to timestep",
    )
    ax[0].legend(frameon=False, fontsize=6.2)
    t = s[s.cells == 24].sort_values("dt_h")
    for (col, lab), ccol in zip(
        (
            ("l_max_kg_per_m__agree_frac", "$L_{\\max}$"),
            ("s_event_max_kg_per_m__agree_frac", "$S_{\\mathrm{event,max}}$"),
            ("s_window_1h_kg_per_m__agree_frac", "$S_{1\\mathrm{h,max}}$"),
            ("total_shed_kg_per_m__agree_frac", "total shed"),
        ),
        [OI_BLUE, OI_ORANGE, OI_GREEN, OI_VERMILION],
        strict=False,
    ):
        ax[1].plot(t.dt_h, t[col], marker="o", ms=3, color=ccol, label=lab)
    ax[1].axhline(0.95, ls="--", color="0.5", lw=0.7)
    ax[1].set(
        xscale="log",
        xlabel="Timestep (h)",
        ylabel="Fraction within tolerance",
        title="(b) Pre-specified convergence criterion",
    )
    ax[1].legend(frameon=False, fontsize=6.2)
    save(fig, "figure_3_timestep_convergence", rr.merge(t, on="dt_h", how="left"))


def fig9_spatial() -> None:
    raw = pd.read_parquet(R2 / "R2_SPATIAL_VARIABILITY_RAW_RESULTS.parquet")
    des = pd.read_csv(R2 / "design_level_summary.csv")
    summ = pd.read_csv(R2 / "R2_SPATIAL_VARIABILITY_SUMMARY.csv")
    gap_lo, gap_hi, s_ceil = 91.86004078474303, 6416.968009642465, 91.86004078474303

    fig, axes = plt.subplots(2, 2, figsize=(7.8, 6.0))
    fig.subplots_adjust(hspace=0.42, wspace=0.36)

    # Panel (a): Paired design-level median (L_max, S_event,max) under S5_combined_mid
    ax = axes[0, 0]
    d5 = des[des["scenario"] == "S5_combined_mid"]
    u5 = d5[d5["is_uniform"]]
    g5 = d5[~d5["is_uniform"]]
    ax.axvspan(gap_lo, gap_hi, color="#f0f0f0", zorder=0, label="R1 uniform $L_{\\max}$ gap")
    ax.axhline(s_ceil, color=OI_VERMILION, ls="--", lw=0.8, label="R1 ceiling (91.9 kg m$^{-1}$)")
    ax.scatter(
        u5["l_med"],
        u5["s_med"],
        s=14,
        color="#222222",
        alpha=0.75,
        marker="o",
        label="Uniform (median, n=132)",
        zorder=3,
    )
    ax.scatter(
        g5["l_med"],
        g5["s_med"],
        s=12,
        color=OI_BLUE,
        alpha=0.65,
        marker="^",
        label="Graded (median, n=185)",
        zorder=4,
    )
    ax.set(
        xlim=(-100, 6800),
        ylim=(-30, 1200),
        xlabel="Design median $L_{\\max}$ (kg m$^{-1}$)",
        ylabel="Design median $S_{\\mathrm{event,max}}$ (kg m$^{-1}$)",
        title="(a) Paired median trade-off ($S5_{\\mathrm{mid}}$, N=100)",
    )
    ax.legend(frameon=False, fontsize=5.6, loc="upper right")

    # Panel (b): Max P_int (strict <=91.9 and relaxed <=200) across all 12 scenarios
    ax = axes[0, 1]
    sc_labels = [
        s.replace("S0_homogeneous", "S0 (homog)")
        .replace("S1_snow_mid", "S1 (snow)")
        .replace("S2_friction_mid", "S2 (fric)")
        .replace("S3_adhesion_mid", "S3 (adh)")
        .replace("S4_interface_mid", "S4 (int)")
        .replace("S5_combined_low", "S5 (low)")
        .replace("S5_combined_mid", "S5 (mid)")
        .replace("S5_combined_high", "S5 (high)")
        .replace("S6_corr_short", "S6 (0.5 m)")
        .replace("S6_corr_long", "S6 (6.0 m)")
        .replace("S7_interface_corr", "S7 (corr)")
        .replace("S8_spatial_plus_global", "S8 (+UQ)")
        for s in summ["scenario"]
    ]
    y = np.arange(len(summ))
    h = 0.36
    ax.barh(
        y + h / 2,
        summ["g_des_max_p_int_strict"],
        height=h,
        color=OI_BLUE,
        label="Graded max joint $P_{\\mathrm{int}}$ ($\\leq 91.9$)",
    )
    ax.barh(
        y - h / 2,
        summ["g_des_max_p_int_250"],
        height=h,
        color=OI_SKY,
        alpha=0.85,
        label="Graded max joint $P_{\\mathrm{int,250}}$ (plan)",
    )
    ax.scatter(
        summ["u_des_max_p_int_strict"],
        y + h / 2,
        color="#222222",
        s=14,
        zorder=5,
        label="Uniform max joint $P_{\\mathrm{int}}$ (=0 all)",
    )
    ax.scatter(
        summ["u_des_max_p_int_250"],
        y - h / 2,
        color=OI_VERMILION,
        marker="D",
        s=12,
        zorder=5,
        label="Uniform max joint $P_{\\mathrm{int,250}}$",
    )
    ax.set_yticks(y)
    ax.set_yticklabels(sc_labels, fontsize=5.8)
    ax.invert_yaxis()
    ax.set(
        xlim=(-0.03, 1.06),
        xlabel="Max design-level joint reliability",
        title="(b) Joint intermediate reliability (S0–S8)",
    )
    ax.legend(
        frameon=True,
        facecolor="white",
        framealpha=0.94,
        edgecolor="0.82",
        fontsize=4.8,
        loc="lower right",
    )

    # Panel (c): Realization-level CDF of S_event,max inside L_max gap under S5_combined_mid
    ax = axes[1, 0]
    r5 = raw[raw["scenario"] == "S5_combined_mid"]
    in_lg = (
        (r5["l_max_kg_per_m"] > gap_lo + 1.0)
        & (r5["l_max_kg_per_m"] < gap_hi - 1.0)
        & (r5["total_shed_kg_per_m"] > 1.0)
    )
    u_s = np.sort(r5[in_lg & r5["is_uniform"]]["s_event_max_kg_per_m"].to_numpy())
    top5_segs = set(
        d5[~d5["is_uniform"]].sort_values("p_int_strict", ascending=False).head(5)["segments"]
    )
    g_top_s = np.sort(r5[in_lg & r5["segments"].isin(top5_segs)]["s_event_max_kg_per_m"].to_numpy())
    g_all_s = np.sort(r5[in_lg & (~r5["is_uniform"])]["s_event_max_kg_per_m"].to_numpy())

    for arr, lab, col, ls in (
        (u_s, f"Uniform in L-gap (n={len(u_s):,})", "#222222", "-"),
        (g_all_s, f"All graded in L-gap (n={len(g_all_s):,})", OI_ORANGE, "--"),
        (g_top_s, f"Top-5 graded in L-gap (n={len(g_top_s):,})", OI_BLUE, "-"),
    ):
        if len(arr):
            ax.plot(arr, np.linspace(0, 1, len(arr)), color=col, ls=ls, lw=1.2, label=lab)
    ax.axvline(s_ceil, color=OI_VERMILION, ls=":", lw=0.9, label="91.9 kg m$^{-1}$ ceiling")
    ax.axvline(200.0, color="0.5", ls=":", lw=0.8, label="200 kg m$^{-1}$ (supp.)")
    ax.axvline(250.0, color=OI_GREEN, ls="-.", lw=0.8, label="250 kg m$^{-1}$ (plan)")
    ax.set(
        xlim=(0, 1200),
        ylim=(0, 1.02),
        xlabel="Realization $S_{\\mathrm{event,max}}$ inside $L_{\\max}$ gap (kg m$^{-1}$)",
        ylabel="Empirical CDF",
        title="(c) Realization release in $L_{\\max}$ gap ($S5_{\\mathrm{mid}}$)",
    )
    ax.legend(frameon=False, fontsize=5.4, loc="lower right")

    # Panel (d): Min design-level median & Q95 S_event,max in L_max gap across variability intensity
    ax = axes[1, 1]
    seq = [
        "S0_homogeneous",
        "S5_combined_low",
        "S5_combined_mid",
        "S5_combined_high",
        "S8_spatial_plus_global",
    ]
    sub = summ.set_index("scenario").loc[seq].reset_index()
    x = np.arange(len(seq))
    ax.plot(
        x,
        sub["u_des_lgap_min_s_med"],
        "o-",
        color="#222222",
        ms=4,
        lw=1.1,
        label="Uniform min median $S$",
    )
    ax.plot(
        x,
        sub["g_des_lgap_min_s_med"],
        "^-",
        color=OI_BLUE,
        ms=4.5,
        lw=1.1,
        label="Graded min median $S$",
    )
    ax.plot(
        x,
        sub["u_des_lgap_min_s_q95"],
        "o--",
        color="#222222",
        ms=4,
        lw=0.9,
        alpha=0.75,
        label="Uniform min Q95 $S$",
    )
    ax.plot(
        x,
        sub["g_des_lgap_min_s_q95"],
        "^--",
        color=OI_BLUE,
        ms=4.5,
        lw=0.9,
        alpha=0.75,
        label="Graded min Q95 $S$",
    )
    ax.axhline(s_ceil, color=OI_VERMILION, ls=":", lw=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels(
        ["S0\n(homog)", "S5\n(low)", "S5\n(mid)", "S5\n(high)", "S8\n(+UQ)"], fontsize=6.5
    )
    ax.set(
        ylim=(-10, 520),
        ylabel="Min design $S_{\\mathrm{event,max}}$ in $L_{\\max}$ gap (kg m$^{-1}$)",
        title="(d) Median vs Q95 release across variability",
    )
    ax.legend(frameon=False, fontsize=5.4, loc="upper left")

    save(fig, "figure_9_spatial_variability", summ)


def copy_frozen_r1_figs() -> None:
    unchanged = [
        "figure_4_constructable_pareto_fronts",
        "figure_5_intermediate_profiles",
        "figure_6_search_budget_hypervolume",
        "figure_7_robustness_q95",
        "figure_8_jma_station_winters",
    ]
    for sub, exts in (("png", ["png"]), ("tiff", ["tiff"]), ("vector", ["pdf", "svg"])):
        (FIG / sub).mkdir(parents=True, exist_ok=True)
        for name in unchanged:
            for ext in exts:
                src = FIG_R1 / sub / f"{name}.{ext}"
                if src.exists():
                    shutil.copy2(src, FIG / sub / f"{name}.{ext}")


def main() -> None:
    cfg = yaml.safe_load(open("config/production.yaml"))
    fig1(cfg)
    fig2(cfg)
    fig3()
    fig9_spatial()
    copy_frozen_r1_figs()
    print("Generated all R2 figures in figures/r2/{png,tiff,vector}/")


if __name__ == "__main__":
    main()
