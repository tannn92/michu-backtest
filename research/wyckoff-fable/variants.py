"""Pre-declared sensitivity variants (robustness of the null, not tuning):

  base      : book rules, book management        (already run)
  novol     : same structure, volume filters OFF (does the effort layer help?)
  simple    : book rules, exit 100% at the opposite range end (min objective)
  novol+simple

For each variant, pooled per-class stats and IS/OOS breakdown.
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

JOBS = ([("stock", s, "1d") for s in STOCKS] +
        [("binance", s, tf) for s in CRYPTO_MAJOR for tf in ("1d", "4h")] +
        [("binance", s, tf) for s in CRYPTO_ALTS for tf in ("1d", "4h")])


def run_variant(name, use_vol, mgmt):
    p = dict(W.P)
    p["USE_VOL"] = use_vol
    all_t = []
    for kind, sym, tf in JOBS:
        try:
            df = get_df(kind, sym, tf)
        except FileNotFoundError:
            continue
        sigs = W.detect_signals(df, p)
        t = W.run_backtest(df, sigs, p, mgmt=mgmt)
        if len(t):
            t["kind"], t["symbol"], t["tf"] = kind, sym, tf
            split = SPLITS["stock"] if kind == "stock" else SPLITS["crypto"]
            t["period"] = np.where(t["entry_dt"] < split, "IS", "OOS")
            all_t.append(t)
    t = pd.concat(all_t, ignore_index=True)
    t["cls"] = np.where(t["kind"] == "stock", "stock", "crypto")
    rows = []
    for cls in ["stock", "crypto"]:
        for period in ["IS", "OOS", "ALL"]:
            for side, sn in [(None, "all"), (1, "long"), (-1, "short")]:
                sub = t[t["cls"] == cls]
                if period != "ALL":
                    sub = sub[sub["period"] == period]
                if side is not None:
                    sub = sub[sub["side"] == side]
                r = sub["net_ret"].values
                if len(r) == 0:
                    continue
                wins, losses = r[r > 0], r[r <= 0]
                pf = wins.sum() / abs(losses.sum()) if len(losses) and losses.sum() != 0 else np.inf
                rows.append(dict(variant=name, cls=cls, period=period, side=sn,
                                 n=len(r), win_rate=float((r > 0).mean()),
                                 avg_net_bps=float(r.mean() * 1e4),
                                 profit_factor=float(pf),
                                 avg_R=float(sub["r_mult"].mean()),
                                 t_stat=float(r.mean() / (r.std(ddof=1) / np.sqrt(len(r)))) if len(r) > 2 and r.std() > 0 else np.nan))
    return t, pd.DataFrame(rows)


def main():
    frames = []
    for name, uv, mg in [("base", True, "book"), ("novol", False, "book"),
                         ("simple", True, "simple"),
                         ("novol_simple", False, "simple")]:
        t, rows = run_variant(name, uv, mg)
        frames.append(rows)
        print(f"== {name}: total trades {len(t)}")
    res = pd.concat(frames, ignore_index=True)
    res.to_csv(os.path.join(OUT, "variants.csv"), index=False)
    pd.set_option("display.width", 220)
    print(res[res["side"] != "all"].round(2).to_string(index=False))


if __name__ == "__main__":
    main()
