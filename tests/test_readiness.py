"""Tests for the portfolio-readiness diagnostic (Core, PM req): why does a
PortfolioStrategy basket produce few trades? Quantifies warmup-gating (the
all-or-nothing basket gate at xs_momentum.py:41) + cross-section coverage."""
from __future__ import annotations

from hlbot.backtest.readiness import ReadinessReport, assess_portfolio_readiness
from hlbot.core.strategy import PortfolioStrategy
from hlbot.core.types import Candle


class _Strat(PortfolioStrategy):
    name = "t"

    @property
    def warmup(self) -> int:
        return 3

    def decide(self, ctx) -> dict:
        syms = ctx.symbols()
        if len(syms) < 2:
            return {}
        if any(ctx.bar_count(s) < self.warmup for s in syms):
            return {}  # whole-basket gate (mirrors xs_momentum)
        return {syms[0]: 0.5, syms[1]: -0.5}


class _Feed:
    def __init__(self, candles):
        self._c = candles

    def stream(self):
        yield from self._c


class _Risk:
    """One order per non-zero weight (mirrors PortfolioRiskManager surface)."""

    def evaluate_portfolio(self, weights, ctx):
        return [("order", s, w) for s, w in weights.items()]


def _c(ts, sym):
    return Candle(symbol=sym, ts=ts, timeframe="1m", open=100, high=101, low=99, close=100, volume=1.0)


def _short_eth_feed():
    # BTC has full history; ETH only lists at ts2 -> basket gated until ETH warms.
    return _Feed([
        _c(0, "BTC"),
        _c(1, "BTC"),
        _c(2, "BTC"), _c(2, "ETH"),
        _c(3, "BTC"), _c(3, "ETH"),
        _c(4, "BTC"), _c(4, "ETH"),
    ])


def test_readiness_quantifies_warmup_gate_and_coverage():
    rep = assess_portfolio_readiness(_Strat(), _Risk(), _short_eth_feed())
    assert isinstance(rep, ReadinessReport)
    assert rep.decide_calls == 5  # one per distinct ts (0..4)
    # ts0,ts1: only BTC present -> <2 symbols; ts2,ts3: ETH not warm -> gated
    assert rep.empty_reasons["lt2_symbols"] == 2
    assert rep.empty_reasons["warmup_gated"] == 2
    assert rep.nonempty_decides == 1  # only ts4 trades
    assert rep.total_orders == 2  # one per leg
    assert rep.bars_with_orders == 1
    assert rep.bars_per_symbol == {"BTC": 5, "ETH": 3}
    assert rep.warmup == 3


def test_readiness_rates():
    rep = assess_portfolio_readiness(_Strat(), _Risk(), _short_eth_feed())
    assert rep.nonempty_rate == 1 / 5
    assert rep.gated_rate == 2 / 5  # warmup-gated share


def test_readiness_no_risk_counts_decides_only():
    rep = assess_portfolio_readiness(_Strat(), None, _short_eth_feed())
    assert rep.nonempty_decides == 1
    assert rep.total_orders == 0  # no risk -> no order accounting
