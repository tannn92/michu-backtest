"""Wyckoff Footprint-Scoring — graded entries (structure gate + modern-effort score).

Replaces the boolean knife-edge of ``wyckoff_vp`` with a 0–100 score: the STRUCTURE gate
(reused from ``wyckoff_gates``) is a hard boolean; the modern-effort footprints (CVD/OI/
funding via ``features.footprints``) grade conviction on top and NEVER override a failed gate.

The exact sub-score formulas, weights and thresholds are FROZEN in the pre-registration
``research/wyckoff-footprint-prereg.md`` §3.1 (QA-countersigned) — this module must match it
byte-for-byte; any change is a NEW hypothesis (falsifiability). Numbers are hard-coded (not
config) precisely so they cannot silently drift from the pre-reg.

Renormalize rule (pre-reg §1): a term whose effort input is NaN degrades to ``None`` and is
DROPPED from both the numerator and the denominator (score stays 0–100 over available terms) —
never fabricated as a zero. The CVD term (T2 for Spring, S1 for SOS) is REQUIRED: if its input
is absent (``None``) there is no scored entry (we are testing whether effort adds edge — no
effort ⇒ no scored trade). A present-but-non-positive CVD term scores 0 but does NOT block.
"""
from __future__ import annotations

import numpy as np

from hlbot.core.strategy import Context, Strategy
from hlbot.core.types import Candle, Side, Signal
from hlbot.features.footprints import (
    close_position,
    decile_rank,
    divergence_long,
    oi_delta_pct,
    vol_ratio,
    window_sum,
    zscore,
)
from hlbot.strategies.indicators import atr
from hlbot.strategies.volume_profile import volume_profile
from hlbot.strategies.wyckoff_gates import detect_lps_long, detect_spring_long

# Frozen weights (pre-reg §3), sum to 100 each.
SPRING_W = {"t1": 20.0, "t2": 30.0, "t3": 20.0, "t4": 20.0, "t5": 10.0}
# S4 (narrow-range hold) REMOVED 2026-07-01 (pre-backtest defect fix): it was redundant with the
# gate (which already enforces the narrow hold) → constant post-gate. Weight redistributed to the
# 3 discriminating effort terms 40/30/30 (pre-reg §3.1). Narrow-range stays MANDATORY via the gate.
SOS_W = {"s1": 40.0, "s2": 30.0, "s3": 30.0}
# Frozen windows / thresholds (pre-reg §3.1/§4).
CVD_SIGMA_WIN = 20
FUNDING_DECILE_WIN = 90
DIVERGENCE_LOOKBACK = 10
DEFAULT_THR = 60.0


def _clamp01(x: float) -> float:
    return 0.0 if x < 0.0 else 1.0 if x > 1.0 else x


def _renormalize(terms: list[tuple[float | None, float]]) -> float | None:
    """Score 0–100 over the AVAILABLE terms only (drop ``None`` from num AND denom)."""
    avail = [(s, w) for s, w in terms if s is not None]
    tw = sum(w for _, w in avail)
    if tw <= 0:
        return None
    return 100.0 * sum(s for s, _ in avail) / tw


def spring_score(highs, lows, closes, vols, cvd_cum, cvd_delta, oi, funding, gate, *,
                 vol_ma_len: int, divergence_lookback: int = DIVERGENCE_LOOKBACK,
                 funding_win: int = FUNDING_DECILE_WIN,
                 weights: dict | None = None) -> float | None:
    """SpringScore 0–100 per pre-reg §3.1, gated by a passed Spring (``gate.idx`` = break bar
    ``b``). ``None`` ⇒ no scored entry (CVD term absent). ``cvd_cum`` = cumulative CVD (for the
    absorption divergence), ``cvd_delta`` = per-bar delta (for the break→recovery sum).

    ``weights`` overrides the FROZEN weight vector for the pre-reg §5 robustness sweep ONLY
    (equal-weight baseline / ±20% perturbation); ``None`` uses ``SPRING_W`` — the frozen default
    is byte-identical, so this never changes the pre-registered scorer."""
    w = weights or SPRING_W
    n = len(closes)
    b, cur = gate.idx, n - 1

    # T2 CVD/divergence (REQUIRED). full if cd>0 & absorption divergence; half if cd>0; else 0.
    cd = window_sum(cvd_delta, b, cur)
    if cd is None:
        return None
    div = False
    lo = max(0, b - divergence_lookback)
    if lo < b:
        psl_idx = lo + int(np.argmin(lows[lo:b]))            # lowest swing-low in [b−10..b−1]
        div = divergence_long(lows, cvd_cum, psl_idx, b)     # low@b < swing-low AND cvd_cum higher
    t2 = w["t2"] if (cd > 0 and div) else w["t2"] / 2.0 if cd > 0 else 0.0

    # T1 low-vol break.
    vr = vol_ratio(vols, b, vol_ma_len=vol_ma_len)
    t1 = w["t1"] * _clamp01((1.2 - vr) / 0.4) if vr is not None else None
    # T3 OI drop on the break.
    od = oi_delta_pct(oi, b - 1, b) if b >= 1 else None
    t3 = w["t3"] * _clamp01((-od) / 0.03) if od is not None else None
    # T4 recovery strength.
    cp = close_position(highs[cur], lows[cur], closes[cur])
    t4 = w["t4"] * _clamp01((cp - 1.0 / 3.0) / (1.0 / 3.0)) if cp is not None else None
    # T5 funding extreme-negative.
    dr = decile_rank(funding, cur, window=funding_win)
    t5 = w["t5"] * _clamp01((0.5 - dr) / 0.4) if dr is not None else None

    return _renormalize([(t1, w["t1"]), (t2, w["t2"]), (t3, w["t3"]), (t4, w["t4"]), (t5, w["t5"])])


