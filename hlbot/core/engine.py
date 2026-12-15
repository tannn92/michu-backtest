"""Event-driven Engine — the single code path shared by backtest and live.

Per candle ``C`` the engine runs the sequence agreed in decisions.md (FINAL §D),
which is what makes a backtest honest (decision #001 — backtest == live):

    (1) append C to the rolling history (Context)
    (1b) broker.fill_pending(C) — orders queued on the *previous* bar fill at C.open
         (anti-look-ahead: a decision on bar t can only transact at t+1's open)
    (2) broker.process_stops(C) — intrabar SL/TP off high/low (SL first); then
        broker.mark(C) — mark survivors to C.close
    (3) guardian.evaluate(snapshot) POST-MTM — if breached, the ENGINE actuates
        cancel_all + close_all (by session_id) + SAFE-HALT (decision #012)
    (4) strategy.on_bar(C, ctx) — pure signal (FLAT while warming up)
    (5) risk.evaluate(signal, ctx) -> orders (stamps session_id, gates on guardian)
    (6) broker.submit(order) — queued, fills at C+1's open

``run()`` drives the whole backtest feed; ``process(candle)`` handles one bar so a
live runner can reuse the exact same logic per WS candle.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from hlbot.core.events import (
    EquitySnapshot,
    FillEvent,
    GuardianEvent,
    OrderCancelled,
    OrderSubmitted,
    PositionSnapshot,
)
from hlbot.core.strategy import Context
from hlbot.core.types import (
    Candle,
    EFFORT_COLUMNS,
    Fill,
    GuardianAction,
    PortfolioSnapshot,
)

__all__ = ["Engine", "BacktestResult", "PortfolioBarEngine"]

# Bar duration per timeframe (ms) — to stamp resting-limit expiry by bar count.
_TIMEFRAME_MS = {
    "1m": 60_000, "3m": 180_000, "5m": 300_000, "15m": 900_000, "30m": 1_800_000,
    "1h": 3_600_000, "2h": 7_200_000, "4h": 14_400_000, "1d": 86_400_000,
}


def _build_effort_lut(feed, symbol: str) -> dict | None:
    """Build a ``{ts: {EFFORT_COLUMNS: value}}`` lookup for a symbol from ``feed.effort(symbol)``
    (a ts-keyed effort frame, per docs/AUX-FRAME-CONTRACT.md). ``None`` when the feed carries no
    effort — the backtest then runs OHLCV-only (backward-compatible). NaN cells pass through as-is
    (never fabricated to 0)."""
    fn = getattr(feed, "effort", None)
    if fn is None:
        return None
    df = fn(symbol)
    if df is None or len(df) == 0:
        return None
    cols = [c for c in EFFORT_COLUMNS if c in df.columns]
    ts_series = df["ts"] if "ts" in df.columns else df.index
    ts_vals = ts_series.to_numpy() if hasattr(ts_series, "to_numpy") else list(ts_series)
    # Coerce to float, mapping Python ``None`` (a predated metric, e.g. OI before ~2021) to NaN —
    # NEVER crash on ``float(None)`` and never fabricate 0; the scorer renormalizes NaN terms away.
    col_vals = {c: np.asarray(df[c].to_numpy(), dtype=float) for c in cols}
    return {int(ts_vals[i]): {c: float(col_vals[c][i]) for c in cols} for i in range(len(df))}


def _effort_row(feed, cache: dict, candle: Candle) -> dict | None:
    """Effort dict for ``candle`` (its bar's aligned CVD/OI/funding), or ``None`` when the feed
    has no effort for that symbol. Look-ahead-free: keyed by the CLOSED bar's ts; the value the
    feed supplies is bar-anchored (≤ close) by the aux-frame contract."""
    if not hasattr(feed, "effort"):
        return None
    sym = candle.symbol
    if sym not in cache:
        cache[sym] = _build_effort_lut(feed, sym)
    lut = cache[sym]
    return lut.get(candle.ts) if lut else None


@dataclass
class BacktestResult:
    equity_curve: list[tuple[int, float]] = field(default_factory=list)  # (ts, equity)
    trade_pnls: list[float] = field(default_factory=list)
    fills: list[Fill] = field(default_factory=list)
    final_equity: float = 0.0
    halted: bool = False
    timeframe: str = "1m"
    bars: int = 0


class Engine:
    def __init__(
        self,
        *,
        strategy,
        risk,
        broker,
        guardian,
        feed,
        session_id: str,
        timeframe: str = "1m",
        history_window: int = 1500,
        limit_good_bars: int = 0,
        sink=None,
        accepting_entries: bool = True,
        lifecycle=None,
        mark_to_market: bool = False,
    ) -> None:
        self.strategy = strategy
        self.risk = risk
        self.broker = broker
        self.guardian = guardian
        self.feed = feed
        self.session_id = session_id
        self.timeframe = timeframe
        # Optional operational EventSink (#021): None => no emission (backtest stays
        # deterministic/offline). Live wires a PostgresSink. Engine stays DB-agnostic.
        self.sink = sink
        # Resting-limit lifecycle (decision #016): 0 => limits rest until filled /
        # their own expire_ts / cancel (baseline). N>0 => the engine stamps each
        # submitted limit with expire_ts = ts + N*interval, so it is valid for
        # exactly its next N bars then auto-drops (no stale late fills). Honest +
        # multi-symbol-safe (per-order ts expiry, not a blanket cancel).
        self.limit_good_bars = limit_good_bars
        # Lifecycle entry-gate (#029/#030): False => no NEW exposure (strategy/risk/
        # submit skipped), but fills/stops/mark/Guardian still run so open positions
        # keep their SL/TP and drain. PortfolioRunner toggles this for INACTIVE models
        # (defer-until-flat demotion). Default True => baseline unchanged.
        self.accepting_entries = accepting_entries
        # Optional lifecycle adapter (Task B, execution.lifecycle flag). None => the
        # path below is unchanged (CONTROL off). When set, the engine room-gates entry
        # orders before submit, mirrors fills into the position table, and runs the
        # per-model demote after the session Guardian each bar. Sink stays AUDIT-only.
        self.lifecycle = lifecycle
        # Guardian input basis (Risk F1): False => realized-only (net - unrealized), the
        # scalp default. True (config guardian.mark_to_market) => feed the Guardian the
        # full MTM net incl. unrealized, so a HOLD strategy's drawdown backstop fires.
        self._mark_to_market = mark_to_market
        self._interval_ms = _TIMEFRAME_MS.get(timeframe, 0)

        self.ctx = Context(history_window=history_window)
        self._effort_cache: dict = {}          # per-symbol {ts: effort dict} lookup (lazy)
        self._starting_equity = broker.equity()
        self._last_ts: int | None = None
        self.result = BacktestResult(timeframe=timeframe)

    # -- main loops ------------------------------------------------------------

    def run(self) -> BacktestResult:
        """Consume the whole feed and return the assembled BacktestResult."""
        for candle in self.feed.stream():
            self.process(candle)
        res = self.result
        res.final_equity = self.broker.equity()
        res.trade_pnls = list(getattr(self.broker, "closed_trade_pnls", []))
        res.halted = bool(self.guardian.halted)
        return res

    def process(self, candle: Candle) -> None:
        """Run one bar through the full sequence."""
        # (1) history (+ aligned effort row when the feed carries it; None → OHLCV-only)
        self.ctx.append(candle, _effort_row(self.feed, self._effort_cache, candle))
        # A resumed live run replays ``warmup`` historical candles to prime indicators
        # (feed.warmup_candles). Fills MUST NOT execute against those *past* bars: a
        # RESTORED position's stop would trigger on a stale historical low, closing it at
        # a stale price/ts — a spurious reduce-only fill (PG-cutover incident 2026-07-03,
        # a live-profitable ETH long stopped out by a 9-day-old bar). So carry any restored
        # position untouched through warmup to the live edge. Backtest/fresh-live are
        # #001 byte-identical: signals are FLAT during warmup (below) so no position is
        # ever open then, and these three calls are already no-ops.
        warming = self.ctx.bar_count(candle.symbol) < self.strategy.warmup
        if not warming:
            # (1b) realize prior-bar orders at THIS bar's open (anti-look-ahead)
            self._collect_fills(self.broker.fill_pending(candle))
            # (2) intrabar SL/TP for existing positions, then resting-limit fills for
            # NEW entries (after stops -> a fresh limit entry isn't stop-checked on its
            # own fill bar, #016 same-bar-no-stop), then mark-to-market at close.
            self._collect_fills(self.broker.process_stops(candle))
            self._collect_fills(self.broker.fill_resting(candle))
        self.broker.mark(candle)

        # refresh the account view the strategy/risk will see
        self.ctx.set_equity(self.broker.equity())
        self.ctx.set_positions({p.symbol: p for p in self.broker.positions()})

        # (3) Guardian post-MTM — engine actuates on breach
        verdict = self.guardian.evaluate(self._snapshot())
        if verdict.breached:
            self._actuate(verdict.actions, candle)
            self._emit_guardian(candle.ts, verdict)

        self._record_equity(candle.ts)
        self._emit_bar(candle.ts)
        self.result.bars += 1

        # (3b) per-model demote (D4) AFTER the session Guardian, BEFORE new decisions —
        # both can flatten; neither bypasses the other. Re-mark after a demote-flatten.
        if self.lifecycle is not None and self.lifecycle.per_bar_demote(
            candle, now_ms=candle.ts
        ):
            self.broker.mark(candle)

        # (4-6) no new exposure once halted, or while the model is gated INACTIVE
        # (#029/#030 demotion: stop opening, keep managing exits via SL/TP above).
        if self.guardian.halted or not self.accepting_entries:
            return
        if self.ctx.bar_count(candle.symbol) < self.strategy.warmup:
            # Warmup replay primes indicators only — NEVER generate orders. Forcing a
            # FLAT signal here (the old behavior) makes risk.evaluate emit a reduce-only
            # CLOSE for any RESTORED position, flattening it on the resume warmup bars
            # (PG-cutover incident 2026-07-03). A fresh backtest is flat during warmup so
            # this early-return is #001 byte-identical (FLAT with no position → no orders).
            return
        signal = self.strategy.on_bar(candle, self.ctx)
        for order in self.risk.evaluate(signal, self.ctx):
            # Stamp a 1..N-bar lifetime on fresh resting limits (if enabled and the
            # order didn't already carry an explicit expiry).
            if (
                self.limit_good_bars
                and order.price is not None
                and order.expire_ts is None
                and self._interval_ms
            ):
                order.expire_ts = candle.ts + self.limit_good_bars * self._interval_ms
            # D1 room-gate: a gated entry is NOT submitted (skip truly blocks it).
            if self.lifecycle is not None and not self.lifecycle.gate_order(
                order, self.ctx, now_ms=candle.ts
            ):
                continue
            self.broker.submit(order)
            self._emit(OrderSubmitted(candle.ts, self.session_id, order))

    # -- event emission (#021, no-op when sink is None) -----------------------

    def _emit(self, event) -> None:
        if self.sink is not None:
            self.sink.emit(event)

    def _collect_fills(self, fills):
        """Record fills on the result, emit a FillEvent (if sinked), route to lifecycle."""
        self.result.fills.extend(fills)
        if self.sink is not None:
            for f in fills:
                self.sink.emit(FillEvent(f.ts, f.session_id, f))
        if self.lifecycle is not None:
            for f in fills:
                self.lifecycle.route_fill(f, now_ms=f.ts)
        return fills

    def _emit_bar(self, ts: int) -> None:
        if self.sink is None:
            return
        self.sink.emit(EquitySnapshot(ts, self.session_id, self.broker.equity()))
        self.sink.emit(PositionSnapshot(
            ts, self.session_id, tuple(self.broker.positions(self.session_id))
        ))
        self._emit_cancellations(ts)

    def _emit_cancellations(self, ts: int) -> None:
        """Drain the broker's cancelled/expired-order log into the audit sink.

        Pure audit: it runs only when a sink is attached, reads a log the broker fills as
        a side effect, and can never influence a fill or a decision (#001 stays intact).
        Without it ``orders.status`` was write-once "new" — a cancelled order and a live
        one were indistinguishable in the operational log forever."""
        drain = getattr(self.broker, "drain_cancelled", None)
        if drain is None:
            return
        for c in drain():
            if c.get("order_id"):
                self.sink.emit(OrderCancelled(
                    int(c.get("ts") or ts), c.get("session_id") or self.session_id,
                    c["order_id"], c.get("reason", "cancelled")))

    def _emit_guardian(self, ts: int, verdict) -> None:
        self._emit(GuardianEvent(
            ts, self.session_id, verdict.net_loss, verdict.breached, verdict.actions
        ))

    # -- helpers ---------------------------------------------------------------

    def _snapshot(self) -> PortfolioSnapshot:
        """Session-filtered MTM snapshot fed to the Guardian.

        ``net_pnl`` == equity - starting_equity (fees already netted into equity),
        so ``realized`` is back-solved as ``net - unrealized``. Backtests are
        single-session, so equity deltas are attributable to ``session_id``.
        """
        positions = tuple(self.broker.positions(self.session_id))
        unrealized = sum(p.unrealized_pnl for p in positions)
        net = self.broker.equity() - self._starting_equity
        # mark_to_market => feed the Guardian the full MTM net (incl. unrealized) so a
        # HOLD strategy's max-drawdown backstop fires; else realized-only (default).
        pnl = net if self._mark_to_market else net - unrealized
        return PortfolioSnapshot(self.session_id, pnl, positions)

    def _actuate(self, actions, candle: Candle) -> None:
        """Perform the Guardian's actions on the broker (engine is the actuator)."""
        if GuardianAction.CANCEL_SESSION in actions:
            self.broker.cancel_all(self.session_id)
        if GuardianAction.CLOSE_SESSION in actions:
            self._collect_fills(self.broker.close_all(candle, self.session_id))
            # re-mark to reflect the flat book in this bar's equity sample
            self.broker.mark(candle)

    def _record_equity(self, ts: int) -> None:
        """One equity sample per timestamp (collapse interleaved multi-symbol bars)."""
        equity = self.broker.equity()
        if ts == self._last_ts and self.result.equity_curve:
            self.result.equity_curve[-1] = (ts, equity)
        else:
            self.result.equity_curve.append((ts, equity))
            self._last_ts = ts


class PortfolioBarEngine:
    """Engine variant for a ``PortfolioStrategy`` (decision #018).

    Groups the feed's candles by **timestamp** and calls ``strategy.decide(ctx)``
    ONCE per portfolio-bar (all of the universe's symbols at one ts) — not per
    candle. The resulting ``{symbol: weight}`` is turned into orders by a portfolio
    RiskManager (``evaluate_portfolio(weights, ctx) -> list[Order]``). Reuses the
    SAME SimBroker fill model + Guardian as the per-symbol :class:`Engine`
    (decision #001), so a portfolio strategy's backtest is faithful to live.

    Sequencing per ts (mirrors Engine, fanned across symbols): append all candles ->
    per-symbol fill_pending/process_stops/fill_resting/mark -> Guardian post-MTM ->
    record equity -> decide() -> risk.evaluate_portfolio -> submit (fills next ts).
    """

    def __init__(
        self, *, strategy, risk, broker, guardian, feed,
        session_id: str, timeframe: str = "1m", history_window: int = 1500,
        limit_good_bars: int = 0, sink=None, lifecycle=None, mark_to_market: bool = False,
    ) -> None:
        self.strategy = strategy
        self.risk = risk
        self.broker = broker
        self.guardian = guardian
        self.feed = feed
        self.session_id = session_id
        self.timeframe = timeframe
        # Guardian input basis (Risk F1): see Engine — True feeds MTM net incl. unrealized
        # so a HOLD (overlay) drawdown backstop fires; default realized-only.
        self._mark_to_market = mark_to_market
        self.sink = sink  # optional operational EventSink (#021); None => no emission
        # Optional lifecycle adapter (Task B, execution.lifecycle flag); None => path
        # unchanged. Mirrors Engine: room-gate before submit, route fills, per-bar demote.
        self.lifecycle = lifecycle
        self.limit_good_bars = limit_good_bars
        self._interval_ms = _TIMEFRAME_MS.get(timeframe, 0)
        self.ctx = Context(history_window=history_window)
        self._effort_cache: dict = {}          # per-symbol {ts: effort dict} lookup (lazy)
        self._starting_equity = broker.equity()
        self.result = BacktestResult(timeframe=timeframe)

    def run(self) -> BacktestResult:
        group_ts: int | None = None
        group: list[Candle] = []
        for candle in self.feed.stream():
            if group and candle.ts != group_ts:
                self.process_bar(group_ts, group)
                group = []
            group_ts = candle.ts
            group.append(candle)
        if group:
            self.process_bar(group_ts, group)
        res = self.result
        res.final_equity = self.broker.equity()
        res.trade_pnls = list(getattr(self.broker, "closed_trade_pnls", []))
        res.halted = bool(self.guardian.halted)
        return res

    def process_bar(self, ts: int, candles: list) -> None:
        """Run one portfolio-bar (all symbols at ``ts``) through the full sequence."""
        for c in candles:
            self.ctx.append(c, _effort_row(self.feed, self._effort_cache, c))
        # Warmup replay primes indicators only — take NO trading action on a RESTORED
        # position (mirror of Engine.process, 851b930; PG-cutover incident 2026-07-03,
        # overlay #014 path). Skip fills, guardian actuation, and order-gen (below); only
        # mark + prime ctx. #001 byte-identical: a fresh portfolio run is flat during warmup
        # (decide() returns {} while warming, per PortfolioStrategy contract) so there is no
        # position and these are all no-ops; only a restored position is live during warmup.
        warming = any(self.ctx.bar_count(c.symbol) < self.strategy.warmup for c in candles)
        for c in candles:
            if not warming:
                self._collect_fills(self.broker.fill_pending(c))
                self._collect_fills(self.broker.process_stops(c))
                self._collect_fills(self.broker.fill_resting(c))
            self.broker.mark(c)

        self.ctx.set_equity(self.broker.equity())
        self.ctx.set_positions({p.symbol: p for p in self.broker.positions()})

        if not warming:
            verdict = self.guardian.evaluate(self._snapshot())
            if verdict.breached:
                self._actuate(verdict.actions, candles[-1])
                self._emit_guardian(ts, verdict)

        self._record_equity(ts)
        self._emit_bar(ts)
        self.result.bars += 1

        # (3b) per-model demote (D4) after the session Guardian; re-mark after a flatten.
        if self.lifecycle is not None and self.lifecycle.per_bar_demote(
            candles[-1], now_ms=ts
        ):
            for c in candles:
                self.broker.mark(c)

        if warming or self.guardian.halted:
            return
        weights = self.strategy.decide(self.ctx)
        for order in self.risk.evaluate_portfolio(weights, self.ctx):
            if (
                self.limit_good_bars
                and order.price is not None
                and order.expire_ts is None
                and self._interval_ms
            ):
                order.expire_ts = ts + self.limit_good_bars * self._interval_ms
            # D1 room-gate: a gated entry is NOT submitted.
            if self.lifecycle is not None and not self.lifecycle.gate_order(
                order, self.ctx, now_ms=ts
            ):
                continue
            self.broker.submit(order)
            self._emit(OrderSubmitted(ts, self.session_id, order))

    # -- event emission (#021, no-op when sink is None) -----------------------

    def _emit(self, event) -> None:
        if self.sink is not None:
            self.sink.emit(event)

    def _collect_fills(self, fills):
        self.result.fills.extend(fills)
        if self.sink is not None:
            for f in fills:
                self.sink.emit(FillEvent(f.ts, f.session_id, f))
        if self.lifecycle is not None:
            for f in fills:
                self.lifecycle.route_fill(f, now_ms=f.ts)
        return fills

    def _emit_bar(self, ts: int) -> None:
        if self.sink is None:
            return
        self.sink.emit(EquitySnapshot(ts, self.session_id, self.broker.equity()))
        self.sink.emit(PositionSnapshot(
            ts, self.session_id, tuple(self.broker.positions(self.session_id))
        ))
        self._emit_cancellations(ts)

    def _emit_cancellations(self, ts: int) -> None:
        """Drain the broker's cancelled/expired-order log into the audit sink.

        Pure audit: it runs only when a sink is attached, reads a log the broker fills as
        a side effect, and can never influence a fill or a decision (#001 stays intact).
        Without it ``orders.status`` was write-once "new" — a cancelled order and a live
        one were indistinguishable in the operational log forever."""
        drain = getattr(self.broker, "drain_cancelled", None)
        if drain is None:
            return
        for c in drain():
            if c.get("order_id"):
                self.sink.emit(OrderCancelled(
                    int(c.get("ts") or ts), c.get("session_id") or self.session_id,
                    c["order_id"], c.get("reason", "cancelled")))

    def _emit_guardian(self, ts: int, verdict) -> None:
        self._emit(GuardianEvent(
            ts, self.session_id, verdict.net_loss, verdict.breached, verdict.actions
        ))

    # -- helpers (shared shape with Engine) -----------------------------------

    def _snapshot(self) -> PortfolioSnapshot:
        positions = tuple(self.broker.positions(self.session_id))
        unrealized = sum(p.unrealized_pnl for p in positions)
        net = self.broker.equity() - self._starting_equity
        # mark_to_market => Guardian sees full MTM net (incl. unrealized); else realized-only.
        pnl = net if self._mark_to_market else net - unrealized
        return PortfolioSnapshot(self.session_id, pnl, positions)

    def _actuate(self, actions, candle: Candle) -> None:
        if GuardianAction.CANCEL_SESSION in actions:
            self.broker.cancel_all(self.session_id)
        if GuardianAction.CLOSE_SESSION in actions:
            self._collect_fills(self.broker.close_all(candle, self.session_id))
            self.broker.mark(candle)

    def _record_equity(self, ts: int) -> None:
        equity = self.broker.equity()
        if self.result.equity_curve and self.result.equity_curve[-1][0] == ts:
            self.result.equity_curve[-1] = (ts, equity)
        else:
            self.result.equity_curve.append((ts, equity))
