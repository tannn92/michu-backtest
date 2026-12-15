"""Tier-1 harness for campaign `prism-claims-2026-09` (PREREG.md, sha in PREREG.sha256).

Per symbol × timeframe (× parameter set) a worker computes every claim's events, their outcomes
(revisit within H bars) and the count-, state- and distance-matched null draws (200 per event),
plus the C1 fade book with its geometry-matched same-state null, the price-only staircase
control and the continuation comparator. The main process pools symbols and prints every cell.

No network: reads only `scratch/klines` (symlink), `scratch/klines_ext` (ZEC faithfulness) and the
funding cache. Writes `results.csv`, `verdict.json`, `scratch/events/*.parquet`.
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
import warnings
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import claims as C  # noqa: E402
from claims import CORE, DOWN, MAJORS, UP, YEARS  # noqa: E402
from hlbot.signals import prism_claims as PC  # noqa: E402

sys.path.insert(0, str(C.ROOT))
from hlbot.backtest.deflated_sharpe import deflated_sharpe_ratio  # noqa: E402

warnings.filterwarnings("ignore", category=RuntimeWarning)
OUT = HERE / "scratch"
EVDIR = OUT / "events"
N_NULL, N_BOOT, N_CBOOT, SEED = 200, 2000, 500, 20260923
FEE, FEES = 5.0, (0.0, 1.5, 5.0, 10.0, 16.4)
H_C1, H_C3, H_C4 = (20, 40), (20, 40, 60), (20, 40)
H_PRIMARY = {"C1": 40, "C3": 40, "C4": 40}
CAP = 40
BOOK_VARIANTS = ("V0", "V1", "V2")
PTAGS = ("base",) + tuple(PC.PARAM_ALTS)
REASONS = {0: "stop", 1: "target", 2: "time", 3: "eos"}
BARS_PER_YEAR = {"1d": 365.0, "4h": 6 * 365.0}


def rng_for(*parts) -> np.random.Generator:
    h = hashlib.sha256("|".join(str(x) for x in parts).encode()).digest()
    return np.random.default_rng(SEED + int.from_bytes(h[:6], "big"))


# --------------------------------------------------------------------------- outcome helpers
class Fwd:
    """Forward extremes per horizon (NaN where the horizon is not fully available)."""

    def __init__(self, f: PC.Feats, hs: tuple[int, ...]) -> None:
        self.f = f
        self.min = {H: PC.fwd_extreme(f.lo, H, "min") for H in hs}
        self.max = {H: PC.fwd_extreme(f.h, H, "max") for H in hs}
        self.ret20 = np.full(f.n, np.nan)
        if f.n > 20:
            self.ret20[:-20] = np.log(f.c[20:] / f.c[:-20])

    def revisit(self, t: np.ndarray, level: np.ndarray, d: np.ndarray, H: int,
                tol_atr: float) -> np.ndarray:
        """UP (d=+1): min low over (t,t+H] <= level + tol·ATR_t; DOWN: max high >= level − tol."""
        tol = tol_atr * self.f.atr[t]
        up = self.min[H][t] <= level + tol
        dn = self.max[H][t] >= level - tol
        out = np.where(d > 0, up, dn).astype(float)
        out[~np.isfinite(self.min[H][t])] = np.nan
        return out

    def touch(self, t: np.ndarray, level: np.ndarray, H: int) -> np.ndarray:
        """some bar in (t, t+H] has low <= level <= high (range-envelope reading)."""
        out = ((self.min[H][t] <= level) & (self.max[H][t] >= level)).astype(float)
        out[~np.isfinite(self.min[H][t])] = np.nan
        return out


def eligible(f: PC.Feats, period: str, H: int, state: int | None = None,
             move_dir: int | None = None) -> np.ndarray:
    """Bars a null draw may pick: warm, inside the period, full horizon available, and (N2) the
    given SMA200 state / (N-move) a close-to-close move >= 1 ATR in the given direction."""
    m = f.warm & C.period_mask(f.ts, period)
    m &= np.arange(f.n) + H < f.n
    if state is not None:
        m &= f.up if state == 1 else ~f.up
    if move_dir is not None:
        dc = np.concatenate([[np.nan], np.diff(f.c)]) * move_dir
        m &= dc >= 1.0 * f.atr
    return np.flatnonzero(m)


def period_of(ts: np.ndarray) -> np.ndarray:
    out = np.full(len(ts), "", dtype=object)
    out[C.period_mask(ts, "TRAIN")] = "TRAIN"
    out[C.period_mask(ts, "TEST")] = "TEST"
    return out


def draw_null(f: PC.Feats, fw: Fwd, t: np.ndarray, d: np.ndarray, d_atr: np.ndarray, H: int,
              kind: str, tol_atr: float, touch: bool, tag: str) -> np.ndarray:
    """Per event, N_NULL random bars with a pseudo-level at the same signed ATR distance; returns
    (n_events, N_NULL) float hits (NaN = no eligible bar). kind: N1 any · N2 same state ·
    NM same-direction big-move bar."""
    n = len(t)
    out = np.full((n, N_NULL), np.nan)
    if n == 0:
        return out
    per = period_of(f.ts[t])
    state = f.up[t].astype(int)
    for pd_ in ("TRAIN", "TEST"):
        for st in (0, 1):
            for dd in (UP, DOWN):
                sel = np.flatnonzero((per == pd_) & (state == st) & (d == dd))
                if not len(sel):
                    continue
                el = eligible(f, pd_, H, state=(st if kind == "N2" else None),
                              move_dir=(dd if kind == "NM" else None))
                if len(el) < 5:
                    continue
                rng = rng_for(tag, f.tf, kind, H, pd_, st, dd)
                picks = rng.choice(el, size=(len(sel), N_NULL), replace=True).ravel()
                dist = np.repeat(d_atr[sel], N_NULL)
                # level at the same signed distance: d_atr > 0 means the level is BEHIND the close
                # in the event direction (below for UP)
                lvl = f.c[picks] - dd * dist * f.atr[picks]
                if touch:
                    hit = fw.touch(picks, lvl, H)
                else:
                    hit = fw.revisit(picks, lvl, np.full(len(picks), dd), H, tol_atr)
                out[sel] = hit.reshape(len(sel), N_NULL)
    return out


# --------------------------------------------------------------------------- book engine
def run_book(f: PC.Feats, fcum: np.ndarray, sig_i: np.ndarray, side: np.ndarray,
             s_atr: np.ndarray, d_atr: np.ndarray, cap: int = CAP) -> dict:
    """Vectorised fade/continuation book: entry next open; stop = entry − side·s_atr·ATR_t,
    target = entry + side·d_atr·ATR_t; stop before target within a bar; gap fills at the open;
    time stop at the close of bar entry+cap. side +1 LONG / −1 SHORT. Returns per-trade arrays
    (NaN gross = not takeable)."""
    n = len(sig_i)
    out = {k: np.full(n, np.nan) for k in ("gross", "fund", "r_pct", "hold", "mfe_r")}
    out["reason"] = np.full(n, -1, dtype=np.int8)
    out["entry_ts"] = np.full(n, -1, dtype=np.int64)
    out["exit_ts"] = np.full(n, -1, dtype=np.int64)
    if n == 0:
        return out
    nb = f.n
    j_all = sig_i + 1
    ok = (j_all < nb - 1) & (s_atr > 0) & (d_atr > 0) & np.isfinite(f.atr[sig_i])
    sel = np.flatnonzero(ok)
    if not len(sel):
        return out
    j, sg = j_all[sel], side[sel].astype(float)
    a = f.atr[sig_i[sel]]
    o_p = sg * f.o[j]
    entry = o_p
    stop = entry - s_atr[sel] * a
    tgt = entry + d_atr[sel] * a
    rr = entry - stop
    hh = entry.copy()
    m = len(j)
    alive = np.ones(m, bool)
    exit_i = np.full(m, -1, dtype=int)
    exit_px = np.full(m, np.nan)
    reason = np.zeros(m, dtype=np.int8)
    for b in range(0, cap + 1):
        if not alive.any():
            break
        idx = j + b
        over = alive & (idx >= nb)
        if over.any():
            w = np.flatnonzero(over)
            exit_i[w], exit_px[w], reason[w] = nb - 1, sg[w] * f.c[nb - 1], 3
            alive &= ~over
        live = np.flatnonzero(alive)
        if not len(live):
            break
        li = idx[live]
        s_l = sg[live]
        op = s_l * f.o[li]
        hi = np.where(s_l > 0, f.h[li], -f.lo[li])
        lw = np.where(s_l > 0, f.lo[li], -f.h[li])
        cl = s_l * f.c[li]
        hh[live] = np.maximum(hh[live], hi)
        st, tp = stop[live], tgt[live]
        hit_sl = lw <= st
        if hit_sl.any():
            w = live[hit_sl]
            exit_i[w] = li[hit_sl]
            exit_px[w] = np.where(op[hit_sl] <= st[hit_sl], op[hit_sl], st[hit_sl])
            reason[w], alive[w] = 0, False
        hit_tp = (~hit_sl) & (hi >= tp)
        if hit_tp.any():
            w = live[hit_tp]
            exit_i[w] = li[hit_tp]
            exit_px[w] = np.where(op[hit_tp] >= tp[hit_tp], op[hit_tp], tp[hit_tp])
            reason[w], alive[w] = 1, False
        rem = live[~(hit_sl | hit_tp)]
        if b == cap and len(rem):
            exit_i[rem], exit_px[rem], reason[rem], alive[rem] = idx[rem], cl[~(hit_sl | hit_tp)], 2, False
    real_entry, real_exit = sg * entry, sg * exit_px
    out["gross"][sel] = sg * (real_exit / real_entry - 1.0)
    out["fund"][sel] = sg * (fcum[exit_i] - fcum[j])
    out["r_pct"][sel] = rr / np.abs(entry)
    out["hold"][sel] = (exit_i - j).astype(float)
    out["mfe_r"][sel] = (hh - entry) / rr
    out["reason"][sel] = reason
    out["entry_ts"][sel] = f.ts[j]
    out["exit_ts"][sel] = f.ts[exit_i]
    return out


def geometry(f: PC.Feats, sig: pd.DataFrame) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(s_atr, d_atr, side) of the fade relative to the NEXT OPEN: side = −dir."""
    t = sig["t"].to_numpy(int)
    d = sig["dir"].to_numpy(int)
    j = np.minimum(t + 1, f.n - 1)
    entry = f.o[j]
    a = f.atr[t]
    s_atr = (sig["stop"].to_numpy(float) - entry) * d / a
    d_atr = (entry - sig["target"].to_numpy(float)) * d / a
    return s_atr, d_atr, -d


