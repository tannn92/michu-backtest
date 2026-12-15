"""Four PRISM claims from the author's ZEC thread (2026-09-23), as detectors (campaign
``research/prism-claims-2026-09``): C1 stacked balances (three non-overlapping, stair-stepped
value areas → price returns to the previous area's POC), C2 buying vacuum (top-quintile delta
proxy with uncoloured bars at the top area), C3 time-node magnet (breakout away from a
top-decile time-at-price level → revisit), C4 unaccepted prints / single prints (revisit of the
bar's midpoint).

Honesty by construction, like ``models.py``: ``StackedBalanceModel.status_tag`` carries the
campaign's verdict; the campaign wrapper (``research/prism-claims-2026-09/claims.py``) imports this
module, so the shipped rule and the tested rule cannot drift. Every feature at bar t uses bars
<= t only. Building blocks (Wilder ATR, robust-z VSA classes, volume-at-price matrix, POC-anchored
70% value area, log-price bins) come from ``prism.py``. No I/O, no network.
"""
from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

from .levels import Level, setup_extreme
from .models import REGIME_INTERVAL, SignalModel
from .prism import TF_MS, atr, bin_hi, bin_lo, price_matrix, robust_z, value_area

LONG, SHORT = "LONG", "SHORT"
UP, DOWN = 1, -1
VARIANTS = ("V0", "V1", "V2")        # recognise · breakout · failed extension
BARS_PER_DAY = {"1d": 1, "4h": 6}
__all__ = ["BARS_PER_DAY", "DOWN", "LONG", "SHORT", "UP", "VARIANTS", "DEFAULT", "Episode",
           "Feats", "Params", "StackedBalanceModel", "PRISM_CLAIMS_TAG", "c1_signals", "c2_flags",
           "c3_events", "c4_events", "episodes", "features", "fwd_extreme", "reason_text",
           "time_nodes", "with_params"]


@dataclass(frozen=True)
class Params:
    """Every number the author does not state (PREREG §2 declares each)."""

    atr_len: int = 14
    vsa_len: int = 50
    vsa_mad_floor: float = 0.10
    harmony_z: float = 1.0
    dead_z: float = -0.5
    step_1d: float = 0.010          # log-price bin step
    step_4h: float = 0.005
    va_frac: float = 0.70
    # C1
    W: int = 20                     # window profile length
    B: int = 14                     # closes inside the VA needed for a balance
    k_width: float = 3.0            # VA width <= k * ATR
    G: int = 30                     # max gap (bars) between successive episodes
    span: int = 120                 # start(E1) >= t - span
    ext_atr: float = 0.25           # V1/V2 extension beyond the running VA edge
    after_end: int = 10             # V1/V2 searched this many bars after E3 ends
    sl_buffer_atr: float = 0.35
    time_stop: int = 40
    # C2
    delta_len: int = 5
    quant_len: int = 250
    quant: float = 0.80
    top_bars: int = 20
    top_recent: int = 3
    top_tol_atr: float = 1.0
    c2_bars: int = 3
    exh_atr: float = 1.5
    # C3
    tap_len: int = 120
    node_pct: float = 90.0
    node_core: int = 2
    brk_atr: float = 1.5
    touch_len: int = 20
    revisit_atr: float = 0.25
    c3_dedupe: int = 10
    # C4
    unacc_vol: float = 4.0
    unacc_med: int = 30
    unacc_rng_atr: float = 1.0
    sp_fast_atr: float = 2.0
    sp_fast_body: float = 0.7
    c4_dedupe: int = 5
    warmup: int = 250

    def step(self, tf: str) -> float:
        return self.step_1d if tf == "1d" else self.step_4h


DEFAULT = Params()
PARAM_ALTS: dict[str, dict] = {
    "fast": {"W": 10, "B": 7},
    "k2": {"k_width": 2.0},
    "k4": {"k_width": 4.0},
    "brk1": {"brk_atr": 1.0},
    "vol3": {"unacc_vol": 3.0},
}


def with_params(p: Params, **kw) -> Params:
    return replace(p, **kw)


