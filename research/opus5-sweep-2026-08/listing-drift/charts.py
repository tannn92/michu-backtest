"""Charts for the listing-drift event study (PNG into out/).

  PYTHONPATH=. .venv/bin/python research/opus5-sweep-2026-08/listing-drift/charts.py
"""
from __future__ import annotations

import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
SCRATCH = os.path.join(HERE, "scratch")

SURFACE = "#fcfcfb"
INK = "#0b0b0b"
INK2 = "#52514e"
GRID = "#dcdbd6"
# validated categorical order (dataviz reference palette, light mode)
S = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#4a3aa7", "#e34948"]

COHORTS = ["C1_2019-21", "C2_2022-23", "C3_2024-25", "TEST_2026"]
LBL = {"C1_2019-21": "C1 2019-21", "C2_2022-23": "C2 2022-23",
       "C3_2024-25": "C3 2024-25", "TEST_2026": "TEST 2026", "ALL_train": "All train"}


def _style(ax, title, xlabel, ylabel):
    ax.set_facecolor(SURFACE)
    ax.grid(True, color=GRID, lw=0.6, zorder=0)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(GRID)
    ax.tick_params(colors=INK2, labelsize=9)
    ax.set_title(title, color=INK, fontsize=12, loc="left", pad=10)
    ax.set_xlabel(xlabel, color=INK2, fontsize=9)
    ax.set_ylabel(ylabel, color=INK2, fontsize=9)
    ax.axhline(0, color=INK2, lw=1.0, zorder=1)


def fig(w=8.6, h=4.6):
    f, ax = plt.subplots(figsize=(w, h), dpi=150)
    f.patch.set_facecolor(SURFACE)
    return f, ax


def chart_car_cohorts(rep, bench="vs_BTC", stat="median", fname="car_cohorts.png"):
    cur = rep["curves"][bench]
    f, ax = fig()
    for i, c in enumerate(COHORTS):
        y = np.array(cur[c][stat], dtype=float) * 100
        k = np.arange(len(y))
        ax.plot(k, y, lw=2.0, color=S[i], label=f"{LBL[c]} (n={cur[c]['n']})", zorder=3)
        j = np.isfinite(y)
        if j.any():
            last = np.flatnonzero(j)[-1]
            # stagger so near-equal end values don't collide
            ax.annotate(f"{y[last]:+.0f}%", (k[last], y[last]), color=S[i], fontsize=9,
                        xytext=(5, [6, -8, 0, 8][i % 4]), textcoords="offset points", va="center")
    _style(ax, f"Cumulative {stat} abnormal return after perp listing ({bench.replace('_', ' ')})",
           "event day (day 0 = first real trading day, entry at its close)",
           f"{stat} CAR, % (log)")
    ax.legend(frameon=False, fontsize=9, labelcolor=INK2, loc="best")
    ax.set_xlim(0, 60)
    f.tight_layout()
    f.savefig(os.path.join(OUT, fname), facecolor=SURFACE)
    plt.close(f)


def chart_pooled_ci(rep, bench="vs_BTC", fname="car_pooled_ci.png"):
    cur = rep["curves"][bench]["ALL_train"]
    med = np.array(cur["median"], dtype=float) * 100
    mean = np.array(cur["mean"], dtype=float) * 100
    k = np.arange(len(med))
    f, ax = fig()
    pts = sorted(int(x) for x in cur["median_ci_pts"])
    lo = [cur["median_ci_pts"][str(p)][0] * 100 for p in pts]
    hi = [cur["median_ci_pts"][str(p)][1] * 100 for p in pts]
    ax.fill_between(pts, lo, hi, color=S[0], alpha=0.16, lw=0, zorder=2,
                    label="median 95% CI (month-clustered)")
    ax.plot(k, med, lw=2.0, color=S[0], label=f"median (n={cur['n']})", zorder=4)
    ax.plot(k, mean, lw=2.0, color=S[1], ls=(0, (5, 2)), label="mean", zorder=3)
    _style(ax, "Train cohorts pooled: cumulative abnormal return vs BTC",
           "event day", "CAR, % (log)")
    ax.legend(frameon=False, fontsize=9, labelcolor=INK2, loc="best")
    ax.set_xlim(0, 60)
    f.tight_layout()
    f.savefig(os.path.join(OUT, fname), facecolor=SURFACE)
    plt.close(f)


def chart_benchmarks(rep, fname="car_benchmarks.png"):
    f, ax = fig()
    for i, b in enumerate(["vs_BTC", "raw", "vs_seasoned"]):
        y = np.array(rep["curves"][b]["ALL_train"]["median"], dtype=float) * 100
        ax.plot(np.arange(len(y)), y, lw=2.0, color=S[i], label=b.replace("_", " "), zorder=3)
    _style(ax, "Benchmark sensitivity: median CAR, train cohorts pooled", "event day", "median CAR, % (log)")
    ax.legend(frameon=False, fontsize=9, labelcolor=INK2, loc="best")
    ax.set_xlim(0, 60)
    f.tight_layout()
    f.savefig(os.path.join(OUT, fname), facecolor=SURFACE)
    plt.close(f)


def chart_funding(strat, fname="funding_profile.png"):
    prof = strat["funding_profile"]
    f, ax = fig()
    for i, c in enumerate(COHORTS):
        d = prof.get(c, {}).get("median_daily_bps", {})
        if not d:
            continue
        ks = sorted(int(x) for x in d)
        ax.plot(ks, [d[str(k)] for k in ks], lw=2.0, color=S[i], label=LBL[c], zorder=3)
    _style(ax, "Funding a SHORT receives per event day (median across listings)",
           "event day", "bps/day  (+ = short is paid)")
    ax.legend(frameon=False, fontsize=9, labelcolor=INK2, loc="best")
    ax.set_xlim(1, 60)
    f.tight_layout()
    f.savefig(os.path.join(OUT, fname), facecolor=SURFACE)
    plt.close(f)


