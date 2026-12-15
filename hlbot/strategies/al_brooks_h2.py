"""Al Brooks with-trend H2/L2 pullback (S1) — pre-registered research model (PM/Quant).

Faithful mechanization of Brooks' signature *highest-probability with-trend entry*: in a
confirmed strong trend, buy the **H2** (long) / sell the **L2** (short) of a two-legged (ABC)
pullback that tests the 20-EMA and then resumes. Pre-registration + design contract:
``research/al-brooks-s1-prereg.md`` (+ ``research/al-brooks-reference.md`` §0/§0.1/§5.x), QA
FULL COUNTERSIGN 2026-07-02 (commit ebdd950). NO edge is claimed until it clears the QA
honesty-gate on the production engine.

What makes it FAITHFUL (and NOT a clone of ``trend_pullback``):
- **EMA = 20** (the Brooks trend gauge), NOT EMA-200.
- **Entry = a buy-STOP confirmation** (price must resume UP through the H2 signal-bar high),
  NOT a limit/market-on-formation entry.
- **NO signal-bar-quality gate on the with-trend entry** (anti-trap B5: the strongest trends
  have WEAK with-trend signal bars, so a quality filter would drop the best trends). We do NOT
  reuse ``bullish_engulfing``/``pinbar`` — the ABC leg-count + state gate replace it.
- **H2/L2 = an ABC leg count** (A=leg1, B=the H1/L1 turn, C=leg2), not a bare "2nd higher-high
  bar"; the count resets each pullback, and if the trend RESUMES (price exceeds the prior swing
  extreme) the setup is void (H3 rule).
- **Market-state HARD-GATE is a required INPUT** (§0.1 #5/#6): with-trend entries fire ONLY in a
  confirmed trend; ``state_gate=False`` (the S1-B variant) disables it to isolate its contribution.

Buy-STOP fill model (IMPORTANT — QA honesty-gate H2). The SimBroker has no native stop-entry
order type (a resting *limit* fills on a touch from the *other* side, the opposite of a stop). So
the buy-stop is modelled at the strategy level, look-ahead-free and pessimistically:
  bar (N-1) = the H2 signal bar → arm entry trigger = its high (+ ``tick``).
  bar N      = confirmation: if ``high[N] > trigger`` the buy-stop would have fired during bar N.
  emit a market LONG on bar N → the engine fills it at bar (N+1) OPEN ± slippage (taker).
This keeps the *confirmation* (the essence of the buy-stop) but realizes the fill ~1 bar later
and at the open rather than at the trigger price — a conservative approximation of Brooks' entry
(the continuation gap it pays ≈ the ~2-tick stop slippage Brooks quantifies). Flagged to QA; if a
true stop-entry order is added to the engine (Risk/Core) this model can tighten.
"""
from __future__ import annotations

import pandas as pd

from hlbot.core.strategy import Context, Strategy
from hlbot.core.types import Candle, Side, Signal
from hlbot.strategies.indicators import atr, ema
from hlbot.strategies.structure import find_swings


