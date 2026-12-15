"""Harness for reversal-confluence-2026-09 — executes PREREG.md §6-§9 exactly once.

Layout: one worker per (symbol, timeframe) computes detectors, scores, the per-bar exit
tables (production `hlbot.signals.levels.choose_levels` for variant S; ATR for variant A),
the per-bar trade outcomes, then every cell, ablation, null and diagnostic. Stage 2
aggregates across symbols (cross-symbol gate) and writes results.csv / verdict.json.
"""
from __future__ import annotations

import json
import multiprocessing as mp
import pathlib
import sys
import time
import warnings

import numpy as np
import pandas as pd

HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE))
warnings.filterwarnings("ignore")

import detectors as D  # noqa: E402
from hlbot.signals.levels import LevelConfig, Rejected, choose_levels  # noqa: E402
from hlbot.strategies.indicators import atr  # noqa: E402

KL = HERE / "scratch" / "klines"
OUT = HERE / "scratch" / "cells"
SYMS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT"]
TF_HOURS = {"15m": 0.25, "1h": 1.0, "4h": 4.0, "1d": 24.0}
HIGHER = {"15m": ["1h", "4h", "1d"], "1h": ["4h", "1d"], "4h": ["1d"]}
JOBS = [(s, "1h") for s in SYMS] + [(s, "4h") for s in SYMS] + \
       [(s, "15m") for s in ("BTCUSDT", "ETHUSDT")]

# --- frozen constants (PREREG §4, §6, §7) -----------------------------------------
W_BARS = 3
K_CHAIN = 20
THRESHOLDS = (6, 8, 10, 14)
FEE_BPS = 5.0
FEE_BPS_STRESS = 7.5
FUND_BPS_8H = 1.0
MAX_BARS = 48
ATR_SL = 2.5
ATR_TP_R = 2.0
FWD = 24
BUCKETS = [(0, 2), (3, 5), (6, 7), (8, 9), (10, 13), (14, 90)]
TRAIN = ("2020-01-01", "2023-12-31")
TEST = ("2024-01-01", "2026-08-31")
NULL_DRAWS = 200
NULL_POOL = 20000
WARMUP = 300
SEED = 20260908


# ------------------------------------------------------------------ trade primitives

def scan(o, h, lo, c, stop, tp, side_long: bool, idxs, max_bars=MAX_BARS, delay=0):
    """Outcome of a hypothetical entry triggered at bar `t` (fill at open of t+1).

    `delay` shifts the fill by extra bars (G2b entry-delay perturbation) while keeping the
    stop/TP anchored to the trigger bar, exactly as a late fill would.
    Returns arrays aligned to `idxs`: gross return fraction, bars held, exit kind
    (0=stop 1=tp 2=time/eod), entry price and exit bar index.
    """
    n = len(c)
    m = len(idxs)
    ret = np.full(m, np.nan)
    held = np.zeros(m, dtype=np.int32)
    kind = np.zeros(m, dtype=np.int8)
    entry = np.full(m, np.nan)
    exit_i = np.full(m, -1, dtype=np.int64)
    for j in range(m):
        t = idxs[j]
        e = t + 1 + delay
        if e >= n:
            continue
        s, p = stop[t], tp[t]
        if not (s == s and p == p):
            continue
        px = o[e]
        if side_long and not (s < px < p):
            continue
        if (not side_long) and not (p < px < s):
            continue
        last = min(e + max_bars - 1, n - 1)
        u = e
        out_px = c[last]
        k = 2
        while u <= last:
            if side_long:
                if lo[u] <= s:
                    out_px, k = s, 0
                    break
                if h[u] >= p:
                    out_px, k = p, 1
                    break
            else:
                if h[u] >= s:
                    out_px, k = s, 0
                    break
                if lo[u] <= p:
                    out_px, k = p, 1
                    break
            u += 1
        u = min(u, last)
        ret[j] = (out_px - px) / px if side_long else (px - out_px) / px
        held[j] = u - e + 1
        kind[j] = k
        entry[j] = px
        exit_i[j] = u
    return ret, held, kind, entry, exit_i


