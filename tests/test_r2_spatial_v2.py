"""Phase 7 independent verification tests for the R2 spatial variability module."""

from __future__ import annotations

import numpy as np
import yaml

from graded_roof.models import RoofDesign
from graded_roof.optimization_v2 import (
    constructability_from_config,
    design_from_segments,
    weather_set_v2,
)
from graded_roof.simulation_v2 import EventSpec, segment_events, simulate_v2
from graded_roof.spatial_v2 import (
    SpatialScenario,
    apply_spatial_realization,
    build_paired_resolution_realizations,
    build_realization,
    cell_centers_m,
    exponential_correlation_matrix,
)
from graded_roof.study import simulation_config


def _cfg():
    return yaml.safe_load(open("config/production.yaml"))


def test_1_zero_variability_reproduces_r1_exactly():
    cfg = _cfg()
    c = constructability_from_config(cfg)
    sim = simulation_config(cfg)
    ws = weather_set_v2(cfg, 1.0)
    spec = EventSpec()
    zero_sc = SpatialScenario(name="zero", cv_snow=0.0, cv_mu=0.0, cv_adhesion=0.0)
    real = build_realization(
        zero_sc, cells=c.cells, length_m=c.length_m, seed=123, realization_id=0
    )
    for segs, label in (([[24, 30, 0]], "uni30"), ([[12, 35, 0], [12, 8, 2]], "graded")):
        d = design_from_segments(segs, c, label)
        dp, w_snow = apply_spatial_realization(d, real)
        for w in ws:
            r_r1 = simulate_v2(d, w, sim, spec)
            r_r2 = simulate_v2(dp, w, sim, spec, snowfall_weights=w_snow)
            assert abs(r_r1.l_max_kg_per_m - r_r2.l_max_kg_per_m) < 1e-12
            assert abs(r_r1.s_event_max_kg_per_m - r_r2.s_event_max_kg_per_m) < 1e-12
            assert abs(r_r1.total_shed_kg_per_m - r_r2.total_shed_kg_per_m) < 1e-12
            assert r_r1.event_count == r_r2.event_count


def test_2_snowfall_redistribution_conserves_total_snowfall():
    sc = SpatialScenario(name="snow", cv_snow=0.35, corr_length_m=2.0)
    for rid in range(50):
        real = build_realization(sc, cells=24, length_m=8.0, seed=1000 + rid, realization_id=rid)
        cell_areas = np.full(24, 8.0 / 24.0)
        assert abs(np.dot(cell_areas, real.snowfall_weights) - cell_areas.sum()) < 1e-12
        assert np.all(real.snowfall_weights > 0.0)


def test_3_and_4_physical_bounds_and_static_kinetic_order_and_zero_adhesion():
    sc = SpatialScenario(name="high", cv_snow=0.35, cv_mu=0.25, cv_adhesion=0.40, corr_length_m=2.0)
    zero_adh_design = RoofDesign(
        slope_deg=np.full(24, 30.0),
        mu_static=np.full(24, 0.28),
        mu_kinetic=np.full(24, 0.21),
        adhesion_pa=np.zeros(24),
        length_m=8.0,
        label="zero_adh",
    )
    pos_adh_design = RoofDesign(
        slope_deg=np.full(24, 30.0),
        mu_static=np.full(24, 0.28),
        mu_kinetic=np.full(24, 0.21),
        adhesion_pa=np.full(24, 80.0),
        length_m=8.0,
        label="pos_adh",
    )
    for rid in range(100):
        real = build_realization(sc, cells=24, length_m=8.0, seed=2000 + rid, realization_id=rid)
        dp0, _ = apply_spatial_realization(zero_adh_design, real)
        dp1, _ = apply_spatial_realization(pos_adh_design, real)
        assert np.all(dp0.adhesion_pa == 0.0)
        assert np.all(dp1.adhesion_pa > 0.0)
        assert np.all(dp1.mu_static > 0.0)
        assert np.all(dp1.mu_kinetic > 0.0)
        assert np.all(dp1.mu_kinetic < dp1.mu_static)
        assert np.allclose(dp1.mu_kinetic / dp1.mu_static, 0.21 / 0.28, atol=1e-12)


def test_5_spatial_covariance_matches_exponential_kernel():
    sc = SpatialScenario(
        name="cov", cv_snow=0.20, cv_mu=0.15, cv_adhesion=0.25, corr_length_m=2.0, rho_mu_c=0.5
    )
    n_draws = 3000
    z_mu = np.zeros((n_draws, 24))
    z_c = np.zeros((n_draws, 24))
    for i in range(n_draws):
        r = build_realization(sc, cells=24, length_m=8.0, seed=50000 + i, realization_id=i)
        z_mu[i] = r.z_mu
        z_c[i] = r.z_adhesion
    emp_corr = np.corrcoef(z_mu, rowvar=False)
    theo_corr = exponential_correlation_matrix(cell_centers_m(24, 8.0), 2.0)
    assert np.max(np.abs(emp_corr - theo_corr)) < 0.06
    cross_diag = np.array([np.corrcoef(z_mu[:, k], z_c[:, k])[0, 1] for k in range(24)])
    assert abs(float(cross_diag.mean()) - 0.5) < 0.04


def test_6_seed_reproducibility():
    sc = SpatialScenario(name="rep", cv_snow=0.20, cv_mu=0.15, cv_adhesion=0.25, corr_length_m=2.0)
    r1 = build_realization(sc, cells=24, length_m=8.0, seed=4242, realization_id=7)
    r2 = build_realization(sc, cells=24, length_m=8.0, seed=4242, realization_id=7)
    assert np.array_equal(r1.mu_factor, r2.mu_factor)
    assert np.array_equal(r1.adhesion_factor, r2.adhesion_factor)
    assert np.array_equal(r1.snowfall_weights, r2.snowfall_weights)


