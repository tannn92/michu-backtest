"""PRISM (Wyckoff + Auction Market Theory + VSA) — the book at https://prism-tape.pages.dev,
mechanised as a ``SignalModel`` (campaign ``research/prism-2026-09``).

Honesty by construction, like ``models.py``: ``PrismModel.status_tag`` carries the campaign's
verdict, and the engine below is a verbatim copy of the campaign's ``prism.py`` (verified bar-for-bar
by ``research/prism-2026-09/scratch/verify_shim.py``). Read ``research/prism-2026-09/ESSENCE.md``
for what each rule is and where the book says it.

Axes (book chapter):  R Rhythm = Sonic R ribbon (3) · I Intensity = VSA candle classes (4) ·
S Structure = volume-at-price histogram nodes (5) · M Migration = calendar-cycle Value Areas +
time-based money flow (6) · Stochastic = slow 14,3,3 timing guest (7).  Phase (6.6 / 8) is named on
the DAILY frame only (11.3) and mapped to the signal frame as-of the last closed daily bar.
Entry (11.2 Markup / Markdown): a quiet (No-Supply / No-Demand) candle at the Dragon after a Harmony
impulse, at an old node, in a daily Markup / Markdown, with the daily stochastic floor holding.
Everything at bar t uses bars <= t. No I/O, no network.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace

import numpy as np
import pandas as pd

from .levels import Level, setup_extreme
from .models import REGIME_INTERVAL, SignalModel

TF_MS = {"1d": 86_400_000, "4h": 14_400_000}
BARS_PER_DAY = {"1d": 1, "4h": 6}
LONG, SHORT = "LONG", "SHORT"
PHASES = ("Markup", "Markdown", "Accumulation", "Reaccumulation", "Distribution",
          "Redistribution")
NA = "NA"
LOOK_PHASE = {("L1", LONG): ("Markup",), ("L1", SHORT): ("Markdown",),
              ("L2", LONG): ("Reaccumulation",), ("L2", SHORT): ("Redistribution",),
              ("L3", LONG): ("Accumulation", "Reaccumulation"),
              ("L3", SHORT): ("Distribution", "Redistribution")}
STOP_K = {"L1": 10, "L2": 40, "L3": 10}
ABLATIONS = ("noR", "noI", "noS", "noM", "noStoch")           # leave-one-out (PREREG §2)
ADD_ONE = ("onlyR", "onlyI", "onlyS", "onlyStoch")           # add-one-in (DISCLOSURES D2)


@dataclass(frozen=True)
class Params:
    """Every number the book does not state (ESSENCE.md marks each one [param])."""

    ema_dragon: int = 34
    ema_mid: int = 89
    ema_long: int = 200
    ema_rise_bars: int = 10
    atr_len: int = 14
    vsa_len: int = 50
    vsa_mad_floor: float = 0.10
    harmony_z: float = 1.0
    absorb_vz: float = 2.0
    absorb_sz: float = 0.5
    quiet_z: float = 0.0        # entry family: "Dead or a very faint" candle
    dead_z: float = -0.5
    climax_vz: float = 4.0
    climax_ban: int = 10        # filter F2
    step_1d: float = 0.010      # log-price bin step
    step_4h: float = 0.005
    profile_bars: int = 120
    node_bg: int = 8
    node_core: int = 2
    node_mult: float = 1.5
    thin_mult: float = 0.3
    va_frac: float = 0.70
    cycle: str = "month"        # "month" | "14d"
    cycle_thin_bars: int = 15
    cycle_erupt: float = 3.0
    rel_flat: float = 0.15
    mf_band: float = 0.05
    n_rel: int = 2
    stoch_k: int = 14
    stoch_s: int = 3
    stoch_d: int = 3
    stoch_zone: float = 20.0
    stoch_floor_tol: float = 10.0
    range_bars: int = 40
    node_touch_atr: float = 0.5
    node_max_atr: float = 3.0
    imp_min_stretch: float = 1.0
    sl_buffer_atr: float = 0.35
    warmup: int = 250
    filters: bool = True

    def step(self, tf: str) -> float:
        return self.step_1d if tf == "1d" else self.step_4h


DEFAULT = Params()
#: one-at-a-time parameter alternatives (PREREG §2, nested trials)
PARAM_ALTS: dict[str, dict] = {
    "ribbon21": {"ema_dragon": 21, "ema_mid": 55, "ema_long": 144},
    "vsa100": {"vsa_len": 100},
    "deadstrict": {"quiet_z": -0.5},
    "profile250": {"profile_bars": 250},
    "cycle14d": {"cycle": "14d", "cycle_thin_bars": 7},
    "stoch21": {"stoch_k": 21, "stoch_s": 5, "stoch_d": 5},
    # relaxations added after the rarity count, before any return number (DISCLOSURES D2)
    "faint": {"quiet_z": 0.5},
    "harmony05": {"harmony_z": 0.5},
    "stretch05": {"imp_min_stretch": 0.5},
}


# ----------------------------------------------------------------------------- indicators
def ema(x: np.ndarray, n: int) -> np.ndarray:
    return pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy(float)


def atr(h: np.ndarray, lo: np.ndarray, c: np.ndarray, n: int) -> np.ndarray:
    pc = np.concatenate([[np.nan], c[:-1]])
    tr = np.nanmax(np.stack([h - lo, np.abs(h - pc), np.abs(lo - pc)]), axis=0)
    return pd.Series(tr).ewm(alpha=1.0 / n, adjust=False).mean().to_numpy(float)


def robust_z(x: np.ndarray, n: int, floor: float) -> np.ndarray:
    """(x − rolling median) / (1.4826 · rolling MAD), MAD floored at ``floor``·median (4.2)."""
    s = pd.Series(x)
    med = s.rolling(n, min_periods=n).median()
    mad = (s - med).abs().rolling(n, min_periods=n).median()
    scale = 1.4826 * np.maximum(mad, floor * med.abs())
    z = (s - med) / scale.replace(0.0, np.nan)
    return z.to_numpy(float)


def slow_stoch(h: np.ndarray, lo: np.ndarray, c: np.ndarray, k: int, s: int, d: int
               ) -> np.ndarray:
    hh = pd.Series(h).rolling(k, min_periods=k).max()
    ll = pd.Series(lo).rolling(k, min_periods=k).min()
    raw = 100.0 * (pd.Series(c) - ll) / (hh - ll).replace(0.0, np.nan)
    return raw.rolling(s, min_periods=s).mean().rolling(d, min_periods=d).mean().to_numpy(float)


# ----------------------------------------------------------------------------- P: the ruler
def bar_profile(o: float, h: float, lo: float, c: float, v: float, step: float,
                k0: int) -> tuple[np.ndarray, np.ndarray]:
    """Distribute one candle's volume over log-price bins: body uniform, wicks tapering linearly
    to zero at the extreme (book 2.3). Returns (bin indices − k0, weights)."""
    if not (v > 0) or not (h > 0) or not (lo > 0):
        return np.zeros(0, dtype=np.int64), np.zeros(0)
    if h <= lo:
        return np.array([int(np.floor(np.log(h) / step)) - k0]), np.array([v])
    b0, b1 = min(o, c), max(o, c)
    lb, lu, ll = b1 - b0, h - b1, b0 - lo
    dens = v / (lb + 0.5 * (lu + ll)) if (lb + lu + ll) > 0 else v
    ka = int(np.floor(np.log(lo) / step))
    kb = int(np.floor(np.log(h) / step))
    ks = np.arange(ka, kb + 1)
    e0 = np.exp(ks * step)
    e1 = np.exp((ks + 1) * step)
    w = np.zeros(len(ks))
    if lb > 0:
        w += dens * np.clip(np.minimum(e1, b1) - np.maximum(e0, b0), 0.0, None)
    if lu > 0:   # density dens·(1 − (x−b1)/lu) on [b1, h]
        a = np.clip(np.maximum(e0, b1), b1, h)
        b = np.clip(np.minimum(e1, h), b1, h)
        w += dens * ((b - a) - ((b - b1) ** 2 - (a - b1) ** 2) / (2.0 * lu))
    if ll > 0:   # density dens·(1 − (b0−x)/ll) on [lo, b0]
        a = np.clip(np.maximum(e0, lo), lo, b0)
        b = np.clip(np.minimum(e1, b0), lo, b0)
        w += dens * ((b - a) - ((b0 - a) ** 2 - (b0 - b) ** 2) / (2.0 * ll))
    w = np.clip(w, 0.0, None)
    tot = w.sum()
    if tot > 0:
        w *= v / tot
    else:
        w = np.zeros(len(ks))
        w[len(ks) // 2] = v
    return ks - k0, w


def price_matrix(df: pd.DataFrame, step: float) -> tuple[np.ndarray, int]:
    """bins × bars float32 volume-at-price matrix (closed candles only; one column per bar)."""
    o, h, lo, c, v = (df[k].to_numpy(float) for k in ("open", "high", "low", "close", "volume"))
    pos = (h > 0) & (lo > 0)
    k0 = int(np.floor(np.log(lo[pos].min()) / step)) - 1
    k1 = int(np.floor(np.log(h[pos].max()) / step)) + 2
    M = np.zeros((k1 - k0, len(df)), dtype=np.float32)
    for t in range(len(df)):
        ks, w = bar_profile(o[t], h[t], lo[t], c[t], v[t], step, k0)
        if len(ks):
            M[ks, t] += w.astype(np.float32)
    return M, k0


def bin_lo(k: np.ndarray | int, k0: int, step: float) -> np.ndarray | float:
    return np.exp((np.asarray(k) + k0) * step)


def bin_hi(k: np.ndarray | int, k0: int, step: float) -> np.ndarray | float:
    return np.exp((np.asarray(k) + k0 + 1) * step)


# ----------------------------------------------------------------------------- S: structure
def _background(P: np.ndarray, bg: int, core: int) -> np.ndarray:
    """Mean of bins [i−bg, i−core] ∪ [i+core, i+bg] per column (book 2.9: node core removed)."""
    nb = P.shape[0]
    cs = np.vstack([np.zeros((1, P.shape[1]), P.dtype), np.cumsum(P, axis=0)])

    def rng_sum(a: np.ndarray, b: np.ndarray) -> np.ndarray:   # sum of bins a..b inclusive
        a = np.clip(a, 0, nb)
        b = np.clip(b + 1, 0, nb)
        return cs[b] - cs[a]

    i = np.arange(nb)
    wide = rng_sum(i - bg, i + bg)
    inner = rng_sum(i - (core - 1), i + (core - 1))
    # constant divisor: bins outside the matrix are zero-volume bins, so the background at a
    # price never depends on how far the matrix extends (causality: future highs/lows must not
    # change a past node)
    cnt = 2 * (bg - core + 1)
    return (wide - inner) / cnt


def _local_max(P: np.ndarray, core: int) -> np.ndarray:
    m = P.copy()
    for s in range(1, core + 1):
        m[s:] = np.maximum(m[s:], P[:-s])
        m[:-s] = np.maximum(m[:-s], P[s:])
    return P >= m


@dataclass
class Structure:
    nb_lo: np.ndarray      # zone containing-or-below close: lower / upper edge (price)
    nb_hi: np.ndarray
    na_lo: np.ndarray      # zone containing-or-above close
    na_hi: np.ndarray
    tgt_up: np.ndarray     # lower edge of the lowest zone with lo >= close + 0.5 ATR
    tgt_dn: np.ndarray     # upper edge of the highest zone with hi <= close − 0.5 ATR
    poc: np.ndarray
    vah: np.ndarray        # central-70%-of-volume upper edge (quantile approximation)
    val: np.ndarray
    ready: np.ndarray      # profile window full


def structure(M: np.ndarray, k0: int, step: float, close: np.ndarray, atrv: np.ndarray,
              p: Params) -> Structure:
    nb, n = M.shape
    W = p.profile_bars
    cs = np.cumsum(M, axis=1, dtype=np.float64)
    P = cs.copy()
    P[:, W:] -= cs[:, :-W]
    bg = _background(P, p.node_bg, p.node_core)
    node = (P >= p.node_mult * bg) & (P > 0) & (bg > 0) & _local_max(P, p.node_core)
    strong = (P >= bg) & (P > 0)
    tot = P.sum(axis=0)
    cq = np.cumsum(P, axis=0)
    lo_q, hi_q = 0.5 * (1 - p.va_frac), 0.5 * (1 + p.va_frac)
    val_k = (cq < lo_q * tot).sum(axis=0)
    vah_k = (cq < hi_q * tot).sum(axis=0)
    poc_k = P.argmax(axis=0)
    out = {k: np.full(n, np.nan) for k in ("nb_lo", "nb_hi", "na_lo", "na_hi", "tgt_up",
                                           "tgt_dn")}
    edges_lo = bin_lo(np.arange(nb), k0, step)
    edges_hi = bin_hi(np.arange(nb), k0, step)
    for t in range(W - 1, n):
        nd = np.flatnonzero(node[:, t])
        if not len(nd) or not np.isfinite(atrv[t]) or not (close[t] > 0):
            continue
        st = strong[:, t]
        # runs of strong bins; keep those containing a node
        d = np.diff(np.concatenate([[0], st.astype(np.int8), [0]]))
        starts, ends = np.flatnonzero(d == 1), np.flatnonzero(d == -1) - 1
        keep = [(a, b) for a, b in zip(starts, ends) if node[a:b + 1, t].any()]
        if not keep:
            continue
        zl = np.array([edges_lo[a] for a, _ in keep])
        zh = np.array([edges_hi[b] for _, b in keep])
        c, a = close[t], atrv[t]
        j = np.flatnonzero(zl <= c)
        if len(j):
            out["nb_lo"][t], out["nb_hi"][t] = zl[j[-1]], zh[j[-1]]
        j = np.flatnonzero(zh >= c)
        if len(j):
            out["na_lo"][t], out["na_hi"][t] = zl[j[0]], zh[j[0]]
        j = np.flatnonzero(zl >= c + 0.5 * a)
        if len(j):
            out["tgt_up"][t] = zl[j[0]]
        j = np.flatnonzero(zh <= c - 0.5 * a)
        if len(j):
            out["tgt_dn"][t] = zh[j[-1]]
    ready = np.zeros(n, dtype=bool)
    ready[W - 1:] = tot[W - 1:] > 0
    return Structure(out["nb_lo"], out["nb_hi"], out["na_lo"], out["na_hi"], out["tgt_up"],
                     out["tgt_dn"], np.where(ready, 0.5 * (edges_lo[poc_k] + edges_hi[poc_k]),
                                             np.nan),
                     np.where(ready, edges_hi[np.minimum(vah_k, nb - 1)], np.nan),
                     np.where(ready, edges_lo[np.minimum(val_k, nb - 1)], np.nan), ready)


# ----------------------------------------------------------------------------- M: migration
def cycle_ids(ts: np.ndarray, cycle: str) -> np.ndarray:
    dt = pd.to_datetime(ts, unit="ms", utc=True)
    if cycle == "month":
        return (dt.year * 12 + dt.month).to_numpy(np.int64)
    if cycle == "14d":
        return (ts // (14 * TF_MS["1d"])).astype(np.int64)
    raise ValueError(cycle)


def value_area(prof: np.ndarray, frac: float) -> tuple[int, int, int]:
    """POC-anchored greedy expansion to ``frac`` of the volume (bin indices poc, lo, hi)."""
    poc = int(prof.argmax())
    tot = prof.sum()
    lo = hi = poc
    cum = prof[poc]
    nb = len(prof)
    while cum < frac * tot and (lo > 0 or hi < nb - 1):
        up = prof[hi + 1] if hi < nb - 1 else -1.0
        dn = prof[lo - 1] if lo > 0 else -1.0
        if up >= dn:
            hi += 1
            cum += prof[hi]
        else:
            lo -= 1
            cum += prof[lo]
    return poc, lo, hi


REL_HIGHER, REL_LOWER, REL_OVL_UP, REL_OVL_DN, REL_INSIDE, REL_OUTSIDE, REL_FLAT = range(7)


def relation(vah: float, val: float, pvah: float, pval: float, disp: float, flat: float) -> int:
    if val > pvah:
        return REL_HIGHER
    if vah < pval:
        return REL_LOWER
    if val >= pval and vah <= pvah:
        return REL_INSIDE
    if val < pval and vah > pvah:
        return REL_OUTSIDE
    if abs(disp) < flat:
        return REL_FLAT
    return REL_OVL_UP if vah > pvah else REL_OVL_DN


@dataclass
class Migration:
    """Per DAILY bar readings of the last COMPLETED cycle(s) (book 6.4) + the running POC."""

    value_dir: np.ndarray   # +1 up / −1 down / 0 flat / nan silent
    mf: np.ndarray          # mean flow of the last 2 completed cycles
    pexp: np.ndarray        # price-expansion direction of the last completed cycle
    val_prev: np.ndarray    # VAL of the last completed cycle
    vah_prev: np.ndarray
    run_poc: np.ndarray     # running (dashed) POC of the current cycle up to t
    silent: np.ndarray      # F1: thin / erupting / not enough cycles
    bright: np.ndarray
    n_cycles: np.ndarray


def migration(M: np.ndarray, k0: int, step: float, df: pd.DataFrame, p: Params) -> Migration:
    ts = df["ts"].to_numpy(np.int64)
    h, lo, v = (df[k].to_numpy(float) for k in ("high", "low", "volume"))
    n = len(df)
    cid = cycle_ids(ts, p.cycle)
    ph, pl = np.concatenate([[np.nan], h[:-1]]), np.concatenate([[np.nan], lo[:-1]])
    up = (h > ph) & (lo >= pl)
    dn = (lo < pl) & (h <= ph)
    uniq, first = np.unique(cid, return_index=True)
    order = np.argsort(first)
    uniq, first = uniq[order], first[order]
    last = np.concatenate([first[1:] - 1, [n - 1]])
    nb = M.shape[0]
    edges_lo = bin_lo(np.arange(nb), k0, step)
    edges_hi = bin_hi(np.arange(nb), k0, step)
    C: list[dict] = []
    run_poc = np.full(n, np.nan)
    for a, b in zip(first, last):
        blk = M[:, a:b + 1].astype(np.float64)
        prof = blk.sum(axis=1)
        cs = np.cumsum(blk, axis=1)
        pk = cs.argmax(axis=0)
        run_poc[a:b + 1] = 0.5 * (edges_lo[pk] + edges_hi[pk])
        d = {"nbars": b - a + 1, "vol": float(v[a:b + 1].sum()),
             "range": float(h[a:b + 1].max() - lo[a:b + 1].min())}
        if prof.sum() > 0:
            poc, kl, kh = value_area(prof, p.va_frac)
            d.update(poc=0.5 * (edges_lo[poc] + edges_hi[poc]), val=edges_lo[kl],
                     vah=edges_hi[kh])
        else:
            d.update(poc=np.nan, val=np.nan, vah=np.nan)
        vu, vd = v[a:b + 1][up[a:b + 1]].sum(), v[a:b + 1][dn[a:b + 1]].sum()
        nu, nd_ = int(up[a:b + 1].sum()), int(dn[a:b + 1].sum())
        d["flow"] = (vu - vd) / (vu + vd) if (vu + vd) > 0 else np.nan
        d["pexp"] = (nu - nd_) / (nu + nd_) if (nu + nd_) > 0 else 0.0
        d["thin"] = d["nbars"] < p.cycle_thin_bars or not np.isfinite(d["poc"])
        C.append(d)
    # relations between consecutive cycles
    rel = np.full(len(C), -1)
    for i in range(1, len(C)):
        c, q = C[i], C[i - 1]
        if c["thin"] or q["thin"]:
            continue
        w = 0.5 * ((c["vah"] - c["val"]) + (q["vah"] - q["val"]))
        disp = ((c["vah"] + c["val"]) - (q["vah"] + q["val"])) / (2.0 * w) if w > 0 else 0.0
        rel[i] = relation(c["vah"], c["val"], q["vah"], q["val"], disp, p.rel_flat)
    out = {k: np.full(n, np.nan) for k in ("value_dir", "mf", "pexp", "val_prev", "vah_prev",
                                           "bright", "n_cycles")}
    silent = np.ones(n, dtype=bool)
    for ci, (a, b) in enumerate(zip(first, last)):
        j = ci - 1                       # last COMPLETED cycle for bars of cycle ci
        if j < 1:
            continue
        rels = rel[j - p.n_rel + 1: j + 1] if j - p.n_rel + 1 >= 1 else rel[1:j + 1]
        if len(rels) < p.n_rel or (rels < 0).any():
            continue
        ups = np.isin(rels, [REL_HIGHER, REL_OVL_UP]).all()
        dns = np.isin(rels, [REL_LOWER, REL_OVL_DN]).all()
        vd = 1.0 if ups else (-1.0 if dns else 0.0)
        flows = [C[j]["flow"], C[j - 1]["flow"]]
        flows = [f for f in flows if np.isfinite(f)]
        if not flows:
            continue
        ranges = [C[q]["range"] for q in range(max(1, j - 6), j) if not C[q]["thin"]]
        erupt = bool(ranges) and C[j]["range"] > p.cycle_erupt * float(np.median(ranges))
        vols = [C[q]["vol"] for q in range(max(0, j - 6), j)]
        out["value_dir"][a:b + 1] = vd
        out["mf"][a:b + 1] = float(np.mean(flows))
        out["pexp"][a:b + 1] = C[j]["pexp"]
        out["val_prev"][a:b + 1] = C[j]["val"]
        out["vah_prev"][a:b + 1] = C[j]["vah"]
        out["bright"][a:b + 1] = C[j]["vol"] / np.median(vols) if vols and np.median(vols) > 0 \
            else np.nan
        out["n_cycles"][a:b + 1] = j
        silent[a:b + 1] = C[j]["thin"] or erupt
    return Migration(out["value_dir"], out["mf"], out["pexp"], out["val_prev"], out["vah_prev"],
                     run_poc, silent, out["bright"], out["n_cycles"])


# ----------------------------------------------------------------------------- R: swings
@dataclass
class Swings:
    """Long-side swing state at each bar (mirror the inputs for the short side)."""

    touch_now: np.ndarray          # price is AT the Dragon after a completed retracement (state 2)
    imp_harmony: np.ndarray        # the impulse leg (start → extreme) had ≥1 with-trend Harmony
    imp_stretch: np.ndarray        # max (high − dragon_hi)/ATR of the current impulse
    imp_stretch_prev: np.ndarray
    ret_lo: np.ndarray             # retracement extreme (min low since the impulse extreme)
    ret_harm_against: np.ndarray   # ≥1 counter-trend Harmony inside the retracement
    ret_depth: np.ndarray          # (dragon_hi − ret_lo)/ATR at the touch
    ret_depth_prev: np.ndarray
    floor_now: np.ndarray          # min %D since the impulse extreme
    floor_prev: np.ndarray


def swings(h: np.ndarray, lo: np.ndarray, c: np.ndarray, d_hi: np.ndarray, atrv: np.ndarray,
           harm_with: np.ndarray, harm_against: np.ndarray, stoch: np.ndarray) -> Swings:
    """Three states: 0 idle (price never left the Dragon since the last swing), 1 impulse (price
    left the Dragon: ``close > dragon_hi``), 2 at-the-Dragon (the retracement has touched the zone
    — "a state, not an exact point", book 3.1 — and no new impulse has started). ``touch_now`` is
    True on every state-2 bar; the retracement extreme keeps updating while price sits there."""
    n = len(c)
    f = {k: np.full(n, np.nan) for k in ("imp_stretch", "imp_stretch_prev", "ret_lo",
                                         "ret_depth", "ret_depth_prev", "floor_now",
                                         "floor_prev")}
    touch_now = np.zeros(n, dtype=bool)
    imp_harm = np.zeros(n, dtype=bool)
    ret_ha = np.zeros(n, dtype=bool)
    state = 0
    imp_hi = stretch = cur_harm = harm_ext = ret_lo = ret_min_d = depth = 0.0
    prev_stretch = prev_depth = prev_floor = np.nan
    ret_harm = False

    def _upd_ret(t: int) -> None:
        nonlocal ret_lo, ret_harm, ret_min_d
        ret_lo = min(ret_lo, lo[t])
        ret_harm = ret_harm or bool(harm_against[t])
        if np.isfinite(stoch[t]):
            ret_min_d = stoch[t] if not np.isfinite(ret_min_d) else min(ret_min_d, stoch[t])

    def _start(t: int) -> None:
        nonlocal state, imp_hi, stretch, cur_harm, harm_ext, ret_lo, ret_harm, ret_min_d
        state = 1
        imp_hi = h[t]
        stretch = (h[t] - d_hi[t]) / atrv[t]
        cur_harm = bool(harm_with[t])
        harm_ext = cur_harm
        ret_lo, ret_harm = lo[t], False
        ret_min_d = stoch[t] if np.isfinite(stoch[t]) else np.nan

    def _store(t: int) -> None:
        f["imp_stretch"][t] = stretch
        f["imp_stretch_prev"][t] = prev_stretch
        f["ret_lo"][t] = ret_lo
        f["floor_now"][t] = ret_min_d
        f["floor_prev"][t] = prev_floor
        f["ret_depth_prev"][t] = prev_depth
        imp_harm[t] = harm_ext
        ret_ha[t] = ret_harm

    for t in range(n):
        if not np.isfinite(d_hi[t]) or not np.isfinite(atrv[t]) or atrv[t] <= 0:
            continue
        if state == 1:
            if h[t] > imp_hi:
                imp_hi = h[t]
                ret_lo, ret_harm = lo[t], False
                ret_min_d = stoch[t] if np.isfinite(stoch[t]) else np.nan
                cur_harm = cur_harm or bool(harm_with[t])
                harm_ext = cur_harm
            else:
                _upd_ret(t)
                cur_harm = cur_harm or bool(harm_with[t])
            stretch = max(stretch, (h[t] - d_hi[t]) / atrv[t])
            _store(t)
            if lo[t] <= d_hi[t]:            # the touch: retracement reaches the Dragon
                state = 2
                touch_now[t] = True
                depth = (d_hi[t] - ret_lo) / atrv[t]
                f["ret_depth"][t] = depth
        elif state == 2:
            if c[t] > d_hi[t]:              # price leaves the Dragon again: new impulse
                prev_stretch, prev_depth, prev_floor = stretch, depth, ret_min_d
                _start(t)
                _store(t)
            else:
                _upd_ret(t)
                depth = (d_hi[t] - ret_lo) / atrv[t]
                _store(t)
                touch_now[t] = True
                f["ret_depth"][t] = depth
        elif c[t] > d_hi[t]:                # idle → impulse
            _start(t)
            _store(t)
    return Swings(touch_now, imp_harm, f["imp_stretch"], f["imp_stretch_prev"], f["ret_lo"],
                  ret_ha, f["ret_depth"], f["ret_depth_prev"], f["floor_now"], f["floor_prev"])


# ----------------------------------------------------------------------------- phase
def phase_daily(c: np.ndarray, e_d: np.ndarray, e_m: np.ndarray, e_l: np.ndarray,
                mg: Migration, p: Params) -> np.ndarray:
    n = len(c)
    out = np.full(n, NA, dtype=object)
    em_prev = np.concatenate([np.full(p.ema_rise_bars, np.nan), e_m[:-p.ema_rise_bars]])
    rising, falling = e_m > em_prev, e_m < em_prev
    mf_up, mf_dn = mg.mf > p.mf_band, mg.mf < -p.mf_band
    contra = ((mg.pexp > p.mf_band) & mf_dn) | ((mg.pexp < -p.mf_band) & mf_up)
    ok = (np.isfinite(mg.value_dir) & np.isfinite(mg.mf) & ~mg.silent & ~contra
          & np.isfinite(e_l) & np.isfinite(em_prev))
    vu, vdn, vflat = mg.value_dir == 1, mg.value_dir == -1, mg.value_dir == 0
    rib_up = (e_d > e_m) & (e_m > e_l) & rising & (c >= e_m)
    rib_dn = (e_d < e_m) & (e_m < e_l) & falling & (c <= e_m)
    out[ok & vu & ~mf_dn & rib_up] = "Markup"
    out[ok & vdn & ~mf_up & rib_dn] = "Markdown"
    out[ok & vflat & mf_up & (c < e_l)] = "Accumulation"
    out[ok & vflat & mf_dn & (c < e_l) & (c < e_m)] = "Redistribution"
    out[ok & vflat & mf_dn & (c > e_l)] = "Distribution"
    out[ok & vflat & mf_up & (c > e_l) & (c >= e_m) & rising] = "Reaccumulation"
    return out


# ----------------------------------------------------------------------------- features
def _asof_daily(ts_sig: np.ndarray, tf: str, ts_d: np.ndarray, cols: dict[str, np.ndarray]
                ) -> dict[str, np.ndarray]:
    """Map daily arrays to signal bars as-of the last CLOSED daily bar (no look-ahead)."""
    if tf == "1d":
        pos = np.searchsorted(ts_d, ts_sig)
        okk = (pos < len(ts_d)) & (ts_d[np.minimum(pos, len(ts_d) - 1)] == ts_sig)
        out = {}
        for k, a in cols.items():
            r = np.full(len(ts_sig), np.nan, dtype=a.dtype if a.dtype != object else object)
            r[okk] = a[pos[okk]]
            out[k] = r
        return out
    avail = ts_d + TF_MS["1d"]
    pos = np.searchsorted(avail, ts_sig + TF_MS[tf], side="right") - 1
    okk = pos >= 0
    out = {}
    for k, a in cols.items():
        if a.dtype == object:
            r = np.full(len(ts_sig), NA, dtype=object)
        else:
            r = np.full(len(ts_sig), np.nan)
        r[okk] = a[pos[okk]]
        out[k] = r
    return out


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
    d_hi: np.ndarray
    d_lo: np.ndarray
    d_mid: np.ndarray
    e_m: np.ndarray
    e_l: np.ndarray
    vz: np.ndarray
    sz: np.ndarray
    pos: np.ndarray
    harmony: np.ndarray
    absorption: np.ndarray
    dead: np.ndarray
    quiet: np.ndarray
    climax_recent: np.ndarray
    st: Structure
    sw: dict[str, Swings]           # LONG / SHORT
    phase: np.ndarray                # daily phase as-of (object)
    mf: np.ndarray                   # daily money flow as-of
    run_poc: np.ndarray
    val_prev: np.ndarray
    vah_prev: np.ndarray
    stoch_d: np.ndarray              # daily %D as-of
    floor_now: dict[str, np.ndarray]
    floor_prev: dict[str, np.ndarray]
    sma200_1d: np.ndarray
    hh40: np.ndarray                 # rolling range excluding t
    ll40: np.ndarray
    warm: np.ndarray
    extras: dict = field(default_factory=dict)

    @property
    def n(self) -> int:
        return len(self.c)


def _daily_block(df1d: pd.DataFrame, p: Params) -> dict:
    """Everything named on the daily chart: ribbon, VSA (for the daily swing machine), migration,
    phase, stochastic and its retracement floors, SMA200."""
    ts = df1d["ts"].to_numpy(np.int64)
    o, h, lo, c, v = (df1d[k].to_numpy(float) for k in ("open", "high", "low", "close",
                                                        "volume"))
    a = atr(h, lo, c, p.atr_len)
    d_hi, d_lo, d_mid = ema(h, p.ema_dragon), ema(lo, p.ema_dragon), ema(c, p.ema_dragon)
    e_m, e_l = ema(c, p.ema_mid), ema(c, p.ema_long)
    vz = robust_z(v, p.vsa_len, p.vsa_mad_floor)
    sz = robust_z(h - lo, p.vsa_len, p.vsa_mad_floor)
    rngp = np.where(h > lo, h - lo, np.nan)
    pos = (c - lo) / rngp
    harm = (vz >= p.harmony_z) & (sz >= p.harmony_z)
    hb, hs = harm & (pos >= 0.5), harm & (pos < 0.5)
    M, k0 = price_matrix(df1d, p.step("1d"))
    mg = migration(M, k0, p.step("1d"), df1d, p)
    ph = phase_daily(c, d_mid, e_m, e_l, mg, p)
    sd = slow_stoch(h, lo, c, p.stoch_k, p.stoch_s, p.stoch_d)
    swl = swings(h, lo, c, d_hi, a, hb, hs, sd)
    sws = swings(-lo, -h, -c, -d_lo, a, hs, hb, 100.0 - sd)
    sma = pd.Series(c).rolling(200, min_periods=200).mean().to_numpy(float)
    return {"ts": ts, "phase": ph, "mf": mg.mf, "run_poc": mg.run_poc, "val_prev": mg.val_prev,
            "vah_prev": mg.vah_prev, "stoch_d": sd, "sma200": sma,
            "floor_now_L": swl.floor_now, "floor_prev_L": swl.floor_prev,
            "floor_now_S": 100.0 - sws.floor_now, "floor_prev_S": 100.0 - sws.floor_prev}


def features(df: pd.DataFrame, df1d: pd.DataFrame, tf: str, p: Params = DEFAULT,
             daily: dict | None = None) -> Feats:
    """All axes on the signal frame ``df`` (1d or 4h), daily context from ``df1d``."""
    if tf not in TF_MS:
        raise ValueError(tf)
    daily = daily or _daily_block(df1d, p)
    ts = df["ts"].to_numpy(np.int64)
    o, h, lo, c, v = (df[k].to_numpy(float) for k in ("open", "high", "low", "close", "volume"))
    n = len(c)
    a = atr(h, lo, c, p.atr_len)
    d_hi, d_lo, d_mid = ema(h, p.ema_dragon), ema(lo, p.ema_dragon), ema(c, p.ema_dragon)
    e_m, e_l = ema(c, p.ema_mid), ema(c, p.ema_long)
    vz = robust_z(v, p.vsa_len, p.vsa_mad_floor)
    sz = robust_z(h - lo, p.vsa_len, p.vsa_mad_floor)
    rngp = np.where(h > lo, h - lo, np.nan)
    pos = (c - lo) / rngp
    harm = (vz >= p.harmony_z) & (sz >= p.harmony_z)
    absorb = (vz >= p.absorb_vz) & (sz <= p.absorb_sz)
    dead = (vz <= p.dead_z) & (sz <= p.dead_z)
    quiet = (vz <= p.quiet_z) & (sz <= p.quiet_z) & ~harm & ~absorb
    climax = (vz >= p.climax_vz).astype(float)
    climax_recent = pd.Series(climax).shift(1).rolling(p.climax_ban, min_periods=1).max() \
        .to_numpy(float) > 0
    M, k0 = price_matrix(df, p.step(tf))
    st = structure(M, k0, p.step(tf), c, a, p)
    hb, hs = harm & (pos >= 0.5), harm & (pos < 0.5)
    dcols = {k: daily[k] for k in ("phase", "mf", "run_poc", "val_prev", "vah_prev", "stoch_d",
                                   "sma200", "floor_now_L", "floor_prev_L", "floor_now_S",
                                   "floor_prev_S")}
    dm = _asof_daily(ts, tf, daily["ts"], dcols)
    sw = {LONG: swings(h, lo, c, d_hi, a, hb, hs, dm["stoch_d"]),
          SHORT: swings(-lo, -h, -c, -d_lo, a, hs, hb, 100.0 - dm["stoch_d"])}
    # short-side ret_lo is −(rally high); expose in price terms
    sw[SHORT].ret_lo = -sw[SHORT].ret_lo
    R = p.range_bars
    hh = pd.Series(h).rolling(R, min_periods=R).max().shift(1).to_numpy(float)
    ll = pd.Series(lo).rolling(R, min_periods=R).min().shift(1).to_numpy(float)
    warm = np.zeros(n, dtype=bool)
    warm[p.warmup:] = True
    warm &= np.isfinite(a) & (a > 0) & np.isfinite(vz) & np.isfinite(sz) & st.ready \
        & np.isfinite(e_l) & np.isfinite(dm["sma200"])
    return Feats(tf, p, ts, o, h, lo, c, v, a, d_hi, d_lo, d_mid, e_m, e_l, vz, sz, pos, harm,
                 absorb, dead, quiet, climax_recent, st, sw, dm["phase"], dm["mf"],
                 dm["run_poc"], dm["val_prev"], dm["vah_prev"], dm["stoch_d"],
                 {LONG: dm["floor_now_L"], SHORT: dm["floor_now_S"]},
                 {LONG: dm["floor_prev_L"], SHORT: dm["floor_prev_S"]}, dm["sma200"], hh, ll,
                 warm)


# ----------------------------------------------------------------------------- entries
def phase_mask(f: Feats, look: str, side: str, ablate: str | None = None) -> np.ndarray:
    """Condition 1 (Migration): the daily phase the look requires. ``noM`` → ribbon only."""
    if ablate == "noM":
        rise = f.e_m > np.concatenate([np.full(f.p.ema_rise_bars, np.nan),
                                       f.e_m[:-f.p.ema_rise_bars]])
        fall = f.e_m < np.concatenate([np.full(f.p.ema_rise_bars, np.nan),
                                       f.e_m[:-f.p.ema_rise_bars]])
        if side == LONG:
            return (f.d_mid > f.e_m) & (f.e_m > f.e_l) & rise & (f.c >= f.e_m)
        return (f.d_mid < f.e_m) & (f.e_m < f.e_l) & fall & (f.c <= f.e_m)
    return np.isin(f.phase.astype(str), LOOK_PHASE[(look, side)])


def regime_mask(f: Feats, side: str) -> np.ndarray:
    """N3 / #014 control: daily SMA200 state as-of the bar."""
    return (f.c > f.sma200_1d) if side == LONG else (f.c < f.sma200_1d)


