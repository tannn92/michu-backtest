"""Al Brooks ii-breakout (batch pre-reg #3) — inside-inside contraction breakout (PM/Quant).

Brooks: an **ii** (two consecutive inside bars) is a tight two-bar trading range / breakout-mode setup; enter on a stop
beyond the ii range in the direction of the trend (often a double-bottom-pullback on a smaller TF, Book-4 fig 1.13).
Faithful mechanization: in a confirmed trend, when an ii completes, buy-STOP above the ii high (bull) / sell-STOP below
the ii low (bear), confirmation → market fill next open (same look-ahead-free model as al_brooks_h2). Stop the other
side of the ii. Batch spec: `research/al-brooks-batch-prereg.md` #3. TAKER, prod-engine, no with-trend quality-gate.
Mainnet OFF; no edge until QA honesty-gate.
"""
from __future__ import annotations

import pandas as pd

from hlbot.core.strategy import Context, Strategy
from hlbot.core.types import Candle, Side, Signal
from hlbot.strategies.indicators import atr, ema


class IiBreakout(Strategy):
    name = "ii_breakout"

    def __init__(
        self,
        *,
        ema_len: int = 20,
        slope_lookback: int = 10,
        above_lookback: int = 20,
        above_min: int = 12,
        atr_len: int = 14,
        rr: float = 1.0,
        trail_atr_k: float | None = None,
        sl_atr_cap: float = 2.0,
        tick: float = 0.0,
        state_gate: bool = True,
    ) -> None:
        self.ema_len = ema_len
        self.slope_lookback = slope_lookback
        self.above_lookback = above_lookback
        self.above_min = above_min
        self.atr_len = atr_len
        self.rr = rr
        self.trail_atr_k = trail_atr_k
        self.sl_atr_cap = sl_atr_cap
        self.tick = tick
        self.state_gate = state_gate

    @property
    def warmup(self) -> int:
        return max(self.ema_len, self.above_lookback, self.atr_len) + 20

    def _state(self, df: pd.DataFrame, ema_s: pd.Series) -> int:
        if not self.state_gate:
            return 0
        close = df["close"]
        e_now, e_prev = ema_s.iloc[-1], ema_s.iloc[-1 - self.slope_lookback]
        above = int((close.iloc[-self.above_lookback:] > ema_s.iloc[-self.above_lookback:]).sum())
        below = int((close.iloc[-self.above_lookback:] < ema_s.iloc[-self.above_lookback:]).sum())
        if e_now > e_prev and above >= self.above_min:
            return 1
        if e_now < e_prev and below >= self.above_min:
            return -1
        return 0

    @staticmethod
    def _is_ii(df: pd.DataFrame) -> tuple[float, float] | None:
        """Is the LAST bar the completion of an ii (two consecutive inside bars)? Returns (ii_high, ii_low) or None.
        bar[-1] inside bar[-2] AND bar[-2] inside bar[-3]."""
        if len(df) < 3:
            return None
        h = df["high"].to_numpy()
        low = df["low"].to_numpy()
        inside1 = h[-1] <= h[-2] and low[-1] >= low[-2]
        inside2 = h[-2] <= h[-3] and low[-2] >= low[-3]
        if inside1 and inside2:
            return (float(max(h[-1], h[-2])), float(min(low[-1], low[-2])))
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
        ii = self._is_ii(prior)
        if ii is None:
            return Signal(Side.FLAT, reason="no ii")
        ii_high, ii_low = ii
        state = self._state(prior, ema_s.iloc[:-1])
        gate_off = not self.state_gate

        if gate_off or state == 1:
            trigger = ii_high + self.tick
            if float(candle.high) > trigger:
                sl = ii_low - self.tick
                r = trigger - sl
                if 0 < r <= self.sl_atr_cap * atr_prev and sl < trigger:
                    if self.trail_atr_k is not None:
                        return Signal(Side.LONG, stop_loss=sl, trail_atr_k=self.trail_atr_k,
                                      trail_atr=atr_prev, reason="ii-breakout long (trailing)")
                    return Signal(Side.LONG, stop_loss=sl, take_profit=trigger + self.rr * r,
                                  reason="ii-breakout long")
        if gate_off or state == -1:
            trigger = ii_low - self.tick
            if float(candle.low) < trigger:
                sl = ii_high + self.tick
                r = sl - trigger
                if 0 < r <= self.sl_atr_cap * atr_prev and sl > trigger:
                    if self.trail_atr_k is not None:
                        return Signal(Side.SHORT, stop_loss=sl, trail_atr_k=self.trail_atr_k,
                                      trail_atr=atr_prev, reason="ii-breakout short (trailing)")
                    return Signal(Side.SHORT, stop_loss=sl, take_profit=trigger - self.rr * r,
                                  reason="ii-breakout short")
        return Signal(Side.FLAT, reason="no ii-breakout")
