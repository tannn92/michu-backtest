"""SMC protected low → fib 0.71 + OB → buy limit. Chạy đúng PREREG.md (sha trong PREREG.sha256).

SHORT = mirror giá (high' = −low …), cùng một máy LONG.
"""
from __future__ import annotations

import json
import zlib
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as swv

HERE = Path(__file__).resolve().parent
R = HERE.parent
D9 = R / "prism-2026-09" / "scratch"
D1H = R / "prism-1h-2026-10" / "scratch"
MAJORS = {"BTC", "ETH", "SOL", "XRP"}
START = pd.Timestamp("2020-01-01")
FRAMES = {
    "F-4": dict(tf="4h", root=D9, end="2026-08-31", k=5),
    "F-D": dict(tf="1d", root=D9, end="2026-08-31", k=3),
    "F-H": dict(tf="1h", root=D1H, end="2026-10-17", k=5),
}
BOS_MAX, WAIT_MAX, HOLD_MAX = 100, 100, 300
SL_BUF = 0.001
K_NULL, B = 50, 2000
TAKER, MAKER = 5e-4, 1.5e-4

BASE = dict(fib=0.71, mode="sweep", ob=True, U=True, fill="through")
# (frame, k, side, overrides) — tên cấu hình
CONFIGS = {
    "primary": ("F-4", 5, BASE),
    "nosweep": ("F-4", 5, {**BASE, "mode": "nosweep"}),
    "fib0.5": ("F-4", 5, {**BASE, "fib": 0.5}),
    "fib0.618": ("F-4", 5, {**BASE, "fib": 0.618}),
    "fib0.79": ("F-4", 5, {**BASE, "fib": 0.79}),
    "ob_off": ("F-4", 5, {**BASE, "ob": False}),
    "U_off": ("F-4", 5, {**BASE, "U": False}),
    "touch": ("F-4", 5, {**BASE, "fill": "touch"}),
    "k3": ("F-4", 3, BASE),
    "k8": ("F-4", 8, BASE),
    "nosweep_k3": ("F-4", 3, {**BASE, "mode": "nosweep"}),
    "nosweep_k8": ("F-4", 8, {**BASE, "mode": "nosweep"}),
    "F-D": ("F-D", 3, BASE),
    "F-D_nosweep": ("F-D", 3, {**BASE, "mode": "nosweep"}),
    "F-H": ("F-H", 5, BASE),
    "F-H_nosweep": ("F-H", 5, {**BASE, "mode": "nosweep"}),
}


def universe(fr: dict) -> list[str]:
    if fr["root"] == D9:
        return [s for s, _ in json.load(open(D9 / "universe.json"))]
    return sorted(p.name.split("_")[0] for p in (D1H / "klines").glob("*_1h.parquet"))


def load(sym: str, fr: dict) -> pd.DataFrame | None:
    p = fr["root"] / "klines" / f"{sym}_{fr['tf']}.parquet"
    if not p.exists():
        return None
    d = pd.read_parquet(p)
    d.index = pd.to_datetime(d.ts, unit="ms")
    d = d[(d.index >= START) & (d.index <= pd.Timestamp(fr["end"]) + pd.Timedelta(days=1))]
    if len(d) < 400:
        return None
    f = fr["root"] / "funding" / f"{sym}.parquet"
    fc = np.zeros(len(d))
    if f.exists():
        fu = pd.read_parquet(f)
        fu.index = pd.to_datetime(fu.ts, unit="ms")
        s = fu.rate.groupby(fu.index.floor("h")).sum()
        bar_close = d.index + (d.index[1] - d.index[0])
        cum = s.cumsum()
        fc = np.nan_to_num(cum.reindex(cum.index.union(bar_close)).ffill().reindex(bar_close).values)
    return d.assign(fcum=fc)


def swings(x: np.ndarray, k: int, kind: str) -> np.ndarray:
    w = swv(x, 2 * k + 1)
    ext = w.max(1) if kind == "high" else w.min(1)
    c = x[k:len(x) - k]
    uniq = (w == ext[:, None]).sum(1) == 1
    return np.flatnonzero((c == ext) & uniq) + k


