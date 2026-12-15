"""Q2/Q3: momentum-crash mechanism. Condition MN momentum P&L on market-state
variables (all lagged / past-only, no look-ahead):
  - market drawdown-from-peak (EW index)
  - market rebound flag (in DD but rising over last 14d)
  - market realized vol (30d)
  - CROSS-SECTIONAL DISPERSION (daily std of coin returns), 30d avg
Is 2026 a rebound and/or low-dispersion regime? Is the edge conditional on dispersion?
"""
import numpy as np
import pandas as pd
from f14_xsec import load_panel, xsec_backtest, MAKER

pd.set_option("display.width", 220)
px = load_panel("1d")
rets = px.pct_change()

strat, ew_ret, _ = xsec_backtest(px, 7, skip=7, rebal=7, mode="mom", cost=MAKER)
strat = strat.dropna()

# market-state (EW index of eligible coins)
mkt = ew_ret.reindex(strat.index).fillna(0)
mkt_eq = (1 + mkt).cumprod()
mkt_dd = mkt_eq / mkt_eq.cummax() - 1
mkt_trend14 = mkt_eq / mkt_eq.shift(14) - 1
mkt_vol30 = mkt.rolling(30).std() * np.sqrt(365)
# cross-sectional dispersion: daily std of coin returns across universe, 30d mean
disp_daily = rets.std(axis=1)
disp30 = disp_daily.rolling(30).mean().reindex(strat.index)
# rebound: in a drawdown (dd< -10%) AND market rose over last 14d
rebound = (mkt_dd.shift(1) < -0.10) & (mkt_trend14.shift(1) > 0.05)

# ALL regime vars LAGGED 1 day (decision uses only past)
reg = pd.DataFrame({
    "mom": strat,
    "mkt_dd": mkt_dd.shift(1),
    "trend14": mkt_trend14.shift(1),
    "vol30": mkt_vol30.shift(1),
    "disp30": disp30.shift(1),
    "rebound": rebound.astype(float),
}).dropna()

print("=== Momentum P&L conditioned on market REBOUND (DD<-10% & +5% over 14d) ===")
for flag, name in [(1.0, "REBOUND days"), (0.0, "non-rebound")]:
    r = reg[reg.rebound == flag]["mom"]
    print(f"  {name}: n={len(r)} mean={r.mean()*1e4:+.2f}bps/day annNet={r.mean()*365*100:+.1f}% Sharpe={r.mean()/r.std()*np.sqrt(365) if r.std()>0 else 0:+.2f}")

print("\n=== Momentum P&L by cross-sectional DISPERSION quintile (lagged 30d) ===")
reg["dq"] = pd.qcut(reg["disp30"], 5, labels=["Q1-low", "Q2", "Q3", "Q4", "Q5-high"])
g = reg.groupby("dq", observed=True)["mom"]
print(pd.DataFrame({"mean_bps": g.mean() * 1e4, "annNet%": g.mean() * 365 * 100,
                    "Sharpe": g.apply(lambda r: r.mean()/r.std()*np.sqrt(365)), "n": g.size()}).round(2).to_string())

print("\n=== Momentum P&L by market VOL quintile (lagged 30d) ===")
reg["vq"] = pd.qcut(reg["vol30"], 5, labels=["Q1-low", "Q2", "Q3", "Q4", "Q5-high"])
g = reg.groupby("vq", observed=True)["mom"]
print(pd.DataFrame({"annNet%": g.mean() * 365 * 100, "Sharpe": g.apply(lambda r: r.mean()/r.std()*np.sqrt(365)), "n": g.size()}).round(2).to_string())

print("\n=== Momentum P&L by market drawdown state (lagged) ===")
reg["ddbin"] = pd.cut(reg["mkt_dd"], [-1, -0.4, -0.2, -0.1, 0.001], labels=["<-40%", "-40..-20", "-20..-10", ">-10%"])
g = reg.groupby("ddbin", observed=True)["mom"]
print(pd.DataFrame({"annNet%": g.mean() * 365 * 100, "Sharpe": g.apply(lambda r: r.mean()/r.std()*np.sqrt(365)), "n": g.size()}).round(2).to_string())

# Where does 2026 sit? Compare 2026 regime vars vs 2024-25 good years
print("\n=== Regime variable levels: 2026 (crash) vs 2024-25 (good) vs 2022 (flat) ===")
reg["yr"] = reg.index.year
for lbl, yrs in [("2024-25 good", [2024, 2025]), ("2022 flat", [2022]), ("2026 crash", [2026])]:
    s = reg[reg.yr.isin(yrs)]
    print(f"  {lbl}: disp30={s.disp30.mean()*1e4:.1f}bps vol30={s.vol30.mean()*100:.0f}% "
          f"mkt_dd={s.mkt_dd.mean()*100:.1f}% rebound_frac={s.rebound.mean()*100:.0f}% mom_ann={s.mom.mean()*365*100:+.1f}%")
# dispersion percentile of 2026 vs full history
p2026 = (reg[reg.yr == 2026].disp30.mean() > reg.disp30).mean() * 100
print(f"  -> 2026 avg dispersion is at pctile {p2026:.0f} of full-history dispersion")
