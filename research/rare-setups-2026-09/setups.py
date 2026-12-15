"""Frozen detectors for campaign `rare-setups-2026-09` (PREREG §2).

Pure and causal: a setup fires at the CLOSE of bar ``i`` using only bars <= i; the harness
enters at the OPEN of bar ``i+1``. Every detector returns (signal indices, regime-precondition
mask) — the mask is what the N2 regime-matched null draws from (PREREG §4).

Windows are declared in DAYS and converted with BARS_PER_DAY; ``K`` (the stop lookback) is
frozen per setup and used identically by the book and by both nulls (PREREG §2 global stop rule).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from hlbot.strategies.indicators import atr as _atr  # noqa: E402
from hlbot.strategies.volume_profile import volume_profile  # noqa: E402
from hlbot.strategies.wyckoff_gates import detect_lps_long, detect_spring_long  # noqa: E402

BARS_PER_DAY = {"1d": 1, "4h": 6}
TF_MS = {"1d": 86_400_000, "4h": 14_400_000}
ATR_LEN = 14
SMA_TREND = 200

# setup -> (K days for the stop, timeframes it runs on, regime-precondition name)
SETUP_SPEC: dict[str, tuple[int, tuple[str, ...], str]] = {
    "S1": (10, ("1d", "4h"), "trend_was_up"),
    "S2": (20, ("1d", "4h"), "above_sma200"),
    "S3": (20, ("1d",), "above_sma200"),
    "S4": (10, ("1d",), "none"),
    "S5": (3, ("1d",), "none"),
    "S6": (20, ("1d",), "none"),
    "S7": (3, ("1d", "4h"), "trend_was_up"),
}
SETUPS = tuple(SETUP_SPEC)


def _d(days: int, tf: str) -> int:
    """Days -> bars on the signal timeframe."""
    return days * BARS_PER_DAY[tf]


def map_daily_sma(df: pd.DataFrame, df1d: pd.DataFrame, tf: str) -> np.ndarray:
    """1d SMA200 as known at the CLOSE of each signal bar (no look-ahead).

    On 1d the daily SMA of closes up to and including t is known at t's close. On 4h the value
    comes from the last daily bar that had already CLOSED by the signal bar's close.
    """
    sma = df1d["close"].rolling(SMA_TREND, min_periods=SMA_TREND).mean()
    if tf == "1d":
        return df.merge(pd.DataFrame({"ts": df1d["ts"], "sma": sma}), on="ts", how="left")[
            "sma"].to_numpy(float)
    left = pd.DataFrame({"avail": df["ts"].to_numpy() + TF_MS[tf]})
    right = pd.DataFrame({"avail": df1d["ts"].to_numpy() + TF_MS["1d"],
                          "sma": sma.to_numpy(float)}).dropna()
    out = pd.merge_asof(left.sort_values("avail"), right.sort_values("avail"),
                        on="avail", direction="backward")
    return out["sma"].to_numpy(float)


class Feats:
    """Every rolling quantity a detector needs, computed once per (symbol, tf)."""

    def __init__(self, df: pd.DataFrame, df1d: pd.DataFrame, tf: str) -> None:
        self.tf = tf
        self.df = df
        self.n = len(df)
        self.o = df["open"].to_numpy(float)
        self.h = df["high"].to_numpy(float)
        self.lo = df["low"].to_numpy(float)
        self.c = df["close"].to_numpy(float)
        self.v = df["volume"].to_numpy(float)
        self.ts = df["ts"].to_numpy(np.int64)
        self.atr = _atr(df["high"], df["low"], df["close"], ATR_LEN).to_numpy(float)
        self.sma1d = map_daily_sma(df, df1d, tf)
        self.sma_tf = df["close"].rolling(SMA_TREND, min_periods=SMA_TREND).mean().to_numpy(float)
        self._hi_excl: dict[int, np.ndarray] = {}
        self._lo_excl: dict[int, np.ndarray] = {}
        self._lo_incl: dict[int, np.ndarray] = {}
        self._hi_incl: dict[int, np.ndarray] = {}
        warm = _d(250, tf)
        self.warm = np.zeros(self.n, dtype=bool)
        self.warm[warm:] = True
        self.warm &= np.isfinite(self.atr) & np.isfinite(self.sma1d) & (self.atr > 0)

    def hi_excl(self, days: int) -> np.ndarray:
        k = _d(days, self.tf)
        if k not in self._hi_excl:
            self._hi_excl[k] = self.df["high"].rolling(k).max().shift(1).to_numpy(float)
        return self._hi_excl[k]

    def lo_excl(self, days: int) -> np.ndarray:
        k = _d(days, self.tf)
        if k not in self._lo_excl:
            self._lo_excl[k] = self.df["low"].rolling(k).min().shift(1).to_numpy(float)
        return self._lo_excl[k]

    def hi_incl(self, days: int) -> np.ndarray:
        k = _d(days, self.tf)
        if k not in self._hi_incl:
            self._hi_incl[k] = self.df["high"].rolling(k).max().to_numpy(float)
        return self._hi_incl[k]

    def lo_incl(self, days: int) -> np.ndarray:
        k = _d(days, self.tf)
        if k not in self._lo_incl:
            self._lo_incl[k] = self.df["low"].rolling(k).min().to_numpy(float)
        return self._lo_incl[k]

    def shift_days(self, arr: np.ndarray, days: int) -> np.ndarray:
        return pd.Series(arr).shift(_d(days, self.tf)).to_numpy(float)


# ------------------------------------------------------------------ regime preconditions
def trend_was_up(f: Feats) -> np.ndarray:
    """PREREG S1(a): the 200d trend was rising AND price sat above it 20 days ago."""
    rising = f.sma1d > f.shift_days(f.sma1d, 20)
    above_then = f.shift_days(f.c, 20) > f.shift_days(f.sma1d, 20)
    return np.nan_to_num(rising, nan=False) & np.nan_to_num(above_then, nan=False) & f.warm


def above_sma200(f: Feats) -> np.ndarray:
    return (f.c > f.sma1d) & f.warm


def regime_mask(name: str, f: Feats) -> np.ndarray:
    if name == "trend_was_up":
        return trend_was_up(f)
    if name == "above_sma200":
        return above_sma200(f)
    return f.warm.copy()


# ------------------------------------------------------------------ setups
def s1(f: Feats) -> np.ndarray:
    """First pullback to the TF's SMA200 in an established uptrend after a >=20% run."""
    ma = f.sma_tf
    run = f.hi_incl(120) * 0  # placeholder to keep types; recomputed below on CLOSE
    close_max120 = pd.Series(f.c).rolling(_d(120, f.tf)).max().to_numpy(float)
    run = close_max120 / f.shift_days(f.c, 120)
    touch = (f.lo <= ma) & (f.c >= ma - 1.0 * f.atr) & np.isfinite(ma)
    prior = pd.Series(touch.astype(float)).shift(1).rolling(_d(30, f.tf)).max().to_numpy(float)
    ok = (trend_was_up(f) & touch & (np.nan_to_num(run, nan=0.0) >= 1.20)
          & (np.nan_to_num(prior, nan=0.0) == 0.0) & f.warm)
    return np.flatnonzero(ok)


