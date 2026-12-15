"""Impulse → value-area retest → acceptance → POC target (campaign ``research/va-retest-2026-09``).

The PRISM *author's* actual trades (@prismtape, 08-09/2026) — not the book's chapter-11 entry,
which never fires on the daily chart (``research/prism-2026-09``). Read on 1d/3d/1w: after an
impulse leg (Sonic R ribbon left behind, big Harmony bars), price builds a new value area; the
first retest of its lower edge that closes back inside ("market rejected trades below 76k") is an
acceptance signal; the trade targets the POC / high-volume node of the prior larger range above;
invalidation is a WEEKLY close below the tested node; exit before the POC when the delta turns.

Honesty by construction, like ``models.py``: ``VARetestModel.status_tag`` carries the campaign's
verdict. The engine below IS the campaign's detector (``research/va-retest-2026-09/va_retest.py``
imports it, so the shipped rule and the tested rule cannot drift). Every feature at bar t uses
bars <= t only. Building blocks (EMA, Wilder ATR, robust-z VSA classes, volume-at-price matrix,
POC-anchored 70% value area) are imported from ``prism.py`` — nothing is re-implemented.
No I/O, no network.
"""
from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

from .levels import Level, setup_extreme
from .models import REGIME_INTERVAL, SignalModel
from .prism import TF_MS, atr, bin_hi, bin_lo, ema, price_matrix, robust_z, value_area

LONG, SHORT = "LONG", "SHORT"
BARS_PER_DAY = {"1d": 1, "4h": 6}
LOOKS = ("L1", "L2", "L3")          # L1 1d primary · L2 4h retest bar · L3 no-VSA ablation
__all__ = ["BARS_PER_DAY", "LONG", "LOOKS", "SHORT", "DailyCtx", "Feats", "Params", "DEFAULT",
           "VARetestModel", "VA_RETEST_TAG", "daily_context", "detect", "features",
           "reason_text", "signal_levels", "week_end_flags"]


@dataclass(frozen=True)
class Params:
    """Every number the author does not state (PREREG §2 declares each; k is the sensitivity)."""

    atr_len: int = 14
    ema_dragon: int = 34
    ema_mid: int = 89
    ema_long: int = 200
    imp_k: float = 1.5          # impulse = close-to-close move >= 2*k*ATR(at the start) ...
    imp_bars: int = 10          # ... over <= imp_bars bars
    vsa_len: int = 50
    vsa_mad_floor: float = 0.10
    harmony_z: float = 1.0
    absorb_vz: float = 2.0
    absorb_sz: float = 0.5
    quiet_z: float = 0.0
    step_1d: float = 0.010      # log-price bin step of the daily profiles
    step_4h: float = 0.005
    va_frac: float = 0.70
    dev_min_bars: int = 5       # the developing value area needs this many bars (book 12.2)
    band_below_atr: float = 0.5  # retest band: [VA_low - 0.5 ATR, VA_low + 0.25 ATR]
    band_above_atr: float = 0.25
    episode_max: int = 60       # bars after the impulse-confirm bar before the episode expires
    tgt_bars: int = 365         # prior-range profile = tgt_bars bars ending tgt_gap bars before t
    tgt_gap: int = 20
    tgt_min_atr: float = 1.0
    stop_days: int = 5          # anchor node = extreme of the last stop_days days (incl. t) — the
                                # retest low itself; 5 so the impulse bars never set the stop
    stop_atr: float = 1.5       # hard stop = anchor -/+ stop_atr * ATR
    delta_bars: int = 20        # cumulative delta proxy window (days)
    tp2_arm_r: float = 1.0      # TP2 (delta turns negative) only after +1R has printed
    time_stop_days: int = 60
    warmup: int = 250

    def step(self, tf: str) -> float:
        return self.step_1d if tf == "1d" else self.step_4h


DEFAULT = Params()
PARAM_ALTS: dict[str, dict] = {"k10": {"imp_k": 1.0}, "k20": {"imp_k": 2.0},
                               "stop075": {"stop_atr": 0.75}, "tgt180": {"tgt_bars": 180}}


