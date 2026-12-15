"""Volman "pattern-break combi" strategy (PM/Quant research).

Bob Volman, *Understanding Price Action* (Book1, Ch5). A **combi** = a powerbar
immediately followed by an **inside bar**. Per Book1 p109 a combi by itself is
NEVER a reason to trade — it is only a TIMING tool for an entry inside an
already-qualified breakout. So the tradable event is: a BUILDUP (coiling squeeze
near the 25ema) → a combi at its edge → break of the inside bar, IN LINE with EMA
dominance, with a tight stop just outside the combi and target = rr × stop.

Two generations, one class (select via params):
- **v1** (gates OFF, defaults): combi + dominance + hard bracket only. Verdict R1
  = NO edge (it omits the mandatory buildup gate + strict-inside too tight).
- **v2** (gates ON): buildup_required + loose inside (inside_tol_atr) + frantic_skip
  + adverse round-number magnet skip. See research/volman-combi-v2-prereg.md.

Faithfulness (disclosed, prereg §6): entry modelled as close-based break entered
market at next-bar open (engine has no buy-stop) — conservative. Discretionary
manual exits omitted (hard bracket = conservative floor). Validate ONLY via the
production engine. Essence Gate: research/volman-reference.md §0.
"""
from __future__ import annotations

import math

from hlbot.core.strategy import Context, Strategy
from hlbot.core.types import Candle, Side, Signal
from hlbot.strategies.indicators import atr, ema

_FRANTIC_BAR_ATR = 1.5  # a bar whose range exceeds this×ATR counts as "frantic"


