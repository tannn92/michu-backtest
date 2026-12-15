"""ADX regime-switching strategy (PM/Quant-owned).

Findings (research/results-ema-rsi-v0.md): BTC/ETH intraday is mostly mean-reverting
(trend-following bleeds, MR is structurally better) — but trends *do* happen. So pick
the tool by regime, measured with ADX:

- ADX >= ``adx_switch``  (a real trend exists) -> delegate to EMA-RSI trend-follower.
- ADX <  ``adx_switch``  (ranging/chop)        -> delegate to mean-reversion.

Composes the two reviewed baselines rather than reinventing logic; both are pure and
read ``ctx.position`` so a position opened in one regime is managed sensibly if the
regime flips. Pure / stateless.
"""
from __future__ import annotations

from hlbot.core.strategy import Context, Strategy
from hlbot.core.types import Candle, Side, Signal
from hlbot.strategies.ema_rsi import EmaRsiStrategy
from hlbot.strategies.indicators import adx
from hlbot.strategies.mean_reversion import MeanReversionStrategy


class RegimeSwitchStrategy(Strategy):
    name = "regime_switch"

    def __init__(
        self,
        *,
        adx_len: int = 14,
        adx_switch: float = 20.0,
        trend_params: dict | None = None,
        mr_params: dict | None = None,
    ) -> None:
        self.adx_len = adx_len
        self.adx_switch = adx_switch
        # trend leg holds through noise (v1); mean-reversion leg fades extremes
        self.trend = EmaRsiStrategy(hold=True, **(trend_params or {}))
        self.mr = MeanReversionStrategy(**(mr_params or {}))

    @property
    def warmup(self) -> int:
        return max(self.trend.warmup, self.mr.warmup, self.adx_len * 2) + 1

    def on_bar(self, candle: Candle, ctx: Context) -> Signal:
        df = ctx.history(candle.symbol)
        if len(df) < self.warmup:
            return Signal(Side.FLAT, reason="warmup")
        a = adx(df["high"], df["low"], df["close"], self.adx_len).iloc[-1]
        if a == a and a >= self.adx_switch:  # NaN-safe; trending
            return self.trend.on_bar(candle, ctx)
        return self.mr.on_bar(candle, ctx)   # ranging