def stoch_gate(f: Feats, side: str) -> np.ndarray:
    d, fn, fp = f.stoch_d, f.floor_now[side], f.floor_prev[side]
    if side == LONG:
        zone = d >= f.p.stoch_zone
        holds = ~np.isfinite(fp) | (fn >= fp - f.p.stoch_floor_tol)
    else:
        zone = d <= 100.0 - f.p.stoch_zone
        holds = ~np.isfinite(fp) | (fn <= fp + f.p.stoch_floor_tol)
    return zone & holds & np.isfinite(d)


def _l1(f: Feats, side: str, ablate: str | None) -> np.ndarray:
    p, sw = f.p, f.sw[side]
    m = phase_mask(f, "L1", side, ablate)
    if side == LONG:
        node_ok = (np.isfinite(f.st.nb_lo) & (f.st.nb_lo >= f.c - p.node_max_atr * f.atr)
                   & (sw.ret_lo >= f.st.nb_lo) & (f.lo <= f.st.nb_hi + p.node_touch_atr * f.atr))
        rhythm = (sw.touch_now & (f.lo <= f.d_hi) & (f.c >= f.d_lo) & ~sw.ret_harm_against
                  & (sw.imp_stretch >= p.imp_min_stretch))
        running = ~np.isfinite(f.run_poc) | ~np.isfinite(f.val_prev) | (f.run_poc >= f.val_prev)
    else:
        node_ok = (np.isfinite(f.st.na_hi) & (f.st.na_hi <= f.c + p.node_max_atr * f.atr)
                   & (sw.ret_lo <= f.st.na_hi) & (f.h >= f.st.na_lo - p.node_touch_atr * f.atr))
        rhythm = (sw.touch_now & (f.h >= f.d_lo) & (f.c <= f.d_hi) & ~sw.ret_harm_against
                  & (sw.imp_stretch >= p.imp_min_stretch))
        running = ~np.isfinite(f.run_poc) | ~np.isfinite(f.vah_prev) | (f.run_poc <= f.vah_prev)
    intensity = f.quiet & sw.imp_harmony
    if ablate == "noS":
        node_ok = np.ones(f.n, dtype=bool)
    if ablate == "noI":
        intensity = np.ones(f.n, dtype=bool)
    if ablate == "noR":
        rhythm = np.ones(f.n, dtype=bool)
    if ablate == "noM":
        running = np.ones(f.n, dtype=bool)
    stoch = np.ones(f.n, dtype=bool) if ablate == "noStoch" else stoch_gate(f, side)
    if ablate in ADD_ONE:               # phase kept, exactly one other axis added
        ones = np.ones(f.n, dtype=bool)
        keep = ablate[4:]
        node_ok = node_ok if keep == "S" else ones
        intensity = intensity if keep == "I" else ones
        rhythm = rhythm if keep == "R" else ones
        stoch = stoch if keep == "Stoch" else ones
        running = ones
    out = m & node_ok & intensity & rhythm & running & stoch
    if p.filters and ablate not in ("noR", "onlyI", "onlyS", "onlyStoch"):   # F3 aging
        aging = ((sw.imp_stretch < sw.imp_stretch_prev)
                 & (np.nan_to_num(sw.ret_depth, nan=0.0) > sw.ret_depth_prev))
        out &= ~np.nan_to_num(aging, nan=False)
    return out


