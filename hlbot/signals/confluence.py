"""Confluence reversal model — the 50-signal checklist as a scored `SignalModel`.

The engine (50 causal detectors + the confluence score + the ordered chain) is the SAME code
the lab campaign `research/reversal-confluence-2026-09/` ran; `detectors.py` there re-exports
from here so the research verdict and the production model can never drift apart.

Detector list, weights, confirmation lags, the W=3 window and the K=20 chain are frozen in
that campaign's `PREREG.md` §5. `MODEL_STATUS_TAG` carries the campaign verdict and is
surfaced on every Signal as `model_status_tag` — read it before trusting a signal.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from hlbot.signals.levels import LevelConfig, config_version as config_version_of
from hlbot.signals.models import LONG, SHORT, SignalModel
from hlbot.strategies.indicators import adx, atr, ema, rsi

# --------------------------------------------------------------------------- spec table

@dataclass(frozen=True)
class Spec:
    id: str
    family: str      # A (+3) | B (+2) | C (+1) | Z (+1)
    weight: int
    label: str
    lag: int


SPECS: list[Spec] = [
    Spec("A01", "A", 3, "CHoCH", 3),
    Spec("A02", "A", 3, "MSS (CHoCH + displacement)", 3),
    Spec("A03", "A", 3, "H&S / inverse H&S", 3),
    Spec("A04", "A", 3, "double top/bottom confirmed", 3),
    Spec("A05", "A", 3, "triple top/bottom confirmed", 3),
    Spec("A06", "A", 3, "liquidity sweep", 3),
    Spec("A07", "A", 3, "RSI(14) divergence", 5),
    Spec("A08", "A", 3, "MACD-histogram divergence", 5),
    Spec("A09", "A", 3, "MACD-line divergence", 5),
    Spec("A10", "A", 3, "failed range breakout (20)", 0),
    Spec("A11", "A", 3, "Quasimodo", 3),
    Spec("A12", "A", 3, "Wyckoff spring / upthrust", 0),
    Spec("B01", "B", 2, "engulfing", 0),
    Spec("B02", "B", 2, "pin bar", 0),
    Spec("B03", "B", 2, "volume spike", 0),
    Spec("B04", "B", 2, "volume climax", 0),
    Spec("B05", "B", 2, "PDH/PDL false break", 0),
    Spec("B06", "B", 2, "break+retest EMA20", 0),
    Spec("B07", "B", 2, "break+retest EMA50", 0),
    Spec("B08", "B", 2, "stochastic divergence", 5),
    Spec("B09", "B", 2, "OBV divergence", 5),
    Spec("B10", "B", 2, "Bollinger re-entry", 0),
    Spec("B11", "B", 2, "RSI 30/70 reclaim", 0),
    Spec("B12", "B", 2, "three-bar reversal", 0),
    Spec("B13", "B", 2, "key reversal bar", 0),
    Spec("B14", "B", 2, "ROC(10) divergence", 5),
    Spec("B15", "B", 2, "VWAP(20) reclaim", 0),
    Spec("B16", "B", 2, "retest holds after sweep", 3),
    Spec("C01", "C", 1, "RSI(14) OS/OB", 0),
    Spec("C02", "C", 1, "RSI(2) extreme", 0),
    Spec("C03", "C", 1, "doji", 0),
    Spec("C04", "C", 1, "hammer / shooting star", 0),
    Spec("C05", "C", 1, "inverted hammer / hanging man", 0),
    Spec("C06", "C", 1, "morning / evening star", 0),
    Spec("C07", "C", 1, "harami", 0),
    Spec("C08", "C", 1, "tweezer", 0),
    Spec("C09", "C", 1, "piercing / dark cloud", 0),
    Spec("C10", "C", 1, "inside-bar break vs trend", 0),
    Spec("C11", "C", 1, "EMA20×EMA50 cross", 0),
    Spec("C12", "C", 1, "EMA9×EMA21 cross", 0),
    Spec("C13", "C", 1, "Supertrend flip", 0),
    Spec("C14", "C", 1, "Parabolic SAR flip", 0),
    Spec("C15", "C", 1, "Fib 0.618 rejection", 3),
    Spec("C16", "C", 1, "Fib 0.786 rejection", 3),
    Spec("C17", "C", 1, "Bollinger %B extreme", 0),
    Spec("C18", "C", 1, "Stochastic OS/OB + cross", 0),
    Spec("C19", "C", 1, "CCI(20) reclaim", 0),
    Spec("C20", "C", 1, "Williams %R reclaim", 0),
    Spec("C21", "C", 1, "ADX fade", 0),
    Spec("Z01", "Z", 1, "price at S/R zone", 3),
]
BY_ID = {s.id: s for s in SPECS}
WEIGHTS = np.array([s.weight for s in SPECS], dtype=np.int32)
IDS = [s.id for s in SPECS]
MAX_SCORE = int(WEIGHTS.sum())          # 90

# chain stages (PREREG §5 "ordered chain")
CHAIN_STAGES = [["Z01"], ["A06"], ["A07", "A08", "A09", "B08", "B09", "B14"],
                ["B01", "B02", "C04", "C06"], ["A01", "A02"], ["B06", "B07", "B16"]]


@dataclass
class Fired:
    bull: dict[str, np.ndarray] = field(default_factory=dict)
    bear: dict[str, np.ndarray] = field(default_factory=dict)

    def matrix(self, side: str) -> np.ndarray:
        """(n, 50) boolean matrix in SPECS order."""
        d = self.bull if side == "bull" else self.bear
        return np.column_stack([d[i] for i in IDS])


# --------------------------------------------------------------------------- primitives

def _sw(arr_h: np.ndarray, arr_l: np.ndarray, left: int, right: int
        ) -> tuple[np.ndarray, np.ndarray]:
    """`structure.find_swings` semantics, vectorised: strict unique max/min of the
    [i-left, i+right] window. `elif` in the original means a bar is a high OR a low, high
    wins — reproduced exactly."""
    n = len(arr_h)
    is_h = np.zeros(n, dtype=bool)
    is_l = np.zeros(n, dtype=bool)
    w = left + right + 1
    if n < w:
        return is_h, is_l
    vh = np.lib.stride_tricks.sliding_window_view(arr_h, w)     # (n-w+1, w)
    vl = np.lib.stride_tricks.sliding_window_view(arr_l, w)
    ctr = slice(left, n - right)
    cen_h = arr_h[ctr][:, None]
    cen_l = arr_l[ctr][:, None]
    hi = (vh.max(axis=1) == arr_h[ctr]) & ((vh == cen_h).sum(axis=1) == 1)
    lo = (vl.min(axis=1) == arr_l[ctr]) & ((vl == cen_l).sum(axis=1) == 1)
    is_h[left:n - right] = hi
    is_l[left:n - right] = lo & ~hi        # original uses elif → high wins
    return is_h, is_l


def _pivots_lv(arr_h: np.ndarray, arr_l: np.ndarray, k: int
               ) -> tuple[np.ndarray, np.ndarray]:
    """`levels.fractal_pivots` semantics: strictly greater than the k bars to the RIGHT,
    >= the k bars to the LEFT (mirrored for lows). Independent high/low (no elif)."""
    n = len(arr_h)
    is_h = np.zeros(n, dtype=bool)
    is_l = np.zeros(n, dtype=bool)
    w = 2 * k + 1
    if n < w:
        return is_h, is_l
    vh = np.lib.stride_tricks.sliding_window_view(arr_h, w)
    vl = np.lib.stride_tricks.sliding_window_view(arr_l, w)
    cen_h = arr_h[k:n - k][:, None]
    cen_l = arr_l[k:n - k][:, None]
    right_h = (vh[:, k + 1:] < cen_h).all(axis=1)
    left_h = (vh[:, :k] <= cen_h).all(axis=1)
    right_l = (vl[:, k + 1:] > cen_l).all(axis=1)
    left_l = (vl[:, :k] >= cen_l).all(axis=1)
    is_h[k:n - k] = right_h & left_h
    is_l[k:n - k] = right_l & left_l
    return is_h, is_l


def _recent(is_sw: np.ndarray, right: int, depth: int, n: int) -> np.ndarray:
    """(depth, n) int array: `out[k, t]` = index of the k-th most recent swing CONFIRMED by
    bar t (k=0 newest), −1 when unavailable. A swing at i is confirmed at bar i+right."""
    idx = np.flatnonzero(is_sw)
    out = np.full((depth, n), -1, dtype=np.int64)
    if idx.size == 0:
        return out
    cnt = np.searchsorted(idx + right, np.arange(n), side="right")
    for k in range(depth):
        pos = cnt - 1 - k
        ok = pos >= 0
        out[k, ok] = idx[pos[ok]]
    return out


def _gather(vals: np.ndarray, idx: np.ndarray) -> np.ndarray:
    """vals[idx] with −1 → NaN."""
    out = np.full(idx.shape, np.nan)
    ok = idx >= 0
    out[ok] = vals[idx[ok]]
    return out


def _shift(a: np.ndarray, k: int, fill=np.nan) -> np.ndarray:
    out = np.full_like(a, fill, dtype=float) if a.dtype != bool else np.zeros_like(a)
    if k <= 0:
        return a
    out[k:] = a[:-k]
    return out


def _bshift(a: np.ndarray, k: int) -> np.ndarray:
    out = np.zeros_like(a, dtype=bool)
    if k > 0:
        out[k:] = a[:-k]
    return out


def _roll_max(a: np.ndarray, w: int) -> np.ndarray:
    return pd.Series(a).rolling(w).max().to_numpy()


def _roll_min(a: np.ndarray, w: int) -> np.ndarray:
    return pd.Series(a).rolling(w).min().to_numpy()


def _sma(a: np.ndarray, w: int) -> np.ndarray:
    return pd.Series(a).rolling(w).mean().to_numpy()


def _supertrend(h, lw, c, length: int = 10, mult: float = 3.0) -> np.ndarray:
    """Direction array (+1 up / −1 down); flip = direction changes on that bar."""
    a = atr(pd.Series(h), pd.Series(lw), pd.Series(c), length).to_numpy()
    hl2 = (h + lw) / 2.0
    up = hl2 - mult * a
    dn = hl2 + mult * a
    n = len(c)
    fu = np.zeros(n)
    fd = np.zeros(n)
    d = np.ones(n, dtype=np.int8)
    fu[0] = up[0] if up[0] == up[0] else c[0]
    fd[0] = dn[0] if dn[0] == dn[0] else c[0]
    for i in range(1, n):
        u, v = up[i], dn[i]
        if u != u:
            u = fu[i - 1]
        if v != v:
            v = fd[i - 1]
        fu[i] = max(u, fu[i - 1]) if c[i - 1] > fu[i - 1] else u
        fd[i] = min(v, fd[i - 1]) if c[i - 1] < fd[i - 1] else v
        if c[i] > fd[i - 1]:
            d[i] = 1
        elif c[i] < fu[i - 1]:
            d[i] = -1
        else:
            d[i] = d[i - 1]
    return d


def _psar(h, lw, step: float = 0.02, inc: float = 0.02, mx: float = 0.2) -> np.ndarray:
    """Wilder Parabolic SAR trend direction (+1 long / −1 short)."""
    n = len(h)
    d = np.ones(n, dtype=np.int8)
    if n < 2:
        return d
    sar = lw[0]
    ep = h[0]
    af = step
    for i in range(1, n):
        prev = d[i - 1]
        sar = sar + af * (ep - sar)
        if prev == 1:
            sar = min(sar, lw[i - 1], lw[max(0, i - 2)])
            if lw[i] < sar:
                d[i] = -1
                sar = ep
                ep = lw[i]
                af = step
            else:
                d[i] = 1
                if h[i] > ep:
                    ep = h[i]
                    af = min(af + inc, mx)
        else:
            sar = max(sar, h[i - 1], h[max(0, i - 2)])
            if h[i] > sar:
                d[i] = 1
                sar = ep
                ep = h[i]
                af = step
            else:
                d[i] = -1
                if lw[i] < ep:
                    ep = lw[i]
                    af = min(af + inc, mx)
    return d


def _prev_day_levels(ts: np.ndarray, h: np.ndarray, lw: np.ndarray, c: np.ndarray
                     ) -> tuple[np.ndarray, np.ndarray]:
    """PDH/PDL of the previous UTC day, known from the first bar of the current day
    (`levels.calendar_levels` semantics, computed from the signal-TF frame itself)."""
    day = ts // 86_400_000
    dfd = pd.DataFrame({"day": day, "h": h, "l": lw, "c": c})
    g = dfd.groupby("day").agg(dh=("h", "max"), dl=("l", "min"))
    g["pdh"] = g["dh"].shift(1)
    g["pdl"] = g["dl"].shift(1)
    m = dfd["day"].map(g["pdh"]).to_numpy(), dfd["day"].map(g["pdl"]).to_numpy()
    return m


# --------------------------------------------------------------------------- zone proxy

def zone_distance(df: pd.DataFrame, atr_v: np.ndarray, *, k: int = 3, n_recent: int = 20,
                  cluster_atr: float = 0.25) -> tuple[np.ndarray, np.ndarray]:
    """Vectorised stand-in for `levels.build_levels` + `LevelSet.nearest_support/resistance`.

    Sources reproduced: signal-TF fractal pivots (k=3, last `n_recent` of each kind),
    PDH/PDL/PDC, PWH/PWL, 00:00 UTC session open, minor round numbers.
    Returns (dist_bull, dist_bear) in ATR units: distance from `low[t]` to the nearest level
    at/below `close[t]`, and from `high[t]` to the nearest level at/above `close[t]`.
    Clustering does not change a minimum distance, so it is not materialised; the sampled
    agreement with the real `build_levels` path is reported in DISCLOSURES.md.
    """
    ts = df["ts"].to_numpy()
    h = df["high"].to_numpy(float)
    lo = df["low"].to_numpy(float)
    c = df["close"].to_numpy(float)
    o = df["open"].to_numpy(float)
    n = len(df)
    is_h, is_l = _pivots_lv(h, lo, k)
    rh = _recent(is_h, k, n_recent, n)
    rl = _recent(is_l, k, n_recent, n)
    ph = _gather(h, rh)         # (n_recent, n)
    pl = _gather(lo, rl)

    day = ts // 86_400_000
    week = (ts + 3 * 86_400_000) // (7 * 86_400_000)
    dd = pd.DataFrame({"day": day, "week": week, "h": h, "l": lo, "c": c, "o": o})
    gd = dd.groupby("day").agg(dh=("h", "max"), dl=("l", "min"), dc=("c", "last"),
                               do=("o", "first"))
    gw = dd.groupby("week").agg(wh=("h", "max"), wl=("l", "min"))
    pdh = dd["day"].map(gd["dh"].shift(1)).to_numpy()
    pdl = dd["day"].map(gd["dl"].shift(1)).to_numpy()
    pdc = dd["day"].map(gd["dc"].shift(1)).to_numpy()
    pwh = dd["week"].map(gw["wh"].shift(1)).to_numpy()
    pwl = dd["week"].map(gw["wl"].shift(1)).to_numpy()
    sopen = dd["day"].map(gd["do"]).to_numpy()          # today's 00:00 open (known intraday)

    cal = np.vstack([pdh, pdl, pdc, pwh, pwl, sopen])
    levels = np.vstack([ph, pl, cal])                   # (2*n_recent + 6, n)

    # round numbers: nearest minor step at/below and at/above the bar's extremes
    minor = 10.0 ** (np.floor(np.log10(np.maximum(c, 1e-12))) - 1.0) / 2.0
    rb = np.floor(lo / minor) * minor
    rs = np.ceil(h / minor) * minor

    a = np.where(atr_v > 0, atr_v, np.nan)
    below = np.where(levels <= c, levels, -np.inf)
    above = np.where(levels >= c, levels, np.inf)
    nearest_below = np.nanmax(np.where(np.isfinite(below), below, -np.inf), axis=0)
    nearest_above = np.nanmin(np.where(np.isfinite(above), above, np.inf), axis=0)
    nearest_below = np.maximum(nearest_below, np.where(rb <= c, rb, -np.inf))
    nearest_above = np.minimum(nearest_above, np.where(rs >= c, rs, np.inf))
    db = np.abs(lo - nearest_below) / a
    ds = np.abs(h - nearest_above) / a
    db[~np.isfinite(db)] = np.inf
    ds[~np.isfinite(ds)] = np.inf
    _ = cluster_atr
    return db, ds


# --------------------------------------------------------------------------- main

def compute(df: pd.DataFrame) -> Fired:
    """All 50 detectors for one OHLCV frame (columns ts/open/high/low/close/volume)."""
    n = len(df)
    o = df["open"].to_numpy(float)
    h = df["high"].to_numpy(float)
    lo = df["low"].to_numpy(float)
    c = df["close"].to_numpy(float)
    v = df["volume"].to_numpy(float)
    ts = df["ts"].to_numpy()
    S = pd.Series
    rng = h - lo
    body = np.abs(c - o)
    upper = h - np.maximum(o, c)
    lower = np.minimum(o, c) - lo
    green = c > o
    red = c < o
    a14 = atr(S(h), S(lo), S(c), 14).to_numpy()
    r14 = rsi(S(c), 14).to_numpy()
    r2 = rsi(S(c), 2).to_numpy()
    e9 = ema(S(c), 9).to_numpy()
    e20 = ema(S(c), 20).to_numpy()
    e21 = ema(S(c), 21).to_numpy()
    e50 = ema(S(c), 50).to_numpy()
    adx14 = adx(S(h), S(lo), S(c), 14).to_numpy()
    macd = ema(S(c), 12).to_numpy() - ema(S(c), 26).to_numpy()
    macd_sig = ema(S(macd), 9).to_numpy()
    macd_hist = macd - macd_sig
    obv = np.concatenate([[0.0], np.cumsum(np.sign(np.diff(c)) * v[1:])])
    roc10 = np.concatenate([np.full(10, np.nan), c[10:] / c[:-10] - 1.0])
    mx14 = _roll_max(h, 14)
    mn14 = _roll_min(lo, 14)
    den = mx14 - mn14
    kfast = np.where(den > 0, 100.0 * (c - mn14) / np.where(den > 0, den, 1.0), 50.0)
    kslow = _sma(kfast, 3)
    dslow = _sma(kslow, 3)
    sma20 = _sma(c, 20)
    sd20 = S(c).rolling(20).std(ddof=0).to_numpy()
    bb_up = sma20 + 2 * sd20
    bb_dn = sma20 - 2 * sd20
    pctb = np.where(bb_up > bb_dn, (c - bb_dn) / np.where(bb_up > bb_dn, bb_up - bb_dn, 1.0),
                    0.5)
    tp = (h + lo + c) / 3.0
    tp_sma = _sma(tp, 20)
    mad = S(tp).rolling(20).apply(lambda x: np.abs(x - x.mean()).mean(), raw=True).to_numpy()
    cci = np.where(mad > 0, (tp - tp_sma) / (0.015 * np.where(mad > 0, mad, 1.0)), 0.0)
    willr = np.where(den > 0, -100.0 * (mx14 - c) / np.where(den > 0, den, 1.0), -50.0)
    vwap20 = (S(tp * v).rolling(20).sum() / S(v).rolling(20).sum()).to_numpy()
    vsma20 = _sma(v, 20)
    st = _supertrend(h, lo, c, 10, 3.0)
    ps = _psar(h, lo)

    is_h3, is_l3 = _sw(h, lo, 3, 3)
    is_h5, is_l5 = _sw(h, lo, 5, 5)
    rh3 = _recent(is_h3, 3, 4, n)
    rl3 = _recent(is_l3, 3, 4, n)
    sh = _gather(h, rh3)     # (4, n) prices of the 4 most recent confirmed swing highs
    sl = _gather(lo, rl3)
    rh5 = _recent(is_h5, 5, 2, n)
    rl5 = _recent(is_l5, 5, 2, n)

    bull: dict[str, np.ndarray] = {}
    bear: dict[str, np.ndarray] = {}

    def F(sid: str, b: np.ndarray, s: np.ndarray) -> None:
        bull[sid] = np.nan_to_num(b, nan=0.0).astype(bool)
        bear[sid] = np.nan_to_num(s, nan=0.0).astype(bool)

    # ---- A01/A02 CHoCH / MSS ------------------------------------------------------
    down_struct = (sh[0] < sh[1]) & (sl[0] < sl[1])
    up_struct = (sh[0] > sh[1]) & (sl[0] > sl[1])
    prev_c = _shift(c, 1)
    choch_b = down_struct & (c > sh[0]) & (prev_c <= sh[0])
    choch_s = up_struct & (c < sl[0]) & (prev_c >= sl[0])
    F("A01", choch_b, choch_s)
    disp = body > 1.0 * a14
    F("A02", choch_b & disp, choch_s & disp)

    # ---- A03 H&S / inverse --------------------------------------------------------
    # inverse H&S (bull): lows L3(old) L2(head) L1(new) with head lowest; neckline = max of
    # the two swing highs sitting between them; break up this bar.
    def _between_extreme(idx_a: np.ndarray, idx_b: np.ndarray, is_sw: np.ndarray,
                         vals: np.ndarray, take_max: bool) -> np.ndarray:
        """extreme of confirmed swings of `is_sw` strictly between indices a and b."""
        out = np.full(n, np.nan)
        sw_idx = np.flatnonzero(is_sw)
        if sw_idx.size == 0:
            return out
        sw_val = vals[sw_idx]
        for t in range(n):
            a_, b_ = idx_a[t], idx_b[t]
            if a_ < 0 or b_ < 0 or b_ <= a_:
                continue
            lo_p = np.searchsorted(sw_idx, a_, side="right")
            hi_p = np.searchsorted(sw_idx, b_, side="left")
            if hi_p > lo_p:
                seg = sw_val[lo_p:hi_p]
                out[t] = seg.max() if take_max else seg.min()
        return out

    neck_b = _between_extreme(rl3[2], rl3[0], is_h3, h, True)
    hns_b = ((sl[1] < sl[2]) & (sl[1] < sl[0]) & np.isfinite(neck_b)
             & (c > neck_b) & (prev_c <= neck_b))
    neck_s = _between_extreme(rh3[2], rh3[0], is_l3, lo, False)
    hns_s = ((sh[1] > sh[2]) & (sh[1] > sh[0]) & np.isfinite(neck_s)
             & (c < neck_s) & (prev_c >= neck_s))
    F("A03", hns_b, hns_s)

    # ---- A04 double bottom / top --------------------------------------------------
    gap_l = rl3[0] - rl3[1]
    gap_h = rh3[0] - rh3[1]
    nb = _between_extreme(rl3[1], rl3[0], is_h3, h, True)
    ns = _between_extreme(rh3[1], rh3[0], is_l3, lo, False)
    db_b = ((np.abs(sl[0] - sl[1]) <= 0.5 * a14) & (gap_l >= 5) & np.isfinite(nb)
            & (c > nb) & (prev_c <= nb))
    db_s = ((np.abs(sh[0] - sh[1]) <= 0.5 * a14) & (gap_h >= 5) & np.isfinite(ns)
            & (c < ns) & (prev_c >= ns))
    F("A04", db_b, db_s)

    # ---- A05 triple bottom / top --------------------------------------------------
    tri_l = np.vstack([sl[0], sl[1], sl[2]])
    tri_h = np.vstack([sh[0], sh[1], sh[2]])
    # plain max/min (not nan-versions): a missing 3rd swing must make the spread NaN, which
    # makes the comparison False — the same outcome the neckline guard already forces.
    sprd_l = tri_l.max(axis=0) - tri_l.min(axis=0)
    sprd_h = tri_h.max(axis=0) - tri_h.min(axis=0)
    nb3 = _between_extreme(rl3[2], rl3[0], is_h3, h, True)
    ns3 = _between_extreme(rh3[2], rh3[0], is_l3, lo, False)
    F("A05", (sprd_l <= 0.75 * a14) & np.isfinite(nb3) & (c > nb3) & (prev_c <= nb3),
      (sprd_h <= 0.75 * a14) & np.isfinite(ns3) & (c < ns3) & (prev_c >= ns3))

    # ---- A06 liquidity sweep (structure.swept_low/high) ---------------------------
    sweep_b = (lo < sl[0]) & (sl[0] <= c)
    sweep_s = (h > sh[0]) & (sh[0] >= c)
    F("A06", sweep_b, sweep_s)

    # ---- A07/A08/A09/B08/B09/B14 divergences (rsi_divergence.py semantics) --------
    fresh_l = _bshift(is_l5, 5)
    fresh_h = _bshift(is_h5, 5)
    gl = rl5[0] - rl5[1]
    gh = rh5[0] - rh5[1]
    ok_l = fresh_l & (rl5[1] >= 0) & (gl >= 5) & (gl <= 60)
    ok_h = fresh_h & (rh5[1] >= 0) & (gh >= 5) & (gh <= 60)
    p_l0, p_l1 = _gather(lo, rl5[0]), _gather(lo, rl5[1])
    p_h0, p_h1 = _gather(h, rh5[0]), _gather(h, rh5[1])

    def _div(ind: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        i_l0, i_l1 = _gather(ind, rl5[0]), _gather(ind, rl5[1])
        i_h0, i_h1 = _gather(ind, rh5[0]), _gather(ind, rh5[1])
        b = ok_l & (p_l0 < p_l1) & (i_l0 > i_l1)
        s = ok_h & (p_h0 > p_h1) & (i_h0 < i_h1)
        return np.nan_to_num(b, nan=0.0).astype(bool), np.nan_to_num(s, nan=0.0).astype(bool)

    for sid, ind in (("A07", r14), ("A08", macd_hist), ("A09", macd),
                     ("B08", kslow), ("B09", obv), ("B14", roc10)):
        b, s = _div(ind)
        F(sid, b, s)

    # ---- A10 failed range breakout ------------------------------------------------
    pmin20 = _shift(_roll_min(lo, 20), 1)
    pmax20 = _shift(_roll_max(h, 20), 1)
    F("A10", (lo < pmin20) & (c > pmin20), (h > pmax20) & (c < pmax20))

    # ---- A11 Quasimodo ------------------------------------------------------------
    # bull: lower-low L1<L2 (older), then higher-high, price back to the old low level.
    qm_b = (sl[0] < sl[1]) & (sh[0] > sh[1]) & (lo <= sl[1]) & (c > sl[1])
    qm_s = (sh[0] > sh[1]) & (sl[0] < sl[1]) & (h >= sh[1]) & (c < sh[1])
    F("A11", qm_b, qm_s)

    # ---- A12 Wyckoff spring / upthrust --------------------------------------------
    pmin40 = _shift(_roll_min(lo, 40), 1)
    pmax40 = _shift(_roll_max(h, 40), 1)
    volspk = v > 1.5 * vsma20
    F("A12", (lo < pmin40) & (c > pmin40) & volspk,
      (h > pmax40) & (c < pmax40) & volspk)

    # ---- B01 engulfing (candles.py) ----------------------------------------------
    po, pc, ph_, pl_ = _shift(o, 1), _shift(c, 1), _shift(h, 1), _shift(lo, 1)
    bf = 0.7
    F("B01",
      (pc < po) & green & (o <= pc) & (c > po) & (rng > 0) & (body >= bf * rng),
      (pc > po) & red & (o >= pc) & (c < po) & (rng > 0) & (body >= bf * rng))

    # ---- B02 pin bar (candles.py) -------------------------------------------------
    F("B02",
      (rng > 0) & (lower >= 0.66 * rng) & (body <= 0.25 * rng) & (upper <= 0.10 * rng),
      (rng > 0) & (upper >= 0.66 * rng) & (body <= 0.25 * rng) & (lower <= 0.10 * rng))

    # ---- B03 volume spike / B04 climax --------------------------------------------
    F("B03", volspk & green, volspk & red)
    clim = v > 3.0 * vsma20
    F("B04", clim & (c >= lo + 2.0 / 3.0 * rng) & (rng > 0),
      clim & (c <= lo + 1.0 / 3.0 * rng) & (rng > 0))

    # ---- B05 PDH/PDL false break --------------------------------------------------
    pdh, pdl = _prev_day_levels(ts, h, lo, c)
    F("B05", (lo < pdl) & (c > pdl), (h > pdh) & (c < pdh))

    def _retest(e: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        cross_up = (_shift(c, 1) <= _shift(e, 1)) & (c > e)
        cross_dn = (_shift(c, 1) >= _shift(e, 1)) & (c < e)
        recent_up = S(cross_up).rolling(10, min_periods=1).max().to_numpy().astype(bool)
        recent_dn = S(cross_dn).rolling(10, min_periods=1).max().to_numpy().astype(bool)
        b = _bshift(recent_up, 1) & (lo <= e) & (c > e)
        s = _bshift(recent_dn, 1) & (h >= e) & (c < e)
        return b, s

    F("B06", *_retest(e20))
    F("B07", *_retest(e50))

    # ---- B10 Bollinger re-entry ---------------------------------------------------
    F("B10", (_shift(c, 1) < _shift(bb_dn, 1)) & (c > bb_dn),
      (_shift(c, 1) > _shift(bb_up, 1)) & (c < bb_up))
    # ---- B11 RSI 30/70 reclaim ----------------------------------------------------
    F("B11", (_shift(r14, 1) <= 30) & (r14 > 30), (_shift(r14, 1) >= 70) & (r14 < 70))
    # ---- B12 three-bar reversal ---------------------------------------------------
    down3 = (c < _shift(c, 1)) & (_shift(c, 1) < _shift(c, 2)) & (_shift(c, 2) < _shift(c, 3))
    up3 = (c > _shift(c, 1)) & (_shift(c, 1) > _shift(c, 2)) & (_shift(c, 2) > _shift(c, 3))
    F("B12", _bshift(down3, 1) & (c > ph_), _bshift(up3, 1) & (c < pl_))
    # ---- B13 key reversal bar -----------------------------------------------------
    F("B13", (lo <= _roll_min(lo, 20)) & (c > pc), (h >= _roll_max(h, 20)) & (c < pc))
    # ---- B15 VWAP20 reclaim -------------------------------------------------------
    F("B15", (_shift(c, 1) < _shift(vwap20, 1)) & (c > vwap20),
      (_shift(c, 1) > _shift(vwap20, 1)) & (c < vwap20))
    # ---- B16 retest holds after sweep ---------------------------------------------
    sw_b10 = S(sweep_b.astype(float)).rolling(10, min_periods=1).max().to_numpy().astype(bool)
    sw_s10 = S(sweep_s.astype(float)).rolling(10, min_periods=1).max().to_numpy().astype(bool)
    lo_since = S(np.where(sweep_b, lo, np.nan)).ffill().to_numpy()
    hi_since = S(np.where(sweep_s, h, np.nan)).ffill().to_numpy()
    F("B16", _bshift(sw_b10, 1) & (lo > lo_since) & green,
      _bshift(sw_s10, 1) & (h < hi_since) & red)

    # ---- C family -----------------------------------------------------------------
    F("C01", r14 < 30, r14 > 70)
    F("C02", r2 < 10, r2 > 90)
    doji = (rng > 0) & (body <= 0.1 * rng)
    F("C03", doji, doji)
    F("C04", (lower >= 2 * body) & (upper <= body) & (rng > 0),
      (upper >= 2 * body) & (lower <= body) & (rng > 0))
    trend3_dn = c < _shift(c, 3)
    trend3_up = c > _shift(c, 3)
    F("C05", (upper >= 2 * body) & (lower <= body) & (rng > 0) & trend3_dn,
      (lower >= 2 * body) & (upper <= body) & (rng > 0) & trend3_up)
    # morning / evening star (candles.py, small_frac 0.2)
    o1, c1 = _shift(o, 2), _shift(c, 2)
    o2, c2 = _shift(o, 1), _shift(c, 1)
    b1_dn = o1 - c1
    b1_up = c1 - o1
    b2 = np.abs(c2 - o2)
    F("C06", (c1 < o1) & (b1_dn > 0) & (b2 < 0.2 * b1_dn) & green & (c > c1 + b1_dn / 2.0),
      (c1 > o1) & (b1_up > 0) & (b2 < 0.2 * b1_up) & red & (c < c1 - b1_up / 2.0))
    pbody = np.abs(pc - po)
    inside_body = (np.maximum(o, c) <= np.maximum(po, pc)) & (np.minimum(o, c) >= np.minimum(po, pc))
    F("C07", (pc < po) & (pbody > 0.5 * a14) & green & inside_body,
      (pc > po) & (pbody > 0.5 * a14) & red & inside_body)
    F("C08", (np.abs(lo - pl_) <= 0.1 * a14) & green, (np.abs(h - ph_) <= 0.1 * a14) & red)
    F("C09", (pc < po) & (o < pc) & (c > pc + (po - pc) / 2.0) & (c < po),
      (pc > po) & (o > pc) & (c < pc - (pc - po) / 2.0) & (c > po))
    inside_prev = _bshift((h <= _shift(h, 1)) & (lo >= _shift(lo, 1)), 1)
    trend5_dn = c < _shift(c, 5)
    trend5_up = c > _shift(c, 5)
    F("C10", inside_prev & (c > ph_) & trend5_dn, inside_prev & (c < pl_) & trend5_up)
    F("C11", (_shift(e20, 1) <= _shift(e50, 1)) & (e20 > e50),
      (_shift(e20, 1) >= _shift(e50, 1)) & (e20 < e50))
    F("C12", (_shift(e9, 1) <= _shift(e21, 1)) & (e9 > e21),
      (_shift(e9, 1) >= _shift(e21, 1)) & (e9 < e21))
    F("C13", (st == 1) & (_bshift(st == -1, 1)), (st == -1) & (_bshift(st == 1, 1)))
    F("C14", (ps == 1) & (_bshift(ps == -1, 1)), (ps == -1) & (_bshift(ps == 1, 1)))
    # Fib rejection on the last confirmed leg
    leg_hi, leg_lo = sh[0], sl[0]
    leg = leg_hi - leg_lo
    for sid, f in (("C15", 0.618), ("C16", 0.786)):
        fib_dn = leg_hi - f * leg          # retrace level of a DOWN leg (bull rejection)
        fib_up = leg_lo + f * leg
        F(sid,
          (leg > 0) & (np.abs(lo - fib_dn) <= 0.10 * leg) & (c > fib_dn),
          (leg > 0) & (np.abs(h - fib_up) <= 0.10 * leg) & (c < fib_up))
    F("C17", pctb < 0.0, pctb > 1.0)
    F("C18", (kslow < 20) & (_shift(kslow, 1) <= _shift(dslow, 1)) & (kslow > dslow),
      (kslow > 80) & (_shift(kslow, 1) >= _shift(dslow, 1)) & (kslow < dslow))
    F("C19", (_shift(cci, 1) <= -100) & (cci > -100), (_shift(cci, 1) >= 100) & (cci < 100))
    F("C20", (_shift(willr, 1) <= -80) & (willr > -80), (_shift(willr, 1) >= -20) & (willr < -20))
    adx_fall = (adx14 < _shift(adx14, 1)) & (_shift(adx14, 1) < _shift(adx14, 2)) & \
               (_shift(adx14, 2) < _shift(adx14, 3))
    trend10_dn = c < _shift(c, 10)
    trend10_up = c > _shift(c, 10)
    F("C21", (_shift(adx14, 1) > 25) & adx_fall & trend10_dn,
      (_shift(adx14, 1) > 25) & adx_fall & trend10_up)

    # ---- Z01 price at S/R zone ----------------------------------------------------
    db, ds = zone_distance(df, a14)
    F("Z01", db <= 0.5, ds <= 0.5)

    return Fired(bull=bull, bear=bear)


# --------------------------------------------------------------------------- scoring

def score(fired: Fired, side: str, w_bars: int = 3) -> np.ndarray:
    """Confluence score: Σ weights of detectors that fired on `side` within [t−W+1, t]."""
    m = fired.matrix(side)
    if w_bars > 1:
        m = (pd.DataFrame(m).rolling(w_bars, min_periods=1).max().to_numpy() > 0)
    return (m * WEIGHTS[None, :]).sum(axis=1).astype(np.int32)


def family_score(fired: Fired, side: str, drop: tuple[str, ...] = (),
                 only: tuple[str, ...] = (), w_bars: int = 3) -> np.ndarray:
    """Ablation variant of `score`: drop or restrict to whole families / detector ids."""
    m = fired.matrix(side)
    if w_bars > 1:
        m = (pd.DataFrame(m).rolling(w_bars, min_periods=1).max().to_numpy() > 0)
    w = WEIGHTS.copy()
    for i, s in enumerate(SPECS):
        keep = (s.family not in drop and s.id not in drop)
        if only:
            keep = keep and (s.family in only or s.id in only)
        if not keep:
            w[i] = 0
    return (m * w[None, :]).sum(axis=1).astype(np.int32)


def ordered_chain(fired: Fired, side: str, k_bars: int = 20) -> np.ndarray:
    """The sequential filter: `zone → sweep → divergence → rejection candle → CHoCH/MSS →
    retest`, stage indices non-decreasing, whole chain inside the last `k_bars`, final stage
    on bar t.

    DP: `reach[j][t]` = the LATEST possible stage-0 bar over all valid assignments that put
    stage j at bar t; `best[j]` is its running max, so `reach[j][t] = best[j-1][t]` when
    stage j fires at t. The chain fires at t iff the final stage fires at t and
    `reach[last][t] >= t - k_bars + 1`.
    """
    d = fired.bull if side == "bull" else fired.bear
    n = len(next(iter(d.values())))
    stages = [np.logical_or.reduce([d[i] for i in grp]) for grp in CHAIN_STAGES]
    ar = np.arange(n, dtype=np.int64)
    neg = np.int64(-(1 << 40))
    reach = np.where(stages[0], ar, neg)
    best = np.maximum.accumulate(reach)
    for st_arr in stages[1:]:
        reach = np.where(st_arr, best, neg)
        best = np.maximum.accumulate(reach)
    return (reach >= ar - k_bars + 1) & stages[-1]


# --------------------------------------------------------------------------- model

SPEC_VERSION = "reversal-confluence-2026-09"
MODEL_STATUS_TAG = ("lab 2026-09: KILL (type 1) — gross PF 0.98 flat in θ, null-equivalent "
                    "(lift 0.95-1.07×), score→return monotone the WRONG way 11/12")


class ConfluenceModel(SignalModel):
    """Fires when the confluence score crosses `threshold` on a closed bar.

    Faithful to the campaign definition: the score sums the weights of every detector that
    fired on the SAME side inside the last `w_bars` bars, and a signal is emitted only on the
    bar the score CROSSES the threshold (not on every bar it stays above). Both sides
    crossing on one bar is ambiguous and emits nothing.

    `with_trend = False` on purpose — a reversal checklist is counter-trend by construction,
    so the base class's with-trend regime gate would suppress exactly the setups it scores.
    SL/TP still come from `LevelConfig` (structure by default), so `Rejected` setups are
    dropped and counted by the base class exactly like every other model.
    """

    name = "confluence_reversal"
    intervals: tuple[str, ...] = ("1h", "4h")
    warmup = 320
    with_trend = False

    def __init__(self, *, threshold: int = 10, w_bars: int = 3, window: int = 600,
                 cfg: LevelConfig | None = None, config_version: str | None = None,
                 **kw) -> None:
        super().__init__(cfg=cfg, config_version=config_version, **kw)
        self.threshold = int(threshold)
        self.w_bars = int(w_bars)
        self.window = int(window)
        self.params = {**self.params, "threshold": self.threshold, "w_bars": self.w_bars,
                       "confluence_spec": SPEC_VERSION}
        if config_version is None:
            self.config_version = config_version_of(self.params)

    @property
    def status_tag(self) -> str:
        return MODEL_STATUS_TAG

    def _raw(self, symbol: str, interval: str, df: pd.DataFrame) -> tuple[str, str] | None:
        tail = df.tail(self.window).reset_index(drop=True)
        if len(tail) < self.warmup:
            return None
        fired = compute(tail)
        sb = score(fired, "bull", self.w_bars)
        ss = score(fired, "bear", self.w_bars)
        cross_b = sb[-1] >= self.threshold > sb[-2]
        cross_s = ss[-1] >= self.threshold > ss[-2]
        if cross_b == cross_s:                      # neither, or both (ambiguous)
            return None
        side, sc, book = (LONG, sb, fired.bull) if cross_b else (SHORT, ss, fired.bear)
        lo_ = max(0, len(tail) - self.w_bars)
        hits = [s.id for s in SPECS if book[s.id][lo_:].any()]
        return side, f"confluence {int(sc[-1])}/{MAX_SCORE} [{'+'.join(hits)}]"

    def chain_state(self, df: pd.DataFrame) -> dict:
        """Diagnostic: is the ordered chain (zone→sweep→divergence→rejection→CHoCH→retest)
        complete on the last bar? Not an entry condition — reported for the dashboard."""
        tail = df.tail(self.window).reset_index(drop=True)
        if len(tail) < self.warmup:
            return {"bull": False, "bear": False}
        fired = compute(tail)
        return {sd: bool(ordered_chain(fired, sd)[-1]) for sd in ("bull", "bear")}
