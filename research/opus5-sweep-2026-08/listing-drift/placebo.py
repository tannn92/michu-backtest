"""THE DECISIVE CONTROL.

Alts are melting ice cubes against BTC. A median abnormal return of -25% over 38 days is only
evidence of a LISTING effect if a matched seasoned coin over the SAME calendar window does not
show the same thing. Two placebos:

  P1 CALENDAR-MATCHED: for each event, draw random coins already listed >= 90 days at the event's
     entry date and measure their abnormal return over the IDENTICAL calendar window.
     -> isolates "new listing" from "alt bleed in that particular month".

  P2 SAME-COIN-LATER: the same coin's abnormal return over an equal-length window much later in
     its life (d200->d238, d400->d438). -> isolates AGE from coin identity. Survivorship note:
     P2 can only use coins that lived long enough, which biases P2 toward the survivors, i.e.
     AGAINST finding decay later -> P2 flatters the hypothesis and is read with that in mind.

  P3 AGE PROFILE: median daily abnormal log return as a function of coin age, all coins pooled.
     If the bleed rate is flat in age there is no listing event, only a permanent alt drag.

  PYTHONPATH=... .venv/bin/python research/opus5-sweep-2026-08/listing-drift/placebo.py
"""
from __future__ import annotations

import datetime as dt
import json
import os

import numpy as np

from event_study import KMAX, boot_ci, boot_p_two_sided, build_panel, car_matrix, cohort

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
SCRATCH = os.path.join(HERE, "scratch")
DAY = 86_400_000
SEED = 20260826
N_DRAW = 40  # placebo draws per event


