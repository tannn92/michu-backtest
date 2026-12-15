"""Multi-model backtest orchestration (decision #017, TASK-016 — Core lead).

A **Model** is a fully-specified, independently-runnable trading unit (strategy +
timeframe + universe + params + its own equity allocation + its own Guardian
budget). This layer runs **N models, each fully isolated**, over the same history
and aggregates them into a portfolio view — without touching the Engine: a Model
is just a ``run_from_config`` call with its own config slice (decision #001, one
Engine code path).

Phase 1 — independent per-model backtest:
- ``ModelSpec`` parses a model block and overlays it onto the base app config.
- ``run_portfolio_backtest`` runs each model independently (own SimBroker / Engine
  / Guardian, ``session_id = model.id``, ``starting_equity = allocation_usd``) and
  builds a ts-aligned portfolio equity curve + a per-model comparison table.

Phase 2 — portfolio Guardian (decision #017, mandatory QA #014):
- ``CompositeGuardian`` halts a model if its own OR the shared portfolio Guardian
  trips. ``drive_portfolio`` runs all models on ONE k-way-merged bar loop and, after
  each bar, evaluates the portfolio Guardian on the aggregate snapshot (sum of
  per-model net, incl. unrealized MTM) — the $200 cap across ALL models; on breach
  it market-closes + cancels every model and the latch stops any reopen.
- ``run_portfolio_backtest_guarded`` / ``run_portfolio`` wire it from config.
  Live concurrent ``engine.process`` per model = Risk's live-runner reusing these.
"""
from __future__ import annotations

import copy
import heapq
from dataclasses import dataclass, field
from pathlib import Path

from hlbot.core.lifecycle import (
    DemotionAction,
    ModelStatus,
    evaluate_demotion,
    status_from_config,
)
from hlbot.core.types import PortfolioSnapshot

from .metrics import compute_metrics
from .runner import RunOutput, assemble_engine, assemble_from_config, run_from_config

__all__ = [
    "ModelSpec",
    "ModelResult",
    "PortfolioResult",
    "CompositeGuardian",
    "aggregate_equity",
    "run_portfolio_backtest",
    "run_portfolio_backtest_guarded",
    "parse_portfolio_config",
    "run_portfolio",
    "write_portfolio_report",
    "PortfolioRunner",
]


class CompositeGuardian:
    """A model's own Guardian OR a shared portfolio Guardian — halts if either trips.

    ``evaluate``/``allows_open`` concern the **model's own** budget (the engine and
    RiskManager only ever see this model's snapshot). The portfolio Guardian is
    evaluated separately by the driver on the *aggregate* snapshot; its latched halt
    is reflected through :attr:`halted` so the model stops opening once the portfolio
    $200 cap trips — even though this model's own budget is fine (decision #017).
    """

    def __init__(self, own, portfolio) -> None:
        self.own = own
        self.portfolio = portfolio

    @property
    def halted(self) -> bool:
        return self.own.halted or self.portfolio.halted

    def allows_open(self) -> bool:
        return not self.halted

    def evaluate(self, snapshot):
        return self.own.evaluate(snapshot)