def non_overlap(tr: pd.DataFrame) -> pd.DataFrame:
    keep, last = [], -1
    for i, (e, x) in enumerate(zip(tr["entry_ts"].to_numpy(), tr["exit_ts"].to_numpy())):
        if e <= last:
            continue
        keep.append(i)
        last = x
    return tr.iloc[keep].reset_index(drop=True)


# --------------------------------------------------------------------------- per-symbol job
def sym_job(args: tuple) -> dict:
    sym, tf, ptag = args
    t0 = time.time()
    f = C.feats(sym, tf, ptag)
    fcum = C.funding_cum(sym, tf)
    fw = Fwd(f, tuple(sorted(set(H_C1 + H_C3 + H_C4))))
    res: dict = {"sym": sym, "tf": tf, "ptag": ptag, "years": {}}
    for per in CORE + YEARS:
        res["years"][per] = float((f.warm & C.period_mask(f.ts, per)).sum()) / BARS_PER_YEAR[tf]
    g = PC.c2_flags(f)
    rec3 = {k: PC._recent(g[k], f.p.c2_bars) for k in ("c2a_up", "c2b_up", "c2a_dn", "c2b_dn")}

    # ---------------- C1 rate + book
    sig = PC.c1_signals(f)
    stairs = {th: C.staircase_signals(f, th) for th in C.STAIR_THETAS}
    frames = [sig] + [s.assign(variant=f"STAIR{th}") for th, s in stairs.items()]
    sig = pd.concat(frames, ignore_index=True)
    sig = sig[sig["t"] < f.n].reset_index(drop=True)
    if len(sig):
        t = sig["t"].to_numpy(int)
        d = sig["dir"].to_numpy(int)
        sig["ts"] = f.ts[t]
        sig["period"] = period_of(f.ts[t])
        sig["state"] = f.up[t].astype(int)
        sig["sym"] = sym
        sig["c2a"] = np.where(d == UP, rec3["c2a_up"][t], rec3["c2a_dn"][t]).astype(int)
        sig["c2b"] = np.where(d == UP, rec3["c2b_up"][t], rec3["c2b_dn"][t]).astype(int)
        # V1/V2 for lone balances carry dir; V0 always has dir != 0 (k>=2)
        tgt = sig["target"].to_numpy(float)
        dist = sig["d_atr"].to_numpy(float)
        for H in H_C1:
            sig[f"hit{H}"] = fw.revisit(t, tgt, d, H, 0.0)
            for kind in ("N1", "N2"):
                nm = draw_null(f, fw, t, d, dist, H, kind, 0.0, False, f"C1{ptag}")
                sig[f"{kind}_{H}"] = np.nanmean(nm, axis=1)
                res[f"c1null_{kind}_{H}"] = nm.astype(np.float32)
        # book: k>=3 (V0/V1/V2), STAIR controls, continuation
        s_atr, d_atr, side = geometry(f, sig)
        sig["s_atr"], sig["d_atr_e"], sig["side"] = s_atr, d_atr, side
        book_mask = ((sig["k"] >= 3) & sig["variant"].isin(BOOK_VARIANTS)) \
            | sig["variant"].str.startswith("STAIR")
        bi = np.flatnonzero(book_mask.to_numpy())
        if len(bi):
            tr = run_book(f, fcum, t[bi], side[bi], s_atr[bi], d_atr[bi])
            tb = sig.iloc[bi].reset_index(drop=True)
            for k, v in tr.items():
                tb[k] = v
            tb = tb[np.isfinite(tb["gross"])].reset_index(drop=True)
            # non-overlap per variant
            parts = []
            for var, grp in tb.groupby("variant", sort=False):
                parts.append(non_overlap(grp.sort_values("entry_ts").reset_index(drop=True)))
            tb = pd.concat(parts, ignore_index=True) if parts else tb
            # continuation comparator on the same entries (with-trend, mirrored geometry)
            tc = run_book(f, fcum, tb["t"].to_numpy(int), -tb["side"].to_numpy(int),
                          tb["d_atr_e"].to_numpy(float), tb["s_atr"].to_numpy(float))
            for k in ("gross", "fund", "r_pct", "hold", "reason"):
                tb[f"cont_{k}"] = tc[k]
            # geometry-matched same-state null (200 draws per trade)
            nt = len(tb)
            nullR = {fee: np.full((nt, N_NULL), np.nan) for fee in FEES}
            nullG = np.full((nt, N_NULL), np.nan)
            nullS = np.full((nt, N_NULL), np.nan)     # strip helper: gross-net R at FEE
            tt = tb["t"].to_numpy(int)
            per = tb["period"].to_numpy()
            st = tb["state"].to_numpy(int)
            for pd_ in ("TRAIN", "TEST"):
                for s_ in (0, 1):
                    sel = np.flatnonzero((per == pd_) & (st == s_))
                    if not len(sel):
                        continue
                    el = eligible(f, pd_, 1, state=s_)
                    if len(el) < 5:
                        continue
                    rng = rng_for("book", ptag, f.tf, pd_, s_)
                    picks = rng.choice(el, size=(len(sel), N_NULL), replace=True).ravel()
                    rep = lambda col: np.repeat(tb[col].to_numpy(float)[sel], N_NULL)  # noqa: E731
                    nr = run_book(f, fcum, picks, np.repeat(tb["side"].to_numpy(int)[sel], N_NULL),
                                  rep("s_atr"), rep("d_atr_e"))
                    for fee in FEES:
                        r = (nr["gross"] - 2 * fee * 1e-4 - nr["fund"]) / nr["r_pct"]
                        nullR[fee][sel] = r.reshape(len(sel), N_NULL)
                    nullG[sel] = (nr["gross"] / nr["r_pct"]).reshape(len(sel), N_NULL)
                    nullS[sel] = (nr["gross"] - 2 * FEE * 1e-4).reshape(len(sel), N_NULL)
            res["book"] = tb
            res["book_nullR"] = {fee: v.astype(np.float32) for fee, v in nullR.items()}
            res["book_nullG"] = nullG.astype(np.float32)
            res["book_null_bps"] = nullS.astype(np.float32)
            _ = tt
        res["c1"] = sig

    # ---------------- C2 unconditional
    if ptag == "base":
        ev = PC.c2_events(f)
        if len(ev):
            t = ev["t"].to_numpy(int)
            d = ev["dir"].to_numpy(int)
            ev["ts"], ev["period"], ev["sym"] = f.ts[t], period_of(f.ts[t]), sym
            lvl = f.c[t] - d * f.p.exh_atr * f.atr[t]
            ev["exh20"] = fw.revisit(t, lvl, d, 20, 0.0)
            ev["ret20"] = -d * fw.ret20[t]
            # local-high null: at-the-top bars WITHOUT the flag, same period/direction
            nm = np.full((len(t), N_NULL), np.nan)
            nr = np.full((len(t), N_NULL), np.nan)
            per = ev["period"].to_numpy()
            for reading in ("c2a", "c2b"):
                for pd_ in ("TRAIN", "TEST"):
                    for dd in (UP, DOWN):
                        sel = np.flatnonzero((per == pd_) & (d == dd)
                                             & (ev["reading"].to_numpy() == reading))
                        if not len(sel):
                            continue
                        at = g["at_top"] if dd == UP else g["at_bot"]
                        flag = g[f"{reading}_up"] if dd == UP else g[f"{reading}_dn"]
                        m = at & ~PC._recent(flag, f.p.c2_bars) & f.warm \
                            & C.period_mask(f.ts, pd_) & (np.arange(f.n) + 20 < f.n)
                        el = np.flatnonzero(m)
                        if len(el) < 5:
                            continue
                        rng = rng_for("c2", f.tf, reading, pd_, dd)
                        picks = rng.choice(el, size=(len(sel), N_NULL), replace=True).ravel()
                        lv = f.c[picks] - dd * f.p.exh_atr * f.atr[picks]
                        nm[sel] = fw.revisit(picks, lv, np.full(len(picks), dd), 20, 0.0) \
                            .reshape(len(sel), N_NULL)
                        nr[sel] = (-dd * fw.ret20[picks]).reshape(len(sel), N_NULL)
            ev["N_exh20"] = np.nanmean(nm, axis=1)
            ev["N_ret20"] = np.nanmean(nr, axis=1)
            res["c2"] = ev
            res["c2null"] = nm.astype(np.float32)

    # ---------------- C3
    if ptag in ("base", "brk1"):
        ev = PC.c3_events(f)
        if len(ev):
            t = ev["t"].to_numpy(int)
            d = ev["dir"].to_numpy(int)
            ev["ts"], ev["period"], ev["sym"] = f.ts[t], period_of(f.ts[t]), sym
            ev["state"] = f.up[t].astype(int)
            lvl = ev["level"].to_numpy(float)
            dist = ev["d_atr"].to_numpy(float)
            for H in H_C3:
                ev[f"hit{H}"] = fw.revisit(t, lvl, d, H, f.p.revisit_atr)
                for kind in ("N2", "NM", "N1"):
                    nm = draw_null(f, fw, t, d, dist, H, kind, f.p.revisit_atr, False,
                                   f"C3{ptag}")
                    ev[f"{kind}_{H}"] = np.nanmean(nm, axis=1)
                    if H == H_PRIMARY["C3"]:
                        res[f"c3null_{kind}"] = nm.astype(np.float32)
            res["c3"] = ev

    # ---------------- C4
    if ptag in ("base", "vol3"):
        ev = PC.c4_events(f)
        if len(ev):
            t = ev["t"].to_numpy(int)
            ev["ts"], ev["period"], ev["sym"] = f.ts[t], period_of(f.ts[t]), sym
            ev["state"] = f.up[t].astype(int)
            dist = ev["d_atr"].to_numpy(float)
            d = np.where(dist >= 0, UP, DOWN)
            ev["dir"] = d
            lvl = ev["level"].to_numpy(float)
            for H in H_C4:
                ev[f"hit{H}"] = fw.touch(t, lvl, H)
                for kind in ("N2", "NM", "N1"):
                    nm = draw_null(f, fw, t, d, np.abs(dist), H, kind, 0.0, True, f"C4{ptag}")
                    ev[f"{kind}_{H}"] = np.nanmean(nm, axis=1)
                    if H == H_PRIMARY["C4"]:
                        res[f"c4null_{kind}"] = nm.astype(np.float32)
            res["c4"] = ev
    res["secs"] = time.time() - t0
    return res