def exit_path(op, hi, lo, cl, t, sl, tp, n):
    """Thoát từ bar t+1: SL ưu tiên khi cùng bar, gap → open, time-stop HOLD_MAX → close."""
    a, b = t + 1, min(t + 1 + HOLD_MAX, n)
    if a >= n:
        return t, cl[t], "end"
    hs = lo[a:b] <= sl
    ht = hi[a:b] >= tp
    any_ = hs | ht
    if not any_.any():
        return b - 1, cl[b - 1], "time"
    j = int(np.argmax(any_))
    u = a + j
    if hs[j]:
        return u, min(op[u], sl), "sl"
    return u, max(op[u], tp), "tp"


def find_trades(d: pd.DataFrame, side: int, k: int, cfg: dict) -> tuple[list[dict], dict]:
    if side == 1:
        op, hi, lo, cl = d.open.values, d.high.values, d.low.values, d.close.values
    else:
        op, hi, lo, cl = -d.open.values, -d.low.values, -d.high.values, -d.close.values
    n = len(cl)
    sli = swings(lo, k, "low")
    shi = swings(hi, k, "high")
    cnt = dict(P=0, bos=0, setups=0, precross=0, nofill=0, fills=0)
    cand = []
    for m in range(1, len(sli)):
        p = sli[m]
        P = lo[p]
        prev = lo[sli[m - 1]]
        if cfg["mode"] == "sweep" and not P < prev:
            continue
        if cfg["mode"] == "nosweep" and not P >= prev:
            continue
        hs_before = shi[shi < p]
        if len(hs_before) == 0:
            continue
        last_high = hi[hs_before[-1]]
        cnt["P"] += 1
        b = None
        for t in range(p + 1, min(p + 1 + BOS_MAX, n)):
            if lo[t] < P:
                break
            if cl[t] > last_high:
                b = t
                break
        if b is None:
            continue
        cnt["bos"] += 1
        sl = P - SL_BUF * abs(P)
        for h in shi[shi > b]:
            t0 = h + k
            if t0 + 1 >= n:
                break
            if lo[p + 1:t0 + 1].min() < P:
                break  # protected low thủng
            H = hi[h]
            if H < hi[p + 1:t0 + 1].max():
                continue  # không phải đỉnh cao nhất kể từ P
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
            cnt["setups"] += 1
            if lo[h + 1:t0 + 1].min() <= E:
                cnt["precross"] += 1
                continue
            filled = None
            for t in range(t0 + 1, min(t0 + 1 + WAIT_MAX, n)):
                if hi[t] > H:
                    break
                hit = lo[t] < E if cfg["fill"] == "through" else lo[t] <= E
                if hit:
                    filled = t
                    break
            if filled is None:
                cnt["nofill"] += 1
                continue
            t = filled
            entry = min(op[t], E)
            if lo[t] <= sl:
                xt, xp, why = t, min(op[t], sl) if op[t] < sl else sl, "sl"
            else:
                xt, xp, why = exit_path(op, hi, lo, cl, t, sl, H, n)
            cand.append(dict(t=t, xt=xt, entry=entry, xp=xp, why=why, sl=sl, tp=H, P=P, E=E,
                             risk=(entry - sl) / abs(entry), tpf=(H - entry) / abs(entry)))
    # một vị thế mỗi lúc
    cand.sort(key=lambda r: r["t"])
    out, busy = [], -1
    for r in cand:
        if r["t"] <= busy:
            continue
        out.append(r)
        busy = r["xt"]
    cnt["fills"] = len(out)
    cnt["overlap_skip"] = len(cand) - len(out)
    return out, cnt


def net_R(gross, risk, why, fund):
    fee_t = 2 * TAKER
    fee_m = MAKER + np.where(why == "tp", MAKER, TAKER)
    return (gross - fee_t - fund) / risk, (gross - fee_m - fund) / risk