def _l2(f: Feats, side: str) -> np.ndarray:
    p = f.p
    m = phase_mask(f, "L2", side)
    hh, ll = f.hh40, f.ll40
    width = hh - ll
    ok = np.isfinite(width) & (width > 0)
    R = p.range_bars
    vz_s = pd.Series(np.where(np.isfinite(f.vz), f.vz, -np.inf))
    # index of the brightest bar in the trailing range (excluding t) and its direction
    idx_max = vz_s.shift(1).rolling(R, min_periods=R).apply(lambda w: int(np.argmax(w)),
                                                            raw=True).to_numpy(float)
    bull = (f.c > f.o).astype(float)
    bright_bull = np.full(f.n, False)
    for t in np.flatnonzero(np.isfinite(idx_max)):
        j = t - R + int(idx_max[t])
        bright_bull[t] = bull[j] > 0
    mid = ll + 0.5 * width
    absorb_upper = pd.Series((f.absorption & (f.c > np.where(ok, mid, np.inf))).astype(float)) \
        .shift(1).rolling(R, min_periods=1).max().to_numpy(float) > 0
    absorb_lower = pd.Series((f.absorption & (f.c < np.where(ok, mid, -np.inf))).astype(float)) \
        .shift(1).rolling(R, min_periods=1).max().to_numpy(float) > 0
    d = f.stoch_d
    if side == LONG:
        loc = (f.lo <= ll + 0.25 * width) & (f.c >= ll)
        struct = f.st.poc <= mid
        inten = f.quiet & bright_bull
        clean = ~absorb_upper
        st = (d >= p.stoch_zone) & (d <= 60.0)
    else:
        loc = (f.h >= hh - 0.25 * width) & (f.c <= hh)
        struct = f.st.poc >= mid
        inten = f.quiet & ~bright_bull
        clean = ~absorb_lower
        st = (d <= 100.0 - p.stoch_zone) & (d >= 40.0)
    return m & ok & loc & struct & inten & clean & st & np.isfinite(d)