def test_7_paired_fields_between_uniform_and_graded():
    cfg = _cfg()
    c = constructability_from_config(cfg)
    sc = SpatialScenario(name="pair", cv_snow=0.20, cv_mu=0.15, cv_adhesion=0.25, corr_length_m=2.0)
    real = build_realization(sc, cells=24, length_m=8.0, seed=777, realization_id=0)
    du = design_from_segments([[24, 25, 1]], c, "uni")
    dg = design_from_segments([[12, 35, 0], [12, 10, 2]], c, "grd")
    dup, wu = apply_spatial_realization(du, real)
    dgp, wg = apply_spatial_realization(dg, real)
    assert np.allclose(dup.mu_static / du.mu_static, dgp.mu_static / dg.mu_static, atol=1e-12)
    assert np.allclose(
        dup.adhesion_pa / du.adhesion_pa, dgp.adhesion_pa / dg.adhesion_pa, atol=1e-12
    )
    assert np.array_equal(wu, wg)


def test_8_and_10_mass_conservation_and_event_reconstruction():
    cfg = _cfg()
    c = constructability_from_config(cfg)
    sim = simulation_config(cfg)
    ws = weather_set_v2(cfg, 1.0)
    spec = EventSpec()
    sc = SpatialScenario(name="mc", cv_snow=0.35, cv_mu=0.25, cv_adhesion=0.40, corr_length_m=2.0)
    designs = [
        design_from_segments([[24, 35, 0]], c, "shed"),
        design_from_segments([[24, 5, 2]], c, "ret"),
        design_from_segments([[15, 30, 0], [9, 10, 2]], c, "grd"),
    ]
    for rid in range(10):
        real = build_realization(sc, cells=24, length_m=8.0, seed=8000 + rid, realization_id=rid)
        for d in designs:
            dp, w_snow = apply_spatial_realization(d, real)
            for w in ws:
                res = simulate_v2(dp, w, sim, spec, snowfall_weights=w_snow)
                assert abs(res.mass_balance_error_kg_per_m) < 1e-6
                # Event reconstruction matches R1 segment_events directly
                rebuilt = segment_events(res.outflow, spec)
                assert len(rebuilt) == res.event_count
                if rebuilt:
                    assert (
                        abs(max(e["mass_kg_per_m"] for e in rebuilt) - res.s_event_max_kg_per_m)
                        < 1e-12
                    )


def test_9_grid_refinement_spatial_field_comparability():
    sc = SpatialScenario(name="grid", cv_snow=0.20, cv_mu=0.15, cv_adhesion=0.25, corr_length_m=2.0)
    n_draws = 200
    c_arr = np.zeros((n_draws, 24))
    f_avg = np.zeros((n_draws, 24))
    for i in range(n_draws):
        rc, rf = build_paired_resolution_realizations(
            sc, cells_coarse=24, cells_fine=48, length_m=8.0, seed=9090 + i
        )
        c_arr[i] = rc.z_mu
        f_avg[i] = 0.5 * (rf.z_mu[0::2] + rf.z_mu[1::2])
        assert abs(rc.snowfall_weights.mean() - 1.0) < 1e-12
        assert abs(rf.snowfall_weights.mean() - 1.0) < 1e-12
    pt_corrs = [float(np.corrcoef(c_arr[:, k], f_avg[:, k])[0, 1]) for k in range(24)]
    dx_c = 8.0 / 24.0
    theo = 2.0 * np.exp(-(dx_c / 4.0) / 2.0) / np.sqrt(2.0 * (1.0 + np.exp(-(dx_c / 2.0) / 2.0)))
    assert abs(float(np.mean(pt_corrs)) - theo) < 0.015


def test_fast_v2_matches_simulate_v2_exact():
    from graded_roof.fast_v2 import simulate_v2_fast

    cfg = _cfg()
    c = constructability_from_config(cfg)
    sim = simulation_config(cfg)
    weathers = weather_set_v2(cfg, 1.0)
    spec = EventSpec(windows_h=(1.0,))
    u = design_from_segments([(24, 20, 1)], c, "u")
    g = design_from_segments([(12, 10, 2), (12, 30, 0)], c, "g")
    sc = SpatialScenario(name="fast", cv_snow=0.20, cv_mu=0.15, cv_adhesion=0.25, corr_length_m=2.0)
    real = build_realization(sc, cells=c.cells, length_m=c.length_m, seed=4242, realization_id=0)
    for d in (u, g):
        dp, w_snow = apply_spatial_realization(d, real)
        for w in weathers:
            r_ref = simulate_v2(dp, w, sim, spec, snowfall_weights=w_snow)
            r_fast = simulate_v2_fast(dp, w, sim, spec, snowfall_weights=w_snow)
            assert abs(r_ref.l_max_kg_per_m - r_fast.l_max_kg_per_m) < 1e-10
            assert abs(r_ref.s_event_max_kg_per_m - r_fast.s_event_max_kg_per_m) < 1e-10
            assert abs(r_ref.total_shed_kg_per_m - r_fast.total_shed_kg_per_m) < 1e-10
            assert abs(r_ref.residual_mass_kg_per_m - r_fast.residual_mass_kg_per_m) < 1e-10
            assert r_ref.event_count == r_fast.event_count
