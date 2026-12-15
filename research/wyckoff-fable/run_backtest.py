"""Run the clean-room Wyckoff backtest across stocks and crypto.

Splits:
  stocks 1d : IS 2016-07..2021-12 | OOS 2022-01..2026-06
  BTC/ETH 4h & 1d : IS 2020-01..2023-12 | OOS 2024-01..2026-06
  alts (SOL XRP AAVE NEAR JTO WLD ZEC) 1d & 4h(from 1h) : pure OOS 2025..2026
"""
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wyckoff_lib as W

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
os.makedirs(OUT, exist_ok=True)

STOCKS = ["AAPL", "AMZN", "MSFT", "GOOGL", "META", "NVDA", "TSLA",
          "SPY", "QQQ", "JPM", "V", "WMT", "JNJ", "XOM"]
CRYPTO_MAJOR = ["BTC", "ETH"]
CRYPTO_ALTS = ["SOL", "XRP", "AAVE", "NEAR", "JTO", "WLD", "ZEC"]

SPLITS = {
    "stock": pd.Timestamp("2022-01-01"),
    "crypto": pd.Timestamp("2024-01-01"),
}


def get_df(kind, sym, tf):
    if kind == "binance" and tf == "4h" and sym in CRYPTO_ALTS:
        raw = W.load_symbol("binance", sym, "1h")
        df = W.resample_ohlcv(raw, "4h")
    else:
        df = W.load_symbol(kind, sym, tf)
    return W.add_indicators(df)


def process(kind, sym, tf, tf_key, split_ts):
    df = get_df(kind, sym, tf)
    sigs = W.detect_signals(df)
    trades = W.run_backtest(df, sigs)
    rows = []
    tr_rows = []
    if len(trades):
        trades["symbol"] = sym
        trades["tf"] = tf
        trades["kind"] = kind
        trades["period"] = np.where(trades["entry_dt"] < split_ts, "IS", "OOS") \
            if split_ts is not None else "OOS"
        tr_rows.append(trades)
    for period in ["IS", "OOS", "ALL"]:
        if period == "ALL":
            sub = trades
            dfp = df
        else:
            if split_ts is None and period == "IS":
                continue
            if split_ts is None:
                sub = trades
                dfp = df
            else:
                mask_df = (df["dt"] < split_ts) if period == "IS" else (df["dt"] >= split_ts)
                dfp = df[mask_df].reset_index(drop=True)
                sub = trades[trades["period"] == period] if len(trades) else trades
        if len(dfp) < 50:
            continue
        for ret_col, tag in [("gross_ret", "gross"), ("net_ret", "net")]:
            s = W.summarize(sub, dfp, tf_key, ret_col=ret_col)
            s.update(symbol=sym, kind=kind, tf=tf, period=period, cost=tag)
            if tag == "net":
                s.update({f"bh_{k}": v for k, v in W.buy_hold(dfp).items()})
                rb = W.random_baseline(dfp, sub if len(sub) else None)
                s.update({f"rb_{k}": v for k, v in rb.items()})
            rows.append(s)
    return rows, tr_rows, df, sigs


def main():
    all_rows = []
    all_trades = []
    sig_counts = []
    jobs = []
    for sym in STOCKS:
        jobs.append(("stock", sym, "1d", "1d_stock", SPLITS["stock"]))
    for sym in CRYPTO_MAJOR:
        jobs.append(("binance", sym, "1d", "1d", SPLITS["crypto"]))
        jobs.append(("binance", sym, "4h", "4h", SPLITS["crypto"]))
    for sym in CRYPTO_ALTS:
        jobs.append(("binance", sym, "1d", "1d", None))
        jobs.append(("binance", sym, "4h", "4h", None))

    for kind, sym, tf, tf_key, split in jobs:
        try:
            rows, tr, df, sigs = process(kind, sym, tf, tf_key, split)
        except FileNotFoundError as e:
            print("skip", e)
            continue
        all_rows += rows
        all_trades += tr
        from collections import Counter
        cnt = Counter(s.setup for s in sigs)
        sig_counts.append(dict(kind=kind, symbol=sym, tf=tf, bars=len(df),
                               **cnt))
        print(f"{kind}/{sym}/{tf}: bars={len(df)} signals={dict(cnt)} "
              f"trades={sum(len(t) for t in tr)}")

    res = pd.DataFrame(all_rows)
    res.to_csv(os.path.join(OUT, "summary_per_symbol.csv"), index=False)
    trades = pd.concat(all_trades, ignore_index=True) if all_trades else pd.DataFrame()
    trades.to_csv(os.path.join(OUT, "trades.csv"), index=False)
    pd.DataFrame(sig_counts).to_csv(os.path.join(OUT, "signal_counts.csv"),
                                    index=False)

    # ---- pooled analyses -------------------------------------------------
    pooled = []
    if len(trades):
        def agg(sub, label):
            for ret_col, tag in [("gross_ret", "gross"), ("net_ret", "net")]:
                r = sub[ret_col].values
                if len(r) == 0:
                    continue
                wins, losses = r[r > 0], r[r <= 0]
                pf = wins.sum() / abs(losses.sum()) if len(losses) and losses.sum() != 0 else np.inf
                pooled.append(dict(
                    bucket=label, cost=tag, n=len(r),
                    win_rate=float((r > 0).mean()),
                    avg_ret_bps=float(r.mean() * 1e4),
                    med_ret_bps=float(np.median(r) * 1e4),
                    profit_factor=float(pf),
                    avg_R=float(sub["r_mult"].mean()),
                    t_stat=float(r.mean() / (r.std(ddof=1) / np.sqrt(len(r)))) if len(r) > 2 and r.std() > 0 else np.nan,
                ))

        trades["cls"] = np.where(trades["kind"] == "stock", "stock", "crypto")
        for cls in ["stock", "crypto"]:
            sub_c = trades[trades["cls"] == cls]
            for period in ["IS", "OOS", "ALL"]:
                sub_p = sub_c if period == "ALL" else sub_c[sub_c["period"] == period]
                agg(sub_p, f"{cls}|{period}|all")
                for side, sname in [(1, "long"), (-1, "short")]:
                    agg(sub_p[sub_p["side"] == side], f"{cls}|{period}|{sname}")
                for setup in sorted(sub_p["setup"].unique()):
                    agg(sub_p[sub_p["setup"] == setup], f"{cls}|{period}|{setup}")
        agg(trades, "everything|ALL|all")
    pd.DataFrame(pooled).to_csv(os.path.join(OUT, "pooled.csv"), index=False)
    print("\nwrote results to", OUT)


if __name__ == "__main__":
    main()
