"""Prior-Day High/Low liquidity sweep + reclaim (PM/Quant).

PDH/PDL are the real liquidity pools — retail stops cluster just past the previous day's
high/low. Price wicks past the level (stop-hunt) then RECLAIMS it (closes back inside) → a trap.
Enter the reclaim with a very SHORT stop past the sweep wick; target back into the range (the
day's other side) → naturally high R:R. Selective: at most ~once/day per level.

LONG: bar low < PDL and bar close back >= PDL (reclaim) + bullish body. SHORT: mirror at PDH.
SL just past the sweep wick; TP = rr×risk capped at the opposite prior-day level.
"""
from __future__ import annotations

from hlbot.core.strategy import Context, Strategy
from hlbot.core.types import Candle, Side, Signal

_DAY_MS = 86_400_000


class PdhlSweep(Strategy):
    name = "pdhl_sweep"

    def __init__(self, *, rr: float = 2.5, sl_buffer_pct: float = 0.05, strong_body: float = 0.45,
                 sl_pct_btc: float = 1.0, sl_pct_eth: float = 1.5, sl_pct_default: float = 8.0,
                 maker_entry: bool = False, lookback: int = 260) -> None:
        self.rr = rr
        self.sl_buffer = sl_buffer_pct
        self.strong_body = strong_body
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
        day = (d["ts"] // _DAY_MS).to_numpy()
        cur = day[-1]
        prev = d[day == cur - 1]
        if len(prev) < 3:
            return Signal(Side.FLAT, reason="no prior day")
        pdh = float(prev["high"].max())
        pdl = float(prev["low"].min())
        last = d.iloc[-1]
        o, h, lo, c = float(last["open"]), float(last["high"]), float(last["low"]), float(last["close"])
        rng = h - lo
        if rng <= 0:
            return Signal(Side.FLAT, reason="flat bar")
        body = abs(c - o) / rng
        if body < self.strong_body:
            return Signal(Side.FLAT, reason="weak body")
        lim = c if self.maker_entry else None

        # LONG: swept PDL then reclaimed, strong bull candle.
        if lo < pdl <= c and c > o:
            sl = lo * (1 - self.sl_buffer / 100.0)
            if sl < c and self._sl_ok(candle.symbol, c, sl):
                tp = min(pdh, c + self.rr * (c - sl)) if pdh > c else c + self.rr * (c - sl)
                if tp > c:
                    return Signal(Side.LONG, stop_loss=sl, take_profit=tp, limit_price=lim,
                                  reason="PDL sweep+reclaim")
        # SHORT: swept PDH then rejected, strong bear candle.
        if h > pdh >= c and c < o:
            sl = h * (1 + self.sl_buffer / 100.0)
            if sl > c and self._sl_ok(candle.symbol, c, sl):
                tp = max(pdl, c - self.rr * (sl - c)) if pdl < c else c - self.rr * (sl - c)
                if tp < c:
                    return Signal(Side.SHORT, stop_loss=sl, take_profit=tp, limit_price=lim,
                                  reason="PDH sweep+reject")
        return Signal(Side.FLAT, reason="no PDHL sweep")
