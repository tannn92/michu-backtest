"""Pure indicator functions for strategies (PM/Quant-owned).

Deliberately implemented with **plain pandas** (no ``pandas_ta``) so we don't
depend on a library that currently lags pandas 3.x / py3.14 (Core's env note,
SESSION-002). These are pure, deterministic functions over a price ``Series`` —
no wall-clock, no RNG — so they are parity-safe and trivially unit-testable.

All return a ``pandas.Series`` aligned to the input index (leading values are
``NaN`` during warm-up; the strategy returns FLAT until indicators are valid —
decision #011).
"""
from __future__ import annotations

import pandas as pd


def ema(close: pd.Series, length: int) -> pd.Series:
    """Exponential moving average (``adjust=False`` = recursive, matches TA libs)."""
    if length <= 0:
        raise ValueError(f"ema length must be > 0, got {length}")
    return close.ewm(span=length, adjust=False).mean()


def rsi(close: pd.Series, length: int = 14) -> pd.Series:
    """Wilder's RSI in ``[0, 100]``.

    Uses Wilder smoothing (``alpha = 1/length``, ``adjust=False``). When average
    loss is 0 over the window, RSI is 100 (all gains); when average gain is 0,
    RSI is 0.
    """
    if length <= 0:
        raise ValueError(f"rsi length must be > 0, got {length}")
    delta = close.diff()
    gain = delta.clip(lower=0.0)
    loss = (-delta).clip(lower=0.0)
    avg_gain = gain.ewm(alpha=1.0 / length, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1.0 / length, adjust=False).mean()
    rs = avg_gain / avg_loss
    out = 100.0 - (100.0 / (1.0 + rs))
    # only-gains window -> 100; only-losses -> 0; flat (both zero) -> neutral 50
    out = out.where(avg_loss != 0.0, 100.0)
    out = out.where(avg_gain != 0.0, 0.0)
    out = out.mask((avg_gain == 0.0) & (avg_loss == 0.0), 50.0)
    return out


def adx(high: pd.Series, low: pd.Series, close: pd.Series, length: int = 14) -> pd.Series:
    """Wilder's ADX (trend-strength, 0..100). Higher = stronger trend (either side).

    Used as a regime filter: only take trend-following entries when ADX is high
    enough that a trend actually exists (avoids chop). Pure / deterministic.
    """
    if length <= 0:
        raise ValueError(f"adx length must be > 0, got {length}")
    prev_close = close.shift(1)
    tr = pd.concat(
        [(high - low), (high - prev_close).abs(), (low - prev_close).abs()], axis=1
    ).max(axis=1)
    up_move = high.diff()
    down_move = -low.diff()
    plus_dm = ((up_move > down_move) & (up_move > 0)) * up_move.clip(lower=0)
    minus_dm = ((down_move > up_move) & (down_move > 0)) * down_move.clip(lower=0)
    alpha = 1.0 / length
    atr = tr.ewm(alpha=alpha, adjust=False).mean()
    plus_di = 100.0 * plus_dm.ewm(alpha=alpha, adjust=False).mean() / atr
    minus_di = 100.0 * minus_dm.ewm(alpha=alpha, adjust=False).mean() / atr
    dx = 100.0 * (plus_di - minus_di).abs() / (plus_di + minus_di)
    dx = dx.fillna(0.0)
    return dx.ewm(alpha=alpha, adjust=False).mean()


def atr(high: pd.Series, low: pd.Series, close: pd.Series, length: int = 20) -> pd.Series:
    """Average True Range (Wilder smoothing). Volatility measure in price units."""
    if length <= 0:
        raise ValueError("atr length must be > 0")
    prev_close = close.shift(1)
    tr = pd.concat([(high - low), (high - prev_close).abs(), (low - prev_close).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1.0 / length, adjust=False).mean()


def awesome_oscillator(high: pd.Series, low: pd.Series, fast: int = 5, slow: int = 34) -> pd.Series:
    """Bill Williams' Awesome Oscillator: SMA(median, fast) - SMA(median, slow).

    Median price = (high + low) / 2. Default 5/34 SMA. Momentum oscillator around 0.
    """
    if not (0 < fast < slow):
        raise ValueError("require 0 < fast < slow")
    median = (high + low) / 2.0
    return median.rolling(fast).mean() - median.rolling(slow).mean()


def crossed_up(series: pd.Series, level: float) -> pd.Series:
    """True at bars where ``series`` crosses **up** through ``level``."""
    prev = series.shift(1)
    return (prev <= level) & (series > level)


def crossed_down(series: pd.Series, level: float) -> pd.Series:
    """True at bars where ``series`` crosses **down** through ``level``."""
    prev = series.shift(1)
    return (prev >= level) & (series < level)
