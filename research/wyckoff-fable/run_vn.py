"""Run the SAME clean-room Wyckoff engine on Vietnamese stocks.

Reuses wyckoff_lib.py unchanged (detector, backtest, metrics). Only overrides:
  - cost = 0.25%/side (VN brokerage + sell tax) -> W.COST_SIDE
  - universe = data_store/stock_vn/<SYM>/1d
  - IS/OOS split at 2020-01-01 (IS 2009-2019, OOS 2020-2026)

Keeps every honesty control: no look-ahead (t -> t+1 open), IS/OOS,
drift-matched bootstrap (must beat random entry of same sym/period/side/dur),
gross vs net, buy&hold, n>=30 gating in the verdict.
"""
import os
import sys
from collections import Counter

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wyckoff_lib as W

# ---- VN cost override (0.25%/side) --------------------------------------
W.FEE_SIDE = 0.0025
W.SLIP_SIDE = 0.0
W.COST_SIDE = 0.0025

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results_vn")
os.makedirs(OUT, exist_ok=True)

SPLIT = pd.Timestamp("2020-01-01")
KIND = "stock_vn"
SYMS = ["VNINDEX", "VNM", "FPT", "HPG", "VCB", "VIC", "MWG", "SSI", "STB",
        "MBB", "TCB", "ACB", "CTG", "BID", "GAS", "VND", "VHM", "MSN", "VJC",
        "VPB", "SAB", "PLX", "POW", "GVR", "VRE", "HDB", "BVH"]

_dfs = {}
def df_for(sym):
    if sym not in _dfs:
        _dfs[sym] = W.add_indicators(W.load_symbol(KIND, sym, "1d"))
    return _dfs[sym]


def build_trades():
    all_t, sig_rows, per_sym = [], [], []
    for sym in SYMS:
        df = df_for(sym)
        sigs = W.detect_signals(df)
        t = W.run_backtest(df, sigs)
        cnt = Counter(s.setup for s in sigs)
        sig_rows.append(dict(symbol=sym, bars=len(df), **cnt))
        if len(t):
            t["symbol"], t["kind"], t["tf"] = sym, KIND, "1d"
            t["period"] = np.where(t["entry_dt"] < SPLIT, "IS", "OOS")
            all_t.append(t)
        # per-symbol vs buy&hold (net, full period)
        s = W.summarize(t, df, "1d_stock", ret_col="net_ret")
        s.update(symbol=sym, **{f"bh_{k}": v for k, v in W.buy_hold(df).items()})
        per_sym.append(s)
        print(f"{sym:9s} bars={len(df)} signals={dict(cnt)} trades={len(t)}")
    trades = pd.concat(all_t, ignore_index=True) if all_t else pd.DataFrame()
    pd.DataFrame(sig_rows).to_csv(os.path.join(OUT, "signal_counts.csv"), index=False)
    pd.DataFrame(per_sym).to_csv(os.path.join(OUT, "per_symbol.csv"), index=False)
    trades.to_csv(os.path.join(OUT, "trades.csv"), index=False)
    return trades


def pooled(trades):
    rows = []
    def agg(sub, label):
        for col, tag in [("gross_ret", "gross"), ("net_ret", "net")]:
            r = sub[col].values
            if len(r) == 0:
                continue
            wins, loss = r[r > 0], r[r <= 0]
            pf = wins.sum() / abs(loss.sum()) if len(loss) and loss.sum() != 0 else np.inf
            eq = np.cumprod(1 + r)
            peak = np.maximum.accumulate(eq)
            mdd = float(np.max(1 - eq / peak)) if len(eq) else 0.0
            rows.append(dict(bucket=label, cost=tag, n=len(r),
                             win_rate=float((r > 0).mean()),
                             avg_ret_bps=float(r.mean() * 1e4),
                             med_ret_bps=float(np.median(r) * 1e4),
                             profit_factor=float(pf),
                             avg_R=float(sub["r_mult"].mean()),
                             max_dd=mdd,
                             t_stat=float(r.mean() / (r.std(ddof=1) / np.sqrt(len(r))))
                             if len(r) > 2 and r.std() > 0 else np.nan))
    for period in ["IS", "OOS", "ALL"]:
        sub_p = trades if period == "ALL" else trades[trades["period"] == period]
        agg(sub_p, f"vn|{period}|all")
        for side, sn in [(1, "long"), (-1, "short")]:
            agg(sub_p[sub_p["side"] == side], f"vn|{period}|{sn}")
        for setup in sorted(sub_p["setup"].unique()):
            agg(sub_p[sub_p["setup"] == setup], f"vn|{period}|{setup}")
    pd.DataFrame(rows).to_csv(os.path.join(OUT, "pooled.csv"), index=False)
    return pd.DataFrame(rows)