def sos_score(vols, cvd_delta, oi, gate, *,
              cvd_sigma_win: int = CVD_SIGMA_WIN, weights: dict | None = None) -> float | None:
    """SOS/LPSScore 0–100 per pre-reg §3.1 (3 terms; S4 removed), gated by a passed SOS/LPS
    (``gate.thrust_idx`` = ``t``, ``gate.thrust_vol`` = SOS-bar volume). ``None`` ⇒ no scored
    entry (CVD term absent). Only volume + effort are read — the narrow-range hold and the
    creek-hold are already guaranteed by the gate (not re-scored).

    ``weights`` overrides the FROZEN vector for the pre-reg §5 robustness sweep ONLY; ``None``
    uses ``SOS_W`` (byte-identical default)."""
    w = weights or SOS_W
    n = len(vols)
    t, cur = gate.thrust_idx, n - 1
    sos_vol = gate.thrust_vol

    # S1 rising CVD (REQUIRED).
    z = zscore(cvd_delta, t, window=cvd_sigma_win)
    if z is None:
        return None
    s1 = w["s1"] * _clamp01(z / 1.0)

    # S2 OI expansion.
    od = oi_delta_pct(oi, t - 1, t) if t >= 1 else None
    s2 = w["s2"] * _clamp01(od / 0.03) if od is not None else None
    # S3 drying volume on the pullback — pullback = (t+1 .. cur-1), from the gate window.
    # An empty pullback / non-positive thrust is UNMEASURABLE → degrade to None (dropped), never
    # fabricate a full score (pre-reg §1 'never fabricate'; QA hardening). Post-gate this can't
    # occur, but the pure function must not silently inflate if called outside the gate coupling.
    pb_vol = np.asarray(vols[t + 1:cur], dtype=float)
    if pb_vol.size == 0 or sos_vol <= 0:
        s3 = None
    else:
        s3 = w["s3"] * _clamp01((1.0 - float(pb_vol.max()) / sos_vol) / 0.2)

    return _renormalize([(s1, w["s1"]), (s2, w["s2"]), (s3, w["s3"])])


