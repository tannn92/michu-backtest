"""Run all setups across markets, IS/OOS, with drift-matched benchmark.
Outputs results.csv + prints a table. Independent build (no team code)."""

import sys, json
import numpy as np
import pandas as pd

sys.path.insert(0, "./research/priceaction-fable")
import pa_lib as P
import setups as S

CRYPTO_COST = 4.5   # bps per side (taker fee)
STOCK_COST = 3.0    # bps per side (1bp fee + 2bp slippage)

CRYPTO_SPLIT = "2024-01-01"
STOCK_SPLIT = "2023-01-01"

UNIVERSE = [
    ("binance", "BTC", "15m", CRYPTO_COST, CRYPTO_SPLIT),
    ("binance", "ETH", "15m", CRYPTO_COST, CRYPTO_SPLIT),
    ("binance", "BTC", "5m", CRYPTO_COST, CRYPTO_SPLIT),
    ("binance", "ETH", "5m", CRYPTO_COST, CRYPTO_SPLIT),
    ("binance", "BTC", "1d", CRYPTO_COST, CRYPTO_SPLIT),
    ("binance", "ETH", "1d", CRYPTO_COST, CRYPTO_SPLIT),
] + [
    ("stock", sym, "1d", STOCK_COST, STOCK_SPLIT)
    for sym in ["SPY", "QQQ", "AAPL", "MSFT", "NVDA", "TSLA", "AMZN",
                "GOOGL", "META", "JPM", "JNJ", "XOM", "WMT", "V"]
]

# which setups run on which timeframe
INTRADAY_SETUPS = ["brooks_h2l2", "brooks_breakout_pb", "brooks_range_fade",
                   "brooks_wedge_rev", "volman_dd", "volman_bb", "volman_irb",
                   "volman_pbpb"]
DAILY_SETUPS = ["brooks_h2l2", "brooks_breakout_pb", "brooks_range_fade",
                "brooks_wedge_rev"]


def main(only=None):
    rows = []
    for kind, sym, tf, cost, split in UNIVERSE:
        df_all = P.load_symbol(kind, sym, tf)
        segs = dict(zip(("IS", "OOS"), P.split_df(df_all, split)))
        setup_names = DAILY_SETUPS if tf == "1d" else INTRADAY_SETUPS
        if only:
            setup_names = [s for s in setup_names if s in only]
        for seg_name, df in segs.items():
            if len(df) < 300:
                continue
            bh = P.buy_hold(df, cost)
            for name in setup_names:
                fn = getattr(S, name)
                sigs = fn(df, tf)
                trades, net = P.run_backtest(df, sigs, cost)
                m = P.metrics(trades, net, df, tf)
                bench = P.random_entry_percentile(df, trades, net, cost)
                rows.append(dict(setup=name, market=f"{sym}-{tf}",
                                 kind=kind, seg=seg_name, bh=round(bh, 3),
                                 **{k: (round(v, 3) if isinstance(v, float) else v)
                                    for k, v in {**m, **bench}.items()}))
                r = rows[-1]
                print(f"{name:20s} {sym:6s} {tf:3s} {seg_name:3s} "
                      f"n={r.get('n',0):5d} net={r.get('net_ret',0):8.3f} "
                      f"avg={r.get('avg_net_bps',0):7.1f}bps "
                      f"pf={r.get('pf',0):5.2f} wr={r.get('win_rate',0):5.2f} "
                      f"pct={r.get('pctile_mean',float('nan')):5.1f}",
                      flush=True)
    out = pd.DataFrame(rows)
    out.to_csv("./research/priceaction-fable/results.csv",
               index=False)
    print("saved results.csv", len(out))


if __name__ == "__main__":
    main(only=sys.argv[1].split(",") if len(sys.argv) > 1 else None)
