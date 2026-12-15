"""delisting-anatomy-2026-08 — event study of pre-delisting decay + AVOID-FILTER spec.

Runs exactly what PREREG.txt froze (2026-08-30). No parameter is tuned here; the only
two free values are X in {10, 20} for the distress threshold, declared a-priori.

Run: PYTHONPATH=. .venv/bin/python research/delisting-anatomy-2026-08/anatomy.py
"""
from __future__ import annotations

import json
import os
import sys
from glob import glob

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "alpha-lab"))
import alpha_lib as AL  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
HL_KLINES = os.path.join(HERE, "..", "hl-native-panel-2026-08", "scratch", "hl_klines_1d")

BUFFER_PRIMARY = 30          # calendar days: delisted iff last real bar <= end - 30d
WINDOWS = [120, 60, 30, 10]  # nested CAR / vdecay evaluation offsets
X_VARIANTS = [10, 20]        # ONLY two, frozen
HALF1 = ("2020-01-01", "2023-12-31")
HALF2 = ("2024-01-01", "2099-01-01")

ROWS: list[dict] = []


def rec(section, cell, variant, pool, metric, value, n=np.nan, note=""):
    ROWS.append(dict(section=section, cell=cell, variant=variant, pool=pool,
                     metric=metric, value=value, n=n, note=note))


def p(*a):
    print(*a, flush=True)


# ------------------------------------------------------------------ panel prep
def med(s):
    s = pd.Series(s).dropna()
    return float(s.median()) if len(s) else np.nan


