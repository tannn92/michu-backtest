"""Tests for the multi-model backtest orchestration (decision #017, TASK-016).

Phase 1 (Core): ModelSpec + aggregate_equity + run_portfolio_backtest. Each model
runs as a fully independent backtest (own SimBroker/Engine/Guardian via the
QA-approved run_from_config), then a ts-aligned portfolio equity curve is summed.
"""
from __future__ import annotations

import pandas as pd
import pytest

from hlbot.backtest.multi_model import (
    ModelSpec,
    aggregate_equity,
    run_portfolio_backtest,
)
from hlbot.core.types import OHLCV_COLUMNS
from hlbot.data.store import ParquetStore

_STEP = 60_000


# -- ModelSpec -----------------------------------------------------------------

def test_model_spec_from_dict_defaults():
    s = ModelSpec.from_dict({"id": "m1", "strategy": "ema_rsi"})
    assert s.id == "m1"
    assert s.strategy == "ema_rsi"
    assert s.allocation_usd == 10_000.0
    assert s.guardian_budget_usd == 10_000.0  # legacy field defaults to allocation now
    assert s.universe == []


def test_model_spec_to_run_config_overlays_base():
    base = {
        "data": {"store": {"path": "data_store"}},
        "execution": {"fees": {"taker_bps": 4.5, "maker_bps": 1.5}, "slippage_bps": 2.0},
        "guardian": {"session_risk_budget_usd": 200.0},
    }
    spec = ModelSpec.from_dict({
        "id": "candle-majors", "strategy": "candlestick_reversal", "timeframe": "15m",
        "universe": ["BTC", "ETH"], "params": {"rr": 3.0},
        "allocation_usd": 5000, "guardian_budget_usd": 100,
        "execution": {"limit_good_bars": 1},
    })
    cfg = spec.to_run_config(base)
    assert cfg["universe"] == ["BTC", "ETH"]
    assert cfg["timeframe"] == "15m"
    assert cfg["strategy"] == {"name": "candlestick_reversal", "params": {"rr": 3.0}}
    assert cfg["guardian"]["session_risk_budget_usd"] == 100  # per-model budget
    # base fees/slippage preserved, model execution merged in
    assert cfg["execution"]["fees"]["maker_bps"] == 1.5
    assert cfg["execution"]["slippage_bps"] == 2.0
    assert cfg["execution"]["limit_good_bars"] == 1
    # base config not mutated
    assert "limit_good_bars" not in base["execution"]


# -- aggregate_equity (ts-aligned forward-fill sum) ----------------------------

def test_aggregate_equity_same_grid():
    a = [(0, 100.0), (60, 110.0), (120, 90.0)]
    b = [(0, 200.0), (60, 210.0), (120, 220.0)]
    out = aggregate_equity([a, b], [100.0, 200.0])
    assert out == [(0, 300.0), (60, 320.0), (120, 310.0)]


def test_aggregate_equity_different_timeframes_forward_fill():
    # model A on a 60-grid, model B on a 120-grid -> union {0,60,120}
    a = [(0, 100.0), (60, 105.0), (120, 108.0)]
    b = [(0, 200.0), (120, 190.0)]  # B has no point at 60 -> forward-fill 200
    out = aggregate_equity([a, b], [100.0, 200.0])
    assert out == [(0, 300.0), (60, 305.0), (120, 298.0)]


def test_aggregate_equity_uses_starting_before_first_point():
    a = [(60, 110.0)]            # A's first sample only at 60
    b = [(0, 200.0), (60, 205.0)]
    out = aggregate_equity([a, b], [100.0, 200.0])
    # at ts 0, A not started -> uses its starting 100
    assert out[0] == (0, 300.0)
    assert out[1] == (60, 315.0)


def test_aggregate_equity_empty():
    assert aggregate_equity([], []) == []


# -- run_portfolio_backtest (end-to-end over a real store) ---------------------

