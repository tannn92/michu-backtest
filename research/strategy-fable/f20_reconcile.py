"""RECONCILIATION with QA: honest broad grid + multiple-testing correction.
Q(b): broad grid (coarse lb incl 30/90 x skip x rebal x mode) -> how many OOS-positive?
       does (7,7,7) survive a deflated-Sharpe / expected-max-under-null correction?
Q(c): is the edge only in the short-lookback corner? gradient vs lone spike?
Weekly (non-overlapping) returns for HONEST t-stats (daily overstates via holding autocorr).
"""
import numpy as np
import pandas as pd
from f14_xsec import load_panel, xsec_backtest, MAKER

pd.set_option("display.width", 240)
px = load_panel("1d")
CUT = pd.Timestamp("2024-01-01", tz="UTC")


def weekly_stats(daily, m):
    """Aggregate daily strat returns into non-overlapping weekly, return (SR_ann, t, n_weeks, mean)."""
    r = daily[m].dropna()
    if len(r) < 30:
        return np.nan, np.nan, 0, np.nan
    wk = (1 + r).resample("7D").prod() - 1
    wk = wk[wk != 0]
    if len(wk) < 10:
        return np.nan, np.nan, len(wk), np.nan
    sr = wk.mean() / wk.std() * np.sqrt(52) if wk.std() > 0 else np.nan
    t = wk.mean() / (wk.std() / np.sqrt(len(wk)))
    return sr, t, len(wk), wk.mean()


# ---- BROAD grid ----
LBS = [5, 7, 10, 14, 21, 30, 60, 90]
SKIPS = [0, 3, 7]
REBALS = [7, 30]
MODES = ["mom"]  # reversal/lowvol already shown null in f15; count them in N below
rows = []
for lb in LBS:
    for sk in SKIPS:
        for rb in REBALS:
            strat, _, _ = xsec_backtest(px, lb, skip=sk, rebal=rb, mode="mom", cost=MAKER)
            strat = strat.dropna()
            is_sr, is_t, _, _ = weekly_stats(strat, strat.index < CUT)
            oos_sr, oos_t, oos_nw, oos_mean = weekly_stats(strat, strat.index >= CUT)
            rows.append(dict(lb=lb, skip=sk, rebal=rb, IS_SR=is_sr, OOS_SR=oos_sr, OOS_t=oos_t, OOS_nw=oos_nw))
g = pd.DataFrame(rows)
print("=== BROAD grid (mode=mom), weekly-based SR & t ===")
print(g.round(2).to_string())
N_mom = len(g)
oos = g["OOS_SR"].dropna()
print(f"\nBroad-grid summary (N={N_mom} mom cells):")
print(f"  OOS_SR>0: {(oos>0).sum()}/{len(oos)} | OOS_SR>0.7: {(oos>0.7).sum()} | mean OOS_SR={oos.mean():.2f} | max={oos.max():.2f}")
print(f"  best cell: {g.loc[g.OOS_SR.idxmax(), ['lb','skip','rebal','OOS_SR','OOS_t','OOS_nw']].to_dict()}")

# ---- short vs long lookback gradient ----
print("\n=== short vs long lookback (mean OOS_SR by lb, across skip&rebal) ===")
print(g.groupby("lb")["OOS_SR"].mean().round(2).to_string())

# ---- Multiple-testing correction on the winner ----
win = xsec_backtest(px, 7, skip=7, rebal=7, mode="mom", cost=MAKER)[0].dropna()
oos_sr, oos_t, nw, _ = weekly_stats(win, win.index >= CUT)
# total configs actually searched across the whole campaign (honest count):
#  broad mom grid here (24) is a superset of the original search; +2 other modes x same grid = rev,lowvol
N_total = N_mom * 3  # mom + rev + lowvol families over the grid
# Bonferroni on the weekly OOS t (2-sided normal approx)
from math import erf, sqrt, log
def norm_sf(z):  # 1-CDF
    return 0.5 * (1 - erf(z / sqrt(2)))
p_single = 2 * norm_sf(abs(oos_t))
p_bonf = min(1.0, p_single * N_total)
# Expected max Sharpe under null across N trials (Bailey-LdP style): SR0 = std(grid SR)*E[max_N]
sr_std = oos.std()
# E[max of N iid standard normals] approx:
def emax(N):
    from math import log
    g = 0.5772
    return (1 - g) * norm_ppf(1 - 1.0 / N) + g * norm_ppf(1 - 1.0 / (N * np.e))
def norm_ppf(p):
    # Beasley-Springer/Moro rough inverse-normal
    from math import log, sqrt
    a = [-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02,
         1.383577518672690e+02, -3.066479806614716e+01, 2.506628277459239e+00]
    b = [-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02,
         6.680131188771972e+01, -1.328068155288572e+01]
    c = [-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00,
         -2.549732539343734e+00, 4.374664141464968e+00, 2.938163982698783e+00]
    d = [7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00, 3.754408661907416e+00]
    pl = 0.02425
    if p < pl:
        q = sqrt(-2 * log(p)); return (((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)
    if p > 1 - pl:
        q = sqrt(-2 * log(1 - p)); return -(((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)
    q = p - 0.5; r = q*q
    return (((((a[0]*r+a[1])*r+a[2])*r+a[3])*r+a[4])*r+a[5])*q / (((((b[0]*r+b[1])*r+b[2])*r+b[3])*r+b[4])*r+1)
sr0_weekly = sr_std * emax(N_total)  # expected best-of-N OOS SR (weekly, annualized) under null of equal skill
print(f"\n=== Multiple-testing correction on winner (7,7,7) ===")
print(f"  winner OOS weekly: SR={oos_sr:.2f} t={oos_t:.2f} n_weeks={nw}")
print(f"  configs searched (honest, mom+rev+lowvol over broad grid): N={N_total}")
print(f"  single-config p={p_single:.3f} -> Bonferroni p={p_bonf:.2f}")
print(f"  grid OOS_SR std={sr_std:.2f}; expected best-of-N SR under null (deflation benchmark)={sr0_weekly:.2f}")
print(f"  winner OOS_SR ({oos_sr:.2f}) vs deflation benchmark ({sr0_weekly:.2f}): "
      f"{'ABOVE (survives)' if oos_sr>sr0_weekly else 'BELOW (does NOT survive)'}")