def null_draws(d, side, trades, rng):
    if side == 1:
        op, hi, lo, cl = d.open.values, d.high.values, d.low.values, d.close.values
    else:
        op, hi, lo, cl = -d.open.values, -d.low.values, -d.high.values, -d.close.values
    n = len(cl)
    f = d.fcum.values
    sma = d.close.rolling(200).mean().values
    above = d.close.values > sma
    yr = d.index.year.values
    okb = ~np.isnan(sma)
    okb[-2:] = False
    res = []
    for r in trades:
        t = r["t"]
        pool = np.flatnonzero(okb & (yr == yr[t]) & (above == above[t]))
        if len(pool) == 0:
            res.append((np.nan, np.nan))
            continue
        nb = rng.choice(pool, size=min(K_NULL, len(pool)), replace=False)
        Rt, Rm = [], []
        for s in nb:
            e = cl[s]
            sl = e - r["risk"] * abs(e)
            tp = e + r["tpf"] * abs(e)
            xt, xp, why = exit_path(op, hi, lo, cl, s, sl, tp, n)
            g = (xp - e) / abs(e)
            fund = side * (f[xt] - f[s])
            a, b = net_R(g, r["risk"], np.array(why), fund)
            Rt.append(float(a))
            Rm.append(float(b))
        res.append((np.mean(Rt), np.mean(Rm)))
    return res


def run_sym(args):
    cname, sym = args
    frame, k, cfg = CONFIGS[cname]
    fr = FRAMES[frame]
    d = load(sym, fr)
    if d is None:
        return [], {}
    rng = np.random.default_rng(zlib.crc32(f"{cname}|{sym}".encode()))
    rows, cnts = [], {}
    f = d.fcum.values
    for side in (1, -1):
        trades, cnt = find_trades(d, side, k, cfg)
        cnts[side] = cnt
        nulls = null_draws(d, side, trades, rng)
        for r, (nt, nm) in zip(trades, nulls):
            g = (r["xp"] - r["entry"]) / abs(r["entry"])
            fund = side * (f[r["xt"]] - f[r["t"]])
            Rt, Rm = net_R(g, r["risk"], np.array(r["why"]), fund)
            rows.append(dict(cfg=cname, frame=frame, k=k, sym=sym, side="LONG" if side == 1 else "SHORT",
                             t=d.index[r["t"]], xt=d.index[r["xt"]], year=d.index[r["t"]].year,
                             why=r["why"], risk_pct=r["risk"] * 100, rr=r["tpf"] / r["risk"],
                             hold=r["xt"] - r["t"], gross_R=g / r["risk"], R=float(Rt), R_m=float(Rm),
                             null=nt, null_m=nm))
    return rows, cnts


def cboot(v: np.ndarray, groups: np.ndarray, seed: int = 0) -> tuple[float, float]:
    df = pd.DataFrame({"v": v, "g": groups}).dropna()
    if df.g.nunique() < 2:
        return np.nan, np.nan
    g = df.groupby("g")["v"].agg(["sum", "count"])
    s, c = g["sum"].values, g["count"].values
    rng = np.random.default_rng(seed)
    k = rng.integers(0, len(s), size=(B, len(s)))
    m = s[k].sum(1) / c[k].sum(1)
    return float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def summarize(T: pd.DataFrame) -> pd.DataFrame:
    out = []
    T = T.assign(lift=T.R - T.null, lift_m=T.R_m - T.null_m, day=T.t.dt.floor("D"))
    for (c, side), g in T.groupby(["cfg", "side"]):
        for per, gp in (("FULL", g), ("TRAIN", g[g.year <= 2023]), ("TEST", g[g.year >= 2024])):
            for grp, gg in (("ALL", gp), ("MAJ", gp[gp.sym.isin(MAJORS)]), ("ALT", gp[~gp.sym.isin(MAJORS)])):
                if len(gg) == 0:
                    continue
                rlo, rhi = cboot(gg.R.values, gg.sym.values)
                llo, lhi = cboot(gg.lift.values, gg.sym.values)
                dlo, dhi = cboot(gg.lift.values, gg.day.values)
                out.append(dict(cfg=c, side=side, period=per, grp=grp, n=len(gg), nsym=gg.sym.nunique(),
                                hit=(gg.why == "tp").mean(), rr=gg.rr.median(), risk_pct=gg.risk_pct.median(),
                                gross_R=gg.gross_R.mean(), R=gg.R.mean(), R_lo=rlo, R_hi=rhi,
                                R_maker=gg.R_m.mean(), null=gg.null.mean(), lift=gg.lift.mean(),
                                lift_lo=llo, lift_hi=lhi, lift_dlo=dlo, lift_dhi=dhi,
                                lift_maker=gg.lift_m.mean(), hold=gg.hold.median()))
    return pd.DataFrame(out)


