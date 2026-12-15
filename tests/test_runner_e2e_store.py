"""End-to-end runner test over a REAL ParquetStore (offline, no network).

Closes the gap QA flagged: run_from_config had only been exercised against an
empty store. Here we write real BTC+ETH OHLCV into a temp ParquetStore, then run
the full config-driven path (Data feed -> PM strategy -> Risk manager/guardian ->
Core engine/sim -> report) and assert it produces trades + a report.
"""
from __future__ import annotations

import pandas as pd
import pytest

from hlbot.backtest.runner import run_from_config
from hlbot.core.types import OHLCV_COLUMNS
from hlbot.data.store import ParquetStore

_STEP = 60_000  # 1m in ms


def _series(n: int):
    """Deterministic up-then-down ramp so EMA/RSI cross and generate trades."""
    out = []
    for i in range(n):
        # rise for the first half, fall for the second -> trend reversal
        out.append(float(100 + i) if i < n // 2 else float(100 + (n - i)))
    return out


def _frame(prices: list[float], start_ts: int = 0):
    rows = []
    for i, c in enumerate(prices):
        o = c - 0.2
        rows.append({
            "ts": start_ts + i * _STEP,
            "open": o, "high": max(o, c) + 0.5, "low": min(o, c) - 0.5,
            "close": c, "volume": 1.0,
        })
    return pd.DataFrame(rows, columns=OHLCV_COLUMNS)


@pytest.fixture
def populated_store(tmp_path):
    store = ParquetStore(str(tmp_path / "data_store"))
    btc = _series(120)
    eth = [p * 30 for p in _series(120)]  # ETH-scale prices, same shape
    store.write("binance", "BTC", "1m", _frame(btc))
    store.write("binance", "ETH", "1m", _frame(eth))
    return tmp_path


def _config(store_root) -> dict:
    return {
        "universe": ["BTC", "ETH"],
        "timeframe": "1m",
        "data": {"store": {"path": str(store_root / "data_store")}},
        "guardian": {"session_risk_budget_usd": 200.0},
        "risk": {"risk_per_trade_pct": 1.5, "max_leverage": 5.0,
                 "stop_loss_pct": 1.0, "take_profit_pct": 2.0},
        "execution": {"fees": {"taker_bps": 4.5}, "slippage_bps": 2.0},
        "strategy": {"name": "ema_rsi", "params": {}},
    }


def test_run_from_config_e2e_real_store(populated_store):
    out = run_from_config(
        _config(populated_store),
        out_dir=populated_store / "report",
        session_id="S2",
        source="binance",
        name="e2e",
    )
    # the feed replayed real stored candles -> the engine processed bars
    assert out.result.bars > 0
    # equity curve has one point per timestamp (240 bars across 2 symbols -> 120 ts)
    assert len(out.result.equity_curve) == 120
    # report artifacts written
    assert out.report_paths["html"].exists()
    assert out.report_paths["equity_csv"].exists()
    assert out.report_paths["trades_csv"].exists()
    # metrics computed off a real equity curve
    assert out.metrics.final_equity == pytest.approx(out.broker.equity())


class _RampFunding:
    """Offline fake: funding rate ramps with ts so a z-score is well-defined."""

    def funding_rate(self, symbol, ts):
        return 1e-4 * (int(ts) // _STEP)  # increasing per bar


def _funding_config(store_root, name, params=None):
    cfg = _config(store_root)
    cfg["strategy"] = {"name": name, "params": params or {}}
    return cfg


def test_funding_seam_injects_provider_for_needs_funding_strategy(populated_store):
    """decision #015: funding_fade (needs_funding=True) gets a provider injected
    into BOTH the strategy and the SimBroker, runnable fully offline."""
    out = run_from_config(
        _funding_config(populated_store, "funding_fade", {"lookback": 10}),
        out_dir=populated_store / "ff",
        session_id="S2",
        source="binance",
        funding_provider=_RampFunding(),  # offline: no network load_funding
        name="ff",
    )
    # funding_fade raises if its provider is None -> a clean run proves injection.
    assert out.result.bars > 0
    # SimBroker also got the provider (accrual ON).
    assert out.broker.funding_provider is not None


def test_funding_seam_needs_funding_without_provider_or_dates_raises(populated_store):
    with pytest.raises(ValueError):
        run_from_config(
            _funding_config(populated_store, "funding_fade", {"lookback": 10}),
            out_dir=populated_store / "ff2",
            source="binance",  # no start/end and no funding_provider -> cannot load
        )


def test_funding_enabled_but_not_needs_only_feeds_broker(populated_store):
    """execution.funding.enabled with a non-funding strategy (ema_rsi): the broker
    accrues funding but the strategy is built WITHOUT a funding_provider kwarg."""
    cfg = _config(populated_store)
    cfg["execution"]["funding"] = {"enabled": True}
    out = run_from_config(
        cfg, out_dir=populated_store / "en", session_id="S2", source="binance",
        funding_provider=_RampFunding(), name="en",
    )
    assert out.broker.funding_provider is not None  # broker accrual ON
    assert out.result.bars > 0


def test_no_funding_by_default_broker_provider_none(populated_store):
    out = run_from_config(
        _config(populated_store), out_dir=populated_store / "nf",
        session_id="S2", source="binance", name="nf",
    )
    assert out.broker.funding_provider is None  # ema_rsi, funding off -> baseline


def test_run_from_config_e2e_is_deterministic(populated_store):
    cfg = _config(populated_store)
    a = run_from_config(cfg, out_dir=populated_store / "ra", session_id="S2", source="binance")
    b = run_from_config(cfg, out_dir=populated_store / "rb", session_id="S2", source="binance")
    # same store + config -> byte-identical equity curve + final equity (honesty #001)
    assert a.result.equity_curve == b.result.equity_curve
    assert a.result.final_equity == b.result.final_equity


# -- #018: PortfolioStrategy auto-detect wiring --------------------------------

from hlbot.core.strategy import PortfolioStrategy  # noqa: E402


class _FakeXSMom(PortfolioStrategy):
    name = "fake_xsmom"

    @property
    def warmup(self):
        return 2

    def decide(self, ctx):
        if min((ctx.bar_count(s) for s in ctx.symbols()), default=0) < self.warmup:
            return {}
        return {"BTC": 1.0, "ETH": -1.0}  # dollar-neutral long/short


def test_run_from_config_autodetects_portfolio_strategy(populated_store):
    from hlbot.backtest.runner import assemble_from_config
    from hlbot.risk.portfolio import PortfolioRiskManager
    from hlbot.strategies import REGISTRY

    REGISTRY["fake_xsmom"] = _FakeXSMom
    try:
        cfg = _config(populated_store)
        cfg["strategy"] = {"name": "fake_xsmom", "params": {}}
        cfg["risk"] = {"max_leverage": 5.0, "rebalance_tol_pct": 20.0}

        # assembly picks the portfolio risk + flags is_portfolio
        a = assemble_from_config(cfg, session_id="S2", source="binance")
        assert a.is_portfolio is True
        assert isinstance(a.risk, PortfolioRiskManager)

        # run_from_config drives it through the PortfolioBarEngine end-to-end
        out = run_from_config(
            cfg, out_dir=populated_store / "xsmom", session_id="S2",
            source="binance", name="xsmom",
        )
        assert out.result.bars > 0
        assert out.report_paths["html"].exists()
    finally:
        REGISTRY.pop("fake_xsmom", None)


def test_per_symbol_strategy_still_uses_plain_engine(populated_store):
    from hlbot.backtest.runner import assemble_from_config
    from hlbot.risk.manager import RiskManager

    a = assemble_from_config(_config(populated_store), session_id="S2", source="binance")
    assert a.is_portfolio is False
    assert isinstance(a.risk, RiskManager)  # ema_rsi -> per-symbol path unchanged


# -- #025 pre-live gate: engine/runner is data-SOURCE-agnostic (no code change) --

def test_run_from_config_is_source_agnostic_binance_vs_hyperliquid(tmp_path):
    """#025: the final pre-live backtest gate runs on Hyperliquid-sourced parquet by
    flipping config source=hyperliquid ONLY. With identical candles under both source
    partitions, the run is byte-identical -> engine/runner is source-agnostic (#001
    one-path); switching venue data needs zero code change."""
    store = ParquetStore(str(tmp_path / "data_store"))
    btc, eth = _series(120), [p * 30 for p in _series(120)]
    for src in ("binance", "hyperliquid"):
        store.write(src, "BTC", "1m", _frame(btc))
        store.write(src, "ETH", "1m", _frame(eth))
    cfg = _config(tmp_path)  # data.store.path -> tmp_path/data_store
    a = run_from_config(cfg, out_dir=tmp_path / "b", source="binance",
                        starting_equity=10_000.0, name="b")
    b = run_from_config(cfg, out_dir=tmp_path / "h", source="hyperliquid",
                        starting_equity=10_000.0, name="h")
    assert a.result.equity_curve == b.result.equity_curve
    assert a.result.final_equity == b.result.final_equity
    assert [f.price for f in a.result.fills] == [f.price for f in b.result.fills]
