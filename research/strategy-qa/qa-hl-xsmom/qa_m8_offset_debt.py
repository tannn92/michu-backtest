"""TASK 2 — M8 OFFSET DEBT.

research/hl-universe-factors-2026-08/FINDINGS.md §A5 confesses that conditions
(b)-(e) for the primary look (G3_upfrac20 h5 "+") were computed at rebalance
offset 0 only — the LUCKIEST of the 5 (their own §2: TEST by offset =
[2.137, 1.678, 1.044, 1.226, 1.279], median +1.279).

This re-runs (b) crash-strip, (c) cost x1.5 & delay +1d, (d) top-20/30/50,
(e) drop-under-120d at ALL 5 offsets, REUSING THEIR HARNESS verbatim (not blind —
that is the point: same code, same semantics, only the offset varies).

Run from the repo root:
  PYTHONPATH=. .venv/bin/python research/strategy-qa/qa-hl-xsmom/qa_m8_offset_debt.py
"""
from __future__ import annotations

import importlib.util
import os
import sys

import numpy as np
import pandas as pd

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../.."))
OUT = os.path.dirname(os.path.abspath(__file__))
os.chdir(REPO)                       # their harness uses repo-relative paths
sys.path.insert(0, "research/alpha-lab")

spec = importlib.util.spec_from_file_location(
    "m8", os.path.join(REPO, "research/hl-universe-factors-2026-08/harness.py"))
m8 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m8)           # import only; main() not called

al = m8.al
COST, TEST, FULL, TOP_N = m8.COST, m8.TEST, m8.FULL, m8.TOP_N

panel = m8.load_hl_panel()
close = panel["close"]
f_sum, _ = m8.load_hl_funding_daily(list(close.columns))
base = m8.make_base(panel, TOP_N)
f_sum = f_sum.reindex(index=base.ret.index, columns=close.columns)

# PRIMARY LOOK per their frozen rule = G3_upfrac20 h5 "+" (FINDINGS §2)
upfrac20 = m8.per_coin(base.ret, lambda s: (s > 0).astype(float)
                       .rolling(20, min_periods=20).mean())
a, sign, hold = upfrac20, 1, 5

base20 = m8.make_base(panel, 20)
base50 = m8.make_base(panel, 50)
base_old = m8.make_base(panel, TOP_N, min_age=120)

rows = []
for o in range(hold):
    net, to, price, fund = m8.book_returns(a * sign, base, f_sum, hold=hold, offset=o)
    p15, *_ = m8.book_returns(a * sign, base, f_sum, hold=hold, cost=COST * 1.5, offset=o)
    pdel, *_ = m8.book_returns(a.shift(1) * sign, base, f_sum, hold=hold, offset=o)
    p20, *_ = m8.book_returns(a * sign, base20, f_sum, hold=hold, offset=o)
    p50, *_ = m8.book_returns(a * sign, base50, f_sum, hold=hold, offset=o)
    pold, *_ = m8.book_returns(a * sign, base_old, f_sum, hold=hold, offset=o,
                               member=base_old.member)
    rows.append(dict(
        offset=o,
        a_TEST=m8.sh(net), a_FULL=m8.sh(net, *FULL),
        b_crash=m8.crash_strip(net),
        c_cost15=m8.sh(p15), c_delay1=m8.sh(pdel),
        d_top20=m8.sh(p20), d_top30=m8.sh(net), d_top50=m8.sh(p50),
        e_age120=m8.sh(pold),
    ))

df = pd.DataFrame(rows)
med = df.drop(columns="offset").median()

print("=== M8 (G3_upfrac20 h5 '+') — conditions (a)-(e) at ALL 5 rebalance offsets ===")
print("    [TEST period = 2025-01-01.. ; their harness verbatim, only `offset` varies]\n")
print(df.to_string(index=False))
print("\nMEDIAN over the 5 offsets:")
print(med.to_string())

# frozen PREREG bars (FINDINGS §2 battery)
print("\n=== FROZEN CONDITION VERDICTS: offset-0 (as published) vs MEDIAN (honest) ===")
o0 = df.iloc[0]


