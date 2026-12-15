"""POST-TEST diagnostics — DOWNGRADE-ONLY. Run after harness.py, never before.

Nothing here can promote a verdict. It exists to finish adjudicating the frozen bar and to
run the declared diagnostics D1-D4 (PREREG §10) that the main harness does not carry:

  A4-null   the frozen A4 ("crash-strip still > mu_null") compares a stripped statistic to
            a NULL whose stripped statistic was never computed. Fixed here by measuring the
            same stripped statistic across the 50 null seeds, so A4 has a matched zero line.
  L8-cond   both legs of L8 cleared A1/A2, which points at the CONDITIONER, not the ranked
            signal. Measured directly: the low-vol126 half held EW, and the high-vol half.
  DSR       on the daily EXCESS series (the actual claim) with trial Sharpes measured the
            same way, at n_trials = 20 (PREREG §9) and 152 (inherited multiplicity).
  D2        limit-down event study with base rate + LIFT + min_obs (CHECKLIST §6, §7b).
  D3        Tet flow, power-capped (PREREG §10-D3): may only return INCONCLUSIVE-POWER.
  D4        survivorship reference.
  per-year  excess by calendar year for the two looks that cleared A1/A2.
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "opus5-sweep-2026-08",
                                                "vn-factors")))

import gy_factors as gy                                              # noqa: E402
import harness as H                                                  # noqa: E402
import vn_factors as vf                                              # noqa: E402
from run_factors import Study                                        # noqa: E402
from vn_sim import ANN, metrics                                      # noqa: E402

STRIP_K = 20

# Gregorian date of Lunar New Year (mung 1 Tet). Hardcoded; a +/-1 day error is immaterial
# to a [-10, +5] session window.
TET = ["2009-01-26", "2010-02-14", "2011-02-03", "2012-01-23", "2013-02-10", "2014-01-31",
       "2015-02-19", "2016-02-08", "2017-01-28", "2018-02-16", "2019-02-05", "2020-01-25",
       "2021-02-12", "2022-02-01", "2023-01-22", "2024-02-10", "2025-01-29", "2026-02-17"]


def strip_ann(ex: pd.Series, k: int = STRIP_K, worst: bool = False) -> float:
    if len(ex) <= k:
        return float("nan")
    drop = ex.nsmallest(k).index if worst else ex.nlargest(k).index
    return float(ex.drop(drop).mean() * ANN)


def main() -> None:
    scratch = sys.argv[1]
    st = Study(scratch)
    uni = st.universe("M", vf.HIST_MOM)
    start = sorted(uni)[0]
    s0, cut, end = vf.split_dates(st.cal, start)
    fr = H.FR[H.PRIMARY]
    ew = st.run(vf.ew_universe_targets(uni), fr)["equity"]
    ix = vf.index_equity(st.p, max(ew.index[0], s0), end)
    print(f"TRAIN {s0.date()}..{cut.date()}  TEST {cut.date()}..{end.date()}\n")

    # ---- every scored series' TEST excess series (needed by A4-null and DSR) ----
    print("=" * 100)
    print("E0 — TEST daily-excess statistics for all 20 scored series (vs EW-UNIV)")
    print("=" * 100)
    exs, rows = {}, []
    for look_id, spec in gy.LOOKS.items():
        _, _, longs, shorts = H.build_legs(st, look_id, spec)
        for d, legs in (("declared", longs), ("mirror", shorts)):
            eq = st.run(legs, fr)["equity"]
            ex = H._excess_series(eq, ew, cut, end)
            exs[f"{look_id}|{d}"] = ex
            rows.append(dict(look=f"{look_id}|{d}",
                             ann=ex.mean() * ANN, sharpe=ex.mean() / ex.std() * np.sqrt(ANN),
                             strip20=strip_ann(ex), worst20=strip_ann(ex, worst=True),
                             top20_share=ex.nlargest(STRIP_K).sum() / ex.sum()
                             if ex.sum() != 0 else np.nan))
    for look_id in ("L6_CLV10", "L9_LIMITDOWN_BOUNCE"):
        spec = gy.LOOKS[look_id]
        uw = st.universe("W", spec.get("hist", vf.HIST_MOM))
        lg, _ = vf.quantile_legs(spec["fn"](st.p), uw, q=vf.QUINTILE,
                                 long_high=spec["long_high"])
        eww = st.run(vf.ew_universe_targets(uw), fr)["equity"]
        ex = H._excess_series(st.run(lg, fr)["equity"], eww, cut, end)
        exs[f"{look_id}|weekly"] = ex
        rows.append(dict(look=f"{look_id}|weekly", ann=ex.mean() * ANN,
                         sharpe=ex.mean() / ex.std() * np.sqrt(ANN), strip20=strip_ann(ex),
                         worst20=strip_ann(ex, worst=True),
                         top20_share=ex.nlargest(STRIP_K).sum() / ex.sum()
                         if ex.sum() != 0 else np.nan))
    tab = pd.DataFrame(rows)
    print(tab.to_string(index=False, float_format=lambda x: f"{x:+.4f}"))

    # ---- A4 with a matched null ------------------------------------------
    print()
    print("=" * 100)
    print("E1 — A4 CRASH-STRIP against a MATCHED NULL (the fix to the frozen bar's scale)")
    print("=" * 100)
    nul_raw, nul_strip = [], []
    for seed in range(H.N_NULL_SEEDS):
        rng = np.random.default_rng(seed)
        tgt = {d: list(rng.choice(n, size=max(len(n) // vf.QUINTILE, 1), replace=False))
               for d, n in uni.items()}
        ex = H._excess_series(st.run(tgt, fr)["equity"], ew, cut, end)
        nul_raw.append(ex.mean() * ANN)
        nul_strip.append(strip_ann(ex))
    nr, ns = np.array(nul_raw), np.array(nul_strip)
    print(f"  NULL ({H.N_NULL_SEEDS} seeds), TEST daily-excess ANNUALISED (same scale as E0):")
    print(f"    raw       mu {nr.mean():+.2%}  sd {nr.std(ddof=1):.2%}")
    print(f"    strip-20  mu {ns.mean():+.2%}  sd {ns.std(ddof=1):.2%}   <- the A4 zero line")
    print(f"    the strip costs the average RANDOM book {nr.mean() - ns.mean():+.2%}/yr "
          f"-> a negative strip is NORMAL, so A4 must be read against this, not against 0")
    for lk in ("L5_NEARHIGH_52w|declared", "L8_MOM_IN_LOWVOL|declared",
               "L8_MOM_IN_LOWVOL|mirror"):
        s = strip_ann(exs[lk])
        z = (s - ns.mean()) / ns.std(ddof=1)
        print(f"    {lk:32s} strip {s:+.2%}  z_vs_null {z:+.2f}  "
              f"-> A4 {'PASS' if s > ns.mean() else 'FAIL'}")

    # ---- L8: is it momentum, or is it the conditioner? -------------------
    print()
    print("=" * 100)
    print("E2 — L8: the ranked signal, or the low-vol CONDITIONER? (both legs cleared A1/A2)")
    print("=" * 100)
    vol = gy.sig_vol(st.p)
    half_lo, half_hi = {}, {}
    for d, names in uni.items():
        cv = vol.loc[d, names].dropna()
        if len(cv) < 20:
            continue
        med = cv.median()
        half_lo[d] = list(cv[cv <= med].index)
        half_hi[d] = list(cv[cv > med].index)
    for tag, tgt in (("low-vol HALF (~50 names, EW, no momentum rank)", half_lo),
                     ("high-vol HALF (~50 names, EW)", half_hi)):
        eq = st.run(tgt, fr)["equity"]
        print(f"  {tag:52s} TRAIN ex {H.cagr_ex(eq, ew, s0, cut):+7.2%}  "
              f"TEST ex {H.cagr_ex(eq, ew, cut, end):+7.2%}")
    lv, _ = vf.quantile_legs(vol, uni, q=vf.QUINTILE, long_high=False)
    eqlv = st.run(lv, fr)["equity"]
    print(f"  {'low-vol QUINTILE (the factor vn-factors killed)':52s} "
          f"TRAIN ex {H.cagr_ex(eqlv, ew, s0, cut):+7.2%}  "
          f"TEST ex {H.cagr_ex(eqlv, ew, cut, end):+7.2%}")
    print(f"  overlap(L8 long, low-vol quintile) = "
          f"{gy.membership_overlap(H.build_legs(st, 'L8_MOM_IN_LOWVOL', gy.LOOKS['L8_MOM_IN_LOWVOL'])[2], lv):.1%}")
    print("  NOTE R2 on L8 is DEGENERATE BY CONSTRUCTION: L8's signal IS mom(252,21), so a")
    print("  rank-corr of +1.000 measures nothing. The interaction bar and this table are the")
    print("  meaningful tests.")

    # ---- DSR ------------------------------------------------------------
    print()
    print("=" * 100)
    print("E3 — DSR on the daily EXCESS series (PREREG §7-B4, §9)")
    print("=" * 100)
    from hlbot.backtest.deflated_sharpe import deflated_sharpe_ratio
    trials = [float(r) for r in tab["sharpe"] / np.sqrt(ANN)]
    for lk in ("L5_NEARHIGH_52w|declared", "L8_MOM_IN_LOWVOL|declared"):
        for n in (20, 152):
            d = deflated_sharpe_ratio(list(exs[lk].dropna()), trials, n_trials=n)
            print(f"  {lk:32s} n_trials {n:4d}: SR_hat {d.sr_hat:+.4f} "
                  f"sr0 {d.sr0:+.4f}  PSR {d.psr_vs_zero:.3f}  DSR {d.dsr:.3f}  "
                  f"-> {'PASS' if d.dsr > 0.95 else 'FAIL'}")

    # ---- per-year --------------------------------------------------------
    print()
    print("=" * 100)
    print("E4 — per-calendar-year excess vs EW-UNIV, for the two looks that cleared A1/A2")
    print("=" * 100)
    for lk, spec_id in (("L5_NEARHIGH_52w", "L5_NEARHIGH_52w"),
                        ("L8_MOM_IN_LOWVOL", "L8_MOM_IN_LOWVOL")):
        _, _, longs, _ = H.build_legs(st, spec_id, gy.LOOKS[spec_id])
        eq = st.run(longs, fr)["equity"]
        from vn_sim import yearly_full
        py, by = yearly_full(eq), yearly_full(ew)
        t = pd.DataFrame({"book": py, "ewuniv": by}).dropna()
        t["ex"] = t["book"] - t["ewuniv"]
        tr = t[t.index < cut.year]["ex"]; te = t[t.index > cut.year]["ex"]
        print(f"  {lk}: " + " ".join(f"{y}:{v:+.0%}" for y, v in t['ex'].items()))
        print(f"    years beating EW-UNIV  TRAIN {(tr > 0).sum()}/{len(tr)}   "
              f"TEST {(te > 0).sum()}/{len(te)}")

    # ---- D2 limit-down event study --------------------------------------
    print()
    print("=" * 100)
    print("D2 — limit-down event study (PREREG §10-D2): base rate + LIFT + min_obs")
    print("=" * 100)
    close, ld, ret = st.p["close"], st.p["lim_dn"], st.p["ret"]
    elig = st.elig(vf.HIST_REV)
    n5 = gy.sig_nlimdn(st.p)
    first = ld & ~ld.shift(1).fillna(False) & elig
    for hz in (5, 10, 21):
        fwd = close.shift(-hz - 1) / close.shift(-1) - 1.0        # trade at close t+1
        ok = fwd.notna() & close.shift(-1).notna()
        base_by_date = fwd.where(elig & ok).mean(axis=1)
        out = []
        for lo, hi, lab in ((1, 1, "1 lock"), (2, 2, "2 locks"), (3, 99, "3+ locks")):
            m = first & (n5 >= lo) & (n5 <= hi)
            n_all = int(m.sum().sum())
            m2 = m & ok
            n_use = int(m2.sum().sum())
            v = fwd.where(m2).stack()
            if not len(v):
                continue
            b = pd.DataFrame(np.where(m2, 1.0, np.nan), index=m2.index,
                             columns=m2.columns).mul(base_by_date, axis=0).stack()
            out.append((lab, n_all, n_all - n_use, v.mean(), b.mean(),
                        (v > 0).mean(), (b > 0).mean()))
        print(f"  horizon +{hz}d (entry at close t+1):")
        for lab, n_all, trunc, mv, mb, hv, hb in out:
            print(f"    {lab:9s} n={n_all:6d} (truncated by min_obs: {trunc:4d})  "
                  f"mean {mv:+7.2%}  base {mb:+7.2%}  EXCESS {mv - mb:+7.2%}  |  "
                  f"hit {hv:5.1%} vs base-rate {hb:5.1%}  LIFT {hv / hb:.3f}x")

    # ---- D3 Tet (power-capped) -------------------------------------------
    print()
    print("=" * 100)
    print("D3 — Tet flow on VNINDEX, sessions -10..+5 (PREREG §10-D3: POWER-CAPPED)")
    print("=" * 100)
    idx = st.p["index"]
    ir = idx.pct_change()
    evs = []
    for t in TET:
        ts = pd.Timestamp(t)
        pos = idx.index.searchsorted(ts)
        if pos - 10 < 0 or pos + 5 >= len(idx):
            continue
        evs.append(float((1 + ir.iloc[pos - 10:pos + 6]).prod() - 1))
    evs = np.array(evs)
    allw = pd.Series([float((1 + ir.iloc[i:i + 16]).prod() - 1)
                      for i in range(0, len(ir) - 16, 16)]).dropna()
    t_stat = evs.mean() / (evs.std(ddof=1) / np.sqrt(len(evs)))
    print(f"  n={len(evs)} Tet windows · mean {evs.mean():+.2%} · sd {evs.std(ddof=1):.2%} "
          f"· t={t_stat:+.2f} · positive {int((evs > 0).sum())}/{len(evs)}")
    print(f"  matched control: all non-overlapping 16-session windows n={len(allw)} "
          f"mean {allw.mean():+.2%} -> EXCESS {evs.mean() - allw.mean():+.2%}")
    print(f"  VERDICT: INCONCLUSIVE-POWER (capped in PREREG §10-D3; "
          f"n={len(evs)} cannot reach the bar whatever the sign)")

    # ---- D4 survivorship reference ---------------------------------------
    print()
    print("=" * 100)
    print("D4 — survivorship reference: buy TODAY's liquid names, hold from the start")
    print("=" * 100)
    last = sorted(uni)[-1]
    today = uni[last][:30]
    hold = {sorted(uni)[0]: [s for s in today if pd.notna(close[s].iloc[
        close.index.get_loc(sorted(uni)[0])])]}
    eqh = st.run(hold, fr)["equity"]
    mh, mi = metrics(H._slice(eqh, s0, end)), metrics(H._slice(ix, s0, end))
    print(f"  EW buy-and-hold of today's top-30 liquid names ({len(hold[sorted(uni)[0]])} "
          f"had a price at the start): CAGR {mh['cagr']:+.2%}")
    print(f"  VN-Index over the same window:                       CAGR {mi['cagr']:+.2%}")
    print(f"  HINDSIGHT GIFT = {mh['cagr'] - mi['cagr']:+.2%}/yr — larger than every effect "
          f"measured in this campaign")


if __name__ == "__main__":
    main()
