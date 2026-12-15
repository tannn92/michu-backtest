"""Tests for the ADX regime-switching strategy (TASK-006, PM/Quant).

The strategy's own job is just the *routing*: ADX high -> trend leg, ADX low ->
mean-reversion leg. We verify the route directly by replacing each leg's
``on_bar`` with a sentinel, so the test pins the switch logic independent of the
(separately-tested) leg behavior. Strong trend -> ADX ~99; chop -> ADX ~4.
"""
from __future__ import annotations

from hlbot.core.strategy import Context
from hlbot.core.types import Candle, Side, Signal
from hlbot.strategies.regime_switch import RegimeSwitchStrategy


def _candles(closes, symbol="BTC"):
    # Tight wicks centered on close (w=0.1): the high/low track the close path so
    # ADX reflects the *close* trend, not an artifact of synthetic wicks. With this,
    # a monotonic rise -> ADX ~94 (trend), an alternating series -> ADX ~16 (chop).
    out, prev = [], closes[0]
    for i, c in enumerate(closes):
        out.append(Candle(symbol, i * 60_000, "1m", prev, c + 0.1, c - 0.1, c, 1.0))
        prev = c
    return out


def _route(strat, closes):
    # Replace both legs with sentinels so the returned reason names the route.
    strat.trend.on_bar = lambda candle, ctx: Signal(Side.LONG, reason="TREND_LEG")
    strat.mr.on_bar = lambda candle, ctx: Signal(Side.SHORT, reason="MR_LEG")
    candles = _candles(closes)
    return strat.on_bar(candles[-1], Context.from_candles(candles))


def test_warmup_returns_flat():
    strat = RegimeSwitchStrategy()
    candles = _candles([100.0, 101.0, 102.0])
    sig = strat.on_bar(candles[-1], Context.from_candles(candles))
    assert sig.side is Side.FLAT
    assert sig.reason == "warmup"


def test_high_adx_routes_to_trend_leg():
    # Monotonic rise -> ADX ~99 (>= adx_switch 20) -> trend leg.
    sig = _route(RegimeSwitchStrategy(), [100.0 + i for i in range(40)])
    assert sig.reason == "TREND_LEG"


def test_low_adx_routes_to_mean_reversion_leg():
    # Whipsaw -> ADX ~4 (< adx_switch 20) -> mean-reversion leg.
    sig = _route(RegimeSwitchStrategy(), [100.0 + (3 if i % 2 else -3) for i in range(40)])
    assert sig.reason == "MR_LEG"


def test_adx_switch_threshold_is_configurable():
    # A very high switch threshold forces even a strong trend into the MR leg.
    sig = _route(RegimeSwitchStrategy(adx_switch=99.9), [100.0 + i for i in range(40)])
    assert sig.reason == "MR_LEG"