def with_params(p: Params, **kw) -> Params:
    return replace(p, **kw)


# ----------------------------------------------------------------------------- calendar
def week_end_flags(ts: np.ndarray, tf: str) -> np.ndarray:
    """True on the LAST bar of each ISO week present in ``ts`` (the bar whose close is the
    weekly close — Binance weekly candles open Monday 00:00 UTC). Causal: a bar is a week end
    iff the next bar belongs to another week; the final bar is flagged only if it closes the
    week by the clock."""
    dt = pd.to_datetime(ts, unit="ms", utc=True)
    wk = (dt.isocalendar().year.to_numpy(np.int64) * 100
          + dt.isocalendar().week.to_numpy(np.int64))
    out = np.zeros(len(ts), dtype=bool)
    out[:-1] = wk[1:] != wk[:-1]
    if len(ts):
        last_close = pd.to_datetime(ts[-1] + TF_MS[tf], unit="ms", utc=True)
        out[-1] = last_close.isocalendar().week != dt[-1].isocalendar().week
    return out


# ----------------------------------------------------------------------------- daily context
@dataclass
class DailyCtx:
    """Per DAILY bar, long-side arrays (short side = the mirror, stored under ``S``)."""

    ts: np.ndarray
    atr: np.ndarray
    sma200: np.ndarray
    week_end: np.ndarray
    cdelta: np.ndarray                 # rolling sum of signed volume (delta proxy)
    harm_bull: np.ndarray
    harm_bear: np.ndarray
    quiet: np.ndarray
    L: dict[str, np.ndarray]           # ep_id, ep_s, ep_e, va_edge, va_far, poc_dev, tgt, imp_pct
    S: dict[str, np.ndarray]


def _vsa(h: np.ndarray, lo: np.ndarray, c: np.ndarray, v: np.ndarray, p: Params
         ) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    vz = robust_z(v, p.vsa_len, p.vsa_mad_floor)
    sz = robust_z(h - lo, p.vsa_len, p.vsa_mad_floor)
    rngp = np.where(h > lo, h - lo, np.nan)
    pos = (c - lo) / rngp
    harm = (vz >= p.harmony_z) & (sz >= p.harmony_z)
    absorb = (vz >= p.absorb_vz) & (sz <= p.absorb_sz)
    quiet = (vz <= p.quiet_z) & (sz <= p.quiet_z) & ~harm & ~absorb
    return harm & (pos >= 0.5), harm & (pos < 0.5), quiet, pos


