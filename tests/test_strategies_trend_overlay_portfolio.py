"""Tests for the portfolio (target-weight) form of the trend overlay (#014,
overlay-alloc-path). This is the LIVE-path vehicle: a ``PortfolioStrategy`` whose
weights are sized by ``PortfolioRiskManager`` (target notional = weight × equity,
decision #018) — the clean allocation-mode sizing, no 100%-notional / phantom-stop hack.

Per symbol in the feed universe: emit ``target_weight`` when ``close > SMA(sma_len)``,
else ``0.0`` (an *active* flat so the risk manager closes any open leg). Same causal
SMA read as the per-symbol strategy; the engine fills next bar (no look-ahead).
"""
from __future__ import annotations

from hlbot.core.strategy import Context
from hlbot.core.types import Candle
from hlbot.strategies.trend_overlay import TrendOverlayPortfolio


def _candles(closes, symbol="ETH"):
    return [Candle(symbol, i * 86_400_000, "1d", c, c + 0.1, c - 0.1, c, 1.0)
            for i, c in enumerate(closes)]


def _decide(strat, closes, symbol="ETH"):
    return strat.decide(Context.from_candles(_candles(closes, symbol)))


def test_warmup_emits_flat_weight():
    # Fewer than sma_len bars -> flat (0.0), not absent (so RM can close a stray leg).
    w = _decide(TrendOverlayPortfolio(sma_len=3, target_weight=0.30), [10.0, 20.0])
    assert w == {"ETH": 0.0}


def test_close_above_sma_targets_full_weight():
    # [10,20,30] -> SMA(3)=20, close=30 > 20 -> target_weight.
    w = _decide(TrendOverlayPortfolio(sma_len=3, target_weight=0.30), [10.0, 20.0, 30.0])
    assert w == {"ETH": 0.30}


def test_close_below_or_equal_sma_targets_zero():
    # [30,20,10] -> SMA(3)=20, close=10 <= 20 -> flat.
    w = _decide(TrendOverlayPortfolio(sma_len=3, target_weight=0.30), [30.0, 20.0, 10.0])
    assert w == {"ETH": 0.0}


def test_target_weight_and_sma_len_configurable():
    w = _decide(TrendOverlayPortfolio(sma_len=2, target_weight=0.25), [10.0, 20.0])
    assert w == {"ETH": 0.25}


def test_per_symbol_independent():
    # One ctx, BTC uptrend (long) + ETH downtrend (flat) — each decided on its own series.
    cs = _candles([10.0, 20.0, 30.0], "BTC") + _candles([30.0, 20.0, 10.0], "ETH")
    w = TrendOverlayPortfolio(sma_len=3, target_weight=0.30).decide(Context.from_candles(cs))
    assert w == {"BTC": 0.30, "ETH": 0.0}


def test_default_target_weight_is_conservative_020():
    # Safe-by-default (Risk overlay-alloc-built): the code default is the conservative
    # FIRST-DEPLOY weight 0.20, never the aggressive post-ramp 0.30 — so a no-config
    # instantiation can't accidentally over-size. Ramp to 0.30 is an explicit config change.
    w = _decide(TrendOverlayPortfolio(sma_len=3), [10.0, 20.0, 30.0])
    assert w == {"ETH": 0.20}
