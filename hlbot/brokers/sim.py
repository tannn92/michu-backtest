"""SimBroker — deterministic simulated broker for backtests (decision #013).

Fill model, kept faithful to live so the backtest is honest (decision #001):

- A market ``Order`` submitted on bar *close* fills at the **next bar's OPEN**
  ``± slippage_bps`` (buys pay up, sells get hit) — no look-ahead. The engine
  realizes this by calling ``fill_pending(next_candle)``.
- ``fee = notional * taker_bps / 1e4`` (MVP: everything is taker).
- SL/TP are enforced **intrabar** off the bar's high/low; if a single bar touches
  both, SL is assumed to fire first (pessimistic).
- Funding is flat/zero for the MVP.

Fees + slippage come from ``configs`` (single source of truth) — the backtest
runner reads them and passes them in here; SimBroker stores no config of its own.
Everything is pure arithmetic, so runs are deterministic and reproducible.

Engine call order per candle C (mirrors decisions.md FINAL §D):
    fill_pending(C)  -> orders queued on C-1 fill at C.open
    process_stops(C) -> intrabar SL/TP (SL first)
    mark(C)          -> MTM survivors at C.close
    ... guardian / strategy / risk ...
    submit(order)    -> queued, fills next bar
"""
from __future__ import annotations

from dataclasses import dataclass

from hlbot.core.types import Candle, Fill, Order, Position, Side

__all__ = ["RestingFillLog", "SimBroker", "restore_broker_from_snapshot"]


@dataclass(frozen=True)
class RestingFillLog:
    """One per-signal fill diagnostic for a resting limit order (rsi2-fillrate PRIMARY
    metric). ``touched`` is the backtest sense (low<=limit / high>=limit) — the fill-rate
    denominator; ``filled`` is what the active fill mode actually did. ``fill_delay`` /
    ``post_only_reject`` are order-book (Phase-2 L2) fields, always None in the sim."""

    symbol: str
    ts: int
    side: Side
    limit: float
    touched: bool
    filled: bool
    fill_price: float | None
    fill_delay: float | None = None
    post_only_reject: bool | None = None

# Hours covered by one bar — to prorate Hyperliquid's per-hour funding rate
# across the base timeframe (HL charges funding hourly).
_TIMEFRAME_HOURS = {
    "1m": 1 / 60, "3m": 3 / 60, "5m": 5 / 60, "15m": 0.25, "30m": 0.5,
    "1h": 1.0, "2h": 2.0, "4h": 4.0, "1d": 24.0,
}


