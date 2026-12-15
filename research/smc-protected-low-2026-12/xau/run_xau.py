"""XAU 1 phút + break-even tại +1R. Chạy đúng PREREG-XAU.md (sha trong PREREG-XAU.sha256).

Máy setup sao y `../run.py::find_trades` (phần trước exit); exit viết lại để có luật BE.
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
sys.path.insert(0, str(HERE.parent))
import run as C  # noqa: E402

COMM = 0.07          # $/oz khứ hồi
FIXED = 0.20         # $/oz khứ hồi (biến thể spread cố định)
BIN_MAKER, BIN_TAKER = 2e-4, 5e-4
SIDES = (1, -1)
CONFIGS = {
    "duka_k5": ("D", 5, C.BASE),
    "duka_k5_nosweep": ("D", 5, {**C.BASE, "mode": "nosweep"}),
    "duka_k3": ("D", 3, C.BASE),
    "duka_k3_nosweep": ("D", 3, {**C.BASE, "mode": "nosweep"}),
    "duka_k8": ("D", 8, C.BASE),
    "duka_k8_nosweep": ("D", 8, {**C.BASE, "mode": "nosweep"}),
    "bin_k5": ("B", 5, C.BASE),
    "bin_k5_nosweep": ("B", 5, {**C.BASE, "mode": "nosweep"}),
    "c4_k5": ("C4", 5, C.BASE),
    "c4_k5_nosweep": ("C4", 5, {**C.BASE, "mode": "nosweep"}),
}
DATA: dict[str, dict[str, pd.DataFrame]] = {}


# ----------------------------------------------------------------------------- data
def load_duka() -> pd.DataFrame:
    fs = sorted(glob.glob(str(HERE / "scratch" / "duka_1m" / "*.parquet")))
    d = pd.concat([pd.read_parquet(f) for f in fs])
    d = d[d.ticks > 0].sort_index()
    d = d[~d.index.duplicated()]
    return d[["open", "high", "low", "close", "spread"]].astype(float).assign(fcum=0.0)


def load_bin() -> pd.DataFrame:
    fs = sorted(glob.glob(str(HERE / "scratch" / "binance_1m" / "*.csv")))
    d = pd.concat([pd.read_csv(f) for f in fs])
    d.index = pd.to_datetime(d.open_time, unit="ms")
    d = d[~d.index.duplicated()].sort_index()
    return d[["open", "high", "low", "close"]].astype(float).assign(spread=0.0, fcum=0.0)


# ----------------------------------------------------------------------------- engine
def arrays(d, side):
    if side == 1:
        return d.open.values, d.high.values, d.low.values, d.close.values
    return -d.open.values, -d.low.values, -d.high.values, -d.close.values


def setups(op, hi, lo, cl, k, cfg):
    """Sao y run.find_trades tới lúc khớp. Trả về list (t, entry, sl, tp)."""
    n = len(cl)
    sli = C.swings(lo, k, "low")
    shi = C.swings(hi, k, "high")
    out = []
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
            if lo[h + 1:t0 + 1].min() <= E:
                continue
            for t in range(t0 + 1, min(t0 + 1 + C.WAIT_MAX, n)):
                if hi[t] > H:
                    break
                if lo[t] < E:
                    out.append((t, min(op[t], E), sl, H))
                    break
    return out


def first(mask):
    return int(np.argmax(mask)) if mask.any() else -1


def exit_be(op, hi, lo, cl, t, entry, sl, tp, be, n, from_fill=False):
    """from_fill: bar t là bar khớp (chỉ tính SL). Null: vào ở close bar t, bắt đầu từ t+1."""
    if from_fill and lo[t] <= sl:
        return t, min(op[t], sl), "sl"
    a, b = t + 1, min(t + 1 + C.HOLD_MAX, n)
    if a >= n:
        return t, cl[t], "end"
    L, Hh, O = lo[a:b], hi[a:b], op[a:b]
    u1 = first((L <= sl) | (Hh >= tp))
    if be:
        trig = first(Hh >= entry + (entry - sl))
        if trig != -1 and (u1 == -1 or trig < u1):
            s = trig + 1
            u2 = first((L[s:] <= entry) | (Hh[s:] >= tp))
            if u2 == -1:
                return b - 1, cl[b - 1], "time"
            u = s + u2
            if L[u] <= entry:
                return a + u, min(O[u], entry), "be"
            return a + u, max(O[u], tp), "tp"
    if u1 == -1:
        return b - 1, cl[b - 1], "time"
    if L[u1] <= sl:
        return a + u1, min(O[u1], sl), "sl"
    return a + u1, max(O[u1], tp), "tp"


def costs(market, d, side, t, xt, entry, why):
    """Trả (chi phí primary, chi phí biến thể) theo đơn vị giá."""
    if market == "D":
        sp = d.spread.values
        return (sp[t] + sp[xt]) / 2 + COMM, FIXED
    if market == "B":
        out = BIN_MAKER if why == "tp" else BIN_TAKER
        return abs(entry) * (BIN_MAKER + out), 0.0
    f = d.fcum.values
    return abs(entry) * (2 * C.TAKER + side * (f[xt] - f[t])), 0.0


def one_pos(rows):
    rows.sort(key=lambda r: r["t"])
    out, busy = [], -1
    for r in rows:
        if r["t"] <= busy:
            continue
        out.append(r)
        busy = r["xt"]
    return out


def run_inst(args):
    cname, inst = args
    market, k, cfg = CONFIGS[cname]
    d = DATA[market][inst]
    n = len(d)
    rng = np.random.default_rng(zlib.crc32(f"{cname}|{inst}".encode()))
    sma = d.close.rolling(200).mean().values
    above = d.close.values > sma
    yr = d.index.year.values
    okb = ~np.isnan(sma)
    okb[-2:] = False
    rows = []
    for side in SIDES:
        op, hi, lo, cl = arrays(d, side)
        fills = setups(op, hi, lo, cl, k, cfg)
        for be in (True, False):
            tr = []
            for t, entry, sl, tp in fills:
                xt, xp, why = exit_be(op, hi, lo, cl, t, entry, sl, tp, be, n, from_fill=True)
                tr.append(dict(t=t, xt=xt, entry=entry, xp=xp, why=why, sl=sl, tp=tp))
            for r in one_pos(tr):
                t, xt, entry, sl, tp = r["t"], r["xt"], r["entry"], r["sl"], r["tp"]
                risk = entry - sl
                c1, c2 = costs(market, d, side, t, xt, entry, r["why"])
                move = r["xp"] - entry
                rf, tf = risk / abs(entry), (tp - entry) / abs(entry)
                pool = np.flatnonzero(okb & (yr == yr[t]) & (above == above[t]))
                nb = rng.choice(pool, size=min(C.K_NULL, len(pool)), replace=False)
                nv, ng = [], []
                for s in nb:
                    e = cl[s]
                    s_sl, s_tp = e - rf * abs(e), e + tf * abs(e)
                    sx, sp, sw = exit_be(op, hi, lo, cl, s, e, s_sl, s_tp, be, n)
                    nc, _ = costs(market, d, side, s, sx, e, sw)
                    nr = e - s_sl
                    nv.append((sp - e - nc) / nr)
                    ng.append((sp - e) / nr)
                rows.append(dict(cfg=cname, market=market, inst=inst, k=k, be=be,
                                 side="LONG" if side == 1 else "SHORT", t=d.index[t], year=int(yr[t]),
                                 day=d.index[t].floor("D"), why=r["why"], hold=xt - t, risk=risk,
                                 risk_pct=rf * 100, rr=(tp - entry) / risk, cost_R=c1 / risk,
                                 R=(move - c1) / risk, R_gross=move / risk, R_fixed=(move - c2) / risk,
                                 null=float(np.mean(nv)), null_gross=float(np.mean(ng))))
    return rows


# ----------------------------------------------------------------------------- report
def summarize(T):
    out = []
    T = T.assign(lift=T.R - T.null, lift_g=T.R_gross - T.null_gross)
    for (c, be, side), g in T.groupby(["cfg", "be", "side"]):
        tf = 2026 if g.market.iloc[0] in ("D", "B") else 2024
        for per, gg in (("FULL", g), ("TRAIN", g[g.year < tf]), ("TEST", g[g.year >= tf])):
            if len(gg) == 0:
                continue
            rlo, rhi = C.cboot(gg.R.values, gg.day.values)
            llo, lhi = C.cboot(gg.lift.values, gg.day.values)
            glo, ghi = C.cboot(gg.lift_g.values, gg.day.values)
            out.append(dict(cfg=c, be=be, side=side, period=per, n=len(gg), ndays=gg.day.nunique(),
                            tp=(gg.why == "tp").mean(), be_exit=(gg.why == "be").mean(), sl=(gg.why == "sl").mean(),
                            rr=gg.rr.median(), risk_usd=gg.risk.median(), cost_R=gg.cost_R.median(),
                            R_gross=gg.R_gross.mean(), R_fixed=gg.R_fixed.mean(), R=gg.R.mean(), R_lo=rlo,
                            R_hi=rhi, null=gg.null.mean(), lift=gg.lift.mean(), lift_lo=llo, lift_hi=lhi,
                            null_gross=gg.null_gross.mean(), lift_gross=gg.lift_g.mean(), lift_g_lo=glo,
                            lift_g_hi=ghi, hold=gg.hold.median()))
    return pd.DataFrame(out)


def verdict(S, cfg, ref, side="LONG", be=True):
    q = S[(S.cfg == cfg) & (S.be == be) & (S.side == side)]
    f = q[q.period == "FULL"]
    t = q[q.period == "TEST"]
    if not len(f) or f.iloc[0].n < 100 or not len(t) or t.iloc[0].n < 30:
        return dict(verdict="PARKED (n-blocked)")
    f, t = f.iloc[0], t.iloc[0]
    r = S[(S.cfg == ref) & (S.be == be) & (S.side == side) & (S.period == "FULL")].iloc[0]
    ls = float(f.R - r.R)
    c1, c2, c3, c5 = f.R > 0 and f.R_lo > 0, f.lift_lo > 0, t.R > 0 and t.lift > 0, ls > 0
    if c1 and c2 and c3 and c5:
        v = "PASS"
    elif c1 and c2 and c3:
        v = "KILL-4 (redundant)"
    elif f.lift_lo <= 0 or t.lift <= 0:
        v = "KILL"
    else:
        v = "INCONCLUSIVE"
    return dict(verdict=v, n=int(f.n), R=round(float(f.R), 3), R_gross=round(float(f.R_gross), 3),
                lift=round(float(f.lift), 3), lift_ci=[round(float(f.lift_lo), 3), round(float(f.lift_hi), 3)],
                test_R=round(float(t.R), 3), test_lift=round(float(t.lift), 3), lift_sweep=round(ls, 3))


def main():
    names = sys.argv[1:] or list(CONFIGS)
    DATA["D"] = {"XAUUSD": load_duka()}
    DATA["B"] = {"XAUUSDT": load_bin()}
    if any(CONFIGS[c][0] == "C4" for c in names):
        DATA["C4"] = {s: C.load(s, C.FRAMES["F-4"]) for s in C.universe(C.FRAMES["F-4"])}
        DATA["C4"] = {s: d for s, d in DATA["C4"].items() if d is not None}
    for m, v in DATA.items():
        for s, d in list(v.items())[:1]:
            print(m, s, len(d), d.index[0], d.index[-1], flush=True)
    jobs = [(c, s) for c in names for s in DATA[CONFIGS[c][0]]]
    with _pool(10) as pool:
        rows = [x for r in pool.map(run_inst, jobs, chunksize=1) for x in r]
    T = pd.DataFrame(rows)
    T.to_parquet(HERE / "scratch" / "trades_xau.parquet")
    S = summarize(T)
    S.round(4).to_csv(HERE / "results_xau.csv", index=False)
    V = {}
    for c, ref in (("duka_k5", "duka_k5_nosweep"), ("duka_k3", "duka_k3_nosweep"), ("duka_k8", "duka_k8_nosweep"),
                   ("bin_k5", "bin_k5_nosweep"), ("c4_k5", "c4_k5_nosweep")):
        if c in names:
            for side in ("LONG", "SHORT"):
                for be in (True, False):
                    V[f"{c} {side} {'BE' if be else 'NoBE'}"] = verdict(S, c, ref, side, be)
    json.dump(V, open(HERE / "verdict_xau.json", "w"), indent=1, ensure_ascii=False)
    for k_, v in V.items():
        print(k_, v)
    cols = ["cfg", "be", "side", "period", "n", "tp", "be_exit", "sl", "rr", "risk_usd", "cost_R", "R_gross",
            "R_fixed", "R", "R_lo", "R_hi", "null", "lift", "lift_lo", "lift_hi", "lift_gross", "lift_g_lo",
            "lift_g_hi", "hold"]
    print(S[cols].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
