"""Optional C-accelerated backend for simulate_v2 (exact equivalence verified in pytest).

Falls back transparently to pure-Python ``simulate_v2`` if no C compiler is available.
"""

from __future__ import annotations

import ctypes
import subprocess
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from graded_roof.models import RoofDesign, SimulationConfig, WeatherSeries
from graded_roof.simulation_v2 import (
    EventSpec,
    OutflowLog,
    max_window_mass,
    segment_events,
    simulate_v2,
)

_C_SRC = Path(__file__).with_name("_sim_v2_fast.c")
_SO_PATH = Path(__file__).with_name("_sim_v2_fast.so")
_LIB: ctypes.CDLL | None = None
_TRIED_LOAD = False
_MAX_BUF = 65536


class _SimOut(ctypes.Structure):
    _fields_ = [
        ("l_max", ctypes.c_double),
        ("total_input", ctypes.c_double),
        ("total_melt", ctypes.c_double),
        ("residual", ctypes.c_double),
        ("n_imp", ctypes.c_int),
        ("n_str", ctypes.c_int),
        ("overflow", ctypes.c_int),
    ]


@dataclass(frozen=True)
class FastV2Summary:
    l_max_kg_per_m: float
    s_event_max_kg_per_m: float
    s_window_max_kg_per_m: dict[float, float]
    total_shed_kg_per_m: float
    residual_mass_kg_per_m: float
    event_count: int
    mass_balance_error_kg_per_m: float


def _load_lib() -> ctypes.CDLL | None:
    global _LIB, _TRIED_LOAD
    if _TRIED_LOAD:
        return _LIB
    _TRIED_LOAD = True
    if not _SO_PATH.exists() or (
        _C_SRC.exists() and _C_SRC.stat().st_mtime > _SO_PATH.stat().st_mtime
    ):
        try:
            subprocess.run(
                ["gcc", "-O3", "-shared", "-fPIC", str(_C_SRC), "-o", str(_SO_PATH), "-lm"],
                check=True,
                capture_output=True,
            )
        except Exception:
            _LIB = None
            return None
    try:
        lib = ctypes.CDLL(str(_SO_PATH))
        dp = ctypes.POINTER(ctypes.c_double)
        lib.simulate_v2_kernel.argtypes = [
            ctypes.c_int,
            ctypes.c_double,
            ctypes.c_double,
            dp,
            dp,
            dp,
            dp,
            dp,
            ctypes.c_int,
            ctypes.c_double,
            dp,
            dp,
            dp,
            ctypes.c_double,
            ctypes.c_int,
            ctypes.c_double,
            ctypes.c_double,
            ctypes.c_double,
            ctypes.c_double,
            ctypes.c_double,
            ctypes.c_double,
            ctypes.c_double,
            ctypes.c_double,
            ctypes.c_double,
            ctypes.c_double,
            ctypes.c_int,
            dp,
            dp,
            dp,
            ctypes.c_int,
            dp,
            dp,
            dp,
            ctypes.c_int,
            ctypes.POINTER(_SimOut),
        ]
        lib.simulate_v2_kernel.restype = ctypes.c_int
        _LIB = lib
    except Exception:
        _LIB = None
    return _LIB


