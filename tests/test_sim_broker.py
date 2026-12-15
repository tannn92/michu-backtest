"""Tests for the deterministic SimBroker (hlbot.brokers.sim).

Fill model (decision #013): a market order submitted on bar close fills at the
*next* bar's OPEN ± slippage_bps; fee = notional * taker_bps / 1e4; SL/TP enforced
intrabar via high/low with SL assumed first when both are touched.
"""
from __future__ import annotations

import pytest

from hlbot.brokers.sim import SimBroker, restore_broker_from_snapshot
from hlbot.core.types import Candle, Order, Position, Side


def _c(symbol="BTC", ts=0, o=100.0, h=101.0, low=99.0, c=100.0, v=10.0):
    return Candle(symbol, ts, "1m", o, h, low, c, v)


def make_broker(**kw):
    kw.setdefault("starting_equity", 10_000.0)
    kw.setdefault("taker_bps", 0.0)
    kw.setdefault("slippage_bps", 0.0)
    return SimBroker(**kw)


# -- fill timing & slippage ----------------------------------------------------

def test_market_order_fills_at_next_bar_open():
    b = make_broker()
    b.submit(Order("BTC", Side.LONG, 1.0))
    # no fill until a bar arrives
    fills = b.fill_pending(_c(o=200.0))
    assert len(fills) == 1
    assert fills[0].price == pytest.approx(200.0)  # filled at OPEN, not close
    assert b.positions()[0].qty == pytest.approx(1.0)


def test_no_fill_without_pending():
    b = make_broker()
    assert b.fill_pending(_c()) == []


def test_buy_slippage_pays_more_sell_receives_less():
    b = make_broker(slippage_bps=10.0)  # 10bps = 0.1%
    b.submit(Order("BTC", Side.LONG, 1.0))
    buy = b.fill_pending(_c(o=100.0))[0]
    assert buy.price == pytest.approx(100.0 * 1.001)

    b2 = make_broker(slippage_bps=10.0)
    b2.submit(Order("BTC", Side.SHORT, 1.0))
    sell = b2.fill_pending(_c(o=100.0))[0]
    assert sell.price == pytest.approx(100.0 * 0.999)


def test_fee_is_notional_times_taker_bps():
    b = make_broker(taker_bps=4.5)  # 4.5 bps
    b.submit(Order("BTC", Side.LONG, 2.0))
    fill = b.fill_pending(_c(o=100.0))[0]
    # notional = 2 * 100 = 200; fee = 200 * 4.5/1e4 = 0.09
    assert fill.fee == pytest.approx(0.09)


# -- pnl accounting ------------------------------------------------------------

def test_realized_pnl_on_full_close_long():
    b = make_broker()
    b.submit(Order("BTC", Side.LONG, 1.0))
    b.fill_pending(_c(o=100.0))
    # close via opposite reduce_only
    b.submit(Order("BTC", Side.SHORT, 1.0, reduce_only=True))
    close = b.fill_pending(_c(o=110.0))[0]
    assert close.realized_pnl == pytest.approx(10.0)  # (110-100)*1
    assert b.positions() == []
    assert b.equity() == pytest.approx(10_010.0)


def test_realized_pnl_short_profits_when_price_drops():
    b = make_broker()
    b.submit(Order("BTC", Side.SHORT, 1.0))
    b.fill_pending(_c(o=100.0))
    b.submit(Order("BTC", Side.LONG, 1.0, reduce_only=True))
    close = b.fill_pending(_c(o=90.0))[0]
    assert close.realized_pnl == pytest.approx(10.0)  # short 100 -> cover 90


def test_average_entry_on_increase():
    b = make_broker()
    b.submit(Order("BTC", Side.LONG, 1.0))
    b.fill_pending(_c(o=100.0))
    b.submit(Order("BTC", Side.LONG, 1.0))
    b.fill_pending(_c(o=120.0))
    pos = b.positions()[0]
    assert pos.qty == pytest.approx(2.0)
    assert pos.entry_price == pytest.approx(110.0)  # avg of 100,120


def test_reduce_only_never_flips():
    b = make_broker()
    b.submit(Order("BTC", Side.LONG, 1.0))
    b.fill_pending(_c(o=100.0))
    b.submit(Order("BTC", Side.SHORT, 5.0, reduce_only=True))  # oversized
    b.fill_pending(_c(o=110.0))
    assert b.positions() == []  # flat, not short


def test_opposite_order_flips_position():
    b = make_broker()
    b.submit(Order("BTC", Side.LONG, 1.0))
    b.fill_pending(_c(o=100.0))
    b.submit(Order("BTC", Side.SHORT, 3.0))  # not reduce_only -> flip
    b.fill_pending(_c(o=110.0))
    pos = b.positions()[0]
    assert pos.side is Side.SHORT
    assert pos.qty == pytest.approx(2.0)
    assert pos.entry_price == pytest.approx(110.0)


# -- mark to market & equity ---------------------------------------------------

def test_mark_updates_unrealized_and_equity():
    b = make_broker()
    b.submit(Order("BTC", Side.LONG, 2.0))
    b.fill_pending(_c(o=100.0))
    b.mark(_c(c=105.0))
    assert b.positions()[0].unrealized_pnl == pytest.approx(10.0)
    assert b.equity() == pytest.approx(10_010.0)


