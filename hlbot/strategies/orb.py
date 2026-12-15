"""Opening-Range Breakout (PM/Quant) — a different mechanism (breakout, not reversal).

The first part of the UTC day sets an opening range [OR_low, OR_high]. A clean break beyond it
often runs (intraday momentum). Trade the breakout with a structural stop (the opposite OR side)
and a target projected from the range width → good R:R. Selective: one setup per side per day.

LONG: after the OR window, a bar closes above OR_high (with volume). SL = OR_low (or just below
the breakout bar); TP = breakout + rr×range. SHORT mirror below OR_low.
"""
from __future__ import annotations

from hlbot.core.strategy import Context, Strategy
from hlbot.core.types import Candle, Side, Signal
from hlbot.strategies.structure import volume_spike

_DAY_MS = 86_400_000


class OpeningRangeBreakout(Strategy):
    name = "orb"

    def __init__(self, *, or_minutes: int = 60, rr: float = 2.0, sl_buffer_pct: float = 0.05,
                 require_volume: bool = True, sl_pct_btc: float = 1.0, sl_pct_eth: float = 1.5,
                 sl_pct_default: float = 8.0, maker_entry: bool = False, lookback: int = 260) -> None:
        self.or_ms = or_minutes * 60_000
        self.rr = rr
        self.sl_buffer = sl_buffer_pct
        self.require_volume = require_volume
        self.sl_caps = {"BTC": sl_pct_btc, "ETH": sl_pct_eth}
        self.sl_default = sl_pct_default
        self.maker_entry = maker_entry
        self.lookback = lookback

    @property
    def warmup(self) -> int:
        return self.lookback

    def _sl_ok(self, symbol, entry, sl):
        cap = self.sl_caps.get(symbol, self.sl_default) / 100.0
        return abs(entry - sl) / entry <= cap

    def on_bar(self, candle: Candle, ctx: Context) -> Signal:
        df = ctx.history(candle.symbol)
        if len(df) < self.warmup:
            return Signal(Side.FLAT, reason="warmup")
        if (p := ctx.position(candle.symbol)) is not None and p.side is not Side.FLAT:
            return Signal(p.side, reason="hold until SL/TP")

        d = df.tail(self.lookback)
        ts = d["ts"].to_numpy()
        cur_day = (ts[-1] // _DAY_MS) * _DAY_MS
        day_mask = ts >= cur_day
        if day_mask.sum() < 2:
            return Signal(Side.FLAT, reason="new day")
        or_mask = day_mask & (ts < cur_day + self.or_ms)
        after = day_mask & (ts >= cur_day + self.or_ms)
        if or_mask.sum() < 2 or after.sum() < 1:
            return Signal(Side.FLAT, reason="in OR window")
        dd = d[or_mask]
        or_hi = float(dd["high"].max())
        or_lo = float(dd["low"].min())
        rng = or_hi - or_lo
        if rng <= 0:
            return Signal(Side.FLAT, reason="flat OR")
        last = d.iloc[-1]
        c, o = float(last["close"]), float(last["open"])
        # only the FIRST breakout bar (prior bar still inside the range)
        prevc = float(d["close"].iloc[-2])
        if self.require_volume and not volume_spike(d, 1.5, 20):
            return Signal(Side.FLAT, reason="no volume")
        lim = c if self.maker_entry else None

        if c > or_hi and prevc <= or_hi and c > o:
            sl = or_lo * (1 - self.sl_buffer / 100.0)
            if sl < c and self._sl_ok(candle.symbol, c, sl):
                return Signal(Side.LONG, stop_loss=sl, take_profit=c + self.rr * rng, limit_price=lim,
                              reason="ORB long")
        if c < or_lo and prevc >= or_lo and c < o:
            sl = or_hi * (1 + self.sl_buffer / 100.0)
            if sl > c and self._sl_ok(candle.symbol, c, sl):
                return Signal(Side.SHORT, stop_loss=sl, take_profit=c - self.rr * rng, limit_price=lim,
                              reason="ORB short")
        return Signal(Side.FLAT, reason="no breakout")
