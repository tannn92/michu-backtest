"""Tests for the backtest runner (hlbot.backtest.runner)."""
from __future__ import annotations

from pathlib import Path

import yaml

from hlbot.backtest.runner import (
    BacktestConfig,
    fills_to_rows,
    run_and_report,
    run_backtest,
    run_from_config,
)
from hlbot.core.strategy import Strategy
from hlbot.core.types import Candle, GuardianVerdict, Order, Side, Signal


def _feed(prices, symbol="BTC", step=60_000):
    candles = [
        Candle(symbol, i * step, "1m", p, p, p, p, 1.0) for i, p in enumerate(prices)
    ]

    class _F:
        def stream(self):
            return iter(candles)

    return _F()


class GoLongOnce(Strategy):
    def __init__(self):
        self._fired = False

    def on_bar(self, candle, ctx):
        if not self._fired:
            self._fired = True
            return Signal(Side.LONG, 1.0)
        return Signal(Side.FLAT)


class FixedRisk:
    def evaluate(self, signal, ctx):
        if signal.side is Side.FLAT:
            return []
        return [Order(ctx.last_symbol, signal.side, 1.0, session_id="backtest")]


class NullGuardian:
    halted = False

    def evaluate(self, snapshot):
        return GuardianVerdict(0.0, False, ())


def test_config_from_app_config_reads_fees_slippage():
    app = {
        "timeframe": "5m",
        "execution": {"fees": {"taker_bps": 4.5}, "slippage_bps": 2.0},
    }
    cfg = BacktestConfig.from_app_config(app, session_id="S2", starting_equity=5000.0)
    assert cfg.taker_bps == 4.5
    assert cfg.slippage_bps == 2.0
    assert cfg.timeframe == "5m"
    assert cfg.starting_equity == 5000.0
    assert cfg.session_id == "S2"


def test_config_from_real_default_yaml():
    app = yaml.safe_load(Path("configs/default.yaml").read_text())
    cfg = BacktestConfig.from_app_config(app)
    # mirrors configs/default.yaml execution block
    assert cfg.taker_bps == 4.5
    assert cfg.maker_bps == 1.5
    assert cfg.slippage_bps == 2.0
    assert cfg.timeframe == "1m"


def test_limit_good_bars_parsed_from_config():
    app = {"execution": {"limit_good_bars": 1}}
    assert BacktestConfig.from_app_config(app).limit_good_bars == 1
    assert BacktestConfig.from_app_config({}).limit_good_bars == 0  # default persist


def test_maker_bps_threaded_into_broker():
    app = {"execution": {"fees": {"taker_bps": 4.5, "maker_bps": 1.5}}}
    cfg = BacktestConfig.from_app_config(app)
    feed = _feed([100.0, 110.0])
    out = run_backtest(
        feed=feed, strategy=GoLongOnce(), risk=FixedRisk(),
        guardian=NullGuardian(), config=cfg,
    )
    assert out.broker.maker_bps == 1.5
    assert out.broker.taker_bps == 4.5


def test_run_backtest_produces_metrics():
    feed = _feed([100.0, 110.0, 120.0, 120.0])
    cfg = BacktestConfig(session_id="backtest", starting_equity=10_000.0)
    out = run_backtest(
        feed=feed, strategy=GoLongOnce(), risk=FixedRisk(),
        guardian=NullGuardian(), config=cfg,
    )
    # bought 1 BTC at bar1 open(110); marks up to 120 -> +10 unrealized
    assert out.metrics.final_equity == out.broker.equity()
    assert out.result.final_equity == out.broker.equity()
    assert len(out.result.equity_curve) == 4


def test_fees_reduce_equity():
    feed = _feed([100.0, 100.0, 100.0])
    cfg = BacktestConfig(starting_equity=10_000.0, taker_bps=4.5)
    out = run_backtest(
        feed=feed, strategy=GoLongOnce(), risk=FixedRisk(),
        guardian=NullGuardian(), config=cfg,
    )
    # one 1*100 fill -> fee 0.045 -> equity below start
    assert out.broker.equity() < 10_000.0


def test_run_and_report_writes_files(tmp_path):
    feed = _feed([100.0, 110.0, 120.0])
    cfg = BacktestConfig()
    out = run_and_report(
        feed=feed, strategy=GoLongOnce(), risk=FixedRisk(),
        guardian=NullGuardian(), config=cfg, out_dir=tmp_path, name="t",
    )
    assert out.report_paths["html"].exists()
    assert out.report_paths["equity_csv"].exists()
    assert out.report_paths["trades_csv"].exists()
    assert "michu" in out.report_paths["html"].read_text()