# -- intrabar SL / TP ----------------------------------------------------------

def test_stop_loss_closes_intrabar():
    b = make_broker()
    b.submit(Order("BTC", Side.LONG, 1.0, stop_loss=95.0))
    b.fill_pending(_c(o=100.0))
    # next bar dips to 94 (low) -> SL at 95 triggers
    fills = b.process_stops(_c(o=100.0, h=101.0, low=94.0, c=100.0))
    assert len(fills) == 1
    assert fills[0].price == pytest.approx(95.0)
    assert fills[0].realized_pnl == pytest.approx(-5.0)
    assert b.positions() == []


def test_take_profit_closes_intrabar():
    b = make_broker()
    b.submit(Order("BTC", Side.LONG, 1.0, take_profit=105.0))
    b.fill_pending(_c(o=100.0))
    fills = b.process_stops(_c(o=100.0, h=106.0, low=99.0, c=100.0))
    assert len(fills) == 1
    assert fills[0].price == pytest.approx(105.0)
    assert fills[0].realized_pnl == pytest.approx(5.0)


def test_both_sl_and_tp_in_one_bar_assumes_sl_first():
    b = make_broker()
    b.submit(Order("BTC", Side.LONG, 1.0, stop_loss=95.0, take_profit=105.0))
    b.fill_pending(_c(o=100.0))
    # bar straddles both 94..106 -> pessimistic SL
    fills = b.process_stops(_c(o=100.0, h=106.0, low=94.0, c=100.0))
    assert fills[0].price == pytest.approx(95.0)
    assert fills[0].realized_pnl == pytest.approx(-5.0)


def test_no_stop_when_not_touched():
    b = make_broker()
    b.submit(Order("BTC", Side.LONG, 1.0, stop_loss=95.0, take_profit=105.0))
    b.fill_pending(_c(o=100.0))
    assert b.process_stops(_c(o=100.0, h=104.0, low=96.0, c=100.0)) == []
    assert len(b.positions()) == 1


# -- positions() exposes active SL/TP for the dashboard (read-only view) --------
# Risk's dashboard _position_dict reads these to show protective levels per
# position; SSOT is the broker's _stops, so the view never drifts on SL/TP edits.

def test_positions_expose_active_sl_tp():
    b = make_broker()
    b.submit(Order("BTC", Side.LONG, 1.0, stop_loss=95.0, take_profit=105.0))
    b.fill_pending(_c(o=100.0))
    pos = b.positions()[0]
    assert pos.stop_loss == pytest.approx(95.0)
    assert pos.take_profit == pytest.approx(105.0)


def test_positions_sl_tp_none_when_unset():
    b = make_broker()
    b.submit(Order("BTC", Side.LONG, 1.0))
    b.fill_pending(_c(o=100.0))
    pos = b.positions()[0]
    assert pos.stop_loss is None and pos.take_profit is None


def test_positions_sl_tp_reflect_updates_no_drift():
    # SSOT is broker _stops; positions() view stays current after an SL/TP change
    b = make_broker()
    b.submit(Order("BTC", Side.LONG, 1.0, stop_loss=95.0, take_profit=105.0))
    b.fill_pending(_c(o=100.0))
    b.submit(Order("BTC", Side.LONG, 1.0, stop_loss=96.0, take_profit=108.0))
    b.fill_pending(_c(o=100.0))
    pos = b.positions()[0]
    assert pos.stop_loss == pytest.approx(96.0)
    assert pos.take_profit == pytest.approx(108.0)


# -- guardian actuation surface -----------------------------------------------

def test_cancel_all_clears_pending_by_session():
    b = make_broker()
    b.submit(Order("BTC", Side.LONG, 1.0, session_id="S2"))
    b.submit(Order("ETH", Side.LONG, 1.0, session_id="other"))
    n = b.cancel_all(session_id="S2")
    assert n == 1
    # only the other-session order remains pending
    fills = b.fill_pending(_c(symbol="ETH", o=50.0))
    assert len(fills) == 1


def test_close_all_market_closes_positions_by_session():
    b = make_broker()
    b.submit(Order("BTC", Side.LONG, 1.0, session_id="S2"))
    b.fill_pending(_c(o=100.0))
    fills = b.close_all(_c(c=120.0), session_id="S2")
    assert len(fills) == 1
    assert fills[0].realized_pnl == pytest.approx(20.0)
    assert b.positions() == []


def test_close_all_other_session_untouched():
    b = make_broker()
    b.submit(Order("BTC", Side.LONG, 1.0, session_id="S2"))
    b.fill_pending(_c(o=100.0))
    assert b.close_all(_c(c=120.0), session_id="OTHER") == []
    assert len(b.positions()) == 1


# -- determinism ---------------------------------------------------------------

def test_deterministic_same_inputs_same_equity():
    def run():
        b = make_broker(taker_bps=4.5, slippage_bps=2.0)
        b.submit(Order("BTC", Side.LONG, 1.0))
        b.fill_pending(_c(o=100.0))
        b.mark(_c(c=103.0))
        b.submit(Order("BTC", Side.SHORT, 1.0, reduce_only=True))
        b.fill_pending(_c(o=107.0))
        return b.equity()

    assert run() == run()


