"""VWAP mean-reversion (PM/Quant-generated hypothesis #2).

Intraday price tends to revert toward VWAP (the volume-weighted fair price). Fade large
deviations: when price is statistically far below a rolling VWAP, go long (expect reversion up);
far above, go short; exit as it returns to VWAP. Pure / structure SL.

z = (close - rollingVWAP) / rolling_std(close - rollingVWAP).
- LONG when z < -z_entry ; SHORT when z > z_entry ; exit when |z| < z_exit.
"""
from __future__ import annotations

from hlbot.core.strategy import Context, Strategy
from hlbot.core.types import Candle, Side, Signal


class VwapReversion(Strategy):
    name = "vwap_reversion"

    def __init__(self, *, window: int = 50, z_entry: float = 2.0, z_exit: float = 0.3,
                 rr: float = 2.0, sl_lookback: int = 10, maker_entry: bool = False) -> None:
        if z_exit >= z_entry:
            raise ValueError("z_exit < z_entry required")
        self.window = window
        self.z_entry = z_entry
        self.z_exit = z_exit
        self.rr = rr
        self.sl_lookback = sl_lookback
        self.maker_entry = maker_entry

    @property
    def warmup(self) -> int:
        return self.window + 2

    def on_bar(self, candle: Candle, ctx: Context) -> Signal:
        df = ctx.history(candle.symbol)
        if len(df) < self.warmup:
            return Signal(Side.FLAT, reason="warmup")
        w = self.window
        close = df["close"]
        pv = (close * df["volume"]).rolling(w).sum()
        vv = df["volume"].rolling(w).sum()
        vwap = pv / vv
        dev = close - vwap
        sd = dev.rolling(w).std().iloc[-1]
        if sd != sd or sd <= 0:
            return Signal(Side.FLAT, reason="no-std")
        z = float(dev.iloc[-1] / sd)
        c = float(close.iloc[-1])
        pos = ctx.position(candle.symbol)
        side = pos.side if pos else Side.FLAT

        if side is not Side.FLAT:
            return Signal(Side.FLAT, reason=f"reverted z={z:.2f}") if abs(z) < self.z_exit else Signal(side, reason="hold")

        lim = c if self.maker_entry else None
        if z < -self.z_entry:
            sl = float(df["low"].tail(self.sl_lookback).min())
            if sl < c:
                return Signal(Side.LONG, stop_loss=sl, take_profit=c + self.rr * (c - sl), limit_price=lim, reason=f"below VWAP z={z:.2f}")
        if z > self.z_entry:
            sl = float(df["high"].tail(self.sl_lookback).max())
            if sl > c:
                return Signal(Side.SHORT, stop_loss=sl, take_profit=c - self.rr * (sl - c), limit_price=lim, reason=f"above VWAP z={z:.2f}")
        return Signal(Side.FLAT, reason=f"near VWAP z={z:.2f}")
