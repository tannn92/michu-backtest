"""Vol-targeting refinement of the trend overlay (research/voltarget-overlay-research.md,
PM 2026-07-06). When ``target_vol`` is set the long-weight is scaled by realized vol::

    weight = target_weight × clip(target_vol / realized_vol, 0.0, vol_cap)

where ``realized_vol`` = annualized (sqrt(365), daily) std of the last ``vol_lookback``
per-bar returns, read causally from the closed-bar history. cap=1.0 = de-risk-only (never
levers up). ``target_vol=None`` (default) is byte-identical to the plain fixed-weight overlay.
"""
from __future__ import annotations

import math

import pytest

from hlbot.core.strategy import Context
from hlbot.core.types import Candle
from hlbot.strategies.trend_overlay import TrendOverlayPortfolio

_ANN = math.sqrt(365.0)


def _candles(closes, symbol="ETH"):
    return [Candle(symbol, i * 86_400_000, "1d", c, c + 0.1, c - 0.1, c, 1.0)
            for i, c in enumerate(closes)]


def _decide(strat, closes, symbol="ETH"):
    return strat.decide(Context.from_candles(_candles(closes, symbol)))


# --- (a) scaled weight matches the vol-targeting formula on a KNOWN return series ----------
def test_voltarget_scaled_weight_matches_formula():
    # sma_len=2, vol_lookback=2. closes [100,110,132] -> last two returns [0.10, 0.20].
    #   std(ddof=1) of [0.10,0.20] = sqrt(0.005) = 0.0707106781
    #   realized_vol = 0.0707106781 * sqrt(365) = 1.350938...
    #   close=132 > SMA(2)=121  -> long; scale = 0.4/1.350938 = 0.296092 (< cap, no clip)
    #   weight = target_weight(0.2) * 0.296092 = 0.0592184
    strat = TrendOverlayPortfolio(sma_len=2, target_weight=0.2, target_vol=0.4,
                                  vol_lookback=2, vol_cap=1.0)
    w = _decide(strat, [100.0, 110.0, 132.0])["ETH"]

    realized_vol = math.sqrt(0.005) * _ANN
    expected = 0.2 * (0.4 / realized_vol)
    assert w == pytest.approx(expected, rel=1e-9)
    assert w == pytest.approx(0.0592184, abs=1e-6)  # hand-computed cross-check


def test_voltarget_clips_to_cap_when_vol_tiny():
    # Near-flat plateau -> realized_vol ~ 0+ -> raw scale huge -> clipped to vol_cap.
    # closes [100, 100.001, 100.003]: close > SMA(2), std tiny (>1e-12) so guard doesn't trip.
    strat = TrendOverlayPortfolio(sma_len=2, target_weight=0.2, target_vol=0.4,
                                  vol_lookback=2, vol_cap=1.0)
    w = _decide(strat, [100.0, 100.001, 100.003])["ETH"]
    assert w == pytest.approx(0.2 * 1.0)  # target_weight * cap


def test_voltarget_flat_when_below_sma():
    # Downtrend -> SMA branch flat regardless of vol scaling.
    strat = TrendOverlayPortfolio(sma_len=3, target_weight=0.2, target_vol=0.4,
                                  vol_lookback=2, vol_cap=1.0)
    w = _decide(strat, [30.0, 20.0, 10.0])
    assert w == {"ETH": 0.0}


# --- (b) BACKWARD-COMPAT: target_vol=None is byte-identical to the plain overlay -----------
def test_backward_compat_target_vol_none_equals_plain():
    closes = [100.0, 110.0, 132.0]
    plain = TrendOverlayPortfolio(sma_len=2, target_weight=0.2)  # existing constructor
    explicit_none = TrendOverlayPortfolio(sma_len=2, target_weight=0.2, target_vol=None,
                                          vol_lookback=2, vol_cap=1.0)
    w_plain = _decide(plain, closes)
    w_none = _decide(explicit_none, closes)
    assert w_plain == {"ETH": 0.2}          # unscaled fixed weight
    assert w_none == w_plain                 # vol params present but disabled -> identical


def test_backward_compat_default_construction_unchanged():
    # No-config instantiation still emits the plain conservative 0.20 (vol-targeting OFF).
    w = _decide(TrendOverlayPortfolio(sma_len=3), [10.0, 20.0, 30.0])
    assert w == {"ETH": 0.20}


# --- (c) zero-vol / warmup edge: guard -> FLAT (0), not max-sized -------------------------
def test_zero_vol_guard_stays_flat_even_when_long():
    # Recent plateau (zero returns over the lookback) while close > SMA (older low bar pulls
    # SMA down). realized_vol == 0 -> divide-by-zero guard -> weight 0 (documented flat choice),
    # NOT target_weight*cap. sma_len=6 spans the low bar; vol_lookback=2 sees only the plateau.
    strat = TrendOverlayPortfolio(sma_len=6, target_weight=0.2, target_vol=0.4,
                                  vol_lookback=2, vol_cap=1.0)
    closes = [100.0, 200.0, 200.0, 200.0, 200.0, 200.0]  # SMA(6)=183.33 < close 200 -> long
    w = _decide(strat, closes)
    assert w == {"ETH": 0.0}


def test_zero_vol_warmup_insufficient_returns_flat():
    # Fewer than vol_lookback returns available in the (post-SMA) window -> guard -> 0.
    # sma_len=2 warms fast; with only 2 closes there is 1 return but vol_lookback=3.
    strat = TrendOverlayPortfolio(sma_len=2, target_weight=0.2, target_vol=0.4,
                                  vol_lookback=3, vol_cap=1.0)
    w = _decide(strat, [100.0, 200.0])  # close>SMA(2) but <3 returns
    assert w == {"ETH": 0.0}


def test_constructor_rejects_bad_params():
    with pytest.raises(ValueError):
        TrendOverlayPortfolio(vol_lookback=1)
    with pytest.raises(ValueError):
        TrendOverlayPortfolio(target_vol=-0.1)
    with pytest.raises(ValueError):
        TrendOverlayPortfolio(vol_cap=-1.0)