# -- funding accrual (optional, default off) ----------------------------------

class _ConstFunding:
    """Fake funding provider: constant per-hour rate for every symbol/ts."""

    def __init__(self, rate):
        self.rate = rate

    def funding_rate(self, symbol, ts):
        return self.rate


def test_no_funding_provider_leaves_equity_unchanged_by_funding():
    b = make_broker()  # funding_provider defaults to None
    b.submit(Order("BTC", Side.LONG, 1.0))
    b.fill_pending(_c(o=100.0))
    b.mark(_c(c=100.0))
    assert b.equity() == pytest.approx(10_000.0)  # no fees, no funding


def test_long_pays_funding_when_rate_positive():
    # 1h bar, rate 0.01/hr, notional 1*100=100 -> long pays 0.01*100*1h = 1.0
    b = make_broker(funding_provider=_ConstFunding(0.01))
    b.submit(Order("BTC", Side.LONG, 1.0))
    b.fill_pending(_c(o=100.0))
    b.mark(Candle("BTC", 0, "1h", 100.0, 100.0, 100.0, 100.0, 1.0))
    assert b.funding_paid == pytest.approx(1.0)
    assert b.equity() == pytest.approx(9_999.0)


def test_short_receives_funding_when_rate_positive():
    b = make_broker(funding_provider=_ConstFunding(0.01))
    b.submit(Order("BTC", Side.SHORT, 1.0))
    b.fill_pending(_c(o=100.0))
    b.mark(Candle("BTC", 0, "1h", 100.0, 100.0, 100.0, 100.0, 1.0))
    assert b.funding_paid == pytest.approx(-1.0)  # received
    assert b.equity() == pytest.approx(10_001.0)


def test_funding_prorated_by_timeframe():
    # 1m bar -> 1/60 of the hourly accrual
    b = make_broker(funding_provider=_ConstFunding(0.06))
    b.submit(Order("BTC", Side.LONG, 1.0))
    b.fill_pending(_c(o=100.0))
    b.mark(Candle("BTC", 0, "1m", 100.0, 100.0, 100.0, 100.0, 1.0))
    assert b.funding_paid == pytest.approx(0.06 * 100.0 * (1 / 60))


def test_no_funding_when_flat():
    b = make_broker(funding_provider=_ConstFunding(0.01))
    b.mark(Candle("BTC", 0, "1h", 100.0, 100.0, 100.0, 100.0, 1.0))
    assert b.funding_paid == pytest.approx(0.0)


# -- close_all multi-symbol safety (regression: Risk-filed bug) ----------------

def test_close_all_multi_symbol_uses_each_positions_own_mark_price():
    """Guardian emergency-close in a BTC+ETH session: each position must close at
    its OWN mark price, not the single actuation candle's close. Regression for the
    Risk-filed safety bug (closing a foreign symbol at the wrong price fabricated
    realized PnL and made a losing session look profitable)."""
    b = make_broker()  # no fees/slippage for clean numbers
    b.submit(Order("BTC", Side.SHORT, 0.2, session_id="S"))
    b.submit(Order("ETH", Side.SHORT, 7.0, session_id="S"))
    b.fill_pending(Candle("BTC", 1000, "1m", 60_000.0, 60_000.0, 60_000.0, 60_000.0, 1.0))
    b.fill_pending(Candle("ETH", 1000, "1m", 1_700.0, 1_700.0, 1_700.0, 1_700.0, 1.0))
    # mark each symbol to a slightly adverse price (both shorts losing a bit)
    b.mark(Candle("BTC", 2000, "1m", 60_100.0, 60_100.0, 60_100.0, 60_100.0, 1.0))
    b.mark(Candle("ETH", 2000, "1m", 1_705.0, 1_705.0, 1_705.0, 1_705.0, 1.0))
    equity_before = b.equity()
    assert equity_before == pytest.approx(10_000.0 - 20.0 - 35.0)  # 9945

    # Guardian fires on the ETH bar -> engine actuates close_all with an ETH candle.
    fills = b.close_all(
        Candle("ETH", 3000, "1m", 1_705.0, 1_705.0, 1_705.0, 1_705.0, 1.0),
        session_id="S",
    )
    by_symbol = {f.symbol: f for f in fills}
    # BTC must close at its OWN mark (60_100), NOT the ETH candle close (1_705).
    assert by_symbol["BTC"].price == pytest.approx(60_100.0)
    assert by_symbol["BTC"].realized_pnl == pytest.approx(-20.0)
    assert by_symbol["ETH"].price == pytest.approx(1_705.0)
    assert by_symbol["ETH"].realized_pnl == pytest.approx(-35.0)
    assert b.positions("S") == []
    # equity must stay at the honest marked loss, no fabricated jump.
    assert b.equity() == pytest.approx(9_945.0)


# -- resting LIMIT orders (decision #016, SMC seam) ----------------------------

def _bar(symbol="BTC", ts=0, o=100.0, h=101.0, low=99.0, c=100.0):
    return Candle(symbol, ts, "1m", o, h, low, c, 1.0)


