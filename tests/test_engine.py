"""Tests for the event-driven Engine (hlbot.core.engine).

Exercises the per-candle sequencing (decisions.md FINAL §D), anti-look-ahead
fills, warm-up gating, and Guardian actuation, using the real SimBroker plus
tiny fakes for Strategy / Risk / Guardian / DataFeed.
"""
from __future__ import annotations

import pytest

from hlbot.brokers.sim import SimBroker
from hlbot.core.engine import Engine
from hlbot.core.strategy import Strategy
from hlbot.core.types import (
    Candle,
    GuardianAction,
    GuardianVerdict,
    Order,
    PortfolioSnapshot,
    Side,
    Signal,
)

SID = "S2"


def _feed(prices, symbol="BTC", start_ts=0, step=60_000):
    """Build a feed-like object from a list of (o,h,l,c) or scalar closes."""
    candles = []
    for i, p in enumerate(prices):
        if isinstance(p, tuple):
            o, h, low, c = p
        else:
            o = h = low = c = p
        candles.append(Candle(symbol, start_ts + i * step, "1m", o, h, low, c, 1.0))

    class _F:
        def stream(self):
            return iter(candles)

    return _F(), candles


class GoLongOnce(Strategy):
    """Emit a single LONG on the first eligible bar, then FLAT."""

    def __init__(self, warmup=0):
        self._warmup = warmup
        self._fired = False
        self.on_bar_calls = 0

    @property
    def warmup(self):
        return self._warmup

    def on_bar(self, candle, ctx):
        self.on_bar_calls += 1
        if not self._fired:
            self._fired = True
            return Signal(Side.LONG, 1.0, "test")
        return Signal(Side.FLAT)


class FixedRisk:
    """Turn a non-FLAT signal into a fixed-qty market order (stamps session_id)."""

    def __init__(self, qty=1.0, session_id=SID, halted_src=None):
        self.qty = qty
        self.session_id = session_id
        self.calls = 0

    def evaluate(self, signal, ctx):
        self.calls += 1
        if signal.side is Side.FLAT:
            return []
        return [Order(ctx.last_symbol, signal.side, self.qty, session_id=self.session_id)]


class NullGuardian:
    halted = False

    def evaluate(self, snapshot):
        return GuardianVerdict(0.0, False, ())


class LimitGuardian:
    """Breach + latch once session net PnL <= -limit (MTM-aware)."""

    def __init__(self, limit=200.0):
        self.limit = limit
        self._halted = False

    @property
    def halted(self):
        return self._halted

    def evaluate(self, snapshot: PortfolioSnapshot):
        loss = -snapshot.net_pnl
        if loss >= self.limit:
            self._halted = True
        if self._halted:
            return GuardianVerdict(
                max(loss, 0.0), True,
                (GuardianAction.CANCEL_SESSION, GuardianAction.CLOSE_SESSION, GuardianAction.SAFE_HALT),
            )
        return GuardianVerdict(max(loss, 0.0), False, ())


def _engine(strategy, risk, broker, guardian, feed):
    return Engine(
        strategy=strategy, risk=risk, broker=broker, guardian=guardian,
        feed=feed, session_id=SID, timeframe="1m",
    )


def test_order_fills_next_bar_open_not_same_bar():
    feed, _ = _feed([100.0, 110.0, 120.0])
    broker = SimBroker(starting_equity=10_000.0)
    eng = _engine(GoLongOnce(), FixedRisk(), broker, NullGuardian(), feed)
    eng.run()
    # signal fired on bar0 (price 100) -> fill at bar1 OPEN (110), not bar0.
    pos = broker.positions()
    assert len(pos) == 1
    assert pos[0].entry_price == 110.0


def test_warmup_gates_strategy_on_bar():
    feed, _ = _feed([100.0, 100.0, 100.0, 100.0])
    strat = GoLongOnce(warmup=3)
    risk = FixedRisk()
    eng = _engine(strat, risk, SimBroker(), NullGuardian(), feed)
    eng.run()
    # on_bar only invoked once history >= warmup (bars idx 2,3 -> 2 calls). Warmup bars
    # take NO trading action at all: risk is NOT consulted during warmup either.
    # (Old behavior consulted risk every bar to "manage exits" via a forced-FLAT signal
    # — but on a RESTORED position that flattened it on the resume warmup replay, the
    # PG-cutover incident 2026-07-03. Warmup is now pure priming; exits resume at the
    # live edge.)
    assert strat.on_bar_calls == 2
    assert risk.calls == 2


def test_equity_curve_one_point_per_timestamp():
    feed, candles = _feed([100.0, 101.0, 102.0])
    res = _engine(GoLongOnce(), FixedRisk(), SimBroker(), NullGuardian(), feed).run()
    assert len(res.equity_curve) == len(candles)


def test_result_reports_final_equity_and_trades():
    feed, _ = _feed([100.0, 100.0, 100.0])
    broker = SimBroker(starting_equity=5_000.0)
    res = _engine(GoLongOnce(), FixedRisk(), broker, NullGuardian(), feed).run()
    assert res.final_equity == broker.equity()
    assert res.timeframe == "1m"


def test_guardian_breach_closes_and_halts():
    # open long at bar1 open(100); price craters so MTM loss breaches the $200 cap.
    feed, _ = _feed([
        100.0,            # bar0: signal fires
        (100, 100, 100, 100),  # bar1: fill at open 100
        (100, 100, 50, 50),    # bar2: close 50 -> qty 5 => -250 unrealized
        (50, 50, 50, 50),      # bar3
    ])
    broker = SimBroker(starting_equity=10_000.0)
    guardian = LimitGuardian(limit=200.0)
    risk = FixedRisk(qty=5.0)
    res = _engine(GoLongOnce(), risk, broker, guardian, feed).run()
    assert guardian.halted is True
    assert res.halted is True
    # Guardian closed the session position.
    assert broker.positions(SID) == []