def _episodes(c: np.ndarray, a: np.ndarray, above: np.ndarray, harm_with: np.ndarray,
              week_end: np.ndarray, cs: np.ndarray, edges_lo: np.ndarray, edges_hi: np.ndarray,
              p: Params) -> dict[str, np.ndarray]:
    """Long-side episode state machine on (possibly mirrored) daily inputs.

    Impulse-confirm bar e: ``c[e] - min(c[e-N..e-1]) >= 2*k*ATR[s]`` (s = argmin, ATR taken at
    the START so the impulse does not inflate its own yardstick), ``above[e]`` (close above the
    whole ribbon) and >= 1 with-trend Harmony bar in [s, e]. Leg end L = first bar after e with a
    down close; developing profile = bars [L, t-1]; its 70% value area gives ``va_edge`` (the
    lower edge, the tested node) and ``va_far``. The episode ends on a full retrace
    (``c[t] < c[s]``), a weekly close below ``va_edge``, or ``episode_max`` bars after e.
    ``cs`` = column-cumsum of the volume-at-price matrix (bins x bars+1)."""
    n = len(c)
    ep_id = np.full(n, -1, dtype=np.int64)
    ep_s = np.full(n, -1, dtype=np.int64)
    ep_e = np.full(n, -1, dtype=np.int64)
    va_edge = np.full(n, np.nan)
    va_far = np.full(n, np.nan)
    poc_dev = np.full(n, np.nan)
    imp_pct = np.full(n, np.nan)
    active, eid = False, 0
    s = e = leg = -1
    N = p.imp_bars
    for t in range(N + 1, n):
        if not (np.isfinite(a[t]) and a[t] > 0):
            continue
        if active:
            if leg < 0 and c[t] <= c[t - 1]:
                leg = t
            if leg >= 0 and (t - 1) - leg + 1 >= p.dev_min_bars:
                prof = cs[:, t] - cs[:, leg]          # bars leg..t-1 (cs[:, j] = sum of bars < j)
                if prof.sum() > 0:
                    k_poc, kl, kh = value_area(prof, p.va_frac)
                    va_edge[t], va_far[t] = edges_lo[kl], edges_hi[kh]
                    poc_dev[t] = 0.5 * (edges_lo[k_poc] + edges_hi[k_poc])
            ep_id[t], ep_s[t], ep_e[t] = eid, s, e
            imp_pct[t] = c[e] / c[s] - 1.0
            dead = (c[t] < c[s]) or (t - e > p.episode_max) \
                or (week_end[t] and np.isfinite(va_edge[t]) and c[t] < va_edge[t])
            if dead:
                active = False
            continue
        win = c[t - N:t]
        j = int(np.argmin(win))
        s0 = t - N + j
        if not (np.isfinite(a[s0]) and a[s0] > 0):
            continue
        if (c[t] - c[s0] >= 2.0 * p.imp_k * a[s0]) and above[t] and harm_with[s0:t + 1].any():
            active, eid = True, eid + 1
            s, e, leg = s0, t, -1
            ep_id[t], ep_s[t], ep_e[t] = eid, s, e
            imp_pct[t] = c[e] / c[s] - 1.0
    return {"ep_id": ep_id, "ep_s": ep_s, "ep_e": ep_e, "va_edge": va_edge, "va_far": va_far,
            "poc_dev": poc_dev, "imp_pct": imp_pct}


def _targets(c: np.ndarray, a: np.ndarray, cs: np.ndarray, edges_lo: np.ndarray,
             edges_hi: np.ndarray, p: Params, side: str) -> np.ndarray:
    """TP1 per bar: POC of the prior-range profile (``tgt_bars`` bars ending ``tgt_gap`` bars
    before t) if it lies beyond entry +/- ``tgt_min_atr`` ATR, else the highest-volume bin of
    that profile beyond it; NaN when nothing is there. Identical formula for setup and null."""
    n = len(c)
    out = np.full(n, np.nan)
    mids = 0.5 * (edges_lo + edges_hi)
    for t in range(p.tgt_bars + p.tgt_gap, n):
        if not (np.isfinite(a[t]) and a[t] > 0):
            continue
        hi_j = t - p.tgt_gap + 1                     # bars [t-gap-bars+1, t-gap]
        prof = cs[:, hi_j] - cs[:, hi_j - p.tgt_bars]
        if prof.sum() <= 0:
            continue
        k_poc = int(prof.argmax())
        if side == LONG:
            lim = c[t] + p.tgt_min_atr * a[t]
            if mids[k_poc] >= lim:
                out[t] = mids[k_poc]
                continue
            cand = np.flatnonzero(edges_lo >= lim)
        else:
            lim = c[t] - p.tgt_min_atr * a[t]
            if mids[k_poc] <= lim:
                out[t] = mids[k_poc]
                continue
            cand = np.flatnonzero(edges_hi <= lim)
        if len(cand) and prof[cand].max() > 0:
            out[t] = mids[cand[int(np.argmax(prof[cand]))]]
    return out