def test_limit_order_rests_not_filled_at_open():
    b = make_broker()
    b.submit(Order("BTC", Side.LONG, 1.0, price=95.0))  # buy limit below market
    # market-pending path must NOT fill it; price stays away from limit
    assert b.fill_pending(_bar(o=100.0)) == []
    assert b.positions() == []  # still resting


def test_buy_limit_fills_when_low_touches_limit():
    b = make_broker()
    b.submit(Order("BTC", Side.LONG, 1.0, price=95.0))
    fills = b.fill_resting(_bar(o=100.0, h=101.0, low=94.0, c=98.0))
    assert len(fills) == 1
    assert fills[0].price == pytest.approx(95.0)  # at limit, no slippage
    assert b.positions()[0].side is Side.LONG


def test_sell_limit_fills_when_high_touches_limit():
    b = make_broker()
    b.submit(Order("BTC", Side.SHORT, 1.0, price=105.0))
    fills = b.fill_resting(_bar(o=100.0, h=106.0, low=99.0, c=101.0))
    assert fills[0].price == pytest.approx(105.0)
    assert b.positions()[0].side is Side.SHORT


def test_limit_not_filled_when_untouched():
    b = make_broker()
    b.submit(Order("BTC", Side.LONG, 1.0, price=95.0))
    assert b.fill_resting(_bar(o=100.0, h=101.0, low=98.0, c=99.0)) == []
    assert b.positions() == []  # still resting


def test_buy_limit_gap_through_fills_at_open():
    b = make_broker()
    b.submit(Order("BTC", Side.LONG, 1.0, price=95.0))
    # bar gaps open BELOW the limit -> price improvement, fill at open not limit
    fills = b.fill_resting(_bar(o=90.0, h=92.0, low=88.0, c=91.0))
    assert fills[0].price == pytest.approx(90.0)


def test_sell_limit_gap_through_fills_at_open():
    b = make_broker()
    b.submit(Order("BTC", Side.SHORT, 1.0, price=105.0))
    fills = b.fill_resting(_bar(o=110.0, h=112.0, low=108.0, c=111.0))
    assert fills[0].price == pytest.approx(110.0)


# -- penetration-gated fill mode (maker fill-rate realism, rsi2-fillrate) -------
# When ``fill_min_penetration`` (eps, in price units) is set, a resting limit fills
# ONLY if the bar trades STRICTLY THROUGH the limit by >= eps (exact-touch = no fill),
# and fills at the limit L with NO gap price-improvement — the honest maker model for a
# continuous perp. Default (None) keeps the legacy touch+gap behavior byte-identical.

def test_penetration_mode_exact_touch_buy_does_not_fill():
    b = make_broker(fill_min_penetration=1.0)
    b.submit(Order("BTC", Side.LONG, 1.0, price=95.0))
    # low exactly reaches the limit but does not penetrate by eps -> no fill
    assert b.fill_resting(_bar(o=100.0, h=101.0, low=95.0, c=97.0)) == []
    assert b.positions() == []  # still resting


def test_penetration_mode_exact_touch_short_does_not_fill():
    b = make_broker(fill_min_penetration=1.0)
    b.submit(Order("BTC", Side.SHORT, 1.0, price=105.0))
    assert b.fill_resting(_bar(o=100.0, h=105.0, low=99.0, c=101.0)) == []
    assert b.positions() == []


def test_penetration_mode_strict_through_buy_fills_at_limit():
    b = make_broker(fill_min_penetration=1.0)
    b.submit(Order("BTC", Side.LONG, 1.0, price=95.0))
    # low penetrates the limit by >= eps (94 <= 95 - 1) -> fill at the limit
    fills = b.fill_resting(_bar(o=100.0, h=101.0, low=94.0, c=96.0))
    assert len(fills) == 1
    assert fills[0].price == pytest.approx(95.0)


def test_penetration_mode_strict_through_short_fills_at_limit():
    b = make_broker(fill_min_penetration=1.0)
    b.submit(Order("BTC", Side.SHORT, 1.0, price=105.0))
    fills = b.fill_resting(_bar(o=100.0, h=106.0, low=99.0, c=101.0))
    assert len(fills) == 1
    assert fills[0].price == pytest.approx(105.0)


def test_penetration_mode_gap_fills_at_limit_not_open():
    # honest maker model: even when the bar gaps through, fill at the limit L,
    # NOT the better open (a resting maker order fills at L as price crosses it).
    b = make_broker(fill_min_penetration=1.0)
    b.submit(Order("BTC", Side.LONG, 1.0, price=95.0))
    fills = b.fill_resting(_bar(o=90.0, h=92.0, low=88.0, c=91.0))
    assert len(fills) == 1
    assert fills[0].price == pytest.approx(95.0)  # limit, not the 90.0 open


# -- 1m dwell gate (maker fill-rate realism Phase-1, rsi2-fillrate) -------------
# When ``fill_dwell_bars=N`` (+ ``fill_min_penetration=eps``), a resting limit fills only
# if >= N one-minute sub-bars CLOSED through the limit by >= eps within the good-bars window
# (a wick whose low pierces but close recovers above L does NOT count — filters touch-and-
# reject where a mid/back-queue post-only order likely misses). Fills at limit L. This needs
# 1m sub-bars passed in; without them it degrades to the bar's own close. Default (None) off.
# NOTE: per-sub-bar criterion = close-through-by-eps; pending QA countersign into the pre-reg.