class AlBrooksH2(Strategy):
    name = "al_brooks_h2"

    def __init__(
        self,
        *,
        ema_len: int = 20,
        slope_lookback: int = 10,
        above_lookback: int = 20,
        above_min: int = 12,
        retrace_max: float = 0.75,
        ema_atr_k: float = 0.5,
        atr_len: int = 14,
        rr: float = 1.0,
        trail_atr_k: float | None = None,
        sl_atr_cap: float = 2.0,
        tick: float = 0.0,
        barbwire_lookback: int = 5,
        barbwire_overlap: float = 0.6,
        barbwire_min: int = 3,
        big_bar_atr: float = 1.5,
        swing_left: int = 3,
        swing_right: int = 3,
        state_gate: bool = True,
        strong_trend_proxy: bool = True,
    ) -> None:
        # -- trend gauge + state gate (§2 G1–G4) --
        self.ema_len = ema_len
        self.slope_lookback = slope_lookback
        self.above_lookback = above_lookback
        self.above_min = above_min
        self.barbwire_lookback = barbwire_lookback
        self.barbwire_overlap = barbwire_overlap
        self.barbwire_min = barbwire_min
        self.big_bar_atr = big_bar_atr
        self.state_gate = state_gate            # False => S1-B (drop the gate)
        self.strong_trend_proxy = strong_trend_proxy  # G4 (A-variant only)
        # -- entry (§3) --
        self.retrace_max = retrace_max
        self.ema_atr_k = ema_atr_k
        self.atr_len = atr_len
        self.tick = tick
        self.swing_left = swing_left
        self.swing_right = swing_right
        # -- bracket (§4) --
        self.rr = rr
        # trailing exit (Brooks' real with-trend management, exploratory variant): when set, ride the
        # trend — the broker ratchets the stop trail_atr_k*ATR behind the running extreme and ignores
        # the fixed take-profit. None => fixed rr bracket (the pre-registered primary path).
        self.trail_atr_k = trail_atr_k
        self.sl_atr_cap = sl_atr_cap

    @property
    def warmup(self) -> int:
        # need EMA + swing confirmation + a couple of legs of pullback history
        return max(self.ema_len, self.above_lookback, self.atr_len) + 40

    # -- state gate (§2 G1–G4) -------------------------------------------------

    def _state(self, df: pd.DataFrame, ema_s: pd.Series, atr_v: float) -> int:
        """Return +1 (bull state), -1 (bear state), 0 (no-trade). ``state_gate=False`` => always
        neutral-permissive (both directions allowed for the S1-B attribution variant)."""
        if not self.state_gate:
            return 0  # sentinel: caller treats 0-with-gate-off as "either direction allowed"
        close = df["close"]
        e_now, e_prev = ema_s.iloc[-1], ema_s.iloc[-1 - self.slope_lookback]
        above = int((close.iloc[-self.above_lookback:] > ema_s.iloc[-self.above_lookback:]).sum())
        below = int((close.iloc[-self.above_lookback:] < ema_s.iloc[-self.above_lookback:]).sum())
        bull = e_now > e_prev and above >= self.above_min
        bear = e_now < e_prev and below >= self.above_min
        if not (bull or bear):
            return 0
        # G2 not barb-wire: >= barbwire_min of the last N bars overlap heavily (incl a doji-ish bar)
        if self._barbwire(df, atr_v):
            return 0
        # G3 not post-big-2-sided shock: last 3 bars must not hold BOTH a big bull and big bear body
        if self._big_two_sided(df, atr_v):
            return 0
        # G4 strong-trend proxy (A-variant): no two consecutive closes on opposite sides of the EMA
        if self.strong_trend_proxy and self._ema_whipsaw(df, ema_s):
            return 0
        return 1 if bull else -1

    def _barbwire(self, df: pd.DataFrame, atr_v: float) -> bool:
        w = df.iloc[-self.barbwire_lookback:]
        if len(w) < self.barbwire_lookback or atr_v <= 0:
            return False
        rng = (w["high"] - w["low"]).to_numpy()
        body = (w["close"] - w["open"]).abs().to_numpy()
        # doji-ish = body < 30% of its range; overlapping = small range relative to ATR (tight)
        doji = (body < 0.3 * rng).sum()
        tight = (rng < self.barbwire_overlap * atr_v).sum()
        return bool(doji >= 1 and tight >= self.barbwire_min)

    def _big_two_sided(self, df: pd.DataFrame, atr_v: float) -> bool:
        w = df.iloc[-3:]
        if atr_v <= 0:
            return False
        body = (w["close"] - w["open"]).to_numpy()
        big_bull = ((body > 0) & (body.__abs__() > self.big_bar_atr * atr_v)).any()
        big_bear = ((body < 0) & (body.__abs__() > self.big_bar_atr * atr_v)).any()
        return bool(big_bull and big_bear)

    def _ema_whipsaw(self, df: pd.DataFrame, ema_s: pd.Series) -> bool:
        c = df["close"].iloc[-self.above_lookback:].to_numpy()
        e = ema_s.iloc[-self.above_lookback:].to_numpy()
        side = (c > e).astype(int) - (c < e).astype(int)  # +1 above, -1 below, 0 on
        for i in range(1, len(side)):
            o = df["open"].iloc[-self.above_lookback:].to_numpy()
            # two CONSECUTIVE trend-bar closes on opposite sides of the EMA
            if side[i] != 0 and side[i - 1] != 0 and side[i] == -side[i - 1]:
                # only count when both bars are trend bars (real body)
                if abs(c[i] - o[i]) > 0 and abs(c[i - 1] - o[i - 1]) > 0:
                    return True
        return False

    # -- ABC H2/L2 detection (§3, H3) ------------------------------------------

    def _is_h2_long(self, df: pd.DataFrame, ema_now: float, atr_v: float) -> bool:
        """Is the LAST bar of ``df`` a valid H2 (bull) signal bar? Causal — uses only these bars."""
        return self._is_leg2(df, ema_now, atr_v, bull=True)

    def _is_l2_short(self, df: pd.DataFrame, ema_now: float, atr_v: float) -> bool:
        return self._is_leg2(df, ema_now, atr_v, bull=False)

    def _is_leg2(self, df: pd.DataFrame, ema_now: float, atr_v: float, *, bull: bool) -> bool:
        n = len(df)
        c = n - 1  # candidate H2/L2 signal bar = last row
        high = df["high"].to_numpy()
        low = df["low"].to_numpy()
        # the H2 bar itself must be a higher-high bar (L2 = lower-low bar)
        if bull and not (high[c] > high[c - 1]):
            return False
        if not bull and not (low[c] < low[c - 1]):
            return False
        # locate the impulse swing extreme the pullback comes off (last confirmed swing, idx < c)
        swings = find_swings(df, self.swing_left, self.swing_right)
        want = "high" if bull else "low"
        anti = "low" if bull else "high"
        sh = next((s for s in reversed(swings) if s.kind == want and s.idx < c), None)
        if sh is None:
            return False
        # impulse start = the prior opposite swing before sh (for retrace denominator)
        imp = next((s for s in reversed(swings) if s.kind == anti and s.idx < sh.idx), None)
        if imp is None:
            return False
        seg_hi = high[sh.idx + 1: c + 1]
        seg_lo = low[sh.idx + 1: c + 1]
        if len(seg_hi) == 0:
            return False
        if bull:
            # H3 no-resume: pullback stayed BELOW the swing high (else trend resumed => void)
            if high[c] >= sh.price or seg_hi.max() >= sh.price:
                return False
            pullback_low = seg_lo.min()
            # EMA test: pullback dipped to within k*ATR of (or below) the EMA
            if not (pullback_low <= ema_now + self.ema_atr_k * atr_v):
                return False
            # retrace < retrace_max of the impulse leg
            leg = sh.price - imp.price
            if leg <= 0 or (sh.price - pullback_low) / leg >= self.retrace_max:
                return False
            return self._h2_count(high, low, sh.idx, c, bull=True)
        else:
            if low[c] <= sh.price or seg_lo.min() <= sh.price:
                return False
            pullback_high = seg_hi.max()
            if not (pullback_high >= ema_now - self.ema_atr_k * atr_v):
                return False
            leg = imp.price - sh.price
            if leg <= 0 or (pullback_high - sh.price) / leg >= self.retrace_max:
                return False
            return self._h2_count(high, low, sh.idx, c, bull=False)

    def _h2_count(self, high, low, sh_idx: int, c: int, *, bull: bool) -> bool:
        """Brooks bar-count: H1 = first higher-high bar in the pullback; after price makes a lower
        low than the H1 bar, H2 = the next higher-high bar. Returns True iff bar ``c`` is that H2.
        Mirror (L1/L2) for bear. Count is over the pullback window (sh_idx, c]."""
        h1 = None
        resumed = False
        for i in range(sh_idx + 1, c + 1):
            if bull:
                if h1 is None:
                    if high[i] > high[i - 1]:
                        h1 = i
                elif not resumed:
                    if low[i] < low[h1]:
                        resumed = True
                else:
                    if high[i] > high[i - 1]:
                        return i == c
            else:
                if h1 is None:
                    if low[i] < low[i - 1]:
                        h1 = i
                elif not resumed:
                    if high[i] > high[h1]:
                        resumed = True
                else:
                    if low[i] < low[i - 1]:
                        return i == c
        return False

    # -- per-bar decision ------------------------------------------------------

    def on_bar(self, candle: Candle, ctx: Context) -> Signal:
        df = ctx.history(candle.symbol)
        if len(df) < self.warmup:
            return Signal(Side.FLAT, reason="warmup")
        pos = ctx.position(candle.symbol)
        if pos is not None and pos.side is not Side.FLAT:
            return Signal(pos.side, reason="hold until SL/TP")

        ema_s = ema(df["close"], self.ema_len)
        atr_v = float(atr(df["high"], df["low"], df["close"], self.atr_len).iloc[-1])
        if atr_v != atr_v or atr_v <= 0:
            return Signal(Side.FLAT, reason="atr nan")

        # Buy-STOP confirmation model: the H2/L2 signal bar is the PRIOR bar (df[:-1]); THIS bar
        # confirms if price broke through its extreme. State gate is checked at the signal bar.
        prior = df.iloc[:-1]
        if len(prior) < self.warmup:
            return Signal(Side.FLAT, reason="warmup")
        ema_prev = float(ema_s.iloc[-2])
        atr_prev = float(atr(prior["high"], prior["low"], prior["close"], self.atr_len).iloc[-1])
        if atr_prev != atr_prev or atr_prev <= 0:
            return Signal(Side.FLAT, reason="atr nan")
        state = self._state(prior, ema_s.iloc[:-1], atr_prev)
        gate_off = not self.state_gate

        cur_high = float(candle.high)
        cur_low = float(candle.low)
        sig_high = float(prior["high"].iloc[-1])
        sig_low = float(prior["low"].iloc[-1])

        # LONG: prior bar an H2 in a bull state (or gate off) + this bar breaks its high.
        if (gate_off or state == 1) and self._is_h2_long(prior, ema_prev, atr_prev):
            trigger = sig_high + self.tick
            if cur_high > trigger:
                sl = sig_low - self.tick
                r = trigger - sl
                if 0 < r <= self.sl_atr_cap * atr_prev and sl < trigger:
                    if self.trail_atr_k is not None:
                        return Signal(Side.LONG, stop_loss=sl, trail_atr_k=self.trail_atr_k,
                                      trail_atr=atr_prev, reason="al_brooks H2 long (trailing)")
                    tp = trigger + self.rr * r
                    return Signal(Side.LONG, stop_loss=sl, take_profit=tp,
                                  reason="al_brooks H2 long (buy-stop confirmed)")
        # SHORT mirror (L2).
        if (gate_off or state == -1) and self._is_l2_short(prior, ema_prev, atr_prev):
            trigger = sig_low - self.tick
            if cur_low < trigger:
                sl = sig_high + self.tick
                r = sl - trigger
                if 0 < r <= self.sl_atr_cap * atr_prev and sl > trigger:
                    if self.trail_atr_k is not None:
                        return Signal(Side.SHORT, stop_loss=sl, trail_atr_k=self.trail_atr_k,
                                      trail_atr=atr_prev, reason="al_brooks L2 short (trailing)")
                    tp = trigger - self.rr * r
                    return Signal(Side.SHORT, stop_loss=sl, take_profit=tp,
                                  reason="al_brooks L2 short (sell-stop confirmed)")
        return Signal(Side.FLAT, reason="no H2/L2")
