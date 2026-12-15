"""Bollinger-squeeze → breakout (PM/Quant-generated hypothesis, selective).

Volatility compresses (Bollinger Bands contract *inside* the Keltner channel = a
"squeeze"), then expands. Trade the expansion in the breakout direction — but only with
volume + HTF-trend confluence so it stays SELECTIVE (the lesson: few high-quality signals
beat many thin ones). A squeeze release is rare, so signals are infrequent by construction.

- Squeeze ON: BB(20,2) entirely inside Keltner(20,1.5).
- Entry on the bar a squeeze RELEASES, in the momentum direction (close vs SMA), if volume
  confirms and the higher-TF EMA trend agrees. Structure SL + R:R TP. Optional maker entry.
"""
from __future__ import annotations

from hlbot.core.strategy import Context, Strategy
from hlbot.core.types import Candle, Side, Signal
from hlbot.strategies.indicators import atr, ema


class SqueezeBreakout(Strategy):
    name = "squeeze_breakout"

    def __init__(self, *, bb_len: int = 20, bb_k: float = 2.0, kc_len: int = 20,
                 kc_k: float = 1.5, vol_len: int = 20, vol_mult: float = 1.2,
                 trend_ema: int = 200, rr: float = 2.0, sl_lookback: int = 10,
                 maker_entry: bool = False, require_trend: bool = True,
                 require_volume: bool = True) -> None:
        self.bb_len, self.bb_k = bb_len, bb_k
        self.kc_len, self.kc_k = kc_len, kc_k
        self.vol_len, self.vol_mult = vol_len, vol_mult
        self.trend_ema = trend_ema
        self.rr, self.sl_lookback = rr, sl_lookback
        self.maker_entry = maker_entry
        self.require_trend, self.require_volume = require_trend, require_volume

    @property
    def warmup(self) -> int:
        return max(self.trend_ema, self.bb_len, self.kc_len) + 2

    def _squeeze_on(self, df, i):
        close = df["close"]
        mid = close.rolling(self.bb_len).mean().iloc[i]
        sd = close.rolling(self.bb_len).std().iloc[i]
        sub = df.iloc[: i + 1]
        a = atr(sub["high"], sub["low"], sub["close"], self.kc_len).iloc[-1]
        em = ema(close.iloc[: i + 1], self.kc_len).iloc[-1]
        bb_u, bb_l = mid + self.bb_k * sd, mid - self.bb_k * sd
        kc_u, kc_l = em + self.kc_k * a, em - self.kc_k * a
        if any(x != x for x in (bb_u, bb_l, kc_u, kc_l)):
            return None
        return bb_u < kc_u and bb_l > kc_l

    def on_bar(self, candle: Candle, ctx: Context) -> Signal:
        df = ctx.history(candle.symbol)
        if len(df) < self.warmup:
            return Signal(Side.FLAT, reason="warmup")
        pos = ctx.position(candle.symbol)
        if pos:
            return Signal(pos.side, reason="hold until SL/TP")
        n = len(df) - 1
        now_sq, prev_sq = self._squeeze_on(df, n), self._squeeze_on(df, n - 1)
        if now_sq is None or prev_sq is None:
            return Signal(Side.FLAT, reason="nan")
        # fire only on the bar a squeeze RELEASES (was on, now off)
        if not (prev_sq and not now_sq):
            return Signal(Side.FLAT, reason="no release")
        close = df["close"]
        c = float(close.iloc[-1])
        sma = close.rolling(self.bb_len).mean().iloc[-1]
        up = c > sma
        if self.require_volume:
            v = df["volume"]
            if float(v.iloc[-1]) < self.vol_mult * float(v.rolling(self.vol_len).mean().iloc[-1]):
                return Signal(Side.FLAT, reason="no volume")
        if self.require_trend:
            te = ema(close, self.trend_ema).iloc[-1]
            if (up and c < te) or (not up and c > te):
                return Signal(Side.FLAT, reason="against trend")
        lim = c if self.maker_entry else None
        if up:
            sl = float(df["low"].tail(self.sl_lookback).min())
            if sl < c:
                return Signal(Side.LONG, stop_loss=sl, take_profit=c + self.rr * (c - sl), limit_price=lim, reason="squeeze release up")
        else:
            sl = float(df["high"].tail(self.sl_lookback).max())
            if sl > c:
                return Signal(Side.SHORT, stop_loss=sl, take_profit=c - self.rr * (sl - c), limit_price=lim, reason="squeeze release down")
        return Signal(Side.FLAT, reason="no-setup")