# ----------------------------------------------------------------------------- features
@dataclass
class Feats:
    tf: str
    p: Params
    ts: np.ndarray
    o: np.ndarray
    h: np.ndarray
    lo: np.ndarray
    c: np.ndarray
    v: np.ndarray
    atr: np.ndarray
    atr_prev: np.ndarray
    vz: np.ndarray
    sz: np.ndarray
    pos: np.ndarray
    harmony: np.ndarray
    dead: np.ndarray
    sma200: np.ndarray           # daily SMA200 as-of the bar
    up: np.ndarray               # close > SMA200
    M: np.ndarray                # volume-at-price matrix (bins × bars)
    k0: int
    step: float
    val: np.ndarray              # rolling W-bar value area (price), NaN before warm
    vah: np.ndarray
    poc: np.ndarray
    balance: np.ndarray          # bool
    warm: np.ndarray

    @property
    def n(self) -> int:
        return len(self.c)


def _asof_daily_sma(ts_sig: np.ndarray, tf: str, df1d: pd.DataFrame) -> np.ndarray:
    ts_d = df1d["ts"].to_numpy(np.int64)
    sma = pd.Series(df1d["close"].to_numpy(float)).rolling(200, min_periods=200).mean() \
        .to_numpy(float)
    if tf == "1d":
        pos = np.searchsorted(ts_d, ts_sig)
        ok = (pos < len(ts_d)) & (ts_d[np.minimum(pos, len(ts_d) - 1)] == ts_sig)
        out = np.full(len(ts_sig), np.nan)
        out[ok] = sma[pos[ok]]
        return out
    avail = ts_d + TF_MS["1d"]                       # daily bar closed
    pos = np.searchsorted(avail, ts_sig + TF_MS[tf], side="right") - 1
    out = np.full(len(ts_sig), np.nan)
    ok = pos >= 0
    out[ok] = sma[pos[ok]]
    return out


