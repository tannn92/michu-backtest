"""Unit tests for hlbot/features/footprints.py — pure per-bar footprint measurements.

Each function returns a RAW measurement (the a-priori [0,w] sub-score mapping lives in
wyckoff_score, per the pre-registration). Contract: pure, closed-bars-only (no read past
the given index / trailing window), and DEGRADE-TO-NEUTRAL (return None) when an effort
value is NaN — never fabricate a zero. Tests pin exact values + each neutralizing case.
"""
from __future__ import annotations

import math

import numpy as np

from hlbot.features.footprints import (
    close_position,
    decile_rank,
    divergence_long,
    divergence_short,
    oi_delta_pct,
    vol_ratio,
    window_sum,
    zscore,
)


def test_vol_ratio_self_excluded_background():
    vols = np.array([1000.0] * 20 + [2000.0])
    assert vol_ratio(vols, 20, vol_ma_len=20) == 2.0


def test_vol_ratio_none_when_no_background():
    vols = np.array([2000.0])
    assert vol_ratio(vols, 0, vol_ma_len=20) is None


def test_vol_ratio_none_on_nan():
    vols = np.array([1000.0] * 20 + [np.nan])
    assert vol_ratio(vols, 20, vol_ma_len=20) is None


def test_close_position_upper_third():
    # (close-low)/(high-low)
    assert close_position(105.6, 101.9, 105.2) == (105.2 - 101.9) / (105.6 - 101.9)


def test_close_position_none_when_zero_range():
    assert close_position(100.0, 100.0, 100.0) is None


def test_oi_delta_pct_drop():
    oi = np.array([100.0, 101.0, 97.0])
    assert oi_delta_pct(oi, 0, 2) == (97.0 - 100.0) / 100.0


def test_oi_delta_pct_none_on_nan():
    oi = np.array([100.0, 97.0, np.nan])   # endpoint NaN (pre-2020 OI absent) -> neutral
    assert oi_delta_pct(oi, 0, 2) is None


def test_oi_delta_pct_none_on_zero_base():
    oi = np.array([0.0, 5.0])
    assert oi_delta_pct(oi, 0, 1) is None


def test_window_sum_inclusive():
    cvd = np.array([1.0, 2.0, 3.0, 4.0])
    assert window_sum(cvd, 1, 3) == 9.0        # 2+3+4


def test_window_sum_none_on_nan():
    cvd = np.array([1.0, np.nan, 3.0])
    assert window_sum(cvd, 0, 2) is None


def test_zscore_trailing_excludes_self():
    # trailing window [idx-window : idx] = five 10s, then idx value 20 -> (20-10)/0 std -> None
    s = np.array([10.0] * 5 + [20.0])
    assert zscore(s, 5, window=5) is None       # zero-variance background


def test_zscore_value():
    s = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 100.0])
    z = zscore(s, 5, window=5)
    bg = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
    assert z == (100.0 - bg.mean()) / bg.std()


def test_zscore_none_on_nan():
    s = np.array([1.0, 2.0, 3.0, np.nan])
    assert zscore(s, 3, window=3) is None


def test_decile_rank_fraction_le():
    # funding trailing window, fraction of window ≤ current
    f = np.array([-0.1, -0.05, 0.0, 0.05, -0.2])
    # trailing [0:4] = [-0.1,-0.05,0,0.05]; current f[4]=-0.2 -> 0 values ≤ -0.2 -> 0.0 (extreme low)
    assert decile_rank(f, 4, window=4) == 0.0


def test_decile_rank_none_on_nan():
    f = np.array([-0.1, -0.05, np.nan])
    assert decile_rank(f, 2, window=2) is None


def test_divergence_long_true():
    # price makes a lower low, CVD makes a higher low = absorption
    lows = np.array([100.0, 98.0])
    cvd = np.array([-50.0, -20.0])
    assert divergence_long(lows, cvd, 0, 1) is True


def test_divergence_long_false_when_cvd_also_lower():
    lows = np.array([100.0, 98.0])
    cvd = np.array([-20.0, -50.0])
    assert divergence_long(lows, cvd, 0, 1) is False


def test_divergence_short_true():
    highs = np.array([100.0, 102.0])
    cvd = np.array([50.0, 20.0])
    assert divergence_short(highs, cvd, 0, 1) is True


def test_divergence_none_safe_on_nan():
    lows = np.array([100.0, 98.0])
    cvd = np.array([np.nan, -20.0])
    assert divergence_long(lows, cvd, 0, 1) is False   # NaN comparison -> not a valid divergence


def test_no_lookahead_zscore_ignores_future():
    s = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 100.0, 999.0])
    # zscore at idx 5 must be identical whether or not a future bar (idx 6) exists
    z_full = zscore(s, 5, window=5)
    z_trunc = zscore(s[:6], 5, window=5)
    assert z_full == z_trunc and not math.isnan(z_full)
