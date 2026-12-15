"""Coverage for the 3 SMC strategies (asian_session / impulse_ob / liquidity_sweep).

Kept as building blocks (no robust edge in backtest, but the code + #016 seam stay),
so they must remain green. Each strategy is checked for its guard paths
(warmup / no-setup / hold-until-SL-TP) and one faithful trigger producing a signal
with structure SL/TP.
"""
from __future__ import annotations

from hlbot.core.strategy import Context
from hlbot.core.types import Candle, Position, Side
from hlbot.strategies.asian_session import AsianSessionStrategy
from hlbot.strategies.impulse_ob import ImpulseOrderBlockStrategy
from hlbot.strategies.liquidity_sweep import LiquiditySweepChochStrategy


def _C(i, o, h, low, c, *, hourly=False):
    ts = int(i * (3_600_000 if hourly else 60_000))
    return Candle("BTC", ts, "1m", o, h, low, c, 1.0)


def _decide(strat, candles, pos=None):
    positions = {"BTC": pos} if pos else None
    return strat.on_bar(candles[-1], Context.from_candles(candles, positions=positions))


# ----------------------------------------------------------------- asian_session
def _asian_candles():
    # Asian box from UTC hours 0,1,2 (high 110 / low 90); trap bar in the 07:00 killzone.
    return [
        _C(0, 100, 110, 90, 100, hourly=True),
        _C(1, 100, 110, 90, 100, hourly=True),
        _C(2, 100, 110, 90, 100, hourly=True),
        _C(7, 92, 96, 88, 95, hourly=True),   # sweep below 90, close back inside -> bull trap
    ]


def test_asian_bull_trap_emits_long_with_structure_levels():
    sig = _decide(AsianSessionStrategy(warmup_bars=3), _asian_candles())
    assert sig.side is Side.LONG
    assert sig.stop_loss == 88.0 and sig.take_profit == 110.0   # SL below sweep, TP box high


def test_asian_outside_killzone_is_no_window():
    # last bar at UTC 12:00 (not in killzones 07:00-09:30 / 12:30-14:30)
    candles = _asian_candles()[:3] + [_C(12, 100, 101, 99, 100, hourly=True)]
    assert _decide(AsianSessionStrategy(warmup_bars=3), candles).reason == "no-window"


def test_asian_hold_until_sl_tp():
    pos = Position("BTC", Side.LONG, 1.0, 100.0, session_id="S")
    sig = _decide(AsianSessionStrategy(warmup_bars=3), _asian_candles(), pos=pos)
    assert sig.side is Side.LONG and sig.reason == "hold until SL/TP"


# ------------------------------------------------------------------- impulse_ob
def _impulse_ob_candles():
    rows = [_C(i, 100, 100.5, 99.5, 100) for i in range(53)]
    rows[52] = _C(52, 100, 100.5, 98, 98.5)        # red order block
    rows.append(_C(53, 98.5, 120, 98.5, 119))      # bullish impulse (body >> ATR)
    rows.append(_C(54, 108, 108.3, 107.7, 108))    # drift
    rows.append(_C(55, 100.3, 100.6, 99, 100.2))   # retrace INTO the OB zone
    return rows


def test_impulse_ob_retest_emits_long():
    sig = _decide(ImpulseOrderBlockStrategy(lookback=30, atr_len=20), _impulse_ob_candles())
    assert sig.side is Side.LONG
    assert sig.stop_loss == 98.0                    # SL beyond the OB low
    assert sig.take_profit > 100.2                  # TP at R:R above entry


def test_impulse_ob_warmup_flat():
    short = [_C(i, 100, 100.5, 99.5, 100) for i in range(10)]
    assert _decide(ImpulseOrderBlockStrategy(), short).reason == "warmup"


def test_impulse_ob_no_impulse_is_flat():
    calm = [_C(i, 100, 100.2, 99.8, 100) for i in range(60)]   # no impulse candle
    assert _decide(ImpulseOrderBlockStrategy(lookback=30, atr_len=20), calm).reason == "no-impulse"


# --------------------------------------------------------------- liquidity_sweep
def _liqsweep_candles():
    prices = [100, 95, 90, 95, 100, 105, 110, 105, 100]  # swing low idx2, swing high idx6
    rows = [_C(i, p, p + 1, p - 1, p) for i, p in enumerate(prices)]
    rows.append(_C(9, 100, 116, 85, 115))  # sweep below swing low, close breaks above swing high
    return rows


def test_liquidity_sweep_choch_emits_long():
    strat = LiquiditySweepChochStrategy(warmup_bars=5, left=2, right=2, sweep_lookback=3)
    sig = _decide(strat, _liqsweep_candles())
    assert sig.side is Side.LONG
    assert sig.stop_loss < float(sig.take_profit)            # SL below, TP above
    assert "CHoCH up" in sig.reason


def test_liquidity_sweep_warmup_and_hold():
    strat = LiquiditySweepChochStrategy(warmup_bars=5, left=2, right=2, sweep_lookback=3)
    assert _decide(strat, [_C(i, 100, 101, 99, 100) for i in range(3)]).reason == "warmup"
    pos = Position("BTC", Side.SHORT, 1.0, 100.0, session_id="S")
    sig = _decide(strat, _liqsweep_candles(), pos=pos)
    assert sig.side is Side.SHORT and sig.reason == "hold until SL/TP"
