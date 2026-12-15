"""RSI divergence reversal (PM/Quant hypothesis, 2026-07-15).

Faithful mechanization of the classic RSI-divergence signal. Divergence compares the
last two CONFIRMED price pivots against RSI at those same pivots:

- REGULAR BULLISH: price makes a *lower low* while RSI makes a *higher low* -> selling
  momentum is waning -> reversal LONG.
- REGULAR BEARISH: price *higher high*, RSI *lower high* -> reversal SHORT.
- HIDDEN BULLISH (mode="hidden"): price *higher low*, RSI *lower low* -> trend
  CONTINUATION long (pullback in an uptrend). Bearish mirror.

Faithfulness / no-lookahead notes (the parts that are easy to fake and where the honesty
lives):
- Pivots come from ``structure.find_swings`` which only returns a swing once ``right``
  bars have closed after it (causal). We act ONLY on the bar where the newest pivot is
  freshly confirmed (``idx == len(df)-1-right``), so there is a real ``right``-bar entry
  lag baked in (no peeking at the pivot the instant it prints) and each divergence fires
  exactly once.
- RSI is read at the pivot's OWN bar index (aligned positionally to the frame), not at
  "now" — that is what makes it a divergence and not just an oscillator level.

Reversal semantics on purpose: primary exit is a structural SL (below/above the pivot,
buffered by ATR) + an R-multiple TP carried on the Signal (#016). We do NOT bolt a
mean-reversion oscillator exit onto a reversal entry (that mistake was caught before).

Ablation toggles mirror candlestick_reversal: rsi_zone gate, min/max pivot gap,
long_only, maker_entry. Defaults are pre-registered in research/rsi-divergence-prereg.md.
"""
from __future__ import annotations

from hlbot.core.strategy import Context, Strategy
from hlbot.core.types import Candle, Side, Signal
from hlbot.strategies.indicators import atr, rsi
from hlbot.strategies.structure import find_swings


class RsiDivergenceStrategy(Strategy):
    name = "rsi_divergence"

    def __init__(
        self,
        *,
        rsi_len: int = 14,
        swing_left: int = 5,
        swing_right: int = 5,
        min_pivot_gap: int = 5,
        max_pivot_gap: int = 60,
        rr: float = 2.0,
        atr_len: int = 14,
        sl_buffer_atr: float = 0.5,
        mode: str = "regular",          # "regular" (reversal) | "hidden" (continuation)
        rsi_zone: float = 0.0,          # 0 = off; else bullish requires older-pivot RSI < zone
                                        # (and bearish requires older-pivot RSI > 100-zone)
        long_only: bool = False,
        maker_entry: bool = False,
        warmup_bars: int = 300,
    ) -> None:
        if mode not in ("regular", "hidden"):
            raise ValueError(f"mode must be 'regular' or 'hidden', got {mode!r}")
        self.rsi_len = rsi_len
        self.swing_left = swing_left
        self.swing_right = swing_right
        self.min_pivot_gap = min_pivot_gap
        self.max_pivot_gap = max_pivot_gap
        self.rr = rr
        self.atr_len = atr_len
        self.sl_buffer_atr = sl_buffer_atr
        self.mode = mode
        self.rsi_zone = rsi_zone
        self.long_only = long_only
        self.maker_entry = maker_entry
        self._warmup = warmup_bars

    @property
    def warmup(self) -> int:
        return self._warmup

    def on_bar(self, candle: Candle, ctx: Context) -> Signal:
        pos = ctx.position(candle.symbol)
        if pos is not None and pos.side is not Side.FLAT:
            return Signal(pos.side, reason="hold until SL/TP")

        df = ctx.history(candle.symbol)
        if len(df) < self._warmup:
            return Signal(Side.FLAT, reason="warmup")

        a = atr(df["high"], df["low"], df["close"], self.atr_len).iloc[-1]
        if a != a or a <= 0:
            return Signal(Side.FLAT, reason="atr nan")

        rsi_vals = rsi(df["close"], self.rsi_len).to_numpy()
        swings = find_swings(df, self.swing_left, self.swing_right)
        fresh_idx = len(df) - 1 - self.swing_right  # pivot confirmed on THIS bar
        entry = float(df["close"].iloc[-1])

        # last two confirmed LOWS and HIGHS
        lows = [s for s in swings if s.kind == "low"]
        highs = [s for s in swings if s.kind == "high"]

        # ---- LONG leg: newest LOW must be freshly confirmed this bar ----
        if len(lows) >= 2 and lows[-1].idx == fresh_idx:
            p1, p2 = lows[-2], lows[-1]            # p2 newer
            gap = p2.idx - p1.idx
            r1, r2 = rsi_vals[p1.idx], rsi_vals[p2.idx]
            if (self.min_pivot_gap <= gap <= self.max_pivot_gap
                    and r1 == r1 and r2 == r2):
                if self.mode == "regular":
                    div = p2.price < p1.price and r2 > r1        # lower low, higher RSI
                else:  # hidden bullish: higher low, lower RSI (continuation)
                    div = p2.price > p1.price and r2 < r1
                zone_ok = self.rsi_zone <= 0.0 or r1 < self.rsi_zone
                if div and zone_ok:
                    sl = p2.price - self.sl_buffer_atr * a
                    tp = entry + self.rr * (entry - sl)
                    if sl < entry and tp > 0:
                        lim = entry if self.maker_entry else None
                        return Signal(Side.LONG, stop_loss=sl, take_profit=tp,
                                      limit_price=lim,
                                      reason=f"{self.mode} bull div r{r1:.0f}->{r2:.0f}")

        # ---- SHORT leg: newest HIGH must be freshly confirmed this bar ----
        if not self.long_only and len(highs) >= 2 and highs[-1].idx == fresh_idx:
            p1, p2 = highs[-2], highs[-1]
            gap = p2.idx - p1.idx
            r1, r2 = rsi_vals[p1.idx], rsi_vals[p2.idx]
            if (self.min_pivot_gap <= gap <= self.max_pivot_gap
                    and r1 == r1 and r2 == r2):
                if self.mode == "regular":
                    div = p2.price > p1.price and r2 < r1        # higher high, lower RSI
                else:  # hidden bearish: lower high, higher RSI
                    div = p2.price < p1.price and r2 > r1
                zone_ok = self.rsi_zone <= 0.0 or r1 > (100.0 - self.rsi_zone)
                if div and zone_ok:
                    sl = p2.price + self.sl_buffer_atr * a
                    tp = entry - self.rr * (sl - entry)
                    if sl > entry and tp > 0:
                        lim = entry if self.maker_entry else None
                        return Signal(Side.SHORT, stop_loss=sl, take_profit=tp,
                                      limit_price=lim,
                                      reason=f"{self.mode} bear div r{r1:.0f}->{r2:.0f}")

        return Signal(Side.FLAT, reason="no-divergence")
