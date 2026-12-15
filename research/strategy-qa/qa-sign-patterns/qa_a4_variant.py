"""Phase B verification: does A4 with member-pool median (their reading of
"daily XS median") reproduce the original A4 rows exactly? Also cross-check
gap-return reading: their sign series comes from base.ret.dropna() (gap-crossing
returns EXCLUDED) vs my compacted-close pct_change (gap-crossing INCLUDED) —
quantify how much that matters for A1 on the full panel."""
import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "../../.."))
sys.path.insert(0, os.path.join(REPO, "research/alpha-lab"))
import alpha_lib as al  # noqa: E402

from qa_harness import build_features  # noqa: E402

panel = al.load_panel()
base = al.build_base(panel)
close = panel["close"]
F = build_features(close)

# member-pool median (original harness reading)
absr = F["ret20"].abs()
med_m = absr.where(base.member).median(axis=1)
a4_m = F["upfrac20"].where(absr.lt(med_m, axis=0))
for r in al.evaluate("QA-A4-membermedian", "A4_upfrac_cond", a4_m, base, hold=1):
    print(r)

# gap-return check: how many gap-crossing return days exist among the panel /
# among member days? (base.ret is NaN on the day after a calendar gap; my
# compacted-close series defines it)
ret_cal = base.ret
gap_day = ret_cal.isna() & close.notna() & close.shift(1).isna() & (close.notna().cumsum() > 1)
print("gap-crossing days full panel:", int(gap_day.sum().sum()))
print("gap-crossing days among members:", int((gap_day & base.member).sum().sum()))