def _rolling_va(M: np.ndarray, k0: int, step: float, c: np.ndarray, W: int, frac: float
                ) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Value area of the W-bar window ending at t; ``inside`` = closes of the window in [val, vah]."""
    nb, n = M.shape
    cs = np.cumsum(M, axis=1, dtype=np.float64)
    val, vah, poc = (np.full(n, np.nan) for _ in range(3))
    inside = np.zeros(n, dtype=np.int64)
    e_lo, e_hi = bin_lo(np.arange(nb), k0, step), bin_hi(np.arange(nb), k0, step)
    for t in range(W - 1, n):
        prof = cs[:, t] - (cs[:, t - W] if t >= W else 0.0)
        tot = prof.sum()
        if not (tot > 0):
            continue
        nz = np.flatnonzero(prof > 0)
        a, b = nz[0], nz[-1] + 1
        pk, kl, kh = value_area(prof[a:b], frac)
        val[t], vah[t] = e_lo[a + kl], e_hi[a + kh]
        poc[t] = np.sqrt(e_lo[a + pk] * e_hi[a + pk])
        w = c[t - W + 1:t + 1]
        inside[t] = int(((w >= val[t]) & (w <= vah[t])).sum())
    return val, vah, poc, inside


def features(df: pd.DataFrame, df1d: pd.DataFrame, tf: str, p: Params = DEFAULT) -> Feats:
    if tf not in TF_MS:
        raise ValueError(tf)
    ts = df["ts"].to_numpy(np.int64)
    o, h, lo, c, v = (df[k].to_numpy(float) for k in ("open", "high", "low", "close", "volume"))
    n = len(c)
    a = atr(h, lo, c, p.atr_len)
    a_prev = np.concatenate([[np.nan], a[:-1]])
    vz = robust_z(v, p.vsa_len, p.vsa_mad_floor)
    sz = robust_z(h - lo, p.vsa_len, p.vsa_mad_floor)
    rng = np.where(h > lo, h - lo, np.nan)
    pos = (c - lo) / rng
    harm = (vz >= p.harmony_z) & (sz >= p.harmony_z)
    dead = (vz <= p.dead_z) & (sz <= p.dead_z)
    sma = _asof_daily_sma(ts, tf, df1d)
    step = p.step(tf)
    M, k0 = price_matrix(df, step)
    val, vah, poc, inside = _rolling_va(M, k0, step, c, p.W, p.va_frac)
    balance = np.isfinite(val) & np.isfinite(a) & ((vah - val) <= p.k_width * a) \
        & (inside >= p.B)
    warm = np.zeros(n, dtype=bool)
    warm[p.warmup:] = True
    warm &= np.isfinite(a) & (a > 0) & np.isfinite(sma) & np.isfinite(vz) & np.isfinite(sz)
    return Feats(tf, p, ts, o, h, lo, c, v, a, a_prev, vz, sz, pos, harm, dead, sma, c > sma,
                 M, k0, step, val, vah, poc, balance, warm)


# ----------------------------------------------------------------------------- C1
@dataclass
class Episode:
    start: int
    end: int
    val: float
    vah: float
    poc: float
    hi: float
    lo: float


def episodes(f: Feats) -> list[Episode]:
    """Maximal runs of balance-true bars; VA/POC at the LAST bar of the run (PREREG §2)."""
    b = f.balance.astype(np.int8)
    d = np.diff(np.concatenate([[0], b, [0]]))
    starts, ends = np.flatnonzero(d == 1), np.flatnonzero(d == -1) - 1
    return [Episode(int(s), int(e), float(f.val[e]), float(f.vah[e]), float(f.poc[e]),
                    float(f.h[s:e + 1].max()), float(f.lo[s:e + 1].min()))
            for s, e in zip(starts, ends)]


def _stack_dir(cur_val: float, cur_vah: float, prev: Episode) -> int:
    if cur_val > prev.vah:
        return UP
    if cur_vah < prev.val:
        return DOWN
    return 0


def _stack_depth(eps: list[Episode], i: int, cur_val: float, cur_vah: float, d: int,
                 t: int, p: Params) -> int:
    """Number of stacked episodes ending at the current one (index i): 1 (no qualifying previous),
    2, or 3+ (counted up to 3). Direction d fixed by the first step."""
    k, cval, cvah, cstart = 1, cur_val, cur_vah, eps[i].start
    j = i - 1
    while j >= 0 and k < 3:
        q = eps[j]
        if cstart - q.end > p.G or q.start < t - p.span:
            break
        if _stack_dir(cval, cvah, q) != d:
            break
        k += 1
        cval, cvah, cstart = q.val, q.vah, q.start
        j -= 1
    return k


def c1_signals(f: Feats) -> pd.DataFrame:
    """One row per (stack, variant). Columns: t, variant, dir, k (1/2/3), target (POC of the
    previous episode; own POC for k=1), stop (top/bottom of the current episode ∓ buffer),
    d_atr (signed distance close→target in ATR), e3_start, e3_end, val3, vah3, poc3, poc2, poc1.
    Causal: everything at bar t uses bars <= t; the current episode's VA is its running VA at t."""
    p = f.p
    eps = episodes(f)
    rows: list[dict] = []
    for i, e3 in enumerate(eps):
        first_warm = next((t for t in range(e3.start, e3.end + 1) if f.warm[t]), None)
        if first_warm is None:
            continue
        t0, d, k = first_warm, 0, 1
        if i > 0 and e3.start - eps[i - 1].end <= p.G:
            for t in range(first_warm, e3.end + 1):
                dd = _stack_dir(f.val[t], f.vah[t], eps[i - 1])
                if dd != 0:
                    t0, d = t, dd
                    k = _stack_depth(eps, i, f.val[t], f.vah[t], dd, t, p)
                    break
        if k == 1:
            d = 0           # a lone balance: the eventual breakout decides the side (V1/V2 only)
        prev = eps[i - 1] if k >= 2 else None
        prev2 = eps[i - 2] if k >= 3 else None
        base = {"dir": d, "k": k, "e3_start": e3.start, "e3_end": e3.end,
                "poc2": prev.poc if prev else np.nan, "poc1": prev2.poc if prev2 else np.nan}

        def rec(t: int, variant: str, dd: int) -> dict:
            ref_t = t if variant == "V0" else min(t - 1, e3.end)
            val3, vah3, poc3 = f.val[ref_t], f.vah[ref_t], f.poc[ref_t]
            target = prev.poc if prev else poc3
            hi = f.h[e3.start:t + 1].max()
            lo = f.lo[e3.start:t + 1].min()
            stop = hi + p.sl_buffer_atr * f.atr[t] if dd == UP else lo - p.sl_buffer_atr * f.atr[t]
            d_atr = (f.c[t] - target) / f.atr[t] * dd
            return {**base, "t": t, "variant": variant, "dir": dd, "target": target, "stop": stop,
                    "d_atr": d_atr, "val3": val3, "vah3": vah3, "poc3": poc3}

        if k >= 2:
            rows.append(rec(t0, "V0", d))
        # V1 / V2 after t0, up to after_end bars past the run end
        v1 = v2 = None
        for t in range(t0 + 1, min(e3.end + 1 + p.after_end, f.n)):
            if not f.warm[t]:
                continue
            ref = min(t - 1, e3.end)
            a = p.ext_atr * f.atr[t]
            for dd in ((d,) if d != 0 else (UP, DOWN)):
                edge = f.vah[ref] if dd == UP else f.val[ref]
                if dd == UP:
                    brk, ext, back = f.c[t] > edge + a, f.h[t] > edge + a, f.c[t] <= edge
                else:
                    brk, ext, back = f.c[t] < edge - a, f.lo[t] < edge - a, f.c[t] >= edge
                if v1 is None and brk:
                    v1 = rec(t, "V1", dd)
                if v2 is None and ext and back:
                    v2 = rec(t, "V2", dd)
            if v1 is not None and v2 is not None:
                break
        rows += [r for r in (v1, v2) if r is not None]
    cols = ["t", "variant", "dir", "k", "target", "stop", "d_atr", "e3_start", "e3_end", "val3",
            "vah3", "poc3", "poc2", "poc1"]
    return pd.DataFrame(rows, columns=cols) if rows else pd.DataFrame(columns=cols)