# --------------------------------------------------------------------------- aggregation
def boot_ci(hit: np.ndarray, nullm: np.ndarray, syms: np.ndarray, tag: str
            ) -> tuple[float, float, float, float]:
    """95% CI of mean(hit) − mean(nullm): event bootstrap and symbol-cluster bootstrap."""
    n = len(hit)
    if n < 2:
        return (np.nan,) * 4
    rng = rng_for("boot", tag)
    diff = hit - nullm
    bi = rng.integers(0, n, size=(N_BOOT, n))
    b = diff[bi].mean(axis=1)
    lo, hi = float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))
    us = np.unique(syms)
    if len(us) < 2:
        return lo, hi, np.nan, np.nan
    pos = {s: np.flatnonzero(syms == s) for s in us}
    cb = []
    for _ in range(N_CBOOT):
        pick = rng.choice(us, size=len(us), replace=True)
        cb.append(diff[np.concatenate([pos[q] for q in pick])].mean())
    return lo, hi, float(np.percentile(cb, 2.5)), float(np.percentile(cb, 97.5))


def rate_row(ev: pd.DataFrame, nullmat: dict[str, np.ndarray] | None, H: int, kinds: tuple,
             tag: str) -> dict:
    hit = ev[f"hit{H}"].to_numpy(float)
    ok = np.isfinite(hit)
    row = {"n": int(ok.sum()), "n_raw": int(len(ev)), "rate": float(np.nanmean(hit)) if ok.any()
           else np.nan, "d_atr_mean": float(ev["d_atr"].abs().mean()) if "d_atr" in ev else np.nan,
           "share_up": float((ev["dir"] == UP).mean()) if "dir" in ev else np.nan}
    for kind in kinds:
        nm = ev[f"{kind}_{H}"].to_numpy(float)
        ok2 = ok & np.isfinite(nm)
        if ok2.sum() < 2:
            continue
        row[f"{kind}_rate"] = float(nm[ok2].mean())
        row[f"{kind}_lift"] = float(hit[ok2].mean() - nm[ok2].mean())
        lo, hi, clo, chi = boot_ci(hit[ok2], nm[ok2], ev["sym"].to_numpy()[ok2],
                                   f"{tag}{kind}{H}")
        row[f"{kind}_lift_lo"], row[f"{kind}_lift_hi"] = lo, hi
        row[f"{kind}_clift_lo"], row[f"{kind}_clift_hi"] = clo, chi
        if nullmat is not None and kind in nullmat:
            draws = np.nanmean(nullmat[kind][ok2], axis=0)      # per-draw pooled rate
            row[f"{kind}_p95"] = float(np.nanpercentile(draws, 95))
            row[f"{kind}_pct"] = float(np.nanmean(draws <= hit[ok2].mean()))
    return row