def test_dwell_mode_fills_when_a_subbar_closes_through():
    b = make_broker(fill_min_penetration=1.0, fill_dwell_bars=1)
    b.submit(Order("BTC", Side.LONG, 1.0, price=95.0))
    # 2nd sub-bar closes through: 93.5 <= 95 - 1
    subs = [_bar(low=96.0, c=97.0), _bar(low=93.0, c=93.5), _bar(low=96.0, c=96.5)]
    fills = b.fill_resting(_bar(o=100.0, h=101.0, low=93.0, c=98.0), subbars=subs)
    assert len(fills) == 1
    assert fills[0].price == pytest.approx(95.0)


def test_dwell_mode_no_fill_on_pure_wick():
    b = make_broker(fill_min_penetration=1.0, fill_dwell_bars=1)
    b.submit(Order("BTC", Side.LONG, 1.0, price=95.0))
    # sub-bar LOW pierces (93) but CLOSE recovers above L (97) -> not genuine dwell -> no fill
    subs = [_bar(low=93.0, c=97.0), _bar(low=96.0, c=96.5)]
    assert b.fill_resting(_bar(o=100.0, h=101.0, low=93.0, c=98.0), subbars=subs) == []
    assert b.positions() == []


def test_dwell_mode_short_fills_when_subbar_closes_through():
    b = make_broker(fill_min_penetration=1.0, fill_dwell_bars=1)
    b.submit(Order("BTC", Side.SHORT, 1.0, price=105.0))
    # 2nd sub-bar closes through: 106.5 >= 105 + 1
    subs = [_bar(h=104.0, c=103.0), _bar(h=107.0, c=106.5)]
    fills = b.fill_resting(_bar(o=100.0, h=107.0, low=99.0, c=101.0), subbars=subs)
    assert len(fills) == 1
    assert fills[0].price == pytest.approx(105.0)


def test_dwell_mode_requires_n_subbars():
    b = make_broker(fill_min_penetration=1.0, fill_dwell_bars=2)
    b.submit(Order("BTC", Side.LONG, 1.0, price=95.0))
    # only ONE sub-bar closes through; N=2 required -> no fill
    subs = [_bar(low=93.0, c=93.5), _bar(low=96.0, c=96.5)]
    assert b.fill_resting(_bar(o=100.0, h=101.0, low=93.0, c=98.0), subbars=subs) == []


def test_dwell_mode_without_subbars_degrades_to_bar_close():
    # no 1m sub-bars available -> use the bar's own close as a single sub-bar
    b = make_broker(fill_min_penetration=1.0, fill_dwell_bars=1)
    b.submit(Order("BTC", Side.LONG, 1.0, price=95.0))
    fills = b.fill_resting(_bar(o=100.0, h=101.0, low=93.0, c=93.0))  # bar closes through
    assert len(fills) == 1
    assert fills[0].price == pytest.approx(95.0)


# -- per-signal fill log (rsi2-fillrate PRIMARY diagnostic, pre-reg 5 fields) ---
# ``record_fill_log=True`` records one RestingFillLog per resting order evaluated: limit,
# touched?(backtest low<=limit), filled?(active mode), fill_price, and L2-only placeholders
# (fill_delay, post_only_reject = None in sim). Off by default (no log, no overhead).

def test_fill_log_records_a_genuine_dwell_fill():
    b = make_broker(fill_min_penetration=1.0, fill_dwell_bars=1, record_fill_log=True)
    b.submit(Order("BTC", Side.LONG, 1.0, price=95.0))
    b.fill_resting(_bar(low=93.0, c=98.0), subbars=[_bar(low=93.0, c=93.0)])
    assert len(b.fill_log) == 1
    r = b.fill_log[0]
    assert r.limit == pytest.approx(95.0)
    assert r.touched is True and r.filled is True
    assert r.fill_price == pytest.approx(95.0)
    assert r.fill_delay is None and r.post_only_reject is None  # L2-only, absent in sim


def test_fill_log_records_touched_but_unfilled_wick():
    b = make_broker(fill_min_penetration=1.0, fill_dwell_bars=1, record_fill_log=True)
    b.submit(Order("BTC", Side.LONG, 1.0, price=95.0))
    # low wicks through but close recovers above L -> touched but NOT filled
    b.fill_resting(_bar(low=93.0, c=98.0), subbars=[_bar(low=93.0, c=97.0)])
    assert len(b.fill_log) == 1
    r = b.fill_log[0]
    assert r.touched is True and r.filled is False and r.fill_price is None


def test_fill_log_off_by_default():
    b = make_broker(fill_min_penetration=1.0, fill_dwell_bars=1)
    b.submit(Order("BTC", Side.LONG, 1.0, price=95.0))
    b.fill_resting(_bar(low=93.0, c=93.0), subbars=[_bar(low=93.0, c=93.0)])
    assert b.fill_log == []


