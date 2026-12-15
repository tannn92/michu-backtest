"""Tests for sizing (hlbot/risk/sizing.py) + RiskManager (hlbot/risk/manager.py).

Pins the safety-relevant behaviours QA cares about (decision #012):
- every emitted order is session_id-stamped (untagged = hole in the budget);
- the Guardian pre-trade gate: halted => closes only, never opens;
- %-risk sizing + leverage cap; SL/TP placement; exposure cap; flip logic.
"""
from __future__ import annotations

import pytest

from hlbot.core.strategy import Context
from hlbot.core.types import Candle, Position, Side, Signal
from hlbot.risk.guardian import Guardian
from hlbot.risk.manager import RiskManager
from hlbot.risk.sizing import position_size, position_size_from_stop, stop_levels

SID = "SESSION-TEST"


# --- sizing ----------------------------------------------------------------


def test_position_size_risk_based():
    # equity 10k, price 100, risk 1.5%, stop 1% -> risk_amount 150 / stop_dist 1 = 150
    qty = position_size(10_000, 100, risk_per_trade_pct=1.5, stop_loss_pct=1.0, max_leverage=5)
    assert qty == pytest.approx(150.0)


def test_position_size_leverage_capped():
    # huge risk would want 5000 units; leverage cap = 10k*5/100 = 500 units
    qty = position_size(10_000, 100, risk_per_trade_pct=50.0, stop_loss_pct=1.0, max_leverage=5)
    assert qty == pytest.approx(500.0)


def test_position_size_strength_scales():
    full = position_size(10_000, 100, risk_per_trade_pct=1.5, stop_loss_pct=1.0, max_leverage=5)
    half = position_size(
        10_000, 100, risk_per_trade_pct=1.5, stop_loss_pct=1.0, max_leverage=5, strength=0.5
    )
    assert half == pytest.approx(full * 0.5)


@pytest.mark.parametrize("eq,price,stop", [(0, 100, 1.0), (10_000, 0, 1.0), (10_000, 100, 0.0)])
def test_position_size_degenerate_zero(eq, price, stop):
    assert position_size(eq, price, risk_per_trade_pct=1.5, stop_loss_pct=stop, max_leverage=5) == 0.0


def test_stop_levels_long_and_short():
    sl, tp = stop_levels(100, Side.LONG, stop_loss_pct=1.0, take_profit_pct=2.0)
    assert (sl, tp) == pytest.approx((99.0, 102.0))
    sl, tp = stop_levels(100, Side.SHORT, stop_loss_pct=1.0, take_profit_pct=2.0)
    assert (sl, tp) == pytest.approx((101.0, 98.0))


def test_stop_levels_flat_invalid():
    with pytest.raises(ValueError):
        stop_levels(100, Side.FLAT, stop_loss_pct=1.0, take_profit_pct=2.0)


# --- RiskManager fixtures --------------------------------------------------


def _ctx(symbol="BTC", price=100.0, equity=10_000.0, positions=None):
    candle = Candle(symbol=symbol, ts=1_000, timeframe="1m", open=price, high=price,
                    low=price, close=price, volume=1.0)
    return Context.from_candles([candle], positions=positions or {}, equity=equity)


def _rm(guardian=None, **kw):
    g = guardian or Guardian(budget_usd=200.0)
    return RiskManager(g, SID, **kw)


def _pos(symbol, side, qty=1.0, entry=100.0):
    return Position(symbol=symbol, side=side, qty=qty, entry_price=entry, session_id=SID)


# --- open / size / stamp ---------------------------------------------------


def test_long_signal_opens_sized_stamped_order():
    rm = _rm()
    orders = rm.evaluate(Signal(Side.LONG), _ctx())
    assert len(orders) == 1
    o = orders[0]
    assert o.side is Side.LONG
    assert o.reduce_only is False
    assert o.session_id == SID  # stamped
    assert o.qty == pytest.approx(150.0)
    assert o.stop_loss == pytest.approx(99.0)
    assert o.take_profit == pytest.approx(102.0)
    assert o.is_market


def test_every_order_is_session_tagged():
    """No order — open OR close — may be untagged (budget integrity)."""
    rm = _rm()
    ctx = _ctx(positions={"BTC": _pos("BTC", Side.SHORT)})
    orders = rm.evaluate(Signal(Side.LONG), ctx)  # flip => close + open
    assert len(orders) == 2
    assert all(o.session_id == SID for o in orders)


# --- close / flat ----------------------------------------------------------


def test_flat_with_position_emits_reduce_only_close():
    rm = _rm()
    ctx = _ctx(positions={"BTC": _pos("BTC", Side.LONG, qty=2.5)})
    orders = rm.evaluate(Signal(Side.FLAT), ctx)
    assert len(orders) == 1
    o = orders[0]
    assert o.reduce_only is True
    assert o.side is Side.SHORT  # opposite of LONG
    assert o.qty == pytest.approx(2.5)
    assert o.session_id == SID


def test_flat_without_position_no_orders():
    assert _rm().evaluate(Signal(Side.FLAT), _ctx()) == []