def _date(ms: int) -> str:
    return dt.datetime.fromtimestamp(ms / 1000, dt.UTC).strftime("%Y-%m-%d")


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    events, bars, btc, _ = build_panel()
    events = [e for e in events if e["symbol"] != "BTCUSDT"]
    rng = np.random.default_rng(SEED)

    # per-symbol date -> index and abnormal daily log return series
    series = {}
    for e in events:
        rows = [r for r in bars[e["symbol"]] if int(r[0]) <= e["era_end_ms"]]
        if len(rows) < 2:
            continue
        d = [_date(int(r[0])) for r in rows]
        ab = np.zeros(len(rows))
        for i in range(1, len(rows)):
            ab[i] = float(np.log(rows[i][4] / rows[i - 1][4])) - btc.get(d[i], 0.0)
        series[e["symbol"]] = {"dates": d, "ab": ab, "idx": {dd: i for i, dd in enumerate(d)},
                              "day0": e["day0"], "n": len(rows)}

    def win_ret(sym: str, i0: int, i1: int) -> float | None:
        s = series.get(sym)
        if s is None or i1 >= s["n"] or i0 >= s["n"]:
            return None
        return float(s["ab"][i0 + 1:i1 + 1].sum())

    def win_ret_dates(sym: str, d_start: str, d_end: str) -> float | None:
        s = series.get(sym)
        if s is None:
            return None
        i0 = s["idx"].get(d_start)
        i1 = s["idx"].get(d_end)
        if i0 is None or i1 is None or i1 <= i0:
            return None
        return float(s["ab"][i0 + 1:i1 + 1].sum())

    A, Z = 7, 45
    rep: dict = {}

    # ---------------- P1 calendar-matched placebo
    ev_vals, pl_vals, pl_paired, months, cohorts = [], [], [], [], []
    syms = list(series)
    for e in events:
        s = series[e["symbol"]]
        if s["n"] <= Z:
            continue
        d_start, d_end = s["dates"][A], s["dates"][Z]
        r_ev = win_ret(e["symbol"], A, Z)
        if r_ev is None:
            continue
        # eligible controls: listed >= 90 days before d_start, and covering the whole window
        pool = []
        for c in syms:
            sc = series[c]
            if c == e["symbol"]:
                continue
            i0 = sc["idx"].get(d_start)
            if i0 is None or i0 < 90:
                continue
            if sc["idx"].get(d_end) is None:
                continue
            pool.append(c)
        if len(pool) < 10:
            continue
        draw = rng.choice(len(pool), size=min(N_DRAW, len(pool)), replace=False)
        vals = [win_ret_dates(pool[j], d_start, d_end) for j in draw]
        vals = [v for v in vals if v is not None]
        if not vals:
            continue
        ev_vals.append(r_ev)
        pl_vals.extend(vals)
        pl_paired.append(r_ev - float(np.median(vals)))
        months.append(e["day0"][:7])
        cohorts.append(cohort(e["day0"]))

    ev = np.array(ev_vals)
    pl = np.array(pl_vals)
    pp = np.array(pl_paired)
    mo = np.array(months)
    co = np.array(cohorts)
    lo_e, hi_e, be = boot_ci(ev, mo, np.median, b=5000)
    lo_p, hi_p, bp = boot_ci(pp, mo, np.median, b=5000)
    rep["P1_calendar_matched"] = {
        "n_events": int(len(ev)),
        "n_placebo_draws": int(len(pl)),
        "event_median_pct": float(np.median(ev) * 100),
        "event_ci_pct": [lo_e * 100, hi_e * 100],
        "placebo_median_pct": float(np.median(pl) * 100),
        "placebo_mean_pct": float(np.mean(pl) * 100),
        "paired_diff_median_pct": float(np.median(pp) * 100),
        "paired_diff_ci_pct": [lo_p * 100, hi_p * 100],
        "paired_diff_p": boot_p_two_sided(bp),
        "event_frac_neg": float((ev < 0).mean()),
        "placebo_frac_neg": float((pl < 0).mean()),
    }
    # per-cohort paired difference: does the LISTING-SPECIFIC excess hold out of sample?
    bycoh = {}
    for c in ["C1_2019-21", "C2_2022-23", "C3_2024-25", "TEST_2026"]:
        m = co == c
        if m.sum() < 10:
            continue
        lo_c, hi_c, bc = boot_ci(pp[m], mo[m], np.median, b=5000)
        bycoh[c] = {"n": int(m.sum()),
                    "event_median_pct": float(np.median(ev[m]) * 100),
                    "paired_diff_median_pct": float(np.median(pp[m]) * 100),
                    "ci_pct": [lo_c * 100, hi_c * 100], "p": boot_p_two_sided(bc)}
    rep["P1_by_cohort"] = bycoh

    # ---------------- P2 same coin, later window
    p2 = {}
    for label, off in [("d200_d238", 193), ("d400_d438", 393)]:
        a, b = [], []
        for e in events:
            s = series.get(e["symbol"])
            if s is None or s["n"] <= Z + off:
                continue
            r1 = win_ret(e["symbol"], A, Z)
            r2 = win_ret(e["symbol"], A + off, Z + off)
            if r1 is None or r2 is None:
                continue
            a.append(r1)
            b.append(r2)
        a, b = np.array(a), np.array(b)
        if len(a) < 20:
            continue
        d = a - b
        lo, hi, bb = boot_ci(d, None, np.median, b=5000)
        p2[label] = {"n": int(len(a)),
                     "early_d7_d45_median_pct": float(np.median(a) * 100),
                     "later_median_pct": float(np.median(b) * 100),
                     "diff_median_pct": float(np.median(d) * 100),
                     "diff_ci_pct": [lo * 100, hi * 100], "diff_p": boot_p_two_sided(bb)}
    rep["P2_same_coin_later"] = p2

    # ---------------- P3 age profile of the bleed rate
    buckets = [(1, 7), (8, 14), (15, 30), (31, 45), (46, 60), (61, 90), (91, 120), (121, 180),
               (181, 270), (271, 365), (366, 547), (548, 730), (731, 1095), (1096, 3000)]
    prof = {}
    for lo_a, hi_a in buckets:
        vals = []
        for sym, s in series.items():
            hi2 = min(hi_a, s["n"] - 1)
            if hi2 < lo_a:
                continue
            seg = s["ab"][lo_a:hi2 + 1]
            if len(seg) >= 3:
                vals.append(float(seg.mean()))  # mean daily abnormal log ret in that age band
        if len(vals) < 20:
            continue
        v = np.array(vals)
        lo_c, hi_c, bb = boot_ci(v, None, np.median, b=3000)
        prof[f"age_{lo_a}_{hi_a}"] = {"n_coins": int(len(v)),
                                      "median_bps_per_day": float(np.median(v) * 1e4),
                                      "mean_bps_per_day": float(np.mean(v) * 1e4),
                                      "ci_bps": [lo_c * 1e4, hi_c * 1e4],
                                      "p": boot_p_two_sided(bb)}
    rep["P3_age_profile_bps_per_day"] = prof

    with open(os.path.join(OUT, "placebo.json"), "w") as f:
        json.dump(rep, f, indent=1)

    p1 = rep["P1_calendar_matched"]
    print("=== P1 calendar-matched placebo (d7->d45, abnormal vs BTC, log) ===")
    print(f"  events           n={p1['n_events']:>5}  median {p1['event_median_pct']:+7.2f}%  "
          f"CI [{p1['event_ci_pct'][0]:+.2f},{p1['event_ci_pct'][1]:+.2f}]  fracNeg {p1['event_frac_neg']*100:.1f}%")
    print(f"  seasoned placebo n={p1['n_placebo_draws']:>5}  median {p1['placebo_median_pct']:+7.2f}%  "
          f"mean {p1['placebo_mean_pct']:+7.2f}%  fracNeg {p1['placebo_frac_neg']*100:.1f}%")
    print(f"  PAIRED DIFF (event - matched control): {p1['paired_diff_median_pct']:+7.2f}%  "
          f"CI [{p1['paired_diff_ci_pct'][0]:+.2f},{p1['paired_diff_ci_pct'][1]:+.2f}]  p={p1['paired_diff_p']:.4f}")
    print("\n=== P1 paired excess by cohort (event - calendar-matched control) ===")
    for c, v in rep["P1_by_cohort"].items():
        print(f"  {c:<12} n={v['n']:>4}  event {v['event_median_pct']:+7.2f}%  "
              f"EXCESS {v['paired_diff_median_pct']:+7.2f}%  CI [{v['ci_pct'][0]:+.2f},{v['ci_pct'][1]:+.2f}]  p={v['p']:.4f}")
    print("\n=== P2 same coin, later window ===")
    for k, v in p2.items():
        print(f"  {k}: n={v['n']:>4} early {v['early_d7_d45_median_pct']:+7.2f}%  later {v['later_median_pct']:+7.2f}%"
              f"  diff {v['diff_median_pct']:+7.2f}% CI [{v['diff_ci_pct'][0]:+.2f},{v['diff_ci_pct'][1]:+.2f}] p={v['diff_p']:.4f}")
    print("\n=== P3 age profile: median daily abnormal log return vs BTC (bps/day) ===")
    for k, v in prof.items():
        print(f"  {k:<16} n={v['n_coins']:>4}  {v['median_bps_per_day']:+8.2f} bps/day"
              f"  CI [{v['ci_bps'][0]:+7.2f},{v['ci_bps'][1]:+7.2f}]  p={v['p']:.4f}")
    print(f"\nwrote {os.path.join(OUT, 'placebo.json')}")


if __name__ == "__main__":
    main()
