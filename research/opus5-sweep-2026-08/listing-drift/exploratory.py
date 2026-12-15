"""EXPLORATORY (post-hoc, NOT pre-registered, NOT verdict-bearing).

Three conditioning cuts people always ask for after a null event study. Every one of these
is a NEW forking path and is counted as such in FINDINGS.md.

  A) conditional on the day0->day7 pump size (the hypothesis says decay follows a PUMP)
  B) token freshness at perp listing (brand-new token vs seasoned coin) -- the unlock/insider
     mechanism only exists for brand-new tokens
  C) listing-day-only reaction (d0 open->close) for reference

  PYTHONPATH=. .venv/bin/python research/opus5-sweep-2026-08/listing-drift/exploratory.py
"""
from __future__ import annotations

import datetime as dt
import json
import os

import numpy as np

from event_study import (KMAX, boot_ci, boot_p_two_sided, build_panel, car_matrix, cohort,
                         window_ret)

HERE = os.path.dirname(os.path.abspath(__file__))
SCRATCH = os.path.join(HERE, "scratch")
OUT = os.path.join(HERE, "out")
DAY = 86_400_000


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    events, bars, btc, seasoned = build_panel()
    for e in events:
        e["cohort"] = cohort(e["day0"])
        e["month"] = e["day0"][:7]
    car, alive, valid = car_matrix(events, bars, btc)
    month = np.array([e["month"] for e in events])
    coh = np.array([e["cohort"] for e in events])
    train = coh != "TEST_2026"
    rep = {}

    # ---------------- A) conditional on the d0->d7 pump
    r, ok = window_ret(car, alive, valid, 7, 45)
    pump = car[:, 7]  # abnormal d0->d7
    base = train & ok & valid[:, 7]
    cuts = {
        "pumped_gt_+20%": base & (pump > np.log(1.20)),
        "pumped_+0..+20%": base & (pump > 0) & (pump <= np.log(1.20)),
        "flat_-20..0%": base & (pump <= 0) & (pump > np.log(0.80)),
        "dumped_lt_-20%": base & (pump <= np.log(0.80)),
    }
    a = {}
    for name, m in cuts.items():
        v = r[m]
        if len(v) < 10:
            continue
        lo, hi, b = boot_ci(v, month[m], np.median, b=5000)
        a[name] = {"n": int(len(v)), "median_abn_pct": float(np.median(v) * 100),
                   "mean_abn_pct": float(np.mean(v) * 100),
                   "ci_month_pct": [lo * 100, hi * 100], "p": boot_p_two_sided(b),
                   "frac_neg": float((v < 0).mean())}
    rep["A_conditional_on_pump_d7_d45"] = a

    # ---------------- B) token freshness at perp listing
    sp = os.path.join(SCRATCH, "spot_first.json")
    if os.path.exists(sp):
        spot = json.load(open(sp))
        age_days = np.array([
            ((e["day0_ms"] - spot[e["symbol"]]) / DAY) if spot.get(e["symbol"]) else np.nan
            for e in events])
        known = np.isfinite(age_days)
        age = np.nan_to_num(age_days, nan=-1e9)
        fresh = base & known & (age <= 45)
        seasoned_m = base & known & (age > 365)
        mid = base & known & (age > 45) & (age <= 365)
        b_out = {}
        for name, m in [("fresh_token_<=45d", fresh), ("mid_45d..1y", mid), ("seasoned_>1y", seasoned_m)]:
            v = r[m]
            if len(v) < 10:
                continue
            lo, hi, bb = boot_ci(v, month[m], np.median, b=5000)
            b_out[name] = {"n": int(len(v)), "median_abn_pct": float(np.median(v) * 100),
                           "mean_abn_pct": float(np.mean(v) * 100),
                           "ci_month_pct": [lo * 100, hi * 100], "p": boot_p_two_sided(bb),
                           "frac_neg": float((v < 0).mean())}
        b_out["_median_age_days"] = float(np.nanmedian(age_days))
        b_out["_n_resolved"] = int(np.isfinite(age_days).sum())
        rep["B_token_freshness_d7_d45"] = b_out

    # ---------------- C) listing-day open->close (reference only, not tradeable at that price)
    d0 = []
    for e in events:
        rows = [x for x in bars[e["symbol"]] if int(x[0]) <= e["era_end_ms"]]
        if rows:
            d0.append(float(np.log(rows[0][4] / rows[0][1])))
    d0 = np.array(d0)
    rep["C_listing_day_open_to_close"] = {
        "n": int(len(d0)), "median_pct": float(np.median(d0) * 100),
        "mean_pct": float(np.mean(d0) * 100),
        "frac_pos": float((d0 > 0).mean()),
    }

    # ---------------- D) exhaustive entry/exit grid (to show how many paths exist)
    grid = {}
    best = None
    for a_ in [0, 1, 3, 5, 7, 10, 14, 21, 30]:
        for z_ in [7, 14, 21, 30, 45, 60]:
            if z_ <= a_:
                continue
            rr, okk = window_ret(car, alive, valid, a_, z_)
            m = train & okk
            v = rr[m]
            if len(v) < 30:
                continue
            lo, hi, bb = boot_ci(v, month[m], np.median, b=2000)
            p = boot_p_two_sided(bb)
            grid[f"d{a_}_d{z_}"] = {"n": int(len(v)), "median_pct": float(np.median(v) * 100), "p": p}
            if best is None or abs(np.median(v)) > abs(best[1]):
                best = (f"d{a_}_d{z_}", float(np.median(v)), p)
    rep["D_full_grid_train_vs_BTC"] = {"cells": grid, "n_cells": len(grid),
                                       "largest_abs_median": best,
                                       "n_p_below_0.05": sum(1 for c in grid.values() if c["p"] < 0.05)}

    # ---------------- E) is the effect concentrated in untradeable junk?
    qv = np.array([float(np.median([x[6] for x in bars[e["symbol"]][:8]])) for e in events])
    e_out = {}
    for name, m in [("qvol_lt_$5M", base & (qv < 5e6)),
                    ("qvol_$5-50M", base & (qv >= 5e6) & (qv < 5e7)),
                    ("qvol_$50-250M", base & (qv >= 5e7) & (qv < 2.5e8)),
                    ("qvol_gt_$250M", base & (qv >= 2.5e8))]:
        v = r[m]
        if len(v) < 10:
            continue
        lo, hi, bb = boot_ci(v, month[m], np.median, b=5000)
        e_out[name] = {"n": int(len(v)), "median_abn_pct": float(np.median(v) * 100),
                       "mean_abn_pct": float(np.mean(v) * 100),
                       "ci_month_pct": [lo * 100, hi * 100], "p": boot_p_two_sided(bb),
                       "frac_neg": float((v < 0).mean()),
                       "short_simple_mean_pct": float(np.mean(-np.expm1(v)) * 100)}
    e_out["_median_qvol_d0_d7_usd"] = float(np.median(qv))
    rep["E_liquidity_bucket_d7_d45"] = e_out

    with open(os.path.join(OUT, "exploratory.json"), "w") as f:
        json.dump(rep, f, indent=1)
    print(json.dumps(rep, indent=1)[:6000])


if __name__ == "__main__":
    main()
