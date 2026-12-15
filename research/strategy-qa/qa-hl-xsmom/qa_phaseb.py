"""PHASE B — root-cause the divergences vs research/hl-xsmom-2026-08/results.csv.

Divergence found: ROBUST excl_age_lt120 (theirs +1.031 / B +1.63, mine +0.988 / B +1.417)
and excl_hlonly (theirs +1.202 with 9 HL-only, mine +1.178 with 4).
Hypothesis: they exclude BEFORE the ADV rank (universe REFILLS to 30), I exclude AFTER
(universe SHRINKS to ~25). Test both readings.

Also: extend their offset-dispersion diagnostic to the B period and to the (a)-(e)
conditions, because offset 0 is the top of their reported range.
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from qa_harness import (  # noqa: E402
    COST, FULL, P1, P2, TOP_N, Base, book_returns, crash_strip,
    load_funding_daily, load_hl_panel, sh,
)

close, qvol = load_hl_panel()
funding = load_funding_daily(list(close.columns), close.index)
ret = close.pct_change(fill_method=None)
adv = qvol.rolling(30, min_periods=30).mean().shift(1)
hist_ok = ret.notna().rolling(60).sum() >= 60
mom = close.pct_change(14, fill_method=None)


def base_with(excl: pd.DataFrame | None, top_n=TOP_N, after=False) -> Base:
    """after=False: exclude BEFORE ranking (universe refills). after=True: after."""
    if excl is not None and not after:
        elig = hist_ok & ~excl
    else:
        elig = hist_ok
    rank = adv.where(elig).rank(axis=1, ascending=False)
    member = (rank <= top_n) & ret.notna()
    if excl is not None and after:
        member &= ~excl
    return Base(ret, member, close, funding)


age = close.notna().cumsum()
excl_age = age < 120

print("=== (e) drop coins <120d — two readings of 'loai coin tuoi <120d' ===")
for lab, after in (("EXCLUDE BEFORE rank (refill to 30) [their reading]", False),
                   ("EXCLUDE AFTER rank (universe shrinks)  [my reading]", True)):
    b = base_with(excl_age, after=after)
    r = book_returns(mom, b, hold=5)
    print(f"  {lab}\n    full={sh(r['net'], *FULL):+.3f}  A={sh(r['net'], *P1):+.3f}  "
          f"B={sh(r['net'], *P2):+.3f}  members/day={b.member.loc[FULL[0]:].sum(axis=1).mean():.1f}")

print("\n=== (e') drop HL-only — mapping + placement ===")
import glob  # noqa: E402
BN = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                  "../../opus5-sweep-2026-08/listing-drift/scratch/klines_1d")
bn_files = {os.path.basename(p)[:-5] for p in glob.glob(os.path.join(BN, "*.json"))}
their_names = {n.replace("USDT", "") for n in bn_files}
their_hlonly = [c for c in close.columns if c not in their_names]


def my_on_binance(c):
    cands = [c + "USDT"]
    if c.startswith("k"):
        cands += ["1000" + c[1:] + "USDT", "1000000" + c[1:] + "USDT"]
    return any(x in bn_files for x in cands)


my_hlonly = [c for c in close.columns if not my_on_binance(c)]
print(f"  their HL-only ({len(their_hlonly)}): {sorted(their_hlonly)}")
print(f"  my    HL-only ({len(my_hlonly)}): {sorted(my_hlonly)}")
for lab, lst, after in (("theirs, before-rank", their_hlonly, False),
                        ("theirs, after-rank", their_hlonly, True),
                        ("mine, before-rank", my_hlonly, False),
                        ("mine, after-rank", my_hlonly, True)):
    ex = pd.DataFrame(False, index=close.index, columns=close.columns)
    ex[lst] = True
    b = base_with(ex, after=after)
    r = book_returns(mom, b, hold=5)
    print(f"  {lab:22s} full={sh(r['net'], *FULL):+.3f} B={sh(r['net'], *P2):+.3f}")

# ---------------------------------------------------------------- offsets
print("\n=== OFFSET DISPERSION for M7's best look (their diagnostic, extended) ===")


def book_offset(sig, base, hold, off, cost=COST, extra_delay=0, with_funding=True):
    a = sig.where(base.member)
    rk = a.rank(axis=1, pct=True)
    lm, sm = rk >= 2 / 3, (rk <= 1 / 3) & a.notna()
    nl, ns = lm.sum(axis=1).replace(0, np.nan), sm.sum(axis=1).replace(0, np.nan)
    w = (lm.astype(float).div(nl, axis=0) * 0.5
         - sm.astype(float).div(ns, axis=0) * 0.5).fillna(0.0)
    keep = pd.Series(np.arange(len(w)) % hold == off, index=w.index)
    w = w.where(keep, np.nan).ffill().fillna(0.0)
    pos = w.shift(1 + extra_delay).fillna(0.0)
    price = (pos * base.ret).sum(axis=1)
    to = (pos - pos.shift(1).fillna(0.0)).abs().sum(axis=1)
    fu = pd.Series(0.0, index=price.index)
    if with_funding:
        f = base.funding.reindex_like(pos).fillna(0.0)
        fu = -(pos * f).sum(axis=1)
    return price + fu - to * cost


base30 = base_with(None)
rows = []
for off in range(5):
    n = book_offset(mom, base30, 5, off)
    n15 = book_offset(mom, base30, 5, off, cost=COST * 1.5)
    nd = book_offset(mom, base30, 5, off, extra_delay=1)
    b20 = book_offset(mom, base_with(None, top_n=20), 5, off)
    b50 = book_offset(mom, base_with(None, top_n=50), 5, off)
    nage = book_offset(mom, base_with(excl_age, after=False), 5, off)
    rows.append(dict(offset=off, full=round(sh(n, *FULL), 3), A=round(sh(n, *P1), 3),
                     B=round(sh(n, *P2), 3),
                     crash_full=round(crash_strip(n, *FULL), 3),
                     cost15_full=round(sh(n15, *FULL), 3),
                     delay1_full=round(sh(nd, *FULL), 3),
                     top20=round(sh(b20, *FULL), 3), top50=round(sh(b50, *FULL), 3),
                     age120=round(sh(nage, *FULL), 3), age120_B=round(sh(nage, *P2), 3)))
odf = pd.DataFrame(rows)
print(odf.to_string(index=False))
print(f"  MEDIAN full={odf.full.median():.3f}  B={odf.B.median():.3f}  "
      f"crash={odf.crash_full.median():.3f}  cost15={odf.cost15_full.median():.3f}  "
      f"delay1={odf.delay1_full.median():.3f}  age120={odf.age120.median():.3f}")
odf.to_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "qa_m7_offsets.csv"), index=False)
print("\n  PREREG rule at MEDIAN offset:")
print(f"    (a) B>=1.0 & full>=0 : {odf.B.median() >= 1.0 and odf.full.median() >= 0} "
      f"(B_med={odf.B.median():.3f}, full_med={odf.full.median():.3f})")
print(f"    (b) crash-strip > 0  : {odf.crash_full.median() > 0} ({odf.crash_full.median():.3f})")
print(f"    (c) cost/delay > 0.5 : {min(odf.cost15_full.median(), odf.delay1_full.median()):.3f}")
print(f"    (d) sign top20/top50 : {np.sign(odf.top20.median()) == np.sign(odf.top50.median())}")
print(f"    (e) age>=120 full    : {odf.age120.median():.3f}")
