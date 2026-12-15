"""SMC protected low → fib 0.71 trên cổ phiếu VN + Mỹ. Chạy đúng PREREG-STOCKS.md.

Máy setup = run.py (giữ nguyên định nghĩa). Thêm ma sát: phiên không giao dịch, T+ settlement, giá sàn (VN).
"""
from __future__ import annotations

import glob
import json
import multiprocessing as mp
import sys
import zlib
from pathlib import Path

import numpy as np
import pandas as pd


class _SerialPool:
    """Windows/không có fork: chạy tuần tự (worker cần biến global đã nạp sẵn)."""
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def map(self, f, it, chunksize=None): return list(map(f, it))


def _pool(n):
    return mp.get_context("fork").Pool(n) if "fork" in mp.get_all_start_methods() else _SerialPool()


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "research/vn-graveyard-transfer-2026-09"))
import run as C  # noqa: E402  (swings, cboot, hằng số máy setup)
import vn_store  # noqa: E402

BASE = C.BASE
T2_DATE = pd.Timestamp("2022-08-29")
US_SYMS = ["AAPL", "AMZN", "GOOGL", "JNJ", "JPM", "META", "MSFT", "NVDA", "QQQ", "SPY", "TSLA", "V", "WMT", "XOM"]

MARKETS = {
    "VN": dict(test_from=2018, cost=(15e-4, 25e-4), sides=(1,)),
    "U-D": dict(tf="1d", test_from=2022, cost=(2e-4, 2e-4), sides=(1, -1)),
    "U-H": dict(tf="1h", test_from=2025, cost=(2e-4, 2e-4), sides=(1, -1)),
}
CONFIGS = {
    "vn": ("VN", 3, BASE),
    "vn_nosweep": ("VN", 3, {**BASE, "mode": "nosweep"}),
    "vn_ob_off": ("VN", 3, {**BASE, "ob": False}),
    "vn_k5": ("VN", 5, BASE),
    "vn_nosweep_k5": ("VN", 5, {**BASE, "mode": "nosweep"}),
    "us_d": ("U-D", 3, BASE),
    "us_d_nosweep": ("U-D", 3, {**BASE, "mode": "nosweep"}),
    "us_h": ("U-H", 5, BASE),
    "us_h_nosweep": ("U-H", 5, {**BASE, "mode": "nosweep"}),
}
DATA: dict[str, dict[str, pd.DataFrame]] = {}


# ----------------------------------------------------------------------------- data
def vn_frames() -> tuple[dict[str, pd.DataFrame], set]:
    p = vn_store.build_and_cache(str(HERE / "scratch" / "vn_panel"))
    out = {}
    turn_med = p["turnover"].shift(1).rolling(20, min_periods=10).median()
    for s in p["close"].columns:
        c = p["close"][s]
        fv, lv = c.first_valid_index(), c.last_valid_index()
        if fv is None:
            continue
        sl = slice(fv, lv)
        d = pd.DataFrame({"open": p["open"][s][sl], "high": p["high"][s][sl], "low": p["low"][s][sl],
                          "close": c[sl]})
        traded = p["traded"][s][sl].values & d.notna().all(1).values
        d = d.ffill()
        d["traded"] = traded
        d["lim_dn"] = p["lim_dn"][s][sl].fillna(False).values.astype(bool)
        d["elig"] = ((turn_med[s][sl] >= 1e9) & (d.close >= 1000)).values
        if len(d) < 300:
            continue
        out[s] = d
    m = pd.read_csv(ROOT / "data_store/stock_vn/_meta/index_membership.csv")
    vn30 = set(m[m["index"] == "VN30"].symbol)
    snap = ROOT / "data_store/stock_vn/_meta/index_membership_snapshots.csv"
    if snap.exists():
        sn = pd.read_csv(snap)
        col = "symbol" if "symbol" in sn.columns else None
        if col and "index" in sn.columns:
            vn30 |= set(sn[sn["index"] == "VN30"][col])
    return out, vn30


def us_frames(tf: str) -> dict[str, pd.DataFrame]:
    out = {}
    for s in US_SYMS:
        fs = sorted(glob.glob(str(ROOT / f"data_store/stock/{s}/{tf}/*.parquet")))
        if not fs:
            continue
        d = pd.concat(pd.read_parquet(f) for f in fs).drop_duplicates("ts").sort_values("ts")
        d.index = pd.to_datetime(d.ts, unit="ms")
        d = d[["open", "high", "low", "close"]].astype(float)
        d["traded"] = True
        d["lim_dn"] = False
        d["elig"] = True
        out[s] = d
    return out


# ----------------------------------------------------------------------------- engine
def arrays(d: pd.DataFrame, side: int):
    if side == 1:
        return d.open.values, d.high.values, d.low.values, d.close.values
    return -d.open.values, -d.low.values, -d.high.values, -d.close.values


