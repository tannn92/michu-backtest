"""DIAGNOSTICS
 1. per-day-in-market return: is A worse than B only because it trades less,
    or are the GATED trades genuinely worse?
 2. A_long entries split by franchise state (already-long vs franchise-flat)
    -> does the compression breakout add anything the SMA200 book lacks?
 3. P&L concentration of A_long.
 4. The owner's own example: BTC Jul-Aug 2026 compression -> Aug 2026 expansion.
 5. Criterion (iii) numbers: U vs C.
"""
from __future__ import annotations
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
import pandas as pd
from lib import (SYMBOLS, COST, EVAL_START, EVAL_END, TRAIN_END, load,
                 compression_flags, breakout_desired, sma_desired, run_pnl,
                 metrics, trade_stats)

OUT = os.path.dirname(os.path.abspath(__file__))
pd.set_option("display.width", 220)
W, Q, M, N, NX = 20, 0.25, 10, 20, 10


def main():
    tA, tB, tSummary = [], [], []
    for sym in SYMBOLS:
        df = load(sym)
        _, _, _, pro = compression_flags(df, W, Q, M)
        dA = breakout_desired(df, N, NX, gate=pro, side="long")
        dB = breakout_desired(df, N, NX, gate=None, side="long")
        dC = sma_desired(df, 200)
        rA, trA = run_pnl(df, dA, COST)
        rB, trB = run_pnl(df, dB, COST)
        rC, _ = run_pnl(df, dC, COST)
        msk = (rA["dt"] >= EVAL_START) & (rA["dt"] <= EVAL_END)
        posC = rC["pos"].to_numpy()
        cmap = pd.Series(posC, index=df["dt"])
        for tag, tr, lst in (("A", trA, tA), ("B", trB, tB)):
            x = tr.copy(); x["sym"] = sym; x["tag"] = tag
            x["entry_dt"] = pd.to_datetime(x["entry_dt"], utc=True)
            x = x[(x["entry_dt"] >= EVAL_START) & (x["entry_dt"] <= EVAL_END)]
            x["c_long_at_entry"] = cmap.reindex(x["entry_dt"]).to_numpy() > 0
            x["split"] = np.where(x["entry_dt"] <= TRAIN_END, "TRAIN", "TEST")
            lst.append(x)
        for tag, r, tr in (("A_long", rA, trA), ("B_long", rB, trB), ("C_sma200", rC, None)):
            s = r[msk]
            tSummary.append(dict(sym=sym, strat=tag, days=len(s),
                                 days_in_mkt=(s["pos"] != 0).sum(),
                                 ret_sum=s["ret"].sum(),
                                 ret_per_mkt_day_bps=1e4 * s.loc[s["pos"] != 0, "ret"].mean()))
    A = pd.concat(tA); B = pd.concat(tB)
    S = pd.DataFrame(tSummary)

    print("=" * 110)
    print("1) IS A WORSE ONLY BECAUSE IT TRADES LESS?  mean daily log-ish return WHILE IN MARKET")
    print("=" * 110)
    p = S.pivot_table(index="sym", columns="strat",
                      values=["days_in_mkt", "ret_per_mkt_day_bps"])
    print(p.round(2).to_string())
    pooled = S.groupby("strat").apply(
        lambda g: pd.Series(dict(mkt_days=g["days_in_mkt"].sum())), include_groups=False)
    print("\npooled mean return per IN-MARKET day (bps):")
    for st in ("A_long", "B_long", "C_sma200"):
        sub = S[S["strat"] == st]
        wa = np.average(sub["ret_per_mkt_day_bps"], weights=sub["days_in_mkt"])
        print(f"  {st:10s}  {wa:+7.2f} bps/day   ({int(sub['days_in_mkt'].sum())} market-days)")
    print(">>> If A's bps/day < B's, the gate selects WORSE trades (not merely fewer).")

    print("\n" + "=" * 110)
    print("2) A_long TRADES SPLIT BY FRANCHISE STATE AT ENTRY")
    print("=" * 110)
    for tag, X in (("A_long", A), ("B_long", B)):
        g = X.groupby("c_long_at_entry")["ret"].agg(["size", "mean", "median", "sum",
                                                    lambda s: (s > 0).mean()])
        g.columns = ["n", "mean", "median", "sum", "winrate"]
        print(f"\n-- {tag}")
        print(g.round(4).to_string())
    print("\n>>> franchise-FLAT entries = the only place A could add NEW information.")

    print("\n" + "=" * 110)
    print("3) P&L CONCENTRATION OF A_long (sum of per-trade returns)")
    print("=" * 110)
    for split in ("TRAIN", "TEST", "ALL"):
        X = A if split == "ALL" else A[A["split"] == split]
        s = X["ret"].sort_values(ascending=False)
        tot = s.sum()
        print(f"{split:5s} n={len(s):3d}  sum_ret={tot:+.3f}  "
              f"top1={s.iloc[0]:+.3f}  top2sum={s.iloc[:2].sum():+.3f} "
              f"({s.iloc[:2].sum()/tot*100 if tot else float('nan'):.0f}% of total)  "
              f"median={s.median():+.4f}  winrate={(s>0).mean():.1%}  "
              f"ex-top2 sum={tot - s.iloc[:2].sum():+.3f}")
    print("\ntop 5 A_long trades:")
    print(A.nlargest(5, "ret")[["sym", "entry_dt", "exit_dt", "days", "ret", "split"]]
          .to_string(index=False))

    print("\n" + "=" * 110)
    print("4) THE OWNER'S OWN EXAMPLE: BTC compression Jul-Aug 2026 -> expansion")
    print("=" * 110)
    df = load("BTC")
    _, comp, run, pro = compression_flags(df, W, Q, M)
    dC = sma_desired(df, 200)
    m = (df["dt"] >= pd.Timestamp("2026-07-15", tz="UTC"))
    sub = df[m].copy()
    sub["compressed"] = comp[m.to_numpy()]
    sub["run"] = run[m.to_numpy()]
    sub["prolonged"] = pro[m.to_numpy()]
    sub["C_long"] = dC[m.to_numpy()] > 0
    sub["dt"] = sub["dt"].dt.date
    print(sub[["dt", "open", "high", "low", "close", "compressed", "run", "prolonged",
               "C_long"]].round(0).to_string(index=False))
    a = A[(A["sym"] == "BTC") & (A["entry_dt"] >= pd.Timestamp("2026-07-01", tz="UTC"))]
    print("\nA_long trade(s) on BTC in that window:")
    print(a[["entry_dt", "exit_dt", "days", "entry_px", "exit_px", "ret", "still_open",
             "c_long_at_entry"]].round(4).to_string(index=False))
    print("\n>>> NOTE: the position is STILL OPEN at the data edge (2026-08-25) -> marked to market,")
    print(">>> and it is the single most recent event, i.e. exactly the one availability bias picks.")

    print("\n" + "=" * 110)
    print("5) CRITERION (iii): does A improve the franchise book?  U = C union A_long")
    print("=" * 110)
    cols_C, cols_U, cols_I = {}, {}, {}
    for sym in SYMBOLS:
        df = load(sym)
        _, _, _, pro = compression_flags(df, W, Q, M)
        dA = np.clip(breakout_desired(df, N, NX, gate=pro, side="long"), 0, 1)
        dC = sma_desired(df, 200)
        for name, d, store in (("C", dC, cols_C), ("U", np.maximum(dC, dA), cols_U),
                               ("I", dC * dA, cols_I)):
            r, _ = run_pnl(df, d, COST)
            r = r[(r["dt"] >= EVAL_START) & (r["dt"] <= EVAL_END)]
            store[sym] = r.set_index("dt")["ret"]
    rows = []
    for name, store in (("C_sma200", cols_C), ("U_union", cols_U), ("I_inter", cols_I)):
        P = pd.DataFrame(store).mean(axis=1, skipna=True)
        for split, lo, hi in (("FULL", EVAL_START, EVAL_END), ("TRAIN", EVAL_START, TRAIN_END),
                              ("TEST", TRAIN_END, EVAL_END)):
            mm = metrics(P[(P.index >= lo) & (P.index <= hi)], name)
            mm["split"] = split
            rows.append(mm)
    R = pd.DataFrame(rows)
    print(R[["label", "split", "total_ret", "cagr", "maxdd", "mar", "sharpe"]]
          .round(3).to_string(index=False))
    for split in ("FULL", "TRAIN", "TEST"):
        c = R[(R["label"] == "C_sma200") & (R["split"] == split)].iloc[0]
        u = R[(R["label"] == "U_union") & (R["split"] == split)].iloc[0]
        print(f"  {split}: U MAR {u['mar']:.3f} vs C MAR {c['mar']:.3f} -> "
              f"{(u['mar']/c['mar']-1)*100:+.1f}%   (PREREG needs >= +15%)")
    A.to_csv(f"{OUT}/trades_A_long_annotated.csv", index=False)
    B.to_csv(f"{OUT}/trades_B_long_annotated.csv", index=False)


if __name__ == "__main__":
    main()
