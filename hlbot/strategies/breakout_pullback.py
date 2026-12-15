"""Al Brooks breakout-pullback (S2) — batch pre-reg momentum setup (PM/Quant).

Brooks §6: "it is better to take price-action entries on PULLBACKS than breakout entries" — the reliable trade is the
breakout PULLBACK, not the initial breakout (≈80% of first breakouts fail). Faithful mechanization: in a confirmed
trend, after a STRONG trend-bar breakout above the last swing high, wait for a shallow 1–5 bar pullback that HOLDS
above the breakout level, then enter on a buy-STOP above the last pullback bar (confirmation → market fill next open,
same look-ahead-free/pessimistic model as al_brooks_h2, QA-approved). Mirror short. Batch spec:
`research/al-brooks-batch-prereg.md` #1. TAKER, prod-engine, NO with-trend quality-gate (B5). Mainnet OFF; no edge
until QA honesty-gate.
"""
from __future__ import annotations

import pandas as pd

from hlbot.core.strategy import Context, Strategy
from hlbot.core.types import Candle, Side, Signal
from hlbot.strategies.indicators import atr, ema
from hlbot.strategies.structure import find_swings


class BreakoutPullback(Strategy):
    name = "breakout_pullback"

    def __init__(
        self,
        *,
        ema_len: int = 20,
        slope_lookback: int = 10,
        above_lookback: int = 20,
        above_min: int = 12,
        atr_len: int = 14,
        body_atr: float = 1.0,      # breakout bar must have body > body_atr*ATR
        bo_lookback: int = 20,      # window to find the broken swing high + the breakout
        pb_max: int = 5,            # max bars of pullback after the breakout
        rr: float = 1.0,
        trail_atr_k: float | None = None,
        sl_atr_cap: float = 2.0,
        tick: float = 0.0,
        barbwire_lookback: int = 5,
        barbwire_overlap: float = 0.6,
        barbwire_min: int = 3,
        swing_left: int = 3,
        swing_right: int = 3,
        state_gate: bool = True,
    ) -> None:
        self.ema_len = ema_len
        self.slope_lookback = slope_lookback
        self.above_lookback = above_lookback
        self.above_min = above_min
        self.atr_len = atr_len
        self.body_atr = body_atr
        self.bo_lookback = bo_lookback
        self.pb_max = pb_max
        self.rr = rr
        self.trail_atr_k = trail_atr_k
        self.sl_atr_cap = sl_atr_cap
        self.tick = tick
        self.barbwire_lookback = barbwire_lookback
        self.barbwire_overlap = barbwire_overlap
        self.barbwire_min = barbwire_min
        self.swing_left = swing_left
        self.swing_right = swing_right
        self.state_gate = state_gate

    @property
    def warmup(self) -> int:
        return max(self.ema_len, self.above_lookback, self.atr_len, self.bo_lookback) + 30

    def _state(self, df: pd.DataFrame, ema_s: pd.Series, atr_v: float) -> int:
        if not self.state_gate:
            return 0
        close = df["close"]
        e_now, e_prev = ema_s.iloc[-1], ema_s.iloc[-1 - self.slope_lookback]
        above = int((close.iloc[-self.above_lookback:] > ema_s.iloc[-self.above_lookback:]).sum())
        below = int((close.iloc[-self.above_lookback:] < ema_s.iloc[-self.above_lookback:]).sum())
        bull = e_now > e_prev and above >= self.above_min
        bear = e_now < e_prev and below >= self.above_min
        if not (bull or bear) or self._barbwire(df, atr_v):
            return 0
        return 1 if bull else -1

    def _barbwire(self, df: pd.DataFrame, atr_v: float) -> bool:
        w = df.iloc[-self.barbwire_lookback:]
        if len(w) < self.barbwire_lookback or atr_v <= 0:
            return False
        rng = (w["high"] - w["low"]).to_numpy()
        body = (w["close"] - w["open"]).abs().to_numpy()
        return bool((body < 0.3 * rng).sum() >= 1 and (rng < self.barbwire_overlap * atr_v).sum() >= self.barbwire_min)

    def _setup(self, df: pd.DataFrame, atr_v: float, *, bull: bool) -> float | None:
        """Return the breakout level if the LAST bar of ``df`` completes a valid breakout-pullback that HOLDS; else
        None. Causal — the pullback bar is the last row; entry confirms on the next bar (caller checks the break)."""
        n = len(df)
        high = df["high"].to_numpy()
        low = df["low"].to_numpy()
        close = df["close"].to_numpy()
        open_ = df["open"].to_numpy()
        swings = find_swings(df, self.swing_left, self.swing_right)
        want = "high" if bull else "low"
        # the swing that was broken (most recent confirmed swing of `want` within lookback, before the breakout)
        lo_i = max(0, n - self.bo_lookback)
        sw = next((s for s in reversed(swings) if s.kind == want and s.idx >= lo_i and s.idx < n - 1), None)
        if sw is None:
            return None
        level = sw.price
        # find a STRONG trend-bar breakout of `level` after the swing, then a 1..pb_max pullback that HOLDS
        for b in range(sw.idx + 1, n - 1):
            body = close[b] - open_[b]
            strong = abs(body) > self.body_atr * atr_v
            if bull and strong and body > 0 and close[b] > level and high[b] > level:
                pb = n - 1 - b  # bars since breakout (last row = current pullback bar)
                if 1 <= pb <= self.pb_max:
                    seg_lo = low[b + 1:n].min() if n > b + 1 else low[b]
                    if seg_lo >= level:  # pullback HELD above the breakout level
                        return level
            if not bull and strong and body < 0 and close[b] < level and low[b] < level:
                pb = n - 1 - b
                if 1 <= pb <= self.pb_max:
                    seg_hi = high[b + 1:n].max() if n > b + 1 else high[b]
                    if seg_hi <= level:
                        return level
        return None

    def on_bar(self, candle: Candle, ctx: Context) -> Signal:
        df = ctx.history(candle.symbol)
        if len(df) < self.warmup:
            return Signal(Side.FLAT, reason="warmup")
        pos = ctx.position(candle.symbol)
        if pos is not None and pos.side is not Side.FLAT:
            return Signal(pos.side, reason="hold until SL/TP")
        ema_s = ema(df["close"], self.ema_len)
        prior = df.iloc[:-1]
        if len(prior) < self.warmup:
            return Signal(Side.FLAT, reason="warmup")
        atr_prev = float(atr(prior["high"], prior["low"], prior["close"], self.atr_len).iloc[-1])
        if atr_prev != atr_prev or atr_prev <= 0:
            return Signal(Side.FLAT, reason="atr nan")
        state = self._state(prior, ema_s.iloc[:-1], atr_prev)
        gate_off = not self.state_gate
        sig_high = float(prior["high"].iloc[-1])
        sig_low = float(prior["low"].iloc[-1])

        if gate_off or state == 1:
            level = self._setup(prior, atr_prev, bull=True)
            if level is not None:
                trigger = sig_high + self.tick
                if float(candle.high) > trigger:
                    sl = min(sig_low, level) - self.tick
                    r = trigger - sl
                    if 0 < r <= self.sl_atr_cap * atr_prev and sl < trigger:
                        if self.trail_atr_k is not None:
                            return Signal(Side.LONG, stop_loss=sl, trail_atr_k=self.trail_atr_k,
                                          trail_atr=atr_prev, reason="breakout-pullback long (trailing)")
                        return Signal(Side.LONG, stop_loss=sl, take_profit=trigger + self.rr * r,
                                      reason="breakout-pullback long")
        if gate_off or state == -1:
            level = self._setup(prior, atr_prev, bull=False)
            if level is not None:
                trigger = sig_low - self.tick
                if float(candle.low) < trigger:
                    sl = max(sig_high, level) + self.tick
                    r = sl - trigger
                    if 0 < r <= self.sl_atr_cap * atr_prev and sl > trigger:
                        if self.trail_atr_k is not None:
                            return Signal(Side.SHORT, stop_loss=sl, trail_atr_k=self.trail_atr_k,
                                          trail_atr=atr_prev, reason="breakout-pullback short (trailing)")
                        return Signal(Side.SHORT, stop_loss=sl, take_profit=trigger - self.rr * r,
                                      reason="breakout-pullback short")
        return Signal(Side.FLAT, reason="no breakout-pullback")