def payoff_of(rs: np.ndarray) -> float:
    pos, neg = rs[rs > 0], rs[rs <= 0]
    if not len(pos) or not len(neg) or neg.mean() == 0:
        return float("nan")
    return float(pos.mean() / abs(neg.mean()))


def strip_top(rs: np.ndarray, k: int = 20) -> np.ndarray:
    return rs[:0] if len(rs) <= k else np.sort(rs)[:-k]


def book_row(tb: pd.DataFrame, nullR: dict[float, np.ndarray], nullG: np.ndarray,
             null_bps: np.ndarray, fee: float, tag: str) -> dict:
    rs = ((tb["gross"] - 2 * fee * 1e-4 - tb["fund"]) / tb["r_pct"]).to_numpy(float)
    n = len(rs)
    row = {"n": n, "expR": float(rs.mean()), "hit": float((rs > 0).mean()), "payoff": payoff_of(rs),
           "sumR": float(rs.sum()), "sr_trade": float(rs.mean() / rs.std(ddof=1)) if n > 1 and
           rs.std(ddof=1) > 0 else np.nan, "mean_bps": float((tb["gross"] - 2 * fee * 1e-4
                                                              - tb["fund"]).mean() * 1e4),
           "fund_bps": float(tb["fund"].mean() * 1e4), "hold_bars": float(tb["hold"].mean()),
           "mfe_r": float(tb["mfe_r"].mean()), "book_rpct": float(tb["r_pct"].mean()),
           "d_atr_mean": float(tb["d_atr_e"].mean()), "s_atr_mean": float(tb["s_atr"].mean()),
           "expR_gross": float((tb["gross"] / tb["r_pct"]).mean()),
           "share_in_sma_state": float(tb["state"].mean()),
           "c2a_share": float(tb["c2a"].mean()), "c2b_share": float(tb["c2b"].mean())}
    for code, name in REASONS.items():
        row[f"exit_{name}"] = float((tb["reason"] == code).mean())
    row["strip_expR"] = float(strip_top(rs).mean()) if n > 20 else np.nan
    nr = nullR[fee]
    ok = np.isfinite(nr).all(axis=1)
    if ok.sum() >= 2:
        exps = np.nanmean(nr[ok], axis=0)
        mu = float(exps.mean())
        row["N2_expR"], row["N2_p95"] = mu, float(np.percentile(exps, 95))
        row["N2_lift"] = row["expR"] - mu
        row["N2_pct"] = float(np.mean(exps <= row["expR"]))
        row["N2_hit"] = float(np.nanmean(nr[ok] > 0))
        row["N2_payoff"] = float(np.nanmean([payoff_of(col[np.isfinite(col)]) for col in nr[ok].T]))
        row["N2_bps"] = float(np.nanmean(null_bps[ok]) * 1e4)
        row["N2_strip_expR"] = float(np.nanmean([strip_top(col).mean() for col in nr[ok].T])) \
            if ok.sum() > 21 else np.nan
        row["strip_lift"] = row["strip_expR"] - row["N2_strip_expR"] if n > 20 and ok.sum() > 21 \
            else np.nan
        per_trade_null = np.nanmean(nr, axis=1)
        lo, hi, clo, chi = boot_ci(rs[ok], per_trade_null[ok], tb["sym"].to_numpy()[ok], tag)
        row["N2_lift_lo"], row["N2_lift_hi"], row["N2_clift_lo"], row["N2_clift_hi"] = lo, hi, clo, chi
        gk = np.isfinite(nullG).all(axis=1)
        row["N2_lift_gross"] = row["expR_gross"] - float(np.nanmean(nullG[gk])) if gk.any() \
            else np.nan
    # continuation comparator on the same entries (net)
    if "cont_gross" in tb:
        cr = ((tb["cont_gross"] - 2 * fee * 1e-4 - tb["cont_fund"]) / tb["cont_r_pct"]).to_numpy(float)
        okc = np.isfinite(cr)
        row["cont_expR"] = float(cr[okc].mean()) if okc.any() else np.nan
        row["cont_n"] = int(okc.sum())
    return row