# ----------------------------------------------------------------------------- C2
def c2_flags(f: Feats) -> dict[str, np.ndarray]:
    """delta5 quintile flags, Dead-3 / uncoloured-3, at-the-top / at-the-bottom masks."""
    p = f.p
    sv = f.v * (2.0 * np.nan_to_num(f.pos, nan=0.5) - 1.0)
    delta = pd.Series(sv).rolling(p.delta_len, min_periods=p.delta_len).sum()
    hi_q = delta.rolling(p.quant_len, min_periods=p.quant_len).quantile(p.quant).shift(1)
    lo_q = delta.rolling(p.quant_len, min_periods=p.quant_len).quantile(1 - p.quant).shift(1)
    top_delta = (delta >= hi_q).to_numpy(bool) & np.isfinite(hi_q.to_numpy(float))
    bot_delta = (delta <= lo_q).to_numpy(bool) & np.isfinite(lo_q.to_numpy(float))
    dead3 = pd.Series(f.dead.astype(float)).rolling(p.c2_bars).min().to_numpy(float) == 1.0
    unc = (~f.harmony) & (f.sz <= 0)
    unc3 = pd.Series(unc.astype(float)).rolling(p.c2_bars).min().to_numpy(float) == 1.0
    hh = pd.Series(f.h).rolling(p.top_bars, min_periods=p.top_bars).max().to_numpy(float)
    ll = pd.Series(f.lo).rolling(p.top_bars, min_periods=p.top_bars).min().to_numpy(float)
    hh_r = pd.Series(f.h).rolling(p.top_recent, min_periods=p.top_recent).max().to_numpy(float)
    ll_r = pd.Series(f.lo).rolling(p.top_recent, min_periods=p.top_recent).min().to_numpy(float)
    at_top = (hh_r >= hh) & (f.c >= hh - p.top_tol_atr * f.atr) & f.up
    at_bot = (ll_r <= ll) & (f.c <= ll + p.top_tol_atr * f.atr) & ~f.up
    return {"delta": delta.to_numpy(float), "top_delta": top_delta, "bot_delta": bot_delta,
            "dead3": dead3, "unc3": unc3, "at_top": at_top, "at_bot": at_bot,
            "c2a_up": top_delta & dead3, "c2b_up": top_delta & unc3,
            "c2a_dn": bot_delta & dead3, "c2b_dn": bot_delta & unc3}


