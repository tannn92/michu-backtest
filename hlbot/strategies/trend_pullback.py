"""Trend-pullback continuation (PM/Quant) — trend-ALIGNED, different from reversal/breakout.

In an established HTF uptrend (close > EMA_slow), buy a pullback to a dynamic support (EMA_fast)
confirmed by a bullish reversal candle (engulfing/pinbar) — "buy the dip in an uptrend". Stop below
the pullback low (tight); target a prior swing high or rr×risk → good R:R continuation. Mirror short
in a downtrend. Confluence (trend + EMA pullback + reversal candle) keeps it selective.
"""
from __future__ import annotations

from hlbot.core.strategy import Context, Strategy
from hlbot.core.types import Candle, Side, Signal
from hlbot.strategies.candles import bullish_engulfing, bullish_pinbar, bearish_engulfing, bearish_pinbar
from hlbot.strategies.indicators import ema, atr
from hlbot.strategies.structure import last_swing


class TrendPullback(Strategy):
    name = "trend_pullback"

    def __init__(self, *, ema_slow: int = 200, ema_fast: int = 20, near_atr: float = 0.6,
                 rr: float = 2.5, atr_len: int = 14, sl_buffer_pct: float = 0.05,
                 sl_pct_btc: float = 1.0, sl_pct_eth: float = 1.5, sl_pct_default: float = 8.0,
                 maker_entry: bool = False) -> None:
        self.ema_slow, self.ema_fast = ema_slow, ema_fast
        self.near_atr = near_atr
        self.rr, self.atr_len = rr, atr_len
        self.sl_buffer = sl_buffer_pct
        self.sl_caps = {"BTC": sl_pct_btc, "ETH": sl_pct_eth}
        self.sl_default = sl_pct_default
        self.maker_entry = maker_entry

    @property
    def warmup(self) -> int:
        return self.ema_slow + 5

    def _sl_ok(self, symbol, entry, sl):
        cap = self.sl_caps.get(symbol, self.sl_default) / 100.0
        return abs(entry - sl) / entry <= cap

    def on_bar(self, candle: Candle, ctx: Context) -> Signal:
        df = ctx.history(candle.symbol)
        if len(df) < self.warmup:
            return Signal(Side.FLAT, reason="warmup")
        if (p := ctx.position(candle.symbol)) is not None and p.side is not Side.FLAT:
            return Signal(p.side, reason="hold until SL/TP")
        close = df["close"]
        es = ema(close, self.ema_slow).iloc[-1]
        ef = ema(close, self.ema_fast).iloc[-1]
        a = atr(df["high"], df["low"], df["close"], self.atr_len).iloc[-1]
        if a != a or a <= 0:
            return Signal(Side.FLAT, reason="atr nan")
        last = df.iloc[-1]
        c, lo, hi = float(last["close"]), float(last["low"]), float(last["high"])
        lim = c if self.maker_entry else None

        # LONG: uptrend (c>EMAslow) + pullback touched EMAfast + bullish reversal candle.
        if c > es and (bullish_engulfing(df) or bullish_pinbar(df)) and abs(lo - ef) <= self.near_atr * a:
            sw = last_swing(df.tail(60), "low")
            sl = (sw.price if sw else lo) * (1 - self.sl_buffer / 100.0)
            if sl < c and self._sl_ok(candle.symbol, c, sl):
                swh = last_swing(df.tail(60), "high")
                tp = max(swh.price, c + self.rr * (c - sl)) if swh and swh.price > c else c + self.rr * (c - sl)
                return Signal(Side.LONG, stop_loss=sl, take_profit=tp, limit_price=lim, reason="trend pullback long")
        # SHORT mirror.
        if c < es and (bearish_engulfing(df) or bearish_pinbar(df)) and abs(hi - ef) <= self.near_atr * a:
            sw = last_swing(df.tail(60), "high")
            sl = (sw.price if sw else hi) * (1 + self.sl_buffer / 100.0)
            if sl > c and self._sl_ok(candle.symbol, c, sl):
                swl = last_swing(df.tail(60), "low")
                tp = min(swl.price, c - self.rr * (sl - c)) if swl and swl.price < c else c - self.rr * (sl - c)
                return Signal(Side.SHORT, stop_loss=sl, take_profit=tp, limit_price=lim, reason="trend pullback short")
        return Signal(Side.FLAT, reason="no pullback")
