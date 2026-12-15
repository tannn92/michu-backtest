"""MANDATORY ABLATION  A / B / C / D  (+ U = C union A, I = C intersect A).
See PREREG.txt sec.6. PRIMARY params only; robustness is script 03.
"""
from __future__ import annotations
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
import pandas as pd
from lib import (SYMBOLS, COST, EVAL_START, EVAL_END, TRAIN_END, load,
                 compression_flags, breakout_desired, sma_desired, run_pnl,
                 metrics, trade_stats)

W, Q, M, N, NX = 20, 0.25, 10, 20, 10
OUT = os.path.dirname(os.path.abspath(__file__))
pd.set_option("display.width", 240)
pd.set_option("display.max_columns", 60)


def build(sym):
    df = load(sym)
    _, _, _, prolonged = compression_flags(df, W, Q, M)
    d = {}
    for side in ("long", "short", "both"):
        d[f"A_{side}"] = breakout_desired(df, N, NX, gate=prolonged, side=side)
        d[f"B_{side}"] = breakout_desired(df, N, NX, gate=None, side=side)
    d["C_sma200"] = sma_desired(df, 200)
    hold = np.zeros(len(df))
    hold[(df["dt"] >= EVAL_START).to_numpy()] = 1.0
    d["D_hold"] = hold
    d["U_union"] = np.maximum(d["C_sma200"], np.clip(d["A_long"], 0, 1))
    d["I_inter"] = d["C_sma200"] * np.clip(d["A_long"], 0, 1)
    return df, d, prolonged


