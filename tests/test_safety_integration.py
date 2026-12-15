"""QA safety integration — the REAL Guardian wired into the REAL Engine + SimBroker.

``test_engine.py`` exercises actuation against a *fake* ``LimitGuardian``; this
file closes that gap by driving the **actual** ``hlbot.risk.guardian.Guardian``
through the engine on a real ``SimBroker`` until a mark-to-market drawdown
crosses the $200 Session Risk Budget, then asserts the money-safety contract end
to end (decision #012, spec §4.2):

    breach -> engine cancels + market-closes the session book + SAFE-HALT latch
           -> no new exposure for the rest of the session.

Plus the broker-level ``session_id`` isolation invariants the Guardian relies on:
``close_all``/``cancel_all`` for one session must never touch another session's
(or an untagged) order/position.
"""
from __future__ import annotations

import pytest

from hlbot.brokers.sim import SimBroker
from hlbot.core.engine import Engine
from hlbot.core.strategy import Strategy
from hlbot.core.types import Candle, Order, Position, Side, Signal
from hlbot.risk.guardian import Guardian

SID = "SESSION-002"


# --------------------------------------------------------------- tiny real wiring
class _GoLongOnce(Strategy):
    """LONG on the first bar, FLAT forever after."""

    def __init__(self):
        self._fired = False

    def on_bar(self, candle, ctx):
        if not self._fired:
            self._fired = True
            return Signal(Side.LONG, 1.0, "open")
        return Signal(Side.FLAT)


class _AlwaysLong(Strategy):
    def on_bar(self, candle, ctx):
        return Signal(Side.LONG, 1.0, "always")


class _FixedRisk:
    """Size a non-FLAT signal into a fixed-qty market order tagged with SID."""

    def __init__(self, qty=5.0, session_id=SID):
        self.qty = qty
        self.session_id = session_id

    def evaluate(self, signal, ctx):
        if signal.side is Side.FLAT:
            return []
        return [Order(ctx.last_symbol, signal.side, self.qty, session_id=self.session_id)]


def _feed(prices, symbol="BTC", step=60_000):
    candles = []
    for i, p in enumerate(prices):
        o, h, low, c = p if isinstance(p, tuple) else (p, p, p, p)
        candles.append(_C(symbol, i * step, o, h, low, c))

    class _F:
        def stream(self):
            return iter(candles)

    return _F()


def _C(symbol, ts, o, h, low, c):
    from hlbot.core.types import Candle

    return Candle(symbol, ts, "1m", o, h, low, c, 1.0)


def _engine(strategy, risk, broker, guardian, feed):
    return Engine(
        strategy=strategy, risk=risk, broker=broker, guardian=guardian,
        feed=feed, session_id=SID, timeframe="1m",
    )


# ----------------------------------------------- real-Guardian end-to-end actuation
def test_real_guardian_closes_book_and_latches_on_mtm_breach():
    # LONG 5 @ open 100; price craters to 50 => unrealized (50-100)*5 = -250 < -$200.
    feed = _feed([
        100.0,                  # bar0: signal fires
        (100, 100, 100, 100),   # bar1: fill at open 100
        (100, 100, 50, 50),     # bar2: close 50 -> -250 MTM -> BREACH
        (50, 50, 50, 50),       # bar3: post-halt
        (50, 50, 50, 50),       # bar4: post-halt
    ])
    broker = SimBroker(starting_equity=10_000.0)
    guardian = Guardian(budget_usd=200.0)   # the REAL pure decider
    res = _engine(_GoLongOnce(), _FixedRisk(qty=5.0), broker, guardian, feed).run()

    assert guardian.halted is True            # latched by the real Guardian
    assert guardian.allows_open() is False
    assert res.halted is True
    assert broker.positions(SID) == []        # engine market-closed the session book
    # the booked loss reflects the close near -250 (no fees/slippage configured)
    assert broker.realized_pnl < -200.0


