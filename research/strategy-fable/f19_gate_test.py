"""Q4: test PRE-REGISTERED crash-guard gates (MOMENTUM-GATE-PREREG.md).
PRIMARY: vol-scaling TARGET=0.50. SECONDARY: dispersion gate.
All regime signals past-only (lagged). Report by year + IS/OOS + sensitivity band."""
import numpy as np
import pandas as pd
from f14_xsec import load_panel, xsec_backtest, MAKER

pd.set_option("display.width", 220)
px = load_panel("1d")
rets = px.pct_change()
strat, ew_ret, _ = xsec_backtest(px, 7, skip=7, rebal=7, mode="mom", cost=MAKER)
strat = strat.dropna()


def yearly(r, lbl):
    g = r.groupby(r.index.year)
    sr = g.apply(lambda x: x.mean() / x.std() * np.sqrt(365) if x.std() > 0 else np.nan)
    return sr.rename(lbl)


def isoos(r):
    cut = pd.Timestamp("2024-01-01", tz="UTC")
    out = {}
    for pl, m in [("IS", r.index < cut), ("OOS", r.index >= cut)]:
        rr = r[m].dropna()
        out[pl] = rr.mean() / rr.std() * np.sqrt(365) if rr.std() > 0 else np.nan
    return out


# vol-scaled series
def vol_scale(strat, target, win=30):
    sig = strat.rolling(win).std().shift(1) * np.sqrt(365)
    w = (target / sig).clip(0, 1.5)
    return strat * w, w


# dispersion gate
disp30 = rets.std(axis=1).rolling(30).mean().reindex(strat.index).shift(1)
def disp_gate(strat, medwin, low_size=0.5):
    med = disp30.rolling(medwin).median()
    w = pd.Series(np.where(disp30 >= med, 1.0, low_size), index=strat.index)
    return strat * w, w


print("=== UNGATED (base) ===")
print(yearly(strat, "ungated").round(2).to_string(), "|", isoos(strat))

print("\n=== PRIMARY: vol-scaling TARGET=0.50 ===")
vs, w = vol_scale(strat, 0.50)
print(yearly(vs, "vs0.50").round(2).to_string(), "|", {k: round(v, 2) for k, v in isoos(vs).items()})
print(f"   avg exposure={w.mean():.2f}, 2026 avg exposure={w[w.index.year==2026].mean():.2f}")

print("\n=== vol-scaling sensitivity band TARGET in {0.40,0.50,0.60} ===")
for tg in [0.40, 0.50, 0.60]:
    vs, _ = vol_scale(strat, tg)
    io = isoos(vs)
    yl = yearly(vs, f"vs{tg}")
    print(f"  TARGET={tg}: IS SR={io['IS']:.2f} OOS SR={io['OOS']:.2f} | 2022={yl.get(2022,np.nan):.2f} 2024={yl.get(2024,np.nan):.2f} 2025={yl.get(2025,np.nan):.2f} 2026={yl.get(2026,np.nan):.2f}")

print("\n=== SECONDARY: dispersion gate (half-size below trailing median) ===")
for mw in [180, 252, 365]:
    dg, wg = disp_gate(strat, mw)
    io = isoos(dg)
    yl = yearly(dg, f"dg{mw}")
    print(f"  medwin={mw}: IS SR={io['IS']:.2f} OOS SR={io['OOS']:.2f} | 2022={yl.get(2022,np.nan):.2f} 2024={yl.get(2024,np.nan):.2f} 2025={yl.get(2025,np.nan):.2f} 2026={yl.get(2026,np.nan):.2f} avgexp={wg.mean():.2f}")

# combined view table (primary gate) full yearly
print("\n=== YEARLY Sharpe: ungated vs vs0.50 vs dg252 ===")
dg, _ = disp_gate(strat, 252)
vs, _ = vol_scale(strat, 0.50)
comp = pd.concat([yearly(strat, "ungated"), yearly(vs, "volscale0.50"), yearly(dg, "dispgate252")], axis=1)
print(comp.round(2).to_string())
