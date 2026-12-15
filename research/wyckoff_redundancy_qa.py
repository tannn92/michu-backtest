"""QA close lock#10 (redundancy vs trend-overlay) structurally on BTC/ETH — no Data needed.
For each S1/S2-long entry, flag whether trend-overlay would ALREADY be long (close>SMA200 at
entry-decision bar, causal). Overlap ~100% => Wyckoff-long is a sparser expression of the same
with-trend regime = redundant by construction (regardless of tiny n)."""
import sys, glob
import numpy as np, pandas as pd
sys.path.insert(0, ".")
from research.wyckoff_swing_qa import daily, indicators, find_trades

for sym in (sys.argv[1:] or ["BTC", "ETH"]):
    d = indicators(daily(sym))
    d["sma200"] = d["close"].rolling(200).mean()
    # overlay long-regime decided on prior close (causal, same as trend-overlay shift(1))
    reg_long = (d["close"] > d["sma200"]).shift(1)
    trades = find_trades(d)
    rows = []
    for fam, dte, r in trades:
        # entry decision uses info up to bar before entry; reg_long already shift(1) => at entry date
        inreg = bool(reg_long.get(dte, False))
        rows.append((fam, dte, r, inreg))
    df = pd.DataFrame(rows, columns=["fam", "date", "R", "in_overlay_long"])
    print(f"\n===== {sym} lock#10 redundancy: Wyckoff-long entries vs overlay long-regime =====")
    for fam in ["S1_spring", "S2_sos", "POOL"]:
        sub = df if fam == "POOL" else df[df.fam == fam]
        n = len(sub)
        if n == 0:
            print(f"  {fam:10} n=0"); continue
        ov = sub.in_overlay_long.mean()
        print(f"  {fam:10} n={n:3d}  in_overlay_long={ov*100:4.0f}%  expR={sub.R.mean():+.2f}")
