"""RiskManager — turns a strategy ``Signal`` into concrete, session-tagged orders.

Per decisions.md #012 + the FINAL interfaces: ``evaluate(signal, ctx) -> list[Order]``.
Responsibilities:
- **Sizing** by %-risk + **leverage cap** (``risk/sizing.py``), SL/TP from config.
- **Exposure cap** — at most ``max_concurrent_positions`` open across the universe.
- **session_id stamping** — *every* order it emits carries ``session_id`` so the
  Guardian's $200 budget can attribute it (untagged == a hole in the budget).
- **Pre-trade Guardian gate** — consults ``guardian.allows_open()`` before any
  *opening* order; once the Guardian has halted, only reduce-only/closing orders
  are produced (spec §4 / decision #012).

It does **not** size or actuate the Guardian's emergency close — that is the
engine's job. RiskManager only ever returns orders; the engine submits them.
"""
from __future__ import annotations

from typing import Any

from hlbot.core.strategy import Context
from hlbot.core.types import Order, Side, Signal
from hlbot.risk.guardian import Guardian
from hlbot.risk.sizing import position_size_from_stop, stop_levels


class RiskManager:
    """Signal -> sized, gated, session-tagged orders. See module docstring."""

    def __init__(
        self,
        guardian: Guardian,
        session_id: str | None,
        *,
        risk_per_trade_pct: float = 1.5,
        max_leverage: float = 5.0,
        max_concurrent_positions: int = 2,
        stop_loss_pct: float = 1.0,
        take_profit_pct: float = 2.0,
        universe: tuple[str, ...] = ("BTC", "ETH"),
    ) -> None:
        self.guardian = guardian
        self.session_id = session_id
        self.risk_per_trade_pct = risk_per_trade_pct
        self.max_leverage = max_leverage
        self.max_concurrent_positions = max_concurrent_positions
        self.stop_loss_pct = stop_loss_pct
        self.take_profit_pct = take_profit_pct
        self.universe = tuple(universe)
        # NOTE: resting-limit expiry (limit_good_bars) is owned by the ENGINE
        # (stamps Order.expire_ts from execution.limit_good_bars) — single source,
        # no config drift. RiskManager stays timeframe-agnostic + pure.

    @classmethod
    def from_config(cls, cfg: dict[str, Any], guardian: Guardian, session_id: str | None) -> "RiskManager":
        """Build from the parsed config dict (configs/default.yaml is the SSOT)."""
        risk = cfg.get("risk", {}) or {}
        universe = tuple(cfg.get("universe", ["BTC", "ETH"]))
        return cls(
            guardian,
            session_id,
            risk_per_trade_pct=risk.get("risk_per_trade_pct", 1.5),
            max_leverage=risk.get("max_leverage", 5.0),
            max_concurrent_positions=risk.get("max_concurrent_positions", 2),
            stop_loss_pct=risk.get("stop_loss_pct", 1.0),
            take_profit_pct=risk.get("take_profit_pct", 2.0),
            universe=universe,
        )

    def evaluate(self, signal: Signal, ctx: Context) -> list[Order]:
        """Map the current bar's signal to zero or more session-tagged orders."""
        symbol = ctx.last_symbol
        if symbol is None or ctx.last_candle is None:
            return []
        price = ctx.last_candle.close
        pos = ctx.position(symbol)
        orders: list[Order] = []

        # FLAT == want no exposure: close an existing position, else nothing.
        if signal.side is Side.FLAT:
            if pos is not None:
                orders.append(self._close_order(symbol, pos))
            return orders

        desired: Side = signal.side

        if pos is not None:
            if pos.side is desired:
                return []  # already in the desired direction — no pyramiding (MVP)
            # Opposite side -> close first (reduce_only); a re-open may follow below.
            orders.append(self._close_order(symbol, pos))

        # --- opening gate (everything below only adds NEW exposure) ---
        if not self.guardian.allows_open():
            return orders  # halted: closes only, never open

        # Exposure cap: count current open positions across the universe. A flip
        # frees the slot it just closed, so only block when opening into a slot.
        if pos is None and self._open_count(ctx) >= self.max_concurrent_positions:
            return orders

        # SMC seam (decision #016): a structure-aware strategy may supply an
        # explicit entry (resting limit) + SL/TP. They OVERRIDE config when given;
        # Risk stays the authority — sizes off the *actual* SL distance and clamps
        # by leverage, so the strategy can never lift per-trade risk above config.
        entry_ref = signal.limit_price if signal.limit_price is not None else price
        sl, tp = self._resolve_levels(signal, desired, entry_ref)
        # Trailing-stop exit (PM wyckoff-trailing-exit): the broker rides the markup with a
        # ratcheting stop and ignores the take-profit, so we drop the config TP and validate
        # only the SL side (a TP would otherwise be fabricated from config and mis-gate).
        trailing = signal.trail_atr_k is not None
        if trailing:
            tp = None
            sl_ok = sl < entry_ref if desired is Side.LONG else sl > entry_ref
            if not sl_ok:
                return orders  # inverted stop → emit no opening order
        elif not _valid_structure(desired, entry_ref, sl, tp):
            return orders  # invalid R:R geometry → emit no opening order

        qty = position_size_from_stop(
            ctx.equity(),
            entry_ref,
            abs(entry_ref - sl),
            risk_per_trade_pct=self.risk_per_trade_pct,
            max_leverage=self.max_leverage,
            strength=signal.strength,
        )
        if qty <= 0:
            return orders

        orders.append(
            Order(
                symbol=symbol,
                side=desired,
                qty=qty,
                # None => market (fills next-bar open, #013); a limit_price => a
                # resting limit order (Core's #016 fill model). The engine stamps
                # expire_ts from execution.limit_good_bars — Risk doesn't.
                price=signal.limit_price,
                reduce_only=False,
                stop_loss=sl,
                take_profit=tp,
                session_id=self.session_id,
                trail_atr_k=signal.trail_atr_k,
                trail_atr=signal.trail_atr,
            )
        )
        return orders

    def _resolve_levels(
        self, signal: Signal, side: Side, entry_ref: float
    ) -> tuple[float, float]:
        """SL/TP for the order: Signal's explicit levels win, else config-derived."""
        cfg_sl, cfg_tp = stop_levels(
            entry_ref, side,
            stop_loss_pct=self.stop_loss_pct, take_profit_pct=self.take_profit_pct,
        )
        sl = signal.stop_loss if signal.stop_loss is not None else cfg_sl
        tp = signal.take_profit if signal.take_profit is not None else cfg_tp
        return sl, tp

    # -- helpers ---------------------------------------------------------------

    def _close_order(self, symbol: str, pos) -> Order:
        """Opposite-side reduce-only market order that flattens ``pos``."""
        return Order(
            symbol=symbol,
            side=pos.side.opposite(),
            qty=pos.qty,
            price=None,
            reduce_only=True,
            session_id=self.session_id,
        )

    def _open_count(self, ctx: Context) -> int:
        return sum(1 for s in self.universe if ctx.position(s) is not None)


def _valid_structure(side: Side, entry: float, sl: float, tp: float) -> bool:
    """Check SL/TP geometry vs entry. LONG: sl < entry < tp; SHORT: tp < entry < sl.

    Rejects degenerate/inverted structures (e.g. a strategy proposing a SL on the
    wrong side, or a zero-width stop) so they never become a sized order.
    """
    if side is Side.LONG:
        return sl < entry < tp
    if side is Side.SHORT:
        return tp < entry < sl
    return False
