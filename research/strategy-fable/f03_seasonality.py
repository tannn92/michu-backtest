"""Idea 3: crypto seasonality scan. Hour-of-day, day-of-week, weekend,
around funding timestamps (00/08/16 UTC). Close-to-close hourly returns,
reported IS vs OOS separately (consistency = the test).
"""
import numpy as np
import pandas as pd
from lib import load_candles, split_is_oos

pd.set_option("display.width", 220)

for sym in ["BTC", "ETH"]:
    px = load_candles(sym, "1h")
    r = (px["close"] / px["close"].shift() - 1).rename("r")
    d = pd.DataFrame({"r": r})
    d["hod"] = d.index.hour
    d["dow"] = d.index.dayofweek
    d_is, d_oos = split_is_oos(d)

    def agg(dd, key):
        g = dd.groupby(key)["r"]
        return pd.DataFrame({"mean_bps": g.mean() * 1e4, "t": g.mean() / g.sem(), "n": g.size()})

    print(f"\n===== {sym} hour-of-day (bps/h) =====")
    a, b = agg(d_is, "hod"), agg(d_oos, "hod")
    cmp = pd.concat([a.add_suffix("_IS"), b.add_suffix("_OOS")], axis=1)
    print(cmp.round(2).to_string())
    print(f"\n===== {sym} day-of-week (bps/h, 0=Mon) =====")
    a, b = agg(d_is, "dow"), agg(d_oos, "dow")
    print(pd.concat([a.add_suffix("_IS"), b.add_suffix("_OOS")], axis=1).round(2).to_string())
