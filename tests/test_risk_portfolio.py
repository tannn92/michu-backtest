"""Tests for live multi-model portfolio risk policy (hlbot/risk/portfolio.py)."""
from __future__ import annotations

import pytest

from hlbot.risk.portfolio import DisjointSymbolError, validate_disjoint_symbols


def test_disjoint_symbols_ok():
    models = [
        {"id": "a", "universe": ["BTC"]},
        {"id": "b", "universe": ["ETH"]},
    ]
    validate_disjoint_symbols(models)  # no raise


def test_overlap_rejected_with_detail():
    models = [
        {"id": "candle-majors", "universe": ["BTC", "ETH"]},
        {"id": "meanrev-eth", "universe": ["ETH"]},
    ]
    with pytest.raises(DisjointSymbolError) as exc:
        validate_disjoint_symbols(models)
    msg = str(exc.value)
    assert "ETH" in msg
    assert "candle-majors" in msg and "meanrev-eth" in msg
    assert "BTC" not in msg  # BTC is unique -> not a conflict


def test_three_models_one_shared_symbol():
    models = [
        {"id": "a", "universe": ["BTC"]},
        {"id": "b", "universe": ["BTC"]},
        {"id": "c", "universe": ["BTC"]},
    ]
    with pytest.raises(DisjointSymbolError) as exc:
        validate_disjoint_symbols(models)
    # all three claimants named for BTC
    for mid in ("a", "b", "c"):
        assert mid in str(exc.value)


def test_empty_and_single_model_ok():
    validate_disjoint_symbols([])
    validate_disjoint_symbols([{"id": "solo", "universe": ["BTC", "ETH", "SOL"]}])


def test_missing_universe_is_ignored():
    validate_disjoint_symbols([{"id": "x"}, {"id": "y", "universe": None}])


# --- PortfolioRiskManager (decision #018) ----------------------------------

import pandas as pd  # noqa: E402

from hlbot.core.types import Position, Side  # noqa: E402
from hlbot.risk.guardian import Guardian  # noqa: E402
from hlbot.risk.portfolio import PortfolioRiskManager  # noqa: E402


class _Ctx:
    def __init__(self, equity, prices, positions=None):
        self._eq = equity
        self._prices = prices
        self._pos = positions or {}

    def equity(self):
        return self._eq

    def position(self, sym):
        return self._pos.get(sym)

    def history(self, sym, lookback=None):
        p = self._prices.get(sym)
        if p is None:
            return pd.DataFrame(columns=["ts", "open", "high", "low", "close", "volume"])
        return pd.DataFrame([{"ts": 1, "open": p, "high": p, "low": p, "close": p, "volume": 1.0}])


def _pos(sym, side, qty, entry=100.0):
    return Position(symbol=sym, side=side, qty=qty, entry_price=entry, session_id="P")


def _prm(guardian=None, **kw):
    return PortfolioRiskManager(guardian or Guardian(200.0), "P", **kw)


def test_opens_dollar_neutral_pair_from_flat():
    rm = _prm()
    ctx = _Ctx(10_000.0, {"BTC": 100.0, "ETH": 50.0})
    orders = {o.symbol: o for o in rm.evaluate_portfolio({"BTC": 1.0, "ETH": -1.0}, ctx)}
    assert orders["BTC"].side is Side.LONG and orders["BTC"].qty == pytest.approx(100.0)
    assert orders["ETH"].side is Side.SHORT and orders["ETH"].qty == pytest.approx(200.0)
    assert all(o.reduce_only is False and o.session_id == "P" for o in orders.values())


def test_per_leg_leverage_cap():
    rm = _prm(max_leverage=2.0)
    ctx = _Ctx(10_000.0, {"BTC": 100.0})
    # weight 5 would want 500 units (50k notional); cap 2x = 20k -> 200 units
    o = rm.evaluate_portfolio({"BTC": 5.0}, ctx)[0]
    assert o.qty == pytest.approx(200.0)


def test_no_churn_when_at_target():
    rm = _prm()
    ctx = _Ctx(10_000.0, {"BTC": 100.0}, {"BTC": _pos("BTC", Side.LONG, 100.0)})
    assert rm.evaluate_portfolio({"BTC": 1.0}, ctx) == []  # already at target -> no order


def test_rebalance_adds_when_target_grows():
    rm = _prm(rebalance_tol_pct=20.0)
    ctx = _Ctx(10_000.0, {"BTC": 100.0}, {"BTC": _pos("BTC", Side.LONG, 100.0)})
    # target 2.0 -> 200 units; delta +100 (>20% band) -> add (open) 100
    orders = rm.evaluate_portfolio({"BTC": 2.0}, ctx)
    assert len(orders) == 1 and orders[0].side is Side.LONG
    assert orders[0].reduce_only is False and orders[0].qty == pytest.approx(100.0)


def test_reduce_only_when_target_shrinks():
    rm = _prm()
    ctx = _Ctx(10_000.0, {"BTC": 100.0}, {"BTC": _pos("BTC", Side.LONG, 100.0)})
    # target 0.5 -> 50 units; delta -50 same dir -> reduce_only SHORT 50
    orders = rm.evaluate_portfolio({"BTC": 0.5}, ctx)
    assert len(orders) == 1 and orders[0].reduce_only is True
    assert orders[0].side is Side.SHORT and orders[0].qty == pytest.approx(50.0)


def test_flip_closes_then_opens():
    rm = _prm()
    ctx = _Ctx(10_000.0, {"BTC": 100.0}, {"BTC": _pos("BTC", Side.LONG, 100.0)})
    orders = rm.evaluate_portfolio({"BTC": -1.0}, ctx)  # long -> short
    assert [o.reduce_only for o in orders] == [True, False]
    assert orders[0].side is Side.SHORT and orders[0].qty == pytest.approx(100.0)   # close long
    assert orders[1].side is Side.SHORT and orders[1].qty == pytest.approx(100.0)   # open short


def test_weight_zero_closes_position():
    rm = _prm()
    ctx = _Ctx(10_000.0, {"BTC": 100.0}, {"BTC": _pos("BTC", Side.LONG, 100.0)})
    orders = rm.evaluate_portfolio({"BTC": 0.0}, ctx)
    assert len(orders) == 1 and orders[0].reduce_only is True and orders[0].side is Side.SHORT


def test_halted_blocks_opens_but_allows_close():
    g = Guardian(200.0)
    from hlbot.core.types import PortfolioSnapshot
    g.evaluate(PortfolioSnapshot("P", realized_pnl=-250.0))  # halt
    rm = _prm(guardian=g)
    # flat + want open -> blocked
    ctx_open = _Ctx(10_000.0, {"BTC": 100.0})
    assert rm.evaluate_portfolio({"BTC": 1.0}, ctx_open) == []
    # holding + want flat -> close still emitted
    ctx_close = _Ctx(10_000.0, {"BTC": 100.0}, {"BTC": _pos("BTC", Side.LONG, 100.0)})
    out = rm.evaluate_portfolio({"BTC": 0.0}, ctx_close)
    assert len(out) == 1 and out[0].reduce_only is True


def test_skips_symbol_without_price():
    rm = _prm()
    ctx = _Ctx(10_000.0, {"BTC": 100.0})  # ETH has no history
    orders = rm.evaluate_portfolio({"BTC": 1.0, "ETH": -1.0}, ctx)
    assert {o.symbol for o in orders} == {"BTC"}