@dataclass
class ModelSpec:
    id: str
    strategy: str
    timeframe: str = "1m"
    universe: list = field(default_factory=list)
    params: dict = field(default_factory=dict)
    allocation_usd: float = 10_000.0
    guardian_budget_usd: float = 200.0
    execution: dict = field(default_factory=dict)
    status: ModelStatus = ModelStatus.LIVE

    @classmethod
    def from_dict(cls, d: dict) -> "ModelSpec":
        # rr (#028/#029) is a strategy param; the config-store row may carry it
        # top-level for the UI — fold it into params so the strategy reads params.rr.
        params = dict(d.get("params", {}) or {})
        if "rr" in d and "rr" not in params:
            params["rr"] = d["rr"]
        # status (#030): explicit wins; else derive from enabled/gated/desired_status
        # (a persisted desired_status='inactive' survives restart).
        explicit = d.get("status")
        status = (
            ModelStatus(explicit) if explicit
            else status_from_config(
                enabled=d.get("enabled", True),
                gated=d.get("gated", True),
                desired_status=d.get("desired_status"),
            )
        )
        return cls(
            id=d["id"],
            strategy=d["strategy"],
            timeframe=d.get("timeframe", "1m"),
            universe=list(d.get("universe", [])),
            params=params,
            allocation_usd=float(d.get("allocation_usd", 10_000.0)),
            # Legacy field (owner directive 2026-07-02 removed the $200 cap; the guard
            # is now a max-drawdown % of allocation). Kept for spec compat; defaults to
            # the allocation, no clamp.
            guardian_budget_usd=float(
                d.get("guardian_budget_usd", d.get("allocation_usd", 10_000.0))
            ),
            execution=dict(d.get("execution", {}) or {}),
            status=status,
        )

    def to_run_config(self, base_app: dict) -> dict:
        """Overlay this model onto the base app config for ``run_from_config``.

        Keeps the base SSOT bits (data store, fees/slippage, risk defaults) and
        replaces universe / timeframe / strategy / Guardian budget; the model's
        ``execution`` block (e.g. ``limit_good_bars``, ``funding``) is merged on
        top of the base ``execution``. The base config is not mutated.
        """
        app = copy.deepcopy(base_app or {})
        app["universe"] = list(self.universe)
        app["timeframe"] = self.timeframe
        app["strategy"] = {"name": self.strategy, "params": dict(self.params)}
        guardian = dict(app.get("guardian", {}) or {})
        guardian["session_risk_budget_usd"] = self.guardian_budget_usd
        app["guardian"] = guardian
        execution = dict(app.get("execution", {}) or {})
        execution.update(self.execution or {})
        app["execution"] = execution
        return app


@dataclass
class ModelResult:
    spec: ModelSpec
    output: RunOutput


@dataclass
class PortfolioResult:
    models: list[ModelResult]
    portfolio_equity: list[tuple[int, float]] = field(default_factory=list)

    def comparison(self) -> list[dict]:
        """Per-model headline metrics for a side-by-side comparison table."""
        rows = []
        for m in self.models:
            mx = m.output.metrics
            rows.append({
                "id": m.spec.id,
                "strategy": m.spec.strategy,
                "timeframe": m.spec.timeframe,
                "allocation_usd": m.spec.allocation_usd,
                "final_equity": mx.final_equity,
                "total_return": mx.total_return,
                "profit_factor": mx.profit_factor,
                "max_drawdown": mx.max_drawdown,
                "num_trades": mx.num_trades,
                "halted": m.output.result.halted,
            })
        return rows


def aggregate_equity(
    curves: list[list[tuple[int, float]]], starting: list[float]
) -> list[tuple[int, float]]:
    """Sum per-model equity curves on the union of their timestamps.

    Models may run on different timeframes, so each curve is **forward-filled**
    onto the union timeline: at a given ts a model contributes its most recent
    equity sample at-or-before ts, or — before its first sample — its ``starting``
    allocation (idle capital still counts toward portfolio equity).
    """
    if not curves:
        return []
    all_ts = sorted({ts for c in curves for ts, _ in c})
    if not all_ts:
        return []
    idx = [0] * len(curves)
    last = list(starting)
    out: list[tuple[int, float]] = []
    for ts in all_ts:
        for i, c in enumerate(curves):
            while idx[i] < len(c) and c[idx[i]][0] <= ts:
                last[i] = c[idx[i]][1]
                idx[i] += 1
        out.append((ts, sum(last)))
    return out


def run_portfolio_backtest(
    portfolio_config: dict,
    base_app: dict,
    *,
    out_dir,
    source: str = "binance",
    start: int | None = None,
    end: int | None = None,
) -> PortfolioResult:
    """Run every model in ``portfolio_config['models']`` independently, then
    aggregate a ts-aligned portfolio equity curve.

    Each model is a self-contained ``run_from_config`` (own broker/engine/guardian,
    ``session_id = model.id``, ``starting_equity = allocation_usd``), so a model's
    result inside the portfolio is byte-identical to running it alone (isolation).
    """
    specs = [ModelSpec.from_dict(m) for m in portfolio_config.get("models", [])]
    out_dir = Path(out_dir)
    results: list[ModelResult] = []
    for spec in specs:
        out = run_from_config(
            spec.to_run_config(base_app),
            out_dir=out_dir / spec.id,
            session_id=spec.id,
            start=start,
            end=end,
            source=source,
            starting_equity=spec.allocation_usd,
            name=spec.id,
        )
        results.append(ModelResult(spec, out))

    portfolio_equity = aggregate_equity(
        [r.output.result.equity_curve for r in results],
        [s.allocation_usd for s in specs],
    )
    return PortfolioResult(models=results, portfolio_equity=portfolio_equity)


