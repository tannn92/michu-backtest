"""Phase-A diagnostics on the blind best look (still blind to their harness).

Focus: the binding constraints (b) crash-strip and (e) age filter, plus
sensitivity of my AMBIG choices, tail concentration, per-year, phase.
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from qa_harness import (  # noqa: E402
    COST, FULL, P1, P2, TOP_N, build_base, book_returns, crash_strip,
    load_funding_daily, load_hl_panel, sh, stats,
)

close, qvol = load_hl_panel()
funding = load_funding_daily(list(close.columns), close.index)
base = build_base(close, qvol, funding, TOP_N)
mom = close.pct_change(14, fill_method=None)
bb = book_returns(mom, base, hold=5)
net = bb["net"].loc[FULL[0]:].dropna()

print("=== TAIL CONCENTRATION (best look L2 mom14 h5 +, full sample) ===")
print(f"n days = {len(net)}, total sum = {net.sum():+.4f}")
for k in (5, 10, 20, 30, 50):
    top = net.nlargest(k)
    print(f"  top-{k:2d} days sum = {top.sum():+.4f} "
          f"({top.sum()/net.sum():6.1%} of total)  strip-Sharpe = "
          f"{crash_strip(bb['net'], *FULL, k=k):+.3f}")
print("  top-20 days:")
for d, v in net.nlargest(20).items():
    print(f"    {d.date()}  {v:+.4f}")

print("\n=== CRASH-STRIP AMBIGUITY SENSITIVITY ===")
p = net.copy()
z = p.copy()
z[z.nlargest(20).index] = 0.0
print(f"  drop 20 (mine)          : {crash_strip(bb['net'], *FULL):+.3f}")
print(f"  zero 20 instead of drop : {z.mean()/z.std()*np.sqrt(365):+.3f}")
w = p.clip(upper=p.nlargest(21).iloc[-1])
print(f"  winsorize at 21st       : {w.mean()/w.std()*np.sqrt(365):+.3f}")
print(f"  strip top20 ABS-moves   : "
      f"{(lambda q: q.mean()/q.std()*np.sqrt(365))(p.drop(p.abs().nlargest(20).index)):+.3f}")
print(f"  strip top20 on P2 only  : {crash_strip(bb['net'], *P2):+.3f}")
print(f"  strip top20 on P1 only  : {crash_strip(bb['net'], *P1):+.3f}")

print("\n=== FUNDING ALIGNMENT SENSITIVITY (AMBIG-4) ===")
for lag in (-1, 0, 1):
    f2 = funding.shift(lag)
    b2 = build_base(close, qvol, f2, TOP_N)
    r = book_returns(mom, b2, hold=5)
    print(f"  funding shift {lag:+d}: full={sh(r['net'], *FULL):+.3f} "
          f"p2={sh(r['net'], *P2):+.3f} fund_ann={r['fund'].loc[FULL[0]:].mean()*365:+.4f}")
print("  funding accrual MEAN*24 instead of SUM (AMBIG-2 wrong-way check):")
b3 = build_base(close, qvol, funding * 0, TOP_N)
print(f"    funding=0: full={sh(book_returns(mom, b3, hold=5)['net'], *FULL):+.3f}")

print("\n=== AGE FILTER (e) — direction matters ===")
for lab, kw in (("keep age>=120 (my reading: drop young)", dict(min_age=120)),):
    b = build_base(close, qvol, funding, TOP_N, **kw)
    r = book_returns(mom, b, hold=5)
    print(f"  {lab}: full={sh(r['net'], *FULL):+.3f} p1={sh(r['net'], *P1):+.3f} "
          f"p2={sh(r['net'], *P2):+.3f} members/day={b.member.loc[FULL[0]:].sum(axis=1).mean():.1f}")
# the OPPOSITE reading (alpha_lib.max_age_days semantics = keep only YOUNG coins)
ret = close.pct_change(fill_method=None)
adv = qvol.rolling(30, min_periods=30).mean().shift(1)
hist_ok = ret.notna().rolling(60).sum() >= 60
rank = adv.where(hist_ok).rank(axis=1, ascending=False)
age = close.notna().cumsum()
mem_young = (rank <= TOP_N) & ret.notna() & (age <= 120)
from qa_harness import Base  # noqa: E402
by = Base(ret, mem_young, close, funding)
ry = book_returns(mom, by, hold=5)
print(f"  keep age<=120 (alpha_lib max_age_days semantics = KEEP young): "
      f"full={sh(ry['net'], *FULL):+.3f} members/day="
      f"{mem_young.loc[FULL[0]:].sum(axis=1).mean():.1f}")
for a in (60, 90, 120, 180, 240, 365):
    b = build_base(close, qvol, funding, TOP_N, min_age=a)
    r = book_returns(mom, b, hold=5)
    print(f"  min_age={a:4d}: full={sh(r['net'], *FULL):+.3f} p2={sh(r['net'], *P2):+.3f} "
          f"members/day={b.member.loc[FULL[0]:].sum(axis=1).mean():.1f}")

print("\n=== PER-YEAR ===")
for y in range(2023, 2027):
    s = stats(bb["net"], f"{y}-01-01", f"{y}-12-31")
    if not np.isnan(s["sharpe"]):
        print(f"  {y}: sharpe={s['sharpe']:+.2f} ann={s['ann']:+.2%} n={s['n']}")

print("\n=== PHASE BREAKDOWN (alpha_lib helpers) ===")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../alpha-lab"))
import alpha_lib as al  # noqa: E402
band = al.halving_band(bb["net"].index)
print(al.phase_stats(bb["net"].loc[FULL[0]:], band).to_string(index=False))
btc = close["BTC"]
st = al.btc_state(btc)
print(al.phase_stats(bb["net"].loc[FULL[0]:], st).to_string(index=False))

print("\n=== FUNDING COVERAGE of members ===")
mem = base.member.loc[FULL[0]:]
fz = (funding.loc[FULL[0]:] == 0)
miss = (mem & fz).sum().sum() / mem.sum().sum()
print(f"  member-days with zero/missing funding: {miss:.2%}")

print("\n=== LEG DECOMPOSITION (who pays funding) ===")
a = mom.where(base.member)
rk = a.rank(axis=1, pct=True)
lm, sm = rk >= 2 / 3, (rk <= 1 / 3) & a.notna()
fl = funding.where(lm).mean(axis=1).loc[FULL[0]:].mean() * 365
fs = funding.where(sm).mean(axis=1).loc[FULL[0]:].mean() * 365
print(f"  avg funding rate winners (long leg)  = {fl:+.2%}/yr")
print(f"  avg funding rate losers  (short leg) = {fs:+.2%}/yr")
print(f"  book funding = -0.5*(long - short)   = {-0.5*(fl-fs):+.2%}/yr (expected)")
