"""Footprint measurements — the RAW term-inputs the Wyckoff footprint scorer reads.

Each function returns a plain float measurement, or ``None`` when it cannot be computed
(missing background, zero range/base, or a NaN effort value). The a-priori mapping of these
raw numbers onto ``[0, weight]`` sub-scores lives in ``hlbot/strategies/wyckoff_score.py``
per the frozen pre-registration (``research/wyckoff-footprint-prereg.md``) — this module
NEVER encodes a weight or a breakpoint, only the measurement.

Contract (all functions):
- PURE, deterministic, no I/O, no state.
- NO look-ahead: reads only indices/trailing-windows ending at the supplied bar; a bar after
  it never changes the result.
- DEGRADE-TO-NEUTRAL: a NaN in an effort input yields ``None`` (the scorer treats ``None`` as
  a neutral term), never a fabricated ``0.0`` (pre-reg §1).
"""
from __future__ import annotations

import numpy as np


def _has_nan(*vals: float) -> bool:
    return any(v is None or np.isnan(v) for v in vals)


def vol_ratio(vols, idx: int, *, vol_ma_len: int) -> float | None:
    """``vols[idx]`` ÷ the mean of the ``vol_ma_len`` bars BEFORE ``idx`` (self-excluded
    background, mirroring the gate's Effort-vs-Result baseline). ``None`` if no background,
    a non-positive mean, or a NaN at ``idx``."""
    x = float(vols[idx])
    if np.isnan(x):
        return None
    bg = np.asarray(vols[max(0, idx - vol_ma_len):idx], dtype=float)
    if bg.size == 0 or np.isnan(bg).any():
        return None
    m = float(bg.mean())
    if not (m > 0):
        return None
    return x / m


def close_position(high: float, low: float, close: float) -> float | None:
    """Where the close sits within the bar range: 0 = at the low, 1 = at the high.
    ``None`` for a zero/degenerate range. 'Upper third' = ``>= 2/3``; 'lower third' = ``<= 1/3``."""
    rng = float(high) - float(low)
    if not (rng > 0):
        return None
    return (float(close) - float(low)) / rng


def oi_delta_pct(oi, start: int, end: int) -> float | None:
    """Fractional change in open interest from bar ``start`` to ``end`` (``+0.03`` = +3%).
    ``None`` on a NaN endpoint or a zero base."""
    a, b = float(oi[start]), float(oi[end])
    if _has_nan(a, b) or a == 0:
        return None
    return (b - a) / abs(a)


def window_sum(series, start: int, end: int) -> float | None:
    """Inclusive sum of ``series[start..end]``. ``None`` if any value in the window is NaN."""
    w = np.asarray(series[start:end + 1], dtype=float)
    if w.size == 0 or np.isnan(w).any():
        return None
    return float(w.sum())


def zscore(series, idx: int, *, window: int) -> float | None:
    """z-score of ``series[idx]`` against the ``window`` bars BEFORE it (self-excluded,
    population std). ``None`` if the background has < 2 valid points, zero variance, or any
    NaN (including at ``idx``)."""
    x = float(series[idx])
    if np.isnan(x):
        return None
    bg = np.asarray(series[max(0, idx - window):idx], dtype=float)
    if bg.size < 2 or np.isnan(bg).any():
        return None
    sd = float(bg.std())
    if sd == 0:
        return None
    return (x - float(bg.mean())) / sd


def decile_rank(series, idx: int, *, window: int) -> float | None:
    """Fraction of the ``window`` bars BEFORE ``idx`` whose value is ``<= series[idx]``
    (0 = current is the lowest/most-extreme-negative, 1 = the highest). ``None`` on NaN or
    an empty background."""
    x = float(series[idx])
    if np.isnan(x):
        return None
    bg = np.asarray(series[max(0, idx - window):idx], dtype=float)
    if bg.size == 0 or np.isnan(bg).any():
        return None
    return float((bg <= x).mean())


def divergence_long(price_lows, signal, i: int, j: int) -> bool:
    """Bullish absorption: price makes a LOWER low (``lows[j] < lows[i]``) while the signal
    (e.g. CVD) makes a HIGHER low (``signal[j] > signal[i]``). NaN-safe → ``False``."""
    lo_i, lo_j = float(price_lows[i]), float(price_lows[j])
    s_i, s_j = float(signal[i]), float(signal[j])
    if _has_nan(lo_i, lo_j, s_i, s_j):
        return False
    return lo_j < lo_i and s_j > s_i


def divergence_short(price_highs, signal, i: int, j: int) -> bool:
    """Bearish absorption: price makes a HIGHER high while the signal makes a LOWER high.
    NaN-safe → ``False``."""
    hi_i, hi_j = float(price_highs[i]), float(price_highs[j])
    s_i, s_j = float(signal[i]), float(signal[j])
    if _has_nan(hi_i, hi_j, s_i, s_j):
        return False
    return hi_j > hi_i and s_j < s_i