def s2(f: Feats) -> np.ndarray:
    """Long-compression (Donchian-40 width in its own lowest decile for 15d) then with-trend break."""
    width = (f.hi_incl(40) - f.lo_incl(40)) / f.c
    w = pd.Series(width)
    dec = w.rolling(_d(504, f.tf), min_periods=_d(252, f.tf)).quantile(0.10).to_numpy(float)
    compressed = (width <= dec) & np.isfinite(dec)
    sust = pd.Series(compressed.astype(float)).shift(1).rolling(
        _d(15, f.tf)).min().to_numpy(float)
    brk = f.c > f.hi_excl(40)
    ok = (above_sma200(f) & brk & (np.nan_to_num(sust, nan=0.0) == 1.0) & f.warm)
    return np.flatnonzero(ok)


def s3(f: Feats) -> np.ndarray:
    """Close above the prior 20-week high after >=12 weeks without one, with-trend."""
    raw = f.c > f.hi_excl(140)
    prior = pd.Series(raw.astype(float)).shift(1).rolling(_d(84, f.tf)).max().to_numpy(float)
    ok = above_sma200(f) & raw & (np.nan_to_num(prior, nan=0.0) == 0.0) & f.warm
    return np.flatnonzero(ok)


S4_STRUCT, S4_PROBE, S4_VP_WIN, S4_BINS = 60, 3, 60, 48
S4_LPS = dict(t2_lookback=10, pullback_max_bars=6, atr_len=ATR_LEN, vol_ma_len=20,
              sos_range_mult=1.2, sos_vol_mult=1.5, pullback_vol_mult=0.8, t2_test_atr=0.5)