def _series(n):
    return [float(100 + i) if i < n // 2 else float(100 + (n - i)) for i in range(n)]


def _frame(prices, start_ts=0):
    rows = []
    for i, c in enumerate(prices):
        o = c - 0.2
        rows.append({"ts": start_ts + i * _STEP, "open": o, "high": max(o, c) + 0.5,
                     "low": min(o, c) - 0.5, "close": c, "volume": 1.0})
    return pd.DataFrame(rows, columns=OHLCV_COLUMNS)


@pytest.fixture
def store_root(tmp_path):
    store = ParquetStore(str(tmp_path / "data_store"))
    store.write("binance", "BTC", "1m", _frame(_series(120)))
    store.write("binance", "ETH", "1m", _frame([p * 30 for p in _series(120)]))
    return tmp_path


def _base(store_root):
    return {
        "data": {"store": {"path": str(store_root / "data_store")}},
        "execution": {"fees": {"taker_bps": 4.5, "maker_bps": 1.5}, "slippage_bps": 2.0},
        "guardian": {"session_risk_budget_usd": 200.0},
        "risk": {"risk_per_trade_pct": 1.5, "max_leverage": 5.0},
    }


def test_run_portfolio_backtest_independent_models(store_root):
    portfolio = {
        "models": [
            {"id": "ema-majors", "strategy": "ema_rsi", "timeframe": "1m",
             "universe": ["BTC", "ETH"], "allocation_usd": 5000},
            {"id": "ema-eth", "strategy": "ema_rsi", "timeframe": "1m",
             "universe": ["ETH"], "allocation_usd": 5000},
        ],
    }
    res = run_portfolio_backtest(
        portfolio, _base(store_root), out_dir=store_root / "rep", source="binance",
    )
    assert len(res.models) == 2
    # each model ran on its OWN broker (isolated state)
    brokers = [m.output.broker for m in res.models]
    assert brokers[0] is not brokers[1]
    assert brokers[0].starting_equity == 5000.0
    # portfolio equity is the ts-aligned sum; starts at total allocation 10000
    assert res.portfolio_equity
    assert res.portfolio_equity[0][1] == pytest.approx(10_000.0, abs=50.0)
    # comparison table has a row per model
    comp = res.comparison()
    assert {r["id"] for r in comp} == {"ema-majors", "ema-eth"}
    assert all("final_equity" in r and "profit_factor" in r for r in comp)


def test_portfolio_backtest_matches_independent_single_runs(store_root):
    """Isolation guarantee: a model inside the portfolio == that model run alone."""
    from hlbot.backtest.runner import run_from_config

    spec = {"id": "ema-eth", "strategy": "ema_rsi", "timeframe": "1m",
            "universe": ["ETH"], "allocation_usd": 5000}
    portfolio = {"models": [spec]}
    res = run_portfolio_backtest(portfolio, _base(store_root), out_dir=store_root / "p", source="binance")

    alone = run_from_config(
        ModelSpec.from_dict(spec).to_run_config(_base(store_root)),
        out_dir=store_root / "a", session_id="ema-eth", source="binance",
        starting_equity=5000.0, name="ema-eth",
    )
    assert res.models[0].output.result.equity_curve == alone.result.equity_curve
    assert res.models[0].output.result.final_equity == alone.result.final_equity


# -- Phase 2: portfolio Guardian (synchronized, mandatory #014) ----------------

from hlbot.backtest.multi_model import (  # noqa: E402
    CompositeGuardian,
    _BuiltModel,
    drive_portfolio,
    run_portfolio_backtest_guarded,
)
from hlbot.brokers.sim import SimBroker  # noqa: E402
from hlbot.core.engine import Engine  # noqa: E402
from hlbot.core.strategy import PortfolioStrategy, Strategy  # noqa: E402
from hlbot.core.types import Candle, Order, Side, Signal  # noqa: E402
from hlbot.risk.guardian import Guardian  # noqa: E402


class _GoLongOnce(Strategy):
    def __init__(self):
        self._fired = False

    def on_bar(self, candle, ctx):
        if not self._fired:
            self._fired = True
            return Signal(Side.LONG)
        return Signal(Side.FLAT)


class _FixedRisk:
    def __init__(self, qty, session_id):
        self.qty = qty
        self.session_id = session_id

    def evaluate(self, signal, ctx):
        if signal.side is Side.FLAT:
            return []
        return [Order(ctx.last_symbol, signal.side, self.qty, session_id=self.session_id)]


def _feed_obj(candles):
    class _F:
        def stream(self):
            return iter(candles)
    return _F()


def _losing_model(mid, portfolio_g, qty=10.0):
    # bar0 signal, bar1 fill @100, bar2 close 90 -> -10*qty unrealized
    candles = [
        Candle("BTC", 0, "1m", 100.0, 100.0, 100.0, 100.0, 1.0),
        Candle("BTC", 60_000, "1m", 100.0, 100.0, 100.0, 100.0, 1.0),
        Candle("BTC", 120_000, "1m", 100.0, 100.0, 90.0, 90.0, 1.0),
        Candle("BTC", 180_000, "1m", 90.0, 90.0, 90.0, 90.0, 1.0),
    ]
    broker = SimBroker(starting_equity=10_000.0)
    composite = CompositeGuardian(Guardian(budget_usd=100_000.0), portfolio_g)  # own won't trip
    engine = Engine(
        strategy=_GoLongOnce(), risk=_FixedRisk(qty, mid), broker=broker,
        guardian=composite, feed=_feed_obj(candles), session_id=mid, timeframe="1m",
    )
    spec = ModelSpec(id=mid, strategy="x", universe=["BTC"], allocation_usd=10_000.0)
    return _BuiltModel(spec=spec, engine=engine, broker=broker, feed=_feed_obj(candles))


def test_composite_guardian_halts_if_either_trips():
    own = Guardian(budget_usd=50.0)
    port = Guardian(budget_usd=200.0)
    c = CompositeGuardian(own, port)
    assert c.halted is False and c.allows_open() is True
    port._halted = True  # portfolio trips
    assert c.halted is True and c.allows_open() is False


def test_portfolio_guardian_halts_all_when_aggregate_breaches():
    # two models each lose $100 (qty10, 100->90) -> aggregate -$200 -> portfolio cap.
    portfolio_g = Guardian(budget_usd=200.0)
    built = [_losing_model("m1", portfolio_g), _losing_model("m2", portfolio_g)]
    out = drive_portfolio(built, portfolio_g)
    assert out["portfolio_halted"] is True
    # every model's positions were closed by the portfolio actuation
    for m in built:
        assert m.broker.positions() == []
        assert m.engine.result.halted is True


def test_portfolio_guardian_does_not_halt_below_cap():
    # one model loses only $100 -> aggregate -$100 < $200 -> no portfolio halt.
    portfolio_g = Guardian(budget_usd=200.0)
    built = [_losing_model("solo", portfolio_g)]
    out = drive_portfolio(built, portfolio_g)
    assert out["portfolio_halted"] is False
    assert len(built[0].broker.positions()) == 1  # still open


def test_run_portfolio_backtest_guarded_over_store(store_root):
    portfolio = {"models": [
        {"id": "a", "strategy": "ema_rsi", "timeframe": "1m", "universe": ["BTC"], "allocation_usd": 5000},
        {"id": "b", "strategy": "ema_rsi", "timeframe": "1m", "universe": ["ETH"], "allocation_usd": 5000},
    ]}
    res = run_portfolio_backtest_guarded(
        portfolio, _base(store_root), portfolio_budget_usd=200.0, source="binance",
    )
    assert len(res.models) == 2
    assert res.portfolio_equity
    assert res.portfolio_equity[0][1] == pytest.approx(10_000.0, abs=100.0)


# -- portfolio.yaml parsing (CLI entry) ----------------------------------------

def test_parse_portfolio_config_splits_base_models_budget():
    from hlbot.backtest.multi_model import parse_portfolio_config
    cfg = {
        "data": {"store": {"path": "data_store"}},
        "execution": {"fees": {"taker_bps": 4.5}},
        "models": [{"id": "a", "strategy": "ema_rsi"}],
        "portfolio": {"guardian_budget_usd": 200},
    }
    base, models, budget = parse_portfolio_config(cfg)
    assert "models" not in base and "portfolio" not in base
    assert base["execution"]["fees"]["taker_bps"] == 4.5
    assert [m["id"] for m in models] == ["a"]
    assert budget == 200.0


def test_parse_real_portfolio_yaml():
    import yaml
    from pathlib import Path as _P
    from hlbot.backtest.multi_model import parse_portfolio_config
    cfg = yaml.safe_load(_P("configs/portfolio.yaml").read_text())
    base, models, budget = parse_portfolio_config(cfg)
    assert budget == 10000.0  # legacy fallback value from portfolio.yaml (no $200 cap)
    assert len(models) >= 1
    assert "risk" in base and "execution" in base


def test_write_portfolio_report(store_root, tmp_path):
    from hlbot.backtest.multi_model import write_portfolio_report
    portfolio = {"models": [
        {"id": "a", "strategy": "ema_rsi", "timeframe": "1m", "universe": ["BTC"], "allocation_usd": 5000},
        {"id": "b", "strategy": "ema_rsi", "timeframe": "1m", "universe": ["ETH"], "allocation_usd": 5000},
    ]}
    res = run_portfolio_backtest_guarded(portfolio, _base(store_root), source="binance")
    paths = write_portfolio_report(res, tmp_path / "prep")
    assert paths["html"].exists() and paths["equity_csv"].exists()
    text = paths["html"].read_text()
    assert "portfolio" in text and "<svg" in text
    assert "a" in text and "b" in text  # both model ids in comparison table


# -- PortfolioRunner (live/backtest-shared, Risk shape) ------------------------

from hlbot.backtest.multi_model import PortfolioRunner  # noqa: E402


def _runner_model(mid, symbol, portfolio_g, qty=10.0):
    candles = [
        Candle(symbol, 0, "1m", 100.0, 100.0, 100.0, 100.0, 1.0),
        Candle(symbol, 60_000, "1m", 100.0, 100.0, 100.0, 100.0, 1.0),
        Candle(symbol, 120_000, "1m", 100.0, 100.0, 90.0, 90.0, 1.0),
    ]
    broker = SimBroker(starting_equity=10_000.0)
    composite = CompositeGuardian(Guardian(budget_usd=100_000.0), portfolio_g)
    engine = Engine(
        strategy=_GoLongOnce(), risk=_FixedRisk(qty, mid), broker=broker,
        guardian=composite, feed=_feed_obj([]), session_id=mid, timeframe="1m",
    )
    spec = ModelSpec(id=mid, strategy="x", universe=[symbol], allocation_usd=10_000.0)
    return _BuiltModel(spec=spec, engine=engine, broker=broker, feed=None), candles


def test_portfolio_runner_step_routes_by_symbol_and_halts_on_aggregate():
    # disjoint symbols (live requirement): BTC->m1, ETH->m2; each loses $100.
    pg = Guardian(budget_usd=200.0)
    m1, c1 = _runner_model("m1", "BTC", pg)
    m2, c2 = _runner_model("m2", "ETH", pg)
    runner = PortfolioRunner([m1, m2], pg)
    # interleave the two symbols' candles by ts (what a merged/live feed yields)
    merged = sorted(c1 + c2, key=lambda c: (c.ts, c.symbol))
    for candle in merged:
        runner.step(candle)
    assert runner.halted is True
    for m in (m1, m2):
        assert m.broker.positions() == []  # portfolio breach closed every model


def test_portfolio_runner_no_halt_below_cap():
    pg = Guardian(budget_usd=200.0)
    m1, c1 = _runner_model("solo", "BTC", pg)  # one model -$100 only
    runner = PortfolioRunner([m1], pg)
    for candle in c1:
        runner.step(candle)
    assert runner.halted is False
    assert len(m1.broker.positions()) == 1


def test_portfolio_runner_exposes_model_accessors():
    pg = Guardian(budget_usd=200.0)
    m1, _ = _runner_model("m1", "BTC", pg)
    runner = PortfolioRunner([m1], pg)
    item = runner.models[0]
    assert item.id == "m1"
    assert item.allocation_usd == 10_000.0
    assert item.engine.broker is item.broker          # engine exposes its broker
    assert item.engine.session_id == "m1"


def test_portfolio_runner_from_config_with_broker_factory(store_root):
    # broker_factory injects a custom broker per model (paper/live seam).
    made = []

    def factory(spec):
        b = SimBroker(starting_equity=spec.allocation_usd)
        made.append(spec.id)
        return b

    portfolio = {"models": [
        {"id": "a", "strategy": "ema_rsi", "timeframe": "1m", "universe": ["BTC"], "allocation_usd": 5000},
        {"id": "b", "strategy": "ema_rsi", "timeframe": "1m", "universe": ["ETH"], "allocation_usd": 5000},
    ]}
    runner = PortfolioRunner.from_config(
        portfolio, _base(store_root), portfolio_budget_usd=200.0,
        broker_factory=factory, source="binance",
    )
    assert made == ["a", "b"]  # factory called per model
    assert {m.id for m in runner.models} == {"a", "b"}
    assert runner.models[0].broker.starting_equity == 5000.0


# -- regression guard: assemble_from_config threads params into a PortfolioStrategy
# (SESSION-005 task 2 — PM-reported "params not threaded / constructor defaults".
# Verified NOT a code bug: config params reach the instance; the earlier "param
# no-op" was a short-window artifact (alts unlisted -> warmup-gated). This locks
# the correct behavior so a future regression in the build path fails loudly.)

def test_assemble_threads_params_into_portfolio_strategy(store_root):
    from hlbot.backtest.runner import assemble_from_config

    cfg = dict(_base(store_root))
    cfg["universe"] = ["BTC", "ETH"]
    cfg["timeframe"] = "1m"
    # non-default params (xs_momentum defaults: lookback=14, k=2, gross=1.0, crash_filter=True)
    cfg["strategy"] = {"name": "xs_momentum",
                       "params": {"lookback": 7, "k": 1, "gross": 2.0, "crash_filter": False}}

    a = assemble_from_config(cfg, session_id="x", source="binance", starting_equity=10_000.0)

    assert a.is_portfolio is True  # auto-detected PortfolioStrategy
    s = a.strategy
    assert (s.lookback, s.k, s.gross, s.crash_filter) == (7, 1, 2.0, False)


# -- #018 guard: PortfolioStrategy not supported in synchronized/live runner ----

class _FakePortStrat(PortfolioStrategy):
    name = "fake_ps"

    def decide(self, ctx):
        return {}


def test_guarded_portfolio_rejects_portfolio_strategy_model(store_root):
    from hlbot.strategies import REGISTRY
    REGISTRY["fake_ps"] = _FakePortStrat
    try:
        portfolio = {"models": [
            {"id": "ps", "strategy": "fake_ps", "timeframe": "1m", "universe": ["BTC"], "allocation_usd": 5000},
        ]}
        with pytest.raises(NotImplementedError):
            run_portfolio_backtest_guarded(portfolio, _base(store_root), source="binance")
    finally:
        REGISTRY.pop("fake_ps", None)


def test_portfolio_runner_from_config_rejects_portfolio_strategy_model(store_root):
    from hlbot.strategies import REGISTRY
    REGISTRY["fake_ps"] = _FakePortStrat
    try:
        portfolio = {"models": [
            {"id": "ps", "strategy": "fake_ps", "timeframe": "1m", "universe": ["BTC"], "allocation_usd": 5000},
        ]}
        with pytest.raises(NotImplementedError):
            PortfolioRunner.from_config(portfolio, _base(store_root), source="binance")
    finally:
        REGISTRY.pop("fake_ps", None)


# -- #029/#030 PortfolioRunner per-model demotion lifecycle --------------------

class _FakeSpec:
    def __init__(self, mid, capacity, status):
        self.id = mid
        self.universe = ["BTC"]
        self.allocation_usd = capacity
        self.status = status


class _FakeBroker:
    def __init__(self, equity, starting, open_positions):
        self._eq = equity
        self.starting_equity = starting
        self._open = open_positions

    def equity(self):
        return self._eq

    def positions(self, sid):
        return list(self._open)


class _FakeEngine:
    def __init__(self):
        self.accepting_entries = True


class _FakeModel:
    def __init__(self, mid, capacity, equity, starting, open_positions, status):
        from hlbot.backtest.multi_model import _BuiltModel  # reuse dataclass shape
        self.spec = _FakeSpec(mid, capacity, status)
        self.broker = _FakeBroker(equity, starting, open_positions)
        self.engine = _FakeEngine()
        self.status = status
        self.pending_demote = False
        _ = _BuiltModel  # ensure import path valid


class _RecSink:
    def __init__(self):
        self.rows = []

    def write(self, kind, row):
        self.rows.append((kind, row))


class _C:
    ts = 1_000


def _runner(models, sink=None):
    from hlbot.backtest.multi_model import PortfolioRunner

    class _NullPG:
        halted = False

        def evaluate(self, snap):
            from hlbot.core.types import GuardianVerdict
            return GuardianVerdict(0.0, False, ())

    return PortfolioRunner(models, _NullPG(), status_sink=sink)


def test_lifecycle_no_demotion_when_profitable():
    from hlbot.core.lifecycle import ModelStatus
    m = _FakeModel("m1", 200.0, 10_120.0, 10_000.0, ["BTC"], ModelStatus.LIVE)
    sink = _RecSink()
    _runner([m], sink)._apply_lifecycle(_C())
    assert m.status is ModelStatus.LIVE and not m.pending_demote
    assert m.engine.accepting_entries is True
    assert sink.rows == []


def test_lifecycle_defers_then_finalizes_when_flat():
    from hlbot.core.lifecycle import ModelStatus
    # loss 220 > capacity 200, still holding a position -> DEFER
    m = _FakeModel("m1", 200.0, 9_780.0, 10_000.0, ["BTC"], ModelStatus.LIVE)
    sink = _RecSink()
    r = _runner([m], sink)
    r._apply_lifecycle(_C())
    assert m.pending_demote is True
    assert m.status is ModelStatus.LIVE          # not flipped yet (draining)
    assert m.engine.accepting_entries is False   # entry-gate engaged
    assert sink.rows[-1][1]["desired"] is True and sink.rows[-1][1]["new"] == "inactive"
    # next bar: position drained to flat -> finalize the demote
    m.broker._open = []
    r._apply_lifecycle(_C())
    assert m.status is ModelStatus.INACTIVE and not m.pending_demote
    assert any(row["new"] == "inactive" and not row["desired"] for _, row in sink.rows)


def test_lifecycle_demotes_now_when_flat_over_cap():
    from hlbot.core.lifecycle import ModelStatus
    m = _FakeModel("m1", 200.0, 9_780.0, 10_000.0, [], ModelStatus.LIVE)  # flat
    sink = _RecSink()
    _runner([m], sink)._apply_lifecycle(_C())
    assert m.status is ModelStatus.INACTIVE
    assert m.engine.accepting_entries is False


# -- state.models[] snapshot (PM req: UI Overview Movers + Capacity/room) -------

def test_portfolio_runner_snapshot_per_model_breakdown():
    """``snapshot()`` exposes the per-model breakdown the dashboard Overview needs:
    Movers read ``pnl``; Capacity reads ``allocation_usd`` (capacity) + ``room``
    (= max(0, capacity + pnl) — the #029 demote threshold, single-sourced)."""
    from hlbot.core.lifecycle import ModelStatus
    # winner: +120 (flat); loser: -250 over its $200 capacity -> room floored to 0
    m1 = _FakeModel("m-btc", 200.0, 10_120.0, 10_000.0, [], ModelStatus.LIVE)
    m2 = _FakeModel("m-eth", 200.0, 9_750.0, 10_000.0, ["ETH"], ModelStatus.INACTIVE)
    snap = _runner([m1, m2]).snapshot()

    assert snap["session_id"] == "portfolio"
    assert snap["halted"] is False
    assert snap["net_pnl"] == pytest.approx(-130.0)  # +120 + (-250)
    assert isinstance(snap["models"], list) and len(snap["models"]) == 2
    by_id = {r["model_id"]: r for r in snap["models"]}

    win = by_id["m-btc"]
    assert win["status"] == "live"
    assert win["allocation_usd"] == pytest.approx(200.0)
    assert win["pnl"] == pytest.approx(120.0)
    assert win["room"] == pytest.approx(320.0)  # max(0, 200 + 120)
    assert win["open_positions"] == 0

    lose = by_id["m-eth"]
    assert lose["status"] == "inactive"
    assert lose["pnl"] == pytest.approx(-250.0)
    assert lose["room"] == pytest.approx(0.0)  # floored: loss exceeds capacity
    assert lose["open_positions"] == 1


# -- owner directive 2026-07-02: the $200 cap is REMOVED — no clamp anywhere --------

def test_modelspec_no_longer_clamps_guardian_budget():
    from hlbot.backtest.multi_model import ModelSpec
    # legacy field now passes through unclamped (it no longer drives the Guardian).
    assert ModelSpec.from_dict({"id": "m", "strategy": "ema_rsi",
                                "guardian_budget_usd": 500.0}).guardian_budget_usd == 500.0
    # default = the allocation (not an old $200 ceiling)
    assert ModelSpec.from_dict({"id": "m", "strategy": "ema_rsi",
                                "allocation_usd": 3_000.0}).guardian_budget_usd == 3_000.0


def test_parse_portfolio_config_no_clamp():
    from hlbot.backtest.multi_model import parse_portfolio_config
    _, _, budget = parse_portfolio_config({"models": [], "portfolio": {"guardian_budget_usd": 999.0}})
    assert budget == 999.0  # passthrough, no $200 clamp