def test_real_guardian_no_breach_when_loss_stays_under_cap():
    # LONG 1 @ 100; worst MTM (close 90) = -10 -> never breaches.
    feed = _feed([
        100.0,
        (100, 100, 100, 100),
        (100, 100, 90, 95),
        (95, 95, 90, 92),
    ])
    broker = SimBroker(starting_equity=10_000.0)
    guardian = Guardian(budget_usd=200.0)
    res = _engine(_GoLongOnce(), _FixedRisk(qty=1.0), broker, guardian, feed).run()

    assert guardian.halted is False
    assert res.halted is False
    assert len(broker.positions(SID)) == 1    # position still open, untouched


def test_no_new_opens_after_real_guardian_halt():
    # Strategy wants to be long every bar; once halted the engine must stop opening.
    feed = _feed([
        100.0,
        (100, 100, 100, 100),
        (100, 100, 10, 10),     # -450 MTM -> breach
        (10, 10, 10, 10),
        (10, 10, 10, 10),
    ])
    broker = SimBroker(starting_equity=10_000.0)
    guardian = Guardian(budget_usd=200.0)
    _engine(_AlwaysLong(), _FixedRisk(qty=5.0), broker, guardian, feed).run()

    assert guardian.halted is True
    assert broker.positions(SID) == []        # stays flat — no re-open after halt


# ------------------------------------------------ session_id isolation (SimBroker)
def _open(broker, symbol, sid, price=100.0, qty=1.0):
    """Directly seat an open position tagged with ``sid`` (bypass the feed)."""
    broker._positions[symbol] = Position(
        symbol=symbol, side=Side.LONG, qty=qty, entry_price=price,
        mark_price=price, session_id=sid,
    )


def test_close_all_only_touches_target_session():
    broker = SimBroker(starting_equity=10_000.0)
    _open(broker, "BTC", SID)
    _open(broker, "ETH", "OTHER-SESSION")
    candle = _C("BTC", 0, 100, 100, 100, 100)
    broker.close_all(candle, SID)
    syms = {p.symbol for p in broker.positions()}
    assert "BTC" not in syms          # SID position closed
    assert "ETH" in syms              # other session untouched


def test_close_all_does_not_touch_untagged_position():
    broker = SimBroker(starting_equity=10_000.0)
    _open(broker, "BTC", SID)
    _open(broker, "ETH", None)        # untagged / pre-session / manual
    broker.close_all(_C("BTC", 0, 100, 100, 100, 100), SID)
    assert {p.symbol for p in broker.positions()} == {"ETH"}


def test_cancel_all_only_drops_target_session_pending():
    broker = SimBroker(starting_equity=10_000.0)
    broker.submit(Order("BTC", Side.LONG, 1.0, session_id=SID))
    broker.submit(Order("ETH", Side.LONG, 1.0, session_id="OTHER-SESSION"))
    broker.submit(Order("SOL", Side.LONG, 1.0, session_id=None))
    dropped = broker.cancel_all(SID)
    assert dropped == 1
    remaining = {o.session_id for o in broker._pending}
    assert remaining == {"OTHER-SESSION", None}


def test_positions_view_filters_by_session():
    broker = SimBroker(starting_equity=10_000.0)
    _open(broker, "BTC", SID)
    _open(broker, "ETH", "OTHER-SESSION")
    assert {p.symbol for p in broker.positions(SID)} == {"BTC"}
    assert {p.symbol for p in broker.positions("OTHER-SESSION")} == {"ETH"}
    assert len(broker.positions()) == 2   # unfiltered = all


