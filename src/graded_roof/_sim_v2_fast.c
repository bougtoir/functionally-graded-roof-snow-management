#include <math.h>
#include <stddef.h>
#include <stdlib.h>

#define TIME_TOL_H 1e-9
#define MASS_TOL 1e-12
#define MAX_CELLS 256
#define MAX_IMPULSES 65536
#define MAX_STREAMS 65536

static inline double eff_friction(
    double base,
    double age_days,
    double temp_c,
    int is_constant,
    double age_gain,
    double age_scale,
    double nm_loss,
    double nm_center,
    double nm_width
) {
    if (is_constant) return base;
    double age_term = 1.0 + age_gain * (1.0 - exp(-age_days / age_scale));
    double z = (temp_c - nm_center) / nm_width;
    double nm_term = 1.0 - nm_loss * exp(-(z * z));
    double val = base * age_term * nm_term;
    return val < 0.01 ? 0.01 : val;
}

typedef struct {
    double l_max;
    double total_input;
    double total_melt;
    double residual;
    int n_imp;
    int n_str;
    int overflow;
} SimOut;

int simulate_v2_kernel(
    int cells,
    double length_m,
    double width_m,
    const double *slope_deg,
    const double *mu_static_base,
    const double *mu_kinetic_base,
    const double *adhesion_pa,
    const double *snowfall_weights, /* NULL if uniform */
    int steps,
    double dt,
    const double *temp_c,
    const double *snowfall_kg_m2,
    const double *rain_mm,
    double gravity,
    int friction_constant,
    double friction_age_gain,
    double dynamic_friction_age_scale_days,
    double near_melt_friction_loss,
    double near_melt_center_c,
    double near_melt_width_c,
    double melt_factor,
    double rain_heat_factor,
    double initial_density,
    double compaction_rate_per_day,
    double maximum_density,
    int entrainment,
    double *imp_t,
    double *imp_m,
    double *imp_e,
    int max_imp,
    double *str_t0,
    double *str_t1,
    double *str_m,
    int max_str,
    SimOut *out
) {
    if (cells <= 0 || cells > MAX_CELLS) return -1;

    double dx = length_m / (double)cells;
    double area = dx * width_m;
    double sin_t[MAX_CELLS], cos_t[MAX_CELLS];
    double mass[MAX_CELLS], volume[MAX_CELLS], age[MAX_CELLS];
    double mu_s[MAX_CELLS], mu_k[MAX_CELLS], threshold[MAX_CELLS], accel[MAX_CELLS];
    int stream[MAX_CELLS], dest[MAX_CELLS];
    double snow_rate[MAX_CELLS], inflow[MAX_CELLS + 1], gain[MAX_CELLS];
    double net[MAX_CELLS], t_cross[MAX_CELLS], t_zero[MAX_CELLS];
    int hit[MAX_CELLS];

    const double deg2rad = 3.14159265358979323846 / 180.0;
    double w_sum = (double)cells;
    if (snowfall_weights != NULL) {
        w_sum = 0.0;
        for (int i = 0; i < cells; ++i) w_sum += snowfall_weights[i];
    }
    for (int i = 0; i < cells; ++i) {
        double th = slope_deg[i] * deg2rad;
        sin_t[i] = sin(th);
        cos_t[i] = cos(th);
        mass[i] = 0.0;
        volume[i] = 0.0;
        age[i] = 0.0;
    }

    int n_imp = 0, n_str = 0, overflow = 0;
    double total_melt = 0.0, total_input = 0.0, l_max = 0.0;

    for (int step = 0; step < steps; ++step) {
        double t_start = step * dt;
        double temp = temp_c[step];

        for (int i = 0; i < cells; ++i) {
            double age_days = (mass[i] > 0.0) ? (age[i] / mass[i]) : 0.0;
            mu_s[i] = eff_friction(
                mu_static_base[i], age_days, temp, friction_constant,
                friction_age_gain, dynamic_friction_age_scale_days,
                near_melt_friction_loss, near_melt_center_c, near_melt_width_c
            );
            mu_k[i] = eff_friction(
                mu_kinetic_base[i], age_days, temp, friction_constant,
                friction_age_gain, dynamic_friction_age_scale_days,
                near_melt_friction_loss, near_melt_center_c, near_melt_width_c
            );
            double drive = sin_t[i] - mu_s[i] * cos_t[i];
            threshold[i] = (drive > 0.0) ? (adhesion_pa[i] * area / (gravity * drive)) : INFINITY;
            accel[i] = gravity * (sin_t[i] - mu_k[i] * cos_t[i]);
            stream[i] = (threshold[i] <= 0.0) ? 1 : 0;
        }

        /* _stream_destinations */
        for (int i = 0; i < cells; ++i) {
            if (!stream[i]) {
                dest[i] = i;
                continue;
            }
            dest[i] = cells;
            double v2 = accel[i] * dx;
            for (int j = i + 1; j < cells; ++j) {
                v2 += 2.0 * accel[j] * dx;
                if (v2 <= 0.0) {
                    dest[i] = j;
                    break;
                }
            }
        }

        /* Step-start releases */
        for (int i = 0; i < cells; ++i) {
            if (mass[i] > 0.0 && mass[i] >= threshold[i] - MASS_TOL) {
                double moving = mass[i];
                double mov_age = age[i];
                double mov_vol = volume[i];
                mass[i] = age[i] = volume[i] = 0.0;
                double v2 = 2.0 * gravity * (sin_t[i] - mu_k[i] * cos_t[i]) * dx / 2.0;
                int deposited = 0;
                for (int j = i + 1; j < cells; ++j) {
                    if (entrainment && mass[j] > 0.0) {
                        double r = moving / (moving + mass[j]);
                        v2 *= r * r;
                        moving += mass[j];
                        mov_age += age[j];
                        mov_vol += volume[j];
                        mass[j] = age[j] = volume[j] = 0.0;
                    }
                    v2 += 2.0 * gravity * (sin_t[j] - mu_k[j] * cos_t[j]) * dx;
                    if (v2 <= 0.0) {
                        mass[j] += moving;
                        age[j] += mov_age;
                        volume[j] += mov_vol;
                        deposited = 1;
                        break;
                    }
                }
                if (!deposited) {
                    if (n_imp < max_imp) {
                        imp_t[n_imp] = t_start;
                        imp_m[n_imp] = moving / width_m;
                        imp_e[n_imp] = 0.5 * moving * v2 / width_m;
                        n_imp++;
                    } else {
                        overflow = 1;
                    }
                }
            }
        }

        double sf_step = snowfall_kg_m2[step];
        double snow_rate_scalar = sf_step * area / dt;
        total_input += sf_step * area * w_sum;
        for (int i = 0; i <= cells; ++i) inflow[i] = 0.0;
        for (int i = 0; i < cells; ++i) {
            snow_rate[i] = (snowfall_weights == NULL)
                ? snow_rate_scalar
                : snow_rate_scalar * snowfall_weights[i];
            if (stream[i]) {
                inflow[dest[i]] += snow_rate[i];
            }
        }
        double eave_stream_rate = inflow[cells];
        for (int i = 0; i < cells; ++i) {
            gain[i] = (stream[i] ? 0.0 : snow_rate[i]) + inflow[i];
        }
        double melt_rate = (
            melt_factor * (temp > 0.0 ? temp : 0.0)
            + rain_heat_factor * rain_mm[step] / dt
        ) * area;

        double tau = 0.0;
        while (tau < dt - TIME_TOL_H) {
            double horizon = dt - tau;
            double nxt = horizon;
            for (int i = 0; i < cells; ++i) {
                int melting = (mass[i] > MASS_TOL) || (gain[i] >= melt_rate);
                double eff_melt = melting ? melt_rate : (melt_rate < gain[i] ? melt_rate : gain[i]);
                net[i] = stream[i] ? 0.0 : (gain[i] - eff_melt);
                if (net[i] > 0.0 && isfinite(threshold[i]) && threshold[i] > 0.0) {
                    t_cross[i] = (threshold[i] - mass[i]) / net[i];
                } else {
                    t_cross[i] = INFINITY;
                }
                if (net[i] < 0.0 && mass[i] > MASS_TOL) {
                    t_zero[i] = mass[i] / (-net[i]);
                } else {
                    t_zero[i] = INFINITY;
                }
                if (t_cross[i] < nxt) nxt = t_cross[i];
                if (t_zero[i] < nxt) nxt = t_zero[i];
            }
            if (nxt < 0.0) nxt = 0.0;

            double mass_sum = 0.0;
            for (int i = 0; i < cells; ++i) {
                double m1 = mass[i] + gain[i] * nxt;
                double m2 = (gain[i] - net[i]) * nxt;
                double melted = m1 < m2 ? m1 : m2;
                if (stream[i] || melted < 0.0) melted = 0.0;
                double frac = 0.0;
                if (mass[i] > 0.0) {
                    frac = 1.0 - melted / mass[i];
                    if (frac < 0.0) frac = 0.0;
                    if (frac > 1.0) frac = 1.0;
                }
                age[i] *= frac;
                volume[i] *= frac;
                double added = stream[i] ? 0.0 : gain[i] * nxt;
                volume[i] += added / initial_density;
                double nm = mass[i] + net[i] * nxt;
                mass[i] = (stream[i] || nm < 0.0) ? 0.0 : nm;
                total_melt += melted;
                mass_sum += mass[i];
            }

            /* add_stream */
            double sm = eave_stream_rate * nxt / width_m;
            double s_t0 = t_start + tau;
            double s_t1 = t_start + tau + nxt;
            if (sm > MASS_TOL && s_t1 > s_t0) {
                int merged = 0;
                if (n_str > 0 && fabs(str_t1[n_str - 1] - s_t0) < TIME_TOL_H) {
                    double last_rate = str_m[n_str - 1] / (str_t1[n_str - 1] - str_t0[n_str - 1]);
                    double cur_rate = sm / (s_t1 - s_t0);
                    double scale = last_rate > 1.0 ? last_rate : 1.0;
                    if (fabs(last_rate - cur_rate) <= 1e-9 * scale) {
                        str_t1[n_str - 1] = s_t1;
                        str_m[n_str - 1] += sm;
                        merged = 1;
                    }
                }
                if (!merged) {
                    if (n_str < max_str) {
                        str_t0[n_str] = s_t0;
                        str_t1[n_str] = s_t1;
                        str_m[n_str] = sm;
                        n_str++;
                    } else {
                        overflow = 1;
                    }
                }
            }

            tau += nxt;
            double lm = mass_sum / width_m;
            if (lm > l_max) l_max = lm;

            int n_hit = 0;
            if (nxt < horizon) {
                for (int i = 0; i < cells; ++i) {
                    if (t_cross[i] <= nxt + TIME_TOL_H) {
                        hit[n_hit++] = i;
                    }
                }
            }
            for (int h = 0; h < n_hit; ++h) {
                int i = hit[h];
                double th_scale = threshold[i] > 1.0 ? threshold[i] : 1.0;
                if (mass[i] >= threshold[i] - 1e-9 * th_scale) {
                    double moving = mass[i];
                    double mov_age = age[i];
                    double mov_vol = volume[i];
                    mass[i] = age[i] = volume[i] = 0.0;
                    double v2 = 2.0 * gravity * (sin_t[i] - mu_k[i] * cos_t[i]) * dx / 2.0;
                    int deposited = 0;
                    for (int j = i + 1; j < cells; ++j) {
                        if (entrainment && mass[j] > 0.0) {
                            double r = moving / (moving + mass[j]);
                            v2 *= r * r;
                            moving += mass[j];
                            mov_age += age[j];
                            mov_vol += volume[j];
                            mass[j] = age[j] = volume[j] = 0.0;
                        }
                        v2 += 2.0 * gravity * (sin_t[j] - mu_k[j] * cos_t[j]) * dx;
                        if (v2 <= 0.0) {
                            mass[j] += moving;
                            age[j] += mov_age;
                            volume[j] += mov_vol;
                            deposited = 1;
                            break;
                        }
                    }
                    if (!deposited) {
                        if (n_imp < max_imp) {
                            imp_t[n_imp] = t_start + tau;
                            imp_m[n_imp] = moving / width_m;
                            imp_e[n_imp] = 0.5 * moving * v2 / width_m;
                            n_imp++;
                        } else {
                            overflow = 1;
                        }
                    }
                }
            }
            if (nxt == 0.0 && n_hit == 0) break;
        }

        for (int i = 0; i < cells; ++i) {
            age[i] += mass[i] * dt / 24.0;
            double dens = (volume[i] > 0.0) ? (mass[i] / volume[i]) : initial_density;
            dens += compaction_rate_per_day * dt / 24.0 * (maximum_density - dens);
            if (dens > maximum_density) dens = maximum_density;
            volume[i] = (mass[i] > 0.0) ? (mass[i] / dens) : 0.0;
        }
    }

    double res = 0.0;
    for (int i = 0; i < cells; ++i) res += mass[i];
    out->l_max = l_max;
    out->total_input = total_input / width_m;
    out->total_melt = total_melt / width_m;
    out->residual = res / width_m;
    out->n_imp = n_imp;
    out->n_str = n_str;
    out->overflow = overflow;
    return overflow ? -2 : 0;
}