def daily_context(df1d: pd.DataFrame, p: Params = DEFAULT) -> DailyCtx:
    ts = df1d["ts"].to_numpy(np.int64)
    o, h, lo, c, v = (df1d[k].to_numpy(float) for k in ("open", "high", "low", "close",
                                                        "volume"))
    a = atr(h, lo, c, p.atr_len)
    d_hi, d_lo = ema(h, p.ema_dragon), ema(lo, p.ema_dragon)
    e_m, e_l = ema(c, p.ema_mid), ema(c, p.ema_long)
    hb, hs, quiet, pos = _vsa(h, lo, c, v, p)
    sma = pd.Series(c).rolling(200, min_periods=200).mean().to_numpy(float)
    we = week_end_flags(ts, "1d")
    signed = v * (2.0 * np.nan_to_num(pos, nan=0.5) - 1.0)
    cdelta = pd.Series(signed).rolling(p.delta_bars, min_periods=p.delta_bars).sum() \
        .to_numpy(float)
    M, k0 = price_matrix(df1d, p.step_1d)
    nb = M.shape[0]
    cs = np.concatenate([np.zeros((nb, 1)), np.cumsum(M.astype(np.float64), axis=1)], axis=1)
    edges_lo, edges_hi = bin_lo(np.arange(nb), k0, p.step_1d), bin_hi(np.arange(nb), k0,
                                                                        p.step_1d)
    above = c > np.fmax(np.fmax(d_hi, e_m), e_l)
    below = c < np.fmin(np.fmin(d_lo, e_m), e_l)
    L = _episodes(c, a, above, hb, we, cs, edges_lo, edges_hi, p)
    L["tgt"] = _targets(c, a, cs, edges_lo, edges_hi, p, LONG)
    # mirror: negate prices → the long machine runs on the short side; un-negate the levels
    S = _episodes(-c, a, below, hs, we, cs[::-1], -edges_hi[::-1], -edges_lo[::-1], p)
    for k in ("va_edge", "va_far", "poc_dev"):
        S[k] = -S[k]
    # imp_pct = c[e]/c[s] - 1 is sign-invariant under negation → already the real-price ratio
    S["tgt"] = _targets(c, a, cs, edges_lo, edges_hi, p, SHORT)
    return DailyCtx(ts, a, sma, we, cdelta, hb, hs, quiet, L, S)


# ----------------------------------------------------------------------------- signal frame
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
    atr: np.ndarray            # signal-TF ATR (stops/bands on 4h use the DAILY ATR: ``atr_d``)
    atr_d: np.ndarray
    sma200: np.ndarray
    week_end: np.ndarray
    cdelta: np.ndarray         # signal-TF delta proxy (delta_bars days)
    harm_bull: np.ndarray
    harm_bear: np.ndarray
    quiet: np.ndarray
    L: dict[str, np.ndarray]
    S: dict[str, np.ndarray]
    warm: np.ndarray

    @property
    def n(self) -> int:
        return len(self.c)

    def side(self, side: str) -> dict[str, np.ndarray]:
        return self.L if side == LONG else self.S


def _asof(ts_sig: np.ndarray, tf: str, ts_d: np.ndarray, cols: dict[str, np.ndarray]
          ) -> dict[str, np.ndarray]:
    """Daily arrays as known at the CLOSE of each signal bar (last CLOSED daily bar; on 1d the
    same bar). No look-ahead."""
    if tf == "1d":
        pos = np.searchsorted(ts_d, ts_sig)
        ok = (pos < len(ts_d)) & (ts_d[np.minimum(pos, len(ts_d) - 1)] == ts_sig)
    else:
        avail = ts_d + TF_MS["1d"]
        pos = np.searchsorted(avail, ts_sig + TF_MS[tf], side="right") - 1
        ok = pos >= 0
    out = {}
    for k, arr in cols.items():
        if arr.dtype.kind in "iu":
            r = np.full(len(ts_sig), -1, dtype=arr.dtype)
        elif arr.dtype == bool:
            r = np.zeros(len(ts_sig), dtype=bool)
        else:
            r = np.full(len(ts_sig), np.nan)
        r[ok] = arr[pos[ok]]
        out[k] = r
    return out


