"""QA BLIND reproduction of alpha-factory sign-patterns family (G4 gate).

Written from PREREG.txt + alpha_lib.py + ARCHITECTURE.md SD ONLY.
The original harness.py / results.csv were NOT read before this was written and run.

LITERAL READINGS OF AMBIGUITIES (declared before running, before comparison):
 R1  "up day": ret > 0. PREREG: "Zero returns count as non-up for sign purposes"
     -> binary classification up vs non-up; a zero-return day is a DOWN day for
     streak/flip purposes (extends/starts a negative streak, counts as down sign).
 R2  "real-day series per coin": per coin, drop non-trading days (NaN in the
     canonical panel, which already filters vol>0 & trades>0), compute returns and
     all rolling windows over consecutive REAL days, then reindex to calendar.
     Gap-crossing returns (close-to-next-real-close) count as one day.
     The first (NaN) return of each coin is dropped, not counted as a down day.
 R3  A4 conditioning: ret20 = 20-REAL-day pct change per coin (consistent with R2).
     "daily XS median" of |ret20| taken across ALL coins with ret20 defined that
     day (full panel, not just PIT members) -- strictly BELOW the median retained.
 R4  A5 maxstreak30 = rolling 30-real-day max of |running signed streak|
     (== "longest streak ENDING in window" as the PREREG declares, since the
     running streak at day t is the length of the streak ending at t).
 R5  "Weekly-rebalance variant": ambiguous between hold=5 (ARCHITECTURE SC names
     identity "hold (1/5)") and hold=7 (calendar week on a 7d crypto panel).
     BOTH are computed and reported here; comparison decides which was used.
 R6  "best 2 alphas BY TRAIN net Sharpe": ranked by TRAIN net Sharpe of the
     DECLARED direction (a-priori sign is the alpha's identity; using the other
     direction would be sign-flipping). Both hold variants evaluated in both
     directions per alpha_lib.evaluate (2 look each), matching the 16-look budget
     (6 alphas x2 + 2 weekly x2).
 R7  Entropy at p in {0,1} is defined as 0 (0*log0 = 0), NaN where p is NaN.
 R8  fliprate20 flip indicator: flip_t = 1{up_t != up_{t-1}} on the real-day
     series; the first day of each coin (no predecessor) is dropped.

Run: PYTHONPATH=. .venv/bin/python research/strategy-qa/qa-sign-patterns/qa_harness.py
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "../../.."))
sys.path.insert(0, os.path.join(REPO, "research/alpha-lab"))

import alpha_lib as al  # noqa: E402

DECLARED = {  # long-leg sign fixed a priori by PREREG
    "A1_upfrac20": "+",
    "A2_streak": "-",
    "A3_sign_entropy30": "-",
    "A4_upfrac_cond": "+",
    "A5_maxstreak30": "-",
    "A6_fliprate20": "+",
}


def build_features(close: pd.DataFrame):
    cal = close.index
    cols = {k: {} for k in
            ["upfrac20", "streak", "entropy30", "maxstreak30", "fliprate20", "ret20"]}
    for sym in close.columns:
        s = close[sym].dropna()
        if len(s) < 3:
            continue
        r = s.pct_change().iloc[1:]          # real-day returns, first NaN dropped (R2)
        up = (r > 0)                          # zero = non-up = down (R1)

        # A1: rolling 20 real-day fraction of up days
        upfrac20 = up.rolling(20, min_periods=20).mean()

        # A2: signed running streak
        b = pd.Series(np.where(up, 1.0, -1.0), index=r.index)
        grp = (b != b.shift()).cumsum()
        runlen = b.groupby(grp).cumcount() + 1
        streak = b * runlen

        # A3: binary entropy of 30 real-day up-fraction (R7)
        p = up.rolling(30, min_periods=30).mean()
        ent = pd.Series(0.0, index=p.index)
        m = (p > 0) & (p < 1)
        ent[m] = -(p[m] * np.log2(p[m]) + (1 - p[m]) * np.log2(1 - p[m]))
        ent[p.isna()] = np.nan

        # A5: rolling 30 real-day max of |streak| (R4)
        maxstreak30 = streak.abs().rolling(30, min_periods=30).max()

        # A6: rolling 20 real-day mean of sign-flip indicator (R8)
        u = up.astype(float)
        flip = (u.diff().abs()).iloc[1:]
        fliprate20 = flip.rolling(20, min_periods=20).mean()

        # for A4: 20-real-day total return (R3)
        ret20 = s.pct_change(20).iloc[1:]

        cols["upfrac20"][sym] = upfrac20
        cols["streak"][sym] = streak
        cols["entropy30"][sym] = ent
        cols["maxstreak30"][sym] = maxstreak30
        cols["fliprate20"][sym] = fliprate20
        cols["ret20"][sym] = ret20
    return {k: pd.DataFrame(v).reindex(cal) for k, v in cols.items()}


def main():
    panel = al.load_panel()
    base = al.build_base(panel)
    close = panel["close"]
    print(f"panel: {base.ret.shape[1]} syms, {base.ret.shape[0]} days, "
          f"members/day 2024+ ~{base.member.sum(axis=1).loc['2024':].mean():.0f}")

    F = build_features(close)

    # A4: upfrac20 only where |ret20| < daily XS median (full panel, R3)
    absr = F["ret20"].abs()
    med = absr.median(axis=1)
    cond = absr.lt(med, axis=0)
    upfrac_cond = F["upfrac20"].where(cond)

    alphas = {
        "A1_upfrac20": F["upfrac20"],
        "A2_streak": F["streak"],
        "A3_sign_entropy30": F["entropy30"],
        "A4_upfrac_cond": upfrac_cond,
        "A5_maxstreak30": F["maxstreak30"],
        "A6_fliprate20": F["fliprate20"],
    }

    rows = []
    for name, df in alphas.items():
        rr = al.evaluate("sign-patterns-QA", name, df, base, hold=1)
        rows += rr
        for r in rr:
            print(r)

    # best 2 by TRAIN net Sharpe of declared direction (R6)
    daily = pd.DataFrame(rows)
    decl = daily[[d == DECLARED[a] for a, d in zip(daily["alpha"], daily["direction"])]]
    best2 = decl.sort_values("train_sharpe", ascending=False)["alpha"].head(2).tolist()
    print(f"\nweekly variants for (best-2 by declared-dir TRAIN sharpe): {best2}")

    for name in best2:
        for hold in (5, 7):  # R5: both readings of "weekly"
            rr = al.evaluate("sign-patterns-QA", name, alphas[name], base, hold=hold)
            rows += rr
            for r in rr:
                print(r)

    al.write_results(rows, os.path.join(HERE, "qa_results.csv"))
    print(f"\nwrote {len(rows)} rows -> qa_results.csv")


if __name__ == "__main__":
    main()
