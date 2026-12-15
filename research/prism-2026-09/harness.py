"""Tier-1 harness for campaign `prism-2026-09` — runs what `PREREG.md` froze (sha in PREREG.sha256).

Stage A (parallel over symbols): `prism.features` for every parameter variant → compact per-bar
arrays + signal masks in `scratch/feats/<variant>/<SYM>_<tf>.npz` (no return numbers).
Stage B (parallel over cells): trade books (book vs N1/N2/N3 matched random-entry nulls under the
IDENTICAL stop/exit/costs), the battery, the G2g price-only controls, then `results.csv` and
`verdict.json`. GROSS = zero fee/funding; NET = taker 5 bps/side + Binance funding.
No network: reads only `scratch/klines`, `scratch/funding`, `scratch/universe.json`.
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT))

import prism as P  # noqa: E402

CACHE, FUND, FEATS = HERE / "scratch" / "klines", HERE / "scratch" / "funding", HERE / "scratch" / "feats"
TRADEDIR = HERE / "scratch" / "trades"
MAJORS = ("BTC", "ETH", "SOL", "XRP")
LOOKS, SIDES, TFS = ("L1", "L2", "L3"), (P.LONG, P.SHORT), ("1d", "4h")
VARIANTS = ("base", "nofilt", *P.PARAM_ALTS)
PERIODS = {"TRAIN": ("2020-01-01", "2023-12-31"), "TEST": ("2024-01-01", "2026-08-31"),
           "FULL": ("2020-01-01", "2026-08-31")}
CORE = ("TRAIN", "TEST", "FULL")
for _y in range(2020, 2027):
    PERIODS[f"Y{_y}"] = (f"{_y}-01-01", f"{_y}-12-31" if _y < 2026 else "2026-08-31")
for _h in (pd.Timestamp("2020-05-11"), pd.Timestamp("2024-04-19")):
    for _lo, _hi, _lab in ((0, 6, "H00-06"), (6, 18, "H06-18"), (18, 24, "H18-24"),
                           (24, 36, "H24-36"), (36, 48, "H36-48")):
        a = _h + pd.Timedelta(days=round(_lo * 30.4375))
        b = _h + pd.Timedelta(days=round(_hi * 30.4375)) - pd.Timedelta(days=1)
        if a > pd.Timestamp("2026-08-31"):
            continue
        PERIODS[f"{_lab}@{_h.year}"] = (a.date().isoformat(),
                                        min(b, pd.Timestamp("2026-08-31")).date().isoformat())
EXTRA = tuple(k for k in PERIODS if k not in CORE)
EXITS = ("E1", "E2", "E3", "E4")
CAP = 250
TRAIL_K, ARM_R, FIXED_R = 3.0, 1.0, 2.0
FEES = (0.0, 1.5, 5.0, 10.0, 16.4)
FEE = 5.0
ENTRIES = ("next_open", "sig_close", "next_close")
N_NULL, N_BOOT, SEED = 200, 2000, 20260919
DONCH_DAYS = (10, 20, 40, 60, 90, 140, 200, 300)
EMA_PB = (10, 20, 34, 50, 100, 200)
BARS_PER_YEAR = {"1d": 365.0, "4h": 6 * 365.0}
KEYS = ("gross", "fund", "r_pct", "hold", "reason", "entry_ts", "exit_ts", "sig_i")
PHASE_CODE = {ph: i for i, ph in enumerate(P.PHASES)}


# --------------------------------------------------------------------------- stage A
def universe() -> list[str]:
    return [b for b, _ in json.loads((HERE / "scratch" / "universe.json").read_text())]


def load(sym: str, tf: str) -> pd.DataFrame:
    return pd.read_parquet(CACHE / f"{sym}_{tf}.parquet").sort_values("ts").reset_index(drop=True)


def variant_params(v: str) -> P.Params:
    if v == "base":
        return P.DEFAULT
    if v == "nofilt":
        return P.with_params(P.DEFAULT, filters=False)
    return P.with_params(P.DEFAULT, **P.PARAM_ALTS[v])


def stage_a(sym: str) -> dict:
    d1, d4 = load(sym, "1d"), load(sym, "4h")
    info: dict = {"sym": sym}
    for v in VARIANTS:
        p = variant_params(v)
        daily = P._daily_block(d1, p)
        if v == "base":
            info["phase_1d"] = daily["phase"].astype(str).tolist()
            info["sma_up_1d"] = (d1["close"].to_numpy(float) > daily["sma200"]).tolist()
            info["ts_1d"] = d1["ts"].tolist()
        for tf, df in (("1d", d1), ("4h", d4)):
            f = P.features(df, d1, tf, p, daily)
            ph = np.array([PHASE_CODE.get(str(x), -1) for x in f.phase], dtype=np.int8)
            rise = f.e_m > np.concatenate([np.full(p.ema_rise_bars, np.nan),
                                           f.e_m[:-p.ema_rise_bars]])
            fall = f.e_m < np.concatenate([np.full(p.ema_rise_bars, np.nan),
                                           f.e_m[:-p.ema_rise_bars]])
            out = {"ts": f.ts, "o": f.o, "h": f.h, "lo": f.lo, "c": f.c, "atr": f.atr,
                   "e_m": f.e_m, "sma": f.sma200_1d, "mf": f.mf, "phase": ph,
                   "tgt_up": f.st.tgt_up, "tgt_dn": f.st.tgt_dn, "vah": f.st.vah,
                   "val": f.st.val, "warm": f.warm,
                   "rib_up": (f.d_mid > f.e_m) & (f.e_m > f.e_l) & rise & (f.c >= f.e_m),
                   "rib_dn": (f.d_mid < f.e_m) & (f.e_m < f.e_l) & fall & (f.c <= f.e_m)}
            looks = LOOKS if v in ("base", "nofilt") else ("L1",)
            for look in looks:
                for side in SIDES:
                    out[f"sig_{look}_{side}"] = P.detect(f, look, side)
            if v == "base":
                for ab in P.ABLATIONS + P.ADD_ONE:
                    for side in SIDES:
                        out[f"sig_L1_{side}_{ab}"] = P.detect(f, "L1", side, ab)
            d = FEATS / v
            d.mkdir(parents=True, exist_ok=True)
            np.savez_compressed(d / f"{sym}_{tf}.npz", **out)
    return info


# --------------------------------------------------------------------------- stage B: data
@lru_cache(maxsize=None)
def feats(sym: str, tf: str, variant: str) -> dict:
    z = np.load(FEATS / variant / f"{sym}_{tf}.npz")
    d = {k: z[k] for k in z.files}
    d["n"] = len(d["c"])
    for k in (10, 40):
        d[f"lo{k}"] = pd.Series(d["lo"]).rolling(k, min_periods=1).min().to_numpy(float)
        d[f"hi{k}"] = pd.Series(d["h"]).rolling(k, min_periods=1).max().to_numpy(float)
    return d


@lru_cache(maxsize=None)
def funding_cum(sym: str, tf: str) -> np.ndarray:
    ts = feats(sym, tf, "base")["ts"]
    p = FUND / f"{sym}.parquet"
    if not p.exists():
        return np.zeros(len(ts))
    f = pd.read_parquet(p).sort_values("ts")
    if not len(f):
        return np.zeros(len(ts))
    cum = np.concatenate([[0.0], np.cumsum(f["rate"].to_numpy(float))])
    return cum[np.searchsorted(f["ts"].to_numpy(np.int64), ts, side="right")]


def rng_for(*parts) -> np.random.Generator:
    h = hashlib.sha256("|".join(str(x) for x in parts).encode()).digest()
    return np.random.default_rng(SEED + int.from_bytes(h[:6], "big"))


def ms(x: str, end: bool = False) -> int:
    return int(pd.Timestamp(x + (" 23:59:59" if end else ""), tz="UTC").timestamp() * 1000)


# --------------------------------------------------------------------------- exits
def run_exit(d: dict, fcum: np.ndarray, sig_i: np.ndarray, side: str, look: str, mode: str,
             entry_mode: str = "next_open") -> dict:
    """Vectorised exits for LONG/SHORT; identical machinery for book and nulls (PREREG §3)."""
    sig_i = np.asarray(sig_i, dtype=int)
    n = len(sig_i)
    out = {k: np.full(n, np.nan) for k in ("gross", "fund", "r_pct", "hold")}
    out["reason"] = np.full(n, -1, dtype=np.int8)
    out["entry_ts"] = np.full(n, -1, dtype=np.int64)
    out["exit_ts"] = np.full(n, -1, dtype=np.int64)
    out["sig_i"] = sig_i
    if n == 0:
        return out
    nb = d["n"]
    sgn = 1.0 if side == P.LONG else -1.0
    k = P.STOP_K[look]
    buf = P.DEFAULT.sl_buffer_atr * d["atr"][sig_i]
    sl_all = d[f"lo{k}"][sig_i] - buf if side == P.LONG else d[f"hi{k}"][sig_i] + buf
    j_all = sig_i + 1
    jj = np.minimum(j_all, nb - 1)
    if entry_mode == "next_open":
        px_all, off = np.where(j_all < nb, d["o"][jj], np.nan), 0
    elif entry_mode == "sig_close":
        px_all, off = d["c"][sig_i], 0
    else:
        px_all, off = np.where(j_all < nb, d["c"][jj], np.nan), 1
    good = ((j_all < nb - 1) & np.isfinite(px_all) & np.isfinite(sl_all) & (px_all > 0)
            & (sgn * (px_all - sl_all) > 0))
    sel = np.flatnonzero(good)
    if not len(sel):
        return out
    j, entry, sl0, si = j_all[sel], px_all[sel], sl_all[sel], sig_i[sel]
    m = len(j)
    rr = np.abs(entry - sl0)
    if mode == "E2":
        if side == P.LONG:
            tp = d["tgt_up"][si]
            alt = d["vah"][si]
            tp = np.where(np.isfinite(tp), tp, np.where(alt >= entry + 0.5 * d["atr"][si], alt,
                                                        entry + FIXED_R * rr))
        else:
            tp = d["tgt_dn"][si]
            alt = d["val"][si]
            tp = np.where(np.isfinite(tp), tp, np.where(alt <= entry - 0.5 * d["atr"][si], alt,
                                                        entry - FIXED_R * rr))
    elif mode == "E4":
        tp = entry + sgn * FIXED_R * rr
    else:
        tp = np.full(m, np.nan)
    stop, best = sl0.copy(), entry.copy()
    armed = np.zeros(m, bool)
    alive = np.ones(m, bool)
    exit_i = np.full(m, -1, dtype=int)
    exit_px = np.full(m, np.nan)
    reason = np.zeros(m, dtype=np.int8)     # 0 sl · 1 tp · 2 cap · 3 eos · 4 invalidation
    o, h, lo, c, atrv, em, mf = d["o"], d["h"], d["lo"], d["c"], d["atr"], d["e_m"], d["mf"]
    band = P.DEFAULT.mf_band
    for b in range(off, CAP + 1):
        if not alive.any():
            break
        idx = j + b
        over = alive & (idx >= nb)
        if over.any():
            exit_i[over], exit_px[over], reason[over] = nb - 1, c[nb - 1], 3
            alive &= ~over
        live = np.flatnonzero(alive)
        if not len(live):
            continue
        li = idx[live]
        op, st = o[li], stop[live]
        adverse = lo[li] if side == P.LONG else h[li]
        favor = h[li] if side == P.LONG else lo[li]
        hit_sl = sgn * (adverse - st) <= 0
        if hit_sl.any():
            w = live[hit_sl]
            gap = sgn * (op[hit_sl] - st[hit_sl]) <= 0
            exit_i[w] = li[hit_sl]
            exit_px[w] = np.where(gap, op[hit_sl], st[hit_sl])
            reason[w], alive[w] = 0, False
        if mode in ("E2", "E4"):
            tpv = tp[live]
            hit_tp = (~hit_sl) & (sgn * (favor - tpv) >= 0)
            if hit_tp.any():
                w = live[hit_tp]
                gap = sgn * (op[hit_tp] - tpv[hit_tp]) >= 0
                exit_i[w] = li[hit_tp]
                exit_px[w] = np.where(gap, op[hit_tp], tpv[hit_tp])
                reason[w], alive[w] = 1, False
        if mode == "E1":                  # book invalidation at the close
            still = alive[live] & ~hit_sl
            if still.any():
                w = live[still]
                wi = li[still]
                inval = np.isfinite(mf[wi]) & (sgn * mf[wi] < -band)     # money flow flips
                if look == "L1":                 # trend ladder: medium threshold lost (3.2)
                    inval |= sgn * (c[wi] - em[wi]) < 0
                if inval.any():
                    ww = w[inval]
                    exit_i[ww], exit_px[ww], reason[ww] = wi[inval], c[wi[inval]], 4
                    alive[ww] = False
        if b == CAP:
            rem = np.flatnonzero(alive)
            if len(rem):
                ri = np.minimum(j[rem] + b, nb - 1)
                exit_i[rem], exit_px[rem], reason[rem] = ri, c[ri], 2
                alive[rem] = False
            break
        if mode == "E3":
            st2 = np.flatnonzero(alive)
            if len(st2):
                si2 = np.minimum(j[st2] + b, nb - 1)
                fav = h[si2] if side == P.LONG else lo[si2]
                best[st2] = np.where(sgn * (fav - best[st2]) > 0, fav, best[st2])
                armed[st2] |= sgn * (best[st2] - entry[st2]) >= ARM_R * rr[st2]
                trail = best[st2] - sgn * TRAIL_K * atrv[si2]
                cand = np.where(armed[st2] & np.isfinite(trail),
                                np.where(sgn * (trail - stop[st2]) > 0, trail, stop[st2]),
                                stop[st2])
                stop[st2] = cand
    out["gross"][sel] = sgn * (exit_px / entry - 1.0)
    out["fund"][sel] = sgn * (fcum[exit_i] - fcum[j])
    out["r_pct"][sel] = rr / entry
    out["hold"][sel] = (exit_i - j).astype(float)
    out["reason"][sel] = reason
    out["entry_ts"][sel] = d["ts"][j]
    out["exit_ts"][sel] = d["ts"][exit_i]
    return out


def compact(tr: dict) -> dict:
    m = np.isfinite(tr["gross"])
    return {k: v[m] for k, v in tr.items()}


def dedupe(res: dict) -> tuple[dict, int]:
    """One position at a time: drop signals arriving while a trade is open."""
    if not len(res["gross"]):
        return res, 0
    keep, last, dropped = [], -1, 0
    for i in range(len(res["gross"])):
        if res["entry_ts"][i] <= last:
            dropped += 1
            continue
        keep.append(i)
        last = res["exit_ts"][i]
    ki = np.array(keep, dtype=int)
    return {k: v[ki] for k, v in res.items()}, dropped


def sig_key(look: str, side: str, ablate: str | None) -> str:
    return f"sig_{look}_{side}" + (f"_{ablate}" if ablate else "")


def book_trades(cell: dict, sym: str, exit_mode: str, entry_mode: str = "next_open"
                ) -> tuple[dict, int]:
    d = feats(sym, cell["tf"], cell["variant"])
    idx = np.flatnonzero(d[sig_key(cell["look"], cell["side"], cell["ablate"])])
    res = compact(run_exit(d, funding_cum(sym, cell["tf"]), idx, cell["side"], cell["look"],
                           exit_mode, entry_mode))
    return dedupe(res)


def slice_period(tr: dict, period: str) -> dict:
    lo, hi = PERIODS[period]
    m = (tr["entry_ts"] >= ms(lo)) & (tr["entry_ts"] <= ms(hi, True))
    return {k: v[m] for k, v in tr.items()}


# --------------------------------------------------------------------------- metrics
def r_net(tr: dict, fee: float, funding: bool = True) -> np.ndarray:
    if not len(tr["gross"]):
        return np.array([])
    return (tr["gross"] - 2.0 * fee * 1e-4 - (tr["fund"] if funding else 0.0)) / tr["r_pct"]


def payoff_of(rs: np.ndarray) -> float:
    pos, neg = rs[rs > 0], rs[rs <= 0]
    if not len(pos) or not len(neg) or neg.mean() == 0:
        return float("nan")
    return float(pos.mean() / abs(neg.mean()))


def stats(rs: np.ndarray) -> dict:
    if not len(rs):
        return {"n": 0, "expR": np.nan, "hit": np.nan, "payoff": np.nan, "sharpe_tr": np.nan}
    sd = rs.std(ddof=1) if len(rs) > 1 else np.nan
    return {"n": int(len(rs)), "expR": float(rs.mean()), "hit": float((rs > 0).mean()),
            "payoff": payoff_of(rs), "sharpe_tr": float(rs.mean() / sd) if sd and sd > 0
            else np.nan}


def strip_top(rs: np.ndarray, k: int = 20) -> np.ndarray:
    return rs[:0] if len(rs) <= k else np.sort(rs)[:-k]


# --------------------------------------------------------------------------- nulls
def precondition(cell: dict, d: dict, kind: str) -> np.ndarray:
    side, look, ab = cell["side"], cell["look"], cell["ablate"]
    if kind == "N1":
        return np.ones(d["n"], dtype=bool)
    if kind == "N3":
        return (d["c"] > d["sma"]) if side == P.LONG else (d["c"] < d["sma"])
    if ab == "noM":
        return d["rib_up"] if side == P.LONG else d["rib_dn"]
    codes = [PHASE_CODE[p] for p in P.LOOK_PHASE[(look, side)]]
    return np.isin(d["phase"], codes)


def eligible(cell: dict, d: dict, period: str, kind: str) -> np.ndarray:
    lo, hi = PERIODS[period]
    m = d["warm"] & (d["ts"] >= ms(lo)) & (d["ts"] <= ms(hi, True)) & precondition(cell, d, kind)
    m[-2:] = False
    return np.flatnonzero(m)


def null_raw(cell: dict, sym: str, exit_mode: str, period: str, kind: str, n_sym: int,
             tag: str = "book") -> dict | None:
    if n_sym <= 0:
        return None
    d = feats(sym, cell["tf"], cell["variant"])
    el = eligible(cell, d, period, kind)
    if len(el) < 5:
        return None
    rng = rng_for(cell["id"], sym, exit_mode, period, kind, n_sym, tag)
    picks = rng.choice(el, size=N_NULL * n_sym, replace=True)
    res = run_exit(d, funding_cum(sym, cell["tf"]), picks, cell["side"], cell["look"], exit_mode)
    return {k: res[k].reshape(N_NULL, n_sym) for k in ("gross", "fund", "r_pct", "hold")}


def null_scores(raws: list[dict], fee: float) -> dict:
    if not raws:
        return {}
    g = np.concatenate([r["gross"] for r in raws], axis=1)
    fd = np.concatenate([r["fund"] for r in raws], axis=1)
    rp = np.concatenate([r["r_pct"] for r in raws], axis=1)
    hd = np.concatenate([r["hold"] for r in raws], axis=1)
    rs = (g - 2.0 * fee * 1e-4 - fd) / rp
    exps = np.nanmean(rs, axis=1)
    strips = np.array([strip_top(row[np.isfinite(row)]).mean() if np.isfinite(row).sum() > 21
                       else np.nan for row in rs])
    return {"exps": exps, "hit": float(np.nanmean(rs > 0)),
            "payoff": float(np.nanmean([payoff_of(r[np.isfinite(r)]) for r in rs])),
            "hold": float(np.nanmean(hd)), "rpct": float(np.nanmean(rp)),
            "strip": float(np.nanmean(strips)) if np.isfinite(strips).any() else np.nan,
            "bps": float(np.nanmean(g - 2 * fee * 1e-4 - fd) * 1e4)}


# --------------------------------------------------------------------------- G2g controls
@lru_cache(maxsize=None)
def control_signals(sym: str, tf: str, side: str, kind: str, n: int) -> np.ndarray:
    d = feats(sym, tf, "base")
    reg = (d["c"] > d["sma"]) if side == P.LONG else (d["c"] < d["sma"])
    if kind == "donch":
        nb = n * P.BARS_PER_DAY[tf]
        if side == P.LONG:
            lvl = pd.Series(d["h"]).rolling(nb).max().shift(1).to_numpy(float)
            raw = d["c"] > lvl
        else:
            lvl = pd.Series(d["lo"]).rolling(nb).min().shift(1).to_numpy(float)
            raw = d["c"] < lvl
    else:
        e = P.ema(d["c"], n)
        raw = ((d["lo"] <= e) & (d["c"] >= e)) if side == P.LONG else ((d["h"] >= e)
                                                                         & (d["c"] <= e))
    return np.flatnonzero(raw & reg & d["warm"])


@lru_cache(maxsize=None)
def control_book(sym: str, tf: str, side: str, look: str, kind: str, n: int) -> dict:
    d = feats(sym, tf, "base")
    res = compact(run_exit(d, funding_cum(sym, tf), control_signals(sym, tf, side, kind, n),
                           side, look, "E1"))
    return dedupe(res)[0]


# --------------------------------------------------------------------------- cell job
def sym_years(sym: str, tf: str, period: str) -> float:
    d = feats(sym, tf, "base")
    lo, hi = PERIODS[period]
    return float((d["warm"] & (d["ts"] >= ms(lo)) & (d["ts"] <= ms(hi, True))).sum()) \
        / BARS_PER_YEAR[tf]


def cell_job(cell: dict) -> list[dict]:
    t0 = time.time()
    syms = universe()
    tf, primary = cell["tf"], cell["primary"]
    exits = EXITS if primary else ("E1",)
    rows: list[dict] = []
    for exit_mode in exits:
        books, dropped = {}, 0
        for s in syms:
            books[s], dr = book_trades(cell, s, exit_mode)
            dropped += dr
        if primary and exit_mode == "E1":
            dump = [pd.DataFrame({**{k: books[s][k] for k in KEYS}, "sym": s})
                    for s in syms if len(books[s]["gross"])]
            if dump:
                TRADEDIR.mkdir(parents=True, exist_ok=True)
                pd.concat(dump, ignore_index=True).to_parquet(TRADEDIR / f"{cell['id']}.parquet",
                                                              index=False)
        plist = CORE + (EXTRA if (primary and exit_mode == "E1") else ())
        for period in plist:
            core = period in CORE
            sl = {s: slice_period(books[s], period) for s in syms}
            counts = {s: len(sl[s]["gross"]) for s in syms}
            kinds = ("N1", "N2", "N3") if core else ("N2",)
            raws = {k: {s: null_raw(cell, s, exit_mode, period, k, counts[s])
                        for s in syms if counts[s] > 0} for k in kinds}
            pools = (("ALL", syms), ("MAJORS", list(MAJORS))) if (core and primary) \
                else (("ALL", syms),)
            for pool_name, pool in pools:
                pool = [s for s in pool if counts.get(s, 0) > 0]
                if not pool:
                    continue
                allt = {k: np.concatenate([sl[s][k] for s in pool]) for k in KEYS}
                n_tot = len(allt["gross"])
                yrs = sum(sym_years(s, tf, period) for s in pool)
                days = allt["entry_ts"] // 86_400_000
                _, cnt = np.unique(days, return_counts=True)
                clustered = float((cnt[np.searchsorted(np.unique(days), days)] >= 3).mean())
                base = {**{k: cell[k] for k in ("id", "look", "side", "tf", "variant",
                                                "ablate", "primary")},
                        "exit": exit_mode, "pool": pool_name, "period": period,
                        "entry_variant": "next_open", "n_sym": len(pool),
                        "dropped_overlap": dropped, "trades_yr_per_sym": n_tot / max(yrs, 1e-9),
                        "hold_bars": float(allt["hold"].mean()),
                        "exit_sl": float((allt["reason"] == 0).mean()),
                        "exit_tp": float((allt["reason"] == 1).mean()),
                        "exit_cap": float((allt["reason"] == 2).mean()),
                        "exit_inval": float((allt["reason"] == 4).mean()),
                        "clustered3": clustered}
                nl = {k: [raws[k][s] for s in pool if raws[k].get(s) is not None] for k in kinds}
                fee_list = FEES if (core and primary) else (FEE,)
                for fee in fee_list:
                    rs = r_net(allt, fee)
                    row = dict(base)
                    row.update({"fee_bps": fee, "funding": 1,
                                "mean_bps": float((allt["gross"] - 2 * fee * 1e-4
                                                   - allt["fund"]).mean() * 1e4),
                                "strip_expR": float(strip_top(rs).mean()) if len(rs) > 20
                                else np.nan, **stats(rs)})
                    if fee == FEE and core:
                        row["expR_nofund"] = float(r_net(allt, fee, funding=False).mean())
                        row["fund_bps"] = float(allt["fund"].mean() * 1e4)
                        row["expR_gross"] = float(r_net(allt, 0.0, funding=False).mean())
                        row["book_rpct"] = float(allt["r_pct"].mean())
                        rb = rng_for(cell["id"], exit_mode, period, pool_name, "boot")
                        bi = rb.integers(0, n_tot, size=(N_BOOT, n_tot))
                        boot = rs[bi].mean(axis=1)
                        row["boot_lo"], row["boot_hi"] = (float(np.percentile(boot, 2.5)),
                                                          float(np.percentile(boot, 97.5)))
                        owner = np.concatenate([[s] * counts[s] for s in pool])
                        pos = {s: np.flatnonzero(owner == s) for s in pool}
                        cb = []
                        for _ in range(N_BOOT // 4):
                            pick = rb.choice(np.array(pool), size=len(pool), replace=True)
                            cb.append(rs[np.concatenate([pos[q] for q in pick])].mean())
                        row["cboot_lo"], row["cboot_hi"] = (float(np.percentile(cb, 2.5)),
                                                            float(np.percentile(cb, 97.5)))
                        if primary:
                            per = {s: r_net(sl[s], fee) for s in pool}
                            row["sym_pos_share"] = float(np.mean([per[s].mean() > 0
                                                                  for s in pool]))
                    for kind in kinds:
                        sc = null_scores(nl[kind], fee)
                        if not sc:
                            continue
                        mu = float(np.nanmean(sc["exps"]))
                        row[f"{kind}_expR"] = mu
                        row[f"{kind}_lift"] = row["expR"] - mu
                        row[f"{kind}_pct"] = float(np.nanmean(sc["exps"] <= row["expR"]))
                        if fee == FEE and core:
                            row[f"{kind}_hit"], row[f"{kind}_payoff"] = sc["hit"], sc["payoff"]
                            row[f"{kind}_hold"], row[f"{kind}_bps"] = sc["hold"], sc["bps"]
                            row[f"{kind}_rpct"], row[f"{kind}_strip"] = sc["rpct"], sc["strip"]
                            row[f"{kind}_lift_lo"] = row["boot_lo"] - mu
                            row[f"{kind}_lift_hi"] = row["boot_hi"] - mu
                            row[f"{kind}_clift_lo"] = row["cboot_lo"] - mu
                            row[f"{kind}_clift_hi"] = row["cboot_hi"] - mu
                        if fee == 0.0 and core:
                            gsc = null_scores(nl[kind], 0.0)
                            rs0 = r_net(allt, 0.0, funding=False)
                            g0 = np.concatenate([r["gross"] for r in nl[kind]], axis=1) \
                                / np.concatenate([r["r_pct"] for r in nl[kind]], axis=1)
                            row[f"{kind}_lift_gross"] = float(rs0.mean() - np.nanmean(
                                np.nanmean(g0, axis=1)))
                            row[f"{kind}_expR_gross0"] = float(np.nanmean(gsc["exps"]))
                    rows.append(row)
        if primary and exit_mode == "E1":       # 7i entry bracket
            for em in ENTRIES[1:]:
                bb = {s: book_trades(cell, s, exit_mode, em)[0] for s in syms}
                for period in CORE:
                    parts = [r_net(slice_period(bb[s], period), FEE) for s in syms]
                    parts = [q for q in parts if len(q)]
                    if parts:
                        rows.append({**{k: cell[k] for k in ("id", "look", "side", "tf",
                                                             "variant", "ablate", "primary")},
                                     "exit": exit_mode, "pool": "ALL", "period": period,
                                     "fee_bps": FEE, "funding": 1, "entry_variant": em,
                                     **stats(np.concatenate(parts))})
            # G2g price-only controls, count-matched on FULL (E1, vs N3)
            full_n = sum(len(slice_period(books[s], "FULL")["gross"]) for s in syms)
            for kind, grid in (("donch", DONCH_DAYS), ("emapb", EMA_PB)):
                best, bestn = None, None
                for nn in grid:
                    cnt = sum(len(slice_period(control_book(s, tf, cell["side"], cell["look"],
                                                            kind, nn), "FULL")["gross"])
                              for s in syms)
                    if best is None or abs(cnt - full_n) < abs(best - full_n):
                        best, bestn = cnt, nn
                for period in CORE:
                    parts, dcnt = [], {}
                    for s in syms:
                        db = slice_period(control_book(s, tf, cell["side"], cell["look"], kind,
                                                       bestn), period)
                        dcnt[s] = len(db["gross"])
                        if dcnt[s]:
                            parts.append(db)
                    if not parts:
                        continue
                    dall = {k: np.concatenate([q[k] for q in parts]) for k in KEYS}
                    rs = r_net(dall, FEE)
                    draws = [null_raw(cell, s, exit_mode, period, "N3", dcnt[s], kind)
                             for s in syms if dcnt[s] > 0]
                    sc = null_scores([q for q in draws if q is not None], FEE)
                    mu = float(np.nanmean(sc["exps"])) if sc else np.nan
                    rows.append({**{k: cell[k] for k in ("id", "look", "side", "tf", "variant",
                                                         "ablate", "primary")},
                                 "exit": exit_mode, "pool": "ALL", "period": period,
                                 "fee_bps": FEE, "funding": 1, "entry_variant": f"CTRL_{kind}",
                                 "ctrl_n": bestn, "match_book_n": full_n, "match_ctrl_n": best,
                                 "N3_expR": mu, "N3_lift": (rs.mean() - mu) if sc else np.nan,
                                 "hold_bars": float(dall["hold"].mean()), **stats(rs)})
    print(f"[cell] {cell['id']}: {len(rows)} rows in {time.time() - t0:.1f}s", flush=True)
    return rows


def cells() -> list[dict]:
    out = []

    def add(look, side, tf, variant="base", ablate=None, primary=False):
        cid = f"{look}_{side[0]}_{tf}_{variant}" + (f"_{ablate}" if ablate else "")
        out.append({"id": cid, "look": look, "side": side, "tf": tf, "variant": variant,
                    "ablate": ablate, "primary": primary})

    for look in LOOKS:
        for side in SIDES:
            for tf in TFS:
                add(look, side, tf, primary=True)
    for side in SIDES:
        for tf in TFS:
            for ab in P.ABLATIONS + P.ADD_ONE:
                add("L1", side, tf, ablate=ab)
    for look in LOOKS:
        for side in SIDES:
            for tf in TFS:
                add(look, side, tf, variant="nofilt")
    for v in P.PARAM_ALTS:
        for side in SIDES:
            for tf in TFS:
                add("L1", side, tf, variant=v)
    return out


# --------------------------------------------------------------------------- summary
def phase_summary(infos: list[dict]) -> dict:
    occ = pd.Series(dtype=float)
    ov = {"Markup_in_SMAup": [0, 0], "Markdown_in_SMAdown": [0, 0], "SMAup_in_Markup": [0, 0],
          "SMAdown_in_Markdown": [0, 0]}
    for inf in infos:
        ph = np.array(inf["phase_1d"])
        up = np.array(inf["sma_up_1d"])
        occ = occ.add(pd.Series(ph).value_counts(), fill_value=0)
        ov["Markup_in_SMAup"][0] += int(((ph == "Markup") & up).sum())
        ov["Markup_in_SMAup"][1] += int((ph == "Markup").sum())
        ov["Markdown_in_SMAdown"][0] += int(((ph == "Markdown") & ~up).sum())
        ov["Markdown_in_SMAdown"][1] += int((ph == "Markdown").sum())
        ov["SMAup_in_Markup"][0] += int(((ph == "Markup") & up).sum())
        ov["SMAup_in_Markup"][1] += int(up.sum())
        ov["SMAdown_in_Markdown"][0] += int(((ph == "Markdown") & ~up).sum())
        ov["SMAdown_in_Markdown"][1] += int((~up).sum())
    return {"occupancy": (occ / occ.sum()).round(4).to_dict(),
            "overlap": {k: (v[0] / v[1] if v[1] else np.nan) for k, v in ov.items()}}


def main() -> None:
    t0 = time.time()
    syms = universe()
    print(f"universe {len(syms)} symbols; variants {VARIANTS}", flush=True)
    with ProcessPoolExecutor(max_workers=10) as ex:
        infos = list(ex.map(stage_a, syms))
    (HERE / "scratch" / "phase_summary.json").write_text(json.dumps(phase_summary(infos),
                                                                    indent=1))
    print(f"stage A done in {time.time() - t0:.0f}s", flush=True)
    cl = cells()
    print(f"{len(cl)} cells ({sum(c['primary'] for c in cl)} primary)", flush=True)
    rows: list[dict] = []
    with ProcessPoolExecutor(max_workers=10) as ex:
        for r in ex.map(cell_job, cl):
            rows += r
    pd.DataFrame(rows).to_csv(HERE / "results.csv", index=False)
    print(f"wrote results.csv rows={len(rows)} in {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