class SimBroker:
    def __init__(
        self,
        *,
        starting_equity: float = 10_000.0,
        taker_bps: float = 0.0,
        maker_bps: float = 0.0,
        slippage_bps: float = 0.0,
        fill_min_penetration: float | None = None,
        fill_dwell_bars: int | None = None,
        record_fill_log: bool = False,
        funding_provider=None,
        stop_fill: str = "trigger",
    ) -> None:
        self.starting_equity = starting_equity
        self.taker_bps = taker_bps
        # Resting-limit fills pay the maker fee; market + SL/TP (stop) + emergency
        # closes are taker (TASK-014). Both rates come from configs.execution.fees.
        self.maker_bps = maker_bps
        self.slippage_bps = slippage_bps
        # Maker fill-rate realism (rsi2-fillrate): when set (price-unit epsilon), a
        # resting limit fills ONLY if the bar trades STRICTLY THROUGH the limit by
        # >= eps (exact-touch = no fill), and fills at the limit L with no gap
        # price-improvement — the honest maker model for a continuous perp. None =>
        # legacy touch(low<=limit)+gap-improvement behavior, byte-identical.
        self.fill_min_penetration = fill_min_penetration
        # 1m dwell gate (rsi2-fillrate Phase-1, per-sub-bar criterion pending QA countersign):
        # when set to N, a resting limit fills only if >= N one-minute sub-bars CLOSED through
        # the limit by >= fill_min_penetration within the good-bars window (filters touch-and-
        # reject wicks). None => no dwell gate. Requires fill_min_penetration (eps) to be set.
        self.fill_dwell_bars = fill_dwell_bars
        # Per-signal fill diagnostics (opt-in, off by default): one RestingFillLog per resting
        # order evaluated, for computing realized maker fill-rate + adverse-selection.
        self.record_fill_log = record_fill_log
        self.fill_log: list[RestingFillLog] = []
        # Optional ``funding_rate(symbol, ts) -> per-hour rate`` (Data). None =>
        # no funding (MVP baseline, decision #013). When set, funding accrues
        # each bar on the open position, prorated by the bar's timeframe.
        self.funding_provider = funding_provider
        # SL/TP exit fill model (live-execution-audit DEFECT 3). The sim has always
        # filled a triggered stop AT the trigger price (no ``_slip()``) while charging
        # the TAKER fee — a hybrid that matches neither live implementation: the PRICE
        # of a resting limit with the FEE of a crossing order. The audit measured the
        # net error as sign-ambiguous and exit-mix-dependent, and explicitly refused to
        # pick a model without live-L2 fills, so the DEFAULT stays byte-identical:
        #   "trigger" — fill at the trigger price, taker fee (LEGACY, default)
        #   "market"  — a triggered stop is a CROSSING order: fill at trigger ± slippage
        #               AND taker fee (internally consistent; strictly more pessimistic)
        # Set from ``execution.stop_fill`` in configs. Changing it re-bases every
        # backtest/forward-paper number, so it is a PM decision, not a silent default.
        if stop_fill not in ("trigger", "market"):
            raise ValueError(f"stop_fill must be 'trigger' or 'market', got {stop_fill!r}")
        self.stop_fill = stop_fill

        self._positions: dict[str, Position] = {}
        self._pending: list[Order] = []   # market orders -> fill at next-bar open
        self._resting: list[Order] = []   # limit orders -> rest until touched/expired
        # SL/TP attached to the live position per symbol (not on the Position type).
        self._stops: dict[str, tuple[float | None, float | None]] = {}
        # Trailing-stop state per symbol (PM wyckoff-trailing-exit): {"k", "atr", "ext"}
        # where ``ext`` is the running extreme (high for long, low for short). Present
        # only for orders that carried ``trail_atr_k`` — absent => plain fixed bracket.
        self._trails: dict[str, dict[str, float]] = {}

        self.realized_pnl = 0.0  # cumulative, gross of fees
        self.fees_paid = 0.0
        self.funding_paid = 0.0  # cumulative; +ve = net paid out (longs pay +rate)
        self.fills: list[Fill] = []
        self.closed_trade_pnls: list[float] = []  # per-reduction, net of that fill's fee
        # Closed-position ledger (true-pnl-2026-08 DEFECT 6). The PG snapshot-sync writer
        # (``dal.write_live_state``) sees only the OPEN set, so it used to close a vanished
        # position with ``exit_price=entry_price`` and ``realized_pnl=last unrealized`` —
        # misstating realized PnL by up to 2x (BTC pos 6: booked +$30.02, fills prove
        # +$59.75). The broker knows the truth at the moment of the closing fill, so it
        # records it here and the snapshot carries it to the writer. Capped (audit trail,
        # not state) so a multi-year backtest cannot grow it without bound.
        self.closed_positions: list[dict] = []
        # Orders removed without filling (cancel_all / cancel / resting expiry). Drained by
        # the engine's audit emit so ``orders.status`` stops reading "new" forever.
        self.cancelled_orders: list[dict] = []
        self._order_seq = 0

    # -- helpers ---------------------------------------------------------------

    def _slip(self, side: Side, price: float) -> float:
        adj = self.slippage_bps / 1e4
        return price * (1 + adj) if side is Side.LONG else price * (1 - adj)

    def _fee(self, qty: float, price: float, maker: bool = False) -> float:
        bps = self.maker_bps if maker else self.taker_bps
        return abs(qty) * price * bps / 1e4

    def _record(self, fill: Fill) -> None:
        self.fills.append(fill)
        self.fees_paid += fill.fee

    # -- order intake ----------------------------------------------------------

    def submit(self, order: Order) -> None:
        """Queue an order. ``price is None`` => market (next-bar open); else it
        rests as a limit until a bar touches the price or it expires (#016).

        Stamps a DETERMINISTIC ``order.id`` when the caller left it unset, so the audit
        row lands with a non-null ``client_order_id`` and its fills can be joined back to
        it (live-execution-audit M2a: ``client_order_id`` was NULL on 4/4 order rows, which
        made decision->fill slippage unmeasurable *by construction*). Derived only from
        (session, symbol, bar-ts, sequence) so a backtest stays reproducible (#001); it is
        audit metadata and never influences a fill.
        """
        if order.id is None:
            self._order_seq += 1
            order.id = "{}:{}:{}:{}".format(
                order.session_id or "-", order.symbol,
                order.ts if order.ts is not None else "-", self._order_seq,
            )
        if order.price is None:
            self._pending.append(order)
        else:
            self._resting.append(order)

    def _note_dead(self, orders, reason: str, ts: int | None = None) -> None:
        """Log orders that left the book WITHOUT filling (audit; never control flow)."""
        for o in orders:
            if o.id is not None:
                self.cancelled_orders.append(
                    {"order_id": o.id, "reason": reason, "ts": ts if ts is not None else o.ts,
                     "session_id": o.session_id})
        # The engine drains this every bar when a sink is attached; with no sink (a plain
        # backtest) nothing drains it, so cap it the same way as the closed ledger.
        if len(self.cancelled_orders) > self._CLOSED_LEDGER_MAX:
            del self.cancelled_orders[:-self._CLOSED_LEDGER_MAX]

    def drain_cancelled(self) -> list[dict]:
        """Take + clear the cancelled/expired-order log (engine audit emit)."""
        out = self.cancelled_orders
        self.cancelled_orders = []
        return out

    def cancel_all(self, session_id: str | None = None) -> int:
        """Drop pending + resting orders (optionally one session's). Returns count.

        Both books are cleared so a Guardian breach (cancel_all by session_id)
        also removes resting limit orders, not just market-pending ones.
        """
        before = len(self._pending) + len(self._resting)
        if session_id is None:
            dropped = self._pending + self._resting
            self._pending, self._resting = [], []
        else:
            dropped = [o for o in self._pending + self._resting if o.session_id == session_id]
            self._pending = [o for o in self._pending if o.session_id != session_id]
            self._resting = [o for o in self._resting if o.session_id != session_id]
        self._note_dead(dropped, "cancelled")
        return before - len(self._pending) - len(self._resting)

    def cancel(self, order_id: str) -> int:
        """Cancel a specific resting/pending order by id. Returns count removed."""
        before = len(self._pending) + len(self._resting)
        dropped = [o for o in self._pending + self._resting if o.id == order_id]
        self._pending = [o for o in self._pending if o.id != order_id]
        self._resting = [o for o in self._resting if o.id != order_id]
        self._note_dead(dropped, "cancelled")
        return before - len(self._pending) - len(self._resting)

    # -- execution -------------------------------------------------------------

    def fill_pending(self, candle: Candle) -> list[Fill]:
        """Fill queued orders for ``candle.symbol`` at this bar's open ± slippage."""
        fills: list[Fill] = []
        remaining: list[Order] = []
        for order in self._pending:
            if order.symbol != candle.symbol:
                remaining.append(order)
                continue
            price = self._slip(order.side, candle.open)
            fills.append(self._execute(order, price, candle.ts))
        self._pending = remaining
        return fills

    def fill_resting(self, candle: Candle, subbars: list[Candle] | None = None) -> list[Fill]:
        """Fill resting limit orders touched by this bar (intrabar), drop expired.

        Rules (decision #016): a BUY limit fills when ``low <= limit``, a SELL when
        ``high >= limit``. Fill is **at the limit price with no slippage** — unless
        the bar *gapped through* the level (opened already past it), in which case
        it fills at the (better) open. Expired orders (``ts > expire_ts``) are
        dropped without filling. Called after ``process_stops`` so a fresh entry
        is not stop-checked on its own fill bar (same-bar-no-stop).

        Fill-realism modes (rsi2-fillrate), both default-off (byte-identical legacy):
        ``fill_min_penetration`` gates on a strict through-trade at the limit L; and
        ``fill_dwell_bars=N`` further requires >= N one-minute ``subbars`` to CLOSE
        through the limit by >= eps (filters touch-and-reject wicks). When dwell is on
        but no ``subbars`` are supplied, the bar's own close is used as a single sub-bar.
        """
        fills: list[Fill] = []
        keep: list[Order] = []
        for order in self._resting:
            if order.symbol != candle.symbol:
                keep.append(order)
                continue
            if order.expire_ts is not None and candle.ts > order.expire_ts:
                self._note_dead([order], "expired", candle.ts)
                continue  # expired -> drop
            limit = order.price
            eps = self.fill_min_penetration
            if self.fill_dwell_bars is not None:
                # dwell gate: count sub-bars that CLOSED through the limit by >= eps
                bars = subbars if subbars is not None else [candle]
                margin = eps or 0.0
                if order.side is Side.LONG:
                    n_through = sum(1 for b in bars if b.close <= limit - margin)
                else:  # SHORT
                    n_through = sum(1 for b in bars if b.close >= limit + margin)
                touched = n_through >= self.fill_dwell_bars
                price = limit
            elif eps is not None:
                # penetration-gated: fill only on strict through-trade, at the limit L
                if order.side is Side.LONG:
                    touched = candle.low <= limit - eps
                else:  # SHORT
                    touched = candle.high >= limit + eps
                price = limit
            elif order.side is Side.LONG:
                touched = candle.low <= limit
                price = min(candle.open, limit) if touched and candle.open <= limit else limit
            else:  # SHORT
                touched = candle.high >= limit
                price = max(candle.open, limit) if touched and candle.open >= limit else limit
            if not touched:
                keep.append(order)
                if self.record_fill_log:
                    self._log_resting(order, candle, limit, filled=False, fill_price=None)
                continue
            fills.append(self._execute(order, price, candle.ts, maker=True))
            if self.record_fill_log:
                self._log_resting(order, candle, limit, filled=True, fill_price=price)
        self._resting = keep
        return fills

    def _log_resting(
        self, order: Order, candle: Candle, limit: float, *, filled: bool, fill_price: float | None
    ) -> None:
        """Append a per-signal fill diagnostic. ``touched`` is the backtest sense (the
        fill-rate denominator), independent of the active fill mode."""
        touched = candle.low <= limit if order.side is Side.LONG else candle.high >= limit
        self.fill_log.append(RestingFillLog(
            symbol=order.symbol, ts=candle.ts, side=order.side, limit=limit,
            touched=touched, filled=filled, fill_price=(fill_price if filled else None),
        ))

    def _execute(self, order: Order, price: float, ts: int, maker: bool = False) -> Fill:
        """Apply an order at ``price`` to the book, booking realized PnL + fee.

        The fee is ALSO attributed to the position it belongs to (``Position.entry_fee``
        on an open/increase, the closed-position ledger on a reduce) so the row that
        reaches Postgres carries its own costs — see the DEFECT 5 note on ``Position``.
        """
        pos = self._positions.get(order.symbol)
        realized = 0.0
        closed = False
        qty = order.qty
        role = "maker" if maker else "taker"

        if pos is None or pos.side is order.side:
            # open or increase (same direction)
            if order.reduce_only:
                qty = 0.0  # nothing to reduce in the same direction
            fee = self._fee(qty, price, maker=maker)
            if qty > 0:
                self._open_or_increase(order, qty, price, ts, fee=fee, role=role)
        else:
            # opposite direction -> reduce / close / maybe flip
            close_qty = min(qty, pos.qty)
            closed = close_qty > 0
            realized = pos.side.sign * (price - pos.entry_price) * close_qty
            self.realized_pnl += realized
            fee = self._fee(qty, price, maker=maker)
            # A flip pays ONE fee on the whole order; split it pro-rata so the closed
            # leg books only the exit it actually caused and the new leg books the rest.
            exit_fee = fee * (close_qty / qty) if qty else 0.0
            if closed:
                self._book_close(pos, close_qty, price, ts,
                                 exit_fee=exit_fee, exit_role=role, realized=realized)
            pos.qty -= close_qty
            if pos.qty <= 1e-12:
                del self._positions[order.symbol]
                self._stops.pop(order.symbol, None)
                self._trails.pop(order.symbol, None)
            remainder = qty - close_qty
            if remainder > 1e-12 and not order.reduce_only:
                # flip: open a fresh position in the order's direction
                flip = Order(
                    order.symbol, order.side, remainder, price,
                    stop_loss=order.stop_loss, take_profit=order.take_profit,
                    session_id=order.session_id,
                )
                self._open_or_increase(flip, remainder, price, ts,
                                       fee=fee - exit_fee, role=role)

        fill = Fill(
            symbol=order.symbol, side=order.side, qty=qty, price=price, fee=fee,
            ts=ts, order_id=order.id, reduce_only=order.reduce_only,
            session_id=order.session_id, realized_pnl=realized,
            role=role,
        )
        self._record(fill)
        if closed:
            self.closed_trade_pnls.append(realized - fee)
        return fill

    # Cap on the closed-position audit ledger (see __init__).
    _CLOSED_LEDGER_MAX = 500

    def _book_close(self, pos: Position, close_qty: float, price: float, ts: int, *,
                    exit_fee: float, exit_role: str, realized: float) -> None:
        """Append the TRUE closed-position record and release its share of the costs.

        A partial close takes its pro-rata share of the position's accumulated entry fee
        and funding; the survivor keeps the rest, so a sequence of partial closes sums
        back to exactly what was charged (no double count, no leak).
        """
        share = (close_qty / pos.qty) if pos.qty else 1.0
        entry_fee = pos.entry_fee * share
        funding = pos.funding_paid * share
        pos.entry_fee -= entry_fee
        pos.funding_paid -= funding
        self.closed_positions.append({
            "symbol": pos.symbol, "side": pos.side.value, "qty": close_qty,
            "entry_price": pos.entry_price, "exit_price": price,
            "entry_fee": entry_fee, "entry_role": pos.entry_role,
            "exit_fee": exit_fee, "exit_role": exit_role,
            "funding_paid": funding, "realized_pnl": realized,
            "opened_at": pos.entry_ts, "closed_at": ts,
            "session_id": pos.session_id, "model_id": pos.session_id,
        })
        if len(self.closed_positions) > self._CLOSED_LEDGER_MAX:
            del self.closed_positions[:-self._CLOSED_LEDGER_MAX]

    def _open_or_increase(self, order: Order, qty: float, price: float, ts: int,
                          *, fee: float = 0.0, role: str | None = None) -> None:
        pos = self._positions.get(order.symbol)
        if pos is None:
            self._positions[order.symbol] = Position(
                symbol=order.symbol, side=order.side, qty=qty, entry_price=price,
                mark_price=price, entry_ts=ts, session_id=order.session_id,
                entry_fee=fee, entry_role=role,
            )
        else:
            total = pos.qty + qty
            pos.entry_price = (pos.entry_price * pos.qty + price * qty) / total
            pos.qty = total
            pos.entry_fee += fee
            if pos.entry_role is None:
                pos.entry_role = role
        # (re)attach SL/TP if the order carried them
        if order.stop_loss is not None or order.take_profit is not None:
            self._stops[order.symbol] = (order.stop_loss, order.take_profit)
        # Arm trailing if requested — running extreme starts at the entry price. Take-profit
        # is ignored while trailing (the ride ends only when the ratcheted stop is hit).
        if order.trail_atr_k is not None and order.trail_atr is not None:
            self._trails[order.symbol] = {
                "k": order.trail_atr_k, "atr": order.trail_atr, "ext": price,
            }

    # -- intrabar stops --------------------------------------------------------

    def process_stops(self, candle: Candle) -> list[Fill]:
        """Close the position if its SL or TP is touched intrabar (SL first).

        Trailing orders (``_trails``) use a **conservative, look-ahead-free** convention:
        the exit is checked against the CURRENT (prior-bar-derived) stop FIRST; only then is
        the stop ratcheted from THIS bar's extreme, taking effect on the NEXT bar. Within a
        bar we never assume price rode the new high before pulling back — a bar that both
        prints a new high and pierces the current stop exits at the current stop, not the
        ratcheted one. Take-profit is ignored while trailing.
        """
        pos = self._positions.get(candle.symbol)
        if pos is None:
            return []
        sl, tp = self._stops.get(candle.symbol, (None, None))
        trail = self._trails.get(candle.symbol)
        hit_price: float | None = None
        if trail is not None:
            if pos.side is Side.LONG:
                if sl is not None and candle.low <= sl:      # (a) exit vs CURRENT stop first
                    hit_price = sl
                else:                                         # (b) then ratchet for NEXT bar
                    trail["ext"] = max(trail["ext"], candle.high)
                    cand = trail["ext"] - trail["k"] * trail["atr"]
                    if sl is None or cand > sl:
                        self._stops[candle.symbol] = (cand, tp)
            else:  # SHORT
                if sl is not None and candle.high >= sl:
                    hit_price = sl
                else:
                    trail["ext"] = min(trail["ext"], candle.low)
                    cand = trail["ext"] + trail["k"] * trail["atr"]
                    if sl is None or cand < sl:
                        self._stops[candle.symbol] = (cand, tp)
        elif pos.side is Side.LONG:
            if sl is not None and candle.low <= sl:
                hit_price = sl
            elif tp is not None and candle.high >= tp:
                hit_price = tp
        else:  # SHORT
            if sl is not None and candle.high >= sl:
                hit_price = sl
            elif tp is not None and candle.low <= tp:
                hit_price = tp
        if hit_price is None:
            return []
        # DEFECT 3: under stop_fill="market" a triggered stop is modelled as the crossing
        # order its fee already assumes (taker) and pays slippage; "trigger" (default)
        # keeps the legacy exact-at-trigger fill. See the __init__ note.
        fill_price = (self._slip(pos.side.opposite(), hit_price)
                      if self.stop_fill == "market" else hit_price)
        closing = Order(
            candle.symbol, pos.side.opposite(), pos.qty, fill_price,
            reduce_only=True, session_id=pos.session_id,
        )
        return [self._execute(closing, fill_price, candle.ts)]

    # -- mark to market --------------------------------------------------------

    def mark(self, candle: Candle) -> None:
        pos = self._positions.get(candle.symbol)
        if pos is None:
            return
        pos.update_mark(candle.close)
        if self.funding_provider is not None:
            self._accrue_funding(pos, candle)

    def _bar_funding_rate(self, symbol: str, ts: int, hours: float) -> float:
        """Total funding rate charged over this bar = SUM of the hourly stamps inside it.

        live-execution-audit DEFECT 4: the old formula took the **as-of** rate at the
        bar's open and multiplied by the bar length (``rate(ts) * 24`` for a 1d bar).
        Measured against the true sum of that day's 24 hourly rates over 971 days it
        overstates a long's carry by **+0.62 %/yr (BTC) / +0.64 %/yr (ETH)** with a daily
        correlation of only ~0.78 — conservative for a long-only book but a real error,
        and it FLIPS SIGN for a short book.

        A provider that can integrate exactly exposes ``funding_sum(symbol, start, end)``
        (both built-in providers do) and gets the honest ``Σ_h rate_h`` over the
        half-open-left window ``(ts, ts + hours]`` — the same ``(open, close]`` stamp
        convention the true-pnl reconstruction used, so consecutive bars tile the
        timeline exactly once. A provider without it (a test double, a flat rate) keeps
        the legacy as-of behaviour, so nothing silently changes underneath it.
        """
        summer = getattr(self.funding_provider, "funding_sum", None)
        if summer is not None:
            end = ts + int(round(hours * 3_600_000))
            return float(summer(symbol, ts, end) or 0.0)
        return float(self.funding_provider.funding_rate(symbol, ts) or 0.0) * hours

    def _accrue_funding(self, pos: Position, candle: Candle) -> None:
        """Charge this bar's funding on the open position (and attribute it to the row).

        Sign convention: a positive rate means longs pay shorts, so funding paid
        out = ``side.sign * Σ rate * notional`` (long pays, short receives).
        Folded into ``funding_paid`` which ``equity()`` subtracts — so it flows
        into the Guardian snapshot (realized incl. funding) just like fees — and into
        ``Position.funding_paid`` so the position row carries its own carry (DEFECT 5:
        ``funding_paid`` was 0 on 6/6 rows while the venue really charged 2x the fees).
        """
        hours = _TIMEFRAME_HOURS.get(candle.timeframe, 0.0)
        if not hours:
            return
        rate_sum = self._bar_funding_rate(candle.symbol, candle.ts, hours)
        if not rate_sum:
            return
        notional = pos.qty * candle.close
        charge = pos.side.sign * rate_sum * notional
        self.funding_paid += charge
        pos.funding_paid += charge

    def close_all(self, candle: Candle, session_id: str | None = None) -> list[Fill]:
        """Market-close positions (optionally one session's), each at its OWN price.

        Critical for **multi-symbol** sessions: the engine actuates a Guardian
        breach with the single candle that tripped it, but every other symbol's
        position must close at *its* latest mark (set by ``mark()`` each bar), NOT
        this candle's close — otherwise a foreign symbol is closed at the wrong
        price, fabricating realized PnL (Risk-filed safety bug). The actuation
        symbol uses ``candle.close`` (freshest; equals its mark in the engine);
        a foreign symbol never marked falls back to its entry (PnL-neutral).
        """
        fills: list[Fill] = []
        for symbol, pos in list(self._positions.items()):
            if session_id is not None and pos.session_id != session_id:
                continue
            if symbol == candle.symbol:
                base = candle.close  # actuation symbol: freshest price (== its mark)
            elif pos.mark_price is not None:
                base = pos.mark_price  # foreign symbol: its own latest mark
            else:
                base = pos.entry_price  # foreign + never marked: PnL-neutral fallback
            price = self._slip(pos.side.opposite(), base)
            closing = Order(
                symbol, pos.side.opposite(), pos.qty, price,
                reduce_only=True, session_id=pos.session_id,
            )
            fills.append(self._execute(closing, price, candle.ts))
        return fills

    # -- views -----------------------------------------------------------------

    def positions(self, session_id: str | None = None) -> list[Position]:
        out = list(self._positions.values())
        if session_id is not None:
            out = [p for p in out if p.session_id == session_id]
        # Sync each position's protective-level view from the stop book (SSOT),
        # so the dashboard sees the current SL/TP without a separate broker call.
        for p in out:
            p.stop_loss, p.take_profit = self._stops.get(p.symbol, (None, None))
        return out

    def equity(self) -> float:
        unrealized = sum(p.unrealized_pnl for p in self._positions.values())
        return (
            self.starting_equity
            + self.realized_pnl
            - self.fees_paid
            - self.funding_paid
            + unrealized
        )

    def restore_state(
        self,
        *,
        realized_pnl: float = 0.0,
        fees_paid: float = 0.0,
        funding_paid: float = 0.0,
        positions: list[Position] | tuple[Position, ...] = (),
        closed_trade_pnls: list[float] | tuple[float, ...] = (),
    ) -> None:
        """Re-seed the book from a persisted snapshot (paper restart-persistence).

        A paper run is killed + systemd-restarted ~3h/cycle; a fresh broker would
        reset to ``starting_equity`` and lose accumulated P&L **and** the Guardian's
        net-loss (letting the $200 cap be defeated by restart). This overwrites the
        cumulative counters and re-opens the saved positions so that, after restore,
        ``equity()`` equals the pre-restart equity and the Guardian net-loss
        (``starting_equity - equity``) continues uninterrupted.

        ``starting_equity`` — the epoch baseline — is deliberately **not** touched:
        accumulated value lives in ``realized_pnl`` + open positions, so the loss
        budget stays anchored to the original capital. The stop book is rebuilt from
        each position's ``stop_loss``/``take_profit`` (so restored stops stay live).
        Idempotent: calling it again with the same snapshot is a no-op overwrite.
        """
        self.realized_pnl = float(realized_pnl)
        self.fees_paid = float(fees_paid)
        self.funding_paid = float(funding_paid)
        self._positions = {p.symbol: p for p in positions}
        self._stops = {
            p.symbol: (p.stop_loss, p.take_profit)
            for p in positions
            if p.stop_loss is not None or p.take_profit is not None
        }
        # Trailing running-extreme is transient and not persisted (PM: paper parity is a
        # follow-up); a restored position falls back to its fixed stop until re-armed.
        self._trails = {}
        self.closed_trade_pnls = list(closed_trade_pnls)


