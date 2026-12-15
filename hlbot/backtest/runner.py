"""Backtest runner — wire feed + strategy + risk + guardian through the Engine,
compute metrics, and (optionally) write a report.

This is the integration seam the CLI (Risk) / PM use to run a strategy over BTC/ETH
history. It owns no trading logic of its own: it constructs the deterministic
``SimBroker`` from ``configs`` (the single source of truth for fees/slippage —
decision #013), drives the shared ``Engine`` (so the backtest path is identical to
live), then folds the run into ``Metrics`` and report files.

Concrete ``strategy`` (PM), ``risk`` (Risk), and ``guardian`` (Risk) are injected —
the runner never instantiates them, keeping ownership boundaries clean.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from hlbot.brokers.sim import SimBroker
from hlbot.core.engine import BacktestResult, Engine
from hlbot.core.types import Fill

from .metrics import Metrics, compute_metrics
from .report import write_report

__all__ = [
    "BacktestConfig",
    "RunOutput",
    "run_backtest",
    "run_and_report",
    "run_from_config",
    "fills_to_rows",
    "build_report_extras",
]

DEFAULT_STARTING_EQUITY = 10_000.0


@dataclass
class BacktestConfig:
    session_id: str = "backtest"
    starting_equity: float = DEFAULT_STARTING_EQUITY
    taker_bps: float = 0.0
    maker_bps: float = 0.0
    slippage_bps: float = 0.0
    timeframe: str = "1m"
    history_window: int = 1500
    limit_good_bars: int = 0  # resting-limit lifetime in bars (0 = persist; #016)
    # guardian.mark_to_market (Risk F1): feed the Guardian the full MTM net (incl.
    # unrealized) so a HOLD strategy's drawdown backstop fires; default off = realized-only
    # (byte-identical). Threaded here so backtest == live guardian input (#001).
    mark_to_market: bool = False
    # SL/TP exit fill model (live-execution-audit DEFECT 3): "trigger" (default, legacy —
    # fill AT the trigger, taker fee) | "market" (crossing order — trigger +- slippage,
    # taker fee). Threaded from ``execution.stop_fill`` so backtest and paper cost the
    # same exit (#001); flipping it re-bases every recorded backtest number.
    stop_fill: str = "trigger"
    # Optional ``funding_rate(symbol, ts)`` provider (Data); None => no funding
    # (MVP baseline). Set programmatically by run_from_config, not parsed from yaml.
    funding_provider: object | None = None

    @classmethod
    def from_app_config(
        cls,
        app: dict,
        *,
        session_id: str = "backtest",
        starting_equity: float = DEFAULT_STARTING_EQUITY,
    ) -> "BacktestConfig":
        """Build from a parsed ``configs/default.yaml`` dict (SSOT for fees/slippage)."""
        execution = (app or {}).get("execution", {}) or {}
        fees = execution.get("fees", {}) or {}
        return cls(
            session_id=session_id,
            starting_equity=starting_equity,
            taker_bps=float(fees.get("taker_bps", 0.0)),
            maker_bps=float(fees.get("maker_bps", 0.0)),
            slippage_bps=float(execution.get("slippage_bps", 0.0)),
            timeframe=str(app.get("timeframe", "1m")),
            limit_good_bars=int(execution.get("limit_good_bars", 0)),
            mark_to_market=bool((app.get("guardian", {}) or {}).get("mark_to_market", False)),
            stop_fill=str(execution.get("stop_fill", "trigger")),
        )


@dataclass
class RunOutput:
    result: BacktestResult
    metrics: Metrics
    broker: SimBroker
    report_paths: dict[str, Path] = field(default_factory=dict)


def fills_to_rows(fills: list[Fill]) -> list[dict]:
    """Flatten fills into report-friendly rows (generic dicts)."""
    return [
        {
            "ts": f.ts,
            "symbol": f.symbol,
            "side": f.side.value,
            "qty": f.qty,
            "price": round(f.price, 8),
            "fee": round(f.fee, 8),
            "reduce_only": f.reduce_only,
            "realized_pnl": round(f.realized_pnl, 8),
        }
        for f in fills
    ]


def assemble_engine(*, feed, strategy, risk, guardian, config: BacktestConfig, broker=None, portfolio=False):
    """Build a (broker, engine) pair from config without running it.

    ``broker`` may be injected (a PaperBroker / live broker for paper/live); when
    ``None`` a deterministic ``SimBroker`` is built from the config. ``portfolio=True``
    selects the ``PortfolioBarEngine`` (decision #018, multi-symbol strategy, decides
    once per timestamp) instead of the per-symbol ``Engine`` — same broker + Guardian.
    """
    if broker is None:
        broker = SimBroker(
            starting_equity=config.starting_equity,
            taker_bps=config.taker_bps,
            maker_bps=config.maker_bps,
            slippage_bps=config.slippage_bps,
            funding_provider=config.funding_provider,
            stop_fill=config.stop_fill,
        )
    engine_cls = Engine
    if portfolio:
        from hlbot.core.engine import PortfolioBarEngine
        engine_cls = PortfolioBarEngine
    engine = engine_cls(
        strategy=strategy, risk=risk, broker=broker, guardian=guardian, feed=feed,
        session_id=config.session_id, timeframe=config.timeframe,
        history_window=config.history_window, limit_good_bars=config.limit_good_bars,
        mark_to_market=config.mark_to_market,
    )
    return broker, engine


def run_backtest(*, feed, strategy, risk, guardian, config: BacktestConfig, portfolio=False) -> RunOutput:
    """Run one backtest and return the result + metrics (no files written)."""
    broker, engine = assemble_engine(
        feed=feed, strategy=strategy, risk=risk, guardian=guardian, config=config,
        portfolio=portfolio,
    )
    result = engine.run()
    equity_only = [eq for _, eq in result.equity_curve]
    metrics = compute_metrics(equity_only, result.trade_pnls, config.timeframe)
    return RunOutput(result=result, metrics=metrics, broker=broker)


def build_report_extras(
    out: RunOutput, *, trial_sharpes: list[float] | None = None,
    n_trials: int | None = None,
) -> dict:
    """Costs + per-symbol breakdown + research stats surfaced in the report's extras.

    Every run auto-includes PSR (P[true SR>0]); the Deflated Sharpe is added when
    ``trial_sharpes`` is passed (``n_trials`` = QA's per-strategy multiple-testing
    budget). Default (no trials) = PSR-only, so the path stays additive/offline."""
    from .report import research_stats

    broker = out.broker
    net_pnl = broker.equity() - getattr(broker, "starting_equity", 0.0)
    # getattr defaults keep this robust if a non-SimBroker is ever folded in here.
    extras = {
        "Guardian": "HALTED (SAFE-HALT, max-drawdown hit)" if out.result.halted else "ok",
        "Session net PnL": f"{net_pnl:.2f}",
        "Fees paid": f"{getattr(broker, 'fees_paid', 0.0):.2f}",
        "Funding paid": f"{getattr(broker, 'funding_paid', 0.0):.2f}",
    }
    per_symbol: dict[str, float] = {}
    for f in out.result.fills:
        per_symbol[f.symbol] = per_symbol.get(f.symbol, 0.0) + f.realized_pnl
    for symbol, pnl in sorted(per_symbol.items()):
        extras[f"Realized PnL ({symbol})"] = f"{pnl:.2f}"
    extras.update(research_stats(
        list(out.result.trade_pnls), trial_sharpes=trial_sharpes, n_trials=n_trials
    ))
    return extras


def run_and_report(
    *, feed, strategy, risk, guardian, config: BacktestConfig,
    out_dir, name: str = "backtest", portfolio=False,
) -> RunOutput:
    """Run a backtest and write html + equity.csv + trades.csv into ``out_dir``."""
    out = run_backtest(
        feed=feed, strategy=strategy, risk=risk, guardian=guardian, config=config,
        portfolio=portfolio,
    )
    out.report_paths = write_report(
        out_dir,
        out.metrics,
        out.result.equity_curve,
        fills_to_rows(out.result.fills),
        name=name,
        extras=build_report_extras(out),
    )
    return out


@dataclass
class Assembly:
    """Built (but not yet run) components for one config-driven backtest."""

    strategy: object
    feed: object
    risk: object
    guardian: object
    config: BacktestConfig
    is_portfolio: bool = False  # strategy is a PortfolioStrategy (#018)


def assemble_from_config(
    config: dict,
    *,
    session_id: str = "backtest",
    start: int | None = None,
    end: int | None = None,
    source: str = "binance",
    ingest: bool = False,
    starting_equity: float | None = None,
    funding_provider=None,
    guardian=None,
    **prep_kwargs,
) -> Assembly:
    """Assemble strategy + feed + risk + guardian + BacktestConfig from ``config``.

    The shared assembly behind ``run_from_config`` (which then runs + reports) and
    the multi-model runner (which drives several assemblies under one portfolio
    Guardian). Pass ``guardian=`` to inject a Guardian (e.g. a composite per-model
    + portfolio Guardian) instead of building one from ``guardian.session_risk_budget_usd``.
    """
    from hlbot.data.prep import prep_data
    from hlbot.risk.guardian import Guardian
    from hlbot.risk.manager import RiskManager
    from hlbot.strategies import REGISTRY, build_strategy

    strat_cfg = config.get("strategy", {}) or {}
    strat_name = strat_cfg.get("name", "ema_rsi")
    strat_params = strat_cfg.get("params", {}) or {}
    needs_funding = getattr(REGISTRY.get(strat_name), "needs_funding", False)

    # Resolve a funding provider when the strategy needs it OR config enables it.
    funding_cfg = (config.get("execution", {}) or {}).get("funding", {}) or {}
    want_funding = needs_funding or bool(funding_cfg.get("enabled"))
    provider = funding_provider  # explicit injection wins (offline / tests)
    if provider is None and want_funding:
        if start is None or end is None:
            raise ValueError(
                f"funding for strategy {strat_name!r} requires start+end (or pass "
                f"funding_provider=) to load funding"
            )
        from hlbot.data.funding import load_funding

        provider = load_funding(
            list(config.get("universe", [])), start, end,
            store_root=funding_cfg.get("store_root"),
        )

    # Inject the provider into the strategy only when it declares it needs one.
    if needs_funding:
        strategy = build_strategy(strat_name, funding_provider=provider, **strat_params)
    else:
        strategy = build_strategy(strat_name, **strat_params)

    # Pre-roll enough history before `start` so the strategy is warm at bar 0.
    warmup_bars = prep_kwargs.pop("warmup_bars", getattr(strategy, "warmup", 0))
    _store, feed = prep_data(
        config, start=start, end=end, source=source,
        warmup_bars=warmup_bars, ingest=ingest, **prep_kwargs,
    )

    equity = starting_equity
    if equity is None:
        equity = (config.get("backtest", {}) or {}).get(
            "starting_equity", DEFAULT_STARTING_EQUITY
        )

    if guardian is None:
        # Owner directive 2026-07-02: the fixed $200 session budget is REMOVED. The
        # only guard is a max-drawdown cap = ``max_drawdown_pct`` (default 100%) of
        # the model's starting equity — halt before equity can go negative (no blow-up).
        max_dd = (config.get("guardian", {}) or {}).get("max_drawdown_pct", 1.0)
        guardian = Guardian(starting_equity=float(equity), max_drawdown_pct=float(max_dd))

    # #018: a PortfolioStrategy (multi-symbol, emits weights) is sized by the
    # PortfolioRiskManager and run by the PortfolioBarEngine; a per-symbol Strategy
    # uses the per-symbol RiskManager + Engine. Auto-detected — no config flag.
    from hlbot.core.strategy import PortfolioStrategy
    is_portfolio = isinstance(strategy, PortfolioStrategy)
    if is_portfolio:
        from hlbot.risk.portfolio import PortfolioRiskManager
        risk = PortfolioRiskManager.from_config(config, guardian, session_id)
    else:
        risk = RiskManager.from_config(config, guardian, session_id)

    bt_config = BacktestConfig.from_app_config(
        config, session_id=session_id, starting_equity=equity
    )
    # SimBroker accrues funding whenever funding was requested (needs or enabled).
    bt_config.funding_provider = provider if want_funding else None

    return Assembly(
        strategy=strategy, feed=feed, risk=risk, guardian=guardian,
        config=bt_config, is_portfolio=is_portfolio,
    )


def run_from_config(
    config: dict,
    *,
    out_dir,
    session_id: str = "backtest",
    start: int | None = None,
    end: int | None = None,
    source: str = "binance",
    ingest: bool = False,
    starting_equity: float | None = None,
    funding_provider=None,
    name: str = "backtest",
    run_outbox=None,
    run_meta: dict | None = None,
    **prep_kwargs,
) -> RunOutput:
    """End-to-end deliverable seam: assemble every component from ``config`` and run.

    Thin wrapper over :func:`assemble_from_config` + :func:`run_and_report`. See
    that function for the funding seam (#015) and the config keys consumed.
    """
    a = assemble_from_config(
        config, session_id=session_id, start=start, end=end, source=source,
        ingest=ingest, starting_equity=starting_equity,
        funding_provider=funding_provider, **prep_kwargs,
    )
    out = run_and_report(
        feed=a.feed, strategy=a.strategy, risk=a.risk, guardian=a.guardian,
        config=a.config, out_dir=out_dir, name=name, portfolio=a.is_portfolio,
    )
    # #025: optionally append a run-summary to the operational outbox (local file;
    # a separate sync job pushes it to prod RDS so the dashboard shows backtests +
    # live). Default None => no write -> backtest stays deterministic/offline (#024).
    # Core has no wall-clock (#024), so run_id/timestamps come from the caller's
    # run_meta; the engine/metrics half is built here.
    if run_outbox is not None:
        run_outbox.append(_run_summary(config, source, session_id, out, run_meta or {}))
    return out


def _run_summary(config: dict, source: str, session_id: str, out: RunOutput, run_meta: dict) -> dict:
    """Build the backtest run-summary row for the operational outbox (#025)."""
    strat = config.get("strategy", {}) or {}
    m = out.metrics
    return {
        "run_id": run_meta.get("run_id"),
        "session_id": run_meta.get("session_id", session_id),
        "mode": run_meta.get("mode", "backtest"),
        "strategy": strat.get("name"),
        "params": dict(strat.get("params", {}) or {}),
        "source": source,
        "timeframe": config.get("timeframe"),
        "universe": list(config.get("universe", []) or []),
        "started_at": run_meta.get("started_at"),
        "ended_at": run_meta.get("ended_at"),
        "metrics": {
            "sharpe": m.sharpe,
            "max_dd": m.max_drawdown,
            "pf": m.profit_factor,
            "winrate": m.win_rate,
            "total_return": m.total_return,
            "num_trades": m.num_trades,
        },
        "final_equity": m.final_equity,
    }