def test_run_from_config_assembles_and_runs_empty_store(tmp_path):
    """Wiring smoke: assemble Data feed + PM strategy + Risk manager/guardian +
    Core engine from config alone. Empty store -> 0 bars, but every import + API
    must line up and a report must be written (no network, no parquet data)."""
    store_dir = tmp_path / "data_store"
    store_dir.mkdir()
    config = {
        "universe": ["BTC", "ETH"],
        "timeframe": "1m",
        "data": {"store": {"path": str(store_dir)}},
        "guardian": {"session_risk_budget_usd": 200.0},
        "risk": {"risk_per_trade_pct": 1.5, "max_leverage": 5.0},
        "execution": {"fees": {"taker_bps": 4.5}, "slippage_bps": 2.0},
        "strategy": {"name": "ema_rsi", "params": {"ema_fast": 9, "ema_slow": 21}},
    }
    out = run_from_config(
        config, out_dir=tmp_path / "report", session_id="S2", name="cfg",
    )
    assert out.result.bars == 0  # empty store
    assert out.report_paths["html"].exists()
    assert out.broker.taker_bps == 4.5
    assert out.broker.slippage_bps == 2.0


def test_run_from_config_uses_default_yaml(tmp_path):
    app = yaml.safe_load(Path("configs/default.yaml").read_text())
    # redirect the store to an empty temp dir so it runs offline with 0 bars
    app.setdefault("data", {}).setdefault("store", {})["path"] = str(tmp_path / "ds")
    (tmp_path / "ds").mkdir()
    out = run_from_config(app, out_dir=tmp_path / "rep", name="def")
    assert out.report_paths["html"].exists()
    assert out.broker.taker_bps == 4.5


def test_report_extras_surface_guardian_and_costs():
    from hlbot.backtest.runner import build_report_extras
    feed = _feed([100.0, 110.0, 110.0])
    out = run_backtest(
        feed=feed, strategy=GoLongOnce(), risk=FixedRisk(),
        guardian=NullGuardian(), config=BacktestConfig(starting_equity=10_000.0),
    )
    extras = build_report_extras(out)
    assert extras["Guardian"] == "ok"  # NullGuardian never halts
    assert "Session net PnL" in extras
    assert "Fees paid" in extras and "Funding paid" in extras


class _ConstFunding:
    def funding_rate(self, symbol, ts):
        return 0.01  # 1%/hr


def test_funding_provider_threaded_into_broker():
    feed = _feed([100.0, 100.0, 100.0])  # 1m bars
    cfg = BacktestConfig(starting_equity=10_000.0, funding_provider=_ConstFunding())
    out = run_backtest(
        feed=feed, strategy=GoLongOnce(), risk=FixedRisk(),
        guardian=NullGuardian(), config=cfg,
    )
    # a long position accrues funding (>0 paid) -> equity dips below the no-fee start
    assert out.broker.funding_paid > 0.0
    assert out.broker.equity() < 10_000.0


def test_fills_to_rows_shape():
    feed = _feed([100.0, 110.0])
    cfg = BacktestConfig()
    out = run_backtest(
        feed=feed, strategy=GoLongOnce(), risk=FixedRisk(),
        guardian=NullGuardian(), config=cfg,
    )
    rows = fills_to_rows(out.result.fills)
    assert rows and set(rows[0]) >= {"ts", "symbol", "side", "qty", "price", "fee", "realized_pnl"}


# -- #025 backtest-run-summary outbox hook (optional, default-off) --------------

class _FakeOutbox:
    def __init__(self):
        self.rows = []

    def append(self, summary):
        self.rows.append(summary)


def test_run_from_config_no_outbox_by_default_is_unchanged(tmp_path):
    import yaml
    app = yaml.safe_load(Path("configs/default.yaml").read_text())
    app.setdefault("data", {}).setdefault("store", {})["path"] = str(tmp_path / "ds")
    (tmp_path / "ds").mkdir()
    out = run_from_config(app, out_dir=tmp_path / "rep", name="def")
    assert out.report_paths["html"].exists()  # default: no run_meta/outbox needed


def test_run_from_config_appends_run_summary_when_outbox_given(tmp_path):
    import yaml
    app = yaml.safe_load(Path("configs/default.yaml").read_text())
    app.setdefault("data", {}).setdefault("store", {})["path"] = str(tmp_path / "ds")
    (tmp_path / "ds").mkdir()
    app["strategy"] = {"name": "ema_rsi", "params": {"ema_fast": 9}}
    ob = _FakeOutbox()
    run_from_config(
        app, out_dir=tmp_path / "rep", session_id="S3", source="hyperliquid",
        name="def", run_outbox=ob,
        run_meta={"run_id": "r1", "started_at": 1000, "ended_at": 2000, "mode": "backtest"},
    )
    assert len(ob.rows) == 1
    s = ob.rows[0]
    assert s["run_id"] == "r1" and s["mode"] == "backtest" and s["session_id"] == "S3"
    assert s["strategy"] == "ema_rsi" and s["params"] == {"ema_fast": 9}
    assert s["source"] == "hyperliquid"
    assert s["started_at"] == 1000 and s["ended_at"] == 2000
    assert {"sharpe", "max_dd", "pf", "winrate"} <= set(s["metrics"])
    assert "final_equity" in s
