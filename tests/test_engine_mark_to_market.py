"""Guardian input under ``guardian.mark_to_market`` (Risk F1, overlay-live-runner).

The Guardian's loss check reads ``PortfolioSnapshot.realized_pnl``. By default the
engine back-solves that as *realized-only* (``net - unrealized``) — fine for scalps,
but a HOLD strategy (the SMA overlay holds for months) carries its drawdown almost
entirely as *unrealized*, so a realized-only Guardian sees ~0 loss and its
max-drawdown backstop never fires. When ``mark_to_market`` is set the engine must feed
the Guardian the full MTM net (``equity - starting``, incl. unrealized) so the backstop
fires on real drawdown. Default (unset) stays realized-only = byte-identical.
"""
from __future__ import annotations

import pytest

from hlbot.core.engine import Engine, PortfolioBarEngine


class _Pos:
    def __init__(self, unrealized: float):
        self.unrealized_pnl = unrealized
        self.symbol = "ETH"
        self.session_id = "S"


class _Broker:
    starting_equity = 10_000.0

    def __init__(self):
        self._equity = 10_000.0
        self._positions: tuple = ()

    def equity(self):
        return self._equity

    def positions(self, session_id=None):
        return self._positions


def _snapshot(engine_cls, mark_to_market):
    broker = _Broker()
    eng = engine_cls(
        strategy=None, risk=None, broker=broker, guardian=None, feed=None,
        session_id="S", mark_to_market=mark_to_market,
    )
    # Simulate a HOLD drawdown: equity 10000 -> 7000, entirely UNREALIZED (still holding).
    broker._equity = 7_000.0
    broker._positions = (_Pos(-3_000.0),)
    return eng._snapshot()


@pytest.mark.parametrize("cls", [Engine, PortfolioBarEngine])
def test_default_is_realized_only_byte_identical(cls):
    # net = -3000, unrealized = -3000 -> realized-only = 0 (Guardian sees no realized loss).
    assert _snapshot(cls, False).realized_pnl == 0.0


@pytest.mark.parametrize("cls", [Engine, PortfolioBarEngine])
def test_mark_to_market_feeds_full_net(cls):
    # mark_to_market -> Guardian sees the full MTM drawdown (-3000), so the backstop can fire.
    assert _snapshot(cls, True).realized_pnl == -3_000.0


# -- backtest parity: assemble path must thread the same flag (#001 backtest==live) -----

def test_backtest_config_parses_guardian_mark_to_market():
    from hlbot.backtest.runner import BacktestConfig
    assert BacktestConfig.from_app_config(
        {"guardian": {"mark_to_market": True}, "execution": {}}).mark_to_market is True
    # absent -> default off (byte-identical for every existing config/backtest)
    assert BacktestConfig.from_app_config({"execution": {}}).mark_to_market is False


@pytest.mark.parametrize("portfolio", [False, True])
def test_assemble_engine_threads_mark_to_market(portfolio):
    from hlbot.backtest.runner import BacktestConfig, assemble_engine
    _b, eng = assemble_engine(feed=None, strategy=None, risk=None, guardian=None,
                              config=BacktestConfig(mark_to_market=True), portfolio=portfolio)
    assert eng._mark_to_market is True
    _b0, eng0 = assemble_engine(feed=None, strategy=None, risk=None, guardian=None,
                                config=BacktestConfig(), portfolio=portfolio)
    assert eng0._mark_to_market is False
