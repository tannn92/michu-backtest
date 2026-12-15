"""Tests for the EMA-RSI strategy + its pure indicators (TASK-006).

Strategy cases authored by PM/Quant (review msg, ref TASK-006); indicator
coverage + the flat-market RSI edge are QA additions. Deterministic, no engine.
"""
from __future__ import annotations

import pandas as pd
import pytest

from hlbot.core.strategy import Context
from hlbot.core.types import Candle, Side
from hlbot.strategies.ema_rsi import EmaRsiStrategy
from hlbot.strategies.indicators import adx, crossed_down, crossed_up, ema, rsi


def _candles(closes: list[float], symbol: str = "BTC") -> list[Candle]:
    return [
        Candle(symbol=symbol, ts=i * 60_000, timeframe="1m", open=c, high=c, low=c, close=c, volume=1.0)
        for i, c in enumerate(closes)
    ]


def _decide(strat: EmaRsiStrategy, closes: list[float]):
    candles = _candles(closes)
    ctx = Context.from_candles(candles)
    return strat.on_bar(candles[-1], ctx)


# ---------------------------------------------------------------- strategy (PM)
def test_warmup_returns_flat():
    sig = _decide(EmaRsiStrategy(), [100.0, 101.0, 102.0])
    assert sig.side is Side.FLAT
    assert sig.reason == "warmup"


def test_strong_monotonic_rise_is_filtered_overbought():
    # A pure straight-line rise pushes RSI toward 100 (> 70) -> overbought filter -> FLAT.
    sig = _decide(EmaRsiStrategy(), [100.0 + i for i in range(60)])
    assert sig.side is Side.FLAT


def test_gentle_uptrend_goes_long_when_filter_disabled():
    strat = EmaRsiStrategy(rsi_overbought=100.0)
    closes, price = [], 100.0
    for i in range(60):
        price += 1.0 if i % 3 else -0.6   # net up, moderate RSI
        closes.append(price)
    sig = _decide(strat, closes)
    assert sig.side is Side.LONG
    assert 0.0 <= sig.strength <= 1.0


def test_gentle_downtrend_goes_short_when_filter_disabled():
    strat = EmaRsiStrategy(rsi_oversold=0.0)
    closes, price = [], 200.0
    for i in range(60):
        price += -1.0 if i % 3 else 0.6   # net down
        closes.append(price)
    sig = _decide(strat, closes)
    assert sig.side is Side.SHORT
    assert 0.0 <= sig.strength <= 1.0


def test_ema_fast_must_be_below_slow():
    with pytest.raises(ValueError):
        EmaRsiStrategy(ema_fast=21, ema_slow=9)


def test_strength_clamped_into_unit_interval():
    # Even with degenerate band params, Signal clamps strength to [0,1].
    strat = EmaRsiStrategy(rsi_overbought=100.0)
    sig = _decide(strat, [100.0 + (i % 5) for i in range(60)])
    assert 0.0 <= sig.strength <= 1.0


# --------------------------------------------------------------- indicators (QA)
def test_ema_is_recursive_adjust_false():
    out = ema(pd.Series([1.0, 2, 3, 4, 5]), 3).round(4).tolist()
    assert out == [1.0, 1.5, 2.25, 3.125, 4.0625]


def test_ema_rejects_nonpositive_length():
    with pytest.raises(ValueError):
        ema(pd.Series([1.0, 2.0]), 0)


def test_rsi_stays_in_0_100():
    s = pd.Series([100 + (3 if i % 2 else -2) for i in range(50)], dtype=float)
    r = rsi(s).dropna()
    assert r.between(0.0, 100.0).all()


def test_rsi_pure_gains_is_100():
    assert rsi(pd.Series([100.0 + i for i in range(30)])).iloc[-1] == pytest.approx(100.0)


def test_rsi_pure_losses_is_0():
    assert rsi(pd.Series([100.0 - i for i in range(30)])).iloc[-1] == pytest.approx(0.0)


def test_rsi_rejects_nonpositive_length():
    with pytest.raises(ValueError):
        rsi(pd.Series([1.0, 2.0]), 0)