def verdict(cond, o0v, medv, bar):
    return (f"  ({cond}) {bar}\n"
            f"        offset0 = {o0v}  -> {'PASS' if o0v else ''}\n"
            f"        median  = {medv}")


ca_0 = (o0.a_TEST >= 1.0) and (o0.a_FULL >= 0)
ca_m = (med.a_TEST >= 1.0) and (med.a_FULL >= 0)
cb_0, cb_m = o0.b_crash > 0, med.b_crash > 0
cc_0 = (o0.c_cost15 > 0.5) and (o0.c_delay1 > 0.5)
cc_m = (med.c_cost15 > 0.5) and (med.c_delay1 > 0.5)
cd_0 = np.sign(o0.d_top20) == np.sign(o0.d_top30) == np.sign(o0.d_top50)
cd_m = np.sign(med.d_top20) == np.sign(med.d_top30) == np.sign(med.d_top50)
ce_0 = (np.sign(o0.e_age120) == np.sign(o0.d_top30)) and (o0.e_age120 > 0.5)
ce_m = (np.sign(med.e_age120) == np.sign(med.d_top30)) and (med.e_age120 > 0.5)

tbl = [
    ("(a) TEST>=1.0 & FULL>=0", f"{o0.a_TEST:+.3f}/{o0.a_FULL:+.3f}", ca_0,
     f"{med.a_TEST:+.3f}/{med.a_FULL:+.3f}", ca_m),
    ("(b) crash-strip TEST > 0", f"{o0.b_crash:+.3f}", cb_0, f"{med.b_crash:+.3f}", cb_m),
    ("(c) cost x1.5 & delay+1d > 0.5", f"{o0.c_cost15:+.3f}/{o0.c_delay1:+.3f}", cc_0,
     f"{med.c_cost15:+.3f}/{med.c_delay1:+.3f}", cc_m),
    ("(d) same sign 20/30/50",
     f"{o0.d_top20:+.3f}/{o0.d_top30:+.3f}/{o0.d_top50:+.3f}", cd_0,
     f"{med.d_top20:+.3f}/{med.d_top30:+.3f}/{med.d_top50:+.3f}", cd_m),
    ("(e) age>=120d, same sign & >0.5", f"{o0.e_age120:+.3f}", ce_0,
     f"{med.e_age120:+.3f}", ce_m),
]
print(f"{'condition':34s} {'offset-0 value':26s} {'':5s} {'median value':26s}")
for c, v0, p0, vm, pm in tbl:
    print(f"{c:34s} {v0:26s} {'PASS' if p0 else 'FAIL':5s} {vm:26s} "
          f"{'PASS' if pm else 'FAIL'}")

all0 = all([ca_0, cb_0, cc_0, cd_0, ce_0])
allm = all([ca_m, cb_m, cc_m, cd_m, ce_m])
print(f"\n5-condition battery at offset 0 : {'ALL PASS -> FORWARD-WATCH' if all0 else 'FAIL'}")
print(f"5-condition battery at MEDIAN   : {'ALL PASS -> FORWARD-WATCH' if allm else 'FAIL'}")

# worst-offset view (how fragile)
print("\nWORST offset per condition (min over the 5):")
print(df.drop(columns="offset").min().to_string())

# strictest honest reading: every condition must hold at EVERY offset
print("\nSTRICTEST (must hold at ALL 5 offsets):")
print(f"  (a) {bool((df.a_TEST >= 1.0).all() and (df.a_FULL >= 0).all())}")
print(f"  (b) {bool((df.b_crash > 0).all())}")
print(f"  (c) {bool((df.c_cost15 > 0.5).all() and (df.c_delay1 > 0.5).all())}")
print(f"  (d) {bool((np.sign(df.d_top20) == np.sign(df.d_top50)).all())}")
print(f"  (e) {bool((df.e_age120 > 0.5).all())}")

df.to_csv(os.path.join(OUT, "qa_m8_offsets.csv"), index=False)
print(f"\n-> {os.path.join(OUT, 'qa_m8_offsets.csv')}")