def _recent(mask: np.ndarray, k: int) -> np.ndarray:
    return pd.Series(mask.astype(float)).rolling(k, min_periods=1).max().to_numpy(float) > 0


def c2_events(f: Feats) -> pd.DataFrame:
    """Unconditional C2: at-the-top bars with the flag (dedupe 5 bars). Rows: t, dir, reading."""
    p = f.p
    g = c2_flags(f)
    rows = []
    for reading in ("c2a", "c2b"):
        for d, key, at in ((UP, f"{reading}_up", g["at_top"]), (DOWN, f"{reading}_dn",
                                                                  g["at_bot"])):
            raw = np.flatnonzero(g[key] & at & f.warm)
            last = -(10 ** 9)
            for t in raw:
                if t - last >= p.c4_dedupe:
                    rows.append({"t": int(t), "dir": d, "reading": reading})
                    last = t
    cols = ["t", "dir", "reading"]
    return pd.DataFrame(rows, columns=cols) if rows else pd.DataFrame(columns=cols)


# ----------------------------------------------------------------------------- C3
def _range_matrix(f: Feats) -> np.ndarray:
    """bins × bars 0/1: bar t's [low, high] overlaps the bin (same grid as ``f.M``)."""
    nb, n = f.M.shape
    kl = np.floor(np.log(np.where(f.lo > 0, f.lo, np.nan)) / f.step) - f.k0
    kh = np.floor(np.log(np.where(f.h > 0, f.h, np.nan)) / f.step) - f.k0
    ok = np.isfinite(kl) & np.isfinite(kh)
    D = np.zeros((nb + 1, n), dtype=np.int16)
    cols = np.flatnonzero(ok)
    a = np.clip(kl[cols].astype(int), 0, nb - 1)
    b = np.clip(kh[cols].astype(int), 0, nb - 1)
    np.add.at(D, (a, cols), 1)
    np.add.at(D, (b + 1, cols), -1)
    return np.cumsum(D, axis=0, dtype=np.int16)[:nb]


def time_nodes(f: Feats) -> tuple[np.ndarray, np.ndarray]:
    """Per bar t: node bins of the time-at-price histogram of bars [t−L, t−1] (top decile of
    non-empty bins, local maxima ±core, adjacent bins merged to their max). Returns (node bool
    matrix bins × bars, range matrix)."""
    p = f.p
    R = _range_matrix(f)
    nb, n = R.shape
    cs = np.cumsum(R, axis=1, dtype=np.int32)
    T = np.zeros((nb, n), dtype=np.int16)
    L = p.tap_len
    # T[:, t] = sum of R[:, t-L .. t-1]
    T[:, L:] = (cs[:, L - 1:n - 1] - np.concatenate([np.zeros((nb, 1), np.int32),
                                                      cs[:, :n - L - 1]], axis=1)).astype(np.int16)
    del cs
    Tf = np.where(T > 0, T.astype(np.float32), np.nan)
    with np.errstate(all="ignore"):
        thr = np.nanpercentile(Tf, p.node_pct, axis=0)
    del Tf
    m = T.copy()
    for s in range(1, p.node_core + 1):
        m[s:] = np.maximum(m[s:], T[:-s])
        m[:-s] = np.maximum(m[:-s], T[s:])
    node = (T > 0) & (T >= m) & (T >= np.nan_to_num(thr, nan=np.inf)[None, :])
    node[:, :L] = False
    # merge adjacent node bins (ties): keep the lowest bin of each run
    above = np.zeros_like(node)
    above[1:] = node[:-1]
    node &= ~above
    return node, R