# ---------------------------- multi-symbol Guardian emergency-close (Risk-found bug)
# Regression for the safety bug Risk filed + Core fixed (sim.py close_all, commit
# 1cee259): close_all must price each session position at ITS OWN mark, not the
# actuation candle's close — otherwise a foreign symbol books fabricated PnL.
def test_close_all_prices_each_symbol_at_its_own_mark():
    # Two flat-PnL positions in the same session at very different price scales.
    broker = SimBroker(starting_equity=10_000.0)
    _open(broker, "BTC", SID, price=100.0)       # mark = entry = 100 -> 0 PnL
    _open(broker, "ETH", SID, price=3000.0)      # mark = entry = 3000 -> 0 PnL
    # Guardian breach actuation passes the *current* (BTC) candle to close_all.
    broker.close_all(_C("BTC", 0, 100, 100, 100, 100), SID)
    # Both were exactly at entry, so emergency-close realizes ~0 — never the
    # fabricated -$2900 the bug booked by pricing ETH at BTC's 100.
    assert broker.realized_pnl == pytest.approx(0.0, abs=1.0)


def test_real_guardian_multi_symbol_close_does_not_fabricate_pnl():
    """End-to-end: BTC+ETH in one session, Guardian fires on the BTC bar; the ETH
    position must close at ITS own price, so net loss ≈ the breach, not inflated."""
    # BTC long sized so a moderate BTC drop alone breaches $200; ETH flat alongside.
    broker = SimBroker(starting_equity=10_000.0)
    # seat both positions directly (engine-equivalent), flat PnL at entry marks.
    _open(broker, "BTC", SID, price=100.0, qty=30.0)   # 30 * (drop) loss driver
    _open(broker, "ETH", SID, price=3000.0, qty=1.0)   # foreign, must stay ~flat
    guardian = Guardian(budget_usd=200.0)

    # BTC craters to 90 (-$300 on 30 qty); ETH unchanged at 3000.
    broker.mark(_C("BTC", 60_000, 90, 90, 90, 90))
    broker.mark(_C("ETH", 60_000, 3000, 3000, 3000, 3000))
    snap = _snapshot(broker)
    verdict = guardian.evaluate(snap)
    assert verdict.breached
    # actuate on the BTC candle (the one that tripped it)
    broker.cancel_all(SID)
    broker.close_all(_C("BTC", 120_000, 90, 90, 90, 90), SID)

    # ETH closed at ~3000 (its own mark), not ~90 -> only BTC's real ~-$300 booked.
    assert broker.realized_pnl == pytest.approx(-300.0, abs=5.0)
    assert broker.positions(SID) == []


def _snapshot(broker):
    from hlbot.core.types import PortfolioSnapshot
    positions = tuple(broker.positions(SID))
    unrealized = sum(p.unrealized_pnl for p in positions)
    net = broker.equity() - 10_000.0
    realized = net - unrealized
    return PortfolioSnapshot(SID, realized, positions)


# ------------------------------------- funding alone can trip the $200 cap (spec §4)
def test_funding_accrual_alone_breaches_guardian_and_halts():
    """Funding flows into equity, so the Guardian must see it: with a flat price
    (no price PnL) a long position bleeding funding must still trip the cap and
    halt. Guards that funding isn't a hole in the $200 budget."""
    from hlbot.data.funding import FlatFundingProvider

    # qty 5 @ 100 -> notional 500; rate 0.3/hr on 1h bars -> $150 funding/bar.
    broker = SimBroker(starting_equity=10_000.0, funding_provider=FlatFundingProvider(0.3))
    guardian = Guardian(budget_usd=200.0)

    def feed():
        # all flat at 100 over hourly bars; funding (not price) drives the loss.
        candles = [Candle("BTC", i * 3_600_000, "1h", 100, 100, 100, 100, 1.0) for i in range(6)]

        class _F:
            def stream(self):
                return iter(candles)
        return _F()

    eng = Engine(strategy=_GoLongOnce(), risk=_FixedRisk(qty=5.0), broker=broker,
                 guardian=guardian, feed=feed(), session_id=SID, timeframe="1h")
    res = eng.run()

    assert guardian.halted is True          # funding alone tripped the cap
    assert res.halted is True
    assert broker.positions(SID) == []      # engine emergency-closed the book
    assert broker.funding_paid > 200.0      # the loss was funding, not price
