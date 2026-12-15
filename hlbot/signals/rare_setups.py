"""Rare, strict, long-only setups from campaign `research/rare-setups-2026-09` — S1-S7.

Honesty by construction, like `models.py`: every model here carries the campaign's verdict in
``status_tag``, and NONE of them is a deployable edge. The campaign's one-line result:

    A high realised R:R is a property of the EXIT, not of the entry. Measured against a matched
    random-entry null using the IDENTICAL stop and exit rule, **every one of these seven setups
    has a payoff ratio BELOW its own random-entry control**. Four (S2/S3/S4/S6) do beat the null
    on EXPECTANCY, but they do it through hit-rate, not payoff, and none clears the frozen bar
    (DSR < 0.18 everywhere). Three (S1/S5/S7) are outright negative.

So these models exist to be watched forward and to keep the detectors reviewable — not to trade.
The detectors are the single source of truth: `research/rare-setups-2026-09/setups.py` is
verified against this module bar-for-bar (`scratch/verify_shim.py`).

Conventions (frozen in PREREG §2): all windows are declared in DAYS and converted with
``BARS_PER_DAY``; a setup fires at a bar's CLOSE using only bars <= t; the structural stop is
``min(low, last K days) - 0.35 * ATR(14)`` and the campaign's exit plan is a 3xATR trailing stop
armed after +1R (stated in ``reason``, not implemented here — this module emits signals only).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from hlbot.strategies.indicators import atr as _atr
from hlbot.strategies.volume_profile import volume_profile
from hlbot.strategies.wyckoff_gates import detect_lps_long, detect_spring_long

from .levels import Level, setup_extreme
from .models import LONG, REGIME_INTERVAL, SignalModel

__all__ = ["BARS_PER_DAY", "RARE_TAGS", "RareSetupModel", "S1FirstPullback", "S2Compression",
           "S3WeeklyBreakout", "S4WyckoffDaily", "S5Capitulation", "S6RegimeFlip",
           "S7FailedBreakdown", "rare_models", "detect"]

BARS_PER_DAY = {"1d": 1, "4h": 6}
TF_MS = {"1d": 86_400_000, "4h": 14_400_000}
ATR_LEN = 14
SMA_TREND = 200
SL_BUFFER_ATR = 0.35

#: campaign verdicts (`research/rare-setups-2026-09/FINDINGS.md` §0)
RARE_TAGS = {
    "rare_s1_pullback": "lab: KILLED (type 1) — first SMA200 pullback is NEGATIVE vs a matched "
                        "random entry (-0.17R, both halves); payoff 2.14 < null 2.01 only "
                        "because its stop is wide",
    "rare_s2_compression": "lab: PARKED (n-blocked) — only cell whose lift clears +0.25R in both "
                           "halves (+0.32/+0.36R) but n=85 in 6.7y, payoff 1.16 < null 1.68, "
                           "DSR 0.07",
    "rare_s3_weekly": "lab: KILLED (type 4) — 20-week breakout; TRAIN lift +0.06R and a "
                      "count-matched Donchian beats it 4.2x in TRAIN",
    "rare_s4_wyckoff": "lab: PARKED — the only setup with a lift in BOTH halves (+0.24/+0.29R), "
                       "7/7 years positive, Donchian redundancy 0.08; but the edge is absent on "
                       "the 4 majors (+0.05R) and DSR ~0",
    "rare_s5_capitulation": "lab: KILLED (type 1) — declared control; 'extremes continue' "
                            "confirmation #8; the funding-gated version is WORSE (-0.34R)",
    "rare_s6_regime_flip": "lab: KILLED (type 4) — the #014 franchise entry; TRAIN lift +0.005R, "
                           "i.e. the regime cross adds nothing beyond the regime itself",
    "rare_s7_failed_breakdown": "lab: KILLED (type 1) — TRAIN +0.19R flips to TEST -0.30R; the "
                                "classic regime-luck signature",
}


# --------------------------------------------------------------------------- helpers
def _d(days: int, tf: str) -> int:
    return days * BARS_PER_DAY[tf]


def daily_sma(df: pd.DataFrame, df1d: pd.DataFrame, tf: str) -> np.ndarray:
    """1d SMA200 as known at the CLOSE of each signal bar (no look-ahead)."""
    sma = df1d["close"].rolling(SMA_TREND, min_periods=SMA_TREND).mean()
    if tf == "1d":
        return df.merge(pd.DataFrame({"ts": df1d["ts"], "sma": sma}),
                        on="ts", how="left")["sma"].to_numpy(float)
    left = pd.DataFrame({"avail": df["ts"].to_numpy() + TF_MS[tf]})
    right = pd.DataFrame({"avail": df1d["ts"].to_numpy() + TF_MS["1d"],
                          "sma": sma.to_numpy(float)}).dropna()
    return pd.merge_asof(left.sort_values("avail"), right.sort_values("avail"),
                         on="avail", direction="backward")["sma"].to_numpy(float)


class Feats:
    """Rolling quantities every detector needs, computed once per (frame, timeframe)."""

    def __init__(self, df: pd.DataFrame, df1d: pd.DataFrame, tf: str) -> None:
        self.tf, self.df, self.n = tf, df, len(df)
        self.o = df["open"].to_numpy(float)
        self.h = df["high"].to_numpy(float)
        self.lo = df["low"].to_numpy(float)
        self.c = df["close"].to_numpy(float)
        self.v = df["volume"].to_numpy(float)
        self.ts = df["ts"].to_numpy(np.int64)
        self.atr = _atr(df["high"], df["low"], df["close"], ATR_LEN).to_numpy(float)
        self.sma1d = daily_sma(df, df1d, tf)
        self.sma_tf = df["close"].rolling(SMA_TREND, min_periods=SMA_TREND).mean().to_numpy(float)
        self._c: dict[tuple[str, int], np.ndarray] = {}
        self.warm = np.zeros(self.n, dtype=bool)
        self.warm[_d(250, tf):] = True
        self.warm &= np.isfinite(self.atr) & np.isfinite(self.sma1d) & (self.atr > 0)

    def _roll(self, col: str, days: int, how: str, shift: int) -> np.ndarray:
        key = (f"{col}{how}{shift}", days)
        if key not in self._c:
            r = self.df[col].rolling(_d(days, self.tf))
            s = r.max() if how == "max" else r.min()
            self._c[key] = (s.shift(shift) if shift else s).to_numpy(float)
        return self._c[key]

    def hi_excl(self, d: int) -> np.ndarray:
        return self._roll("high", d, "max", 1)

    def lo_excl(self, d: int) -> np.ndarray:
        return self._roll("low", d, "min", 1)

    def hi_incl(self, d: int) -> np.ndarray:
        return self._roll("high", d, "max", 0)

    def lo_incl(self, d: int) -> np.ndarray:
        return self._roll("low", d, "min", 0)

    def shift_days(self, arr: np.ndarray, days: int) -> np.ndarray:
        return pd.Series(arr).shift(_d(days, self.tf)).to_numpy(float)


def trend_was_up(f: Feats) -> np.ndarray:
    """S1/S7 regime: the 200d trend rising AND price above it 20 days ago."""
    rising = f.sma1d > f.shift_days(f.sma1d, 20)
    above = f.shift_days(f.c, 20) > f.shift_days(f.sma1d, 20)
    return np.nan_to_num(rising, nan=False) & np.nan_to_num(above, nan=False) & f.warm


def above_sma200(f: Feats) -> np.ndarray:
    return (f.c > f.sma1d) & f.warm


# --------------------------------------------------------------------------- detectors
def s1_mask(f: Feats) -> np.ndarray:
    ma = f.sma_tf
    run = pd.Series(f.c).rolling(_d(120, f.tf)).max().to_numpy(float) / f.shift_days(f.c, 120)
    touch = (f.lo <= ma) & (f.c >= ma - 1.0 * f.atr) & np.isfinite(ma)
    prior = pd.Series(touch.astype(float)).shift(1).rolling(_d(30, f.tf)).max().to_numpy(float)
    return (trend_was_up(f) & touch & (np.nan_to_num(run, nan=0.0) >= 1.20)
            & (np.nan_to_num(prior, nan=0.0) == 0.0) & f.warm)


def s2_mask(f: Feats) -> np.ndarray:
    width = (f.hi_incl(40) - f.lo_incl(40)) / f.c
    dec = pd.Series(width).rolling(_d(504, f.tf), min_periods=_d(252, f.tf)).quantile(
        0.10).to_numpy(float)
    compressed = (width <= dec) & np.isfinite(dec)
    sust = pd.Series(compressed.astype(float)).shift(1).rolling(
        _d(15, f.tf)).min().to_numpy(float)
    return (above_sma200(f) & (f.c > f.hi_excl(40))
            & (np.nan_to_num(sust, nan=0.0) == 1.0) & f.warm)


def s3_mask(f: Feats) -> np.ndarray:
    raw = f.c > f.hi_excl(140)
    prior = pd.Series(raw.astype(float)).shift(1).rolling(_d(84, f.tf)).max().to_numpy(float)
    return above_sma200(f) & raw & (np.nan_to_num(prior, nan=0.0) == 0.0) & f.warm


S4_STRUCT, S4_PROBE, S4_VP_WIN, S4_BINS = 60, 3, 60, 48
S4_LPS = dict(t2_lookback=10, pullback_max_bars=6, atr_len=ATR_LEN, vol_ma_len=20,
              sos_range_mult=1.2, sos_vol_mult=1.5, pullback_vol_mult=0.8, t2_test_atr=0.5)


def s4_at(f: Feats, i: int) -> str | None:
    """Wyckoff gate at bar ``i``: 'spring' | 'sos_lps' | None (the shipped gates, unmodified)."""
    w0 = i - S4_STRUCT + 1
    if w0 < 0:
        return None
    lows, highs = f.lo[w0:i + 1], f.h[w0:i + 1]
    closes, vols = f.c[w0:i + 1], f.v[w0:i + 1]
    vp = volume_profile(f.df.iloc[w0:i + 1], S4_VP_WIN, S4_BINS)
    if vp.is_valid and detect_spring_long(lows, closes, vp.val, struct_window=S4_STRUCT,
                                          probe=S4_PROBE) is not None:
        return "spring"
    if detect_lps_long(highs, lows, closes, vols, highs - lows, float(f.atr[i]),
                       struct_window=S4_STRUCT, **S4_LPS) is not None:
        return "sos_lps"
    return None


def s4_mask(f: Feats) -> np.ndarray:
    out = np.zeros(f.n, dtype=bool)
    start = max(int(np.argmax(f.warm)), S4_STRUCT + 2)
    for i in range(start, f.n):
        out[i] = s4_at(f, i) is not None
    return out


def s5_mask(f: Feats) -> np.ndarray:
    ret = np.concatenate([[np.nan], f.c[1:] / f.c[:-1] - 1.0])
    volmed = pd.Series(f.v).rolling(_d(30, f.tf)).median().shift(1).to_numpy(float)
    crash = (ret <= -0.08) & (f.v >= 3.0 * volmed) & np.isfinite(volmed)
    out = np.zeros(f.n, dtype=bool)
    for u in np.flatnonzero(crash):
        t = u + 1
        if t < f.n and u >= 1 and f.warm[t] and f.c[t] >= f.lo[u - 1]:
            out[t] = True
    return out


def s6_mask(f: Feats) -> np.ndarray:
    a = pd.Series((f.c > f.sma1d).astype(float))
    hold3 = a.rolling(3).min().to_numpy(float) == 1.0
    crossed = np.nan_to_num(a.shift(3).to_numpy(float), nan=1.0) == 0.0
    below60 = np.nan_to_num(a.shift(3).rolling(_d(60, f.tf)).max().to_numpy(float),
                            nan=1.0) == 0.0
    return hold3 & crossed & below60 & f.warm


def s7_mask(f: Feats) -> np.ndarray:
    lvl = f.lo_excl(60)
    tw = trend_was_up(f)
    raw = []
    for u in np.flatnonzero((f.c < lvl) & np.isfinite(lvl) & f.warm):
        for t in (u + 1, u + 2):
            if t < f.n and f.c[t] > lvl[u] and tw[t] and f.warm[t]:
                raw.append(int(t))
                break
    out, last, gap = np.zeros(f.n, dtype=bool), -(10 ** 9), _d(20, f.tf)
    for t in sorted(set(raw)):
        if t - last >= gap:
            out[t] = True
            last = t
    return out


MASKS = {"S1": s1_mask, "S2": s2_mask, "S3": s3_mask, "S4": s4_mask,
         "S5": s5_mask, "S6": s6_mask, "S7": s7_mask}
#: stop lookback K, in DAYS, per setup (PREREG §2 global stop rule)
STOP_DAYS = {"S1": 10, "S2": 20, "S3": 20, "S4": 10, "S5": 3, "S6": 20, "S7": 3}


def detect(setup: str, df: pd.DataFrame, df1d: pd.DataFrame, tf: str) -> np.ndarray:
    """Boolean mask of signal bars for ``setup`` — the campaign's detector, verbatim."""
    return MASKS[setup](Feats(df, df1d, tf))