def matched_bootstrap(sub, n_boot=2000, seed=11):
    """Random entries matched on symbol, period, side, duration."""
    rng = np.random.default_rng(seed)
    groups = []
    for _, t in sub.iterrows():
        d = df_for(t["symbol"])
        if t["period"] == "IS":
            lo_i, hi_i = 30, int((d["dt"] < SPLIT).sum()) - 1
        else:
            lo_i, hi_i = int((d["dt"] < SPLIT).sum()) + 1, len(d) - 1
        dur = int(t["bars_held"])
        hi_valid = hi_i - dur - 1
        if hi_valid <= lo_i:
            continue
        groups.append((d["open"].values, d["close"].values, lo_i, hi_valid,
                       dur, int(t["side"])))
    if not groups:
        return dict()
    means = np.empty(n_boot)
    for b in range(n_boot):
        tot = 0.0
        for o, c, lo_i, hi_valid, dur, side in groups:
            i = rng.integers(lo_i, hi_valid + 1)
            tot += side * (c[i + dur] / o[i + 1] - 1) - 2 * W.COST_SIDE
        means[b] = tot / len(groups)
    actual = sub["net_ret"].mean()
    return dict(n=len(groups), actual_bps=float(actual * 1e4),
                boot_mean_bps=float(means.mean() * 1e4),
                boot_std_bps=float(means.std() * 1e4),
                excess_bps=float((actual - means.mean()) * 1e4),
                p_better_than_random=float((means >= actual).mean()))


def bootstraps(trades):
    rows = []
    buckets = [(None, "ALL"), (1, "ALL"), (-1, "ALL"),
               (1, "IS"), (1, "OOS"), (-1, "IS"), (-1, "OOS")]
    for side, period in buckets:
        sub = trades if period == "ALL" else trades[trades["period"] == period]
        if side is not None:
            sub = sub[sub["side"] == side]
        if len(sub) == 0:
            continue
        r = matched_bootstrap(sub)
        r.update(bucket=f"vn|{'all' if side is None else ('long' if side==1 else 'short')}|{period}")
        rows.append(r)
        print(r)
    # per-setup where n>=20
    for setup in sorted(trades["setup"].unique()):
        for period in ["ALL", "IS", "OOS"]:
            sub = trades[trades["setup"] == setup]
            if period != "ALL":
                sub = sub[sub["period"] == period]
            if len(sub) < 20:
                continue
            r = matched_bootstrap(sub)
            r.update(bucket=f"vn|{setup}|{period}")
            rows.append(r)
            print(r)
    pd.DataFrame(rows).to_csv(os.path.join(OUT, "matched_bootstrap.csv"), index=False)
    return pd.DataFrame(rows)


def main():
    trades = build_trades()
    print(f"\nTotal VN trades: {len(trades)}")
    p = pooled(trades)
    pd.set_option("display.width", 240)
    print("\n== POOLED ==")
    print(p[["bucket", "cost", "n", "win_rate", "avg_ret_bps", "profit_factor",
             "avg_R", "max_dd", "t_stat"]].round(3).to_string(index=False))
    print("\n== DRIFT-MATCHED BOOTSTRAP ==")
    bootstraps(trades)


if __name__ == "__main__":
    main()
