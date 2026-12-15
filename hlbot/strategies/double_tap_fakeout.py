"""Double Top/Bottom Fakeout — liquidity sweep + reclaim at a prior swing (user pattern #1).

Retail stops sit just past the first top/bottom. Price overshoots the prior swing by a SMALL
amount (a stop-hunt), then the very next candle reclaims it strongly — a spring/trap. Enter on
the reclaim with an extremely SHORT stop just past the sweep wick → high R:R.

LONG (double-bottom fakeout): a prior confirmed swing low (Low1); the current bar wicks BELOW
Low1 by sweep_min..sweep_max %, then CLOSES back above Low1 as a strong bullish candle. SHORT is
the mirror at a prior swing high. **SL-distance filter (user rule): skip if |entry-SL|/entry
exceeds the per-symbol cap (BTC 1%, ETH 1.5%)** — a short SL is the whole point of the setup.
"""
from __future__ import annotations

from hlbot.core.strategy import Context, Strategy
from hlbot.core.types import Candle, Side, Signal
from hlbot.strategies.structure import find_swings


class DoubleTapFakeout(Strategy):
    name = "double_tap_fakeout"

    def __init__(self, *, swing_left: int = 3, swing_right: int = 3, swing_lookback: int = 80,
                 sweep_min_pct: float = 0.1, sweep_max_pct: float = 0.6,
                 strong_body: float = 0.5, rr: float = 2.5, sl_buffer_pct: float = 0.05,
                 sl_pct_btc: float = 1.0, sl_pct_eth: float = 1.5, sl_pct_default: float = 1.0,
                 maker_entry: bool = False) -> None:
        self.sl, self.sr = swing_left, swing_right
        self.swing_lookback = swing_lookback
        self.sweep_min, self.sweep_max = sweep_min_pct, sweep_max_pct
        self.strong_body = strong_body
        self.rr = rr
        self.sl_buffer = sl_buffer_pct
        self.sl_caps = {"BTC": sl_pct_btc, "ETH": sl_pct_eth}
        self.sl_default = sl_pct_default
        self.maker_entry = maker_entry

    @property
    def warmup(self) -> int:
        return (self.sl + self.sr) * 6 + 20

    def _sl_ok(self, symbol: str, entry: float, sl: float) -> bool:
        cap = self.sl_caps.get(symbol, self.sl_default) / 100.0
        return abs(entry - sl) / entry <= cap

    def on_bar(self, candle: Candle, ctx: Context) -> Signal:
        df = ctx.history(candle.symbol)
        if len(df) < self.warmup:
            return Signal(Side.FLAT, reason="warmup")
        pos = ctx.position(candle.symbol)
        if pos:
            return Signal(pos.side, reason="hold until SL/TP")

        last = df.iloc[-1]
        o, h, lo, c = float(last["open"]), float(last["high"]), float(last["low"]), float(last["close"])
        rng = h - lo
        if rng <= 0:
            return Signal(Side.FLAT, reason="flat bar")
        body_frac = abs(c - o) / rng
        if body_frac < self.strong_body:
            return Signal(Side.FLAT, reason="weak body")
        lim = c if self.maker_entry else None
        recent = df.tail(self.swing_lookback)
        swings = find_swings(recent, self.sl, self.sr)
        lows = [s for s in swings if s.kind == "low"]
        highs = [s for s in swings if s.kind == "high"]

        # LONG: genuine DOUBLE BOTTOM — two swing lows close together, the 2nd sweeping the 1st
        # by a small amount, then the current bar springs back ABOVE Low1 with a strong bull candle.
        if c > o and len(lows) >= 2:
            low1, low2 = lows[-2].price, lows[-1].price  # Low1 older, Low2 newer
            under = (low1 - low2) / low1 * 100.0          # how far Low2 pierced below Low1
            neck = max((s.price for s in highs if s.idx > lows[-2].idx), default=None)
            if low2 < low1 and self.sweep_min <= under <= self.sweep_max and c > low1 and neck:
                sl = low2 * (1 - self.sl_buffer / 100.0)
                if sl < c and self._sl_ok(candle.symbol, c, sl):
                    tp = max(neck, c + self.rr * (c - sl))
                    return Signal(Side.LONG, stop_loss=sl, take_profit=tp, limit_price=lim,
                                  reason=f"double-bottom fakeout (Low2 swept {under:.2f}%)")

        # SHORT: genuine DOUBLE TOP — mirror.
        if c < o and len(highs) >= 2:
            high1, high2 = highs[-2].price, highs[-1].price
            over = (high2 - high1) / high1 * 100.0
            neck = min((s.price for s in lows if s.idx > highs[-2].idx), default=None)
            if high2 > high1 and self.sweep_min <= over <= self.sweep_max and c < high1 and neck:
                sl = high2 * (1 + self.sl_buffer / 100.0)
                if sl > c and self._sl_ok(candle.symbol, c, sl):
                    tp = min(neck, c - self.rr * (sl - c))
                    return Signal(Side.SHORT, stop_loss=sl, take_profit=tp, limit_price=lim,
                                  reason=f"double-top fakeout (High2 swept {over:.2f}%)")

        return Signal(Side.FLAT, reason="no double-tap")