def s4(f: Feats) -> np.ndarray:
    """Wyckoff Spring (poke-and-reclaim into value) OR SOS/LPS, via the shipped gates."""
    out: list[int] = []
    rng = (f.h - f.lo)
    start = max(int(np.argmax(f.warm)), S4_STRUCT + 2)
    for i in range(start, f.n):
        w0 = i - S4_STRUCT + 1
        if w0 < 0:
            continue
        lows = f.lo[w0:i + 1]
        highs = f.h[w0:i + 1]
        closes = f.c[w0:i + 1]
        vols = f.v[w0:i + 1]
        vp = volume_profile(f.df.iloc[w0:i + 1], S4_VP_WIN, S4_BINS)
        hit = False
        if vp.is_valid:
            g = detect_spring_long(lows, closes, vp.val,
                                   struct_window=S4_STRUCT, probe=S4_PROBE)
            hit = g is not None
        if not hit:
            g2 = detect_lps_long(highs, lows, closes, vols, rng[w0:i + 1], float(f.atr[i]),
                                 struct_window=S4_STRUCT, **S4_LPS)
            hit = g2 is not None
        if hit:
            out.append(i)
    return np.array(out, dtype=int)


def s5(f: Feats) -> np.ndarray:
    """Capitulation exhaustion (DECLARED CONTROL, negative prior): -8% on 3x volume, then reclaim."""
    ret = np.concatenate([[np.nan], f.c[1:] / f.c[:-1] - 1.0])
    volmed = pd.Series(f.v).rolling(_d(30, f.tf)).median().shift(1).to_numpy(float)
    crash = (ret <= -0.08) & (f.v >= 3.0 * volmed) & np.isfinite(volmed)
    idx = np.flatnonzero(crash)
    out = []
    for u in idx:
        t = u + 1
        if t >= f.n or u - 1 < 0 or not f.warm[t]:
            continue
        if f.c[t] >= f.lo[u - 1]:
            out.append(int(t))
    return np.array(sorted(set(out)), dtype=int)


def s6(f: Feats) -> np.ndarray:
    """Regime flip: cross above the 1d SMA200 after >=60 days below, held 3 closes (the anchor)."""
    above = f.c > f.sma1d
    a = pd.Series(above.astype(float))
    hold3 = (a.rolling(3).min().to_numpy(float) == 1.0)
    crossed = np.nan_to_num(a.shift(3).to_numpy(float), nan=1.0) == 0.0
    below60 = np.nan_to_num(a.shift(3).rolling(_d(60, f.tf)).max().to_numpy(float), nan=1.0) == 0.0
    return np.flatnonzero(hold3 & crossed & below60 & f.warm)


def s7(f: Feats) -> np.ndarray:
    """Failed breakdown: close below the 60d low, reclaimed within 2 bars, trend-was-up."""
    lvl = f.lo_excl(60)
    brk = np.flatnonzero((f.c < lvl) & np.isfinite(lvl) & f.warm)
    tw = trend_was_up(f)
    raw = []
    for u in brk:
        for t in (u + 1, u + 2):
            if t < f.n and f.c[t] > lvl[u] and tw[t] and f.warm[t]:
                raw.append(int(t))
                break
    raw = sorted(set(raw))
    out, last = [], -(10 ** 9)
    gap = _d(20, f.tf)
    for t in raw:
        if t - last >= gap:
            out.append(t)
            last = t
    return np.array(out, dtype=int)


DETECTORS = {"S1": s1, "S2": s2, "S3": s3, "S4": s4, "S5": s5, "S6": s6, "S7": s7}


def detect(name: str, f: Feats) -> np.ndarray:
    return DETECTORS[name](f)


def stop_price(f: Feats, name: str, i: int) -> float:
    """Global frozen stop rule: ll_incl(K days) - 0.35*ATR, evaluated at the SIGNAL bar i."""
    k = SETUP_SPEC[name][0]
    return float(f.lo_incl(k)[i] - 0.35 * f.atr[i])


def stop_prices(f: Feats, name: str, idx: np.ndarray) -> np.ndarray:
    k = SETUP_SPEC[name][0]
    return f.lo_incl(k)[idx] - 0.35 * f.atr[idx]
