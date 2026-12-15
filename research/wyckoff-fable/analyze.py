"""Drift-matched bootstrap analysis + spot checks.

Key honesty test: are Wyckoff entries better than RANDOM entries of the
same symbol, same period, same direction, and same holding duration?
This controls for the underlying drift (e.g. long-anything-2016-2026
in mega-cap tech made money).
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wyckoff_lib as W
from run_backtest import get_df, SPLITS, STOCKS, CRYPTO_MAJOR, CRYPTO_ALTS

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results")

trades = pd.read_csv(os.path.join(OUT, "trades.csv"), parse_dates=["entry_dt", "exit_dt"])
trades["cls"] = np.where(trades["kind"] == "stock", "stock", "crypto")

# cache dataframes
_dfs = {}
def df_for(kind, sym, tf):
    key = (kind, sym, tf)
    if key not in _dfs:
        _dfs[key] = get_df(kind, sym, tf)
    return _dfs[key]


def split_ts_for(kind):
    return SPLITS["stock"] if kind == "stock" else SPLITS["crypto"]


def matched_bootstrap(sub: pd.DataFrame, n_boot=2000, seed=11):
    """For each real trade, draw a random entry bar in the same symbol/tf
    restricted to the same period (IS/OOS), same side, same duration.
    Compare mean net return of the strategy vs the bootstrap distribution."""
    rng = np.random.default_rng(seed)
    # Precompute per (symbol, tf, period): arrays of open/close and valid idx
    groups = []
    for _, t in sub.iterrows():
        d = df_for(t["kind"], t["symbol"], t["tf"])
        st = split_ts_for(t["kind"])
        if t["period"] == "IS":
            lo_i, hi_i = 30, int((d["dt"] < st).sum()) - 1
        else:
            lo_i, hi_i = int((d["dt"] < st).sum()) + 1, len(d) - 1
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
    return dict(n=len(groups),
                actual_bps=float(actual * 1e4),
                boot_mean_bps=float(means.mean() * 1e4),
                boot_std_bps=float(means.std() * 1e4),
                excess_bps=float((actual - means.mean()) * 1e4),
                p_better_than_random=float((means >= actual).mean()))


def main():
    rows = []
    buckets = [
        ("stock", None, "ALL"), ("stock", 1, "ALL"), ("stock", -1, "ALL"),
        ("stock", 1, "IS"), ("stock", 1, "OOS"),
        ("stock", -1, "IS"), ("stock", -1, "OOS"),
        ("crypto", None, "ALL"), ("crypto", 1, "ALL"), ("crypto", -1, "ALL"),
        ("crypto", 1, "IS"), ("crypto", 1, "OOS"),
        ("crypto", -1, "IS"), ("crypto", -1, "OOS"),
    ]
    for cls, side, period in buckets:
        sub = trades[trades["cls"] == cls]
        if side is not None:
            sub = sub[sub["side"] == side]
        if period != "ALL":
            sub = sub[sub["period"] == period]
        if len(sub) == 0:
            continue
        r = matched_bootstrap(sub)
        r.update(bucket=f"{cls}|{'all' if side is None else ('long' if side==1 else 'short')}|{period}")
        rows.append(r)
        print(rows[-1])

    # setup-level for the promising pockets
    for cls, setup, period in [("stock", "buec", "ALL"), ("stock", "spring_test", "ALL"),
                               ("stock", "buec", "IS"), ("stock", "buec", "OOS"),
                               ("stock", "spring_test", "IS"), ("stock", "spring_test", "OOS"),
                               ("crypto", "spring_test", "IS"), ("crypto", "spring_test", "OOS"),
                               ("crypto", "utad_test", "IS"), ("crypto", "utad_test", "OOS")]:
        sub = trades[(trades["cls"] == cls) & (trades["setup"] == setup)]
        if period != "ALL":
            sub = sub[sub["period"] == period]
        if len(sub) < 5:
            continue
        r = matched_bootstrap(sub)
        r.update(bucket=f"{cls}|{setup}|{period}")
        rows.append(r)
        print(rows[-1])

    pd.DataFrame(rows).to_csv(os.path.join(OUT, "matched_bootstrap.csv"), index=False)


if __name__ == "__main__":
    main()