def test_limit_no_slippage_even_when_configured():
    b = make_broker(slippage_bps=50.0)  # slippage applies to MARKET only
    b.submit(Order("BTC", Side.LONG, 1.0, price=95.0))
    fills = b.fill_resting(_bar(o=100.0, h=101.0, low=94.0, c=98.0))
    assert fills[0].price == pytest.approx(95.0)  # exact limit, untouched by slippage


def test_limit_expires_and_is_dropped():
    b = make_broker()
    b.submit(Order("BTC", Side.LONG, 1.0, price=95.0, expire_ts=1000))
    # a bar after expiry: order dropped, no fill even though price touches
    assert b.fill_resting(_bar(ts=2000, o=100.0, h=101.0, low=94.0, c=98.0)) == []
    assert b.positions() == []
    # and it is gone (a later touching bar also yields nothing)
    assert b.fill_resting(_bar(ts=3000, o=100.0, h=101.0, low=94.0, c=98.0)) == []


def test_limit_not_expired_at_exact_ts_still_fills():
    b = make_broker()
    b.submit(Order("BTC", Side.LONG, 1.0, price=95.0, expire_ts=2000))
    fills = b.fill_resting(_bar(ts=2000, o=100.0, h=101.0, low=94.0, c=98.0))
    assert len(fills) == 1  # ts == expire_ts is still alive (expires AFTER)


def test_cancel_by_order_id_removes_resting():
    b = make_broker()
    b.submit(Order("BTC", Side.LONG, 1.0, price=95.0, id="o1"))
    assert b.cancel("o1") == 1
    assert b.fill_resting(_bar(o=100.0, h=101.0, low=94.0, c=98.0)) == []


def test_cancel_all_clears_resting_by_session():
    b = make_broker()
    b.submit(Order("BTC", Side.LONG, 1.0, price=95.0, session_id="S"))
    b.submit(Order("ETH", Side.LONG, 1.0, price=50.0, session_id="other"))
    assert b.cancel_all(session_id="S") == 1
    # S resting gone; other remains
    assert b.fill_resting(_bar("BTC", o=100.0, h=101.0, low=94.0, c=98.0)) == []
    other = b.fill_resting(_bar("ETH", o=55.0, h=56.0, low=49.0, c=50.0))
    assert len(other) == 1


def test_resting_limit_attaches_stops():
    b = make_broker()
    b.submit(Order("BTC", Side.LONG, 1.0, price=95.0, stop_loss=90.0, take_profit=105.0))
    b.fill_resting(_bar(o=100.0, h=101.0, low=94.0, c=98.0))  # fills @95, SL90/TP105
    # next bar dips to 89 -> SL at 90 fires on the now-open position
    stop_fills = b.process_stops(_bar(o=95.0, h=96.0, low=89.0, c=92.0))
    assert len(stop_fills) == 1
    assert stop_fills[0].price == pytest.approx(90.0)


# -- maker/taker fee by fill type (TASK-014) -----------------------------------

def test_market_fill_charges_taker_fee():
    b = make_broker(taker_bps=4.5, maker_bps=1.5)
    b.submit(Order("BTC", Side.LONG, 2.0))            # market
    fill = b.fill_pending(_bar(o=100.0))[0]
    assert fill.fee == pytest.approx(2.0 * 100.0 * 4.5 / 1e4)  # taker


def test_resting_limit_fill_charges_maker_fee():
    b = make_broker(taker_bps=4.5, maker_bps=1.5)
    b.submit(Order("BTC", Side.LONG, 2.0, price=95.0))  # resting limit
    fill = b.fill_resting(_bar(o=100.0, h=101.0, low=94.0, c=98.0))[0]
    assert fill.fee == pytest.approx(2.0 * 95.0 * 1.5 / 1e4)  # maker, at limit price


def test_stop_fill_charges_taker_fee():
    b = make_broker(taker_bps=4.5, maker_bps=1.5)
    b.submit(Order("BTC", Side.LONG, 1.0, stop_loss=95.0))  # market entry
    b.fill_pending(_bar(o=100.0))
    stop = b.process_stops(_bar(o=100.0, h=101.0, low=94.0, c=96.0))[0]
    assert stop.fee == pytest.approx(1.0 * 95.0 * 4.5 / 1e4)  # taker on the SL exit


def test_close_all_charges_taker_fee():
    b = make_broker(taker_bps=4.5, maker_bps=1.5)
    b.submit(Order("BTC", Side.LONG, 1.0, session_id="S"))
    b.fill_pending(_bar(o=100.0))
    close = b.close_all(_bar(c=110.0), session_id="S")[0]
    assert close.fee == pytest.approx(1.0 * 110.0 * 4.5 / 1e4)  # taker market close


def test_maker_cheaper_than_taker_same_notional():
    bm = make_broker(taker_bps=4.5, maker_bps=1.5)
    bm.submit(Order("BTC", Side.LONG, 1.0, price=100.0))
    maker_fee = bm.fill_resting(_bar(o=100.0, h=101.0, low=99.0, c=100.0))[0].fee
    bt = make_broker(taker_bps=4.5, maker_bps=1.5)
    bt.submit(Order("BTC", Side.LONG, 1.0))
    taker_fee = bt.fill_pending(_bar(o=100.0))[0].fee
    assert maker_fee < taker_fee


