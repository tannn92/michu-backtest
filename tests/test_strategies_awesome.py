"""Tests for the Awesome Oscillator strategy + indicator (TASK-006, PM/Quant)."""
from __future__ import annotations

import pandas as pd
import pytest

from hlbot.core.strategy import Context
from hlbot.core.types import Candle, Side
from hlbot.strategies.awesome import AwesomeOscillatorStrategy
from hlbot.strategies.indicators import awesome_oscillator


def _candles(closes, symbol="BTC"):
    # flat candles (h=l=c) so median == close, making AO == SMA(c,fast)-SMA(c,slow).
    return [Candle(symbol, i * 60_000, "1m", c, c, c, c, 1.0) for i, c in enumerate(closes)]


def _decide(strat, closes):
    candles = _candles(closes)
    return strat.on_bar(candles[-1], Context.from_candles(candles))


# ----------------------------------------------------------------- indicator
def test_ao_is_fast_minus_slow_sma_of_median():
    h = pd.Series([2.0, 4.0, 6.0, 8.0, 10.0])
    low = pd.Series([0.0, 2.0, 4.0, 6.0, 8.0])
    # median = (h+l)/2 = [1,3,5,7,9]; fast=2,slow=3
    ao = awesome_oscillator(h, low, 2, 3)
    # last: SMA2([7,9])=8, SMA3([5,7,9])=7 -> AO=1.0
    assert ao.iloc[-1] == pytest.approx(1.0)
    # first slow-1 values are NaN (warm-up)
    assert ao.iloc[:2].isna().all()


def test_ao_rejects_bad_periods():
    with pytest.raises(ValueError):
        awesome_oscillator(pd.Series([1.0]), pd.Series([1.0]), 5, 5)


# ----------------------------------------------------------------- strategy
def test_warmup_returns_flat():
    sig = _decide(AwesomeOscillatorStrategy(), [100.0, 101.0, 102.0])
    assert sig.side is Side.FLAT
    assert sig.reason == "warmup"


def test_rising_series_ao_positive_goes_long():
    sig = _decide(AwesomeOscillatorStrategy(), [100.0 + i for i in range(40)])
    assert sig.side is Side.LONG


def test_falling_series_ao_negative_goes_short():
    sig = _decide(AwesomeOscillatorStrategy(), [200.0 - i for i in range(40)])
    assert sig.side is Side.SHORT


def test_ctor_rejects_fast_ge_slow():
    with pytest.raises(ValueError):
        AwesomeOscillatorStrategy(fast=34, slow=5)
    with pytest.raises(ValueError):
        AwesomeOscillatorStrategy(fast=5, slow=5)