class WyckoffScoreStrategy(Strategy):
    """Graded Wyckoff footprint strategy (Phase-1 LONG: Spring + SOS/LPS on BTC).

    Per bar: structure GATE (``wyckoff_gates``) → effort SCORE 0–100 (``spring_score``/
    ``sos_score`` over ``ctx.features()``) → enter LONG when ``score ≥ threshold``. Effort never
    overrides a failed gate; a bar with no effort data (all-NaN features) yields a ``None`` CVD
    term ⇒ no scored entry (we are testing whether modern effort adds edge). Exit = trailing ATR.
    Numbers are frozen by ``research/wyckoff-footprint-prereg.md`` (weights/thresholds live in the
    scorer, not here). Research/backtest only — no live promotion.
    """

    name = "wyckoff_score"

    def __init__(
        self, *, struct_window: int = 60, bins: int = 40, atr_len: int = 14, probe: int = 5,
        t2_lookback: int = 10, pullback_max_bars: int = 6, vol_ma_len: int = 20,
        sos_range_mult: float = 1.2, sos_vol_mult: float = 1.5, pullback_vol_mult: float = 0.8,
        t2_test_atr: float = 0.6, spring_thr: float = DEFAULT_THR, sos_thr: float = DEFAULT_THR,
        sl_buffer_atr: float = 0.5, trail_atr_k: float = 3.0, maker_entry: bool = False,
        cvd_sigma_win: int = CVD_SIGMA_WIN, funding_decile_win: int = FUNDING_DECILE_WIN,
        divergence_lookback: int = DIVERGENCE_LOOKBACK, warmup_bars: int | None = None,
        spring_weights: dict | None = None, sos_weights: dict | None = None,
    ) -> None:
        self.struct_window = struct_window
        self.bins = bins
        self.atr_len = atr_len
        self.probe = probe
        self.t2_lookback = t2_lookback
        self.pullback_max_bars = pullback_max_bars
        self.vol_ma_len = vol_ma_len
        self.sos_range_mult = sos_range_mult
        self.sos_vol_mult = sos_vol_mult
        self.pullback_vol_mult = pullback_vol_mult
        self.t2_test_atr = t2_test_atr
        self.spring_thr = spring_thr
        self.sos_thr = sos_thr
        self.sl_buffer_atr = sl_buffer_atr
        self.trail_atr_k = trail_atr_k
        self.maker_entry = maker_entry
        self.cvd_sigma_win = cvd_sigma_win
        self.funding_decile_win = funding_decile_win
        self.divergence_lookback = divergence_lookback
        # §5 robustness sweep overrides (equal-weight / perturbation); None = frozen pre-reg vector.
        self.spring_weights = spring_weights
        self.sos_weights = sos_weights
        self._warmup = warmup_bars if warmup_bars is not None else (
            max(struct_window, vol_ma_len + t2_lookback, funding_decile_win) + atr_len + 5
        )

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
        if not (a == a) or a <= 0:
            return Signal(Side.FLAT, reason="atr-nan")

        highs = df["high"].to_numpy(float)
        lows = df["low"].to_numpy(float)
        closes = df["close"].to_numpy(float)
        vols = df["volume"].to_numpy(float)
        ranges = highs - lows
        eff = ctx.features(candle.symbol)
        cvd = eff["cvd"].to_numpy(float)
        cvd_delta = eff["cvd_delta"].to_numpy(float)
        oi = eff["oi"].to_numpy(float)
        funding = eff["funding"].to_numpy(float)

        # T1 Spring (Phase C reversal).
        sg = detect_spring_long(lows, closes, vp.val,
                                struct_window=self.struct_window, probe=self.probe)
        if sg is not None:
            score = spring_score(highs, lows, closes, vols, cvd, cvd_delta, oi, funding, sg,
                                 vol_ma_len=self.vol_ma_len,
                                 divergence_lookback=self.divergence_lookback,
                                 funding_win=self.funding_decile_win,
                                 weights=self.spring_weights)
            sig = self._entry(sg.extreme, float(closes[-1]), a, score, self.spring_thr,
                              f"SpringScore {score:.0f}" if score is not None else "")
            if sig is not None:
                return sig

        # T2 SOS/LPS (Phase D continuation).
        lg = detect_lps_long(highs, lows, closes, vols, ranges, a,
                             struct_window=self.struct_window, t2_lookback=self.t2_lookback,
                             pullback_max_bars=self.pullback_max_bars, atr_len=self.atr_len,
                             vol_ma_len=self.vol_ma_len, sos_range_mult=self.sos_range_mult,
                             sos_vol_mult=self.sos_vol_mult, pullback_vol_mult=self.pullback_vol_mult,
                             t2_test_atr=self.t2_test_atr)
        if lg is not None:
            score = sos_score(vols, cvd_delta, oi, lg, cvd_sigma_win=self.cvd_sigma_win,
                              weights=self.sos_weights)
            sig = self._entry(min(lg.level, lg.pivot), lg.entry, a, score, self.sos_thr,
                              f"SOSScore {score:.0f}" if score is not None else "")
            if sig is not None:
                return sig

        return Signal(Side.FLAT, reason="no-setup")

    def _entry(self, sl_ref: float, entry: float, a: float, score: float | None,
               thr: float, reason: str) -> Signal | None:
        """Build a LONG trailing-exit Signal when the score clears the threshold. ``score is
        None`` (CVD term absent) ⇒ no scored entry; an inverted SL also vetoes."""
        if score is None or score < thr:
            return None
        sl = sl_ref - self.sl_buffer_atr * a
        if not (sl < entry):
            return None
        lim = entry if self.maker_entry else None
        return Signal(Side.LONG, stop_loss=sl, limit_price=lim, reason=reason,
                      take_profit=None, trail_atr_k=self.trail_atr_k, trail_atr=a)
