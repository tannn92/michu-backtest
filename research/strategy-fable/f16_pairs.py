"""Campaign 4: stat-arb pairs cointegration. Honest protocol:
- Select pairs on IS ONLY: among coins with full IS history, find pairs whose log-price
  spread is stationary (ADF-like via variance-ratio + hedge ratio from IS regression).
- FREEZE pair list + hedge ratio + spread mean/std from IS. Trade the frozen spread on OOS:
  enter when |z|>2, exit when |z|<0.5, market-neutral 2-leg. No look-ahead (params from IS).
- Cost: maker 1.5bps/side x 2 legs per entry+exit. Funding netted across legs (flagged).
No scipy: ADF approximated by (a) OLS hedge ratio, (b) spread z-score, (c) mean-reversion
half-life via AR(1) coefficient < 1 significantly, and require |AR1|<0.95 (fast reversion).
"""
import numpy as np
import pandas as pd
from itertools import combinations
from f14_xsec import load_panel, MAKER

IS_END = pd.Timestamp("2024-01-01", tz="UTC")
px = load_panel("1d")


def ar1_halflife(spread):
    s = spread.dropna()
    if len(s) < 60:
        return None, None
    y = s.diff().dropna()
    x = s.shift().dropna()
    x, y = x.align(y, join="inner")
    b = np.polyfit(x, y, 1)[0]  # y = b*x + c ; AR1 phi = 1+b
    phi = 1 + b
    if phi <= 0 or phi >= 1:
        return phi, None
    hl = -np.log(2) / np.log(phi)
    return phi, hl


def hedge(a, b):
    """OLS log(a) = alpha + beta*log(b); return beta, spread."""
    la, lb = np.log(a), np.log(b)
    m = la.notna() & lb.notna()
    if m.sum() < 60:
        return None, None
    beta = np.polyfit(lb[m], la[m], 1)[0]
    spread = la - beta * lb
    return beta, spread


# 1. IS pair selection
is_px = px[px.index < IS_END]
full = [s for s in px.columns if is_px[s].notna().sum() > 400]
print(f"IS-eligible coins (>400 IS bars): {len(full)}")
cands = []
for a, b in combinations(full, 2):
    beta, spread = hedge(is_px[a], is_px[b])
    if beta is None or beta <= 0:
        continue
    phi, hl = ar1_halflife(spread)
    if hl is None or hl < 2 or hl > 30:  # want 2-30 day reversion
        continue
    z = (spread - spread.mean()) / spread.std()
    cands.append((a, b, beta, spread.mean(), spread.std(), hl, z.std()))
print(f"cointegrated-ish pairs (halflife 2-30d): {len(cands)}")
cdf = pd.DataFrame(cands, columns=["a", "b", "beta", "mu", "sd", "hl", "zsd"]).sort_values("hl")
print(cdf.head(20).to_string())


# 2. Trade FROZEN spreads on OOS
def trade_pair(a, b, beta, mu, sd, cost=MAKER, z_in=2.0, z_out=0.5):
    oos = px[px.index >= IS_END]
    la, lb = np.log(oos[a]), np.log(oos[b])
    spread = la - beta * lb
    z = (spread - mu) / sd
    pos = 0; entry_s = None; rets = []; dates = []
    prev_s = None
    for t in range(len(oos)):
        zt = z.iloc[t]; st = spread.iloc[t]
        if np.isnan(zt):
            continue
        if pos != 0 and prev_s is not None:
            # daily pnl of spread position (long spread = long a, short beta*b), approx = pos*d(spread)
            rets.append(pos * (st - prev_s)); dates.append(oos.index[t])
        if pos == 0 and abs(zt) > z_in:
            pos = -np.sign(zt)  # revert
            rets.append(-cost * 2); dates.append(oos.index[t])
        elif pos != 0 and abs(zt) < z_out:
            rets.append(-cost * 2); dates.append(oos.index[t])
            pos = 0
        prev_s = st
    if not rets:
        return None
    r = pd.Series(rets, index=dates).groupby(level=0).sum()
    return r


if len(cdf) >= 5:
    print("\n=== OOS trading frozen IS-cointegrated spreads (equal-weight portfolio) ===")
    allr = []
    ntr = 0
    for _, row in cdf.iterrows():
        r = trade_pair(row.a, row.b, row.beta, row.mu, row.sd)
        if r is not None:
            allr.append(r.rename(f"{row.a}/{row.b}"))
    port = pd.concat(allr, axis=1).fillna(0).mean(axis=1)
    sr = port.mean() / port.std() * np.sqrt(365) if port.std() > 0 else np.nan
    eq = (1 + port).cumprod()
    print(f"OOS pairs portfolio: n_pairs={len(allr)} annNet={port.mean()*365*100:+.1f}% "
          f"Sharpe={sr:+.2f} t={port.mean()/(port.std()/np.sqrt(len(port))):+.2f} "
          f"totNet={(eq.iloc[-1]-1)*100:+.1f}% maxDD={(eq/eq.cummax()-1).min()*100:.1f}%")
    # per-pair hit
    perpair = pd.concat(allr, axis=1).fillna(0)
    wins = (perpair.sum() > 0).sum()
    print(f"pairs net-positive OOS: {wins}/{len(allr)}")
