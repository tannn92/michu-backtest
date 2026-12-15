"""Idea 2: ETH/BTC relative value. Signal scan first (info test), then trade sim.
Ratio = ETH close / BTC close (1h). Signals:
  MR: z-score of log-ratio vs rolling {7d, 30d, 90d} -> expect reversion?
  MOM: ratio return over {7d, 30d, 90d} -> continuation?
Forward: ratio log-return at {24h, 72h, 168h}.
Dollar-neutral spread trade: gross = d * fwd_ratio_ret (long ETH short BTC when d=+1).
Costs: 2 legs x maker 1.5bp x 2 sides = 6bps RT (maker both legs, close-to-close proxy
for scan; honest fill sim after if signal exists). Funding differential included in trade sim.
"""
import numpy as np
import pandas as pd
from lib import load_candles, load_funding, split_is_oos

pd.set_option("display.width", 220)

btc = load_candles("BTC", "1h")
eth = load_candles("ETH", "1h")
ix = btc.index.intersection(eth.index)
ratio = np.log(eth.loc[ix, "close"] / btc.loc[ix, "close"]).rename("lr")

out = {}
for hz in [24, 72, 168]:
    out[f"fwd{hz}"] = ratio.shift(-hz) - ratio
fwd = pd.DataFrame(out)

print("=== ratio autocorr diagnostics (IS) ===")
for look in [24 * 7, 24 * 30, 24 * 90]:
    z = (ratio - ratio.rolling(look).mean()) / ratio.rolling(look).std()
    mom = ratio - ratio.shift(look)
    for name, sig in [(f"z{look//24}d", z), (f"mom{look//24}d", mom)]:
        d = pd.concat([sig.rename("s"), fwd], axis=1).dropna()
        d_is, d_oos = split_is_oos(d)
        # quintile buckets on IS
        q = pd.qcut(d_is["s"], 5, labels=["q1", "q2", "q3", "q4", "q5"])
        g = d_is.groupby(q, observed=True)[list(out)].mean() * 1e4
        n = d_is.groupby(q, observed=True).size()
        print(f"\n-- {name} (IS) fwd ratio-ret bps by signal quintile --")
        print(pd.concat([g.round(1), n.rename("n")], axis=1).to_string())
        # simple IC
        for lbl, dd in [("IS", d_is), ("OOS", d_oos)]:
            ics = {h: dd["s"].rank().corr(dd[h].rank()) for h in out}
            print(f"   {lbl} spearman IC: " + " ".join(f"{h}={v:+.3f}" for h, v in ics.items()))
