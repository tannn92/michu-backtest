"""Unit tests for the Volume Profile feature layer (PM/Quant-owned).

Pure functions → plain synchronous tests, no event loop needed.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from hlbot.strategies.volume_profile import (
    VALUE_AREA_FRACTION,
    volume_profile,
    vwap,
)


def _bars(rows: list[tuple[float, float, float, float]]) -> pd.DataFrame:
    """rows = (low, high, close, volume); open is unused, set to close."""
    return pd.DataFrame(
        {
            "open": [c for _, _, c, _ in rows],
            "high": [h for _, h, _, _ in rows],
            "low": [lo for lo, _, _, _ in rows],
            "close": [c for _, _, c, _ in rows],
            "volume": [v for _, _, _, v in rows],
        }
    )


def test_vpoc_lands_on_the_heaviest_price():
    # Most volume traded tightly around 100 → VPOC must sit near 100.
    rows = [(99.5, 100.5, 100.0, 1000.0)] * 5  # heavy cluster at 100
    rows += [(90.0, 91.0, 90.5, 10.0), (109.0, 110.0, 109.5, 10.0)]  # thin tails
    vp = volume_profile(_bars(rows), window=50, bins=40)
    assert vp.is_valid
    assert vp.vpoc == pytest.approx(100.0, abs=1.0)


def test_value_area_brackets_vpoc_and_holds_target_fraction():
    rng = np.linspace(95, 105, 11)
    rows = [(p - 0.5, p + 0.5, p, vol) for p, vol in zip(rng, [1, 2, 4, 8, 16, 32, 16, 8, 4, 2, 1])]
    vp = volume_profile(_bars(rows), window=50, bins=60)
    assert vp.val < vp.vpoc < vp.vah
    # Volume inside [VAL, VAH] must reach the value-area fraction.
    centers = (vp.bin_edges[:-1] + vp.bin_edges[1:]) / 2
    inside = vp.hist[(centers >= vp.val) & (centers <= vp.vah)].sum()
    assert inside >= VALUE_AREA_FRACTION * vp.total_volume - 1e-6


def test_narrower_value_area_fraction_gives_tighter_band():
    rng = np.linspace(95, 105, 11)
    rows = [(p - 0.5, p + 0.5, p, vol) for p, vol in zip(rng, [1, 2, 4, 8, 16, 32, 16, 8, 4, 2, 1])]
    df = _bars(rows)
    wide = volume_profile(df, window=50, bins=60, va_fraction=0.90)
    tight = volume_profile(df, window=50, bins=60, va_fraction=0.50)
    assert (tight.vah - tight.val) <= (wide.vah - wide.val)


def test_hvn_and_lvn_detect_peaks_and_valleys():
    # Bimodal: heavy at 95 and 105, a valley at 100.
    rows = [(94.5, 95.5, 95.0, 500.0)] * 4
    rows += [(99.5, 100.5, 100.0, 5.0)]  # thin valley
    rows += [(104.5, 105.5, 105.0, 500.0)] * 4
    vp = volume_profile(_bars(rows), window=50, bins=40)
    assert vp.hvn, "expected at least one high-volume node"
    assert vp.lvn, "expected at least one low-volume node (the 100 valley)"
    assert min(vp.lvn) < max(vp.hvn)


def test_window_only_uses_recent_bars():
    old = [(50.0, 51.0, 50.5, 9999.0)] * 10  # huge but OLD
    recent = [(99.5, 100.5, 100.0, 100.0)] * 5
    vp = volume_profile(_bars(old + recent), window=5, bins=40)
    assert vp.vpoc == pytest.approx(100.0, abs=1.0)  # old bars excluded


def test_zero_volume_window_is_invalid_not_a_crash():
    rows = [(99.0, 101.0, 100.0, 0.0)] * 5
    vp = volume_profile(_bars(rows), window=5, bins=20)
    assert not vp.is_valid
    assert np.isnan(vp.vpoc)


def test_empty_dataframe_returns_invalid():
    vp = volume_profile(_bars([]), window=10, bins=20)
    assert not vp.is_valid


def test_doji_bars_do_not_crash_and_concentrate_volume():
    rows = [(100.0, 100.0, 100.0, 100.0)] * 4 + [(95.0, 105.0, 100.0, 10.0)]
    vp = volume_profile(_bars(rows), window=10, bins=40)
    assert vp.is_valid
    assert vp.vpoc == pytest.approx(100.0, abs=1.0)


def test_bad_params_raise():
    df = _bars([(99.0, 101.0, 100.0, 10.0)])
    with pytest.raises(ValueError):
        volume_profile(df, window=0, bins=20)
    with pytest.raises(ValueError):
        volume_profile(df, window=10, bins=0)
    with pytest.raises(ValueError):
        volume_profile(df, window=10, bins=20, va_fraction=1.5)


def test_vwap_is_volume_weighted_average_of_typical_price():
    # Two bars: typical 100 (vol 1) and typical 200 (vol 3) → vwap = 175.
    rows = [(100.0, 100.0, 100.0, 1.0), (200.0, 200.0, 200.0, 3.0)]
    assert vwap(_bars(rows)) == pytest.approx(175.0)


def test_vwap_window_and_zero_volume():
    rows = [(10.0, 10.0, 10.0, 1.0), (100.0, 100.0, 100.0, 1.0)]
    assert vwap(_bars(rows), window=1) == pytest.approx(100.0)
    assert np.isnan(vwap(_bars([(1.0, 1.0, 1.0, 0.0)])))
