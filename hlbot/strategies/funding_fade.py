"""Funding-rate fade strategy (PM/Quant-owned) — first evidence-backed signal.

Probe (research/results-ema-rsi-v0.md v7): on BTC/ETH perps, an extreme funding rate
*predicts* the next move — corr(funding, forward return) ≈ -0.17..-0.19 at ~8h, consistent
across both assets. So **fade** it: when funding is unusually high (crowded longs paying),
go SHORT (and *collect* funding while short); when unusually negative, go LONG.

"Unusually" is a causal **rolling z-score** of funding: each bar we reconstruct the recent
funding series from ``ctx.history`` timestamps via the injected ``FundingProvider`` (so the
strategy stays pure/stateless — no internal buffers, no look-ahead). Intended on an hourly
bar feed (funding is hourly).

- z >  ``z_entry``  -> SHORT (fade high funding)         | hold while |z| >= z_exit
- z < -``z_entry``  -> LONG  (fade very negative funding) | exit to FLAT when |z| < z_exit
"""
from __future__ import annotations

from hlbot.core.strategy import Context, Strategy
from hlbot.core.types import Candle, Side, Signal


class FundingFadeStrategy(Strategy):
    name = "funding_fade"
    needs_funding = True  # runner injects a FundingProvider + enables broker funding accrual

    def __init__(
        self,
        *,
        funding_provider,
        lookback: int = 72,      # bars of funding history for the z-score (hourly -> 3 days)
        z_entry: float = 1.0,
        z_exit: float = 0.3,
    ) -> None:
        if funding_provider is None:
            raise ValueError("funding_fade requires a funding_provider")
        if z_exit >= z_entry:
            raise ValueError("require z_exit < z_entry")
        self.provider = funding_provider
        self.lookback = lookback
        self.z_entry = z_entry
        self.z_exit = z_exit

    @property
    def warmup(self) -> int:
        return self.lookback + 1

    def _zscore(self, symbol: str, timestamps) -> float | None:
        rates = [self.provider.funding_rate(symbol, int(ts)) for ts in timestamps]
        n = len(rates)
        if n < self.lookback:
            return None
        mean = sum(rates) / n
        var = sum((x - mean) ** 2 for x in rates) / n
        if var <= 0:
            return None
        std = var ** 0.5
        return (rates[-1] - mean) / std

    def on_bar(self, candle: Candle, ctx: Context) -> Signal:
        df = ctx.history(candle.symbol)
        if len(df) < self.warmup:
            return Signal(Side.FLAT, reason="warmup")
        z = self._zscore(candle.symbol, df["ts"].tail(self.lookback))
        if z is None:
            return Signal(Side.FLAT, reason="no funding")

        pos = ctx.position(candle.symbol)
        side = pos.side if pos else Side.FLAT

        if side is not Side.FLAT:  # exit when funding has normalised
            if abs(z) < self.z_exit:
                return Signal(Side.FLAT, reason=f"funding normalised z={z:.2f}")
            return Signal(side, reason=f"hold z={z:.2f}")

        if z > self.z_entry:   # high funding -> fade -> SHORT (also collects funding)
            return Signal(Side.SHORT, strength=min(1.0, z / (2 * self.z_entry)),
                          reason=f"fade high funding z={z:.2f}")
        if z < -self.z_entry:  # very negative funding -> LONG
            return Signal(Side.LONG, strength=min(1.0, -z / (2 * self.z_entry)),
                          reason=f"fade neg funding z={z:.2f}")
        return Signal(Side.FLAT, reason=f"funding normal z={z:.2f}")