def main():
    rets_by_strat = {}
    rows = []
    all_trades = {}
    overlap_rows = []
    early_rows = []

    for sym in SYMBOLS:
        df, dv, prolonged = build(sym)
        for name, d in dv.items():
            for cost, tag in ((COST, "net"), (0.0, "gross")):
                r, tr = run_pnl(df, d, cost=cost)
                r = r[(r["dt"] >= EVAL_START) & (r["dt"] <= EVAL_END)].reset_index(drop=True)
                if tag == "net":
                    rets_by_strat.setdefault(name, {})[sym] = r.set_index("dt")["ret"]
                    all_trades[(sym, name)] = tr
                for split, lo, hi in (("FULL", EVAL_START, EVAL_END),
                                      ("TRAIN", EVAL_START, TRAIN_END),
                                      ("TEST", TRAIN_END, EVAL_END)):
                    sub = r[(r["dt"] >= lo) & (r["dt"] <= hi)]
                    m = metrics(sub["ret"], f"{sym}|{name}|{tag}|{split}")
                    ts = trade_stats(tr, lo, hi)
                    m.update(sym=sym, strat=name, cost=tag, split=split,
                             tim=(sub["pos"] != 0).mean() if len(sub) else np.nan,
                             n_tr=ts.get("n", 0), winrate=ts.get("winrate"),
                             payoff=ts.get("payoff"), pf=ts.get("pf"),
                             avg_tr=ts.get("avg"), avg_days=ts.get("avg_days"))
                    rows.append(m)

        # ---- position overlap A_long vs C  (net book, eval window)
        rA, _ = run_pnl(df, dv["A_long"], cost=COST)
        rC, _ = run_pnl(df, dv["C_sma200"], cost=COST)
        msk = (rA["dt"] >= EVAL_START) & (rA["dt"] <= EVAL_END)
        a = (rA["pos"][msk].to_numpy() > 0)
        c = (rC["pos"][msk].to_numpy() > 0)
        both = (a & c).sum()
        overlap_rows.append(dict(sym=sym, a_days=a.sum(), c_days=c.sum(), both=both,
                                 pct_of_A_also_C=both / a.sum() if a.sum() else np.nan,
                                 jaccard=both / (a | c).sum() if (a | c).sum() else np.nan))

        # ---- "is A EARLIER than C?"  for every A_long entry
        dts = df["dt"].to_numpy()
        posC = rC["pos"].to_numpy()
        posA = rA["pos"].to_numpy()
        for i in range(1, len(posA)):
            if posA[i] > 0 and posA[i - 1] <= 0 and EVAL_START <= df["dt"].iloc[i] <= EVAL_END:
                cnow = posC[i] > 0
                lead = np.nan
                if not cnow:
                    fut = np.where(posC[i:i + 120] > 0)[0]
                    lead = int(fut[0]) if len(fut) else np.nan   # days until C turns long
                else:
                    back = np.where(posC[:i] <= 0)[0]
                    lead = -(i - back[-1]) if len(back) else np.nan  # C already long N days
                early_rows.append(dict(sym=sym, dt=pd.Timestamp(dts[i]), c_long_already=cnow,
                                       lead_days=lead))

    res = pd.DataFrame(rows)
    res.to_csv(f"{OUT}/ablation_full.csv", index=False)

    # ---------------- portfolio (equal weight, daily rebalance over available syms)
    port = {}
    for name, dd in rets_by_strat.items():
        m = pd.DataFrame(dd)
        port[name] = m.mean(axis=1, skipna=True)
    P = pd.DataFrame(port).sort_index()
    P.to_csv(f"{OUT}/portfolio_daily_returns_net.csv")

    print("=" * 130)
    print(f"ABLATION -- PRIMARY W={W} q={Q} M={M} N={N} Nx={NX} | cost {COST*1e4:.1f}bps/side "
          f"| {SYMBOLS}")
    print("=" * 130)

    order = ["A_long", "B_long", "C_sma200", "D_hold", "U_union", "I_inter",
             "A_short", "B_short", "A_both", "B_both"]

    print("\n############ PORTFOLIO (equal-weight 5 sleeves, NET 6.5bps/side) ############")
    for split, lo, hi in (("FULL 2020-2026", EVAL_START, EVAL_END),
                          ("TRAIN 2020-2023", EVAL_START, TRAIN_END),
                          ("TEST 2024-2026", TRAIN_END, EVAL_END)):
        sub = P[(P.index >= lo) & (P.index <= hi)]
        out = []
        for name in order:
            mm = metrics(sub[name], name)
            mm["tim"] = np.nan
            out.append(mm)
        t = pd.DataFrame(out)[["label", "total_ret", "cagr", "maxdd", "mar", "sharpe", "vol"]]
        print(f"\n-- {split}")
        print(t.round(3).to_string(index=False))

    print("\n############ PER-SYMBOL, NET, FULL WINDOW ############")
    piv = res[(res["cost"] == "net") & (res["split"] == "FULL")]
    show = piv[piv["strat"].isin(order)].pivot_table(
        index="sym", columns="strat", values="total_ret")
    print("\ntotal return")
    print(show[order].round(2).to_string())
    show2 = piv[piv["strat"].isin(order)].pivot_table(index="sym", columns="strat", values="mar")
    print("\nMAR (CAGR/|maxDD|)")
    print(show2[order].round(2).to_string())
    show3 = piv[piv["strat"].isin(order)].pivot_table(index="sym", columns="strat", values="maxdd")
    print("\nmaxDD")
    print(show3[order].round(2).to_string())

    print("\n############ A vs B  head-to-head (LONG), NET ############")
    ab = res[(res["cost"] == "net") & (res["strat"].isin(["A_long", "B_long"]))]
    for split in ("TRAIN", "TEST"):
        s = ab[ab["split"] == split]
        t = s.pivot_table(index="sym", columns="strat",
                          values=["total_ret", "mar", "n_tr", "winrate", "avg_tr", "tim"])
        print(f"\n-- {split}")
        print(t.round(3).to_string())

    print("\n############ GROSS vs NET (portfolio-level proxy: per-symbol mean) ############")
    g = res[(res["split"] == "FULL") & (res["strat"].isin(order))]
    gn = g.pivot_table(index="strat", columns="cost", values="total_ret", aggfunc="mean")
    gn["cost_drag"] = gn["gross"] - gn["net"]
    print(gn.loc[order].round(3).to_string())

    print("\n############ POSITION OVERLAP  A_long vs C(SMA200) ############")
    ov = pd.DataFrame(overlap_rows)
    print(ov.round(3).to_string(index=False))
    print(f"POOLED: {ov['both'].sum()/ov['a_days'].sum():.1%} of A-long days are also franchise-long days")
    ov.to_csv(f"{OUT}/overlap.csv", index=False)

    print("\n############ IS A EARLIER THAN THE FRANCHISE? (per A_long entry) ############")
    ee = pd.DataFrame(early_rows)
    ee.to_csv(f"{OUT}/entry_timing_vs_franchise.csv", index=False)
    print(f"n A_long entries in eval window = {len(ee)}")
    print(f"  entries where franchise was ALREADY long : {ee['c_long_already'].sum()} "
          f"({ee['c_long_already'].mean():.1%})")
    fresh = ee[~ee["c_long_already"]]
    print(f"  entries where franchise was FLAT         : {len(fresh)}")
    print(f"     of those, franchise turned long within 120d: {fresh['lead_days'].notna().sum()}"
          f"  (median lead = {fresh['lead_days'].median()} days)")
    print(f"     franchise NEVER turned long within 120d    : {fresh['lead_days'].isna().sum()}"
          f"   <-- A entries the trend filter would have refused")

    print("\n############ ALL A_long TRADES (per-event table) ############")
    tt = []
    for (sym, name), tr in all_trades.items():
        if name != "A_long" or tr is None or len(tr) == 0:
            continue
        x = tr.copy(); x["sym"] = sym
        tt.append(x)
    T = pd.concat(tt).sort_values("entry_dt")
    T["entry_dt"] = pd.to_datetime(T["entry_dt"], utc=True)
    T = T[(T["entry_dt"] >= EVAL_START) & (T["entry_dt"] <= EVAL_END)]
    T["split"] = np.where(T["entry_dt"] <= TRAIN_END, "TRAIN", "TEST")
    T.to_csv(f"{OUT}/trades_A_long.csv", index=False)
    p = T.copy()
    p["entry"] = p["entry_dt"].dt.date
    p["exit"] = pd.to_datetime(p["exit_dt"], utc=True).dt.date
    print(p[["sym", "entry", "exit", "days", "entry_px", "exit_px", "ret", "split"]]
          .round(4).to_string(index=False))
    print(f"\nA_long trades: n={len(T)}  TRAIN={ (T['split']=='TRAIN').sum() }  "
          f"TEST={ (T['split']=='TEST').sum() }")

    # B trades saved too
    tb = []
    for (sym, name), tr in all_trades.items():
        if name != "B_long" or tr is None or len(tr) == 0:
            continue
        x = tr.copy(); x["sym"] = sym
        tb.append(x)
    B = pd.concat(tb).sort_values("entry_dt")
    B.to_csv(f"{OUT}/trades_B_long.csv", index=False)
    print(f"B_long trades: n={len(B)}")

    # --------------- look-ahead probes -----------------
    print("\n############ LOOK-AHEAD PROBE (shift the desired vector) ############")
    print("cheat = act 1 day EARLY (uses future info) must vastly beat real; late = 1 day slower")
    for name in ("A_long", "B_long"):
        agg = {}
        for lab, sh in (("cheat(-1)", -1), ("real(0)", 0), ("late(+1)", 1)):
            tot = []
            for sym in SYMBOLS:
                df, dv, _ = build(sym)
                d = dv[name]
                ds = np.roll(d, sh)
                if sh < 0:
                    ds[sh:] = 0
                else:
                    ds[:sh] = 0
                r, _ = run_pnl(df, ds, cost=COST)
                r = r[(r["dt"] >= EVAL_START) & (r["dt"] <= EVAL_END)]
                tot.append(metrics(r["ret"])["total_ret"])
            agg[lab] = np.mean(tot)
        print(f"  {name}: " + "  ".join(f"{k}={v:+.2%}" for k, v in agg.items()))


if __name__ == "__main__":
    main()