# -- Phase 2: synchronized run under a portfolio Guardian (#017, mandatory #014) --

@dataclass
class _BuiltModel:
    spec: ModelSpec
    engine: object
    broker: object
    feed: object
    # Mutable lifecycle state (#029/#030); seeded from spec.status. ``pending_demote``
    # marks a deferred demotion (over capacity but draining) finalized once flat.
    status: ModelStatus = None
    pending_demote: bool = False

    def __post_init__(self) -> None:
        if self.status is None:
            self.status = self.spec.status
        # an already-inactive model opens nothing from the first bar
        if self.status is ModelStatus.INACTIVE and self.engine is not None:
            self.engine.accepting_entries = False

    # Convenience accessors for the live-runner / dashboard (Risk owns UI shape):
    # each item exposes id + allocation + .engine (.broker/.guardian/.result/.session_id).
    @property
    def id(self) -> str:
        return self.spec.id

    @property
    def allocation_usd(self) -> float:
        return self.spec.allocation_usd


def _reject_portfolio_strategy(assembly, spec) -> None:
    """Fail loud: a multi-symbol PortfolioStrategy can't run inside the synchronized
    multi-model runner (its decide() is per-timestamp, but the runner steps the feed
    per-candle). Run such a strategy standalone (run_from_config / `hlbot backtest`),
    where run_from_config auto-selects the PortfolioBarEngine. (#018 caveat.)"""
    if getattr(assembly, "is_portfolio", False):
        raise NotImplementedError(
            f"PortfolioStrategy model {spec.id!r} is not supported inside a multi-model "
            f"portfolio runner (#018: per-candle step vs portfolio-bar per-ts). Run it "
            f"standalone via run_from_config / `hlbot backtest`."
        )


def _portfolio_snapshot(built: list[_BuiltModel], session_id: str) -> PortfolioSnapshot:
    """Aggregate session PnL across all models = sum(equity - starting). Fees +
    funding + unrealized are already folded into each broker's equity()."""
    net = sum(m.broker.equity() - m.broker.starting_equity for m in built)
    return PortfolioSnapshot(session_id=session_id, realized_pnl=net, positions=())


def drive_portfolio(
    built: list[_BuiltModel], portfolio_guardian, *, portfolio_session_id: str = "portfolio"
) -> dict:
    """Drive all models on ONE merged bar loop under a portfolio Guardian.

    Each model's engine runs per its own bars (k-way merged by ts; heterogeneous
    timeframes are fine). After every bar the portfolio Guardian is evaluated on the
    aggregate snapshot; the first time the **total** net-loss breaches the cap, every
    model's positions are market-closed and its pending/resting orders cancelled —
    and the latched portfolio halt (via CompositeGuardian) stops any model reopening.
    Returns the ts-aligned portfolio equity curve + whether the cap tripped.
    """
    def tagged(mi: int, model: _BuiltModel):
        for candle in model.feed.stream():
            yield (candle.ts, mi, candle)

    actuated = False
    for _ts, mi, candle in heapq.merge(*[tagged(mi, m) for mi, m in enumerate(built)]):
        built[mi].engine.process(candle)
        verdict = portfolio_guardian.evaluate(_portfolio_snapshot(built, portfolio_session_id))
        if verdict.breached and not actuated:
            actuated = True
            for m in built:
                m.broker.cancel_all(m.spec.id)
                m.broker.close_all(candle, m.spec.id)

    for m in built:  # finalize each engine's result like Engine.run() does
        r = m.engine.result
        r.final_equity = m.broker.equity()
        r.trade_pnls = list(getattr(m.broker, "closed_trade_pnls", []))
        r.halted = bool(m.engine.guardian.halted)

    portfolio_equity = aggregate_equity(
        [m.engine.result.equity_curve for m in built],
        [m.broker.starting_equity for m in built],
    )
    return {"portfolio_equity": portfolio_equity, "portfolio_halted": bool(portfolio_guardian.halted)}