class VolmanCombi(Strategy):
    name = "volman_combi"

    def __init__(
        self,
        *,
        # --- v1 core (unchanged defaults reproduce R1 exactly) ---
        ema_len: int = 25,
        slope_k: int = 5,
        require_dominance: bool = True,
        atr_len: int = 14,
        power_atr_k: float = 1.0,
        power_body_frac: float = 0.6,
        inside_strict: bool = True,
        rr: float = 2.0,
        sl_buf_atr: float = 0.1,
        warmup_bars: int = 120,
        # --- v2 gates (all OFF/permissive by default => identical to v1) ---
        buildup_required: bool = False,
        buildup_win: int = 6,
        buildup_span_atr: float = 2.0,
        buildup_ema_atr: float = 1.0,
        inside_tol_atr: float = 0.0,
        frantic_skip: bool = False,
        frantic_win: int = 10,
        frantic_frac: float = 0.5,
        adverse_skip: bool = False,
        rn_grid_usd: float = 500.0,
        adverse_atr: float = 0.25,
    ) -> None:
        self.ema_len = ema_len
        self.slope_k = slope_k
        self.require_dominance = require_dominance
        self.atr_len = atr_len
        self.power_atr_k = power_atr_k
        self.power_body_frac = power_body_frac
        self.inside_strict = inside_strict
        self.rr = rr
        self.sl_buf_atr = sl_buf_atr
        self._warmup = warmup_bars
        self.buildup_required = buildup_required
        self.buildup_win = buildup_win
        self.buildup_span_atr = buildup_span_atr
        self.buildup_ema_atr = buildup_ema_atr
        self.inside_tol_atr = inside_tol_atr
        self.frantic_skip = frantic_skip
        self.frantic_win = frantic_win
        self.frantic_frac = frantic_frac
        self.adverse_skip = adverse_skip
        self.rn_grid_usd = rn_grid_usd
        self.adverse_atr = adverse_atr

    @property
    def warmup(self) -> int:
        return self._warmup

    def _buildup_ok(self, df, a: float, ema_now: float) -> bool:
        """A tight consolidation (coil/squeeze) near the EMA over the last
        buildup_win bars ending at the inside bar (the combi's context). Span-based
        so the powerbar's own thrust is allowed but the surrounding action must be
        compressed = a real squeeze the combi times, not a combi mid-vertical-run.
        Thresholds TRAIN-calibrated (2020-2022) to ~22% of base combis (Volman
        high-selectivity); TEST untouched. See research/volman-combi-v2-prereg.md."""
        K = self.buildup_win
        win = df.iloc[-(K + 1):-1]  # K bars ending at the inside bar (exclude breakout)
        if len(win) < K:
            return False
        span = float(win["high"].max() - win["low"].min())
        if span >= self.buildup_span_atr * a:  # cluster not tight => no buildup
            return False
        mean_dist = float((win["close"] - ema_now).abs().mean())
        if mean_dist >= self.buildup_ema_atr * a:  # not near the EMA safe base
            return False
        return True

    def _frantic(self, df, a: float) -> bool:
        win = df.iloc[-self.frantic_win:]
        if len(win) < self.frantic_win:
            return False
        rng = (win["high"] - win["low"])
        frac = float((rng > _FRANTIC_BAR_ATR * a).mean())
        return frac > self.frantic_frac

    def _adverse_between(self, entry: float, target: float, a: float) -> bool:
        """True if a round-number grid level sits between entry and target (an
        obstruction to reaching target), at least adverse_atr×ATR away from entry."""
        grid = self.rn_grid_usd
        if grid <= 0:
            return False
        lo, hi = (entry, target) if target > entry else (target, entry)
        buf = self.adverse_atr * a
        # first grid level strictly above lo
        k = math.floor(lo / grid) + 1
        level = k * grid
        while level < hi:
            if abs(level - entry) >= buf:
                return True
            level += grid
        return False

    def on_bar(self, candle: Candle, ctx: Context) -> Signal:
        pos = ctx.position(candle.symbol)
        if pos is not None and pos.side is not Side.FLAT:
            return Signal(pos.side, reason="hold until SL/TP")

        df = ctx.history(candle.symbol)
        if len(df) < self._warmup:
            return Signal(Side.FLAT, reason="warmup")

        a = float(atr(df["high"], df["low"], df["close"], self.atr_len).iloc[-1])
        if a != a or a <= 0:
            return Signal(Side.FLAT, reason="atr nan")

        ema_s = ema(df["close"], self.ema_len)
        ema_now = float(ema_s.iloc[-1])
        ema_prev = float(ema_s.iloc[-1 - self.slope_k])
        if ema_now != ema_now or ema_prev != ema_prev:
            return Signal(Side.FLAT, reason="ema nan")

        # frantic-session skip (v2)
        if self.frantic_skip and self._frantic(df, a):
            return Signal(Side.FLAT, reason="frantic")

        power = df.iloc[-3]
        inside = df.iloc[-2]
        cur = df.iloc[-1]

        p_high, p_low = float(power["high"]), float(power["low"])
        p_open, p_close = float(power["open"]), float(power["close"])
        p_rng = p_high - p_low
        if p_rng <= 0:
            return Signal(Side.FLAT, reason="flat powerbar")
        p_body = abs(p_close - p_open)
        if not ((p_rng >= self.power_atr_k * a) and (p_body >= self.power_body_frac * p_rng)):
            return Signal(Side.FLAT, reason="no powerbar")

        bull_power = p_close > p_open
        bear_power = p_close < p_open

        i_high, i_low = float(inside["high"]), float(inside["low"])
        if self.inside_strict:
            is_inside = (i_high <= p_high) and (i_low >= p_low)
        else:  # loose inside (v2): allow small exceed within inside_tol_atr×ATR (p115)
            tol = self.inside_tol_atr * a
            is_inside = (i_high <= p_high + tol) and (i_low >= p_low - tol)
        if not is_inside:
            return Signal(Side.FLAT, reason="no inside bar")

        # mandatory buildup gate (v2): combi must sit in a qualified squeeze (p109/p13)
        if self.buildup_required and not self._buildup_ok(df, a, ema_now):
            return Signal(Side.FLAT, reason="no buildup")

        c_close = float(cur["close"])
        slope_up = ema_now > ema_prev
        slope_dn = ema_now < ema_prev
        combi_low = min(p_low, i_low)
        combi_high = max(p_high, i_high)

        if bull_power and c_close > i_high:
            bull_dom = (not self.require_dominance) or (slope_up and c_close > ema_now)
            if bull_dom:
                entry = c_close
                sl = combi_low - self.sl_buf_atr * a
                if 0 < sl < entry:
                    tp = entry + self.rr * (entry - sl)
                    if not (self.adverse_skip and self._adverse_between(entry, tp, a)):
                        return Signal(Side.LONG, stop_loss=sl, take_profit=tp,
                                      reason="combi break up")

        if bear_power and c_close < i_low:
            bear_dom = (not self.require_dominance) or (slope_dn and c_close < ema_now)
            if bear_dom:
                entry = c_close
                sl = combi_high + self.sl_buf_atr * a
                if sl > entry > 0:
                    tp = entry - self.rr * (sl - entry)
                    if tp > 0 and not (self.adverse_skip and self._adverse_between(entry, tp, a)):
                        return Signal(Side.SHORT, stop_loss=sl, take_profit=tp,
                                      reason="combi break down")

        return Signal(Side.FLAT, reason="no combi")
