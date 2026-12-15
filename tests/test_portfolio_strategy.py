"""Tests for the PortfolioStrategy ABC + PortfolioBarEngine (decision #018)."""
from __future__ import annotations

import pytest

from hlbot.brokers.sim import SimBroker
from hlbot.core.engine import PortfolioBarEngine
from hlbot.core.strategy import PortfolioStrategy
from hlbot.core.types import (
    Candle,
    GuardianVerdict,
    Order,
    PortfolioSnapshot,
    Side,
)


def test_portfolio_strategy_is_abstract():
    with pytest.raises(TypeError):
        PortfolioStrategy()  # type: ignore[abstract]


def _feed(rows):
    """rows: list of (ts, {symbol: close}); builds flat OHLC candles, ts-grouped."""
    candles = []
    for ts, prices in rows:
        for sym, c in sorted(prices.items()):
            candles.append(Candle(sym, ts, "1m", c, c, c, c, 1.0))

    class _F:
        def stream(self):
            return iter(candles)

    return _F()


class _LongShortPair(PortfolioStrategy):
    """Dollar-neutral: long BTC, short ETH once warm; counts decide() calls."""

    def __init__(self, warmup=1):
        self._warmup = warmup
        self.calls = 0

    @property
    def warmup(self):
        return self._warmup

    def decide(self, ctx):
        self.calls += 1
        if ctx.bar_count("BTC") < self._warmup:
            return {}
        return {"BTC": 1.0, "ETH": -1.0}


class _FakePortfolioRisk:
    """Turn weights into market orders, opening only when flat (test simplicity)."""

    def __init__(self, qty=1.0, session_id="P"):
        self.qty = qty
        self.session_id = session_id

    def evaluate_portfolio(self, weights, ctx):
        orders = []
        for sym, w in weights.items():
            if w == 0 or ctx.position(sym) is not None:
                continue
            side = Side.LONG if w > 0 else Side.SHORT
            orders.append(Order(sym, side, abs(w) * self.qty, session_id=self.session_id))
        return orders


class _NullGuardian:
    halted = False

    def evaluate(self, snapshot):
        return GuardianVerdict(0.0, False, ())


def _engine(strategy, risk, broker, guardian, feed):
    return PortfolioBarEngine(
        strategy=strategy, risk=risk, broker=broker, guardian=guardian,
        feed=feed, session_id="P", timeframe="1m",
    )


def test_decide_called_once_per_timestamp():
    strat = _LongShortPair()
    feed = _feed([
        (0, {"BTC": 100.0, "ETH": 50.0}),
        (60_000, {"BTC": 101.0, "ETH": 49.0}),
        (120_000, {"BTC": 102.0, "ETH": 48.0}),
    ])
    _engine(strat, _FakePortfolioRisk(), SimBroker(), _NullGuardian(), feed).run()
    assert strat.calls == 3  # once per ts, NOT once per candle (would be 6)


def test_portfolio_strategy_opens_dollar_neutral_pair():
    strat = _LongShortPair(warmup=1)
    broker = SimBroker(starting_equity=10_000.0)
    feed = _feed([
        (0, {"BTC": 100.0, "ETH": 50.0}),       # decide -> long BTC/short ETH (submit)
        (60_000, {"BTC": 100.0, "ETH": 50.0}),  # market fills at this bar's open
        (120_000, {"BTC": 100.0, "ETH": 50.0}),
    ])
    _engine(strat, _FakePortfolioRisk(), broker, _NullGuardian(), feed).run()
    pos = {p.symbol: p for p in broker.positions()}
    assert pos["BTC"].side is Side.LONG
    assert pos["ETH"].side is Side.SHORT


def test_portfolio_bar_engine_equity_one_point_per_ts():
    feed = _feed([
        (0, {"BTC": 100.0, "ETH": 50.0}),
        (60_000, {"BTC": 100.0, "ETH": 50.0}),
    ])
    res = _engine(_LongShortPair(), _FakePortfolioRisk(), SimBroker(), _NullGuardian(), feed).run()
    assert len(res.equity_curve) == 2  # 2 timestamps (not 4 candles)
    assert res.bars == 2


class _LimitGuardian:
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
        from hlbot.core.types import GuardianAction
        if self._halted:
            return GuardianVerdict(max(loss, 0.0), True,
                                   (GuardianAction.CANCEL_SESSION, GuardianAction.CLOSE_SESSION,
                                    GuardianAction.SAFE_HALT))
        return GuardianVerdict(max(loss, 0.0), False, ())


def test_portfolio_bar_engine_guardian_halts_and_closes():
    strat = _LongShortPair(warmup=1)
    broker = SimBroker(starting_equity=10_000.0)
    guardian = _LimitGuardian(limit=200.0)
    # long BTC qty50 / short ETH qty50; BTC craters -> big MTM loss -> breach
    feed = _feed([
        (0, {"BTC": 100.0, "ETH": 50.0}),
        (60_000, {"BTC": 100.0, "ETH": 50.0}),    # fills
        (120_000, {"BTC": 90.0, "ETH": 50.0}),    # BTC -10 * qty -> loss
    ])
    _engine(strat, _FakePortfolioRisk(qty=50.0), broker, guardian, feed).run()
    assert guardian.halted is True
    assert broker.positions("P") == []  # portfolio close on breach
