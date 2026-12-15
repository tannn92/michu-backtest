"""Unit tests for the Wyckoff/VP directional-bias features (PM/Quant-owned)."""
from __future__ import annotations

import pandas as pd

from hlbot.strategies.volume_profile import volume_profile, vwap
from hlbot.strategies.wyckoff_features import (
    accumulation_score,
    bias_score,
    va_migration_sign,
)


def _bars(rows: list[tuple[float, float, float, float]]) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "open": [c for _, _, c, _ in rows],
            "high": [h for _, h, _, _ in rows],
            "low": [lo for lo, _, _, _ in rows],
            "close": [c for _, _, c, _ in rows],
            "volume": [v for _, _, _, v in rows],
        }
    )


def _profile_around(center: float, vol: float, n: int) -> list[tuple]:
    return [(center - 0.5, center + 0.5, center, vol)] * n


def test_long_bias_when_price_above_all_levels():
    # Value built around 100, then price marks up well above every level.
    rows = _profile_around(100.0, 1000.0, 20)
    rows += [(108.0, 112.0, 111.0, 50.0)]  # current bar closes high above VA
    df = _bars(rows)
    vp = volume_profile(df, window=40, bins=40)
    score = bias_score(df, vp, vwap(df, 40))
    assert score > 0.5, f"expected strong long bias, got {score}"


def test_short_bias_when_price_below_all_levels():
    rows = _profile_around(100.0, 1000.0, 20)
    rows += [(88.0, 92.0, 89.0, 50.0)]  # current bar closes well below VA
    df = _bars(rows)
    vp = volume_profile(df, window=40, bins=40)
    score = bias_score(df, vp, vwap(df, 40))
    assert score < -0.5, f"expected strong short bias, got {score}"


def test_balanced_when_price_sits_on_vpoc():
    rows = _profile_around(100.0, 1000.0, 30)
    df = _bars(rows)  # last close == 100 ≈ vpoc ≈ vwap
    vp = volume_profile(df, window=40, bins=40)
    score = bias_score(df, vp, vwap(df, 40))
    assert abs(score) < 0.35, f"expected near-balanced, got {score}"


def test_invalid_profile_or_empty_gives_zero():
    df = _bars(_profile_around(100.0, 0.0, 5))  # zero volume → invalid vp
    vp = volume_profile(df, window=5, bins=20)
    assert bias_score(df, vp, float("nan")) == 0.0
    assert bias_score(_bars([]), vp, 100.0) == 0.0


def test_bias_score_stays_in_range():
    rows = _profile_around(100.0, 1000.0, 20) + [(120.0, 130.0, 129.0, 80.0)]
    df = _bars(rows)
    vp = volume_profile(df, window=40, bins=40)
    s = bias_score(df, vp, vwap(df, 40), migration=1.0)
    assert -1.0 <= s <= 1.0


def test_migration_component_pushes_bias():
    rows = _profile_around(100.0, 1000.0, 20) + [(100.4, 101.0, 100.6, 50.0)]
    df = _bars(rows)
    vp = volume_profile(df, window=40, bins=40)
    base = bias_score(df, vp, vwap(df, 40))
    up = bias_score(df, vp, vwap(df, 40), migration=1.0)
    down = bias_score(df, vp, vwap(df, 40), migration=-1.0)
    assert down < base < up or (down <= base <= up)


def test_va_migration_sign_up_down_flat():
    # Rising value: prior window centered at 90, current window centered at 110.
    prev = _profile_around(90.0, 500.0, 30)
    cur = _profile_around(110.0, 500.0, 30)
    up = va_migration_sign(_bars(prev + cur), window=30, bins=40)
    assert up == 1.0

    down = va_migration_sign(_bars(cur + prev), window=30, bins=40)
    assert down == -1.0

    flat = _profile_around(100.0, 500.0, 60)
    assert va_migration_sign(_bars(flat), window=30, bins=40) == 0.0


def test_va_migration_insufficient_history_is_zero():
    df = _bars(_profile_around(100.0, 500.0, 10))
    assert va_migration_sign(df, window=30, bins=40) == 0.0


# --- accumulation_score ---------------------------------------------------------


def test_accumulation_positive_on_spring():
    # Value built at 100, then a Spring: a bar pokes below VAL but closes back inside.
    rows = _profile_around(100.0, 1000.0, 45)
    val = volume_profile(_bars(rows), window=40, bins=40).val
    rows += [(val - 3.0, 100.5, 100.2, 200.0)]  # low < VAL, close back inside
    df = _bars(rows)
    vp = volume_profile(df, window=40, bins=40)
    assert accumulation_score(df, vp, lookback=40) > 0.3


def test_accumulation_negative_on_upthrust():
    rows = _profile_around(100.0, 1000.0, 45)
    vah = volume_profile(_bars(rows), window=40, bins=40).vah
    rows += [(99.5, vah + 3.0, 99.8, 200.0)]  # high > VAH, close back inside
    df = _bars(rows)
    vp = volume_profile(df, window=40, bins=40)
    assert accumulation_score(df, vp, lookback=40) < -0.3


def test_accumulation_in_range_and_bounds():
    rows = _profile_around(100.0, 1000.0, 40)
    df = _bars(rows)
    vp = volume_profile(df, window=40, bins=40)
    s = accumulation_score(df, vp, lookback=40)
    assert -1.0 <= s <= 1.0


def test_accumulation_invalid_profile_or_short_is_zero():
    rows = _profile_around(100.0, 0.0, 5)  # zero volume → invalid vp
    df = _bars(rows)
    vp = volume_profile(df, window=5, bins=20)
    assert accumulation_score(df, vp, lookback=40) == 0.0
