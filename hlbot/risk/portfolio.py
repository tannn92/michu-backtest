"""Portfolio-level risk policy for multi-model LIVE trading (decision #017).

Backtest/paper give each model its own broker + virtual equity, so models may
freely share symbols (no interference). **Live is different**: all models trade one
real Hyperliquid account, so two models on the same symbol would *net* at the
exchange — the per-model sub-ledgers (and therefore each model's Guardian) would no
longer reflect reality, and the $200 portfolio cap could be evaded.

Until a proper netting layer exists (deferred), the live policy is
**disjoint symbols per model** (consensus #017): validate the portfolio config and
**reject** any symbol claimed by more than one model before a live run starts.
"""
from __future__ import annotations

from typing import Any

from hlbot.core.types import Order, Side

__all__ = ["validate_disjoint_symbols", "DisjointSymbolError", "PortfolioRiskManager"]


class DisjointSymbolError(ValueError):
    """Raised when a live portfolio has a symbol traded by more than one model."""


def validate_disjoint_symbols(models: list[dict[str, Any]]) -> None:
    """Ensure no symbol is traded by two+ models (LIVE netting safety, #017).

    ``models`` = the portfolio config's ``models`` list (each a dict with ``id`` +
    ``universe``). Raises :class:`DisjointSymbolError` listing every conflicting
    symbol and the models claiming it. No-op for backtest/paper (separate brokers) —
    callers apply this only on the live path.
    """
    owner: dict[str, str] = {}
    conflicts: dict[str, list[str]] = {}
    for model in models:
        mid = str(model.get("id", "?"))
        for sym in model.get("universe", []) or []:
            if sym in owner and owner[sym] != mid:
                conflicts.setdefault(sym, [owner[sym]])
                if mid not in conflicts[sym]:
                    conflicts[sym].append(mid)
            else:
                owner.setdefault(sym, mid)
    if conflicts:
        detail = "; ".join(f"{sym} ← {', '.join(ms)}" for sym, ms in sorted(conflicts.items()))
        raise DisjointSymbolError(
            "live portfolio requires disjoint symbols per model (no exchange netting); "
            f"overlap: {detail}. Use separate symbols per model, or wait for the netting layer."
        )


class PortfolioRiskManager:
    """Turn target weights into sized, session-tagged orders (decision #018).

    Contract (Core's ``PortfolioBarEngine`` calls this after ``strategy.decide()``):
    ``evaluate_portfolio(weights: dict[symbol]->float, ctx) -> list[Order]``.

    Convention (Risk; confirm w/ PM/Quant): each leg's **target notional = weight ×
    equity** (signed; the *strategy* owns dollar-neutrality by returning balanced
    weights — long top / short bottom). Per-leg notional is clamped to
    ``equity × max_leverage``. Orders are emitted only for the **delta** to the
    target, and only when it exceeds a rebalance band (``rebalance_tol_pct`` of the
    target leg) — so a stable target does NOT churn an order every bar. Reductions /
    closes are always allowed; **opening/adding is gated by ``guardian.allows_open()``**
    (halted ⇒ de-risk only). Every order is stamped with ``session_id``.
    """

    def __init__(
        self,
        guardian: Any,
        session_id: str | None,
        *,
        max_leverage: float = 3.0,
        rebalance_tol_pct: float = 20.0,
    ) -> None:
        self.guardian = guardian
        self.session_id = session_id
        self.max_leverage = max_leverage
        self.rebalance_tol_pct = rebalance_tol_pct

    @classmethod
    def from_config(cls, cfg: dict, guardian: Any, session_id: str | None) -> "PortfolioRiskManager":
        risk = cfg.get("risk", {}) or {}
        return cls(
            guardian, session_id,
            max_leverage=risk.get("max_leverage", 3.0),
            rebalance_tol_pct=risk.get("rebalance_tol_pct", 20.0),
        )

    def evaluate_portfolio(self, weights: dict[str, float], ctx: Any) -> list[Order]:
        equity = ctx.equity()
        if equity <= 0 or not weights:
            return []
        # The strategy's weights drive the target set; a symbol it wants flat must
        # appear with weight 0 (so we can emit its close) — standard for a portfolio
        # strategy that returns weights over its whole managed universe each bar.
        orders: list[Order] = []
        for sym in sorted(weights):
            w = float(weights.get(sym, 0.0))
            price = self._price(ctx, sym)
            if price is None or price <= 0:
                continue

            # signed target qty; clamp per-leg notional to equity*max_leverage
            target_qty = (w * equity) / price
            max_qty = (equity * self.max_leverage) / price
            target_qty = max(-max_qty, min(max_qty, target_qty))

            pos = ctx.position(sym)
            cur_qty = (pos.side.sign * pos.qty) if pos is not None else 0.0
            delta = target_qty - cur_qty

            # rebalance band: ignore tiny deltas (no churn). Band scales with the
            # target leg size (or, when flattening to 0, with the current leg).
            ref = abs(target_qty) or abs(cur_qty)
            if ref == 0 or abs(delta) < ref * (self.rebalance_tol_pct / 100.0):
                continue

            orders.extend(self._orders_for_delta(sym, cur_qty, target_qty))
        return orders

    def _orders_for_delta(self, symbol: str, cur: float, target: float) -> list[Order]:
        """Emit close/open orders to move position from ``cur`` to ``target`` (signed)."""
        out: list[Order] = []
        crosses_zero = cur != 0 and (cur > 0) != (target > 0) and target != 0
        reducing = target != 0 and cur != 0 and (cur > 0) == (target > 0) and abs(target) < abs(cur)
        closing = target == 0 and cur != 0

        if closing or crosses_zero:
            # close the whole current position (reduce_only, opposite side)
            out.append(self._order(symbol, -cur, reduce_only=True))
            if crosses_zero and self.guardian.allows_open():
                out.append(self._order(symbol, target, reduce_only=False))
            return out

        if reducing:
            out.append(self._order(symbol, target - cur, reduce_only=True))
            return out

        # opening or adding in the same direction -> gated
        if self.guardian.allows_open():
            out.append(self._order(symbol, target - cur, reduce_only=False))
        return out

    def _order(self, symbol: str, signed_qty: float, *, reduce_only: bool) -> Order:
        side = Side.LONG if signed_qty > 0 else Side.SHORT
        return Order(
            symbol=symbol, side=side, qty=abs(signed_qty), price=None,
            reduce_only=reduce_only, session_id=self.session_id,
        )

    @staticmethod
    def _price(ctx: Any, symbol: str) -> float | None:
        df = ctx.history(symbol, lookback=1)
        if df is None or len(df) == 0:
            return None
        return float(df["close"].iloc[-1])
