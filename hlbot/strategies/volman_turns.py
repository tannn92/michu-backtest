"""Volman turn/fade setups (PM/Quant research, R3 batch).

Two setups, two variants each (anti-bias: a stricter A and a looser B encoding of the
SAME essence; only an edge that shows in BOTH is implementation-robust). See
research/volman-r3-prereg.md and research/volman-reference.md §0.

- VolmanPullbackReversal (#4): dip-to-EMA turn in a trend.
    A = 2-bar turn (needs confirmation), B = 1-bar turn (looser).
- VolmanTradeForFailure (#5): fade a FAILED break in the trend direction.
    A = barrier-close (reclaim a swing level), B = range-reclaim (false N-bar-low fade).

All: 25ema dominance gate, hard bracket target = rr×stop (R:R 1:2), market entry at
next-bar open on a close-based trigger (TAKER — tests passive/fee robustness, unlike a
maker-dependent edge). Validate ONLY via the production engine.
"""
from __future__ import annotations

from hlbot.core.strategy import Context, Strategy
from hlbot.core.types import Candle, Side, Signal
from hlbot.strategies.indicators import atr, ema


class _TrendBase(Strategy):
    """Shared 25ema-dominance + ATR-bracket plumbing."""

    def __init__(self, *, variant: str = "A", ema_len: int = 25, slope_k: int = 5,
                 atr_len: int = 14, rr: float = 2.0, sl_buf_atr: float = 0.1,
                 warmup_bars: int = 120, **kw) -> None:
        if variant not in ("A", "B"):
            raise ValueError(f"variant must be 'A' or 'B', got {variant!r}")
        self.variant = variant
        self.ema_len = ema_len
        self.slope_k = slope_k
        self.atr_len = atr_len
        self.rr = rr
        self.sl_buf_atr = sl_buf_atr
        self._warmup = warmup_bars
        for k, v in kw.items():
            setattr(self, k, v)

    @property
    def warmup(self) -> int:
        return self._warmup

    def _prep(self, candle, ctx):
        """Return (df, a, ema_now, slope_up, slope_dn) or None if not ready/in-position."""
        pos = ctx.position(candle.symbol)
        if pos is not None and pos.side is not Side.FLAT:
            return ("HOLD", pos.side)
        df = ctx.history(candle.symbol)
        if len(df) < self._warmup:
            return None
        a = float(atr(df["high"], df["low"], df["close"], self.atr_len).iloc[-1])
        if a != a or a <= 0:
            return None
        es = ema(df["close"], self.ema_len)
        ema_now = float(es.iloc[-1])
        ema_prev = float(es.iloc[-1 - self.slope_k])
        if ema_now != ema_now or ema_prev != ema_prev:
            return None
        return (df, a, ema_now, ema_now > ema_prev, ema_now < ema_prev)

    def _long(self, entry, sl):
        if not (0 < sl < entry):
            return None
        return Signal(Side.LONG, stop_loss=sl, take_profit=entry + self.rr * (entry - sl),
                      reason=f"{self.name}:{self.variant} long")

    def _short(self, entry, sl):
        if not (sl > entry > 0):
            return None
        tp = entry - self.rr * (sl - entry)
        if tp <= 0:
            return None
        return Signal(Side.SHORT, stop_loss=sl, take_profit=tp,
                      reason=f"{self.name}:{self.variant} short")


