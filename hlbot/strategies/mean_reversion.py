"""RSI mean-reversion baseline (PM/Quant-owned).

The opposite thesis to EMA-RSI trend-following: in a **choppy / ranging** regime,
price tends to revert to its mean, so we *fade* RSI extremes rather than follow
the trend. Hypothesis (research/results-ema-rsi-v0.md): on the recent choppy
BTC/ETH window where trend-following bleeds, mean-reversion may have positive edge.

Position-aware target-exposure (pure, stateless):
- flat:  RSI < ``rsi_buy``  -> LONG (oversold, expect bounce)
         RSI > ``rsi_sell`` -> SHORT (overbought, expect fade)
- LONG:  hold until RSI reverts up to ``rsi_exit`` (mean) -> FLAT
- SHORT: hold until RSI reverts down to ``rsi_exit`` -> FLAT

SL/TP from config still apply (broker-enforced) as a safety cap on a reversion
that doesn't come back.
"""
from __future__ import annotations

from hlbot.core.strategy import Context, Strategy
from hlbot.core.types import Candle, Side, Signal
from hlbot.strategies.indicators import rsi


class MeanReversionStrategy(Strategy):
    name = "mean_reversion"

    def __init__(
        self,
        *,
        rsi_len: int = 14,
        rsi_buy: float = 30.0,
        rsi_sell: float = 70.0,
        rsi_exit: float = 50.0,
    ) -> None:
        if not (0 < rsi_buy < rsi_exit < rsi_sell < 100):
            raise ValueError("require 0 < rsi_buy < rsi_exit < rsi_sell < 100")
        self.rsi_len = rsi_len
        self.rsi_buy = rsi_buy
        self.rsi_sell = rsi_sell
        self.rsi_exit = rsi_exit

    @property
    def warmup(self) -> int:
        return self.rsi_len + 1

    def on_bar(self, candle: Candle, ctx: Context) -> Signal:
        df = ctx.history(candle.symbol)
        if len(df) < self.warmup:
            return Signal(Side.FLAT, reason="warmup")

        r = rsi(df["close"], self.rsi_len).iloc[-1]
        pos = ctx.position(candle.symbol)
        side = pos.side if pos else Side.FLAT

        if side is Side.LONG:
            return Signal(Side.FLAT, reason=f"revert exit rsi={r:.1f}") if r >= self.rsi_exit \
                else Signal(Side.LONG, reason="hold oversold")
        if side is Side.SHORT:
            return Signal(Side.FLAT, reason=f"revert exit rsi={r:.1f}") if r <= self.rsi_exit \
                else Signal(Side.SHORT, reason="hold overbought")

        # flat -> fade an extreme
        if r < self.rsi_buy:
            strength = min(1.0, (self.rsi_buy - r) / self.rsi_buy)
            return Signal(Side.LONG, strength=strength, reason=f"oversold rsi={r:.1f}")
        if r > self.rsi_sell:
            strength = min(1.0, (r - self.rsi_sell) / (100.0 - self.rsi_sell))
            return Signal(Side.SHORT, strength=strength, reason=f"overbought rsi={r:.1f}")
        return Signal(Side.FLAT, reason=f"no-extreme rsi={r:.1f}")
