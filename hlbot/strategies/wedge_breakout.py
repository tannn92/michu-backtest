"""Falling/Rising Wedge breakout (user pattern #2).

A wedge = ≥3 converging legs (lower highs AND lower lows for a falling wedge), the range narrowing
("spring-loaded"). Trade the volume-confirmed breakout: a candle with volume > vol_mult×MA(vol)
that closes BEYOND the wedge's upper (falling) / lower (rising) trendline. Entry on the breakout
close (or maker limit at it); SL just past the wedge extreme; TP at the wedge origin (far) → high R:R.
SL-distance filter (user rule, per-symbol cap) keeps the scalp math honest.
"""
from __future__ import annotations

from hlbot.core.strategy import Context, Strategy
from hlbot.core.types import Candle, Side, Signal
from hlbot.strategies.structure import find_swings, volume_spike


class WedgeBreakout(Strategy):
    name = "wedge_breakout"

    def __init__(self, *, swing_left: int = 3, swing_right: int = 3, swing_lookback: int = 90,
                 vol_mult: float = 2.0, vol_ma: int = 20, sl_buffer_pct: float = 0.1,
                 rr_cap: float = 6.0, sl_pct_btc: float = 1.0, sl_pct_eth: float = 1.5,
                 sl_pct_default: float = 8.0, maker_entry: bool = True) -> None:
        self.sl, self.sr = swing_left, swing_right
        self.swing_lookback = swing_lookback
        self.vol_mult, self.vol_ma = vol_mult, vol_ma
        self.sl_buffer = sl_buffer_pct
        self.rr_cap = rr_cap
        self.sl_caps = {"BTC": sl_pct_btc, "ETH": sl_pct_eth}
        self.sl_default = sl_pct_default
        self.maker_entry = maker_entry

    @property
    def warmup(self) -> int:
        return self.swing_lookback + 5

    def _sl_ok(self, symbol, entry, sl):
        cap = self.sl_caps.get(symbol, self.sl_default) / 100.0
        return abs(entry - sl) / entry <= cap

    def on_bar(self, candle: Candle, ctx: Context) -> Signal:
        df = ctx.history(candle.symbol)
        if len(df) < self.warmup:
            return Signal(Side.FLAT, reason="warmup")
        if (p := ctx.position(candle.symbol)) is not None and p.side is not Side.FLAT:
            return Signal(p.side, reason="hold until SL/TP")

        recent = df.tail(self.swing_lookback)
        sw = find_swings(recent, self.sl, self.sr)
        highs = [s for s in sw if s.kind == "high"]
        lows = [s for s in sw if s.kind == "low"]
        if len(highs) < 3 or len(lows) < 3:
            return Signal(Side.FLAT, reason="no wedge")
        c = float(recent["close"].iloc[-1])
        vol_ok = volume_spike(recent, self.vol_mult, self.vol_ma)
        if not vol_ok:
            return Signal(Side.FLAT, reason="no volume")
        lim = c if self.maker_entry else None
        h = [s.price for s in highs[-3:]]
        lo = [s.price for s in lows[-3:]]
        rng_narrowing = (h[0] - lo[0]) > (h[2] - lo[2])

        # FALLING WEDGE -> LONG: lower highs + lower lows + narrowing + breakout above upper line.
        if h[2] < h[1] < h[0] and lo[2] < lo[1] < lo[0] and rng_narrowing and c > h[2]:
            sl = min(lo) * (1 - self.sl_buffer / 100.0)
            tp = h[0]  # wedge origin (highest high)
            if sl < c < tp and self._sl_ok(candle.symbol, c, sl):
                if (tp - c) / (c - sl) <= self.rr_cap:
                    return Signal(Side.LONG, stop_loss=sl, take_profit=tp, limit_price=lim,
                                  reason="falling-wedge breakout")

        # RISING WEDGE -> SHORT: higher highs + higher lows + narrowing + breakdown below lower line.
        if h[2] > h[1] > h[0] and lo[2] > lo[1] > lo[0] and rng_narrowing and c < lo[2]:
            sl = max(h) * (1 + self.sl_buffer / 100.0)
            tp = lo[0]  # wedge origin (lowest low)
            if sl > c > tp and self._sl_ok(candle.symbol, c, sl):
                if (c - tp) / (sl - c) <= self.rr_cap:
                    return Signal(Side.SHORT, stop_loss=sl, take_profit=tp, limit_price=lim,
                                  reason="rising-wedge breakdown")

        return Signal(Side.FLAT, reason="no wedge breakout")
