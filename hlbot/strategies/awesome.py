"""Awesome Oscillator (AO) strategy — Bill Williams (PM/Quant-owned).

From the article (thuvienchungkhoan.vn/chi-bao-ao): AO = SMA(median, 5) - SMA(median, 34),
median = (high+low)/2. Primary signal = **zero-line crossover**: AO crosses above 0 -> long,
below 0 -> short. Recommended on 4H/1D.

This implements the clean, testable **zero-line state** (target-exposure): hold LONG while
AO > 0, SHORT while AO < 0 — i.e. enter on the cross and ride until it flips. (The Saucer and
Twin-Peaks patterns in the article are discretionary/divergence signals — deferred.)
"""
from __future__ import annotations

from hlbot.core.strategy import Context, Strategy
from hlbot.core.types import Candle, Side, Signal
from hlbot.strategies.indicators import awesome_oscillator


class AwesomeOscillatorStrategy(Strategy):
    name = "awesome"

    def __init__(self, *, fast: int = 5, slow: int = 34) -> None:
        if not (0 < fast < slow):
            raise ValueError("require 0 < fast < slow")
        self.fast = fast
        self.slow = slow

    @property
    def warmup(self) -> int:
        return self.slow + 1

    def on_bar(self, candle: Candle, ctx: Context) -> Signal:
        df = ctx.history(candle.symbol)
        if len(df) < self.warmup:
            return Signal(Side.FLAT, reason="warmup")
        ao = awesome_oscillator(df["high"], df["low"], self.fast, self.slow).iloc[-1]
        if ao != ao:  # NaN guard
            return Signal(Side.FLAT, reason="ao nan")
        if ao > 0:
            return Signal(Side.LONG, reason=f"AO>0 ({ao:.2f})")
        if ao < 0:
            return Signal(Side.SHORT, reason=f"AO<0 ({ao:.2f})")
        return Signal(Side.FLAT, reason="AO=0")