def aggregate(results: list[dict]) -> tuple[pd.DataFrame, dict]:
    rows: list[dict] = []
    store: dict = {}
    for tf in C.TFS:
        for ptag in PTAGS:
            rr = [r for r in results if r["tf"] == tf and r["ptag"] == ptag]
            if not rr:
                continue
            years = {per: sum(r["years"][per] for r in rr) for per in CORE + YEARS}
            # ------------- C1 rates
            c1 = pd.concat([r["c1"] for r in rr if "c1" in r], ignore_index=True) \
                if any("c1" in r for r in rr) else pd.DataFrame()
            nulls = {}
            for kind in ("N1", "N2"):
                for H in H_C1:
                    mats = [r[f"c1null_{kind}_{H}"] for r in rr if f"c1null_{kind}_{H}" in r]
                    if mats:
                        nulls[(kind, H)] = np.concatenate(mats, axis=0)
            if len(c1):
                for var in PC.VARIANTS:
                    for k in (1, 2, 3):
                        for per in CORE + (YEARS if ptag == "base" and tf == "1d" else ()):
                            m = (c1["variant"] == var) & (c1["k"] == k) & C.period_mask(
                                c1["ts"].to_numpy(np.int64), per)
                            if m.sum() < 2:
                                continue
                            for H in H_C1:
                                nm = {kind: nulls[(kind, H)][m.to_numpy()] for kind in ("N1", "N2")
                                      if (kind, H) in nulls}
                                row = rate_row(c1[m], nm, H, ("N1", "N2"),
                                               f"c1{tf}{ptag}{var}{k}{per}")
                                rows.append({"claim": "C1", "cell": f"{var}_k{k}", "tf": tf,
                                             "ptag": ptag, "period": per, "H": H, "pool": "ALL",
                                             "events_yr_per_sym": row["n_raw"] / max(years[per],
                                                                                   1e-9), **row})
                        if k == 3 and ptag == "base":
                            for pool_name, pool in (("MAJORS", MAJORS),) + tuple(
                                    (f"SYM_{s}", (s,)) for s in MAJORS):
                                for per in CORE:
                                    m = (c1["variant"] == var) & (c1["k"] == k) & c1["sym"].isin(
                                        pool) & C.period_mask(c1["ts"].to_numpy(np.int64), per)
                                    if m.sum() < 2:
                                        continue
                                    H = H_PRIMARY["C1"]
                                    row = rate_row(c1[m], None, H, ("N1", "N2"),
                                                   f"c1{tf}{var}{k}{per}{pool_name}")
                                    rows.append({"claim": "C1", "cell": f"{var}_k{k}", "tf": tf,
                                                 "ptag": ptag, "period": per, "H": H,
                                                 "pool": pool_name, **row})
            # ------------- C1 book
            books = [r["book"] for r in rr if "book" in r]
            if books:
                tb_all = pd.concat(books, ignore_index=True)
                nR = {fee: np.concatenate([r["book_nullR"][fee] for r in rr if "book" in r], axis=0)
                      for fee in FEES}
                nG = np.concatenate([r["book_nullG"] for r in rr if "book" in r], axis=0)
                nB = np.concatenate([r["book_null_bps"] for r in rr if "book" in r], axis=0)
                # STAIR: choose theta by FULL count match to V0 (k>=3)
                n_v0 = int(((tb_all["variant"] == "V0")).sum())
                cnts = {th: int((tb_all["variant"] == f"STAIR{th}").sum()) for th in C.STAIR_THETAS}
                theta = min(C.STAIR_THETAS, key=lambda th: abs(cnts[th] - n_v0))
                store[f"stair_{tf}_{ptag}"] = {"theta": theta, "counts": cnts, "n_v0": n_v0}
                variants = list(BOOK_VARIANTS) + [f"STAIR{theta}"]
                for var in variants:
                    for side_name, side_sel in (("BOTH", None), ("SHORT", -1), ("LONG", 1)):
                        for per in CORE + YEARS:
                            m = (tb_all["variant"] == var) & C.period_mask(
                                tb_all["entry_ts"].to_numpy(np.int64), per)
                            if side_sel is not None:
                                m &= tb_all["side"] == side_sel
                            if per in YEARS and side_name != "BOTH":
                                continue
                            pools = (("ALL", None),) + ((("MAJORS", MAJORS),) + tuple(
                                (f"SYM_{s}", (s,)) for s in MAJORS) if per in CORE
                                and side_name == "BOTH" and ptag == "base" else ())
                            for pool_name, pool in pools:
                                mm = m if pool is None else (m & tb_all["sym"].isin(pool))
                                idx = np.flatnonzero(mm.to_numpy())
                                if len(idx) < 2:
                                    continue
                                tb = tb_all.iloc[idx].reset_index(drop=True)
                                fee_list = FEES if (per in CORE and pool_name == "ALL"
                                                    and side_name == "BOTH") else (FEE,)
                                for fee in fee_list:
                                    row = book_row(tb, {fee: nR[fee][idx]}, nG[idx], nB[idx], fee,
                                                   f"bk{tf}{ptag}{var}{side_name}{per}{pool_name}{fee}")
                                    rows.append({"claim": "C1book", "cell": var, "tf": tf,
                                                 "ptag": ptag, "period": per, "side": side_name,
                                                 "pool": pool_name, "fee_bps": fee,
                                                 "trades_yr_per_sym": len(tb) / max(years[per], 1e-9),
                                                 **row})
                        # C2 split (V0..V2, BOTH sides, CORE, fee FEE)
                        if side_name == "BOTH" and ptag == "base":
                            for flag in ("c2a", "c2b"):
                                for per in CORE:
                                    m = (tb_all["variant"] == var) & C.period_mask(
                                        tb_all["entry_ts"].to_numpy(np.int64), per)
                                    for val in (1, 0):
                                        idx = np.flatnonzero((m & (tb_all[flag] == val)).to_numpy())
                                        if len(idx) < 2:
                                            continue
                                        tb = tb_all.iloc[idx].reset_index(drop=True)
                                        row = book_row(tb, {FEE: nR[FEE][idx]}, nG[idx], nB[idx],
                                                       FEE, f"c2split{tf}{var}{flag}{val}{per}")
                                        rows.append({"claim": "C2cond", "cell": f"{var}_{flag}={val}",
                                                     "tf": tf, "ptag": ptag, "period": per,
                                                     "side": "BOTH", "pool": "ALL", "fee_bps": FEE,
                                                     **row})
                store[f"book_{tf}_{ptag}"] = tb_all
            # ------------- C2 unconditional
            if ptag == "base" and any("c2" in r for r in rr):
                ev = pd.concat([r["c2"] for r in rr if "c2" in r], ignore_index=True)
                nm_all = np.concatenate([r["c2null"] for r in rr if "c2" in r], axis=0)
                for reading in ("c2a", "c2b"):
                    for per in CORE:
                        m = (ev["reading"] == reading) & C.period_mask(ev["ts"].to_numpy(np.int64),
                                                                       per)
                        if m.sum() < 2:
                            continue
                        e = ev[m].rename(columns={"exh20": "hit20", "N_exh20": "N2_20"})
                        row = rate_row(e, {"N2": nm_all[m.to_numpy()]}, 20, ("N2",),
                                       f"c2{tf}{reading}{per}")
                        okr = np.isfinite(e["ret20"]) & np.isfinite(e["N_ret20"])
                        row["ret20"] = float(e["ret20"][okr].mean())
                        row["N2_ret20"] = float(e["N_ret20"][okr].mean())
                        row["ret20_lift"] = row["ret20"] - row["N2_ret20"]
                        rows.append({"claim": "C2", "cell": reading, "tf": tf, "ptag": ptag,
                                     "period": per, "H": 20, "pool": "ALL",
                                     "events_yr_per_sym": row["n_raw"] / max(years[per], 1e-9),
                                     **row})
            # ------------- C3 / C4
            for claim, hs, kinds in (("C3", H_C3, ("N2", "NM", "N1")), ("C4", H_C4, ("N2", "NM", "N1"))):
                key = claim.lower()
                if not any(key in r for r in rr):
                    continue
                ev = pd.concat([r[key] for r in rr if key in r], ignore_index=True)
                nm_all = {kind: np.concatenate([r[f"{key}null_{kind}"] for r in rr if key in r],
                                               axis=0) for kind in kinds}
                cells = ((("keep", ev["keep"] == 1), ("all", ev["keep"] >= 0),
                          ("keep_UP", (ev["keep"] == 1) & (ev["dir"] == UP)),
                          ("keep_DOWN", (ev["keep"] == 1) & (ev["dir"] == DOWN)))
                         if claim == "C3" else tuple((k, ev["kind"] == k)
                                                     for k in ("UNACC", "SPGAP", "SPFAST")))
                for cell, cm in cells:
                    for per in CORE + (YEARS if ptag == "base" and tf == "1d"
                                       and cell in ("keep", "UNACC", "SPFAST") else ()):
                        m = cm & C.period_mask(ev["ts"].to_numpy(np.int64), per)
                        if m.sum() < 2:
                            continue
                        for H in hs:
                            nm = {k: v[m.to_numpy()] for k, v in nm_all.items()} \
                                if H == H_PRIMARY[claim] else None
                            row = rate_row(ev[m], nm, H, kinds, f"{claim}{tf}{ptag}{cell}{per}")
                            rows.append({"claim": claim, "cell": cell, "tf": tf, "ptag": ptag,
                                         "period": per, "H": H, "pool": "ALL",
                                         "events_yr_per_sym": row["n_raw"] / max(years[per], 1e-9),
                                         **row})
                        if ptag == "base" and per in CORE and cell in ("keep", "UNACC", "SPFAST"):
                            for pool_name, pool in (("MAJORS", MAJORS),) + tuple(
                                    (f"SYM_{s}", (s,)) for s in MAJORS):
                                mp = m & ev["sym"].isin(pool)
                                if mp.sum() < 2:
                                    continue
                                H = H_PRIMARY[claim]
                                row = rate_row(ev[mp], None, H, kinds,
                                               f"{claim}{tf}{cell}{per}{pool_name}")
                                rows.append({"claim": claim, "cell": cell, "tf": tf, "ptag": ptag,
                                             "period": per, "H": H, "pool": pool_name, **row})
                store[f"{key}_{tf}_{ptag}"] = ev
    return pd.DataFrame(rows), store


# --------------------------------------------------------------------------- verdicts
def lift_ok(r: dict | None, kind: str, thr: float) -> bool:
    return (r is not None and np.isfinite(r.get(f"{kind}_lift", np.nan))
            and r[f"{kind}_lift"] >= thr and r.get(f"{kind}_lift_lo", np.nan) > 0)


