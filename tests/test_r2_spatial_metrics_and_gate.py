"""Unit tests for R2 metric classification (boundary/zero-shedding) and frozen Branch B gate."""

from __future__ import annotations

import itertools
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from r2_analyze_spatial import classify_realizations, evaluate_branch_b_gate, wilson_ci


def test_classify_realizations_boundaries_and_zero_shedding() -> None:
    gap_lo = 91.86004078474303
    gap_hi = 6416.968009642465
    s_ceil = 91.86004078474303

    rows = [
        # 0: strictly interior, active shedding, <= s_ceil -> all joint & marginal True
        {"l_max_kg_per_m": 500.0, "s_event_max_kg_per_m": 50.0, "total_shed_kg_per_m": 200.0},
        # 1: exact lower boundary + buffer (91.86 + 1.0) -> strict > fails -> in_l_gap False
        {
            "l_max_kg_per_m": gap_lo + 1.0,
            "s_event_max_kg_per_m": 50.0,
            "total_shed_kg_per_m": 200.0,
        },
        # 2: exact upper boundary - buffer (6416.97 - 1.0) -> strict < fails -> in_l_gap False
        {
            "l_max_kg_per_m": gap_hi - 1.0,
            "s_event_max_kg_per_m": 50.0,
            "total_shed_kg_per_m": 200.0,
        },
        # 3: inside L_max band but zero shedding (full-retention low-snowfall)
        # -> in_l_gap False, rel_* True
        {"l_max_kg_per_m": 5000.0, "s_event_max_kg_per_m": 0.0, "total_shed_kg_per_m": 0.0},
        # 4: inside L_max band, total_shed == 1.0 (at threshold) -> in_l_gap False
        {"l_max_kg_per_m": 5000.0, "s_event_max_kg_per_m": 1.0, "total_shed_kg_per_m": 1.0},
        # 5: inside L_max band, S_event,max == s_ceil -> in_int_strict True
        {"l_max_kg_per_m": 1000.0, "s_event_max_kg_per_m": s_ceil, "total_shed_kg_per_m": 500.0},
        # 6: inside L_max band, S_event,max == 200.0 -> strict False, 200 True, 250 True
        {"l_max_kg_per_m": 1000.0, "s_event_max_kg_per_m": 200.0, "total_shed_kg_per_m": 500.0},
        # 7: inside L_max band, S_event,max == 250.0 -> strict False, 200 False, 250 True
        {"l_max_kg_per_m": 1000.0, "s_event_max_kg_per_m": 250.0, "total_shed_kg_per_m": 500.0},
        # 8: inside L_max band, S_event,max == 250.01 -> all joint False, in_l_gap True
        {"l_max_kg_per_m": 1000.0, "s_event_max_kg_per_m": 250.01, "total_shed_kg_per_m": 500.0},
    ]
    out = classify_realizations(
        pd.DataFrame(rows), gap_lo=gap_lo, gap_hi=gap_hi, s_ceil=s_ceil, l_buffer=1.0
    )
    assert out["in_l_gap"].tolist() == [True, False, False, False, False, True, True, True, True]
    assert out["in_int_strict"].tolist() == [
        True,
        False,
        False,
        False,
        False,
        True,
        False,
        False,
        False,
    ]
    assert out["in_int_200"].tolist() == [
        True,
        False,
        False,
        False,
        False,
        True,
        True,
        False,
        False,
    ]
    assert out["in_int_250"].tolist() == [
        True,
        False,
        False,
        False,
        False,
        True,
        True,
        True,
        False,
    ]
    # Zero-shedding full-retention case has rel_strict/rel_200/rel_250 True while joint is False
    assert bool(out.loc[3, "rel_strict"]) is True
    assert bool(out.loc[3, "in_int_strict"]) is False
    assert bool(out.loc[3, "rel_200"]) is True
    assert bool(out.loc[3, "in_int_200"]) is False

    # With l_buffer=0.0, row 1 (gap_lo + 1.0) and row 2 (gap_hi - 1.0) enter in_l_gap
    out0 = classify_realizations(
        pd.DataFrame(rows), gap_lo=gap_lo, gap_hi=gap_hi, s_ceil=s_ceil, l_buffer=0.0
    )
    assert bool(out0.loc[1, "in_l_gap"]) is True
    assert bool(out0.loc[2, "in_l_gap"]) is True


def test_branch_b_gate_exact_boundaries() -> None:
    # Exact tie on all three thresholds: strict < and strict > must evaluate to False
    res_tie = evaluate_branch_b_gate(
        max_graded_p_int=0.10,
        max_uniform_p_int=0.00,
        median_graded_q95=1367.78,
        min_uniform_shed_q95=1367.78,
        frac_r1_int_exceed_gt_25pct=0.50,
    )
    assert res_tie["gate_c1_p_int_lt_uniform_plus_0p10"] is False
    assert res_tie["gate_c2_med_graded_q95_gt_min_uniform_shed_q95"] is False
    assert res_tie["gate_c3_gt_50pct_designs_exceed_ceil_in_gt_25pct_reals"] is False
    assert res_tie["branch_b_triggered"] is False


@pytest.mark.parametrize("c1,c2,c3", list(itertools.product([False, True], repeat=3)))
def test_branch_b_gate_all_boolean_combinations(c1: bool, c2: bool, c3: bool) -> None:
    res = evaluate_branch_b_gate(
        max_graded_p_int=0.05 if c1 else 0.59,
        max_uniform_p_int=0.00,
        median_graded_q95=1500.0 if c2 else 877.7,
        min_uniform_shed_q95=1367.78,
        frac_r1_int_exceed_gt_25pct=0.51 if c3 else 0.50,
    )
    assert res["gate_c1_p_int_lt_uniform_plus_0p10"] is c1
    assert res["gate_c2_med_graded_q95_gt_min_uniform_shed_q95"] is c2
    assert res["gate_c3_gt_50pct_designs_exceed_ceil_in_gt_25pct_reals"] is c3
    assert res["branch_b_triggered"] is ((c1 or c2) and c3)


def test_wilson_ci_bounds() -> None:
    lo, hi = wilson_ci(59, 100)
    assert 0.49 < lo < 0.50
    assert 0.68 < hi < 0.69
    lo0, hi0 = wilson_ci(0, 100)
    assert lo0 == pytest.approx(0.0, abs=1e-12)
    assert 0.03 < hi0 < 0.04