class RestingLimitRisk:
    """Emit one resting BUY limit (with SL) on the first bar, then nothing."""

    def __init__(self, limit, stop_loss, qty=1.0):
        self.limit = limit
        self.stop_loss = stop_loss
        self.qty = qty
        self._done = False

    def evaluate(self, signal, ctx):
        if self._done or signal.side is Side.FLAT:
            return []
        self._done = True
        return [Order(ctx.last_symbol, Side.LONG, self.qty, price=self.limit,
                      stop_loss=self.stop_loss, session_id=SID)]


def test_engine_fills_resting_limit_and_no_same_bar_stop():
    # bar0 emits a resting BUY limit @95 (SL 90). It must NOT fill at bar1 open;
    # it fills on the bar whose low touches 95, and its SL is not triggered that
    # same bar even though the low (94) is below the SL (90 is not, but verify no
    # same-bar exit by using a bar that touches 95 but stays above 90).
    feed, _ = _feed([
        100.0,                       # bar0: strategy LONG -> resting limit @95
        (100, 101, 99, 100),         # bar1: limit not touched (low 99)
        (98, 99, 95, 96),            # bar2: low==95 -> limit fills @95
        (96, 97, 90, 91),            # bar3: low 90 -> SL@90 fires now (not bar2)
    ])
    broker = SimBroker(starting_equity=10_000.0)
    risk = RestingLimitRisk(limit=95.0, stop_loss=90.0)
    eng = _engine(GoLongOnce(), risk, broker, NullGuardian(), feed)
    eng.run()
    # position opened at 95 on bar2 then stopped at 90 on bar3 -> flat, realized -5
    assert broker.positions() == []
    assert broker.realized_pnl == pytest.approx(-5.0)


def test_limit_good_bars_expires_unfilled_limit_after_one_bar():
    # maker-entry honesty (PM): a limit is valid for EXACTLY the next bar; if it
    # doesn't fill there it must NOT fill on a later bar (no stale late fills).
    feed, _ = _feed([
        100.0,                  # bar0 (ts0): emit resting BUY limit @95
        (100, 101, 98, 99),     # bar1 (ts60k): eligible bar, low 98 -> NOT touched
        (98, 99, 94, 95),       # bar2 (ts120k): low 94 touches 95 BUT order expired
    ])
    broker = SimBroker(starting_equity=10_000.0)
    risk = RestingLimitRisk(limit=95.0, stop_loss=90.0)
    eng = Engine(
        strategy=GoLongOnce(), risk=risk, broker=broker, guardian=NullGuardian(),
        feed=feed, session_id=SID, timeframe="1m", limit_good_bars=1,
    )
    eng.run()
    assert broker.positions() == []  # expired before bar2 could fill it


def test_limit_good_bars_still_fills_on_its_one_eligible_bar():
    feed, _ = _feed([
        100.0,                  # bar0: emit limit @95
        (98, 99, 94, 96),       # bar1: low 94 touches 95 -> fills (its one bar)
        (96, 97, 95, 96),
    ])
    broker = SimBroker(starting_equity=10_000.0)
    risk = RestingLimitRisk(limit=95.0, stop_loss=90.0)
    eng = Engine(
        strategy=GoLongOnce(), risk=risk, broker=broker, guardian=NullGuardian(),
        feed=feed, session_id=SID, timeframe="1m", limit_good_bars=1,
    )
    eng.run()
    assert len(broker.positions()) == 1
    assert broker.positions()[0].entry_price == pytest.approx(95.0)


def test_no_new_orders_after_halt():
    feed, _ = _feed([
        100.0,
        (100, 100, 100, 100),
        (100, 100, 10, 10),   # huge MTM loss -> breach
        (10, 10, 10, 10),
        (10, 10, 10, 10),
    ])
    broker = SimBroker(starting_equity=10_000.0)
    guardian = LimitGuardian(limit=200.0)

    class AlwaysLong(Strategy):
        def on_bar(self, candle, ctx):
            return Signal(Side.LONG)

    risk = FixedRisk(qty=5.0)
    _engine(AlwaysLong(), risk, broker, guardian, feed).run()
    # after halt the engine stops calling risk.evaluate -> no fresh opens
    assert broker.positions(SID) == []


# -- #029/#030 lifecycle entry-gate: INACTIVE model stops opening, keeps SL/TP -----

def test_accepting_entries_false_opens_no_new_position():
    from hlbot.brokers.sim import SimBroker
    from hlbot.core.engine import Engine

    class _GoLong:
        warmup = 0

        def on_bar(self, candle, ctx):
            return Signal(Side.LONG, 1.0)

    class _Risk:
        def evaluate(self, signal, ctx):
            if signal.side is Side.FLAT:
                return []
            return [Order(ctx.last_symbol, signal.side, 1.0, session_id="m")]

    class _NullG:
        halted = False

        def evaluate(self, snapshot):
            return GuardianVerdict(0.0, False, ())

    candles = [Candle("BTC", i * 60_000, "1m", 100.0, 100.0, 100.0, 100.0, 1.0) for i in range(3)]

    class _F:
        def stream(self):
            return iter(candles)

    eng = Engine(strategy=_GoLong(), risk=_Risk(), broker=SimBroker(starting_equity=10_000.0),
                 guardian=_NullG(), feed=_F(), session_id="m", timeframe="1m",
                 accepting_entries=False)
    eng.run()
    # gated => never opened a position
    assert not eng.broker.positions("m")
    assert eng.broker.equity() == 10_000.0