def test_rsi_flat_series_is_neutral_not_zero():
    # A no-change series is neutral, not "max oversold". PM fixed both-zero -> 50
    # (was 0); this pins the corrected behavior so it can't regress.
    r = rsi(pd.Series([100.0] * 30)).iloc[-1]
    assert r == pytest.approx(50.0)


def test_crossed_up_and_down_flags():
    s = pd.Series([48.0, 49.0, 51.0, 52.0, 49.0])
    assert crossed_up(s, 50.0).tolist() == [False, False, True, False, False]
    assert crossed_down(s, 50.0).tolist() == [False, False, False, False, True]


# ------------------------------------------------------- hold=True hysteresis (PM)
from hlbot.core.types import Position  # noqa: E402  (test-local import)


def _decide_with_pos(strat, closes, pos):
    candles = _candles(closes)
    ctx = Context.from_candles(candles, positions={"BTC": pos})
    return strat.on_bar(candles[-1], ctx)


def test_hold_rides_rsi_noise_while_trend_intact():
    # Strong monotonic rise: uptrend (ema_fast>ema_slow) but RSI pinned >70 (out of
    # band). v0 would exit FLAT; hold=True with an open LONG must keep holding.
    strat = EmaRsiStrategy(hold=True)
    long_pos = Position("BTC", Side.LONG, 1.0, 100.0, session_id="S")
    sig = _decide_with_pos(strat, [100.0 + i for i in range(60)], long_pos)
    assert sig.side is Side.LONG
    assert sig.reason == "hold"

    # control: same bars, hold=False -> overbought filter -> FLAT
    assert _decide(EmaRsiStrategy(hold=False), [100.0 + i for i in range(60)]).side is Side.FLAT


def test_hold_exits_long_on_trend_flip():
    # Rise then sustained fall -> ends in downtrend (ema_fast<ema_slow). A held LONG
    # must NOT stay long: it exits (FLAT) or flips SHORT.
    strat = EmaRsiStrategy(hold=True)
    closes = [100.0 + i for i in range(30)] + [130.0 - i * 2 for i in range(30)]
    long_pos = Position("BTC", Side.LONG, 1.0, 100.0, session_id="S")
    sig = _decide_with_pos(strat, closes, long_pos)
    assert sig.side is not Side.LONG


def test_hold_false_is_unchanged_v0_behavior():
    # hold defaults to False and matches the original target-exposure path.
    assert EmaRsiStrategy().hold is False


# ----------------------------------------------------- ADX regime filter (PM v2)
def _hlc(closes):
    return (pd.Series([c + 1 for c in closes]),
            pd.Series([c - 1 for c in closes]),
            pd.Series(closes, dtype=float))


def test_adx_high_on_strong_trend_low_on_chop():
    trend = adx(*_hlc([100 + i * 0.8 for i in range(80)])).iloc[-1]
    chop = adx(*_hlc([100 + (3 if i % 2 else -3) for i in range(80)])).iloc[-1]
    assert trend > 25.0          # a real trend registers strong
    assert chop < 20.0           # whipsaw registers weak
    assert trend > chop


def test_adx_rejects_nonpositive_length():
    with pytest.raises(ValueError):
        adx(*_hlc([1.0, 2.0, 3.0]), 0)


def test_adx_min_gate_blocks_entry_in_weak_trend():
    # A gentle uptrend that IS a long setup (ema_fast>slow, RSI in band) but whose
    # ADX (~55) is below a high adx_min -> entry blocked (FLAT). adx_min=0 enters.
    closes, price = [], 100.0
    for i in range(80):
        price += 1.0 if i % 3 else -0.6
        closes.append(price)
    no_gate = _decide(EmaRsiStrategy(rsi_overbought=100.0, adx_min=0.0), closes)
    blocked = _decide(EmaRsiStrategy(rsi_overbought=100.0, adx_min=90.0), closes)
    assert no_gate.side is Side.LONG
    assert blocked.side is Side.FLAT


def test_adx_min_default_is_off():
    assert EmaRsiStrategy().adx_min == 0.0
