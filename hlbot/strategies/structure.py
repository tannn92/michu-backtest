"""Price-structure primitives for Smart-Money-Concept strategies (PM/Quant-owned).

Pure, causal helpers over an OHLCV DataFrame (columns = OHLCV_COLUMNS): swing
points, liquidity sweeps, Fair Value Gaps, order blocks, impulse candles, time-of-day
session ranges, and volume confirmation. All are deterministic and look-ahead-safe
(a swing is only "confirmed" once `right` bars have closed after it).

These are the building blocks for the liquidity-sweep/CHoCH, impulse/order-block, and
Asian-session strategies. SL/TP levels they produce will be carried on the Signal once
the engine seam lands (consensus pending).
"""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from hlbot.strategies.indicators import atr


@dataclass(frozen=True)
class Swing:
    idx: int          # positional index in the frame
    price: float
    kind: str         # "high" | "low"


def find_swings(df: pd.DataFrame, left: int = 3, right: int = 3) -> list[Swing]:
    """Confirmed fractal swing highs/lows. A bar is a swing high if its high is the
    strict max of the [left, right] window; symmetric for lows. Only bars with `right`
    closed bars after them are returned (causal)."""
    highs = df["high"].to_numpy()
    lows = df["low"].to_numpy()
    n = len(df)
    out: list[Swing] = []
    for i in range(left, n - right):
        win_hi = highs[i - left:i + right + 1]
        win_lo = lows[i - left:i + right + 1]
        if highs[i] == win_hi.max() and (win_hi == highs[i]).sum() == 1:
            out.append(Swing(i, float(highs[i]), "high"))
        elif lows[i] == win_lo.min() and (win_lo == lows[i]).sum() == 1:
            out.append(Swing(i, float(lows[i]), "low"))
    return out


def last_swing(df: pd.DataFrame, kind: str, *, left: int = 3, right: int = 3) -> Swing | None:
    """Most recent confirmed swing of `kind` ("high"/"low")."""
    for s in reversed(find_swings(df, left, right)):
        if s.kind == kind:
            return s
    return None


def swept_low(df: pd.DataFrame, level: float) -> bool:
    """Liquidity sweep DOWN on the last bar: wick pierced below `level` but the bar
    closed back above it (stop-hunt then reject)."""
    last = df.iloc[-1]
    return bool(last["low"] < level <= last["close"])


def swept_high(df: pd.DataFrame, level: float) -> bool:
    """Liquidity sweep UP on the last bar: wick above `level`, close back below."""
    last = df.iloc[-1]
    return bool(last["high"] > level >= last["close"])


def bullish_fvg(df: pd.DataFrame) -> tuple[float, float] | None:
    """Bullish Fair Value Gap in the last 3 bars: low[t] > high[t-2] → gap (top, bottom)."""
    if len(df) < 3:
        return None
    a, _b, c = df.iloc[-3], df.iloc[-2], df.iloc[-1]
    if c["low"] > a["high"]:
        return (float(c["low"]), float(a["high"]))
    return None


def bearish_fvg(df: pd.DataFrame) -> tuple[float, float] | None:
    """Bearish FVG: high[t] < low[t-2] → gap (top, bottom)."""
    if len(df) < 3:
        return None
    a, _b, c = df.iloc[-3], df.iloc[-2], df.iloc[-1]
    if c["high"] < a["low"]:
        return (float(a["low"]), float(c["high"]))
    return None


def is_impulse(df: pd.DataFrame, atr_mult: float = 2.5, atr_len: int = 20) -> int:
    """Is the last bar an impulse candle? body > atr_mult * ATR(atr_len).
    Returns +1 (bullish), -1 (bearish), 0 (none)."""
    if len(df) < atr_len + 1:
        return 0
    a = atr(df["high"], df["low"], df["close"], atr_len).iloc[-1]
    last = df.iloc[-1]
    body = abs(last["close"] - last["open"])
    if a == a and a > 0 and body > atr_mult * a:
        return 1 if last["close"] > last["open"] else -1
    return 0


def find_last_impulse(df: pd.DataFrame, lookback: int = 30, atr_mult: float = 2.5,
                      atr_len: int = 20) -> tuple[int, int] | None:
    """Most recent impulse candle within `lookback` bars (excluding none). Returns
    (positional_index, direction +1/-1), or None."""
    n = len(df)
    if n < atr_len + 2:
        return None
    a = atr(df["high"], df["low"], df["close"], atr_len).to_numpy()
    o = df["open"].to_numpy()
    c = df["close"].to_numpy()
    lo_bound = max(atr_len, n - 1 - lookback)
    for i in range(n - 1, lo_bound, -1):
        av = a[i]
        if av == av and av > 0 and abs(c[i] - o[i]) > atr_mult * av:
            return (i, 1 if c[i] > o[i] else -1)
    return None


def order_block(df: pd.DataFrame, impulse_idx: int, direction: int) -> tuple[float, float] | None:
    """The order block = last opposite-colour candle before the impulse. Returns
    (low, high) of that candle, or None. direction +1 (bullish impulse) -> last red."""
    o = df["open"].to_numpy()
    c = df["close"].to_numpy()
    h = df["high"].to_numpy()
    low_ = df["low"].to_numpy()
    for j in range(impulse_idx - 1, max(-1, impulse_idx - 6), -1):
        is_green = c[j] > o[j]
        if (direction == 1 and not is_green) or (direction == -1 and is_green):
            return (float(low_[j]), float(h[j]))
    return None


def volume_spike(df: pd.DataFrame, mult: float = 1.5, ma: int = 20) -> bool:
    """Volume confirmation: last volume > mult * SMA(volume, ma)."""
    if len(df) < ma + 1:
        return False
    avg = df["volume"].rolling(ma).mean().iloc[-1]
    return bool(avg > 0 and df["volume"].iloc[-1] > mult * avg)


def session_range(df: pd.DataFrame, start_hour_utc: float, end_hour_utc: float) -> tuple[float, float] | None:
    """High/low over the most recent COMPLETED [start,end) UTC-hour window in the frame.

    ts is epoch ms UTC. Windows that wrap midnight (e.g. Asian 23:00→06:30 UTC) are handled
    by anchoring each bar to a start-of-window "session index" so the wrapped block stays
    contiguous. Returns (high, low) of the latest such session, or None if none present.
    """
    if df.empty:
        return None
    ts = df["ts"].to_numpy().astype("float64")
    hour = (ts % 86_400_000) / 3_600_000.0
    win = (end_hour_utc - start_hour_utc) % 24 or 24.0
    off = (hour - start_hour_utc) % 24            # hours since window start
    mask = off < win
    if not mask.any():
        return None
    session = ((ts / 3_600_000.0 - start_hour_utc) // 24).astype("int64")  # start-anchored day
    last = session[mask].max()
    block = mask & (session == last)
    highs = df["high"].to_numpy()[block]
    lows = df["low"].to_numpy()[block]
    return (float(highs.max()), float(lows.min()))