def verdict(df: pd.DataFrame, store: dict) -> dict:
    out = {"prereg_sha256": (HERE / "PREREG.sha256").read_text().split()[0], "claims": {}}

    def q(**kw):
        m = np.ones(len(df), bool)
        for k, v in kw.items():
            m &= (df[k] == v).to_numpy() if k in df else False
        return df[m]

    def one(**kw):
        r = q(**kw)
        return r.iloc[0].to_dict() if len(r) else None

    # ---- C1 book cells
    for tf in C.TFS:
        for var in BOOK_VARIANTS:
            key = f"C1book_{tf}_{var}"
            tr, te, full = (one(claim="C1book", tf=tf, cell=var, period=p, side="BOTH", pool="ALL",
                                fee_bps=FEE, ptag="base") for p in CORE)
            if full is None:
                out["claims"][key] = {"verdict": "PARKED (no trades)"}
                continue
            rec = {"n_full": int(full["n"]), "n_train": int(tr["n"]) if tr else 0,
                   "n_test": int(te["n"]) if te else 0, "expR": full["expR"],
                   "mean_bps": full.get("mean_bps"), "N2_expR": full.get("N2_expR"),
                   "N2_lift": full.get("N2_lift"),
                   "N2_lift_train": tr.get("N2_lift") if tr else None,
                   "N2_lift_test": te.get("N2_lift") if te else None,
                   "N2_lift_ci_train": [tr.get("N2_lift_lo"), tr.get("N2_lift_hi")] if tr else None,
                   "N2_lift_ci_test": [te.get("N2_lift_lo"), te.get("N2_lift_hi")] if te else None,
                   "N2_lift_gross": full.get("N2_lift_gross"), "strip_lift": full.get("strip_lift"),
                   "N2_clift": [full.get("N2_clift_lo"), full.get("N2_clift_hi")],
                   "cont_expR": full.get("cont_expR"), "payoff": full.get("payoff"),
                   "N2_payoff": full.get("N2_payoff"), "hold": full.get("hold_bars"),
                   "N2_hit": full.get("N2_hit"), "hit": full.get("hit"),
                   "exit_mix": {k: full.get(f"exit_{k}") for k in REASONS.values()},
                   "trades_yr_per_sym": full.get("trades_yr_per_sym")}
            st = store.get(f"stair_{tf}_base", {})
            ctrl = one(claim="C1book", tf=tf, cell=f"STAIR{st.get('theta')}", period="FULL",
                       side="BOTH", pool="ALL", fee_bps=FEE, ptag="base") if st else None
            rec["stair"] = {"theta": st.get("theta"), "n": int(ctrl["n"]) if ctrl else None,
                            "N2_lift": ctrl.get("N2_lift") if ctrl else None}
            if ctrl is not None and (full.get("N2_lift") or 0) > 0 and np.isfinite(ctrl.get("N2_lift", np.nan)):
                rec["G2g_ratio"] = float(ctrl["N2_lift"] / full["N2_lift"])
            else:
                rec["G2g_ratio"] = None
            maj = [one(claim="C1book", tf=tf, cell=var, period="FULL", side="BOTH", pool=f"SYM_{s}",
                       fee_bps=FEE, ptag="base") for s in MAJORS]
            rec["majors"] = {s: ({"n": int(m["n"]), "N2_lift": m.get("N2_lift")} if m else None)
                             for s, m in zip(MAJORS, maj)}
            scorable = [m for m in maj if m is not None and m["n"] >= 15]
            rec["B2"] = (sum((m.get("N2_lift") or 0) > 0 for m in scorable) >= 3
                         if len(scorable) >= 3 else (full.get("N2_clift_lo") or -1) > 0)
            b1 = all(lift_ok(r, "N2", 0.25) for r in (tr, te))
            b5 = (full.get("N2_lift_gross") or 0) > 0
            b3 = rec["G2g_ratio"] is None or rec["G2g_ratio"] < 0.70
            b7 = (full.get("strip_lift") or 0) > 0 if np.isfinite(full.get("strip_lift", np.nan)) else True
            rec.update({"B1": b1, "B3": b3, "B5": b5, "B7": b7, "DSR_12": None, "DSR_nested": None})
            # DSR on the TEST per-trade R series
            tb = store.get(f"book_{tf}_base")
            trial_sr = [float(x) for x in df[(df.claim == "C1book") & (df.period == "TEST")
                                             & (df.pool == "ALL") & (df.side == "BOTH")
                                             & (df.fee_bps == FEE) & (df.ptag == "base")
                                             & (df.n >= 15)]["sr_trade"].dropna()]
            if tb is not None and te and te["n"] >= 15 and len(trial_sr) > 1:
                m = (tb["variant"] == var) & C.period_mask(tb["entry_ts"].to_numpy(np.int64), "TEST")
                rs = ((tb["gross"] - 2 * FEE * 1e-4 - tb["fund"]) / tb["r_pct"])[m].tolist()
                if len(rs) >= 15:
                    rec["DSR_12"] = deflated_sharpe_ratio(rs, trial_sr, n_trials=12).dsr
                    rec["DSR_nested"] = deflated_sharpe_ratio(rs, trial_sr, n_trials=97).dsr
            n2f = full.get("N2_lift", np.nan)
            ltr = tr.get("N2_lift", np.nan) if tr else np.nan
            lte = te.get("N2_lift", np.nan) if te else np.nan
            if rec["n_test"] < 15:
                v = "PARKED (n-blocked)"
            elif not b5:
                v = "KILL 1 (zero-info gross)"
            elif b1 and rec["B2"] and b3 and b7 and (rec["DSR_12"] or 0) > 0.95:
                v = "PROMISING"
            elif n2f <= 0 and (rec["cont_expR"] or 0) > 0:
                v = "KILL 1 (extremes continue: the fade loses, the continuation book is the positive one)"
            elif not b7:
                v = "KILL 3 (tail: lift dies on crash-strip)"
            elif not b3:
                v = "KILL 4 (price-only staircase reproduces >= 70%)"
            elif np.isfinite(ltr) and np.isfinite(lte) and ltr * lte < 0 and min(abs(ltr), abs(lte)) > 0.3:
                v = "KILL 1 (sign flip between halves)"
            elif n2f <= 0:
                v = "KILL 1 (no lift vs the same-state geometry-matched null)"
            elif ltr > 0.1 and lte > 0.1:
                v = "PARKED (positive both halves, bar not met)"
            elif abs(n2f) < 0.1:
                v = "KILL 1 (zero-info: inside the 0.1R dead band, CI covers 0)"
            else:
                v = "KILL 1 (lift not reproduced in both halves)"
            rec["verdict"] = v
            out["claims"][key] = rec
    # ---- C1 rate
    for tf in C.TFS:
        for var in PC.VARIANTS:
            key = f"C1rate_{tf}_{var}"
            H = H_PRIMARY["C1"]
            rec = {}
            for k in (1, 2, 3):
                cells = {p: one(claim="C1", tf=tf, cell=f"{var}_k{k}", period=p, H=H, pool="ALL",
                                ptag="base") for p in CORE}
                rec[f"k{k}"] = {p: ({"n": int(c["n"]), "rate": c["rate"], "N2_rate": c.get("N2_rate"),
                                    "N2_lift": c.get("N2_lift"),
                                    "ci": [c.get("N2_lift_lo"), c.get("N2_lift_hi")]} if c else None)
                                for p, c in cells.items()}
            tr, te = (one(claim="C1", tf=tf, cell=f"{var}_k3", period=p, H=H, pool="ALL",
                          ptag="base") for p in ("TRAIN", "TEST"))
            if tr is None or te is None or min(tr["n"], te["n"]) < 30:
                rec["verdict"] = "PARKED (n-blocked)"
            elif all(lift_ok(r, "N2", 0.10) for r in (tr, te)):
                rec["verdict"] = "HOLDS AS MEASURED (revisit lift >= +10pp vs same-state distance-matched null, both halves)"
            else:
                rec["verdict"] = "DOES NOT HOLD (revisit rate ≈ distance-matched null)"
            out["claims"][key] = rec
    # ---- C2
    for tf in C.TFS:
        for reading in ("c2a", "c2b"):
            key = f"C2_{tf}_{reading}"
            tr, te, full = (one(claim="C2", tf=tf, cell=reading, period=p, ptag="base") for p in CORE)
            rec = {"unconditional": {p: ({"n": int(c["n"]), "exh20": c["rate"], "N2": c.get("N2_rate"),
                                          "lift": c.get("N2_lift"), "ci": [c.get("N2_lift_lo"),
                                                                            c.get("N2_lift_hi")],
                                          "ret20": c.get("ret20"), "N2_ret20": c.get("N2_ret20")}
                                         if c else None) for p, c in zip(CORE, (tr, te, full))}}
            cond = {}
            for var in BOOK_VARIANTS:
                a1 = one(claim="C2cond", tf=tf, cell=f"{var}_{reading}=1", period="FULL", ptag="base")
                a0 = one(claim="C2cond", tf=tf, cell=f"{var}_{reading}=0", period="FULL", ptag="base")
                cond[var] = {"n_flag": int(a1["n"]) if a1 else 0, "expR_flag": a1["expR"] if a1 else None,
                             "n_noflag": int(a0["n"]) if a0 else 0, "expR_noflag": a0["expR"] if a0 else None}
            rec["conditional"] = cond
            unc_ok = (tr is not None and te is not None and min(tr["n"], te["n"]) >= 30)
            if not unc_ok:
                rec["verdict"] = "PARKED (n-blocked)"
            elif all(lift_ok(r, "N2", 0.10) for r in (tr, te)):
                rec["verdict"] = "TRANSFERS-AS-SIGNAL"
            else:
                rec["verdict"] = "KILL 1 (exhaustion rate ≈ local-high null)"
            out["claims"][key] = rec
    # ---- C3 / C4
    for claim, cells in (("C3", ("keep", "keep_UP", "keep_DOWN")), ("C4", ("UNACC", "SPGAP", "SPFAST"))):
        for tf in C.TFS:
            for cell in cells:
                key = f"{claim}_{tf}_{cell}"
                H = H_PRIMARY[claim]
                tr, te, full = (one(claim=claim, tf=tf, cell=cell, period=p, H=H, pool="ALL",
                                    ptag="base") for p in CORE)
                rec = {p: ({"n": int(c["n"]), "rate": c["rate"], "d_atr": c.get("d_atr_mean"),
                            **{f"{k}_{s}": c.get(f"{k}_{s}") for k in ("N2", "NM", "N1")
                               for s in ("rate", "lift", "lift_lo", "lift_hi")}} if c else None)
                       for p, c in zip(CORE, (tr, te, full))}
                rec["other_H"] = {hh: (lambda c: {"rate": c["rate"], "N2_lift": c.get("N2_lift"),
                                                  "NM_lift": c.get("NM_lift")} if c else None)(
                    one(claim=claim, tf=tf, cell=cell, period="FULL", H=hh, pool="ALL", ptag="base"))
                    for hh in (H_C3 if claim == "C3" else H_C4) if hh != H}
                if tr is None or te is None or min(tr["n"], te["n"]) < 30:
                    v = "PARKED (n-blocked)"
                elif all(lift_ok(r, "N2", 0.10) for r in (tr, te)):
                    if all((r.get("NM_lift") or 0) > 0 for r in (tr, te)):
                        v = "TRANSFERS-AS-EXIT-RULE"
                    else:
                        v = "KILL 4 (beats the distance null but not the big-move null: magnet = mean reversion of any excursion)"
                else:
                    v = "KILL 1 (revisit rate ≈ distance-matched null)"
                rec["verdict"] = v
                out["claims"][key] = rec
    return out