def lock_arr(d: pd.DataFrame, market: str) -> np.ndarray:
    if market != "VN":
        return np.ones(len(d), dtype=int)
    return np.where(d.index < T2_DATE, 3, 2)


def exit_g(op, hi, lo, cl, blocked, a, sl, tp, n):
    """Thoát từ bar a (phiên bán được đầu tiên); bỏ qua phiên blocked; SL ưu tiên; gap → open."""
    b = min(a + C.HOLD_MAX, n)
    if a >= n:
        return n - 1, cl[n - 1], "end"
    ok = ~blocked[a:b]
    hs = (lo[a:b] <= sl) & ok
    ht = (hi[a:b] >= tp) & ok
    any_ = hs | ht
    if not any_.any():
        return b - 1, cl[b - 1], "time"
    j = int(np.argmax(any_))
    u = a + j
    if hs[j]:
        return u, min(op[u], sl), "sl"
    return u, max(op[u], tp), "tp"


def find_trades(d, side, k, cfg, market):
    op, hi, lo, cl = arrays(d, side)
    traded, elig = d.traded.values, d.elig.values
    blocked = ~traded | (d.lim_dn.values if side == 1 else np.zeros(len(d), bool))
    lock = lock_arr(d, market)
    vn = market == "VN"
    n = len(cl)
    sli = C.swings(lo, k, "low")
    shi = C.swings(hi, k, "high")
    cand = []
    for m in range(1, len(sli)):
        p = sli[m]
        P = lo[p]
        prev = lo[sli[m - 1]]
        if cfg["mode"] == "sweep" and not P < prev:
            continue
        if cfg["mode"] == "nosweep" and not P >= prev:
            continue
        hb = shi[shi < p]
        if len(hb) == 0:
            continue
        last_high = hi[hb[-1]]
        b = None
        for t in range(p + 1, min(p + 1 + C.BOS_MAX, n)):
            if lo[t] < P:
                break
            if cl[t] > last_high:
                b = t
                break
        if b is None:
            continue
        sl = P - C.SL_BUF * abs(P)
        for h in shi[shi > b]:
            t0 = h + k
            if t0 + 1 >= n:
                break
            if lo[p + 1:t0 + 1].min() < P:
                break
            H = hi[h]
            if H < hi[p + 1:t0 + 1].max():
                continue
            E = H - cfg["fib"] * (H - P)
            if cfg["U"]:
                us = sli[(sli > p) & (sli < h)]
                U = None
                for ui in us[::-1]:
                    j = np.searchsorted(sli, ui)
                    if lo[ui] > P and j > 0 and lo[ui] > lo[sli[j - 1]]:
                        U = lo[ui]
                        break
                if U is None or not U > E:
                    continue
            if cfg["ob"]:
                ok = False
                for j in range(p + 1, h):
                    if cl[j] < op[j] and lo[j] <= E <= hi[j] and cl[j + 1:min(j + 4, n)].max() > hi[j]:
                        ok = True
                        break
                if not ok:
                    continue
            if not elig[t0]:
                continue
            if lo[h + 1:t0 + 1].min() <= E:
                continue
            filled = None
            for t in range(t0 + 1, min(t0 + 1 + C.WAIT_MAX, n)):
                if hi[t] > H:
                    break
                if traded[t] and lo[t] < E:
                    filled = t
                    break
            if filled is None:
                continue
            t = filled
            entry = min(op[t], E)
            if not vn and lo[t] <= sl:
                xt, xp, why = t, min(op[t], sl), "sl"
            else:
                xt, xp, why = exit_g(op, hi, lo, cl, blocked, t + lock[t], sl, H, n)
            cand.append(dict(t=t, xt=xt, entry=entry, xp=xp, why=why,
                             risk=(entry - sl) / abs(entry), tpf=(H - entry) / abs(entry)))
    cand.sort(key=lambda r: r["t"])
    out, busy = [], -1
    for r in cand:
        if r["t"] <= busy:
            continue
        out.append(r)
        busy = r["xt"]
    return out


def null_draws(d, side, trades, market, rng):
    op, hi, lo, cl = arrays(d, side)
    blocked = ~d.traded.values | (d.lim_dn.values if side == 1 else np.zeros(len(d), bool))
    lock = lock_arr(d, market)
    n = len(cl)
    sma = d.close.rolling(200).mean().values
    above = d.close.values > sma
    yr = d.index.year.values
    okb = ~np.isnan(sma) & d.traded.values & d.elig.values
    okb[-2:] = False
    cb, cs = MARKETS[market]["cost"]
    res = []
    for r in trades:
        t = r["t"]
        pool = np.flatnonzero(okb & (yr == yr[t]) & (above == above[t]))
        if len(pool) == 0:
            res.append(np.nan)
            continue
        nb = rng.choice(pool, size=min(C.K_NULL, len(pool)), replace=False)
        vals = []
        for s in nb:
            e = cl[s]
            sl = e - r["risk"] * abs(e)
            tp = e + r["tpf"] * abs(e)
            xt, xp, why = exit_g(op, hi, lo, cl, blocked, s + lock[s], sl, tp, n)
            vals.append(((xp - e) / abs(e) - cb - cs) / r["risk"])
        res.append(float(np.mean(vals)))
    return res