def _l3(f: Feats, side: str) -> np.ndarray:
    m = phase_mask(f, "L3", side)
    hh, ll = f.hh40, f.ll40
    n = f.n
    out = np.zeros(n, dtype=bool)
    hb, hs = f.harmony & (f.pos >= 0.5), f.harmony & (f.pos < 0.5)
    if side == LONG:
        spring = np.flatnonzero((f.lo < ll) & (f.c > ll))
        sos = np.flatnonzero(hb & (f.c > hh))
    else:
        spring = np.flatnonzero((f.h > hh) & (f.c < hh))
        sos = np.flatnonzero(hs & (f.c < ll))
    for s in spring:                                   # (a) test of spring / upthrust test
        for t in range(s + 1, min(s + 6, n)):
            if not (m[t] and f.quiet[t] and f.v[t] < f.v[s]):
                continue
            if side == LONG and f.lo[t] > f.lo[s] and f.c[t] > ll[s]:
                out[t] = True
            if side == SHORT and f.h[t] < f.h[s] and f.c[t] < hh[s]:
                out[t] = True
    for s in sos:                                      # (b) LPS after SOS / LPSY after SOW
        for t in range(s + 1, min(s + 11, n)):
            if not (m[t] and f.quiet[t]):
                continue
            a = f.atr[t]
            if side == LONG:
                lvl = hh[s]
                if (f.lo[t] <= lvl + 0.5 * a and f.c[t] >= lvl - 0.5 * a
                        and f.lo[s + 1:t + 1].min() > lvl - 1.0 * a):
                    out[t] = True
            else:
                lvl = ll[s]
                if (f.h[t] >= lvl - 0.5 * a and f.c[t] <= lvl + 0.5 * a
                        and f.h[s + 1:t + 1].max() < lvl + 1.0 * a):
                    out[t] = True
    return out