class VolmanPullbackReversal(_TrendBase):
    name = "volman_pbr"

    def __init__(self, *, pb_win: int = 6, touch_tol: float = 0.001, **kw) -> None:
        super().__init__(pb_win=pb_win, touch_tol=touch_tol, **kw)

    def on_bar(self, candle: Candle, ctx: Context) -> Signal:
        r = self._prep(candle, ctx)
        if r is None:
            return Signal(Side.FLAT, reason="warmup")
        if isinstance(r[0], str):  # ("HOLD", side)
            return Signal(r[1], reason="hold until SL/TP")
        df, a, ema_now, slope_up, slope_dn = r
        buf = self.sl_buf_atr * a
        cur, prev = df.iloc[-1], df.iloc[-2]
        lows = df["low"]
        highs = df["high"]
        win_low = float(lows.iloc[-self.pb_win:].min())
        win_high = float(highs.iloc[-self.pb_win:].max())
        c_o, c_c = float(cur["open"]), float(cur["close"])
        c_h, c_l = float(cur["high"]), float(cur["low"])
        p_h, p_l = float(prev["high"]), float(prev["low"])
        third_l = float(df["low"].iloc[-3])
        third_h = float(df["high"].iloc[-3])

        if slope_up:
            touched = win_low <= ema_now * (1 + self.touch_tol)
            if self.variant == "A":  # 2-bar turn: prev = local low, cur takes it out bullishly
                if (touched and p_l <= third_l and p_l <= c_l
                        and c_c > c_o and c_c > ema_now and c_h > p_h):
                    return self._long(c_c, min(p_l, c_l) - buf)
            else:  # B: 1-bar turn — this bar touched EMA and closed bullish back above it
                if c_l <= ema_now * (1 + self.touch_tol) and c_c > c_o and c_c > ema_now:
                    return self._long(c_c, c_l - buf)

        if slope_dn:
            touched = win_high >= ema_now * (1 - self.touch_tol)
            if self.variant == "A":
                if (touched and p_h >= third_h and p_h >= c_h
                        and c_c < c_o and c_c < ema_now and c_l < p_l):
                    return self._short(c_c, max(p_h, c_h) + buf)
            else:
                if c_h >= ema_now * (1 - self.touch_tol) and c_c < c_o and c_c < ema_now:
                    return self._short(c_c, c_h + buf)

        return Signal(Side.FLAT, reason="no turn")


class VolmanTradeForFailure(_TrendBase):
    name = "volman_tff"

    def __init__(self, *, tff_lookback: int = 20, tff_recent: int = 3,
                 require_dominance: bool = True, **kw) -> None:
        super().__init__(tff_lookback=tff_lookback, tff_recent=tff_recent,
                         require_dominance=require_dominance, **kw)

    def on_bar(self, candle: Candle, ctx: Context) -> Signal:
        r = self._prep(candle, ctx)
        if r is None:
            return Signal(Side.FLAT, reason="warmup")
        if isinstance(r[0], str):  # ("HOLD", side)
            return Signal(r[1], reason="hold until SL/TP")
        df, a, ema_now, slope_up, slope_dn = r
        buf = self.sl_buf_atr * a
        n = self.tff_recent
        cur = df.iloc[-1]
        c_c = float(cur["close"])
        # window BEFORE the recent n bars = the level being defended
        prior = df.iloc[-(self.tff_lookback + n):-n]
        recent = df.iloc[-n:]
        if len(prior) < 3:
            return Signal(Side.FLAT, reason="warmup")
        prior_low = float(prior["low"].min())
        prior_high = float(prior["high"].max())
        recent_low = float(recent["low"].min())
        recent_high = float(recent["high"].max())
        c_bull = c_c > float(cur["open"])
        c_bear = c_c < float(cur["open"])

        # failed break = broke beyond a defended level in the recent window, closed back inside
        long_fail = (recent_low < prior_low) and (c_c > prior_low) and c_bull
        short_fail = (recent_high > prior_high) and (c_c < prior_high) and c_bear

        # A = fade WITH the trend (Volman-faithful: fade a counter-trend break).
        # B = regime-agnostic mean-reversion (fade any false break, no EMA filter).
        if self.variant == "A":
            if long_fail and slope_up:
                return self._long(c_c, recent_low - buf) or Signal(Side.FLAT, reason="bad-geom")
            if short_fail and slope_dn:
                return self._short(c_c, recent_high + buf) or Signal(Side.FLAT, reason="bad-geom")
        else:
            if long_fail:
                return self._long(c_c, recent_low - buf) or Signal(Side.FLAT, reason="bad-geom")
            if short_fail:
                return self._short(c_c, recent_high + buf) or Signal(Side.FLAT, reason="bad-geom")

        return Signal(Side.FLAT, reason="no failure")
