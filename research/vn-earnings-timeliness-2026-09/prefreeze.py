"""PRE-FREEZE data facts for `vn-earnings-timeliness-2026-09`.

COUNTS AND DATES ONLY. This script never touches a return, never ranks anything against a
return, never simulates a portfolio. Its output is quoted in PREREG §0/§3/§4 so that the
frozen document contains real numbers instead of guesses (same protocol as the parent).

    .venv/bin/python research/vn-earnings-timeliness-2026-09/prefreeze.py <scratch>
"""
from __future__ import annotations

import glob
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.abspath(os.path.join(HERE, "..", "opus5-sweep-2026-08", "vn-factors"))
GY = os.path.abspath(os.path.join(HERE, "..", "vn-graveyard-transfer-2026-09"))
FF = os.path.abspath(os.path.join(HERE, "..", "vn-flow-fundamental-2026-09"))
PEAD = os.path.abspath(os.path.join(HERE, "..", "vn-pead-2026-09"))
for p in (HERE, PARENT, GY, FF, PEAD):
    sys.path.insert(0, p)

import pead_data as pdta                                              # noqa: E402
import pead_lib as pl                                                 # noqa: E402
import tim_data as td                                                 # noqa: E402
import vn_factors as vf                                               # noqa: E402
import vn_store                                                       # noqa: E402
import vnff_data as vd                                                # noqa: E402
from run_factors import Study                                         # noqa: E402

SPLIT_CUT = pd.Timestamp("2022-06-30")
SPLIT_END = pd.Timestamp("2026-08-28")