def book_walk(trig: np.ndarray, idxs: np.ndarray, exit_i: np.ndarray,
              valid: np.ndarray) -> np.ndarray:
    """Sequential one-position-at-a-time selection: positions in `idxs` actually traded."""
    pos_of = {int(t): j for j, t in enumerate(idxs)}
    taken = []
    free_from = -1
    for t in np.flatnonzero(trig):
        if t <= free_from:
            continue
        j = pos_of.get(int(t))
        if j is None or not valid[j]:
            continue
        taken.append(j)
        free_from = int(exit_i[j])
    return np.array(taken, dtype=np.int64)


def metrics(ret, held, tf_h, side_long, fee_bps=FEE_BPS, years=None, label=""):
    r0 = np.asarray(ret, dtype=float)
    hb = np.asarray(held, dtype=float)
    fin = np.isfinite(r0)
    r, hb = r0[fin], hb[fin]
    if r.size == 0:
        return {"n": 0}
    cost = 2 * fee_bps / 1e4
    fund = hb * tf_h / 8.0 * FUND_BPS_8H / 1e4
    fund = fund if side_long else -fund
    net = r - cost
    netf = net - fund
    def pf(x):
        g = x[x > 0].sum()
        b = -x[x < 0].sum()
        return float(g / b) if b > 0 else float("inf") if g > 0 else float("nan")
    out = {"n": int(r.size), "wins": int((r > 0).sum()),
           "gp": float(r[r > 0].sum()), "bd": float(-r[r < 0].sum()),
           "gp_net": float(net[net > 0].sum()), "bd_net": float(-net[net < 0].sum()),
           "win_pct": float((r > 0).mean() * 100),
           "pf_gross": pf(r), "pf_net": pf(net), "pf_net_fund": pf(netf),
           "bps_gross": float(r.mean() * 1e4), "bps_net": float(net.mean() * 1e4),
           "hold_bars": float(hb.mean())}
    if years and years > 0:
        out["trades_yr"] = float(r.size / years)
        out["ann_pct"] = float(net.mean() * r.size / years * 100)
    if label:
        out["cell"] = label
    return out


# ------------------------------------------------------------------ per-symbol worker

def prepare(sym: str, tf: str):
    df = pd.read_parquet(KL / f"{sym}_{tf}.parquet").reset_index(drop=True)
    frames_hi = {}
    for hi in HIGHER[tf]:
        p = KL / f"{sym}_{hi}.parquet"
        if p.exists():
            frames_hi[hi] = pd.read_parquet(p).reset_index(drop=True)
    return df, frames_hi


def struct_levels(df, frames_hi, tf, a14, idxs, side):
    """`choose_levels(mode='structure')` at the requested bars. Windows: signal TF last 400
    bars, higher TFs last 200 (verified bit-identical to full frames, see DISCLOSURES)."""
    cfg = LevelConfig()
    n = len(df)
    stop = np.full(n, np.nan)
    tp = np.full(n, np.nan)
    rejected = {}
    ts = df["ts"].to_numpy()
    c = df["close"].to_numpy(float)
    hi_ts = {k: v["ts"].to_numpy() for k, v in frames_hi.items()}
    for t in idxs:
        if t < WARMUP or not (a14[t] > 0):
            continue
        fr = {tf: df.iloc[max(0, t - 400):t + 1]}
        for k, v in frames_hi.items():
            j = int(np.searchsorted(hi_ts[k], ts[t], side="right"))
            fr[k] = v.iloc[max(0, j - 200):j]
        try:
            lv = choose_levels(float(c[t]), side, float(a14[t]), cfg=cfg, frames=fr,
                               interval=tf)
        except (Rejected, ValueError) as e:
            r = getattr(e, "reason", "value_error")
            rejected[r] = rejected.get(r, 0) + 1
            continue
        stop[t] = lv["stop"]
        tp[t] = lv["tp1"]
    return stop, tp, rejected


def period_mask(ts_ms: np.ndarray, lo: str, hi: str) -> np.ndarray:
    a = int(pd.Timestamp(lo, tz="UTC").timestamp() * 1000)
    b = int(pd.Timestamp(hi + " 23:59:59", tz="UTC").timestamp() * 1000)
    return (ts_ms >= a) & (ts_ms <= b)


