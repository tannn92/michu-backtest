"""QA mandatory (#014) for the multi-model PORTFOLIO Guardian (decision #017).

The $200 Session Risk Budget is a SINGLE cap on the *aggregate* of all models — a
per-model cap alone would let N models each lose ~$199 ($N*199 total) without ever
tripping. These tests pin the aggregate semantics QA required:

- the portfolio snapshot aggregates **unrealized** MTM (via each broker's equity()),
  so a mark-to-market drift across models trips the cap — not only realized losses;
- below the cap, no breach;
- the CompositeGuardian halts a model when EITHER its own or the portfolio cap trips.

Core's test_multi_model covers the end-to-end halt-all+close-all; this isolates the
aggregate/MTM safety core.
"""
from __future__ import annotations

from hlbot.backtest.multi_model import (
    CompositeGuardian,
    ModelSpec,
    _BuiltModel,
    _portfolio_snapshot,
)
from hlbot.brokers.sim import SimBroker
from hlbot.core.types import Candle, Order, Side
from hlbot.risk.guardian import Guardian


def _C(ts, px, sym="BTC"):
    return Candle(sym, ts, "1m", px, px, px, px, 1.0)


def _model_with_unrealized(symbol, entry, mark, qty):
    """A built model whose broker holds an open LONG marked to an unrealized loss."""
    b = SimBroker(starting_equity=10_000.0)
    b.submit(Order(symbol, Side.LONG, qty, session_id="m"))
    b.fill_pending(_C(0, entry, symbol))
    b.mark(_C(60_000, mark, symbol))                       # MTM, no realized trade
    return _BuiltModel(ModelSpec("m", "s"), None, b, None)


def test_portfolio_guardian_trips_on_aggregate_unrealized_mtm():
    # 2 models, each -$100 UNREALIZED (no realized PnL) -> aggregate -$200 -> breach.
    built = [
        _model_with_unrealized("BTC", 100.0, 90.0, 10.0),  # (90-100)*10 = -100
        _model_with_unrealized("ETH", 100.0, 90.0, 10.0),
    ]
    verdict = Guardian(200.0).evaluate(_portfolio_snapshot(built, "portfolio"))
    assert verdict.net_loss == 200.0
    assert verdict.breached is True            # MTM drift alone trips the portfolio cap


def test_portfolio_below_cap_does_not_breach():
    built = [
        _model_with_unrealized("BTC", 100.0, 95.0, 10.0),  # -50
        _model_with_unrealized("ETH", 100.0, 95.0, 10.0),  # -50  => aggregate -100
    ]
    verdict = Guardian(200.0).evaluate(_portfolio_snapshot(built, "portfolio"))
    assert verdict.net_loss == 100.0
    assert verdict.breached is False


def test_composite_guardian_halts_on_either_own_or_portfolio():
    own, portfolio = Guardian(200.0), Guardian(200.0)
    cg = CompositeGuardian(own, portfolio)
    assert cg.halted is False and cg.allows_open() is True

    # portfolio trips (own still fine) -> model must halt (no reopen)
    from hlbot.core.types import PortfolioSnapshot
    portfolio.evaluate(PortfolioSnapshot("portfolio", realized_pnl=-250.0))
    assert portfolio.halted is True
    assert cg.halted is True and cg.allows_open() is False
    # own remains un-breached: evaluate delegates to own only
    assert cg.evaluate(PortfolioSnapshot("m", realized_pnl=0.0)).breached is False