def main() -> None:
    scratch = sys.argv[1]
    st = Study(scratch)
    cal = st.cal
    n_sess = len(cal)
    panel = st.p
    print("=" * 96)
    print("PRE-FREEZE FACTS — counts and dates only, no signal->return relation exists yet")
    print("=" * 96)
    c = panel["close"]
    avail = c.notna()
    n = int(avail.sum().sum())
    print(f"panel {c.shape[1]} symbols x {c.shape[0]} sessions {c.index[0].date()}..{c.index[-1].date()}")
    print(f"  FILLED {int((avail & ~panel['traded']).sum().sum())/n:.1%} · "
          f"limit-UP {int(panel['lim_up'].sum().sum())/n:.2%} · "
          f"limit-DOWN {int(panel['lim_dn'].sum().sum())/n:.2%}")
    dead = [s for s in c.columns if c[s].last_valid_index() is not None
            and c[s].last_valid_index() < c.index[-1] - pd.Timedelta(days=30)]
    print(f"  series ending early: {len(dead)}/{c.shape[1]} ({len(dead)/c.shape[1]:.0%})")
    ix = panel["index"]
    print(f"  VNINDEX {len(ix)} bars, last {ix.index[-1].date()} = {float(ix.iloc[-1]):,.2f}")

    fin_syms = sorted(os.path.basename(p) for p in glob.glob(os.path.join(vd.FIN_ROOT, "*"))
                      if os.path.isdir(p))
    print(f"\nfinancial-statement symbol dirs: {len(fin_syms)}")
    ev = td.build_events(fin_syms, verbose=True)
    ev = pdta.attach_sessions(ev, cal, "eff_date")
    print(f"  symbol-periods with a session anchor: {int((ev['i_t'] > 0).sum()):,}")
    ev = ev[(ev["lag_days"] >= pl.LAG_MIN) & (ev["lag_days"] <= pl.LAG_MAX) & (ev["i_t"] > 0)]
    ev = ev.sort_values(["t", "symbol"]).reset_index(drop=True)
    ev["i_next"] = pl.next_event_index(ev, n_sess)
    uni_m = st.universe("M", vf.HIST_MOM)
    ev["in_pool"] = pl.pool_membership(ev, cal, uni_m)
    print(f"  after the §3b sanity window [15,120]d: {len(ev):,} "
          f"({int(ev['in_pool'].sum()):,} in the PIT top-100 pool)")

    # publish coverage
    lst = pd.read_csv(sorted(glob.glob(os.path.join(vn_store.STORE, "_meta", "listing_*.csv")))[-1])
    lst["symbol"] = lst["symbol"].astype(str).str.upper()
    exch = dict(zip(lst["symbol"], lst["exchange"].astype(str)))
    ev["exch"] = ev["symbol"].map(exch).fillna("?")
    big = ev[(ev["fyear"] >= 2018) & ev["exch"].isin(["HSX", "HNX"])]
    print(f"  publish_date coverage, fiscal 2018+ HSX/HNX rows: {float(big['has_publish'].mean()):.1%}")
    for x in ("HSX", "HNX", "UPCOM"):
        s = ev[(ev["fyear"] >= 2018) & (ev["exch"] == x)]
        if len(s):
            print(f"     {x:6s} {float(s['has_publish'].mean()):.1%}  (n {len(s):,})")

    # lag distribution by fiscal quarter (publish era, pool)
    pe = ev[ev["has_publish"] & ev["in_pool"]]
    print("\nlag_days by fiscal quarter (publish era, pool events):")
    print(pe.groupby("quarter")["lag_days"].describe(percentiles=[.1, .5, .9]).round(1).to_string())


    # ---- how often is the stored publish_date beyond the statutory deadline? ----
    print("\n  lag beyond the statutory deadline (Q1/Q2/Q3 45d, Q4 90d) — the")
    print("  'is this the reviewed/audited document rather than the first release?' probe:")
    pe2 = ev[ev["has_publish"] & ev["in_pool"]].copy()
    ded = np.where(pe2["quarter"] == 4, 90, 45)
    over = pd.to_numeric(pe2["lag_days"], errors="coerce").to_numpy() > ded
    for q in (1, 2, 3, 4):
        m = (pe2["quarter"] == q).to_numpy()
        print(f"     Q{q}: {float(over[m].mean()):.1%} of {int(m.sum()):,} pool events "
              f"published AFTER the statutory deadline")
    yy = pe2.groupby(pe2["t"].dt.year).size()
    print("  pool publish-era events per calendar year: " + " ".join(f"{y}:{v}" for y, v in yy.items()))

    # ---- timeliness features ---------------------------------------------
    ev = td.add_timeliness(ev, ev["in_pool"].to_numpy(), min_priors=td.OWN_MIN_PRIORS)
    ev2 = td.add_timeliness(ev, ev["in_pool"].to_numpy(), min_priors=2)
    ev["T1_strict"] = ev2["T1"]

    p1 = ev[ev["in_pool"] & ev["has_publish"]]
    for nm in ("T1", "T1_strict", "T2raw", "S4_parent", "T1_lag1"):
        f = np.isfinite(pd.to_numeric(p1[nm], errors="coerce"))
        w = p1[f]
        print(f"\n{nm:10s}: finite for {int(f.sum()):,} of {len(p1):,} pool publish events "
              f"({f.mean():.0%}); first session {w['t'].min().date() if len(w) else 'n/a'}")
        if nm in ("T1", "T1_strict"):
            print(f"            own_n_priors distribution: "
                  + " ".join(f"{k}:{v}" for k, v in
                             p1["own_n_priors"].value_counts().sort_index().items()))
            print(f"            T1 value: p10 {np.nanpercentile(w[nm],10):+.0f}d "
                  f"median {np.nanmedian(w[nm]):+.0f}d p90 {np.nanpercentile(w[nm],90):+.0f}d")

    # ---- THE STRUCTURAL FACT: is the variable a CALENDAR variable? --------
    print("\n" + "=" * 96)
    print("STRUCTURAL CHECK — how much of each variable varies WITHIN one (signal session x")
    print("fiscal period) cell?  A variable that is constant inside such a cell is a pure")
    print("function of the announcement DATE, i.e. a calendar variable by construction.")
    print("=" * 96)
    q = p1[np.isfinite(p1["T1"])]
    for nm in ("T1", "T2raw", "S4_parent", "lag_days"):
        v = pd.to_numeric(q[nm], errors="coerce")
        g = q.assign(_v=v).groupby(["t", "period"])["_v"]
        sizes = g.size()
        multi = sizes[sizes >= 2].index
        if len(multi) == 0:
            print(f"  {nm:10s}: no cell with >= 2 events")
            continue
        sd_within = g.std().reindex(multi)
        sd_total = float(v.std())
        share_zero = float((sd_within.fillna(0.0) < 1e-9).mean())
        print(f"  {nm:10s}: cells with >=2 events {len(multi):5d} · mean within-cell sd "
              f"{float(sd_within.mean()):8.3f} · total sd {sd_total:8.3f} · "
              f"share of cells with EXACTLY zero within-cell variation {share_zero:.1%}")
    # same, per signal session only (mixing fiscal periods)
    print("  [same, grouping by signal SESSION only, i.e. mixing fiscal periods]")
    for nm in ("T1", "T2raw", "S4_parent"):
        v = pd.to_numeric(q[nm], errors="coerce")
        g = q.assign(_v=v).groupby("t")["_v"]
        sizes = g.size()
        multi = sizes[sizes >= 2].index
        sd_within = g.std().reindex(multi)
        print(f"  {nm:10s}: mean within-session sd {float(sd_within.mean()):8.3f} · "
              f"share of sessions with zero variation {float((sd_within.fillna(0)<1e-9).mean()):.1%}")

    # ---- ranking + exposure (no returns) ----------------------------------
    print("\n" + "=" * 96)
    print("EXPOSURE / POWER — how many names is a top-quintile book actually holding?")
    print("=" * 96)
    for min_pri, tag in ((1, "T1 (>=1 prior)"), (2, "T1 (>=2 priors)")):
        col = "T1" if min_pri == 1 else "T1_strict"
        w0 = p1.loc[np.isfinite(p1[col]), "t"].min()
        sub = p1[np.isfinite(p1[col]) & (p1["t"] >= w0)].sort_values(["t", "symbol"]).reset_index(drop=True)
        rk = pl.rank_in_cohort(sub, col)
        sub = sub.assign(rk=rk)
        print(f"\n  {tag}: W0 = {w0.date()} · events {len(sub):,} · ranked "
              f"{int(rk.notna().sum()):,} ({rk.notna().mean():.0%}) · "
              f"long-leg events {int((rk >= 0.80).sum()):,}")
        for hold in (20, 60):
            act = pl.active_sets(sub[rk.notna()], hold, n_sess)
            na = np.array([len(s) for s in act])[cal >= w0]
            actl = pl.active_sets(sub[(rk >= 0.80) & rk.notna()], hold, n_sess)
            nl = np.array([len(s) for s in actl])[cal >= w0]
            rb = [d for d in vf._rebal_dates(cal, "W") if d >= w0]
            pos = {d: i for i, d in enumerate(cal[cal >= w0])}
            nlr = np.array([nl[pos[d]] for d in rb if d in pos])
            print(f"     H={hold:2d}: all-announcer active median {np.median(na):5.1f} · "
                  f"LONG-LEG active median {np.median(nl):4.1f} p10 {np.percentile(nl,10):.0f} "
                  f"p90 {np.percentile(nl,90):.0f} · sessions with 0 long names "
                  f"{float((nl==0).mean()):.0%}")
            print(f"            weekly rebalances {len(nlr)} · with a target "
                  f"{float((nlr>0).mean()):.0%} · with >=5 names {float((nlr>=5).mean()):.0%} · "
                  f"with >=3 names {float((nlr>=3).mean()):.0%}")

    # ---- N1 power: how many candidates share an entry DAY? ----------------
    print("\n" + "=" * 96)
    print("SAME-DAY NULL (N1) POWER — how many candidates does the calendar null choose from?")
    print("=" * 96)
    col = "T1"
    w0 = p1.loc[np.isfinite(p1[col]), "t"].min()
    sub = p1[np.isfinite(p1[col]) & (p1["t"] >= w0)].sort_values(["t", "symbol"]).reset_index(drop=True)
    rk = pl.rank_in_cohort(sub, col)
    sub = sub.assign(rk=rk)
    ranked = sub[rk.notna()]
    per_day = ranked.groupby("t").size()
    longs = sub[(sub["rk"] >= 0.80)]
    cand = per_day.reindex(longs["t"]).to_numpy()
    print(f"  ranked events per signal session: median {per_day.median():.0f} "
          f"p10 {per_day.quantile(.1):.0f} p90 {per_day.quantile(.9):.0f} (n sessions {len(per_day)})")
    print(f"  candidates available on the days the LONG leg enters: median {np.median(cand):.0f} "
          f"· share of entries with >=2 candidates {float((cand>=2).mean()):.0%} "
          f"· >=3 {float((cand>=3).mean()):.0%} · >=5 {float((cand>=5).mean()):.0%}")
    ratio = longs.groupby("t").size() / per_day.reindex(longs.groupby("t").size().index)
    print(f"  long-leg share of the same-day candidate set: median {ratio.median():.0%} "
          f"(1.00 = the null has no choice)")
    # +-2 session widening
    tt = np.sort(ranked["t"].unique())
    pos = {d: i for i, d in enumerate(cal)}
    ip = ranked["i_t"].to_numpy()
    cnt2 = []
    for i in longs["i_t"].to_numpy():
        cnt2.append(int(((ip >= i - 2) & (ip <= i + 2)).sum()))
    print(f"  widened to +-2 sessions: median candidates {np.median(cnt2):.0f} · "
          f">=3 {float((np.array(cnt2)>=3).mean()):.0%} · >=5 {float((np.array(cnt2)>=5).mean()):.0%}")

    print("\n  calendar-month distribution of LONG-leg entries (the confound picture):")
    mm = longs["t"].dt.month.value_counts().sort_index()
    allm = ranked["t"].dt.month.value_counts().sort_index()
    print("    month  " + " ".join(f"{m:>5d}" for m in range(1, 13)))
    print("    long   " + " ".join(f"{int(mm.get(m,0)):5d}" for m in range(1, 13)))
    print("    pool   " + " ".join(f"{int(allm.get(m,0)):5d}" for m in range(1, 13)))
    print("\nDONE — no return, no rank-against-return, no portfolio was computed.")


if __name__ == "__main__":
    main()
