"""QA extra — the OFFSET LOTTERY has a correct answer: overlapping tranches.

A hold-5 book anchored to one calendar offset is not a strategy, it is one of five
strategies chosen by where the panel happens to start.  The implementation that has
no such freedom is the standard overlapping-tranche book: 1/5 of capital rebalanced
EVERY day, i.e. w_blend = mean over the 5 offsets of w_offset.  Turnover is computed
from the blended weights (which is what you would actually trade), not averaged.

Computes it for BOTH monitors:
  M7 = hl-xsmom      L2_mom14 h5 "+"   (top-30 HL-native, funding-aware)
  M8 = hl-universe-factors G3_upfrac20 h5 "+"

Run from repo root:
  PYTHONPATH=. .venv/bin/python research/strategy-qa/qa-hl-xsmom/qa_tranche.py
"""
from __future__ import annotations

import importlib.util
import os
import sys

import numpy as np
import pandas as pd

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../.."))
OUT = os.path.dirname(os.path.abspath(__file__))
os.chdir(REPO)
sys.path.insert(0, "research/alpha-lab")

spec = importlib.util.spec_from_file_location(
    "m8", os.path.join(REPO, "research/hl-universe-factors-2026-08/harness.py"))
m8 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m8)

COST, TEST, FULL, TOP_N = m8.COST, m8.TEST, m8.FULL, m8.TOP_N
panel = m8.load_hl_panel()
close = panel["close"]
f_sum, _ = m8.load_hl_funding_daily(list(close.columns))
base = m8.make_base(panel, TOP_N)
f_sum = f_sum.reindex(index=base.ret.index, columns=close.columns)


def raw_weights(alpha, member):
    a = alpha.where(member.reindex(columns=alpha.columns).fillna(False))
    rk = a.rank(axis=1, pct=True)
    lm, sm = rk >= 2 / 3, (rk <= 1 / 3) & a.notna()
    nl, ns = lm.sum(axis=1).replace(0, np.nan), sm.sum(axis=1).replace(0, np.nan)
    return (lm.astype(float).div(nl, axis=0) * 0.5
            - sm.astype(float).div(ns, axis=0) * 0.5).fillna(0.0)


def book_from_w(w, ret, fund, cost=COST):
    pos = w.shift(1).fillna(0.0)
    price = (pos * ret.reindex(columns=w.columns)).sum(axis=1)
    f = fund.reindex(index=pos.index, columns=pos.columns).fillna(0.0)
    fu = -(pos * f).sum(axis=1)
    to = (pos - pos.shift(1).fillna(0.0)).abs().sum(axis=1)
    return price + fu - to * cost, to


def offset_w(w0, hold, off):
    keep = pd.Series((np.arange(len(w0)) - off) % hold == 0, index=w0.index)
    return w0.where(keep, np.nan).ffill().fillna(0.0)


def sh(p, lo, hi):
    q = p.loc[lo:hi].dropna()
    return float(q.mean() / q.std() * np.sqrt(365)) if len(q) > 50 and q.std() > 0 else np.nan


def strip(p, lo, hi, k=20):
    q = p.loc[lo:hi].dropna()
    q = q.drop(q.nlargest(k).index)
    return float(q.mean() / q.std() * np.sqrt(365))


upfrac20 = m8.per_coin(base.ret, lambda s: (s > 0).astype(float)
                       .rolling(20, min_periods=20).mean())
mom14 = close.pct_change(14, fill_method=None)
HOLD = 5

for label, sig, span in (("M7 hl-xsmom  L2_mom14 h5 +", mom14, FULL),
                         ("M8 upfrac20  G3      h5 +", upfrac20, TEST)):
    w0 = raw_weights(sig, base.member)
    ws = [offset_w(w0, HOLD, o) for o in range(HOLD)]
    pnls = [book_from_w(w, base.ret, f_sum)[0] for w in ws]
    wb = sum(ws) / HOLD
    nb, tob = book_from_w(wb, base.ret, f_sum)

    print(f"\n=== {label} ===")
    print(f"  per-offset  FULL : {[round(sh(p, *FULL), 3) for p in pnls]}")
    print(f"  per-offset  TEST : {[round(sh(p, *TEST), 3) for p in pnls]}")
    print(f"  per-offset crash : {[round(strip(p, *span), 3) for p in pnls]}")
    print(f"  MEDIAN offset    : FULL {np.median([sh(p, *FULL) for p in pnls]):+.3f}  "
          f"TEST {np.median([sh(p, *TEST) for p in pnls]):+.3f}  "
          f"crash {np.median([strip(p, *span) for p in pnls]):+.3f}")
    print(f"  TRANCHE-BLEND    : FULL {sh(nb, *FULL):+.3f}  TEST {sh(nb, *TEST):+.3f}  "
          f"crash({span[0][:7]}..) {strip(nb, *span):+.3f}  "
          f"turn/yr {tob.loc[FULL[0]:].mean() * 365:.1f}")
    # crash-strip depth curve on the tranche book
    q = nb.loc[span[0]:span[1]].dropna()
    curve = {k: round(float((lambda x: x.mean() / x.std() * np.sqrt(365))(
        q.drop(q.nlargest(k).index))), 3) for k in (0, 5, 10, 20, 30)}
    print(f"  tranche crash-depth (days stripped -> Sharpe): {curve}")
    tot = q.sum()
    print(f"  top-20 days = {q.nlargest(20).sum() / tot:.1%} of total pnl "
          f"({len(q)} days in window)")

print("\nNOTE: the tranche book is the only hold-5 implementation with no calendar "
      "freedom; it is what a live runner would trade.")
