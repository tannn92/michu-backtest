"""ROBUSTNESS GRID (PREREG sec.8): W x q x M x N = 54 cells for A, vs the
B control at the same N. Plateau required, not a spike. Plus exit-rule variants.
"""
from __future__ import annotations
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import itertools
import numpy as np
import pandas as pd
from lib import (SYMBOLS, COST, EVAL_START, EVAL_END, TRAIN_END, load,
                 compression_flags, breakout_desired, run_pnl, metrics, trade_stats)

OUT = os.path.dirname(os.path.abspath(__file__))
pd.set_option("display.width", 250)
pd.set_option("display.max_rows", 300)

DATA = {s: load(s) for s in SYMBOLS}


def portfolio(dvecs, cost=COST, lo=EVAL_START, hi=EVAL_END):
    cols, ntr = {}, 0
    for sym, d in dvecs.items():
        r, tr = run_pnl(DATA[sym], d, cost=cost)
        r = r[(r["dt"] >= lo) & (r["dt"] <= hi)]
        cols[sym] = r.set_index("dt")["ret"]
        ntr += trade_stats(tr, lo, hi).get("n", 0)
    P = pd.DataFrame(cols).mean(axis=1, skipna=True)
    m = metrics(P)
    m["n_tr"] = ntr
    return m


def main():
    # ---------- B control, per N ----------
    print("=" * 120)
    print("B CONTROL (plain Donchian, no compression gate) -- LONG, NET")
    print("=" * 120)
    brows = []
    Bcache = {}
    for N in (20, 30, 55):
        dv = {s: breakout_desired(DATA[s], N, 10, gate=None, side="long") for s in SYMBOLS}
        Bcache[N] = dv
        for split, lo, hi in (("FULL", EVAL_START, EVAL_END), ("TRAIN", EVAL_START, TRAIN_END),
                              ("TEST", TRAIN_END, EVAL_END)):
            m = portfolio(dv, lo=lo, hi=hi); m.update(N=N, split=split); brows.append(m)
    B = pd.DataFrame(brows)
    print(B[["N", "split", "total_ret", "cagr", "maxdd", "mar", "sharpe", "n_tr"]]
          .round(3).to_string(index=False))
    B.to_csv(f"{OUT}/grid_B.csv", index=False)

    # ---------- A grid ----------
    print("\n" + "=" * 120)
    print("A GRID (compression-gated) -- LONG, NET. 2*3*3*3 = 54 cells. delta = A - B at same N")
    print("=" * 120)
    rows = []
    for W, q, M, N in itertools.product((20, 30), (0.20, 0.25, 0.30), (5, 10, 15), (20, 30, 55)):
        dv = {}
        nev = 0
        for s in SYMBOLS:
            _, _, _, pro = compression_flags(DATA[s], W, q, M)
            dv[s] = breakout_desired(DATA[s], N, 10, gate=pro, side="long")
        for split, lo, hi in (("FULL", EVAL_START, EVAL_END), ("TRAIN", EVAL_START, TRAIN_END),
                              ("TEST", TRAIN_END, EVAL_END)):
            m = portfolio(dv, lo=lo, hi=hi)
            bm = B[(B["N"] == N) & (B["split"] == split)].iloc[0]
            m.update(W=W, q=q, M=M, N=N, split=split,
                     d_ret=m["total_ret"] - bm["total_ret"], d_mar=m["mar"] - bm["mar"],
                     B_ret=bm["total_ret"], B_mar=bm["mar"])
            rows.append(m)
    A = pd.DataFrame(rows)
    A.to_csv(f"{OUT}/grid_A.csv", index=False)

    for split in ("FULL", "TRAIN", "TEST"):
        s = A[A["split"] == split]
        print(f"\n---- {split} ----")
        print(s[["W", "q", "M", "N", "n_tr", "total_ret", "B_ret", "d_ret", "mar", "B_mar",
                 "d_mar", "maxdd"]].round(3).to_string(index=False))
        print(f"  cells where A beats B on total_ret: {(s['d_ret']>0).sum()}/{len(s)}"
              f"   |  on MAR: {(s['d_mar']>0).sum()}/{len(s)}"
              f"   |  A net-positive: {(s['total_ret']>0).sum()}/{len(s)}")

    # ---------- exit robustness on PRIMARY compression params ----------
    print("\n" + "=" * 120)
    print("EXIT ROBUSTNESS (PRIMARY W=20 q=0.25 M=10 N=20), LONG, NET")
    print("=" * 120)
    pro = {s: compression_flags(DATA[s], 20, 0.25, 10)[3] for s in SYMBOLS}
    erows = []
    variants = [("channel Nx=5", dict(Nx=5, exit_kind="channel")),
                ("channel Nx=10 PRIMARY", dict(Nx=10, exit_kind="channel")),
                ("channel Nx=20", dict(Nx=20, exit_kind="channel")),
                ("ATR 3x chandelier", dict(exit_kind="atr", atr_mult=3.0)),
                ("ATR 2x chandelier", dict(exit_kind="atr", atr_mult=2.0)),
                ("time stop 20d", dict(exit_kind="time", time_stop=20)),
                ("time stop 60d", dict(exit_kind="time", time_stop=60))]
    for lab, kw in variants:
        dvA = {s: breakout_desired(DATA[s], 20, gate=pro[s], side="long", **kw) for s in SYMBOLS}
        dvB = {s: breakout_desired(DATA[s], 20, gate=None, side="long", **kw) for s in SYMBOLS}
        for split, lo, hi in (("FULL", EVAL_START, EVAL_END), ("TRAIN", EVAL_START, TRAIN_END),
                              ("TEST", TRAIN_END, EVAL_END)):
            ma = portfolio(dvA, lo=lo, hi=hi); mb = portfolio(dvB, lo=lo, hi=hi)
            erows.append(dict(exit=lab, split=split, A_ret=ma["total_ret"], B_ret=mb["total_ret"],
                              A_mar=ma["mar"], B_mar=mb["mar"], A_dd=ma["maxdd"],
                              A_n=ma["n_tr"], B_n=mb["n_tr"]))
    E = pd.DataFrame(erows)
    E.to_csv(f"{OUT}/grid_exits.csv", index=False)
    print(E.round(3).to_string(index=False))

    # ---------- SHORT side grid (primary params, N band) ----------
    print("\n" + "=" * 120)
    print("SHORT side: A_short vs B_short, NET")
    print("=" * 120)
    srows = []
    for N in (20, 30, 55):
        dvA = {s: breakout_desired(DATA[s], N, 10, gate=pro[s], side="short") for s in SYMBOLS}
        dvB = {s: breakout_desired(DATA[s], N, 10, gate=None, side="short") for s in SYMBOLS}
        for split, lo, hi in (("FULL", EVAL_START, EVAL_END), ("TRAIN", EVAL_START, TRAIN_END),
                              ("TEST", TRAIN_END, EVAL_END)):
            ma = portfolio(dvA, lo=lo, hi=hi); mb = portfolio(dvB, lo=lo, hi=hi)
            srows.append(dict(N=N, split=split, A_ret=ma["total_ret"], B_ret=mb["total_ret"],
                              A_mar=ma["mar"], A_sharpe=ma["sharpe"], A_n=ma["n_tr"]))
    S = pd.DataFrame(srows)
    S.to_csv(f"{OUT}/grid_short.csv", index=False)
    print(S.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