def features(df: pd.DataFrame, df1d: pd.DataFrame, tf: str, p: Params = DEFAULT,
             ctx: DailyCtx | None = None) -> Feats:
    if tf not in BARS_PER_DAY:
        raise ValueError(tf)
    ctx = ctx or daily_context(df1d, p)
    ts = df["ts"].to_numpy(np.int64)
    o, h, lo, c, v = (df[k].to_numpy(float) for k in ("open", "high", "low", "close", "volume"))
    a = atr(h, lo, c, p.atr_len)
    hb, hs, quiet, pos = _vsa(h, lo, c, v, p)
    bpd = BARS_PER_DAY[tf]
    signed = v * (2.0 * np.nan_to_num(pos, nan=0.5) - 1.0)
    cdelta = pd.Series(signed).rolling(p.delta_bars * bpd, min_periods=p.delta_bars * bpd) \
        .sum().to_numpy(float)
    cols = {"atr_d": ctx.atr, "sma200": ctx.sma200}
    for side, d in (("L", ctx.L), ("S", ctx.S)):
        for k, arr in d.items():
            cols[f"{side}_{k}"] = arr
    m = _asof(ts, tf, ctx.ts, cols)
    L = {k[2:]: arr for k, arr in m.items() if k.startswith("L_")}
    S = {k[2:]: arr for k, arr in m.items() if k.startswith("S_")}
    we = week_end_flags(ts, tf)
    warm = np.zeros(len(c), dtype=bool)
    warm[p.warmup * bpd:] = True
    warm &= np.isfinite(a) & (a > 0) & np.isfinite(m["atr_d"]) & np.isfinite(m["sma200"])
    return Feats(tf, p, ts, o, h, lo, c, v, a, m["atr_d"], m["sma200"], we, cdelta, hb, hs,
                 quiet, L, S, warm)


# ----------------------------------------------------------------------------- detector
def detect(f: Feats, side: str, look: str = "L1") -> np.ndarray:
    """Signal mask at each bar's CLOSE. One signal per impulse episode: the FIRST bar whose
    extreme touches the retest band around the value-area edge AND closes back inside AND (unless
    ``look == 'L3'``) is a quiet (no-supply / no-demand) bar or a with-trend Harmony bar.
    Failed retests (close beyond the edge) do not fire and do not consume the episode."""
    if look not in LOOKS:
        raise ValueError(look)
    d, p, a = f.side(side), f.p, f.atr_d
    edge = d["va_edge"]
    if side == LONG:
        touch = (f.lo <= edge + p.band_above_atr * a) & (f.lo >= edge - p.band_below_atr * a)
        accept = f.c > edge
        vsa = f.quiet | f.harm_bull
    else:
        touch = (f.h >= edge - p.band_above_atr * a) & (f.h <= edge + p.band_below_atr * a)
        accept = f.c < edge
        vsa = f.quiet | f.harm_bear
    ok = np.isfinite(edge) & (d["ep_id"] >= 0) & touch & accept & f.warm
    if look != "L3":
        ok &= vsa
    out = np.zeros(f.n, dtype=bool)
    seen: set[int] = set()
    for t in np.flatnonzero(ok):
        eid = int(d["ep_id"][t])
        if eid in seen:
            continue
        seen.add(eid)
        out[t] = True
    return out


def signal_levels(f: Feats, t: int, side: str) -> dict[str, float]:
    """Anchor node (K-day extreme incl. t), hard stop, TP1 — the campaign's frozen formulas."""
    p, k = f.p, f.p.stop_days * BARS_PER_DAY[f.tf]
    a = f.atr_d[t]
    lo_k = float(np.min(f.lo[max(0, t - k + 1):t + 1]))
    hi_k = float(np.max(f.h[max(0, t - k + 1):t + 1]))
    d = f.side(side)
    if side == LONG:
        return {"node": lo_k, "stop": lo_k - p.stop_atr * a, "tp1": float(d["tgt"][t]),
                "va_edge": float(d["va_edge"][t]), "poc_dev": float(d["poc_dev"][t])}
    return {"node": hi_k, "stop": hi_k + p.stop_atr * a, "tp1": float(d["tgt"][t]),
            "va_edge": float(d["va_edge"][t]), "poc_dev": float(d["poc_dev"][t])}


