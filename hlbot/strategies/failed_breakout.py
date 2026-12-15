"""Al Brooks failed-breakout / one-tick-failure (batch pre-reg #2) — "trade the trap" (PM/Quant).

Brooks Ch9 + Fig 8.25: in trading-range / weak-trend markets, **fading a FAILED breakout is a good strategy** — a
breakout of a swing extreme that reverses traps the breakout traders, and you enter where their protective stops sit.
Faithful mechanization: a bar pokes above the last swing high (breakout attempt) but within ≤``fail_bars`` bars price
closes back BELOW the level (failure = trapped longs) → sell-STOP below the failure bar (confirmation → market fill next
open, same look-ahead-free model as al_brooks_h2). Mirror long for a failed downside breakout. Batch spec:
`research/al-brooks-batch-prereg.md` #2. TAKER, prod-engine. Trap-fades occur in RANGES → state_gate defaults OFF
(A = no gate / fade anywhere; B = gate ON for attribution). Mainnet OFF; no edge until QA honesty-gate.
"""
from __future__ import annotations

import pandas as pd

from hlbot.core.strategy import Context, Strategy
from hlbot.core.types import Candle, Side, Signal
from hlbot.strategies.indicators import atr, ema
from hlbot.strategies.structure import find_swings


class FailedBreakout(Strategy):
    name = "failed_breakout"

    def __init__(
        self,
        *,
        ema_len: int = 20,
        slope_lookback: int = 10,
        above_lookback: int = 20,
        above_min: int = 12,
        atr_len: int = 14,
        bo_lookback: int = 20,      # window to find the poked swing extreme
        fail_bars: int = 3,         # the failure must close back within this many bars of the poke
        rr: float = 1.0,
        trail_atr_k: float | None = None,
        sl_atr_cap: float = 2.0,
        tick: float = 0.0,
        swing_left: int = 3,
        swing_right: int = 3,
        state_gate: bool = False,   # default OFF: traps fade in ranges (opposite of the S1 trend gate)
    ) -> None:
        self.ema_len = ema_len
        self.slope_lookback = slope_lookback
        self.above_lookback = above_lookback
        self.above_min = above_min
        self.atr_len = atr_len
        self.bo_lookback = bo_lookback
        self.fail_bars = fail_bars
        self.rr = rr
        self.trail_atr_k = trail_atr_k
        self.sl_atr_cap = sl_atr_cap
        self.tick = tick
        self.swing_left = swing_left
        self.swing_right = swing_right
        self.state_gate = state_gate

    @property
    def warmup(self) -> int:
        return max(self.ema_len, self.above_lookback, self.atr_len, self.bo_lookback) + 30

    def _state(self, df: pd.DataFrame, ema_s: pd.Series) -> int:
        """+1 bull / -1 bear / 0 none. Only used when state_gate ON (B variant)."""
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

    def _failure(self, df: pd.DataFrame, *, up: bool) -> float | None:
        """`up`=True: a failed UPSIDE breakout (poke above a swing high, close back below) => SHORT setup. Returns the
        poke-extreme (for the stop) if the LAST bar of df is the failure bar; else None. Mirror for `up`=False."""
        n = len(df)
        high = df["high"].to_numpy()
        low = df["low"].to_numpy()
        close = df["close"].to_numpy()
        swings = find_swings(df, self.swing_left, self.swing_right)
        want = "high" if up else "low"
        lo_i = max(0, n - self.bo_lookback)
        sw = next((s for s in reversed(swings) if s.kind == want and s.idx >= lo_i and s.idx < n - 1), None)
        if sw is None:
            return None
        level = sw.price
        # a poke beyond `level` within the last fail_bars (excluding the current failure bar)
        start = max(sw.idx + 1, n - 1 - self.fail_bars)
        poke_ext = None
        for b in range(start, n - 1):
            if up and high[b] > level:
                poke_ext = high[b] if poke_ext is None else max(poke_ext, high[b])
            elif not up and low[b] < level:
                poke_ext = low[b] if poke_ext is None else min(poke_ext, low[b])
        if poke_ext is None:
            return None
        # the current (last) bar is the FAILURE: closed back on the origin side of the level
        if up and close[n - 1] < level:
            return poke_ext
        if not up and close[n - 1] > level:
            return poke_ext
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
        state = self._state(prior, ema_s.iloc[:-1])
        gate_off = not self.state_gate
        sig_high = float(prior["high"].iloc[-1])
        sig_low = float(prior["low"].iloc[-1])

        # SHORT: failed UPSIDE breakout (fade trapped longs). Gate-on => only when state is bearish.
        if gate_off or state == -1:
            poke = self._failure(prior, up=True)
            if poke is not None:
                trigger = sig_low - self.tick
                if float(candle.low) < trigger:
                    sl = poke + self.tick
                    r = sl - trigger
                    if 0 < r <= self.sl_atr_cap * atr_prev and sl > trigger:
                        if self.trail_atr_k is not None:
                            return Signal(Side.SHORT, stop_loss=sl, trail_atr_k=self.trail_atr_k,
                                          trail_atr=atr_prev, reason="failed-breakout short (trailing)")
                        return Signal(Side.SHORT, stop_loss=sl, take_profit=trigger - self.rr * r,
                                      reason="failed-breakout short (trap fade)")
        # LONG: failed DOWNSIDE breakout (fade trapped shorts).
        if gate_off or state == 1:
            poke = self._failure(prior, up=False)
            if poke is not None:
                trigger = sig_high + self.tick
                if float(candle.high) > trigger:
                    sl = poke - self.tick
                    r = trigger - sl
                    if 0 < r <= self.sl_atr_cap * atr_prev and sl < trigger:
                        if self.trail_atr_k is not None:
                            return Signal(Side.LONG, stop_loss=sl, trail_atr_k=self.trail_atr_k,
                                          trail_atr=atr_prev, reason="failed-breakout long (trailing)")
                        return Signal(Side.LONG, stop_loss=sl, take_profit=trigger + self.rr * r,
                                      reason="failed-breakout long (trap fade)")
        return Signal(Side.FLAT, reason="no failed-breakout")
