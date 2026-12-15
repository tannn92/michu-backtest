"""Candlestick reversal pattern detectors (PM/Quant-owned).

Pure, causal pattern checks on the tail of an OHLCV DataFrame (per user spec): Engulfing,
Pinbar/Hammer, Morning/Evening Star. These are only meaningful WITH context filters
(higher-TF trend, key level, volume) — see CandlestickReversalStrategy. Detectors here
just identify the geometry.
"""
from __future__ import annotations

import pandas as pd


def bullish_engulfing(df: pd.DataFrame, body_frac: float = 0.7) -> bool:
    """Red candle then a green candle whose body engulfs it; body >= body_frac of range."""
    if len(df) < 2:
        return False
    c1, c2 = df.iloc[-2], df.iloc[-1]
    rng2 = c2["high"] - c2["low"]
    body2 = abs(c2["close"] - c2["open"])
    return bool(
        c1["close"] < c1["open"]                 # prior red
        and c2["close"] > c2["open"]             # green
        and c2["open"] <= c1["close"]            # opens at/below prior close
        and c2["close"] > c1["open"]             # closes above prior open (engulf)
        and rng2 > 0 and body2 >= body_frac * rng2
    )


def bearish_engulfing(df: pd.DataFrame, body_frac: float = 0.7) -> bool:
    if len(df) < 2:
        return False
    c1, c2 = df.iloc[-2], df.iloc[-1]
    rng2 = c2["high"] - c2["low"]
    body2 = abs(c2["close"] - c2["open"])
    return bool(
        c1["close"] > c1["open"]
        and c2["close"] < c2["open"]
        and c2["open"] >= c1["close"]
        and c2["close"] < c1["open"]
        and rng2 > 0 and body2 >= body_frac * rng2
    )


def bullish_pinbar(df: pd.DataFrame, tail_frac: float = 0.66, body_frac: float = 0.25,
                   upper_frac: float = 0.10) -> bool:
    """Hammer: long lower wick (>= tail_frac), small body near the top, tiny upper wick."""
    c = df.iloc[-1]
    rng = c["high"] - c["low"]
    if rng <= 0:
        return False
    body = abs(c["close"] - c["open"])
    lower = min(c["open"], c["close"]) - c["low"]
    upper = c["high"] - max(c["open"], c["close"])
    return bool(lower >= tail_frac * rng and body <= body_frac * rng and upper <= upper_frac * rng)


def bearish_pinbar(df: pd.DataFrame, tail_frac: float = 0.66, body_frac: float = 0.25,
                   lower_frac: float = 0.10) -> bool:
    """Shooting star: long upper wick, small body near the bottom, tiny lower wick."""
    c = df.iloc[-1]
    rng = c["high"] - c["low"]
    if rng <= 0:
        return False
    body = abs(c["close"] - c["open"])
    upper = c["high"] - max(c["open"], c["close"])
    lower = min(c["open"], c["close"]) - c["low"]
    return bool(upper >= tail_frac * rng and body <= body_frac * rng and lower <= lower_frac * rng)


def morning_star(df: pd.DataFrame, small_frac: float = 0.2) -> bool:
    """Morning star: big red, small-body middle, green 3rd closing > midpoint of candle 1."""
    if len(df) < 3:
        return False
    c1, c2, c3 = df.iloc[-3], df.iloc[-2], df.iloc[-1]
    if c1["close"] >= c1["open"]:
        return False
    body1 = c1["open"] - c1["close"]
    body2 = abs(c2["close"] - c2["open"])
    mid1 = c1["close"] + body1 / 2.0
    return bool(body1 > 0 and body2 < small_frac * body1
                and c3["close"] > c3["open"] and c3["close"] > mid1)


def evening_star(df: pd.DataFrame, small_frac: float = 0.2) -> bool:
    if len(df) < 3:
        return False
    c1, c2, c3 = df.iloc[-3], df.iloc[-2], df.iloc[-1]
    if c1["close"] <= c1["open"]:
        return False
    body1 = c1["close"] - c1["open"]
    body2 = abs(c2["close"] - c2["open"])
    mid1 = c1["close"] - body1 / 2.0
    return bool(body1 > 0 and body2 < small_frac * body1
                and c3["close"] < c3["open"] and c3["close"] < mid1)


def htf_trend(df: pd.DataFrame, tf_hours: float, ema_len: int) -> int:
    """Higher-timeframe trend filter: resample base candles to `tf_hours` buckets, EMA(close).
    Returns +1 if last HTF close > EMA (uptrend), -1 if below, 0 if insufficient data."""
    bucket = (df["ts"] // int(tf_hours * 3_600_000))
    hc = df.groupby(bucket)["close"].last()
    if len(hc) < ema_len:
        return 0
    ema = hc.ewm(span=ema_len, adjust=False).mean().iloc[-1]
    last = hc.iloc[-1]
    return 1 if last > ema else (-1 if last < ema else 0)
