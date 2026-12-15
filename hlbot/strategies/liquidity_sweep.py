"""Liquidity-Sweep + CHoCH strategy (PM/Quant-owned).

User spec (Strategy 1): price runs a prior swing high/low to grab liquidity (a wick
sweep that closes back), then breaks the short-term structure the other way (Change of
Character) — we enter the reversal.

LONG: a recent confirmed swing **low** is swept (wick below, close back above), then price
**closes above** the most recent minor swing **high** (CHoCH up). SL below the sweep low,
TP toward the opposite swing (R:R via #016). Symmetric for SHORT. Entry TF 5m/15m.

Faithful entry is a limit at the FVG/50% retest (pending resting-limit, #016); first-pass
uses a market entry on the CHoCH-confirming bar.
"""
from __future__ import annotations

from hlbot.core.strategy import Context, Strategy
from hlbot.core.types import Candle, Side, Signal
from hlbot.strategies.structure import last_swing


class LiquiditySweepChochStrategy(Strategy):
    name = "liquidity_sweep_choch"

    def __init__(self, *, left: int = 3, right: int = 3, sweep_lookback: int = 8,
                 rr: float = 2.0, warmup_bars: int = 60) -> None:
        self.left = left
        self.right = right
        self.sweep_lookback = sweep_lookback
        self.rr = rr
        self._warmup = warmup_bars

    @property
    def warmup(self) -> int:
        return self._warmup

    def on_bar(self, candle: Candle, ctx: Context) -> Signal:
        pos = ctx.position(candle.symbol)
        if pos is not None and pos.side is not Side.FLAT:
            return Signal(pos.side, reason="hold until SL/TP")

        df = ctx.history(candle.symbol)
        if len(df) < self.warmup:
            return Signal(Side.FLAT, reason="warmup")

        sw_low = last_swing(df, "low", left=self.left, right=self.right)
        sw_high = last_swing(df, "high", left=self.left, right=self.right)
        if sw_low is None or sw_high is None:
            return Signal(Side.FLAT, reason="no-swings")

        recent = df.iloc[-self.sweep_lookback:]
        last = df.iloc[-1]
        close = float(last["close"])

        # LONG: swing-low liquidity swept (wick below) recently, now close breaks minor high (CHoCH up)
        swept_low = bool((recent["low"] < sw_low.price).any())
        if swept_low and close > sw_high.price > sw_low.price:
            sl = float(recent["low"].min())
            if sl < close:
                tp = close + self.rr * (close - sl)
                return Signal(Side.LONG, stop_loss=sl, take_profit=tp,
                              reason=f"sweep-low+CHoCH up >{sw_high.price:.1f}")

        # SHORT: swing-high liquidity swept, now close breaks minor low (CHoCH down)
        swept_high = bool((recent["high"] > sw_high.price).any())
        if swept_high and close < sw_low.price < sw_high.price:
            sl = float(recent["high"].max())
            if sl > close:
                tp = close - self.rr * (sl - close)
                return Signal(Side.SHORT, stop_loss=sl, take_profit=tp,
                              reason=f"sweep-high+CHoCH down <{sw_low.price:.1f}")
        return Signal(Side.FLAT, reason="no-setup")