def run_sym(args):
    cname, sym = args
    market, k, cfg = CONFIGS[cname]
    d = DATA[market][sym]
    rng = np.random.default_rng(zlib.crc32(f"{cname}|{sym}".encode()))
    cb, cs = MARKETS[market]["cost"]
    rows = []
    for side in MARKETS[market]["sides"]:
        trades = find_trades(d, side, k, cfg, market)
        nulls = null_draws(d, side, trades, market, rng)
        for r, nl in zip(trades, nulls):
            g = (r["xp"] - r["entry"]) / abs(r["entry"])
            rows.append(dict(cfg=cname, market=market, k=k, sym=sym, side="LONG" if side == 1 else "SHORT",
                             t=d.index[r["t"]], year=d.index[r["t"]].year, why=r["why"],
                             risk_pct=r["risk"] * 100, rr=r["tpf"] / r["risk"], hold=r["xt"] - r["t"],
                             gross_R=g / r["risk"], R=(g - cb - cs) / r["risk"], null=nl))
    return rows


# ----------------------------------------------------------------------------- report
def summarize(T: pd.DataFrame, majors: dict) -> pd.DataFrame:
    out = []
    T = T.assign(lift=T.R - T.null, day=T.t.dt.floor("D"))
    for (c, side), g in T.groupby(["cfg", "side"]):
        mk = g.market.iloc[0]
        tf = MARKETS[mk]["test_from"]
        maj = majors[mk]
        for per, gp in (("FULL", g), ("TRAIN", g[g.year < tf]), ("TEST", g[g.year >= tf])):
            for grp, gg in (("ALL", gp), ("MAJ", gp[gp.sym.isin(maj)]), ("ALT", gp[~gp.sym.isin(maj)])):
                if len(gg) == 0:
                    continue
                rlo, rhi = C.cboot(gg.R.values, gg.sym.values)
                llo, lhi = C.cboot(gg.lift.values, gg.sym.values)
                dlo, dhi = C.cboot(gg.lift.values, gg.day.values)
                out.append(dict(cfg=c, side=side, period=per, grp=grp, n=len(gg), nsym=gg.sym.nunique(),
                                hit=(gg.why == "tp").mean(), rr=gg.rr.median(), risk_pct=gg.risk_pct.median(),
                                gross_R=gg.gross_R.mean(), R=gg.R.mean(), R_lo=rlo, R_hi=rhi,
                                null=gg.null.mean(), lift=gg.lift.mean(), lift_lo=llo, lift_hi=lhi,
                                lift_dlo=dlo, lift_dhi=dhi, hold=gg.hold.median()))
    return pd.DataFrame(out)


def main() -> None:
    (HERE / "scratch").mkdir(exist_ok=True)
    names = sys.argv[1:] or list(CONFIGS)
    vn, vn30 = vn_frames()
    DATA["VN"] = vn
    DATA["U-D"] = us_frames("1d")
    DATA["U-H"] = us_frames("1h")
    majors = {"VN": vn30, "U-D": {"SPY", "QQQ"}, "U-H": {"SPY", "QQQ"}}
    print(f"VN symbols {len(vn)} · VN30-ever {len(vn30)} · US-D {len(DATA['U-D'])} · US-H {len(DATA['U-H'])}",
          flush=True)
    rows = []
    with _pool(10) as pool:
        for cname in names:
            mk = CONFIGS[cname][0]
            rr = pool.map(run_sym, [(cname, s) for s in DATA[mk]], chunksize=8)
            got = [x for r in rr for x in r]
            rows += got
            print(cname, len(got), flush=True)
    T = pd.DataFrame(rows)
    T.to_parquet(HERE / "scratch" / "trades_stocks.parquet")
    S = summarize(T, majors)
    S.round(4).to_csv(HERE / "results_stocks.csv", index=False)
    refs = {"vn": "vn_nosweep", "vn_k5": "vn_nosweep_k5", "us_d": "us_d_nosweep", "us_h": "us_h_nosweep"}
    V = {f"{c} {s}": C.verdict(S, c, s, ref) for c, ref in refs.items() for s in ("LONG", "SHORT")
         if c in names and ((S.cfg == c) & (S.side == s)).any()}
    json.dump(V, open(HERE / "verdict_stocks.json", "w"), indent=1, ensure_ascii=False, default=str)
    print(json.dumps(V, indent=1, ensure_ascii=False, default=str))
    cols = ["cfg", "side", "period", "n", "nsym", "hit", "rr", "risk_pct", "gross_R", "R", "R_lo", "R_hi", "null",
            "lift", "lift_lo", "lift_hi", "lift_dlo", "lift_dhi", "hold"]
    print(S[S.grp == "ALL"][cols].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
