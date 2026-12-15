"""Campaign 5 diagnostic: is the MN cross-sectional momentum 2026 inversion a
temporary momentum-crash (Daniel-Moskowitz) or structural death?
Reuse f14 engine. Build daily MN winners-minus-losers P&L (lb7 skip7 rebal7),
map full-history drawdowns, and condition on market-state variables.
"""
import numpy as np
import pandas as pd
from f14_xsec import load_panel, xsec_backtest, MAKER

pd.set_option("display.width", 220)
px = load_panel("1d")

# 1. Full-history daily MN momentum P&L (net maker)
strat, ew, to = xsec_backtest(px, 7, skip=7, rebal=7, mode="mom", cost=MAKER)
strat = strat.dropna()
strat = strat[strat.index >= pd.Timestamp("2020-06-01", tz="UTC")]  # need >=6 coins

# yearly
print("=== Yearly MN momentum (lb7 skip7 rb7, net maker) ===")
yr = strat.groupby(strat.index.year)
tab = pd.DataFrame({
    "annNet%": yr.apply(lambda r: r.mean() * 365 * 100),
    "Sharpe": yr.apply(lambda r: r.mean() / r.std() * np.sqrt(365) if r.std() > 0 else np.nan),
    "t": yr.apply(lambda r: r.mean() / (r.std() / np.sqrt(len(r)))),
    "n": yr.size(),
})
print(tab.round(2).to_string())

# 2. Drawdown / inversion episodes on the equity curve
eq = (1 + strat).cumprod()
peak = eq.cummax()
dd = eq / peak - 1
# identify DD episodes >5% depth
print("\n=== Drawdown episodes (>8% depth) ===")
in_dd = dd < -0.001
episodes = []
start = None
for i, (t, v) in enumerate(dd.items()):
    if v < -0.001 and start is None:
        start = t
    elif v >= -0.001 and start is not None:
        seg = dd[start:t]
        episodes.append((start, seg.idxmin(), t, seg.min()))
        start = None
if start is not None:
    seg = dd[start:]
    episodes.append((start, seg.idxmin(), dd.index[-1], seg.min()))
big = [e for e in episodes if e[3] < -0.08]
for s, trough, e, depth in big:
    dur = (e - s).days
    print(f"  {s.date()} -> trough {trough.date()} -> {e.date()} | depth {depth*100:.1f}% dur {dur}d")

# rolling 60d Sharpe to see the fade/cycle shape
roll = strat.rolling(90).mean() / strat.rolling(90).std() * np.sqrt(365)
print("\n=== rolling 90d annualized Sharpe, quarterly samples ===")
q = roll.resample("QE").last().dropna()
print(q.round(2).to_string())