def simulate_v2_fast(
    design: RoofDesign,
    weather: WeatherSeries,
    config: SimulationConfig,
    spec: EventSpec | None = None,
    entrainment: bool = True,
    snowfall_weights: np.ndarray | None = None,
) -> FastV2Summary:
    spec = spec or EventSpec()
    lib = _load_lib()
    if lib is None:
        r = simulate_v2(
            design,
            weather,
            config,
            spec=spec,
            entrainment=entrainment,
            snowfall_weights=snowfall_weights,
        )
        return FastV2Summary(
            l_max_kg_per_m=r.l_max_kg_per_m,
            s_event_max_kg_per_m=r.s_event_max_kg_per_m,
            s_window_max_kg_per_m=r.s_window_max_kg_per_m,
            total_shed_kg_per_m=r.total_shed_kg_per_m,
            residual_mass_kg_per_m=r.residual_mass_kg_per_m,
            event_count=r.event_count,
            mass_balance_error_kg_per_m=r.mass_balance_error_kg_per_m,
        )

    slope = np.ascontiguousarray(design.slope_deg, dtype=np.float64)
    mu_s = np.ascontiguousarray(design.mu_static, dtype=np.float64)
    mu_k = np.ascontiguousarray(design.mu_kinetic, dtype=np.float64)
    adh = np.ascontiguousarray(design.adhesion_pa, dtype=np.float64)
    temp = np.ascontiguousarray(weather.temperature_c, dtype=np.float64)
    snow = np.ascontiguousarray(weather.snowfall_kg_m2, dtype=np.float64)
    rain = np.ascontiguousarray(weather.rain_mm, dtype=np.float64)

    dp = ctypes.POINTER(ctypes.c_double)
    if snowfall_weights is not None:
        sw = np.ascontiguousarray(snowfall_weights, dtype=np.float64)
        sw_ptr = sw.ctypes.data_as(dp)
    else:
        sw_ptr = ctypes.cast(0, dp)

    imp_t = np.empty(_MAX_BUF, dtype=np.float64)
    imp_m = np.empty(_MAX_BUF, dtype=np.float64)
    imp_e = np.empty(_MAX_BUF, dtype=np.float64)
    str_t0 = np.empty(_MAX_BUF, dtype=np.float64)
    str_t1 = np.empty(_MAX_BUF, dtype=np.float64)
    str_m = np.empty(_MAX_BUF, dtype=np.float64)
    out = _SimOut()

    rc = lib.simulate_v2_kernel(
        design.cells,
        float(design.length_m),
        float(design.width_m),
        slope.ctypes.data_as(dp),
        mu_s.ctypes.data_as(dp),
        mu_k.ctypes.data_as(dp),
        adh.ctypes.data_as(dp),
        sw_ptr,
        int(len(temp)),
        float(weather.dt_hours),
        temp.ctypes.data_as(dp),
        snow.ctypes.data_as(dp),
        rain.ctypes.data_as(dp),
        float(config.gravity_m_s2),
        1 if config.friction_model == "constant" else 0,
        float(config.friction_age_gain),
        float(config.dynamic_friction_age_scale_days),
        float(config.near_melt_friction_loss),
        float(config.near_melt_center_c),
        float(config.near_melt_width_c),
        float(config.melt_factor_kg_m2_c_h),
        float(config.rain_heat_factor_kg_m2_mm),
        float(config.initial_density_kg_m3),
        float(config.compaction_rate_per_day),
        float(config.maximum_density_kg_m3),
        1 if entrainment else 0,
        imp_t.ctypes.data_as(dp),
        imp_m.ctypes.data_as(dp),
        imp_e.ctypes.data_as(dp),
        _MAX_BUF,
        str_t0.ctypes.data_as(dp),
        str_t1.ctypes.data_as(dp),
        str_m.ctypes.data_as(dp),
        _MAX_BUF,
        ctypes.byref(out),
    )
    if rc != 0:
        r = simulate_v2(
            design,
            weather,
            config,
            spec=spec,
            entrainment=entrainment,
            snowfall_weights=snowfall_weights,
        )
        return FastV2Summary(
            l_max_kg_per_m=r.l_max_kg_per_m,
            s_event_max_kg_per_m=r.s_event_max_kg_per_m,
            s_window_max_kg_per_m=r.s_window_max_kg_per_m,
            total_shed_kg_per_m=r.total_shed_kg_per_m,
            residual_mass_kg_per_m=r.residual_mass_kg_per_m,
            event_count=r.event_count,
            mass_balance_error_kg_per_m=r.mass_balance_error_kg_per_m,
        )

    log = OutflowLog(
        impulse_time_h=imp_t[: out.n_imp].tolist(),
        impulse_mass=imp_m[: out.n_imp].tolist(),
        impulse_energy=imp_e[: out.n_imp].tolist(),
        stream_t0=str_t0[: out.n_str].tolist(),
        stream_t1=str_t1[: out.n_str].tolist(),
        stream_mass=str_m[: out.n_str].tolist(),
    )
    events = segment_events(log, spec)
    s_event_max = max((e["mass_kg_per_m"] for e in events), default=0.0)
    total_shed = float(imp_m[: out.n_imp].sum() + str_m[: out.n_str].sum())
    mb_err = out.total_input - (out.total_melt + total_shed + out.residual)
    return FastV2Summary(
        l_max_kg_per_m=float(out.l_max),
        s_event_max_kg_per_m=float(s_event_max),
        s_window_max_kg_per_m={w: max_window_mass(log, w) for w in spec.windows_h},
        total_shed_kg_per_m=total_shed,
        residual_mass_kg_per_m=float(out.residual),
        event_count=len(events),
        mass_balance_error_kg_per_m=float(mb_err),
    )