def restore_broker_from_snapshot(broker: SimBroker, snap: dict) -> None:
    """Re-seed ``broker`` from a persisted live-state snapshot (engine_snapshot shape).

    Bridges the dashboard/state-file dict (reused as the paper persistence medium,
    PM decision ``paper-restart-persistence``) to :meth:`SimBroker.restore_state`.
    Tolerant of older snapshots that predate the ``fees_paid``/``funding_paid``
    fields (they default to 0.0 — equity is then overstated only by cumulative
    fees, never crashes). Each position dict is reconstructed into a
    :class:`~hlbot.core.types.Position`; ``side`` is the lowercase ``Side`` value.
    Unknown position keys (notional/pnl_pct/bars_held, …) are ignored.
    """
    positions: list[Position] = []
    for d in snap.get("positions") or ():
        positions.append(
            Position(
                symbol=d["symbol"],
                side=Side(d["side"]),
                qty=float(d["qty"]),
                entry_price=float(d["entry_price"]),
                mark_price=(None if d.get("mark_price") is None else float(d["mark_price"])),
                entry_ts=d.get("entry_ts"),
                unrealized_pnl=float(d.get("unrealized_pnl", 0.0)),
                # the dashboard position dict serializes session_id as "model_id"; fall back
                # to the snapshot's own session so a position persisted by an older payload
                # (no per-position session — pre-fix) is re-tagged to its owner on resume
                # instead of becoming a session=None orphan invisible to positions(session_id).
                session_id=(d.get("session_id") or d.get("model_id")
                            or snap.get("session_id") or snap.get("model_id")),
                stop_loss=(None if d.get("stop_loss") is None else float(d["stop_loss"])),
                take_profit=(None if d.get("take_profit") is None else float(d["take_profit"])),
                # Per-position costs (DEFECT 5). Absent on snapshots written before the
                # fix -> 0.0/None, i.e. exactly the old behaviour, never a crash.
                entry_fee=float(d.get("entry_fee") or 0.0),
                entry_role=d.get("entry_role"),
                funding_paid=float(d.get("funding_paid") or 0.0),
            )
        )
    broker.restore_state(
        realized_pnl=float(snap.get("realized_pnl", 0.0)),
        fees_paid=float(snap.get("fees_paid", 0.0)),
        funding_paid=float(snap.get("funding_paid", 0.0)),
        positions=positions,
        closed_trade_pnls=snap.get("closed_trade_pnls") or (),
    )