# --------------------------------------------------------------------------- faithfulness
def faithfulness() -> dict:
    """ZEC 1d/4h through 2026-09-22: episodes since 2026-07-01, stack recognition, signals, C2
    flags on the last bars, C3 events and C4 bars in 2026-09. Discovery observation only."""
    out: dict = {"author": {"symbol": "ZECUSDT.P 1d", "posted": "2026-09-23",
                            "run": "450 → 1,680 in 6 weeks", "prior_balance_poc_claim": 1000,
                            "claim": "3 stacked 2-sided areas → revert to the most recent lower balance"}}
    for ptag in ("base", "fast"):
        for tf in ("1d", "4h"):
            f = PC.features(C.load("ZEC", tf, ext=True), C.load("ZEC", "1d", ext=True), tf,
                            C.params(ptag))
            dates = pd.to_datetime(f.ts, unit="ms", utc=True)
            since = np.searchsorted(f.ts, C.ms("2026-07-01"))
            eps = [e for e in PC.episodes(f) if e.end >= since]
            rec: dict = {"episodes": [{"start": dates[e.start].strftime("%Y-%m-%d %H:%M"),
                                       "end": dates[e.end].strftime("%Y-%m-%d %H:%M"),
                                       "bars": e.end - e.start + 1, "val": round(e.val, 1),
                                       "vah": round(e.vah, 1), "poc": round(e.poc, 1),
                                       "hi": e.hi, "lo": e.lo} for e in eps]}
            sig = PC.c1_signals(f)
            sig = sig[sig["t"] >= since]
            rec["signals"] = [{"bar": dates[int(r.t)].strftime("%Y-%m-%d %H:%M"), "variant": r.variant,
                               "dir": int(r.dir), "k": int(r.k), "target_POC_prev": round(r.target, 1),
                               "stop": round(r.stop, 1), "d_atr": round(r.d_atr, 2),
                               "close": float(f.c[int(r.t)]), "poc3": round(r.poc3, 1),
                               "poc2": round(r.poc2, 1) if np.isfinite(r.poc2) else None,
                               "poc1": round(r.poc1, 1) if np.isfinite(r.poc1) else None}
                              for r in sig.itertuples()]
            g = PC.c2_flags(f)
            last = range(max(0, f.n - (5 if tf == "1d" else 12)), f.n)
            rec["c2_last_bars"] = [{"bar": dates[t].strftime("%Y-%m-%d %H:%M"), "close": float(f.c[t]),
                                    "delta5": float(g["delta"][t]), "top_delta": bool(g["top_delta"][t]),
                                    "dead": bool(f.dead[t]), "harmony": bool(f.harmony[t]),
                                    "vz": round(float(f.vz[t]), 2), "sz": round(float(f.sz[t]), 2),
                                    "at_top": bool(g["at_top"][t]), "c2a": bool(g["c2a_up"][t]),
                                    "c2b": bool(g["c2b_up"][t])} for t in last]
            if ptag == "base":
                c3 = PC.c3_events(f)
                c3 = c3[c3["t"] >= np.searchsorted(f.ts, C.ms("2026-08-15"))]
                rec["c3_events"] = [{"bar": dates[int(r.t)].strftime("%Y-%m-%d %H:%M"), "dir": int(r.dir),
                                     "node": round(r.level, 1), "d_atr": round(r.d_atr, 2),
                                     "keep": int(r.keep), "close": float(f.c[int(r.t)])}
                                    for r in c3.itertuples()]
                c4 = PC.c4_events(f)
                c4 = c4[c4["t"] >= np.searchsorted(f.ts, C.ms("2026-08-15"))]
                rec["c4_events"] = [{"bar": dates[int(r.t)].strftime("%Y-%m-%d %H:%M"), "kind": r.kind,
                                     "mid": round(r.level, 1), "d_atr": round(r.d_atr, 2)}
                                    for r in c4.itertuples()]
                m = dates >= pd.Timestamp("2026-08-01", tz="UTC")
                if tf == "1d":
                    rec["table"] = pd.DataFrame({
                        "date": dates[m].strftime("%m-%d"), "close": f.c[m].round(0),
                        "atr": f.atr[m].round(0), "val": np.round(f.val[m], 0),
                        "vah": np.round(f.vah[m], 0), "poc": np.round(f.poc[m], 0),
                        "bal": f.balance[m].astype(int), "dead": f.dead[m].astype(int),
                        "harm": f.harmony[m].astype(int),
                        "topdelta": g["top_delta"][m].astype(int)}).to_dict(orient="records")
            out[f"{ptag}_{tf}"] = rec
    return out