# -- restart persistence: restore_state / restore_broker_from_snapshot ----------
# Paper runs are killed + systemd-restarted ~3h/cycle; a fresh broker would reset
# to starting_equity and lose accumulated P&L AND the Guardian's net-loss (letting
# the $200 cap be defeated by restart). restore_state re-seeds the cumulative
# counters + open positions so equity() == pre-restart equity and the Guardian
# net-loss continues. starting_equity (epoch baseline) is preserved.

def test_restore_state_reseeds_equity_positions_stops_and_closed_pnls():
    b = make_broker()  # starting_equity = 10_000
    pos = Position(
        symbol="BTC", side=Side.LONG, qty=2.0, entry_price=100.0,
        mark_price=110.0, entry_ts=1_700_000_000_000, unrealized_pnl=20.0,
        session_id="S2", stop_loss=95.0, take_profit=130.0,
    )
    b.restore_state(
        realized_pnl=120.0, fees_paid=8.0, funding_paid=2.0,
        positions=[pos], closed_trade_pnls=[40.0, -10.0],
    )
    # equity = start + realized - fees - funding + unrealized
    assert b.equity() == pytest.approx(10_000 + 120 - 8 - 2 + 20)
    assert b.starting_equity == 10_000  # epoch baseline untouched
    # closed-trade history restored (win-rate / metrics continuity)
    assert b.closed_trade_pnls == [40.0, -10.0]
    # position restored; SL/TP visible via positions() (synced from _stops)
    p = b.positions()[0]
    assert p.symbol == "BTC"
    assert p.stop_loss == pytest.approx(95.0)
    assert p.take_profit == pytest.approx(130.0)
    # restored stop is LIVE: a dip to 95 triggers the SL (closes the position)
    fills = b.process_stops(_c(o=110.0, h=111.0, low=94.0, c=110.0))
    assert len(fills) == 1
    assert fills[0].price == pytest.approx(95.0)
    assert b.positions() == []


def test_restore_state_no_positions_keeps_cumulative_pnl():
    b = make_broker()
    b.restore_state(realized_pnl=55.0, fees_paid=5.0, funding_paid=0.0)
    assert b.equity() == pytest.approx(10_000 + 55 - 5)
    assert b.positions() == []


def test_restore_broker_from_snapshot_parses_state_file_dict():
    # the persisted dashboard snapshot (engine_snapshot shape) -> restored broker
    b = make_broker()
    snap = {
        "starting_equity": 10_000.0,
        "equity": 10_130.0,
        "realized_pnl": 120.0,
        "fees_paid": 8.0,
        "funding_paid": 2.0,
        "positions": [
            {
                "symbol": "BTC", "side": "long", "qty": 2.0, "entry_price": 100.0,
                "mark_price": 110.0, "entry_ts": 1_700_000_000_000,
                "unrealized_pnl": 20.0,
                "stop_loss": 95.0, "take_profit": 130.0, "session_id": "S2",
            }
        ],
    }
    restore_broker_from_snapshot(b, snap)
    assert b.realized_pnl == pytest.approx(120.0)
    assert b.fees_paid == pytest.approx(8.0)
    assert b.funding_paid == pytest.approx(2.0)
    p = b.positions()[0]
    assert p.symbol == "BTC" and p.side is Side.LONG and p.qty == pytest.approx(2.0)
    assert p.entry_ts == 1_700_000_000_000
    assert p.stop_loss == pytest.approx(95.0)
    assert b.equity() == pytest.approx(10_000 + 120 - 8 - 2 + 20)  # unrealized=+20 at mark 110


def test_restore_broker_from_snapshot_missing_fees_defaults_zero():
    # older snapshots (pre fees/funding fields) must not crash — fail-safe defaults
    b = make_broker()
    restore_broker_from_snapshot(b, {"realized_pnl": 30.0, "positions": []})
    assert b.realized_pnl == pytest.approx(30.0)
    assert b.fees_paid == 0.0 and b.funding_paid == 0.0
    assert b.equity() == pytest.approx(10_030.0)


# -- Fill.role (broker-stamped, role<->fee single SSOT; TASK-B #1) --------------

def test_market_fill_role_is_taker():
    b = make_broker(taker_bps=10.0, maker_bps=2.0)
    b.submit(Order("BTC", Side.LONG, 1.0))
    fill = b.fill_pending(_c(o=100.0))[0]
    assert fill.role == "taker"
    assert fill.fee == pytest.approx(100.0 * 10.0 / 1e4)  # taker rate matches role


def test_resting_limit_fill_role_is_maker():
    b = make_broker(taker_bps=10.0, maker_bps=2.0)
    b.submit(Order("BTC", Side.LONG, 1.0, price=95.0))
    fill = b.fill_resting(_bar(o=100.0, h=101.0, low=94.0, c=98.0))[0]
    assert fill.role == "maker"
    assert fill.fee == pytest.approx(95.0 * 2.0 / 1e4)  # maker rate matches role


def test_stop_close_fill_role_is_taker():
    b = make_broker(taker_bps=10.0, maker_bps=2.0)
    b.submit(Order("BTC", Side.LONG, 1.0, stop_loss=95.0))
    b.fill_pending(_c(o=100.0))
    stop = b.process_stops(_c(o=96.0, h=96.0, low=94.0, c=94.0))[0]
    assert stop.role == "taker"  # SL/TP + emergency closes are taker