def detect(f: Feats, look: str, side: str, ablate: str | None = None) -> np.ndarray:
    """Boolean signal mask for (look, side) at each bar's close; ``ablate`` only for L1."""
    if look == "L1":
        m = _l1(f, side, ablate)
    elif look == "L2":
        m = _l2(f, side)
    elif look == "L3":
        m = _l3(f, side)
    else:
        raise ValueError(look)
    m = m & f.warm
    if f.p.filters:
        m &= ~f.climax_recent                          # F2
    return m


def stop_price(f: Feats, i: np.ndarray, side: str, look: str) -> np.ndarray:
    """PREREG §3 stop: K-bar extreme (incl. t) ∓ 0.35 ATR — identical for book and null."""
    k = STOP_K[look]
    if side == LONG:
        ext = pd.Series(f.lo).rolling(k, min_periods=1).min().to_numpy(float)
        return ext[i] - f.p.sl_buffer_atr * f.atr[i]
    ext = pd.Series(f.h).rolling(k, min_periods=1).max().to_numpy(float)
    return ext[i] + f.p.sl_buffer_atr * f.atr[i]


def reason_text(f: Feats, t: int, side: str) -> str:
    """Phase + the axes that agree, e.g. 'Markup · Rhythm ✓ Intensity ✓(no-supply) …'."""
    sw = f.sw[side]
    ph = str(f.phase[t])
    r = "✓" if sw.touch_now[t] and not sw.ret_harm_against[t] else "✗"
    iq = "no-supply" if side == LONG else "no-demand"
    i = f"✓({iq})" if f.quiet[t] and sw.imp_harmony[t] else "✗"
    s_ok = np.isfinite(f.st.nb_lo[t]) if side == LONG else np.isfinite(f.st.na_hi[t])
    s = "✓(node)" if s_ok else "✗"
    mf = f.mf[t]
    m = "↑" if np.isfinite(mf) and mf > f.p.mf_band else ("↓" if np.isfinite(mf)
                                                          and mf < -f.p.mf_band else "→")
    st = "✓" if stoch_gate(f, side)[t] else "✗"
    return f"{ph} · Rhythm {r} Intensity {i} Structure {s} Migration {m} Stoch {st}"


