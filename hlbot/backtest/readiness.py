"""Portfolio-readiness diagnostic (Core, PM req).

A multi-symbol ``PortfolioStrategy`` can silently produce very few trades when its
universe isn't *ready*: too few symbols at a timestamp, or — the common one — the
all-or-nothing **warmup gate** (a strategy returns ``{}`` for the WHOLE basket if
ANY symbol hasn't buffered ``warmup`` bars yet, e.g. ``xs_momentum.py:41``). On a
basket with listing-skewed history (newer alts) the shortest-history symbol can
gate nearly the whole window, making params look inert and trade-count collapse.

``assess_portfolio_readiness`` dry-runs a strategy over a feed — mirroring the
``PortfolioBarEngine`` group-by-ts sequencing, but submitting NO orders — and
quantifies WHERE bars are lost: per-symbol bar coverage, non-empty-decide rate,
and the empty-reason breakdown (``lt2_symbols`` / ``warmup_gated`` / ``other``).
Pure diagnostic, no broker side-effects; ``portfolio_readiness_from_config`` wires
it from a config dict for a real store.
"""
from __future__ import annotations

from dataclasses import dataclass

from hlbot.core.strategy import Context

__all__ = ["ReadinessReport", "assess_portfolio_readiness", "portfolio_readiness_from_config"]


@dataclass(frozen=True)
class ReadinessReport:
    symbols: list[str]
    warmup: int
    bars_per_symbol: dict[str, int]
    decide_calls: int
    nonempty_decides: int
    empty_reasons: dict[str, int]  # lt2_symbols | warmup_gated | other
    total_orders: int
    bars_with_orders: int

    @property
    def nonempty_rate(self) -> float:
        return self.nonempty_decides / self.decide_calls if self.decide_calls else 0.0

    @property
    def gated_rate(self) -> float:
        """Share of decide-bars lost to the all-or-nothing warmup gate."""
        return (
            self.empty_reasons.get("warmup_gated", 0) / self.decide_calls
            if self.decide_calls else 0.0
        )

    def as_dict(self) -> dict:
        from dataclasses import asdict
        d = asdict(self)
        d["nonempty_rate"] = self.nonempty_rate
        d["gated_rate"] = self.gated_rate
        return d


def assess_portfolio_readiness(strategy, risk, feed, *, history_window: int = 1500) -> ReadinessReport:
    """Dry-run ``strategy.decide`` over ``feed`` (grouped by ts like the
    PortfolioBarEngine) and classify every empty decision. Submits no orders; when
    ``risk`` is given, counts the orders ``risk.evaluate_portfolio`` WOULD emit."""
    ctx = Context(history_window=history_window)
    bars_per_symbol: dict[str, int] = {}
    empty_reasons = {"lt2_symbols": 0, "warmup_gated": 0, "other": 0}
    stats = {"calls": 0, "nonempty": 0, "orders": 0, "bars_with_orders": 0}
    warmup = int(getattr(strategy, "warmup", 0))

    def flush(group: list) -> None:
        for c in group:
            ctx.append(c)
            bars_per_symbol[c.symbol] = bars_per_symbol.get(c.symbol, 0) + 1
        stats["calls"] += 1
        syms = ctx.symbols()
        weights = strategy.decide(ctx)
        if weights:
            stats["nonempty"] += 1
            if risk is not None:
                orders = list(risk.evaluate_portfolio(weights, ctx))
                stats["orders"] += len(orders)
                if orders:
                    stats["bars_with_orders"] += 1
        elif len(syms) < 2:
            empty_reasons["lt2_symbols"] += 1
        elif any(ctx.bar_count(s) < warmup for s in syms):
            empty_reasons["warmup_gated"] += 1
        else:
            empty_reasons["other"] += 1

    group_ts = None
    group: list = []
    for candle in feed.stream():
        if group and candle.ts != group_ts:
            flush(group)
            group = []
        group_ts = candle.ts
        group.append(candle)
    if group:
        flush(group)

    return ReadinessReport(
        symbols=sorted(bars_per_symbol),
        warmup=warmup,
        bars_per_symbol=bars_per_symbol,
        decide_calls=stats["calls"],
        nonempty_decides=stats["nonempty"],
        empty_reasons=empty_reasons,
        total_orders=stats["orders"],
        bars_with_orders=stats["bars_with_orders"],
    )


def portfolio_readiness_from_config(
    config: dict, *, source: str = "binance", start: int | None = None,
    end: int | None = None,
) -> ReadinessReport:
    """Assemble a strategy + feed + risk from ``config`` and assess readiness over a
    real store (the path PM runs on the 9-name basket). Requires a PortfolioStrategy."""
    from .runner import assemble_from_config

    a = assemble_from_config(config, source=source, start=start, end=end)
    if not a.is_portfolio:
        raise ValueError(
            "portfolio_readiness requires a PortfolioStrategy (multi-symbol); "
            f"{config.get('strategy', {}).get('name')!r} is a per-symbol Strategy."
        )
    return assess_portfolio_readiness(a.strategy, a.risk, a.feed)