def verdict(S: pd.DataFrame, cfg: str, side: str, ref: str) -> dict:
    q = S[(S.cfg == cfg) & (S.side == side)]

    def row(per, grp):
        x = q[(q.period == per) & (q.grp == grp)]
        return x.iloc[0] if len(x) else None

    f, t = row("FULL", "ALL"), row("TEST", "ALL")
    mj, al = row("FULL", "MAJ"), row("FULL", "ALT")
    if f is None or f.n < 100 or t is None or t.n < 30:
        return dict(verdict="PARKED (n-blocked)", n=None if f is None else int(f.n))
    r = S[(S.cfg == ref) & (S.side == side) & (S.period == "FULL") & (S.grp == "ALL")]
    lift_sweep = float(f.R - r.iloc[0].R) if len(r) else np.nan
    c1 = f.R > 0 and f.R_lo > 0
    c2 = f.lift_lo > 0
    c3 = t.R > 0 and t.lift > 0
    c4 = True if mj is None or mj.n < 20 or al is None else np.sign(mj.R) == np.sign(al.R)
    c5 = lift_sweep > 0
    if c1 and c2 and c3 and c4 and c5:
        v = "PASS"
    elif c1 and c2 and c3 and c4:
        v = "KILL-4 (redundant)"
    elif f.lift_lo <= 0 or t.lift <= 0:
        v = "KILL"
    else:
        v = "INCONCLUSIVE"
    return dict(verdict=v, n=int(f.n), R=round(float(f.R), 3), lift_rand=round(float(f.lift), 3),
                lift_rand_ci=[round(float(f.lift_lo), 3), round(float(f.lift_hi), 3)],
                test_R=round(float(t.R), 3), test_lift=round(float(t.lift), 3),
                lift_sweep=round(lift_sweep, 3), checks=dict(c1=bool(c1), c2=bool(c2), c3=bool(c3),
                                                               c4=bool(c4), c5=bool(c5)))


def main() -> None:
    (HERE / "scratch").mkdir(exist_ok=True)
    names = sys.argv[1:] or list(CONFIGS)
    rows, counts = [], {}
    with ProcessPoolExecutor(max_workers=10) as ex:
        for cname in names:
            fr = FRAMES[CONFIGS[cname][0]]
            jobs = [(cname, s) for s in universe(fr)]
            agg = {1: {}, -1: {}}
            for rr, cn in ex.map(run_sym, jobs):
                rows += rr
                for side, c in cn.items():
                    for kk, vv in c.items():
                        agg[side][kk] = agg[side].get(kk, 0) + vv
            counts[cname] = {("LONG" if s == 1 else "SHORT"): v for s, v in agg.items()}
            print(cname, counts[cname], flush=True)
    T = pd.DataFrame(rows)
    T.to_parquet(HERE / "scratch" / "trades.parquet")
    S = summarize(T)
    S.round(4).to_csv(HERE / "results.csv", index=False)
    refs = {"primary": "nosweep", "k3": "nosweep_k3", "k8": "nosweep_k8", "F-D": "F-D_nosweep",
            "F-H": "F-H_nosweep"}
    V = {f"{c} {s}": verdict(S, c, s, ref) for c, ref in refs.items() for s in ("LONG", "SHORT")
         if c in names}
    json.dump(dict(verdict=V, counts=counts), open(HERE / "verdict.json", "w"), indent=1, ensure_ascii=False,
              default=str)
    print(json.dumps(V, indent=1, ensure_ascii=False, default=str))
    cols = ["cfg", "side", "period", "n", "hit", "rr", "risk_pct", "gross_R", "R", "R_lo", "R_hi", "null", "lift",
            "lift_lo", "lift_hi", "lift_dlo", "lift_dhi", "R_maker", "hold"]
    print(S[S.grp == "ALL"][cols].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