def with_params(p: Params, **kw) -> Params:
    return replace(p, **kw)


# ----------------------------------------------------------------------------- the model
#: campaign verdict (research/prism-2026-09/FINDINGS.md §0) — filled by the campaign
PRISM_TAG = ("lab: KILL type 1 (4h) / PARKED n-blocked (1d) — PRISM ch.11 entry as written fires "
             "2-4×/73 symbols/6.7y on 1d; 4h LONG −0.50R vs a phase-matched random entry (TEST CI "
             "< 0), 4h SHORT sign-flips TRAIN −0.37/TEST +0.67 and its lift dies on crash-strip; no "
             "axis adds information on 4h; the Migration phase trails a plain SMA200 state "
             "(prism-2026-09)")
EXIT_PLAN = ("SL = cực trị 10 nến ∓ 0.35×ATR (dưới/trên mức cấu trúc vừa đỡ/cản); sách KHÔNG có "
             "target — thoát khi thesis vô hiệu: đóng cửa qua EMA89 ngược chiều hoặc money-flow "
             "tháng đảo chiều (kế hoạch thoát của campaign — module này chỉ phát tín hiệu)")


class PrismModel(SignalModel):
    """Chapter-11 Markup-pullback LONG / Markdown-rally SHORT on 4h and 1d closes.

    Needs the 1d frame in ``frames`` (phase, Migration, Stochastic are daily by the book). Fires
    at most once per at-the-Dragon dwell per (symbol, interval, side): once a signal has been
    sent, the same dwell is silent until price leaves the Dragon again."""

    name = "prism"
    intervals = ("4h", "1d")
    warmup = 250
    with_trend = False          # the daily PRISM phase is its own (stricter) direction gate
    status_tag = PRISM_TAG

    def __init__(self, *, params: Params | None = None, **kw) -> None:
        super().__init__(**kw)
        self.prism_params = params or DEFAULT
        self._frames: dict = {}
        self._last_fire: dict[tuple[str, str, str], int] = {}
        self.last_reason: str = ""

    def evaluate_ex(self, symbol, interval, frames, *, now_ms=None):
        self._frames = frames
        return super().evaluate_ex(symbol, interval, frames, now_ms=now_ms)

    def _setup(self, df: pd.DataFrame, side: str, interval: str) -> Level | None:
        if self.cfg.mode == "atr":
            return None
        return setup_extreme(df, STOP_K["L1"], side, interval)

    def _raw(self, symbol, interval, df):
        d1 = self._frames.get(REGIME_INTERVAL)
        if d1 is None or len(d1) < self.warmup or len(df) < self.warmup:
            return None
        f = features(df, d1, interval, self.prism_params)
        for side in (LONG, SHORT):
            if not bool(detect(f, "L1", side)[-1]):
                continue
            key = (symbol, interval, side)
            last = self._last_fire.get(key)
            if last is not None:
                hit = np.flatnonzero(f.ts == last)
                if len(hit) and bool(f.sw[side].touch_now[hit[0]:].all()):
                    continue                        # same Dragon dwell already signalled
            self._last_fire[key] = int(f.ts[-1])
            self.last_reason = reason_text(f, f.n - 1, side)
            return side, f"PRISM ch.11 · {self.last_reason} | {EXIT_PLAN}"
        return None