def test_same_side_signal_no_pyramiding():
    rm = _rm()
    ctx = _ctx(positions={"BTC": _pos("BTC", Side.LONG)})
    assert rm.evaluate(Signal(Side.LONG), ctx) == []


def test_opposite_signal_flips_close_then_open():
    rm = _rm()
    ctx = _ctx(positions={"BTC": _pos("BTC", Side.SHORT, qty=1.0)})
    orders = rm.evaluate(Signal(Side.LONG), ctx)
    assert [o.reduce_only for o in orders] == [True, False]
    assert orders[0].side is Side.LONG  # close of SHORT = buy
    assert orders[1].side is Side.LONG  # new long


# --- Guardian pre-trade gate ----------------------------------------------


def _halted_guardian():
    g = Guardian(budget_usd=200.0)
    from hlbot.core.types import PortfolioSnapshot
    g.evaluate(PortfolioSnapshot(session_id=SID, realized_pnl=-250.0))  # breach -> halt
    assert g.halted
    return g


def test_halted_blocks_new_open():
    rm = _rm(guardian=_halted_guardian())
    assert rm.evaluate(Signal(Side.LONG), _ctx()) == []


def test_halted_still_allows_close():
    rm = _rm(guardian=_halted_guardian())
    ctx = _ctx(positions={"BTC": _pos("BTC", Side.LONG)})
    orders = rm.evaluate(Signal(Side.FLAT), ctx)
    assert len(orders) == 1 and orders[0].reduce_only is True


def test_halted_flip_closes_but_does_not_reopen():
    rm = _rm(guardian=_halted_guardian())
    ctx = _ctx(positions={"BTC": _pos("BTC", Side.SHORT)})
    orders = rm.evaluate(Signal(Side.LONG), ctx)
    assert len(orders) == 1 and orders[0].reduce_only is True


# --- exposure cap ----------------------------------------------------------


def test_exposure_cap_blocks_new_open():
    rm = _rm(max_concurrent_positions=1, universe=("BTC", "ETH"))
    ctx = _ctx(symbol="BTC", positions={"ETH": _pos("ETH", Side.LONG)})  # 1 already open
    assert rm.evaluate(Signal(Side.LONG), ctx) == []


def test_exposure_cap_allows_within_limit():
    rm = _rm(max_concurrent_positions=2, universe=("BTC", "ETH"))
    ctx = _ctx(symbol="BTC", positions={"ETH": _pos("ETH", Side.LONG)})
    orders = rm.evaluate(Signal(Side.LONG), ctx)
    assert len(orders) == 1 and orders[0].side is Side.LONG


# --- from_config -----------------------------------------------------------


# --- SMC seam: Signal sl/tp/limit_price override (decision #016) -------------


def test_position_size_from_stop_abs_distance():
    # equity 10k, entry 100, stop_distance 2 -> risk 150 / 2 = 75; lev cap 500
    assert position_size_from_stop(
        10_000, 100, 2.0, risk_per_trade_pct=1.5, max_leverage=5
    ) == pytest.approx(75.0)


def test_position_size_from_stop_leverage_caps_tight_stop():
    # tiny stop would want huge qty; leverage cap = 10k*5/100 = 500
    assert position_size_from_stop(
        10_000, 100, 0.001, risk_per_trade_pct=1.5, max_leverage=5
    ) == pytest.approx(500.0)


def test_signal_sl_tp_override_config_and_size_off_real_distance():
    rm = _rm()  # risk 1.5%, equity 10k
    sig = Signal(Side.LONG, stop_loss=96.0, take_profit=120.0)  # SL 4 away (not config 1%)
    orders = rm.evaluate(sig, _ctx(price=100.0))
    assert len(orders) == 1
    o = orders[0]
    assert o.stop_loss == pytest.approx(96.0)       # signal overrides config
    assert o.take_profit == pytest.approx(120.0)
    # qty sized off real SL distance |100-96|=4 -> 150/4 = 37.5
    assert o.qty == pytest.approx(37.5)
    assert o.is_market  # no limit_price -> market
    assert o.session_id == SID


def test_signal_limit_price_emits_resting_limit_order():
    rm = _rm()
    sig = Signal(Side.LONG, limit_price=98.0, stop_loss=97.0, take_profit=104.0)
    orders = rm.evaluate(sig, _ctx(price=100.0))
    o = orders[0]
    assert o.price == pytest.approx(98.0)           # resting limit, not market
    assert o.is_market is False
    # sized off entry_ref(=limit 98) - SL 97 = 1 -> 150/1 = 150
    assert o.qty == pytest.approx(150.0)
    assert o.stop_loss == pytest.approx(97.0)


def test_signal_partial_override_sl_only_uses_config_tp():
    rm = _rm()  # config TP 2% -> 102 at entry 100
    orders = rm.evaluate(Signal(Side.LONG, stop_loss=95.0), _ctx(price=100.0))
    o = orders[0]
    assert o.stop_loss == pytest.approx(95.0)        # from signal
    assert o.take_profit == pytest.approx(102.0)     # from config


