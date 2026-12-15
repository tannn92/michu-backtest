"""Wyckoff + Volume-Profile strategy (PM/Quant-owned).

A highly-selective structural reversal built from the completed Wyckoff research
(`research/wyckoff-models.md`, `research/wyckoff-vp-strategy-skeleton.md`). The first
shippable setup is **T1 — Spring / Upthrust** (Phase C false-break + reclaim), double-
gated by the objective directional features so it only fires when volume-profile bias
AND the Wyckoff-event score agree.

Design contract (matches `Strategy`):
- STATELESS: every bar recomputes from the rolling ``ctx.history()`` window — closed
  bars only, deterministic (ADR #001 backtest==live). No mutable cross-bar state.
- REALISTIC FILL (QA): entry = the signal bar's CLOSE (a price actually printed), taker;
  or, with ``maker_entry``, a resting limit at that close. We never assume a fill at a
  VAL/VPOC touch (price can sit inside a bar's range and never trade there).
- SL / TP from STRUCTURE (Wyckoff 2.0 §5.7.5): SL just beyond the Spring low (a rejection
  zone / LVN); TP at the nearest HVN magnet above (fallback to an R-multiple).

Deferred to a later iteration (kept out to stay selective per the SMC overtrade lesson):
T2 continuation (LPS/BUEC) and the balanced value-area reversion/range trades.
"""
from __future__ import annotations

from hlbot.core.strategy import Context, Strategy
from hlbot.core.types import Candle, Side, Signal
from hlbot.strategies.indicators import atr
from hlbot.strategies.volume_profile import volume_profile, vwap
from hlbot.strategies.wyckoff_features import (
    accumulation_score,
    bias_score,
    va_migration_sign,
)
from hlbot.strategies.wyckoff_gates import (
    detect_lps_long,
    detect_lps_short,
    detect_spring_long,
    detect_spring_short,
)