# --------------------------------------------------------------------------- models
class RareSetupModel(SignalModel):
    """Long-only rare setup. The 1d frame is needed for the SMA200 regime, so ``evaluate_ex``
    stashes the frame dict before delegating to the base (single-threaded engine)."""

    setup = "S1"
    intervals: tuple[str, ...] = ("1d",)
    with_trend = False           # each detector carries its own, stricter regime test
    exit_plan = ("SL = min(low, K ngày) − 0.35×ATR; sau +1R kéo trailing 3×ATR "
                 "(kế hoạch thoát của campaign — module này chỉ phát tín hiệu)")

    @property
    def min_bars(self) -> int:
        return _d(252, self.intervals[0] if len(self.intervals) == 1 else "1d")

    def _frames_1d(self) -> pd.DataFrame | None:
        return getattr(self, "_frames", {}).get(REGIME_INTERVAL)

    def evaluate_ex(self, symbol, interval, frames, *, now_ms=None):
        self._frames = frames
        return super().evaluate_ex(symbol, interval, frames, now_ms=now_ms)

    def _setup(self, df: pd.DataFrame, side: str, interval: str) -> Level | None:
        """The campaign stop anchor: the K-day low of the signal bar."""
        if self.cfg.mode == "atr":
            return None
        return setup_extreme(df, _d(STOP_DAYS[self.setup], interval), side, interval)

    def _raw(self, symbol, interval, df):
        d1 = self._frames_1d()
        if d1 is None or len(d1) < SMA_TREND + 1 or len(df) < _d(252, interval):
            return None
        mask = detect(self.setup, df, d1, interval)
        if not bool(mask[-1]):
            return None
        return LONG, f"{self.reason_text} | {self.exit_plan}"


