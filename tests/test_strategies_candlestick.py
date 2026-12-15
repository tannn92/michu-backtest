"""Tests for candlestick_reversal (the first real candidate) + candles.py detectors.

candlestick_reversal passed a 12-month walk-forward (modest but real edge), so it
warrants solid coverage: the pure pattern geometry, the higher-TF trend filter, and
the strategy's gating (warmup, hold-until-SL/TP, ablation toggles, structure SL/TP).
"""
from __future__ import annotations

import pandas as pd
import pytest

from hlbot.core.strategy import Context
from hlbot.core.types import Candle, Position, Side
from hlbot.strategies.candles import (
    bearish_engulfing,
    bullish_engulfing,
    bullish_pinbar,
    evening_star,
    htf_trend,
    morning_star,
)
from hlbot.strategies.candlestick_reversal import CandlestickReversalStrategy


def _df(rows):
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ detectors
def test_bullish_engulfing_geometry():
    df = _df([{"open": 10, "high": 10.2, "low": 7.8, "close": 8},
              {"open": 7.5, "high": 11, "low": 7.5, "close": 11}])
    assert bullish_engulfing(df) is True
    # a green candle that does NOT engulf the prior open is not engulfing
    df2 = _df([{"open": 10, "high": 10.2, "low": 7.8, "close": 8},
               {"open": 8, "high": 9.5, "low": 8, "close": 9.5}])
    assert bullish_engulfing(df2) is False


def test_bearish_engulfing_geometry():
    df = _df([{"open": 8, "high": 11.2, "low": 7.8, "close": 10},
              {"open": 10.5, "high": 10.5, "low": 7.0, "close": 7.0}])
    assert bearish_engulfing(df) is True


def test_bullish_pinbar_geometry():
    # long lower wick, small body near the top
    df = _df([{"open": 10, "high": 10.1, "low": 7, "close": 9.9}])
    assert bullish_pinbar(df) is True
    # a doji-ish full-range body is not a pinbar
    df2 = _df([{"open": 7.1, "high": 10, "low": 7, "close": 9.9}])
    assert bullish_pinbar(df2) is False


def test_morning_and_evening_star():
    ms = _df([{"open": 10, "high": 10, "low": 6, "close": 6},
              {"open": 5.9, "high": 6.1, "low": 5.8, "close": 6.0},
              {"open": 6.1, "high": 9, "low": 6, "close": 9}])
    assert morning_star(ms) is True
    es = _df([{"open": 6, "high": 10, "low": 6, "close": 10},
              {"open": 10.1, "high": 10.2, "low": 9.9, "close": 10.0},
              {"open": 9.9, "high": 10, "low": 6.5, "close": 6.6}])
    assert evening_star(es) is True


def test_htf_trend_up_down_and_insufficient():
    up = _df({"ts": [i * 60_000 for i in range(40)], "close": [100 + i for i in range(40)]})
    dn = _df({"ts": [i * 60_000 for i in range(40)], "close": [200 - i for i in range(40)]})
    # resample to 0.01h (=36s) buckets so each minute is its own HTF bucket
    assert htf_trend(up, tf_hours=1 / 60, ema_len=5) == 1
    assert htf_trend(dn, tf_hours=1 / 60, ema_len=5) == -1
    # too few HTF buckets -> 0
    assert htf_trend(up, tf_hours=24, ema_len=5) == 0


# ------------------------------------------------------------------- strategy
def _candles(rows, start=0, step=60_000):
    out = []
    for i, r in enumerate(rows):
        out.append(Candle("BTC", start + i * step, "1m",
                           r["open"], r["high"], r["low"], r["close"], r.get("vol", 1.0)))
    return out


def _ablation_off(**kw):
    # isolate pattern logic: trend/level/volume filters off, tiny warmup.
    return CandlestickReversalStrategy(
        require_trend=False, require_level=False, require_volume=False,
        warmup_bars=15, atr_len=14, **kw)


def _decide(strat, candles, pos=None):
    positions = {"BTC": pos} if pos else None
    ctx = Context.from_candles(candles, positions=positions)
    return strat.on_bar(candles[-1], ctx)


def test_warmup_returns_flat():
    strat = _ablation_off()
    candles = _candles([{"open": 100, "high": 101, "low": 99, "close": 100}] * 5)
    assert _decide(strat, candles).side is Side.FLAT
    assert _decide(strat, candles).reason == "warmup"


def test_hold_until_sl_tp_when_in_position():
    strat = _ablation_off()
    candles = _candles([{"open": 100, "high": 101, "low": 99, "close": 100}] * 16)
    long_pos = Position("BTC", Side.LONG, 1.0, 100.0, session_id="S")
    sig = _decide(strat, candles, pos=long_pos)
    assert sig.side is Side.LONG
    assert sig.reason == "hold until SL/TP"


def test_bullish_reversal_emits_long_with_structure_sl_tp():
    strat = _ablation_off(rr=2.0)
    # 14 ranged bars (for ATR) then a red + bullish-engulfing green.
    base = [{"open": 100, "high": 102, "low": 98, "close": 100} for _ in range(14)]
    base.append({"open": 100, "high": 100.5, "low": 96, "close": 96})       # red
    base.append({"open": 95.5, "high": 103, "low": 95.5, "close": 103})     # green engulf
    sig = _decide(strat, _candles(base))
    assert sig.side is Side.LONG
    assert sig.stop_loss is not None and sig.take_profit is not None
    assert sig.stop_loss < 103.0 < sig.take_profit            # SL below entry, TP above
    # R:R respected: (tp-entry) == rr * (entry-sl)
    entry = 103.0
    assert (sig.take_profit - entry) == pytest.approx(2.0 * (entry - sig.stop_loss), rel=1e-6)


def test_no_pattern_is_flat():
    strat = _ablation_off()
    candles = _candles([{"open": 100, "high": 101, "low": 99, "close": 100.2}] * 16)
    sig = _decide(strat, candles)
    assert sig.side is Side.FLAT
    assert sig.reason == "no-pattern"


def test_require_trend_blocks_when_trend_not_confirmed():
    # Same bullish-engulfing setup that goes LONG with the trend filter OFF, but
    # with require_trend=True and no usable HTF data (trend==0) -> the long is vetoed.
    base = [{"open": 100, "high": 102, "low": 98, "close": 100} for _ in range(14)]
    base.append({"open": 100, "high": 100.5, "low": 96, "close": 96})       # red
    base.append({"open": 95.5, "high": 103, "low": 95.5, "close": 103})     # green engulf
    candles = _candles(base)
    # control: filter OFF -> LONG
    assert _decide(_ablation_off(), candles).side is Side.LONG
    # trend required but tf_hours=24 over ~16 minutes -> <ema_len HTF buckets -> trend 0 -> FLAT
    gated = CandlestickReversalStrategy(
        require_trend=True, require_level=False, require_volume=False,
        warmup_bars=15, atr_len=14, trend_tf_hours=24.0, trend_ema=5)
    assert _decide(gated, candles).side is Side.FLAT