class WyckoffVPStrategy(Strategy):
    name = "wyckoff_vp"

    def __init__(
        self,
        *,
        struct_window: int = 240,
        session_window: int = 96,
        bins: int = 48,
        acc_theta: float = 0.30,
        bias_veto: float = 0.60,
        bias_theta: float = 0.25,
        mode: str = "t1",
        rr: float = 2.0,
        tp_mode: str = "vpoc",
        atr_len: int = 14,
        sl_buffer_atr: float = 0.25,
        probe: int = 3,
        t2_lookback: int = 10,
        t2_test_atr: float = 0.5,
        t2_entry: str = "legacy",
        sos_vol_mult: float = 1.5,
        sos_range_mult: float = 1.2,
        pullback_vol_mult: float = 0.8,
        vol_ma_len: int = 20,
        pullback_max_bars: int = 6,
        require_range: bool = True,
        range_window: int = 48,
        range_max_drift: float = 0.35,
        require_test: bool = True,
        test_vol_mult: float = 0.8,
        test_range_atr: float = 0.8,
        test_tol_atr: float = 0.3,
        exit_mode: str = "bracket",
        trail_atr_k: float = 3.0,
        maker_entry: bool = False,
        warmup_bars: int | None = None,
    ) -> None:
        if struct_window <= 0 or session_window <= 0:
            raise ValueError("windows must be > 0")
        if mode not in ("t1", "t2", "both"):
            raise ValueError(f"mode must be t1|t2|both, got {mode!r}")
        if exit_mode not in ("bracket", "trail_atr"):
            raise ValueError(f"exit_mode must be bracket|trail_atr, got {exit_mode!r}")
        if t2_entry not in ("legacy", "lps"):
            raise ValueError(f"t2_entry must be legacy|lps, got {t2_entry!r}")
        self.struct_window = struct_window
        self.session_window = session_window
        self.bins = bins
        self.acc_theta = acc_theta
        self.bias_veto = bias_veto
        self.bias_theta = bias_theta
        self.mode = mode
        self.rr = rr
        self.tp_mode = tp_mode
        self.atr_len = atr_len
        self.sl_buffer_atr = sl_buffer_atr
        self.probe = max(1, probe)
        self.t2_lookback = max(2, t2_lookback)
        self.t2_test_atr = t2_test_atr
        self.t2_entry = t2_entry
        self.sos_vol_mult = sos_vol_mult
        self.sos_range_mult = sos_range_mult
        self.pullback_vol_mult = pullback_vol_mult
        self.vol_ma_len = max(2, vol_ma_len)
        self.pullback_max_bars = max(1, pullback_max_bars)
        self.require_range = require_range
        self.range_window = max(4, range_window)
        self.range_max_drift = range_max_drift
        self.require_test = require_test
        self.test_vol_mult = test_vol_mult
        self.test_range_atr = test_range_atr
        self.test_tol_atr = test_tol_atr
        self.exit_mode = exit_mode
        self.trail_atr_k = trail_atr_k
        self.maker_entry = maker_entry
        # Need the structure window plus a little slack for the false-break + ATR.
        self._warmup = warmup_bars if warmup_bars is not None else struct_window + atr_len + 5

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

        vp = volume_profile(df, self.struct_window, self.bins)
        if not vp.is_valid:
            return Signal(Side.FLAT, reason="no-profile")

        a = float(atr(df["high"], df["low"], df["close"], self.atr_len).iloc[-1])
        if not (a == a) or a <= 0:  # NaN/zero ATR
            return Signal(Side.FLAT, reason="atr-nan")

        vw = vwap(df, self.session_window)
        migration = va_migration_sign(df, self.session_window, self.bins)
        acc = accumulation_score(df, vp)
        bias = bias_score(df, vp, vw, migration=migration)

        setups = []
        if self.mode in ("t1", "both"):
            setups += [self._t1_long, self._t1_short]
        if self.mode in ("t2", "both"):
            setups += [self._t2_long, self._t2_short]
        for setup in setups:
            sig = setup(df, candle, vp, a, acc, bias, migration)
            if sig is not None:
                return sig
        return Signal(Side.FLAT, reason="no-setup")

    # -- F3: Phase-B trading-range qualification ------------------------------

    def _has_range(self, df) -> bool:
        """A Spring is only Phase C of a completed accumulation — price must have built a
        trading range (Phase A + B) FIRST. Book1 p95: a poke+reclaim mid-trend is not a
        Spring. Mechanized as a NON-TRENDING recent window: over ``range_window`` bars
        ending just before the probe zone, the net directional drift (mean of the first
        half vs the second half) must be small relative to the band the window spans.

        Scale-free (drift/band), so it needs no per-market threshold, and INDEPENDENT of
        the F1 migration knife-veto (that reads the slow value-area; this reads the local
        structure). A straight trend drifts ~=band (ratio→~0.5); a balanced range drifts
        ~0."""
        hi = df["high"].to_numpy(float)
        lo = df["low"].to_numpy(float)
        cl = df["close"].to_numpy(float)
        end = len(df) - self.probe            # exclude the probe/spring/reclaim bars
        start = end - self.range_window
        if start < 0:
            return False
        band = float(hi[start:end].max() - lo[start:end].min())
        if band <= 0:
            return False
        mid = start + (end - start) // 2
        drift = abs(float(cl[mid:end].mean()) - float(cl[start:mid].mean()))
        return drift <= self.range_max_drift * band

    # -- F6: Spring test before markup ----------------------------------------

    def _test_confirmed(self, df, spring_idx: int, ref: float, spring_vol: float,
                        avg_vol: float, a: float, *, long: bool) -> bool:
        """Book1 p100: a Spring/Upthrust on HIGH/MED volume (supply still present) must be
        followed by a successful TEST before markup — a narrow-range bar on LIGHTER volume
        than the event bar whose extreme HOLDS inside the event (low stays above the spring
        low / high stays below the upthrust high). A LOW-volume event (no supply) needs no
        test and may enter at once ("spring #3").

        Stateless: the test bar lies strictly AFTER the event bar and BEFORE the current
        (entry/markup) bar in the rolling window."""
        if spring_vol <= self.test_vol_mult * avg_vol:
            return True                       # low-volume event: no supply -> enter at once
        hi = df["high"].to_numpy(float)
        lo = df["low"].to_numpy(float)
        vol = df["volume"].to_numpy(float)
        tol = self.test_tol_atr * a
        for j in range(spring_idx + 1, len(df) - 1):
            narrow = (hi[j] - lo[j]) <= self.test_range_atr * a
            lighter = vol[j] < spring_vol
            holds = lo[j] >= ref - tol if long else hi[j] <= ref + tol
            if narrow and lighter and holds:
                return True
        return False

    # -- setups ---------------------------------------------------------------

    def _t1_long(self, df, candle, vp, a, acc, bias, migration):
        """Spring: price pokes below the structure support over the last ``probe`` bars
        then RECLAIMS back into value (signal-bar close above support AND above VAL —
        the "context prevails" rule §5.7.2d). Gated on accumulation evidence.

        F1: the knife-veto uses TREND-HEALTH (VA migration §5.7.3), NOT the price-location
        ``bias_score``. A Spring reclaims while still UNDER the VPOC (value overhead), so
        the trend-following bias is structurally negative there and would veto exactly the
        good deep springs (book 5.7.2d: context prevails over an overhead VPOC). We only
        skip when value is actively migrating DOWN (``migration`` == -1 => falling market),
        i.e. don't catch a knife in a confirmed downtrend.

        F3: also require a prior trading range (Phase A+B) — a poke+reclaim mid-trend is
        not a Spring (``_has_range``)."""
        if not (acc >= self.acc_theta and migration >= -self.bias_veto):
            return None
        if self.require_range and not self._has_range(df):
            return None
        lows = df["low"].to_numpy(float)
        closes = df["close"].to_numpy(float)
        g = detect_spring_long(lows, closes, vp.val,
                               struct_window=self.struct_window, probe=self.probe)
        if g is None:
            return None
        spring_low, spring_idx = g.extreme, g.idx
        entry = float(closes[-1])

        # F6: a hi/med-volume spring must be confirmed by a test bar before entry.
        if self.require_test:
            vols = df["volume"].to_numpy(float)
            avg_vol = float(vols[-self.struct_window : -self.probe].mean())
            if not self._test_confirmed(df, spring_idx, spring_low, float(vols[spring_idx]),
                                        avg_vol, a, long=True):
                return None

        sl = spring_low - self.sl_buffer_atr * a
        if not (sl < entry):
            return None
        risk = entry - sl
        ex = self._exit_kwargs(Side.LONG, self._tp_above(vp, entry, risk), entry, a)
        if ex is None:
            return None
        lim = entry if self.maker_entry else None
        return Signal(Side.LONG, stop_loss=sl, limit_price=lim,
                      reason=f"T1 spring reclaim acc={acc:.2f} bias={bias:.2f}", **ex)

    def _t1_short(self, df, candle, vp, a, acc, bias, migration):
        """Upthrust/UTAD: price pokes above structure resistance then rejects (close back
        below). Gated short. F1: knife-veto on trend-health — skip only when value is
        migrating UP (``migration`` == +1), not on the price-location bias.

        F3: also require a prior trading range (``_has_range``)."""
        if not (acc <= -self.acc_theta and migration <= self.bias_veto):
            return None
        if self.require_range and not self._has_range(df):
            return None
        highs = df["high"].to_numpy(float)
        closes = df["close"].to_numpy(float)
        g = detect_spring_short(highs, closes, vp.vah,
                                struct_window=self.struct_window, probe=self.probe)
        if g is None:
            return None
        utad_high, utad_idx = g.extreme, g.idx
        entry = float(closes[-1])

        # F6: a hi/med-volume upthrust must be confirmed by a test bar before entry.
        if self.require_test:
            vols = df["volume"].to_numpy(float)
            avg_vol = float(vols[-self.struct_window : -self.probe].mean())
            if not self._test_confirmed(df, utad_idx, utad_high, float(vols[utad_idx]),
                                        avg_vol, a, long=False):
                return None

        sl = utad_high + self.sl_buffer_atr * a
        if not (sl > entry):
            return None
        risk = sl - entry
        ex = self._exit_kwargs(Side.SHORT, self._tp_below(vp, entry, risk), entry, a)
        if ex is None:
            return None
        lim = entry if self.maker_entry else None
        return Signal(Side.SHORT, stop_loss=sl, limit_price=lim,
                      reason=f"T1 utad reject acc={acc:.2f} bias={bias:.2f}", **ex)

    # -- LPS/BUEC faithful continuation (book1 Event 6-7; Effort-vs-Result) ----

    def _lps_long(self, df, candle, vp, a, acc, bias, migration):
        """Faithful LPS/BUEC long — Wyckoff's #1 (lowest-risk) continuation, defined by
        VOLUME (Effort-vs-Result), not by price alone. Four ingredients over CLOSED bars:
        (1) a volume-backed wide SOS bar breaks the creek; (2) a no-resupply holding pullback
        (volume drying, ranges narrow, closes stay above the creek); (3) a rising-volume wide
        SOS entry bar closing in its upper third; (4) SL below both the LPS low and the creek.
        No look-ahead: every read is a suffix ending at the current (closed) bar.

        The structural detection lives in ``wyckoff_gates.detect_lps_long`` (shared with the
        graded footprint scorer); this method only maps its result to a sized/exited Signal."""
        highs = df["high"].to_numpy(float)
        lows = df["low"].to_numpy(float)
        closes = df["close"].to_numpy(float)
        vols = df["volume"].to_numpy(float)
        ranges = highs - lows
        g = detect_lps_long(
            highs, lows, closes, vols, ranges, a,
            struct_window=self.struct_window, t2_lookback=self.t2_lookback,
            pullback_max_bars=self.pullback_max_bars, atr_len=self.atr_len,
            vol_ma_len=self.vol_ma_len, sos_range_mult=self.sos_range_mult,
            sos_vol_mult=self.sos_vol_mult, pullback_vol_mult=self.pullback_vol_mult,
            t2_test_atr=self.t2_test_atr,
        )
        if g is None:
            return None
        resistance, lps_low, entry = g.level, g.pivot, g.entry
        sl = min(resistance, lps_low) - self.sl_buffer_atr * a
        if not (sl < entry):
            return None
        risk = entry - sl
        ex = self._exit_kwargs(Side.LONG, self._tp_above(vp, entry, risk), entry, a)
        if ex is None:
            return None
        lim = resistance if self.maker_entry else None
        return Signal(Side.LONG, stop_loss=sl, limit_price=lim,
                      reason=f"LPS long SOS@{resistance:.2f} lps={lps_low:.2f}", **ex)

    def _lpsy_short(self, df, candle, vp, a, acc, bias, migration):
        """Mirror LPSY/FTI short: a volume-backed wide SOW breaks support, a no-resupply
        pullback holds BELOW the broken support, then a rising-volume wide SOW bar closing in
        its lower third triggers the entry. SL above the LPSY high and the broken support.

        Structural detection is ``wyckoff_gates.detect_lps_short`` (shared with the scorer)."""
        highs = df["high"].to_numpy(float)
        lows = df["low"].to_numpy(float)
        closes = df["close"].to_numpy(float)
        vols = df["volume"].to_numpy(float)
        ranges = highs - lows
        g = detect_lps_short(
            highs, lows, closes, vols, ranges, a,
            struct_window=self.struct_window, t2_lookback=self.t2_lookback,
            pullback_max_bars=self.pullback_max_bars, atr_len=self.atr_len,
            vol_ma_len=self.vol_ma_len, sos_range_mult=self.sos_range_mult,
            sos_vol_mult=self.sos_vol_mult, pullback_vol_mult=self.pullback_vol_mult,
            t2_test_atr=self.t2_test_atr,
        )
        if g is None:
            return None
        support, lpsy_high, entry = g.level, g.pivot, g.entry
        sl = max(support, lpsy_high) + self.sl_buffer_atr * a
        if not (sl > entry):
            return None
        risk = sl - entry
        ex = self._exit_kwargs(Side.SHORT, self._tp_below(vp, entry, risk), entry, a)
        if ex is None:
            return None
        lim = support if self.maker_entry else None
        return Signal(Side.SHORT, stop_loss=sl, limit_price=lim,
                      reason=f"LPSY short SOW@{support:.2f} lpsy={lpsy_high:.2f}", **ex)

    def _t2_long(self, df, candle, vp, a, acc, bias, migration):
        """Continuation (LPS/BUEC, §5.8.3): price has BROKEN OUT above the value area
        and now TESTS the upper edge (VAH) and HOLDS above it. Trend-following — gated on
        a POSITIVE VP bias (buyers in control, opposite of the T1 reversal gate).

        ``accumulation_score`` is deliberately NOT gated here — a continuation retest (new
        high then a pullback closing below the prior high) reads as a local upthrust to the
        reversal-event score and would wrongly veto the trend; bias is the right filter.

        ``t2_entry="lps"`` swaps in the faithful volume-defined LPS/BUEC path; the default
        ``"legacy"`` keeps this generic breakout-retest byte-for-byte (regression guard)."""
        if self.t2_entry == "lps":
            return self._lps_long(df, candle, vp, a, acc, bias, migration)
        if not (bias >= self.bias_theta):
            return None
        highs = df["high"].to_numpy(float)
        lows = df["low"].to_numpy(float)
        closes = df["close"].to_numpy(float)
        body = highs[-self.struct_window : -self.t2_lookback]
        if body.size == 0:
            return None
        # Breakout reference = the prior STRUCTURE high (range top), not the VA edge:
        # ~32% of a range sits above VAH by construction, so a VAH poke is noise. A real
        # continuation breaks ABOVE the prior range high, then retests that broken level.
        resistance = float(body.max())
        broke = float(highs[-self.t2_lookback :].max()) > resistance
        tol = self.t2_test_atr * a
        last_low = float(lows[-1])
        entry = float(closes[-1])
        # test the broken level from above and HOLD: wick back near it but close above it.
        if not (broke and last_low <= resistance + tol and entry > resistance):
            return None
        sl = min(resistance - self.sl_buffer_atr * a, last_low - 0.1 * a)
        if not (sl < entry):
            return None
        risk = entry - sl
        ex = self._exit_kwargs(Side.LONG, self._tp_above(vp, entry, risk), entry, a)
        if ex is None:
            return None
        lim = entry if self.maker_entry else None
        return Signal(Side.LONG, stop_loss=sl, limit_price=lim,
                      reason=f"T2 cont. test@VAH bias={bias:.2f}", **ex)

    def _t2_short(self, df, candle, vp, a, acc, bias, migration):
        """Mirror: breakdown below the prior range support, retest it and hold below.

        ``t2_entry="lps"`` swaps in the faithful LPSY/FTI path (default ``"legacy"`` unchanged)."""
        if self.t2_entry == "lps":
            return self._lpsy_short(df, candle, vp, a, acc, bias, migration)
        if not (bias <= -self.bias_theta):
            return None
        highs = df["high"].to_numpy(float)
        lows = df["low"].to_numpy(float)
        closes = df["close"].to_numpy(float)
        body = lows[-self.struct_window : -self.t2_lookback]
        if body.size == 0:
            return None
        support = float(body.min())
        broke = float(lows[-self.t2_lookback :].min()) < support
        tol = self.t2_test_atr * a
        last_high = float(highs[-1])
        entry = float(closes[-1])
        if not (broke and last_high >= support - tol and entry < support):
            return None
        sl = max(support + self.sl_buffer_atr * a, last_high + 0.1 * a)
        if not (sl > entry):
            return None
        risk = sl - entry
        ex = self._exit_kwargs(Side.SHORT, self._tp_below(vp, entry, risk), entry, a)
        if ex is None:
            return None
        lim = entry if self.maker_entry else None
        return Signal(Side.SHORT, stop_loss=sl, limit_price=lim,
                      reason=f"T2 cont. test@VAL bias={bias:.2f}", **ex)

    # -- exit selection -------------------------------------------------------

    def _exit_kwargs(self, side: Side, tp: float, entry: float, a: float) -> dict | None:
        """Signal exit fields per ``exit_mode``. ``trail_atr``: drop the structural TP and
        attach the trailing params (broker rides the markup, ratcheting behind the extreme
        by ``trail_atr_k * ATR``). ``bracket`` (default): keep the structural TP, but reject
        the setup when it lands on the wrong side of entry (unchanged from the fixed path).
        Returns ``None`` to veto the setup (bracket TP invalid)."""
        if self.exit_mode == "trail_atr":
            return {"take_profit": None, "trail_atr_k": self.trail_atr_k, "trail_atr": a}
        ok = tp > entry if side is Side.LONG else tp < entry
        if not ok:
            return None
        return {"take_profit": tp, "trail_atr_k": None, "trail_atr": None}

    # -- targets --------------------------------------------------------------

    def _tp_above(self, vp, entry: float, risk: float) -> float:
        """Long target. ``tp_mode``: 'vpoc'/'vah' = reversion-to-value (book §5.8.1
        "min target = VPOC, max = opposite extreme"); 'hvn' = nearest HVN magnet;
        'rr' = R-multiple. All fall back to the R-multiple when the level isn't above.

        F2: every level branch enforces a min-RR floor of 1R (target must be at least
        ``risk`` above entry) — else the R-multiple ``rr_tp`` — so a near VPOC/VAH at a
        deep-spring entry (large risk) can't hand back a sub-1R, negative-EV target."""
        rr_tp = entry + self.rr * risk
        if self.tp_mode == "rr":
            return rr_tp
        if self.tp_mode == "vpoc":
            return vp.vpoc if vp.vpoc - entry >= risk else rr_tp
        if self.tp_mode == "vah":
            return vp.vah if vp.vah - entry >= risk else rr_tp
        above = [h for h in vp.hvn if h > entry + 0.1 * risk]
        if above:
            nearest = min(above)
            return nearest if (nearest - entry) >= risk else rr_tp
        return rr_tp

    def _tp_below(self, vp, entry: float, risk: float) -> float:
        rr_tp = entry - self.rr * risk
        if self.tp_mode == "rr":
            return rr_tp
        if self.tp_mode == "vpoc":
            return vp.vpoc if entry - vp.vpoc >= risk else rr_tp
        if self.tp_mode == "vah":  # symmetric: short reverts down to VAL
            return vp.val if entry - vp.val >= risk else rr_tp
        below = [h for h in vp.hvn if h < entry - 0.1 * risk]
        if below:
            nearest = max(below)
            return nearest if (entry - nearest) >= risk else rr_tp
        return rr_tp
