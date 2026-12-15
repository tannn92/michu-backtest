"""SECONDARY (pre-declared as robustness-only, cannot rescue a KILL): 4h bars,
NATIVE 4h horizons (W=20 bars ~3.3d, M=10 bars, N=20 bars, Nx=10 bars,
trailing quantile window 365*6=2190 bars). BTC+ETH only (SOL 4h parquet empty).
"""
from __future__ import annotations
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
import pandas as pd
from lib import (COST, EVAL_START, TRAIN_END, load, rolling_width,
                 trailing_quantile, breakout_desired, run_pnl, metrics, trade_stats)

OUT = os.path.dirname(os.path.abspath(__file__))
SYMS = ["BTC", "ETH"]
BARS_PER_DAY = 6
pd.set_option("display.width", 200)


def compression_4h(df, W=20, q=0.25, M=10):
    width = rolling_width(df, W)
    qlo = trailing_quantile(width, 365 * BARS_PER_DAY, q, 250 * BARS_PER_DAY)
    comp = np.where(np.isnan(width) | np.isnan(qlo), False, width <= qlo)
    run = np.zeros(len(df), dtype=int)
    for i in range(len(df)):
        run[i] = (run[i - 1] + 1) if (comp[i] and i > 0) else (1 if comp[i] else 0)
    return run >= M


def main():
    rows = []
    for sym in SYMS:
        df = load(sym, "4h")
        end = df["dt"].max()
        pro = compression_4h(df)
        for tag, gate in (("A_gated", pro), ("B_plain", None)):
            for side in ("long", "short"):
                d = breakout_desired(df, 20, 10, gate=gate, side=side)
                r, tr = run_pnl(df, d, COST)
                r = r[r["dt"] >= EVAL_START]
                for split, lo, hi in (("FULL", EVAL_START, end),
                                      ("TRAIN", EVAL_START, TRAIN_END),
                                      ("TEST", TRAIN_END, end)):
                    sub = r[(r["dt"] >= lo) & (r["dt"] <= hi)]
                    m = metrics(sub["ret"])
                    # 4h bars -> annualise with 6 bars/day
                    yrs = len(sub) / (365 * BARS_PER_DAY)
                    eq = float(np.cumprod(1 + sub["ret"].to_numpy())[-1]) if len(sub) else np.nan
                    cagr = eq ** (1 / yrs) - 1 if yrs > 0 and eq > 0 else np.nan
                    rows.append(dict(sym=sym, strat=tag, side=side, split=split,
                                     total_ret=m["total_ret"], cagr=cagr, maxdd=m["maxdd"],
                                     mar=cagr / abs(m["maxdd"]) if m["maxdd"] < 0 else np.nan,
                                     n_tr=trade_stats(tr, lo, hi).get("n", 0)))
    R = pd.DataFrame(rows)
    R.to_csv(f"{OUT}/secondary_4h.csv", index=False)
    print("=" * 110)
    print("SECONDARY 4h (native 4h horizons), NET 6.5bps/side, BTC+ETH, 2020-01..2026-06-29")
    print("=" * 110)
    for side in ("long", "short"):
        print(f"\n---- {side.upper()} ----")
        p = R[R["side"] == side].pivot_table(index=["sym", "split"], columns="strat",
                                             values=["total_ret", "mar", "n_tr"])
        print(p.round(3).to_string())


if __name__ == "__main__":
    main()