def chart_equity(names, fname="equity.png"):
    f, ax = fig()
    for i, nm in enumerate(names):
        p = os.path.join(SCRATCH, f"eq_{nm}.npy")
        if not os.path.exists(p):
            continue
        r = np.load(p)
        dates = json.load(open(os.path.join(SCRATCH, f"dates_{nm}.json")))
        eq = (np.cumprod(1 + r) - 1) * 100
        x = np.array([np.datetime64(d) for d in dates])
        ax.plot(x, eq, lw=2.0, color=S[i], label=nm, zorder=3)
    _style(ax, "Calendar-time short-new-listings portfolio, NET equity",
           "date", "cumulative net return, %")
    ax.legend(frameon=False, fontsize=9, labelcolor=INK2, loc="best")
    f.autofmt_xdate()
    f.tight_layout()
    f.savefig(os.path.join(OUT, fname), facecolor=SURFACE)
    plt.close(f)


def chart_age_profile(pl, fname="age_profile.png"):
    """THE key chart: bleed rate vs BTC as a function of coin age, with the permanent-drag floor."""
    prof = pl["P3_age_profile_bps_per_day"]
    labels, mid, med, lo, hi = [], [], [], [], []
    for k, v in prof.items():
        a, b = k.replace("age_", "").split("_")
        labels.append(f"{a}-{b}")
        mid.append((int(a) + int(b)) / 2)
        med.append(v["median_bps_per_day"])
        lo.append(v["ci_bps"][0])
        hi.append(v["ci_bps"][1])
    x = np.arange(len(med))
    f, ax = fig(9.0, 4.8)
    ax.fill_between(x, lo, hi, color=S[0], alpha=0.16, lw=0, zorder=2, label="95% CI")
    ax.plot(x, med, lw=2.0, color=S[0], marker="o", ms=5, zorder=4, label="median coin")
    floor = float(np.median(med[-5:]))
    ax.axhline(floor, color=S[1], lw=2.0, ls=(0, (5, 2)), zorder=3,
               label=f"mature-alt drag floor ≈ {floor:.0f} bps/day")
    ax.fill_between(x[:5], med[:5], floor, color=S[1], alpha=0.10, lw=0, zorder=1)
    _style(ax, "Where the listing effect actually lives: bleed vs BTC by coin AGE",
           "coin age, days since first real trading day", "median daily abnormal log return, bps/day")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=45, ha="right", fontsize=8)
    ax.annotate("listing-specific EXCESS\n(decays away by ~day 120)", (1.0, -120), color=INK2,
                fontsize=9, ha="left")
    ax.legend(frameon=False, fontsize=9, labelcolor=INK2, loc="lower right")
    f.tight_layout()
    f.savefig(os.path.join(OUT, fname), facecolor=SURFACE)
    plt.close(f)


def chart_placebo(pl, fname="placebo.png"):
    b = pl["P1_by_cohort"]
    cs = list(b)
    x = np.arange(len(cs))
    ev = [b[c]["event_median_pct"] for c in cs]
    xs = [b[c]["paired_diff_median_pct"] for c in cs]
    ctrl = [e - d for e, d in zip(ev, xs)]
    w = 0.26
    f, ax = fig(8.2, 4.4)
    ax.bar(x - w - 0.01, ev, w, color=S[0], label="new listing (d7→d45)", zorder=3)
    ax.bar(x, ctrl, w, color=S[1], label="calendar-matched seasoned control", zorder=3)
    ax.bar(x + w + 0.01, xs, w, color=S[2], label="listing-specific EXCESS", zorder=3)
    for xi, vals in zip(x, zip(ev, ctrl, xs)):
        for off, v in zip((-w - 0.01, 0, w + 0.01), vals):
            ax.annotate(f"{v:.0f}", (xi + off, v), color=INK2, fontsize=8, ha="center",
                        va="top", xytext=(0, -3), textcoords="offset points")
    _style(ax, "The placebo: most of the raw decay is generic alt bleed, not the listing",
           "", "median abnormal return vs BTC, % (log)")
    ax.set_xticks(x)
    ax.set_xticklabels([LBL[c] for c in cs], fontsize=9)
    ax.legend(frameon=False, fontsize=9, labelcolor=INK2, loc="lower left")
    f.tight_layout()
    f.savefig(os.path.join(OUT, fname), facecolor=SURFACE)
    plt.close(f)


def main() -> None:
    rep = json.load(open(os.path.join(OUT, "event_study.json")))
    chart_car_cohorts(rep, "vs_BTC", "median", "car_cohorts_median.png")
    chart_car_cohorts(rep, "vs_BTC", "mean", "car_cohorts_mean.png")
    chart_pooled_ci(rep)
    chart_benchmarks(rep)
    pp = os.path.join(OUT, "placebo.json")
    if os.path.exists(pp):
        pl = json.load(open(pp))
        chart_age_profile(pl)
        chart_placebo(pl)
    sp = os.path.join(OUT, "strategy.json")
    if os.path.exists(sp):
        strat = json.load(open(sp))
        chart_funding(strat)
        chart_equity(["W1_hedged_net", "W1_althedge_net", "W1_stop50_althedge", "W1_hedged_n20"])
    print("charts ->", OUT)


if __name__ == "__main__":
    main()