def run_portfolio_backtest_guarded(
    portfolio_config: dict,
    base_app: dict,
    *,
    portfolio_budget_usd: float = 200.0,
    out_dir=None,
    source: str = "binance",
    start: int | None = None,
    end: int | None = None,
) -> PortfolioResult:
    """Honest portfolio backtest: N models on one synchronized loop under the
    portfolio Guardian (the path paper/live mirrors). Each model keeps its own
    isolated broker/engine + inner per-model Guardian. Owner directive 2026-07-02:
    the fixed $200 cap is gone; the guard is a max-drawdown rule — each model's inner
    Guardian caps drawdown at 100% of its allocation, and the outer portfolio Guardian
    caps drawdown at 100% of the TOTAL allocation (decision #017, revised)."""
    from hlbot.risk.guardian import Guardian

    specs = [ModelSpec.from_dict(m) for m in portfolio_config.get("models", [])]
    # Portfolio outer guard = 100% drawdown of total allocation (no book-wide blow-up).
    # ``portfolio_budget_usd`` is retained for signature compatibility but no longer a
    # fixed dollar cap; the total allocation is the drawdown base.
    total_alloc = sum(float(s.allocation_usd) for s in specs) or float(portfolio_budget_usd)
    portfolio_guardian = Guardian(starting_equity=total_alloc, max_drawdown_pct=1.0)

    built: list[_BuiltModel] = []
    for spec in specs:
        own = Guardian(starting_equity=float(spec.allocation_usd), max_drawdown_pct=1.0)
        composite = CompositeGuardian(own, portfolio_guardian)
        a = assemble_from_config(
            spec.to_run_config(base_app), session_id=spec.id, start=start, end=end,
            source=source, starting_equity=spec.allocation_usd, guardian=composite,
        )
        _reject_portfolio_strategy(a, spec)
        broker, engine = assemble_engine(
            feed=a.feed, strategy=a.strategy, risk=a.risk, guardian=a.guardian, config=a.config
        )
        built.append(_BuiltModel(spec=spec, engine=engine, broker=broker, feed=a.feed))

    driven = drive_portfolio(built, portfolio_guardian)

    results = []
    for m in built:
        equity_only = [eq for _, eq in m.engine.result.equity_curve]
        metrics = compute_metrics(equity_only, m.engine.result.trade_pnls, m.spec.timeframe)
        results.append(ModelResult(m.spec, RunOutput(result=m.engine.result, metrics=metrics, broker=m.broker)))

    return PortfolioResult(models=results, portfolio_equity=driven["portfolio_equity"])


def parse_portfolio_config(cfg: dict) -> tuple[dict, list[dict], float]:
    """Split a ``configs/portfolio.yaml`` dict into the parts the runner needs.

    Returns ``(base_app, models, portfolio_budget_usd)`` where ``base_app`` is the
    shared-defaults config every model inherits (everything except ``models`` and
    ``portfolio``), ``models`` is the per-model list, and the budget is the required
    ``portfolio.guardian_budget_usd`` (the $200 cap across all models).
    """
    base_app = {k: v for k, v in cfg.items() if k not in ("models", "portfolio")}
    models = list(cfg.get("models", []) or [])
    # Legacy fallback only (owner directive 2026-07-02 removed the fixed $200 cap; the
    # portfolio guard is now 100% drawdown of total allocation, computed in assemble_portfolio).
    budget = float((cfg.get("portfolio", {}) or {}).get("guardian_budget_usd", 10_000.0))
    return base_app, models, budget


def run_portfolio(
    cfg: dict, *, out_dir=None, source: str = "binance",
    start: int | None = None, end: int | None = None,
) -> PortfolioResult:
    """CLI-ready entry point: parse a full ``portfolio.yaml`` dict and run the
    guarded portfolio backtest (per-model isolated + the $200 portfolio Guardian)."""
    base_app, models, budget = parse_portfolio_config(cfg)
    return run_portfolio_backtest_guarded(
        {"models": models}, base_app, portfolio_budget_usd=budget,
        out_dir=out_dir, source=source, start=start, end=end,
    )


def write_portfolio_report(result: PortfolioResult, out_dir, name: str = "portfolio") -> dict:
    """Write a self-contained portfolio report: per-model comparison table + the
    aggregate portfolio equity sparkline + CSVs. Reuses ``report`` helpers."""
    from .report import _sparkline_svg, write_equity_csv

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    comp = result.comparison()
    cols = ["id", "strategy", "timeframe", "allocation_usd", "final_equity",
            "total_return", "profit_factor", "max_drawdown", "num_trades", "halted"]
    head = "".join(f"<th>{c}</th>" for c in cols)
    body = "".join(
        "<tr>" + "".join(f"<td>{r.get(c, '')}</td>" for c in cols) + "</tr>" for r in comp
    )
    spark = _sparkline_svg([eq for _, eq in result.portfolio_equity])
    final_total = result.portfolio_equity[-1][1] if result.portfolio_equity else 0.0
    start_total = result.portfolio_equity[0][1] if result.portfolio_equity else 0.0
    html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>michu portfolio report</title>
