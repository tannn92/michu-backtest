"""Coverage for SMC price-structure primitives (hlbot/strategies/structure.py).

Pure, causal helpers (swings, sweeps, FVG, impulse, order block, volume, session
range incl. midnight-wrap). Kept as building blocks though the SMC strategies
showed no edge — so they must stay green.
"""
from __future__ import annotations

import pandas as pd

from hlbot.strategies.structure import (
    bearish_fvg,
    bullish_fvg,
    find_last_impulse,
    find_swings,
    is_impulse,
    last_swing,
    order_block,
    session_range,
    swept_high,
    swept_low,
    volume_spike,
)


def _ohlc(rows):
    df = pd.DataFrame(rows)
    if "ts" not in df:
        df["ts"] = [i * 60_000 for i in range(len(df))]
    if "volume" not in df:
        df["volume"] = 1.0
    return df


# ----------------------------------------------------------------- swings
def test_find_swings_identifies_strict_fractal():
    hi = [1, 2, 3, 5, 3, 2, 1]
    df = _ohlc([{"high": h, "low": h - 1, "open": h, "close": h} for h in hi])
    swings = find_swings(df, left=2, right=2)
    assert (swings[0].idx, swings[0].price, swings[0].kind) == (3, 5.0, "high")


def test_last_swing_returns_most_recent_of_kind():
    lows = [7, 6, 5, 3, 5, 6, 7]  # swing low at idx3 (3), enough left/right bars
    df = _ohlc([{"high": x + 1, "low": x, "open": x, "close": x} for x in lows])
    sw = last_swing(df, "low", left=2, right=2)
    assert sw is not None and sw.kind == "low" and sw.price == 3.0


# ----------------------------------------------------------------- sweeps
def test_swept_low_and_high():
    sl = _ohlc([{"high": 12, "low": 9, "open": 11, "close": 11}])
    assert swept_low(sl, 10.0) is True       # wick below 10, close above
    assert swept_low(sl, 8.0) is False       # never pierced 8
    sh = _ohlc([{"high": 14, "low": 10, "open": 11, "close": 11}])
    assert swept_high(sh, 13.0) is True      # wick above 13, close below
    assert swept_high(sh, 15.0) is False


# ----------------------------------------------------------------- FVG
def test_bullish_and_bearish_fvg():
    bull = _ohlc([{"high": 10, "low": 8, "open": 9, "close": 9},
                  {"high": 11, "low": 9, "open": 10, "close": 10},
                  {"high": 13, "low": 10.5, "open": 11, "close": 12}])  # low3 10.5 > high1 10
    assert bullish_fvg(bull) == (10.5, 10.0)
    bear = _ohlc([{"high": 12, "low": 10, "open": 11, "close": 11},
                  {"high": 11, "low": 9, "open": 10, "close": 10},
                  {"high": 9.5, "low": 8, "open": 9, "close": 8.5}])    # high3 9.5 < low1 10
    assert bearish_fvg(bear) == (10.0, 9.5)
    flat = _ohlc([{"high": 10, "low": 9, "open": 9.5, "close": 9.5}] * 3)
    assert bullish_fvg(flat) is None and bearish_fvg(flat) is None


# ----------------------------------------------------------------- impulse
def _impulse_frame(last_body_up=True):
    rows = [{"high": 100.5, "low": 99.5, "open": 100, "close": 100} for _ in range(25)]
    if last_body_up:
        rows[-1] = {"high": 120, "low": 100, "open": 100, "close": 120}     # huge bull body
    else:
        rows[-1] = {"high": 100, "low": 80, "open": 100, "close": 80}       # huge bear body
    return _ohlc(rows)


def test_is_impulse_bull_bear_and_none():
    assert is_impulse(_impulse_frame(True), atr_mult=2.5, atr_len=20) == 1
    assert is_impulse(_impulse_frame(False), atr_mult=2.5, atr_len=20) == -1
    calm = _ohlc([{"high": 100.5, "low": 99.5, "open": 100, "close": 100.1}] * 25)
    assert is_impulse(calm, atr_mult=2.5, atr_len=20) == 0


def test_find_last_impulse_locates_index_and_direction():
    df = _impulse_frame(True)
    found = find_last_impulse(df, lookback=30, atr_mult=2.5, atr_len=20)
    assert found is not None
    idx, direction = found
    assert idx == len(df) - 1 and direction == 1


# ----------------------------------------------------------------- order block
def test_order_block_is_last_opposite_colour_before_impulse():
    rows = [{"high": 101, "low": 99, "open": 100, "close": 100.5} for _ in range(5)]  # green
    rows[3] = {"high": 101, "low": 98, "open": 100.5, "close": 99}   # the red OB before impulse@4
    rows.append({"high": 110, "low": 100, "open": 100, "close": 110})  # bull impulse at idx5
    df = _ohlc(rows)
    ob = order_block(df, impulse_idx=5, direction=1)
    assert ob == (98.0, 101.0)   # the red candle's (low, high)


# ----------------------------------------------------------------- volume
def test_volume_spike():
    rows = [{"high": 1, "low": 0, "open": 0, "close": 1, "volume": 10.0} for _ in range(20)]
    rows.append({"high": 1, "low": 0, "open": 0, "close": 1, "volume": 30.0})  # 30 > 1.5*10
    assert volume_spike(_ohlc(rows), mult=1.5, ma=20) is True
    rows[-1]["volume"] = 11.0
    assert volume_spike(_ohlc(rows), mult=1.5, ma=20) is False


# ----------------------------------------------------------------- session range (wrap)
def test_session_range_handles_midnight_wrap():
    # Asian-style window 23:00 -> 06:30 UTC, bars spanning 23:00..01:30 (wraps midnight).
    ts = [(23 * 3600 + i * 1800) * 1000 for i in range(6)]
    df = _ohlc({"ts": ts, "high": [10, 11, 12, 13, 9, 8], "low": [5, 6, 7, 8, 4, 3],
                "open": [1] * 6, "close": [1] * 6, "volume": [1] * 6})
    assert session_range(df, 23.0, 6.5) == (13.0, 3.0)   # contiguous across midnight


def test_session_range_none_when_outside_window():
    ts = [(12 * 3600 + i * 1800) * 1000 for i in range(4)]  # midday bars
    df = _ohlc({"ts": ts, "high": [10] * 4, "low": [5] * 4,
                "open": [1] * 4, "close": [1] * 4, "volume": [1] * 4})
    assert session_range(df, 23.0, 6.5) is None