class S1FirstPullback(RareSetupModel):
    name, setup = "rare_s1_pullback", "S1"
    intervals = ("1d", "4h")
    warmup = 252
    status_tag = RARE_TAGS["rare_s1_pullback"]
    reason_text = ("S1: chạm SMA200 LẦN ĐẦU (30 ngày) trong xu hướng tăng đã xác lập "
                   "sau nhịp chạy ≥20%")


class S2Compression(RareSetupModel):
    name, setup = "rare_s2_compression", "S2"
    intervals = ("1d", "4h")
    warmup = 504
    status_tag = RARE_TAGS["rare_s2_compression"]
    reason_text = ("S2: phá vỡ sau NÉN DÀI — bề rộng Donchian-40 nằm ở decile thấp nhất "
                   "của 2 năm suốt 15 ngày, đóng cửa trên đỉnh 40 ngày, thuận xu hướng")


class S3WeeklyBreakout(RareSetupModel):
    name, setup = "rare_s3_weekly", "S3"
    warmup = 252
    status_tag = RARE_TAGS["rare_s3_weekly"]
    reason_text = "S3: đóng cửa trên đỉnh 20 TUẦN sau ≥12 tuần không làm được, thuận xu hướng"


class S4WyckoffDaily(RareSetupModel):
    name, setup = "rare_s4_wyckoff", "S4"
    warmup = 252
    status_tag = RARE_TAGS["rare_s4_wyckoff"]
    reason_text = "S4: Wyckoff ngày — Spring (thọc thủng rồi thu hồi vào value) hoặc SOS/LPS"