def c3_events(f: Feats) -> pd.DataFrame:
    """Breakout events away from a time node. Rows: t, dir, level, d_atr (distance close→level
    in ATR, positive), keep (1 = survives the 10-bar per-direction dedupe)."""
    p = f.p
    node, R = time_nodes(f)
    nb, n = node.shape
    centre = np.exp((np.arange(nb) + f.k0 + 0.5) * f.step)
    csR = np.cumsum(R, axis=1, dtype=np.int32)
    rows = []
    last = {UP: -(10 ** 9), DOWN: -(10 ** 9)}
    for t in range(max(p.tap_len + 1, p.touch_len + 1), n):
        if not f.warm[t]:
            continue
        nd = np.flatnonzero(node[:, t])
        if not len(nd):
            continue
        a = p.brk_atr * f.atr[t]
        touched = (csR[nd, t - 1] - csR[nd, t - 1 - p.touch_len]) > 0
        nd = nd[touched]
        if not len(nd):
            continue
        lv = centre[nd]
        for d in (UP, DOWN):
            if d == UP:
                ok = (f.c[t - 1] < lv + a) & (f.c[t] >= lv + a)
            else:
                ok = (f.c[t - 1] > lv - a) & (f.c[t] <= lv - a)
            if not ok.any():
                continue
            cand = lv[ok]
            L = cand.max() if d == UP else cand.min()          # nearest node behind the close
            keep = 1 if t - last[d] >= p.c3_dedupe else 0
            if keep:
                last[d] = t
            rows.append({"t": t, "dir": d, "level": float(L),
                         "d_atr": float((f.c[t] - L) / f.atr[t] * d), "keep": keep})
    cols = ["t", "dir", "level", "d_atr", "keep"]
    return pd.DataFrame(rows, columns=cols) if rows else pd.DataFrame(columns=cols)


# ----------------------------------------------------------------------------- C4
def c4_events(f: Feats) -> pd.DataFrame:
    """UNACC / SP-gap / SP-fast bars (dedupe 5 bars per type). Rows: t, kind, level (midpoint),
    d_atr (signed distance close→mid in ATR: positive = mid below close)."""
    p = f.p
    med = pd.Series(f.v).rolling(p.unacc_med, min_periods=p.unacc_med).median().shift(1) \
        .to_numpy(float)
    rng = f.h - f.lo
    unacc = (f.v >= p.unacc_vol * med) & (rng <= p.unacc_rng_atr * f.atr_prev)
    ph, pl = np.concatenate([[np.nan], f.h[:-1]]), np.concatenate([[np.nan], f.lo[:-1]])
    gap = (f.lo > ph) | (f.h < pl)
    body = np.abs(f.c - f.o)
    fast = (rng >= p.sp_fast_atr * f.atr_prev) & (body >= p.sp_fast_body * rng) & (rng > 0)
    mid = 0.5 * (f.h + f.lo)
    rows = []
    for kind, mask in (("UNACC", unacc), ("SPGAP", gap), ("SPFAST", fast)):
        last = -(10 ** 9)
        for t in np.flatnonzero(mask & f.warm & np.isfinite(f.atr_prev)):
            if t - last < p.c4_dedupe:
                continue
            last = t
            rows.append({"t": int(t), "kind": kind, "level": float(mid[t]),
                         "d_atr": float((f.c[t] - mid[t]) / f.atr[t])})
    cols = ["t", "kind", "level", "d_atr"]
    return pd.DataFrame(rows, columns=cols) if rows else pd.DataFrame(columns=cols)


# ----------------------------------------------------------------------------- outcomes
def fwd_extreme(x: np.ndarray, H: int, kind: str) -> np.ndarray:
    """min / max of x over (t, t+H] — NaN where the horizon is not fully available."""
    n = len(x)
    out = np.full(n, np.nan)
    if n <= H:
        return out
    s = pd.Series(x[::-1])
    r = (s.rolling(H, min_periods=H).min() if kind == "min" else
         s.rolling(H, min_periods=H).max()).to_numpy(float)[::-1]
    # r[t] = extreme over [t, t+H-1]; we need (t, t+H] → shift by one
    out[:n - 1] = r[1:]
    return out