def main() -> None:
    t0 = time.time()
    syms = [s for s in C.universe() if (C.CACHE / f"{s}_4h.parquet").exists()]
    jobs = [(s, tf, pt) for pt in PTAGS for tf in C.TFS for s in syms]
    print(f"universe {len(syms)} symbols; {len(jobs)} symbol jobs; PREREG sha "
          f"{(HERE / 'PREREG.sha256').read_text().split()[0]}", flush=True)
    results: list[dict] = []
    with ProcessPoolExecutor(max_workers=11) as ex:
        for i, r in enumerate(ex.map(sym_job, jobs, chunksize=2)):
            results.append(r)
            if i % 20 == 0:
                print(f"[{i + 1}/{len(jobs)}] {r['sym']} {r['tf']} {r['ptag']} {r['secs']:.1f}s "
                      f"c1={len(r.get('c1', []))} book={len(r.get('book', []))} "
                      f"c3={len(r.get('c3', []))} c4={len(r.get('c4', []))}", flush=True)
    print(f"workers done in {time.time() - t0:.0f}s; aggregating", flush=True)
    df, store = aggregate(results)
    df.to_csv(HERE / "results.csv", index=False)
    EVDIR.mkdir(parents=True, exist_ok=True)
    for k, v in store.items():
        if isinstance(v, pd.DataFrame):
            v.to_parquet(EVDIR / f"{k}.parquet", index=False)
    print(f"wrote results.csv rows={len(df)} in {time.time() - t0:.0f}s", flush=True)
    v = verdict(df, store)
    v["stair"] = {k: s for k, s in store.items() if k.startswith("stair_")}
    v["faithfulness"] = faithfulness()
    (HERE / "verdict.json").write_text(json.dumps(v, indent=1, default=str))
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 40)
    print("\n=== C1 BOOK (BOTH sides, ALL, fee 5, base) ===")
    cols = ["tf", "cell", "period", "n", "expR", "mean_bps", "hit", "payoff", "N2_expR", "N2_hit",
            "N2_payoff", "N2_lift", "N2_lift_lo", "N2_lift_hi", "N2_lift_gross", "strip_lift",
            "cont_expR", "hold_bars", "exit_stop", "exit_target", "exit_time"]
    q = df[(df.claim == "C1book") & (df.side == "BOTH") & (df.pool == "ALL") & (df.fee_bps == FEE)
           & (df.ptag == "base") & df.period.isin(CORE)]
    print(q[cols].round(3).to_string(index=False))
    print("\n=== C1 BOOK by side / by year (1d V0) ===")
    q = df[(df.claim == "C1book") & (df.pool == "ALL") & (df.fee_bps == FEE) & (df.ptag == "base")
           & (df.cell == "V0") & ((df.side != "BOTH") | df.period.isin(YEARS))]
    print(q[["tf", "cell", "side", "period", "n", "expR", "N2_lift", "N2_lift_lo", "N2_lift_hi",
             "cont_expR"]].round(3).to_string(index=False))
    print("\n=== C1 BOOK parameter alternatives / majors ===")
    q = df[(df.claim == "C1book") & (df.side == "BOTH") & (df.fee_bps == FEE) & (df.period == "FULL")
           & (df.cell == "V0") & ((df.ptag != "base") | (df.pool != "ALL"))]
    print(q[["tf", "ptag", "pool", "n", "expR", "N2_lift", "N2_lift_lo", "N2_lift_hi", "cont_expR"]]
          .round(3).to_string(index=False))
    print("\n=== C1 RATE (revisit of the previous POC), base ===")
    q = df[(df.claim == "C1") & (df.pool == "ALL") & (df.ptag == "base") & df.period.isin(CORE)]
    print(q[["tf", "cell", "period", "H", "n", "rate", "d_atr_mean", "N1_rate", "N1_lift", "N2_rate",
             "N2_lift", "N2_lift_lo", "N2_lift_hi", "N2_p95"]].round(3).to_string(index=False))
    print("\n=== C2 unconditional ===")
    q = df[df.claim == "C2"]
    print(q[["tf", "cell", "period", "n", "rate", "N2_rate", "N2_lift", "N2_lift_lo", "N2_lift_hi",
             "ret20", "N2_ret20", "ret20_lift"]].round(4).to_string(index=False))
    print("\n=== C2 conditional on C1 (FULL) ===")
    q = df[(df.claim == "C2cond") & (df.period == "FULL")]
    print(q[["tf", "cell", "n", "expR", "N2_lift", "N2_lift_lo", "N2_lift_hi"]].round(3)
          .to_string(index=False))
    for claim in ("C3", "C4"):
        print(f"\n=== {claim} revisit vs nulls (base) ===")
        q = df[(df.claim == claim) & (df.pool == "ALL") & (df.ptag == "base") & df.period.isin(CORE)]
        print(q[["tf", "cell", "period", "H", "n", "rate", "d_atr_mean", "N1_rate", "N2_rate", "N2_lift",
                 "N2_lift_lo", "N2_lift_hi", "NM_rate", "NM_lift", "NM_lift_lo", "NM_lift_hi"]]
              .round(3).to_string(index=False))
        print(f"\n=== {claim} per-year (1d) / majors / alternatives ===")
        q = df[(df.claim == claim) & (df.H == H_PRIMARY[claim]) & ((df.pool != "ALL") | df.period.isin(YEARS)
                                                                    | (df.ptag != "base"))]
        print(q[["tf", "ptag", "cell", "pool", "period", "n", "rate", "N2_rate", "N2_lift", "N2_lift_lo",
                 "N2_lift_hi", "NM_lift"]].round(3).to_string(index=False))
    print("\n=== FAITHFULNESS (ZEC through 2026-09-22; discovery observation) ===")
    for k, rec in v["faithfulness"].items():
        if k == "author":
            continue
        print(f"--- {k}")
        for e in rec.get("episodes", []):
            print("  episode", json.dumps(e))
        for s in rec.get("signals", []):
            print("  signal ", json.dumps(s))
        for s in rec.get("c3_events", []):
            print("  c3     ", json.dumps(s))
        for s in rec.get("c4_events", []):
            print("  c4     ", json.dumps(s))
        for s in rec.get("c2_last_bars", []):
            print("  c2     ", json.dumps(s))
        if "table" in rec:
            print(pd.DataFrame(rec["table"]).to_string(index=False))
    print("\n=== VERDICTS ===")
    for k, rec in v["claims"].items():
        print(k, "→", rec.get("verdict"))
    print(json.dumps({k: {q_: rec[q_] for q_ in rec if q_ not in ("majors", "k1", "k2", "k3",
                                                                    "unconditional", "conditional",
                                                                    "other_H", "TRAIN", "TEST", "FULL")}
                      for k, rec in v["claims"].items()}, indent=1, default=str))
    print(f"done in {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
