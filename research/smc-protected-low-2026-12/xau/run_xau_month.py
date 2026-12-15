"""XAU 1 phút, cửa sổ verdict 11/2026 (DISCLOSURES-XAU X1–X4) + bối cảnh 12 tháng. Binance XAUUSDT perp.

Máy setup / exit BE = run_xau.py (không sửa).
"""
from __future__ import annotations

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
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import run as C  # noqa: E402
import run_xau as X  # noqa: E402

import os
COST = float(os.environ.get("XAU_COST", 0.516 + 0.07))   # $/oz khứ hồi (X3; X6 Exness = 0.14)
TAG = os.environ.get("XAU_TAG", "")
M0, M1 = pd.Timestamp("2026-11-01"), pd.Timestamp("2026-12-01")
D: pd.DataFrame | None = None


def job(args):
    k, mode = args
    cfg = {**C.BASE, "mode": mode}
    d = D
    n = len(d)
    sma = d.close.rolling(200).mean().values
    above = d.close.values > sma
    ok = ~np.isnan(sma)
    ok[-2:] = False
    inM = (d.index >= M0) & (d.index < M1)
    pools = {"Y": ok, "M": ok & inM}
    rng = np.random.default_rng(zlib.crc32(f"{k}|{mode}".encode()))
    rows = []
    for side in (1, -1):
        op, hi, lo, cl = X.arrays(d, side)
        fills = X.setups(op, hi, lo, cl, k, cfg)
        for be in (True, False):
            tr = []
            for t, entry, sl, tp in fills:
                xt, xp, why = X.exit_be(op, hi, lo, cl, t, entry, sl, tp, be, n, from_fill=True)
                tr.append(dict(t=t, xt=xt, entry=entry, xp=xp, why=why, sl=sl, tp=tp))
            for r in X.one_pos(tr):
                t, entry, sl, tp = r["t"], r["entry"], r["sl"], r["tp"]
                risk = entry - sl
                rf, tf = risk / abs(entry), (tp - entry) / abs(entry)
                move = r["xp"] - entry
                fee = abs(entry) * (X.BIN_MAKER + (X.BIN_MAKER if r["why"] == "tp" else X.BIN_TAKER))
                for win in ("Y", "M"):
                    if win == "M" and not inM[t]:
                        continue
                    pool = np.flatnonzero(pools[win] & (above == above[t]))
                    nb = rng.choice(pool, size=min(C.K_NULL, len(pool)), replace=False)
                    nv, ng = [], []
                    for s in nb:
                        e = cl[s]
                        s_sl, s_tp = e - rf * abs(e), e + tf * abs(e)
                        _, sp, _ = X.exit_be(op, hi, lo, cl, s, e, s_sl, s_tp, be, n)
                        nr = e - s_sl
                        nv.append((sp - e - COST) / nr)
                        ng.append((sp - e) / nr)
                    rows.append(dict(win=win, k=k, mode=mode, be=be, side="LONG" if side == 1 else "SHORT",
                                     t=d.index[t], day=d.index[t].floor("D"), why=r["why"], hold=r["xt"] - t,
                                     risk=risk, rr=(tp - entry) / risk, cost_R=COST / risk,
                                     R=(move - COST) / risk, R_gross=move / risk, R_fee=(move - fee) / risk,
                                     null=float(np.mean(nv)), null_gross=float(np.mean(ng))))
    return rows


def summarize(T):
    T = T.assign(lift=T.R - T.null, lift_g=T.R_gross - T.null_gross)
    out = []
    for key, g in T.groupby(["win", "k", "mode", "be", "side"]):
        rlo, rhi = C.cboot(g.R.values, g.day.values)
        llo, lhi = C.cboot(g.lift.values, g.day.values)
        out.append(dict(zip(["win", "k", "mode", "be", "side"], key), n=len(g), ndays=g.day.nunique(),
                        tp=(g.why == "tp").mean(), be_exit=(g.why == "be").mean(), sl=(g.why == "sl").mean(),
                        risk_usd=g.risk.median(), cost_R=g.cost_R.median(), R_gross=g.R_gross.mean(),
                        R=g.R.mean(), R_lo=rlo, R_hi=rhi, R_fee=g.R_fee.mean(), null=g.null.mean(),
                        lift=g.lift.mean(), lift_lo=llo, lift_hi=lhi, null_gross=g.null_gross.mean(),
                        lift_gross=g.lift_g.mean(), hold=g.hold.median()))
    return pd.DataFrame(out)


def verdict(S, side="LONG", be=True):
    q = S[(S.win == "M") & (S.k == 5) & (S.be == be) & (S.side == side)]
    f = q[q["mode"] == "sweep"].iloc[0]
    r = q[q["mode"] == "nosweep"].iloc[0]
    ls = float(f.R - r.R)
    base = dict(n=int(f.n), R=round(float(f.R), 3), R_ci=[round(float(f.R_lo), 3), round(float(f.R_hi), 3)],
                lift=round(float(f.lift), 3), lift_ci=[round(float(f.lift_lo), 3), round(float(f.lift_hi), 3)],
                lift_sweep=round(ls, 3))
    if f.n < 100:
        return {"verdict": "PARKED (n-blocked)", **base}
    c1, c2, c5 = f.R > 0 and f.R_lo > 0, f.lift_lo > 0, ls > 0
    v = "PASS" if c1 and c2 and c5 else "KILL-4 (redundant)" if c1 and c2 else "KILL" if f.lift_lo <= 0 else \
        "INCONCLUSIVE"
    return {"verdict": v, **base}


def main():
    global D
    D = X.load_bin()
    print("Binance XAUUSDT", len(D), D.index[0], D.index[-1], "· Nov bars", int(((D.index >= M0) & (D.index < M1)).sum()),
          flush=True)
    jobs = [(k, m) for k in (3, 5, 8) for m in ("sweep", "nosweep")]
    with _pool(6) as pool:
        rows = [x for r in pool.map(job, jobs) for x in r]
    T = pd.DataFrame(rows)
    T.to_parquet(HERE / "scratch" / f"trades_xau_month{TAG}.parquet")
    S = summarize(T)
    S.round(4).to_csv(HERE / f"results_xau_month{TAG}.csv", index=False)
    V = {f"11/2026 k5 {s} {'BE' if b else 'NoBE'}": verdict(S, s, b) for s in ("LONG", "SHORT") for b in (True, False)}
    json.dump(V, open(HERE / f"verdict_xau_month{TAG}.json", "w"), indent=1, ensure_ascii=False)
    for k_, v in V.items():
        print(k_, v)
    cols = ["win", "k", "mode", "be", "side", "n", "ndays", "tp", "be_exit", "sl", "risk_usd", "cost_R", "R_gross",
            "R", "R_lo", "R_hi", "R_fee", "null", "lift", "lift_lo", "lift_hi", "lift_gross", "hold"]
    print(S[cols].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