# ----------------------------------------------------------------------------- the model
PRISM_CLAIMS_TAG = ("lab: PARKED (1d V0) — three stacked balances → fade to the previous POC: +0.65R "
                    "net (+300 bps/trade) vs a geometry-matched same-state random entry, TRAIN +0.98 "
                    "[+0.49, +1.46] / TEST +0.27 [−0.24, +1.33], majors −0.21R on 12 trades, DSR 0.41, "
                    "4h dead in TEST (KILL 4 vs a price-only staircase); revisit-rate claim +7.7pp "
                    "< +10pp bar; C2 vacuum / C3 time-node magnet / C4 unaccepted prints all KILL 1 "
                    "vs distance-matched nulls (prism-claims-2026-09)")
EXIT_PLAN = ("target = POC vùng cân bằng trước (vùng 2); SL = đỉnh/đáy vùng 3 ∓ 0.35×ATR; time-stop "
             "40 nến (kế hoạch thoát của campaign — module này chỉ phát tín hiệu)")


def reason_text(f: Feats, row: pd.Series, c2: dict[str, np.ndarray] | None = None) -> str:
    t = int(row["t"])
    d = int(row["dir"])
    arrow = "↑" if d == UP else "↓"
    c2_txt = ""
    if c2 is not None:
        k = "up" if d == UP else "dn"
        fa = bool(_recent(c2[f"c2a_{k}"], f.p.c2_bars)[t])
        fb = bool(_recent(c2[f"c2b_{k}"], f.p.c2_bars)[t])
        c2_txt = f" · C2 vacuum {'a✓' if fa else 'a✗'}{'b✓' if fb else 'b✗'}"
    return (f"3 vùng cân bằng {arrow} ({row['variant']}) · VA3 {row['val3']:.5g}-{row['vah3']:.5g} "
            f"· POC2 {row['target']:.5g} ({row['d_atr']:.1f} ATR) · stop {row['stop']:.5g}{c2_txt}")


class StackedBalanceModel(SignalModel):
    """C1 book on 1d closes: SHORT after three ascending balances (LONG after three descending),
    target = POC of the previous balance. ``variant`` ∈ V0/V1/V2 (PREREG §2). Needs the 1d frame."""

    name = "stacked_balance"
    intervals = ("1d",)
    warmup = 250
    with_trend = False          # a counter-trend fade by construction
    status_tag = PRISM_CLAIMS_TAG

    def __init__(self, *, params: Params | None = None, variant: str = "V0", **kw) -> None:
        super().__init__(**kw)
        self.claim_params = params or DEFAULT
        self.variant = variant
        self._frames: dict = {}
        self.last_reason: str = ""
        self.last_levels: dict[str, float] = {}

    def evaluate_ex(self, symbol, interval, frames, *, now_ms=None):
        self._frames = frames
        return super().evaluate_ex(symbol, interval, frames, now_ms=now_ms)

    def _setup(self, df: pd.DataFrame, side: str, interval: str) -> Level | None:
        if self.cfg.mode == "atr":
            return None
        return setup_extreme(df, self.claim_params.W, side, interval)

    def _raw(self, symbol, interval, df):
        d1 = self._frames.get(REGIME_INTERVAL)
        if d1 is None or len(d1) < self.warmup or len(df) < self.warmup:
            return None
        f = features(df, d1, interval, self.claim_params)
        sig = c1_signals(f)
        sig = sig[(sig["t"] == f.n - 1) & (sig["variant"] == self.variant) & (sig["k"] >= 3)]
        if not len(sig):
            return None
        row = sig.iloc[0]
        side = SHORT if int(row["dir"]) == UP else LONG
        self.last_levels = {"target": float(row["target"]), "stop": float(row["stop"])}
        self.last_reason = reason_text(f, row, c2_flags(f))
        return side, f"PRISM-claims C1 · {self.last_reason} | {EXIT_PLAN}"