def worker(job):
    sym, tf = job
    t0 = time.time()
    rng = np.random.default_rng(SEED + JOBS.index((sym, tf)))
    df, frames_hi = prepare(sym, tf)
    n = len(df)
    o = df["open"].to_numpy(float)
    h = df["high"].to_numpy(float)
    lo = df["low"].to_numpy(float)
    c = df["close"].to_numpy(float)
    ts = df["ts"].to_numpy()
    a14 = atr(df["high"], df["low"], df["close"], 14).to_numpy()
    tf_h = TF_HOURS[tf]
    fired = D.compute(df)
    res = {"symbol": sym, "tf": tf, "n_bars": int(n), "cells": [], "mono": [],
           "g2g": [], "diag": {}, "reject": {}, "null": []}
    trades: list[pd.DataFrame] = []

    # ---- diagnostics ------------------------------------------------------------
    mb = fired.matrix("bull").astype(float)
    keep = mb.std(axis=0) > 0
    if keep.sum() > 1:
        cm = np.corrcoef(mb[:, keep].T)
        ev = np.linalg.eigvalsh(np.nan_to_num(cm))[::-1]
        ev = ev[ev > 0]
        res["diag"]["pc90"] = int(np.searchsorted(np.cumsum(ev) / ev.sum(), 0.90) + 1)
        iu = np.triu_indices(cm.shape[0], 1)
        res["diag"]["mean_phi"] = float(np.nanmean(np.abs(cm[iu])))
    res["diag"]["fire_rate"] = {s.id: [float(fired.bull[s.id].mean()),
                                       float(fired.bear[s.id].mean())] for s in D.SPECS}

    scores = {sd: D.score(fired, sd, W_BARS) for sd in ("bull", "bear")}
    abl = {
        "full": scores,
        "no_zone": {sd: D.family_score(fired, sd, drop=("Z01",), w_bars=W_BARS)
                    for sd in ("bull", "bear")},
        "no_A": {sd: D.family_score(fired, sd, drop=("A",), w_bars=W_BARS)
                 for sd in ("bull", "bear")},
        "only_A": {sd: D.family_score(fired, sd, only=("A",), w_bars=W_BARS)
                   for sd in ("bull", "bear")},
    }
    chain = {sd: D.ordered_chain(fired, sd, K_CHAIN) for sd in ("bull", "bear")}

    # 7l: is the score a function of the DAY?
    day = ts // 86_400_000
    sd_in_day = pd.Series(scores["bull"]).groupby(day).std().mean()
    res["diag"]["score_sd_within_day"] = float(sd_in_day)

    # ---- trigger bars -----------------------------------------------------------
    trig = {}
    for name, sc_by_side in abl.items():
        for sd in ("bull", "bear"):
            sc = sc_by_side[sd]
            prev = np.r_[np.int32(0), sc[:-1]]
            for th in THRESHOLDS:
                trig[(name, sd, th)] = (sc >= th) & (prev < th)
    for sd in ("bull", "bear"):
        trig[("chain", sd, 0)] = chain[sd]

    need = {"bull": set(), "bear": set()}
    for (_nm, sd, _th), tr in trig.items():
        need[sd] |= set(np.flatnonzero(tr).tolist())
    eligible = np.flatnonzero((np.arange(n) >= WARMUP) & np.isfinite(a14) & (a14 > 0)
                              & (np.arange(n) < n - 2))
    pool = rng.choice(eligible, size=min(NULL_POOL, eligible.size), replace=False)
    for sd in need:
        need[sd] |= set(pool.tolist())
    idxs = {sd: np.array(sorted(x), dtype=np.int64) for sd, x in need.items()}

    # ---- exit tables ------------------------------------------------------------
    a_stop = {"bull": c - ATR_SL * a14, "bear": c + ATR_SL * a14}
    a_tp = {"bull": c + ATR_SL * ATR_TP_R * a14, "bear": c - ATR_SL * ATR_TP_R * a14}
    for dct in (a_stop, a_tp):            # same warm-up as the structure table
        for k_ in dct:
            dct[k_] = dct[k_].copy()
            dct[k_][:WARMUP] = np.nan
    s_tab = {}
    for sd, side_str in (("bull", "LONG"), ("bear", "SHORT")):
        st, tp_, rej = struct_levels(df, frames_hi, tf, a14, idxs[sd], side_str)
        s_tab[sd] = (st, tp_)
        res["reject"][sd] = rej
        res["reject"][sd + "_n"] = int(len(idxs[sd]))

    # ---- outcomes ---------------------------------------------------------------
    out = {}
    for sd in ("bull", "bear"):
        long_ = sd == "bull"
        for var, (stp, tpp) in (("S", s_tab[sd]), ("A", (a_stop[sd], a_tp[sd]))):
            r_, hd, kd, en, ex = scan(o, h, lo, c, stp, tpp, long_, idxs[sd])
            out[(sd, var)] = {"idx": idxs[sd], "ret": r_, "held": hd, "kind": kd,
                              "entry": en, "exit": ex, "valid": np.isfinite(r_)}
    # maker legs: fill at trigger close; pessimistic needs 0.05*ATR penetration next bar
    for sd in ("bull", "bear"):
        long_ = sd == "bull"
        for var in ("S", "A"):
            d = out[(sd, var)]
            ii = d["idx"]
            nxt = np.minimum(ii + 1, n - 1)
            pen = (lo[nxt] <= c[ii] - 0.05 * a14[ii]) if long_ else \
                  (h[nxt] >= c[ii] + 0.05 * a14[ii])
            adj = ((d["entry"] - c[ii]) / c[ii]) if long_ else ((c[ii] - d["entry"]) / c[ii])
            d["ret_maker"] = d["ret"] + adj      # same exit, better/worse entry price
            d["maker_fill"] = pen

    masks = {"TRAIN": period_mask(ts, *TRAIN), "TEST": period_mask(ts, *TEST)}
    years = {p: float(m.sum() * tf_h / 24 / 365.25) for p, m in masks.items()}

    # ---- cells ------------------------------------------------------------------
    for (name, sd, th), tr in trig.items():
        for var in ("S", "A"):
            d = out[(sd, var)]
            taken = book_walk(tr, d["idx"], d["exit"], d["valid"])
            if taken.size == 0:
                continue
            bar = d["idx"][taken]
            trades.append(pd.DataFrame({
                "symbol": sym, "tf": tf, "score": name, "side": sd, "thr": th, "exit": var,
                "entry_ts": ts[bar], "bar": bar, "ret": d["ret"][taken],
                "ret_maker": d["ret_maker"][taken], "maker_fill": d["maker_fill"][taken],
                "held": d["held"][taken], "kind": d["kind"][taken]}))
            for per, m in masks.items():
                sel = taken[m[bar]]
                if sel.size == 0:
                    continue
                row = metrics(d["ret"][sel], d["held"][sel], tf_h, sd == "bull",
                              years=years[per])
                row.update(symbol=sym, tf=tf, score=name, side=sd, thr=th, exit=var,
                           period=per, entry_mode="taker")
                row["stress"] = metrics(d["ret"][sel], d["held"][sel], tf_h, sd == "bull",
                                        fee_bps=FEE_BPS_STRESS)["pf_net"]
                res["cells"].append(row)
                if name != "full":
                    continue
                for mk, msel, fee in (("maker_opt", sel, 0.0),
                                      ("maker_pess", sel[d["maker_fill"][sel]], 0.0)):
                    if msel.size == 0:
                        continue
                    rm = metrics(d["ret_maker"][msel], d["held"][msel], tf_h,
                                 sd == "bull", fee_bps=fee, years=years[per])
                    rm.update(symbol=sym, tf=tf, score=name, side=sd, thr=th, exit=var,
                              period=per, entry_mode=mk)
                    res["cells"].append(rm)
                stp2, tpp2 = (s_tab[sd] if var == "S" else (a_stop[sd], a_tp[sd]))
                r2, h2, _k2, _e2, _x2 = scan(o, h, lo, c, stp2, tpp2, sd == "bull",
                                             bar[m[bar]], delay=1)
                rd = metrics(r2, h2, tf_h, sd == "bull", years=years[per])
                rd.update(symbol=sym, tf=tf, score=name, side=sd, thr=th, exit=var,
                          period=per, entry_mode="taker_delay1")
                res["cells"].append(rd)
                # matched random-entry null: 200 draws, same n, same exits, same period
                pool_pos = np.flatnonzero(d["valid"] & m[d["idx"]] & np.isin(d["idx"], pool))
                if pool_pos.size >= 20:
                    draws = rng.choice(pool_pos, size=(NULL_DRAWS, sel.size), replace=True)
                    nr = d["ret"][draws]
                    res["null"].append({
                        "symbol": sym, "tf": tf, "score": name, "side": sd, "thr": th,
                        "exit": var, "period": per, "n": int(sel.size),
                        "pool": int(pool_pos.size),
                        "gp": np.where(nr > 0, nr, 0).sum(axis=1).tolist(),
                        "bd": np.where(nr < 0, -nr, 0).sum(axis=1).tolist(),
                        "wins": (nr > 0).sum(axis=1).tolist(),
                        "hold": float(np.nanmean(d["held"][draws]))})

    # ---- monotonicity + G2g (bar level, exit-free) ------------------------------
    fwd = np.full(n, np.nan)
    fwd[:-FWD] = c[FWD:] / c[:-FWD] - 1.0
    p1 = {"bull": (c - pd.Series(lo).rolling(20).min().to_numpy()) / a14,
          "bear": (pd.Series(h).rolling(20).max().to_numpy() - c) / a14}
    p2 = pd.Series(np.log(c)).diff(20)
    p2 = ((p2 - p2.rolling(250).mean()) / p2.rolling(250).std()).to_numpy()
    base_ok = np.isfinite(fwd) & (np.arange(n) >= WARMUP)
    for sd in ("bull", "bear"):
        sc = scores[sd]
        sgn = 1.0 if sd == "bull" else -1.0
        for per, m in masks.items():
            sel = base_ok & m
            for b0, b1 in BUCKETS:
                q = sel & (sc >= b0) & (sc <= b1)
                res["mono"].append({"symbol": sym, "tf": tf, "side": sd, "period": per,
                                    "bucket": f"{b0}-{b1}", "n": int(q.sum()),
                                    "fwd_bps": float(np.nanmean(fwd[q]) * sgn * 1e4)
                                    if q.sum() else float("nan")})
            for th in THRESHOLDS:
                hi_m = sel & (sc >= th)
                lo_m = sel & (sc < th)
                if hi_m.sum() < 50 or lo_m.sum() < 50:
                    continue
                gap = (np.nanmean(fwd[hi_m]) - np.nanmean(fwd[lo_m])) * sgn
                frac = hi_m.sum() / sel.sum()
                row = {"symbol": sym, "tf": tf, "side": sd, "period": per, "thr": th,
                       "gap_bps": float(gap * 1e4), "frac": float(frac)}
                for nm, var, asc in (("P1", p1[sd], True), ("P2", p2, sd == "bull")):
                    v = np.where(sel, var, np.nan)
                    k = int(frac * sel.sum())
                    if k < 10 or not np.isfinite(v).any():
                        continue
                    order = np.argsort(v if asc else -v, kind="mergesort")
                    order = order[np.isfinite(v[order])][:k]
                    pick = np.zeros(n, dtype=bool)
                    pick[order] = True
                    g2 = (np.nanmean(fwd[pick & sel]) - np.nanmean(fwd[sel & ~pick])) * sgn
                    row[f"gap_{nm}_bps"] = float(g2 * 1e4)
                    row[f"ratio_{nm}"] = float(g2 / gap) if gap > 0 else float("nan")
                res["g2g"].append(row)

    res["secs"] = round(time.time() - t0, 1)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{sym}_{tf}.json").write_text(json.dumps(res, default=float))
    if trades:
        pd.concat(trades, ignore_index=True).to_parquet(OUT / f"{sym}_{tf}_trades.parquet")
    print(f"[{sym} {tf}] n={n} cells={len(res['cells'])} {res['secs']}s", flush=True)
    return f"{sym}_{tf}"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    with mp.Pool(min(10, len(JOBS))) as p:
        for r in p.imap_unordered(worker, JOBS):
            print("done", r, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
