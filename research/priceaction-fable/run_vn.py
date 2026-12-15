"""Run the same 8 price-action setups on Vietnamese stocks. Reuses my own
pa_lib + setups (no team code). VN cost ~0.25%/side. Honesty controls intact:
no-look-ahead, IS/OOS, drift-matched benchmark, n>=30, gross+net."""

import sys
import numpy as np
import pandas as pd

sys.path.insert(0, "./research/priceaction-fable")
import pa_lib as P
import setups as S

VN_COST = 25.0        # bps/side (~0.15-0.2% brokerage + 0.1% sell tax)
DAILY_SPLIT = "2021-01-01"    # 2009-2020 IS, 2021-2026 OOS
INTRA_SPLIT = "2025-03-01"    # intraday only 2023-09+, ~1.5yr IS / ~1.3yr OOS

VN30 = ["VNINDEX", "VNM", "FPT", "HPG", "VCB", "VIC", "MWG", "SSI", "STB",
        "MBB", "TCB", "ACB", "CTG", "BID", "GAS", "VND", "VHM", "MSN", "VJC",
        "VPB", "SAB", "PLX", "POW", "GVR", "VRE", "HDB", "BVH"]
LIQ5M = ["VNINDEX", "VNM", "FPT", "HPG", "VCB", "VIC", "SSI", "MWG"]

INTRADAY_SETUPS = S.__dict__  # not used; explicit lists below
INTRA = ["brooks_h2l2", "brooks_breakout_pb", "brooks_range_fade",
         "brooks_wedge_rev", "volman_dd", "volman_bb", "volman_irb",
         "volman_pbpb"]
DAILY = ["brooks_h2l2", "brooks_breakout_pb", "brooks_range_fade",
         "brooks_wedge_rev"]


def run_tf(tf, syms, split, setup_names):
    """Pool all symbols per setup/segment; compute pooled net/gross + a
    trade-weighted drift percentile (benchmark run per-symbol, n-weighted)."""
    # collect per (setup,seg): list of (df, trades)
    store = {(s, seg): [] for s in setup_names for seg in ("IS", "OOS")}
    for sym in syms:
        try:
            dfa = P.load_symbol("stock_vn", sym, tf)
        except FileNotFoundError:
            continue
        for seg, d in zip(("IS", "OOS"), P.split_df(dfa, split)):
            if len(d) < 250:
                continue
            for name in setup_names:
                sigs = getattr(S, name)(d, tf if tf != "1d" else "1d")
                trades, net = P.run_backtest(d, sigs, VN_COST)
                if trades:
                    store[(name, seg)].append((d, trades))
    rows = []
    for (name, seg), lst in store.items():
        if not lst:
            continue
        all_tr = [t for _, tr in lst for t in tr]
        gross = np.array([t.gross() for t in all_tr])
        net = gross - 2 * VN_COST * 1e-4
        n = len(all_tr)
        # trade-weighted drift percentile: run benchmark per symbol
        pcts, ns = [], []
        for d, tr in lst:
            nn = np.array([t.gross() - 2 * VN_COST * 1e-4 for t in tr])
            b = P.random_entry_percentile(d, tr, nn, VN_COST, n_draws=400, seed=5)
            if not np.isnan(b["pctile_mean"]):
                pcts.append(b["pctile_mean"] * len(tr)); ns.append(len(tr))
        drift = float(np.nansum(pcts) / sum(ns)) if ns else np.nan
        # sharpe (per-trade, annualized by trades/yr estimate)
        eq = np.cumprod(1 + net)
        peak = np.maximum.accumulate(eq)
        mdd = float(np.max(1 - eq / peak))
        wins, losses = net[net > 0], net[net < 0]
        pf = float(wins.sum() / -losses.sum()) if losses.sum() < 0 else np.inf
        sharpe = float(net.mean() / net.std() * np.sqrt(n / (len(lst) or 1))) \
            if net.std() > 0 else 0.0
        rows.append(dict(tf=tf, setup=name, seg=seg, n=n,
                         gross_bps=round(gross.mean() * 1e4, 2),
                         net_bps=round(net.mean() * 1e4, 2),
                         win=round((net > 0).mean(), 3), pf=round(pf, 2),
                         mdd=round(mdd, 3),
                         net_ret=round(float(eq[-1] - 1), 3),
                         drift_pct=round(drift, 1)))
    return rows


def main():
    allrows = []
    allrows += run_tf("1d", VN30, DAILY_SPLIT, DAILY)
    allrows += run_tf("1h", VN30, INTRA_SPLIT, INTRA)
    allrows += run_tf("15m", VN30, INTRA_SPLIT, INTRA)
    allrows += run_tf("5m", LIQ5M, INTRA_SPLIT, INTRA)
    df = pd.DataFrame(allrows).sort_values(["tf", "setup", "seg"])
    df.to_csv("./research/priceaction-fable/"
              "vn_results.csv", index=False)
    for _, r in df.iterrows():
        print(f"{r.tf:3s} {r.setup:18s} {r.seg:3s} n={r.n:5d} "
              f"gross={r.gross_bps:8.1f} net={r.net_bps:8.1f} "
              f"pf={r.pf:5.2f} win={r.win:5.2f} drift={r.drift_pct:5.1f}",
              flush=True)
    print("saved vn_results.csv", len(df))


if __name__ == "__main__":
    main()