<style>
body{{font-family:system-ui,Arial,sans-serif;margin:2rem;color:#1f2328}}
table{{border-collapse:collapse;margin-bottom:1rem}}
td,th{{padding:.3rem .8rem;border-bottom:1px solid #eee;text-align:left}}
th{{color:#57606a}} h1{{font-size:1.2rem}}
</style></head><body>
<h1>michu — portfolio ({len(comp)} models)</h1>
<h2>Portfolio equity</h2>
{spark}
<p>start {start_total:.2f} → final {final_total:.2f}</p>
<h2>Per-model comparison</h2>
<table><tr>{head}</tr>{body}</table>
</body></html>
"""
    paths = {
        "html": out_dir / f"{name}.html",
        "equity_csv": out_dir / f"{name}_equity.csv",
    }
    paths["html"].write_text(html)
    write_equity_csv(paths["equity_csv"], result.portfolio_equity)
    return paths


class PortfolioRunner:
    """Live/backtest-shared multi-model orchestrator (decision #017, Risk shape).

    Owns the *orchestration* (route → per-model process → portfolio-Guardian eval →
    fan-out actuate); the caller owns the loop and the feed. The **same** :meth:`step`
    drives both a backtest (merged feed) and live (WS feed) → parity (#001). Live
    requires **disjoint symbols per model** (one symbol → exactly one model; Risk
    validates), so routing by symbol is unambiguous.
    """

    def __init__(self, models: list, portfolio_guardian, *, portfolio_session_id: str = "portfolio",
                 status_sink=None) -> None:
        self.models = models
        self.portfolio_guardian = portfolio_guardian
        self._sid = portfolio_session_id
        # Optional operational sink for per-model status changes (#030): when set,
        # ``write("status_change", row)`` persists demotions/desired_status (Data).
        # None => no emission (backtest stays deterministic/offline).
        self._status_sink = status_sink
        self._by_symbol: dict[str, list[int]] = {}
        for i, m in enumerate(models):
            for sym in m.spec.universe:
                self._by_symbol.setdefault(sym, []).append(i)
        self._actuated = False

    @property
    def halted(self) -> bool:
        return bool(self.portfolio_guardian.halted)

    def step(self, candle):
        """Process one candle through the model(s) trading its symbol, evaluate the
        portfolio Guardian on the aggregate snapshot, and on the first breach fan-out
        cancel_all + close_all to EVERY model (latched). Returns the GuardianVerdict."""
        for mi in self._by_symbol.get(candle.symbol, []):
            self.models[mi].engine.process(candle)
        self._apply_lifecycle(candle)
        verdict = self.portfolio_guardian.evaluate(_portfolio_snapshot(self.models, self._sid))
        if verdict.breached and not self._actuated:
            self._actuated = True
            for m in self.models:
                m.broker.cancel_all(m.spec.id)
                m.broker.close_all(candle, m.spec.id)
        return verdict

    def _apply_lifecycle(self, candle) -> None:
        """Per-model demotion lifecycle (#029/#030, mocha parity): a model whose
        cumulative net loss exceeds its capacity (allocation_usd) is demoted
        live->inactive. A LIVE model still holding positions DEFERs — it stops opening
        (entry-gate) but keeps its SL/TP and drains; the flip is finalized once flat.
        Distinct from the $200 session Guardian (scope #3)."""
        for m in self.models:
            if m.status is ModelStatus.INACTIVE:
                continue
            is_flat = not m.broker.positions(m.spec.id)
            if m.pending_demote:
                # committed demote (desired_status persisted) — finalize once drained
                if is_flat:
                    self._demote(m, candle.ts)
                continue
            scope = m.broker.equity() - m.broker.starting_equity
            action = evaluate_demotion(m.status, scope, m.spec.allocation_usd, is_flat)
            if action is DemotionAction.DEFER:
                m.pending_demote = True
                m.engine.accepting_entries = False  # stop opening while draining
                self._emit_status(m, m.status, ModelStatus.INACTIVE, candle.ts, desired=True)
            elif action is DemotionAction.DEMOTE_NOW:
                self._demote(m, candle.ts)

    def _demote(self, m, ts: int) -> None:
        old = m.status
        m.status = ModelStatus.INACTIVE
        m.pending_demote = False
        m.engine.accepting_entries = False
        self._emit_status(m, old, ModelStatus.INACTIVE, ts)

    def _emit_status(self, m, old, new, ts, *, desired: bool = False) -> None:
        if self._status_sink is None:
            return
        self._status_sink.write("status_change", {
            "model_id": m.spec.id, "old": old.value, "new": new.value,
            "actor": "auto", "ts": ts, "desired": desired,
        })

    def snapshot(self) -> dict:
        """Per-model breakdown for the dashboard Overview (Movers + Capacity/room).

        Core owns the source of truth for each model's session ``pnl`` (= equity -
        starting, already folding fees/funding/unrealized via the broker), its
        ``allocation_usd`` (= capacity) and its live lifecycle ``status``. ``room``
        (= max(0, capacity + pnl)) is the SAME quantity the #029 demotion decider
        trips on (loss >= capacity <=> room == 0), single-sourced here so the UI
        capacity bar and the demote threshold can never disagree.

        Deterministic + side-effect-free (no curve/wall-clock): the live wrapper
        (Risk's ``LivePortfolioRunner.snapshot``) folds ``models`` into the full
        dashboard state (equity curve, positions, trades); Data persists the shape.
        """
        models = []
        for m in self.models:
            equity = m.broker.equity()
            starting = m.broker.starting_equity
            pnl = equity - starting
            capacity = float(m.spec.allocation_usd)
            models.append({
                "model_id": m.spec.id,
                "status": m.status.value,
                "allocation_usd": capacity,
                "pnl": pnl,
                "room": max(0.0, capacity + pnl),
                "equity": equity,
                "starting_equity": starting,
                "realized_pnl": float(getattr(m.broker, "realized_pnl", 0.0)),
                "open_positions": len(m.broker.positions(m.spec.id)),
            })
        return {
            "session_id": self._sid,
            "halted": self.halted,
            "net_pnl": sum(r["pnl"] for r in models),
            "models": models,
        }

    def finalize(self) -> list:
        """Finalize each engine's result (like Engine.run) + return portfolio equity."""
        for m in self.models:
            r = m.engine.result
            r.final_equity = m.broker.equity()
            r.trade_pnls = list(getattr(m.broker, "closed_trade_pnls", []))
            r.halted = bool(m.engine.guardian.halted)
        return aggregate_equity(
            [m.engine.result.equity_curve for m in self.models],
            [m.broker.starting_equity for m in self.models],
        )

    @classmethod
    def from_config(
        cls, portfolio_config: dict, base_app: dict, *,
        portfolio_budget_usd: float = 200.0, broker_factory=None,
        source: str = "binance", start: int | None = None, end: int | None = None,
        status_sink=None,
    ) -> "PortfolioRunner":
        """Build a runner from config. ``broker_factory(model_spec) -> Broker`` lets
        the caller inject a PaperBroker / live broker per model (paper/live); when
        omitted each model gets a deterministic SimBroker (backtest). ``portfolio_config
        ['models']`` may come from ``configs/portfolio.yaml`` or Data's config-store
        loader (``load_model_specs``) — identical shape (#030). ``status_sink`` (live)
        persists per-model demotions/desired_status."""
        from hlbot.risk.guardian import Guardian

        specs = [ModelSpec.from_dict(m) for m in portfolio_config.get("models", [])]
        portfolio_guardian = Guardian(budget_usd=portfolio_budget_usd)
        models: list[_BuiltModel] = []
        for spec in specs:
            own = Guardian(budget_usd=spec.guardian_budget_usd)
            composite = CompositeGuardian(own, portfolio_guardian)
            a = assemble_from_config(
                spec.to_run_config(base_app), session_id=spec.id, start=start, end=end,
                source=source, starting_equity=spec.allocation_usd, guardian=composite,
            )
            _reject_portfolio_strategy(a, spec)
            inj = broker_factory(spec) if broker_factory is not None else None
            broker, engine = assemble_engine(
                feed=a.feed, strategy=a.strategy, risk=a.risk, guardian=a.guardian,
                config=a.config, broker=inj,
            )
            models.append(_BuiltModel(spec=spec, engine=engine, broker=broker, feed=a.feed))
        return cls(models, portfolio_guardian, status_sink=status_sink)
