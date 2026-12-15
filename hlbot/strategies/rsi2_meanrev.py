"""Connors RSI(2) mean-reversion (PM/Quant-generated hypothesis #1).

A documented short-term MR edge, fundamentally different from RSI(14) trend use: buy
*extreme* short-period oversold pullbacks **in the direction of the long-term trend**, exit
when the bounce reverts. Trend filter (close vs SMA200) avoids catching falling knives.

- LONG: close > SMA(trend) (uptrend) AND RSI(2) < oversold; exit when RSI(2) > exit_level.
- SHORT: close < SMA(trend) AND RSI(2) > 100-oversold; exit when RSI(2) < 100-exit_level.
Structure SL (below the recent swing low) + R:R TP as a safety; primary exit is the RSI revert.
"""
from __future__ import annotations

from hlbot.core.strategy import Context, Strategy
from hlbot.core.types import Candle, Side, Signal
from hlbot.strategies.indicators import rsi


class Rsi2MeanReversion(Strategy):
    name = "rsi2_meanrev"

    def __init__(self, *, rsi_len: int = 2, oversold: float = 10.0, exit_level: float = 60.0,
                 trend_sma: int = 200, sl_lookback: int = 10, rr: float = 2.0,
                 maker_entry: bool = False) -> None:
        self.rsi_len = rsi_len
        self.oversold = oversold
        self.exit_level = exit_level
        self.trend_sma = trend_sma
        self.sl_lookback = sl_lookback
        self.rr = rr
        self.maker_entry = maker_entry

    @property
    def warmup(self) -> int:
        return self.trend_sma + 1

    def on_bar(self, candle: Candle, ctx: Context) -> Signal:
        df = ctx.history(candle.symbol)
        if len(df) < self.warmup:
            return Signal(Side.FLAT, reason="warmup")
        close = df["close"]
        r = rsi(close, self.rsi_len).iloc[-1]
        if r != r:
            return Signal(Side.FLAT, reason="rsi nan")
        sma = close.rolling(self.trend_sma).mean().iloc[-1]
        c = float(close.iloc[-1])
        pos = ctx.position(candle.symbol)
        side = pos.side if pos else Side.FLAT

        if side is Side.LONG:
            return Signal(Side.FLAT, reason=f"revert r={r:.0f}") if r > self.exit_level else Signal(Side.LONG, reason="hold")
        if side is Side.SHORT:
            return Signal(Side.FLAT, reason=f"revert r={r:.0f}") if r < (100 - self.exit_level) else Signal(Side.SHORT, reason="hold")

        lim = c if self.maker_entry else None
        if c > sma and r < self.oversold:
            sl = float(df["low"].tail(self.sl_lookback).min())
            if sl < c:
                return Signal(Side.LONG, stop_loss=sl, take_profit=c + self.rr * (c - sl), limit_price=lim, reason=f"oversold r={r:.0f}>SMA")
        if c < sma and r > (100 - self.oversold):
            sl = float(df["high"].tail(self.sl_lookback).max())
            if sl > c:
                return Signal(Side.SHORT, stop_loss=sl, take_profit=c - self.rr * (sl - c), limit_price=lim, reason=f"overbought r={r:.0f}<SMA")
        return Signal(Side.FLAT, reason=f"no-setup r={r:.0f}")