# -- trailing-stop exit (behind order.trail_atr_k; default OFF -> bracket unchanged) ----
# PM ref wyckoff-trailing-exit: a trend-ride exit that ratchets the stop up (long) behind
# the running high by k*ATR, one-directional (never loosens), ignoring take_profit.

def test_trailing_stop_ratchets_up_and_exits_long():
    b = make_broker()
    b.submit(Order("BTC", Side.LONG, 1.0, stop_loss=97.0, trail_atr_k=3.0, trail_atr=1.0))
    b.fill_pending(_c(o=100.0))                                  # long @100, init stop 97
    # bar1: exit-check vs current stop 97 first (low 103 > 97 -> hold); THEN ratchet from
    # this bar's high 105 -> stop 102 for the NEXT bar (conservative, no intrabar look-ahead)
    assert b.process_stops(_c(o=104.0, h=105.0, low=103.0, c=104.0)) == []
    assert b.positions()[0].stop_loss == pytest.approx(102.0)
    # bar2: exit-check uses the PRIOR-bar stop 102 (NOT this bar's high) -> low 101 <= 102 exit
    fills = b.process_stops(_c(o=104.0, h=106.0, low=101.0, c=101.5))
    assert len(fills) == 1
    assert fills[0].price == pytest.approx(102.0)               # prior-bar trail stop, not 103
    assert b.positions() == []


def test_trailing_new_high_and_pierce_same_bar_exits_at_old_stop():
    # LOOK-AHEAD GUARD (QA #1): a single bar that BOTH prints a new high (would ratchet the
    # stop up) AND has a low piercing the CURRENT stop must exit at the OLD stop — we do not
    # assume price rode the high before the pullback within the same bar.
    b = make_broker()
    b.submit(Order("BTC", Side.LONG, 1.0, stop_loss=97.0, trail_atr_k=3.0, trail_atr=1.0))
    b.fill_pending(_c(o=100.0))                                  # long @100, init stop 97
    # new high 108 (would ratchet stop to 105) AND low 96 pierces the initial 97
    fills = b.process_stops(_c(o=100.0, h=108.0, low=96.0, c=100.0))
    assert len(fills) == 1
    assert fills[0].price == pytest.approx(97.0)                # OLD stop, not 105 (no look-ahead)
    assert b.positions() == []


def test_trailing_stop_never_loosens_long():
    b = make_broker()
    b.submit(Order("BTC", Side.LONG, 1.0, stop_loss=97.0, trail_atr_k=3.0, trail_atr=1.0))
    b.fill_pending(_c(o=100.0))
    b.process_stops(_c(o=104.0, h=110.0, low=106.0, c=108.0))    # stop -> 107
    assert b.positions()[0].stop_loss == pytest.approx(107.0)
    # a lower-high bar must NOT drop the stop (one-directional ratchet)
    b.process_stops(_c(o=108.0, h=108.5, low=107.5, c=108.0))
    assert b.positions()[0].stop_loss == pytest.approx(107.0)


def test_trailing_ignores_take_profit_long():
    b = make_broker()
    # even with a low take_profit set, trailing rides past it (TP ignored while trailing on)
    b.submit(Order("BTC", Side.LONG, 1.0, stop_loss=97.0, take_profit=101.0,
                   trail_atr_k=3.0, trail_atr=1.0))
    b.fill_pending(_c(o=100.0))
    assert b.process_stops(_c(o=101.0, h=110.0, low=100.5, c=109.0)) == []  # did NOT exit @101
    assert b.positions()[0].qty == pytest.approx(1.0)


def test_trailing_stop_short_symmetric():
    b = make_broker()
    b.submit(Order("BTC", Side.SHORT, 1.0, stop_loss=103.0, trail_atr_k=3.0, trail_atr=1.0))
    b.fill_pending(_c(o=100.0))                                  # short @100, init stop 103
    # bar1: exit-check vs current stop 103 first (high 97 < 103 -> hold); THEN ratchet from
    # this bar's low 95 -> stop 98 for the NEXT bar
    assert b.process_stops(_c(o=96.0, h=97.0, low=95.0, c=96.0)) == []
    assert b.positions()[0].stop_loss == pytest.approx(98.0)
    # bar2: exit-check uses the PRIOR-bar stop 98 (NOT this bar's low) -> high 99 >= 98 exit
    fills = b.process_stops(_c(o=96.0, h=99.0, low=94.0, c=98.0))
    assert len(fills) == 1
    assert fills[0].price == pytest.approx(98.0)                # prior-bar trail stop, not 97
    assert b.positions() == []


def test_bracket_without_trail_does_not_ratchet():
    # regression: an order WITHOUT trail_atr_k keeps fixed-bracket behaviour (no ratchet).
    b = make_broker()
    b.submit(Order("BTC", Side.LONG, 1.0, stop_loss=97.0, take_profit=120.0))
    b.fill_pending(_c(o=100.0))
    b.process_stops(_c(o=104.0, h=110.0, low=106.0, c=108.0))    # would ratchet if trailing
    assert b.positions()[0].stop_loss == pytest.approx(97.0)     # unchanged fixed stop
