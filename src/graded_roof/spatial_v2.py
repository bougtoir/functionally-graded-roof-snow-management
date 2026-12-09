"""R2 within-roof spatial variability module extending the frozen R1 model.

Implements spatially correlated random fields along physical roof coordinates
x_i in [0, L] using an exponential covariance kernel Corr(Z_i, Z_j) = exp(-|x_i - x_j| / ell):

* Static and kinetic friction share the same positive lognormal multiplier field
  around their nominal class values, preserving mu_k < mu_s everywhere without clipping.
* Shear adhesion uses a positive lognormal multiplier field around its nominal class
  value (zero nominal adhesion remains strictly zero).
* Snowfall deposition uses a positive lognormal field normalized by cell area so
  sum(A_i * w_i) = sum(A_i) to machine precision (total roof snowfall conserved).
* Spatial fields remain fixed within each simulated winter and are paired identically
  across uniform and graded designs (common random fields).
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np

from graded_roof.models import RoofDesign


@dataclass(frozen=True)
class SpatialScenario:
    name: str
    cv_snow: float = 0.0
    cv_mu: float = 0.0
    cv_adhesion: float = 0.0
    corr_length_m: float = 2.0
    rho_mu_c: float = 0.0
    include_global_r1: bool = False


@dataclass(frozen=True)
class GlobalPerturbation:
    friction_factor: float = 1.0
    adhesion_factor: float = 1.0
    density_factor: float = 1.0
    snowfall_factor: float = 1.0
    temperature_offset_c: float = 0.0


@dataclass(frozen=True)
class SpatialRealization:
    scenario_name: str
    realization_id: int
    seed: int
    cells: int
    length_m: float
    corr_length_m: float
    z_snow: np.ndarray
    z_mu: np.ndarray
    z_adhesion: np.ndarray
    mu_factor: np.ndarray
    adhesion_factor: np.ndarray
    snowfall_weights: np.ndarray
    global_perturbation: GlobalPerturbation | None = None


def cell_centers_m(cells: int, length_m: float) -> np.ndarray:
    dx = length_m / cells
    return (np.arange(cells, dtype=float) + 0.5) * dx


def exponential_correlation_matrix(x_m: np.ndarray, corr_length_m: float) -> np.ndarray:
    x = np.asarray(x_m, dtype=float)
    if corr_length_m <= 0.0:
        raise ValueError("corr_length_m must be strictly positive")
    dist = np.abs(x[:, None] - x[None, :])
    return np.exp(-dist / corr_length_m)


def cholesky_factor(x_m: np.ndarray, corr_length_m: float) -> np.ndarray:
    cov = exponential_correlation_matrix(x_m, corr_length_m)
    try:
        return np.linalg.cholesky(cov)
    except np.linalg.LinAlgError:
        return np.linalg.cholesky(cov + 1e-12 * np.eye(len(x_m)))


def _lognormal_multiplier(z: np.ndarray, cv: float) -> np.ndarray:
    if cv <= 0.0:
        return np.ones_like(z, dtype=float)
    sigma = float(np.sqrt(np.log1p(cv * cv)))
    return np.exp(sigma * z - 0.5 * sigma * sigma)


def normalize_snowfall_weights(raw_weights: np.ndarray, cell_areas: np.ndarray) -> np.ndarray:
    raw = np.asarray(raw_weights, dtype=float)
    areas = np.asarray(cell_areas, dtype=float)
    if np.any(raw <= 0.0) or not np.all(np.isfinite(raw)):
        raise ValueError("raw_weights must be finite and strictly positive")
    total_area = float(areas.sum())
    weighted_mean = float(np.dot(areas, raw)) / total_area
    return raw / weighted_mean


def build_realization(
    scenario: SpatialScenario,
    *,
    cells: int,
    length_m: float,
    seed: int,
    realization_id: int,
    chol: np.ndarray | None = None,
    global_perturbation: GlobalPerturbation | None = None,
) -> SpatialRealization:
    rng = np.random.default_rng(seed)
    x_m = cell_centers_m(cells, length_m)
    L = chol if chol is not None else cholesky_factor(x_m, scenario.corr_length_m)

    z_snow = L @ rng.standard_normal(cells)
    z_mu = L @ rng.standard_normal(cells)
    z_c_indep = L @ rng.standard_normal(cells)
    rho = float(scenario.rho_mu_c)
    if not (-1.0 <= rho <= 1.0):
        raise ValueError("rho_mu_c must lie in [-1, 1]")
    z_adhesion = rho * z_mu + np.sqrt(max(0.0, 1.0 - rho * rho)) * z_c_indep

    mu_factor = _lognormal_multiplier(z_mu, scenario.cv_mu)
    adhesion_factor = _lognormal_multiplier(z_adhesion, scenario.cv_adhesion)
    if scenario.cv_snow > 0.0:
        raw_w = _lognormal_multiplier(z_snow, scenario.cv_snow)
        cell_areas = np.full(cells, length_m / cells, dtype=float)
        snowfall_weights = normalize_snowfall_weights(raw_w, cell_areas)
    else:
        snowfall_weights = np.ones(cells, dtype=float)

    return SpatialRealization(
        scenario_name=scenario.name,
        realization_id=realization_id,
        seed=seed,
        cells=cells,
        length_m=length_m,
        corr_length_m=scenario.corr_length_m,
        z_snow=z_snow,
        z_mu=z_mu,
        z_adhesion=z_adhesion,
        mu_factor=mu_factor,
        adhesion_factor=adhesion_factor,
        snowfall_weights=snowfall_weights,
        global_perturbation=global_perturbation,
    )


def build_paired_resolution_realizations(
    scenario: SpatialScenario,
    *,
    cells_coarse: int,
    cells_fine: int,
    length_m: float,
    seed: int,
    realization_id: int = 0,
) -> tuple[SpatialRealization, SpatialRealization]:
    """Draw coarse and fine realizations from the exact same continuous Gaussian process."""
    x_c = cell_centers_m(cells_coarse, length_m)
    x_f = cell_centers_m(cells_fine, length_m)
    x_all = np.concatenate([x_c, x_f])
    L_all = cholesky_factor(x_all, scenario.corr_length_m)
    rng = np.random.default_rng(seed)
    n_all = x_all.size

    z_snow_all = L_all @ rng.standard_normal(n_all)
    z_mu_all = L_all @ rng.standard_normal(n_all)
    z_c_indep_all = L_all @ rng.standard_normal(n_all)
    rho = float(scenario.rho_mu_c)
    z_adh_all = rho * z_mu_all + np.sqrt(max(0.0, 1.0 - rho * rho)) * z_c_indep_all

    def _pack(sl: slice, cells: int) -> SpatialRealization:
        z_s = z_snow_all[sl]
        z_m = z_mu_all[sl]
        z_a = z_adh_all[sl]
        mu_f = _lognormal_multiplier(z_m, scenario.cv_mu)
        adh_f = _lognormal_multiplier(z_a, scenario.cv_adhesion)
        if scenario.cv_snow > 0.0:
            raw_w = _lognormal_multiplier(z_s, scenario.cv_snow)
            w = normalize_snowfall_weights(raw_w, np.full(cells, length_m / cells, dtype=float))
        else:
            w = np.ones(cells, dtype=float)
        return SpatialRealization(
            scenario_name=scenario.name,
            realization_id=realization_id,
            seed=seed,
            cells=cells,
            length_m=length_m,
            corr_length_m=scenario.corr_length_m,
            z_snow=z_s,
            z_mu=z_m,
            z_adhesion=z_a,
            mu_factor=mu_f,
            adhesion_factor=adh_f,
            snowfall_weights=w,
        )

    return _pack(slice(0, cells_coarse), cells_coarse), _pack(
        slice(cells_coarse, n_all), cells_fine
    )


def apply_spatial_realization(
    design: RoofDesign, realization: SpatialRealization
) -> tuple[RoofDesign, np.ndarray]:
    """Apply a spatial realization (and optional global multipliers) to a nominal design."""
    if design.cells != realization.cells:
        raise ValueError(
            f"Design cells ({design.cells}) != realization cells ({realization.cells})"
        )
    g_mu = (
        realization.global_perturbation.friction_factor
        if realization.global_perturbation is not None
        else 1.0
    )
    g_adh = (
        realization.global_perturbation.adhesion_factor
        if realization.global_perturbation is not None
        else 1.0
    )
    mu_s = design.mu_static * realization.mu_factor * g_mu
    mu_k = design.mu_kinetic * realization.mu_factor * g_mu
    adhesion = design.adhesion_pa * realization.adhesion_factor * g_adh
    if np.any(mu_s <= 0.0) or np.any(mu_k <= 0.0):
        raise ValueError("Realized friction must remain strictly positive")
    if np.any(mu_k > mu_s + 1e-12):
        raise ValueError("Realized kinetic friction exceeded static friction")
    if np.any(adhesion < 0.0):
        raise ValueError("Realized adhesion must remain non-negative")
    perturbed = replace(design, mu_static=mu_s, mu_kinetic=mu_k, adhesion_pa=adhesion)
    return perturbed, realization.snowfall_weights
