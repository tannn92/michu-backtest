"""End-to-end tests for WyckoffScoreStrategy — gate→features→score→Signal wiring.

Critical guard: no effort data (all-NaN features) ⇒ CVD term None ⇒ NO scored entry, even when
the structure gate passes (we are testing whether modern effort adds edge — no effort, no trade).
"""
from __future__ import annotations

from hlbot.core.strategy import Context
from hlbot.core.types import Candle, EFFORT_COLUMNS, Side
from hlbot.strategies import build_strategy
from hlbot.strategies.wyckoff_score import WyckoffScoreStrategy

TF = "1d"


def _c(i, o, h, lo, cl, v):
    return Candle(symbol="BTC", ts=i * 86_400_000, timeframe=TF, open=o, high=h, low=lo,
                  close=cl, volume=v)


def _range_bars(n, center=100.0, half=1.0, vol=1000.0):
    out = []
    for i in range(n):
        c = center + (half * 0.4 if i % 2 else -half * 0.4)
        out.append(_c(i, center, center + half, center - half, c, vol))
    return out


def _lps_bars():
    """Up-breakout LPS fixture (mirrors test_wyckoff_vp): creek ~101, SOS bar at idx 80,
    a drying holding pullback, then a rising-vol entry bar — passes detect_lps_long."""
    bars = _range_bars(80)
    bars.append(_c(80, 101.0, 104.8, 100.9, 103.6, 2600.0))        # SOS: wide, hi-vol
    for k in range(3):
        bars.append(_c(81 + k, 102.6, 103.0, 101.6, 102.0, 550.0))  # drying pullback holds
    bars.append(_c(84, 102.2, 105.6, 101.9, 105.2, 1100.0))         # rising-vol entry trigger
    return bars


def _strat(**kw):
    base = dict(struct_window=60, bins=40, atr_len=14, t2_lookback=10, warmup_bars=70,
                funding_decile_win=30, cvd_sigma_win=10, trail_atr_k=3.0)
    base.update(kw)
    return WyckoffScoreStrategy(**base)


def test_registered():
    assert isinstance(build_strategy("wyckoff_score"), WyckoffScoreStrategy)


def test_no_effort_does_not_fire_even_when_gate_passes():
    # gate (detect_lps_long) passes on this fixture, but with NO effort the CVD term is None
    # -> sos_score None -> no scored entry -> FLAT.
    bars = _lps_bars()
    ctx = Context()
    for b in bars:
        ctx.append(b)                                             # OHLCV only, no effort
    sig = _strat().on_bar(bars[-1], ctx)
    assert sig.side is Side.FLAT


def test_sos_fires_long_with_confirming_effort():
    bars = _lps_bars()
    ctx = Context()
    for i, b in enumerate(bars):
        eff = {c: 0.0 for c in EFFORT_COLUMNS}
        eff["oi"] = 100.0
        if 70 <= i < 80:
            eff["cvd_delta"] = float(i % 2)                       # bg mean .5 std .5 over [70:80)
        if i == 80:                                              # SOS thrust bar
            eff["cvd_delta"] = 10.0                              # z ~ 19 -> S1 full
            eff["oi"] = 104.0                                    # +4% vs oi[79]=100 -> S2 full
        ctx.append(b, effort=eff)
    sig = _strat().on_bar(bars[-1], ctx)
    assert sig.side is Side.LONG
    assert sig.reason.startswith("SOS")
    assert sig.take_profit is None and sig.trail_atr_k == 3.0     # trailing exit
    assert sig.stop_loss is not None and sig.stop_loss < bars[-1].close