class S5Capitulation(RareSetupModel):
    name, setup = "rare_s5_capitulation", "S5"
    warmup = 252
    status_tag = RARE_TAGS["rare_s5_capitulation"]
    reason_text = ("S5: nến sập ≤ −8% với volume ≥ 3× trung vị 30 ngày, nến kế đóng lại "
                   "trong biên độ ngày trước đó (ĐỐI CHỨNG — tiên nghiệm âm)")


class S6RegimeFlip(RareSetupModel):
    name, setup = "rare_s6_regime_flip", "S6"
    warmup = 252
    status_tag = RARE_TAGS["rare_s6_regime_flip"]
    reason_text = "S6: cắt lên SMA200 ngày sau ≥60 ngày ở dưới, giữ được 3 phiên (mỏ neo #014)"


class S7FailedBreakdown(RareSetupModel):
    name, setup = "rare_s7_failed_breakdown", "S7"
    intervals = ("1d", "4h")
    warmup = 252
    status_tag = RARE_TAGS["rare_s7_failed_breakdown"]
    reason_text = ("S7: thủng đáy 60 ngày rồi THU HỒI trong 2 nến, xu hướng nền vẫn tăng "
                   "(phá vỡ giả có cấu trúc)")


def rare_models() -> list[RareSetupModel]:
    """All seven, in campaign order. None of these is a trading recommendation."""
    return [S1FirstPullback(), S2Compression(), S3WeeklyBreakout(), S4WyckoffDaily(),
            S5Capitulation(), S6RegimeFlip(), S7FailedBreakdown()]