def test_invalid_structure_long_sl_above_entry_emits_no_order():
    rm = _rm()
    # LONG with SL ABOVE entry is inverted -> rejected
    orders = rm.evaluate(Signal(Side.LONG, stop_loss=105.0, take_profit=110.0), _ctx(price=100.0))
    assert orders == []


def test_invalid_structure_short_tp_above_entry_emits_no_order():
    rm = _rm()
    # SHORT needs tp < entry < sl; tp above entry is invalid
    orders = rm.evaluate(Signal(Side.SHORT, stop_loss=110.0, take_profit=105.0), _ctx(price=100.0))
    assert orders == []


def test_short_signal_explicit_levels_valid():
    rm = _rm()
    sig = Signal(Side.SHORT, stop_loss=104.0, take_profit=80.0)  # tp<entry<sl ok
    o = rm.evaluate(sig, _ctx(price=100.0))[0]
    assert o.side is Side.SHORT
    assert o.stop_loss == pytest.approx(104.0)
    assert o.qty == pytest.approx(150.0 / 4.0)  # distance |100-104|=4
    assert o.session_id == SID


def test_limit_order_still_session_tagged_and_gated_when_halted():
    rm = _rm(guardian=_halted_guardian())
    orders = rm.evaluate(Signal(Side.LONG, limit_price=98.0, stop_loss=97.0), _ctx(price=100.0))
    assert orders == []  # halted -> no new open even via limit


def test_smc_tiny_stop_cannot_bypass_leverage_cap_end_to_end():
    # QA adversarial (#016 safety): a structure-aware strategy proposing an absurdly
    # tight SL would naively size a gigantic position. Through the FULL evaluate()
    # path the leverage cap MUST clamp notional <= equity*max_leverage — a strategy
    # can never lift real-money exposure past the cap via its SL choice.
    rm = _rm()  # equity 10k, risk 1.5%, max_leverage 5
    sig = Signal(Side.LONG, 1.0, "smc", stop_loss=99.99, take_profit=110.0)  # SL 0.01 away
    [order] = rm.evaluate(sig, _ctx(price=100.0))
    assert order.qty * 100.0 <= 10_000.0 * 5.0 + 1e-6   # clamped to leverage cap
    assert order.stop_loss == pytest.approx(99.99)       # SL preserved on the order


def test_limit_order_expiry_owned_by_engine_not_risk():
    """RiskManager does NOT stamp expire_ts — the engine owns it (single source =
    execution.limit_good_bars). Risk just emits the resting limit; expiry is stamped
    on submit by the engine. Avoids the two-source config drift (PM maker-fee note)."""
    rm = _rm()
    sig = Signal(Side.LONG, limit_price=98.0, stop_loss=97.0, take_profit=104.0)
    o = rm.evaluate(sig, _ctx(price=100.0))[0]
    assert o.price == pytest.approx(98.0)   # resting limit emitted
    assert o.expire_ts is None              # left for the engine to stamp


def test_from_config_reads_risk_block():
    cfg = {
        "universe": ["BTC", "ETH"],
        "risk": {"risk_per_trade_pct": 2.0, "max_leverage": 3, "max_concurrent_positions": 1,
                 "stop_loss_pct": 0.5, "take_profit_pct": 1.5},
    }
    rm = RiskManager.from_config(cfg, Guardian(budget_usd=200.0), SID)
    assert rm.risk_per_trade_pct == 2.0
    assert rm.max_leverage == 3
    assert rm.max_concurrent_positions == 1
    assert rm.universe == ("BTC", "ETH")


# --- trailing-stop exit threading (PM wyckoff-trailing-exit) -------------------

def test_trailing_signal_threads_params_and_drops_tp():
    rm = _rm()  # config TP would be 102 for a bracket long — trailing must NOT use it
    sig = Signal(Side.LONG, stop_loss=95.0, trail_atr_k=3.0, trail_atr=1.5)
    o = rm.evaluate(sig, _ctx(price=100.0))[0]
    assert o.stop_loss == pytest.approx(95.0)      # initial stop from signal
    assert o.take_profit is None                    # NO config TP in trail mode
    assert o.trail_atr_k == pytest.approx(3.0)      # threaded to the order
    assert o.trail_atr == pytest.approx(1.5)


def test_trailing_signal_validates_sl_only():
    rm = _rm()
    # valid: SL below entry (LONG) -> order emitted despite tp being None
    ok = rm.evaluate(Signal(Side.LONG, stop_loss=95.0, trail_atr_k=3.0, trail_atr=1.0),
                     _ctx(price=100.0))
    assert len(ok) == 1 and ok[0].trail_atr_k == pytest.approx(3.0)
    # invalid: SL above entry (LONG) is still rejected (SL-side geometry enforced)
    bad = rm.evaluate(Signal(Side.LONG, stop_loss=105.0, trail_atr_k=3.0, trail_atr=1.0),
                      _ctx(price=100.0))
    assert bad == []
