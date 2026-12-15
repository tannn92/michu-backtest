"""Quasimodo / Over-and-Under (user pattern #3) — Market-Structure-Shift reversal with a
limit entry at the prior swing (the "right shoulder"), SL just past the head → high R:R.

Bearish QM (SHORT): an uptrend prints High1 → Low1 → High2 (higher high = head), then price
breaks structure with Low2 < Low1 (MSS). A resting SELL-LIMIT is placed at the High1 level; when
price bounces to the right shoulder (≈High1) it fills. SL just above the head (High2); TP at Low2.
Mirror for bullish QM (LONG). SL-distance filter (user rule): skip if the stop is wider than the
per-symbol cap (BTC 1%, ETH 1.5%).
"""
from __future__ import annotations

from hlbot.core.strategy import Context, Strategy
from hlbot.core.types import Candle, Side, Signal
from hlbot.strategies.structure import find_swings


class Quasimodo(Strategy):
    name = "quasimodo"

    def __init__(self, *, swing_left: int = 3, swing_right: int = 3, swing_lookback: int = 90,
                 mss_min_pct: float = 0.1, sl_buffer_pct: float = 0.05, rr: float = 3.0,
                 sl_pct_btc: float = 1.0, sl_pct_eth: float = 1.5, sl_pct_default: float = 1.0) -> None:
        self.sl, self.sr = swing_left, swing_right
        self.swing_lookback = swing_lookback
        self.mss_min = mss_min_pct
        self.sl_buffer = sl_buffer_pct
        self.rr = rr
        self.sl_caps = {"BTC": sl_pct_btc, "ETH": sl_pct_eth}
        self.sl_default = sl_pct_default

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
        if len(sw) < 4:
            return Signal(Side.FLAT, reason="no structure")
        c = float(recent["close"].iloc[-1])

        # BEARISH QM (SHORT): head = highest swing high; High1 before it; Low1 between; Low2 after, < Low1.
        highs = [s for s in sw if s.kind == "high"]
        lows = [s for s in sw if s.kind == "low"]
        if len(highs) >= 2 and len(lows) >= 2:
            head = max(highs, key=lambda s: s.price)
            h1 = [s for s in highs if s.idx < head.idx]
            low_before = [s for s in lows if s.idx < head.idx]
            low_after = [s for s in lows if s.idx > head.idx]
            if h1 and low_before and low_after:
                high1 = max(h1, key=lambda s: s.idx)        # most recent high before the head
                low1 = min(low_before, key=lambda s: abs(s.idx - high1.idx))
                low2 = min(low_after, key=lambda s: s.price)  # the break low
                mss = (low1.price - low2.price) / low1.price * 100.0
                # structure intact + MSS confirmed + price recovered below High1 (limit above mkt)
                if high1.price < head.price and low2.price < low1.price and mss >= self.mss_min and c < high1.price:
                    entry = high1.price
                    sl = head.price * (1 + self.sl_buffer / 100.0)
                    tp = low2.price
                    if sl > entry > tp and self._sl_ok(candle.symbol, entry, sl):
                        return Signal(Side.SHORT, stop_loss=sl, take_profit=tp, limit_price=entry,
                                      reason=f"bearish QM (MSS {mss:.2f}%)")

        # BULLISH QM (LONG): mirror — trough = lowest swing low.
        if len(lows) >= 2 and len(highs) >= 2:
            trough = min(lows, key=lambda s: s.price)
            l1 = [s for s in lows if s.idx < trough.idx]
            high_before = [s for s in highs if s.idx < trough.idx]
            high_after = [s for s in highs if s.idx > trough.idx]
            if l1 and high_before and high_after:
                low1 = max(l1, key=lambda s: s.idx)
                high1 = max(high_before, key=lambda s: abs(s.idx - low1.idx))
                high2 = max(high_after, key=lambda s: s.price)
                mss = (high2.price - high1.price) / high1.price * 100.0
                if low1.price > trough.price and high2.price > high1.price and mss >= self.mss_min and c > low1.price:
                    entry = low1.price
                    sl = trough.price * (1 - self.sl_buffer / 100.0)
                    tp = high2.price
                    if sl < entry < tp and self._sl_ok(candle.symbol, entry, sl):
                        return Signal(Side.LONG, stop_loss=sl, take_profit=tp, limit_price=entry,
                                      reason=f"bullish QM (MSS {mss:.2f}%)")

        return Signal(Side.FLAT, reason="no QM")