def reason_text(f: Feats, t: int, side: str) -> str:
    d = f.side(side)
    lv = signal_levels(f, t, side)
    cls = "Harmony" if (f.harm_bull[t] if side == LONG else f.harm_bear[t]) else \
        ("no-supply" if side == LONG else "no-demand") if f.quiet[t] else "plain"
    edge_word = "VA_low" if side == LONG else "VA_high"
    inval = "weekly < node" if side == LONG else "weekly > node"
    tp = f"{lv['tp1']:.4g}" if np.isfinite(lv["tp1"]) else "none"
    return (f"impulse {100 * d['imp_pct'][t]:+.1f}% · retest {edge_word} {lv['va_edge']:.4g} · "
            f"acceptance ({cls}) · POC {tp} · invalidation {inval} {lv['node']:.4g}")


# ----------------------------------------------------------------------------- the model
#: campaign verdict (research/va-retest-2026-09/FINDINGS.md §0) — filled by the campaign
VA_RETEST_TAG = ("lab: KILL type 1 (zero-info) — the author's impulse→VA-retest→acceptance LONG "
                 "(498 trades, 73 perps, 2020-26) is +0.00R vs a random entry in the same SMA200 "
                 "state under the same exits (TRAIN +0.00 / TEST +0.01, CIs cover 0, gross too); "
                 "payoff 1.31 < null 1.39; the VSA condition adds nothing (L3 ≈ L1); the SHORT "
                 "mirror's TRAIN lift (+0.17R, all 2021) dies in TEST (+0.00); BTC 12 trades. "
                 "Faithful to the author's 29/08→ 76.9k / 88k / weekly<node call (va-retest-2026-09)")
EXIT_PLAN = ("SL cứng = node − 1,5×ATR ngày; vô hiệu = ĐÓNG TUẦN dưới node → thoát mở nến kế; "
             "TP1 = POC/node khối lượng lớn của vùng cũ phía trên; TP2 = thoát khi delta 20 phiên "
             "âm sau khi đã +1R; hết hạn 60 phiên (kế hoạch thoát của campaign — module này chỉ "
             "phát tín hiệu)")


class VARetestModel(SignalModel):
    """LONG/SHORT on 1d closes (``L1``); optional 4h retest bar (``L2``). Needs the 1d frame."""

    name = "va_retest"
    intervals = ("1d",)
    warmup = 250
    with_trend = False          # the impulse above/below the whole ribbon is its own gate
    status_tag = VA_RETEST_TAG

    def __init__(self, *, params: Params | None = None, look: str = "L1", **kw) -> None:
        super().__init__(**kw)
        self.va_params = params or DEFAULT
        self.look = look
        self._frames: dict = {}
        self.last_reason: str = ""
        self.last_levels: dict[str, float] = {}

    def evaluate_ex(self, symbol, interval, frames, *, now_ms=None):
        self._frames = frames
        return super().evaluate_ex(symbol, interval, frames, now_ms=now_ms)

    def _setup(self, df: pd.DataFrame, side: str, interval: str) -> Level | None:
        if self.cfg.mode == "atr":
            return None
        return setup_extreme(df, self.va_params.stop_days * BARS_PER_DAY[interval], side,
                             interval)

    def _raw(self, symbol, interval, df):
        d1 = self._frames.get(REGIME_INTERVAL)
        if d1 is None or len(d1) < self.warmup or len(df) < self.warmup:
            return None
        f = features(df, d1, interval, self.va_params)
        for side in (LONG, SHORT):
            if not bool(detect(f, side, self.look)[-1]):
                continue
            self.last_levels = signal_levels(f, f.n - 1, side)
            self.last_reason = reason_text(f, f.n - 1, side)
            return side, f"VA-retest · {self.last_reason} | {EXIT_PLAN}"
        return None
