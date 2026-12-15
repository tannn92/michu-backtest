"""Idea 1 scan: does funding rate predict forward returns? Event-study style.
Bucket current 8h funding (and rolling sums) by rolling percentile; forward
close-to-close returns at several horizons. IS only (pre 2024-07)."""
import numpy as np
import pandas as pd
from lib import load_candles, load_funding, split_is_oos

pd.set_option("display.width", 200)

for sym in ["BTC", "ETH"]:
    px = load_candles(sym, "1h")
    fund = load_funding(sym, "binance")
    # align funding to hourly index (funding known at its timestamp)
    f = fund.reindex(px.index).ffill()
    f8 = fund.rolling(3).sum().reindex(px.index).ffill()    # 24h sum
    f21 = fund.rolling(21).sum().reindex(px.index).ffill()  # 7d sum
    c = px["close"]
    out = {}
    for hz in [8, 24, 72, 168]:
        out[f"fwd{hz}h"] = c.shift(-hz) / c - 1
    fwd = pd.DataFrame(out, index=px.index)
    # rolling percentile of funding vs past 90d to avoid lookahead in bucketing
    for name, sig in [("f_now", f), ("f_24h", f8), ("f_7d", f21)]:
        rp = sig.rolling(90 * 24).rank(pct=True)
        d = pd.concat([rp.rename("rp"), fwd], axis=1).dropna()
        d_is, _ = split_is_oos(d)
        b = pd.cut(d_is["rp"], [0, 0.05, 0.2, 0.8, 0.95, 1.0],
                   labels=["p0-5", "p5-20", "p20-80", "p80-95", "p95-100"])
        g = d_is.groupby(b, observed=True)[list(out)].mean() * 1e4
        cnt = d_is.groupby(b, observed=True).size()
        print(f"\n== {sym} {name} (IS, fwd ret bps by funding pctile bucket) ==")
        print(pd.concat([g.round(1), cnt.rename("n")], axis=1).to_string())