def main() -> None:
    p("=" * 78)
    p("DELISTING-ANATOMY-2026-08 — run", pd.Timestamp.utcnow().strftime("%Y-%m-%d %H:%M UTC"))
    p("=" * 78)

    panel = AL.load_panel(fields=("close", "qvol"))
    base = AL.build_base(panel)
    close, qvol = panel["close"], panel["qvol"]
    real = close.notna()                       # a real trading bar (load_panel filtered)
    idx = close.index
    panel_end = idx[real.any(axis=1)][-1]
    p(f"\n[panel] {close.shape[1]} symbols, {close.shape[0]} calendar days, "
      f"{idx[0].date()} -> {idx[-1].date()}; last real bar {panel_end.date()}")
    p(f"[panel] PIT top-50 members/day 2024+: {base.member.sum(axis=1).loc['2024':].mean():.1f}")

    # ---------------------------------------------------------------- §5 events
    last_bar = pd.Series({c: close[c].last_valid_index() for c in close.columns}).dropna()
    first_bar = pd.Series({c: close[c].first_valid_index() for c in close.columns}).dropna()
    counts = {}
    for buf in (7, 30, 60):
        counts[buf] = int((last_bar <= panel_end - pd.Timedelta(days=buf)).sum())
    p(f"\n[§5 events] delisted-in-sample counts by buffer: "
      f"7d={counts[7]}  30d={counts[30]} (PRIMARY)  60d={counts[60]}")
    p(f"[§5 events] listing-drift reported 146 on this panel -> discrepancy vs 30d: "
      f"{counts[30] - 146:+d}")
    for buf, v in counts.items():
        rec("§5", "n_delisted", f"buffer{buf}d", "binance684", "count", v,
            n=len(last_bar), note="PRIMARY" if buf == 30 else "sensitivity")

    delisted = last_bar[last_bar <= panel_end - pd.Timedelta(days=BUFFER_PRIMARY)]
    survivors = last_bar[last_bar > panel_end - pd.Timedelta(days=BUFFER_PRIMARY)]
    p(f"[§5 events] PRIMARY: {len(delisted)} delisted / {len(survivors)} survivors "
      f"/ {len(last_bar)} total")
    p(f"[§5 events] delist-date range {delisted.min().date()} -> {delisted.max().date()}; "
      f"by year: {delisted.dt.year.value_counts().sort_index().to_dict()}")

    # ------------------------------------------------------ returns / benchmark
    ret = base.ret
    mkt = base.mkt
    ok_day = ret.notna().mul(mkt.notna().astype(int), axis=0).astype(bool)
    excess = ret.sub(mkt, axis=0).where(ok_day)          # gap days excluded (§11.4)
    p(f"[bench] EW top-50 market return defined {mkt.first_valid_index().date()} -> "
      f"{mkt.last_valid_index().date()}")

    adv20 = qvol.rolling(20, min_periods=15).mean()
    peak180 = adv20.rolling(180, min_periods=90).max()
    adv20 = adv20.where(real)                            # only days the coin really traded
    peak180 = peak180.where(real)

    # ================================================== PART A — DECAY ANATOMY
    p("\n" + "=" * 78)
    p("PART A — DECAY ANATOMY (descriptive, 12 cells)")
    p("=" * 78)

    ex_cum = excess.fillna(0.0).cumsum()

    a1, a2, a3, a4 = {}, {}, {}, {}
    for sym, D in delisted.items():
        s_ex = excess[sym]
        cov = s_ex.loc[:D].notna()
        if cov.sum() < 10:
            continue
        for k in WINDOWS:
            lo = D - pd.Timedelta(days=k)
            w = s_ex.loc[lo + pd.Timedelta(days=1):D]
            if w.notna().sum() < max(3, k // 8):          # need real coverage in window
                continue
            a1.setdefault(k, {})[sym] = float(w.sum())
            rr = ret[sym].loc[lo + pd.Timedelta(days=1):D]
            mm = mkt.loc[lo + pd.Timedelta(days=1):D]
            ok = rr.notna() & mm.notna()
            if ok.sum() >= 3:
                a3.setdefault(k, {})[sym] = float((1 + rr[ok]).prod() / (1 + mm[ok]).prod() - 1)
        segs = [(120, 60), (60, 30), (30, 10), (10, 0)]
        for hi, lo in segs:
            w = s_ex.loc[D - pd.Timedelta(days=hi) + pd.Timedelta(days=1):
                         D - pd.Timedelta(days=lo)]
            if w.notna().sum() >= max(2, (hi - lo) // 8):
                a2.setdefault((hi, lo), {})[sym] = float(w.sum())
        for k in WINDOWS:
            t = D - pd.Timedelta(days=k)
            if t not in adv20.index:
                continue
            now = adv20[sym].get(t, np.nan)
            then = adv20[sym].get(t - pd.Timedelta(days=120), np.nan)
            if pd.notna(now) and pd.notna(then) and then > 0:
                a4.setdefault(k, {})[sym] = float(now / then)

    p("\nA1 NESTED CAR — cumulative market-adjusted excess over trailing window (D-k, D]")
    p(f"{'window':>12} | {'n':>4} | {'median':>8} | {'mean':>8} | {'p25':>8} | {'p75':>8} | %neg")
    for k in WINDOWS:
        v = pd.Series(a1.get(k, {}))
        p(f"  CAR(D-{k:>3}) | {len(v):>4} | {v.median():>7.1%} | {v.mean():>7.1%} | "
          f"{v.quantile(.25):>7.1%} | {v.quantile(.75):>7.1%} | {(v < 0).mean():.0%}")
        rec("A1", f"CAR_trailing_{k}d", "-", "delisted", "median", round(float(v.median()), 4),
            n=len(v), note=f"mean={v.mean():.4f} pctneg={(v < 0).mean():.3f}")

    p("\nA2 SEGMENT CAR — non-overlapping (early window uncontaminated by death spiral)")
    for hi, lo in [(120, 60), (60, 30), (30, 10), (10, 0)]:
        v = pd.Series(a2.get((hi, lo), {}))
        lbl = f"(D-{hi}, D-{lo}]" if lo else f"(D-{hi}, D]"
        p(f"  {lbl:>14} | n={len(v):>4} | median {v.median():>7.1%} | "
          f"mean {v.mean():>7.1%} | %neg {(v < 0).mean():.0%} | "
          f"per-day {v.median() / (hi - lo) * 1e4:>6.0f} bps")
        rec("A2", f"CARseg_{hi}_{lo}", "-", "delisted", "median", round(float(v.median()), 4),
            n=len(v), note=f"pctneg={(v < 0).mean():.3f} bps_per_day={v.median()/(hi-lo)*1e4:.0f}")

    p("\nA3 COMPOUNDED EXCESS (secondary, no verdict weight)")
    for k in WINDOWS:
        v = pd.Series(a3.get(k, {}))
        p(f"  comp(D-{k:>3}) | n={len(v):>4} | median {v.median():>8.1%} | "
          f"p25 {v.quantile(.25):>8.1%} | p75 {v.quantile(.75):>8.1%}")
        rec("A3", f"compound_excess_{k}d", "-", "delisted", "median",
            round(float(v.median()), 4), n=len(v))

    p("\nA4 VOLUME DECAY — ADV20(t) / ADV20(t-120d)")
    for k in WINDOWS:
        v = pd.Series(a4.get(k, {}))
        p(f"  at D-{k:>3} | n={len(v):>4} | median {v.median():>6.2f}x | "
          f"p25 {v.quantile(.25):>6.2f}x | p75 {v.quantile(.75):>6.2f}x | "
          f"%below 0.5x {(v < 0.5).mean():.0%}")
        rec("A4", f"vdecay_at_D-{k}", "-", "delisted", "median", round(float(v.median()), 3),
            n=len(v), note=f"pct_below_0.5x={(v < 0.5).mean():.3f}")

    # ==================================================== PART B — THE FILTER
    p("\n" + "=" * 78)
    p("PART B — THE FILTER  distress_X(t) = ADV20(t) < X% * PEAK180(t)")
    p("=" * 78)

    computable = adv20.notna() & peak180.notna() & real

    # forward 30d excess (outcome variable — the only forward-looking quantity)
    fwd30 = ex_cum.shift(-30) - ex_cum
    fwd30 = fwd30.where(computable)
    fwd30.loc[panel_end - pd.Timedelta(days=29):] = np.nan   # unobservable tail

    surv_cols = list(survivors.index)
    is_surv = pd.DataFrame(False, index=idx, columns=close.columns)
    is_surv[surv_cols] = True

    age = real.cumsum()
    r60 = close.pct_change(60, fill_method=None)
    band = AL.halving_band(idx)

    ever_member = base.member.any(axis=0)
    memb_near = {}
    for sym, D in delisted.items():
        w = base.member[sym].loc[D - pd.Timedelta(days=180):D]
        memb_near[sym] = bool(w.any())
    p(f"\nB7 UNIVERSE RELEVANCE: delisted coins EVER in PIT top-50: "
      f"{int(ever_member[delisted.index].sum())}/{len(delisted)} "
      f"({ever_member[delisted.index].mean():.0%}); member within 180d of D: "
      f"{sum(memb_near.values())}/{len(delisted)} ({np.mean(list(memb_near.values())):.0%})")
    rec("B7", "delisted_ever_top50", "-", "delisted", "fraction",
        round(float(ever_member[delisted.index].mean()), 3), n=len(delisted))
    rec("B7", "delisted_member_within_180d_of_D", "-", "delisted", "fraction",
        round(float(np.mean(list(memb_near.values()))), 3), n=len(delisted))

    summary = {}
    for X in X_VARIANTS:
        p("\n" + "-" * 78)
        p(f"X = {X}%")
        p("-" * 78)
        flag = (adv20 < (X / 100.0) * peak180) & computable

        # ---- B1 hit rate + coverage
        hits, leads, ncomp, nnotcomp = 0, [], 0, 0
        for sym, D in delisted.items():
            cutoff = D - pd.Timedelta(days=30)
            bars_before = int(real[sym].loc[:cutoff].sum())
            if bars_before < 200:
                nnotcomp += 1
                continue
            ncomp += 1
            f = flag[sym].loc[:cutoff]
            if bool(f.any()):
                hits += 1
                leads.append((D - f[f].index[0]).days)
        hr = hits / ncomp if ncomp else np.nan
        p(f"B1 HIT-RATE (>=30d lead): {hits}/{ncomp} = {hr:.1%}   "
          f"[coverage: {nnotcomp}/{len(delisted)} delisted coins not computable "
          f"(<200 real bars before D-30)]")
        p(f"B2 LEAD TIME: median {np.median(leads):.0f}d, p25 {np.percentile(leads, 25):.0f}d, "
          f"p75 {np.percentile(leads, 75):.0f}d (first flag day -> D)" if leads else "B2 n/a")
        rec("B1", "hit_rate_30d_lead", f"X{X}", "delisted", "fraction", round(float(hr), 3),
            n=ncomp, note=f"hits={hits} not_computable={nnotcomp}")
        rec("B2", "lead_days_median", f"X{X}", "delisted", "days",
            round(float(np.median(leads)), 1) if leads else np.nan, n=len(leads))

        # ---- B3/B4 false positive
        surv_comp = computable & is_surv
        fp_all = float((flag & surv_comp).values.sum()) / float(surv_comp.values.sum())
        memb_comp = computable & base.member.fillna(False) & is_surv
        fp_mem = (float((flag & memb_comp).values.sum()) / float(memb_comp.values.sum())
                  if memb_comp.values.sum() else np.nan)
        p(f"B3 FALSE-POSITIVE (ALL-PANEL survivors): {fp_all:.2%} of "
          f"{int(surv_comp.values.sum()):,} computable survivor coin-days")
        p(f"B4 FALSE-POSITIVE (PIT top-50 members): {fp_mem:.2%} of "
          f"{int(memb_comp.values.sum()):,} member coin-days")
        rec("B3", "false_positive", f"X{X}", "survivors_all", "fraction", round(fp_all, 4),
            n=int(surv_comp.values.sum()))
        rec("B4", "false_positive", f"X{X}", "survivors_members", "fraction",
            round(float(fp_mem), 4), n=int(memb_comp.values.sum()))

        # ---- B5/B6 forward economics (ALL coin-days incl. delisted = survivorship-free)
        def fwd_split(mask_pool, tag):
            out = {}
            for lbl, (lo, hi) in (("FULL", ("2019-01-01", "2099-01-01")),
                                  ("2020-2023", HALF1), ("2024+", HALF2)):
                sl = slice(lo, hi)
                f_ = flag.loc[sl] & mask_pool.loc[sl]
                u_ = (~flag.loc[sl]) & mask_pool.loc[sl]
                fw = fwd30.loc[sl]
                vf = fw.where(f_).stack().dropna()
                vu = fw.where(u_).stack().dropna()
                mf, mu = med(vf), med(vu)
                out[lbl] = dict(n_flag=len(vf), n_unflag=len(vu), med_flag=mf,
                                med_unflag=mu, diff=mu - mf,
                                mean_flag=float(vf.mean()) if len(vf) else np.nan,
                                mean_unflag=float(vu.mean()) if len(vu) else np.nan)
                p(f"{tag} {lbl:>10}: flagged median {mf:>8.2%} (n={len(vf):>8,}) | "
                  f"unflagged median {mu:>8.2%} (n={len(vu):>9,}) | "
                  f"UNDERPERF {mu - mf:>7.2%} | means {vf.mean():>7.2%} vs {vu.mean():>7.2%}")
                rec(tag.split()[0], "fwd30_underperf", f"X{X}", tag.split()[1] + "/" + lbl,
                    "pp_per_30d", round(float(mu - mf), 4), n=len(vf),
                    note=f"med_flag={mf:.4f} med_unflag={mu:.4f}")
            return out

        p("\nB5 FORWARD 30d EXCESS — ALL-PANEL (primary; delisted coins INCLUDED, "
          "truncated at D = force-close at last real price)")
        b5 = fwd_split(computable, "B5 all-panel")
        p("\nB6 FORWARD 30d EXCESS — PIT top-50 MEMBERS (secondary)")
        b6 = fwd_split(computable & base.member.fillna(False), "B6 members")

        # ---- C1 coin-age overlap
        young = age < 120
        fl = flag & computable
        ov = float((fl & young).values.sum()) / float(fl.values.sum()) if fl.values.sum() else np.nan
        old_pool = computable & (~young)
        f_ = flag & old_pool
        u_ = (~flag) & old_pool
        mf, mu = med(fwd30.where(f_).stack()), med(fwd30.where(u_).stack())
        p(f"\nC1 COIN-AGE OVERLAP: {ov:.1%} of flagged coin-days are also age<120d")
        p(f"C1 economics restricted to age>=120d: flagged {mf:.2%} vs unflagged {mu:.2%} "
          f"-> underperf {mu - mf:.2%}")
        rec("C1", "flag_age_overlap", f"X{X}", "flagged_days", "fraction", round(ov, 4),
            n=int(fl.values.sum()))
        rec("C1", "fwd30_underperf_age_ge120", f"X{X}", "all-panel", "pp_per_30d",
            round(float(mu - mf), 4), n=int(f_.values.sum()))

        # ---- C2 momentum-matched (trailing 60d return terciles)
        p("\nC2 MOMENTUM-MATCHED (within trailing-60d-return terciles, ALL-PANEL):")
        r60m = r60.where(computable)
        rk = r60m.rank(axis=1, pct=True)
        c2rows = []
        for tname, lo, hi in (("T1 worst", 0.0, 1 / 3), ("T2 mid", 1 / 3, 2 / 3),
                              ("T3 best", 2 / 3, 1.01)):
            tm = (rk > lo) & (rk <= hi) if lo > 0 else (rk >= 0) & (rk <= hi)
            f_ = flag & computable & tm
            u_ = (~flag) & computable & tm
            vf = fwd30.where(f_).stack().dropna()
            vu = fwd30.where(u_).stack().dropna()
            mf, mu = med(vf), med(vu)
            c2rows.append(mu - mf)
            p(f"   {tname:>9}: flagged {mf:>8.2%} (n={len(vf):>7,}) | "
              f"unflagged {mu:>8.2%} (n={len(vu):>8,}) | underperf {mu - mf:>7.2%}")
            rec("C2", f"fwd30_underperf_{tname.split()[0]}", f"X{X}", "all-panel",
                "pp_per_30d", round(float(mu - mf), 4), n=len(vf))
        p(f"   -> max |underperf| inside terciles = {max(abs(np.array(c2rows))):.2%}")

        # ---- C3 phase breakdown
        p("\nC3 PHASE BREAKDOWN (halving band, ALL-PANEL underperf):")
        for lab in sorted(set(band.dropna())):
            days = band[band == lab].index
            f_ = flag.loc[days] & computable.loc[days]
            u_ = (~flag.loc[days]) & computable.loc[days]
            vf = fwd30.loc[days].where(f_).stack().dropna()
            vu = fwd30.loc[days].where(u_).stack().dropna()
            if len(vf) < 200:
                continue
            mf, mu = med(vf), med(vu)
            p(f"   {lab:>12}: flagged {mf:>8.2%} (n={len(vf):>7,}) | unflagged {mu:>8.2%} "
              f"| underperf {mu - mf:>7.2%}")
            rec("C3", f"fwd30_underperf_{lab}", f"X{X}", "all-panel", "pp_per_30d",
                round(float(mu - mf), 4), n=len(vf))

        # ---- verdict arithmetic
        v1 = hr >= 0.60
        v2 = (b5["2020-2023"]["diff"] >= 0.02) and (b5["2024+"]["diff"] >= 0.02)
        summary[X] = dict(hit=hr, fp_all=fp_all, fp_mem=fp_mem, b5=b5, b6=b6,
                          v1=v1, v2=v2, overlap=ov, c2max=max(abs(np.array(c2rows))))
        p(f"\nVERDICT ARITHMETIC X={X}: V1 hit>=60% -> {v1} ({hr:.1%}); "
          f"V2 both halves >=2pp -> {v2} "
          f"(2020-23 {b5['2020-2023']['diff']:+.2%}, 2024+ {b5['2024+']['diff']:+.2%})")

    # =============================================== C4 — HL-native transfer
    p("\n" + "=" * 78)
    p("C4 — HL-NATIVE PANEL DELISTINGS (transfer-check)")
    p("=" * 78)
    hl_close, hl_qvol = {}, {}
    for path in sorted(glob(os.path.join(HL_KLINES, "*.json"))):
        coin = os.path.basename(path)[:-5]
        try:
            rows = json.load(open(path))
        except Exception:
            continue
        if not rows or len(rows) < 30:
            continue
        a = np.array(rows, dtype=float)
        m = a[:, 5] > 0                                     # HL has no trades column
        if m.sum() < 30:
            continue
        ix = pd.to_datetime(a[m, 0], unit="ms")
        hl_close[coin] = pd.Series(a[m, 4], index=ix)
        hl_qvol[coin] = pd.Series(a[m, 6], index=ix)
    hlc = pd.DataFrame(hl_close).sort_index().asfreq("D")
    hlq = pd.DataFrame(hl_qvol).sort_index().asfreq("D")
    hl_last = pd.Series({c: hlc[c].last_valid_index() for c in hlc.columns}).dropna()
    hl_end = hl_last.max()
    p(f"HL panel: {hlc.shape[1]} coins, {hlc.index[0].date()} -> {hlc.index[-1].date()}, "
      f"last real bar {hl_end.date()}")
    for buf in (7, 30):
        d = hl_last[hl_last <= hl_end - pd.Timedelta(days=buf)]
        p(f"  buffer {buf:>2}d: {len(d)} delisted-from-HL coins"
          + (f" -> {sorted(d.index.tolist())}" if len(d) <= 40 else ""))
        rec("C4", "n_delisted_hl", f"buffer{buf}d", "hl_native", "count", len(d), n=len(hl_last))
    hl_del = hl_last[hl_last <= hl_end - pd.Timedelta(days=7)]
    if len(hl_del) >= 20:
        hret = hlc.pct_change(fill_method=None)
        hadv = hlq.rolling(30, min_periods=30).mean().shift(1)
        hhist = hret.notna().rolling(60).sum() >= 60
        hmemb = (hadv.where(hhist).rank(axis=1, ascending=False) <= 50) & hret.notna()
        hmkt = hret.where(hmemb).mean(axis=1)
        hex_ = hret.sub(hmkt, axis=0).where(hret.notna() & hmkt.notna())
        p("\nHL nested CAR (same definition as A1):")
        for k in WINDOWS:
            vals = []
            for sym, D in hl_del.items():
                w = hex_[sym].loc[D - pd.Timedelta(days=k) + pd.Timedelta(days=1):D]
                if w.notna().sum() >= max(3, k // 8):
                    vals.append(float(w.sum()))
            v = pd.Series(vals)
            p(f"  CAR(D-{k:>3}) | n={len(v):>3} | median {v.median():>7.1%} | "
              f"%neg {(v < 0).mean():.0%}")
            rec("C4", f"hl_CAR_trailing_{k}d", "-", "hl_delisted", "median",
                round(float(v.median()), 4), n=len(v))
    else:
        p(f"\nHL delistings n={len(hl_del)} < 20 -> CAR table NOT computed (PREREG C4).")

    # ---------------------------------------------------------------- verdict
    p("\n" + "=" * 78)
    p("FROZEN VERDICT RULE (§9)")
    p("=" * 78)
    for X, s in summary.items():
        cand = s["v1"] and s["v2"]
        p(f"X={X}%: V1={s['v1']} V2={s['v2']} -> "
          f"{'FILTER-CANDIDATE (pending C1/C2 downgrade)' if cand else 'NULL'}")
    pd.DataFrame(ROWS).to_csv(os.path.join(HERE, "results.csv"), index=False)
    p(f"\nresults.csv written: {len(ROWS)} rows")


if __name__ == "__main__":
    main()
