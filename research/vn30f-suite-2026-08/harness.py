"""vn30f-suite-2026-08 — harness. Implements PREREG.txt EXACTLY. Runs ONCE.

PREREG sha256 3f1b04d7af2202bf26604289051f5b843b03643e014ae3ae12e23e58c7739116

V1 overnight-after-up-day (replication of parked idea 11b, peeked -> capped verdict)
V2 SMA200 long/flat trend overlay on VN30F1M (franchise transfer test)
V3 overnight vs intraday decomposition (descriptive)
V4 day-of-week (descriptive + net-of-cost tradeability)

Conventions frozen in PREREG §4-§7:
  cost in INDEX POINTS (0.50 RT primary, 1.00 RT x2 sensitivity); one-way = RT/2
  Sharpe = per-TRADING-DAY series (flat=0) x sqrt(252)
  up-day = close_t > close_{t-1} STRICTLY (ties are not up, not traded)
  roll switch = open of first trading day AFTER the monthly expiry day;
  expiry day = last trading day <= 3rd Thursday of the month.
  PRIMARY roll treatment for V1 = drop r_on(expiry_day).

Usage: PYTHONPATH=. .venv/bin/python research/vn30f-suite-2026-08/harness.py
"""
from __future__ import annotations

import glob
import os

import numpy as np
import pandas as pd

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 60)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
FUT = os.path.join(ROOT, "data_store/vn_futures/VN30F1M")
VNI = os.path.join(ROOT, "data_store/stock_vn/VNINDEX")

COST_RT_PTS = 0.50          # PRIMARY, PREREG §4
COST_RT_PTS_X2 = 1.00       # x2 sensitivity
ANN = 252.0
LEGACY_SPLIT = pd.Timestamp("2022-01-01")   # prior-art comparability only

ROWS: list[dict] = []


# ----------------------------------------------------------------- data layer
def load_daily(path: str) -> pd.DataFrame:
    fs = sorted(glob.glob(f"{path}/1d/*.parquet"))
    d = pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True)
    d = d.drop_duplicates("ts").sort_values("ts").reset_index(drop=True)
    # ts encodes VN LOCAL wall clock stored as if UTC -> naive parse IS local date
    d["dt"] = pd.to_datetime(d["ts"], unit="ms")
    return d.set_index("dt")


def expiry_days(index: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """Last trading day <= 3rd Thursday, per (year, month). Handles holidays."""
    out = []
    last = index.max()
    for (y, m), grp in pd.Series(index, index=index).groupby([index.year, index.month]):
        # calendar 3rd Thursday
        first = pd.Timestamp(year=y, month=m, day=1)
        first_thu = first + pd.Timedelta(days=(3 - first.weekday()) % 7)
        third_thu = first_thu + pd.Timedelta(days=14)
        if third_thu > last:          # partial trailing month -> no expiry observed
            continue
        cand = grp.index[grp.index <= third_thu]
        if len(cand):
            out.append(cand[-1])
    return pd.DatetimeIndex(out)


# ------------------------------------------------------------------ stat layer
def summarise(daily: pd.Series, traded: pd.Series | None = None) -> dict:
    """daily = per-TRADING-DAY strategy return (flat days already 0.0)."""
    p = daily.dropna()
    if len(p) < 30 or p.std() == 0:
        return dict(n=len(p), sharpe=np.nan, ann=np.nan, maxdd=np.nan,
                    calday_bps=np.nan)
    eq = (1.0 + p).cumprod()
    return dict(
        n=int(len(p)),
        sharpe=float(p.mean() / p.std() * np.sqrt(ANN)),
        ann=float(eq.iloc[-1] ** (ANN / len(p)) - 1.0),
        maxdd=float((eq / eq.cummax() - 1.0).min()),
        calday_bps=float(p.mean() * 1e4),
    )


def exposure_stats(daily: pd.Series, mask: pd.Series) -> dict:
    """mean/t computed only on days the book had exposure."""
    r = daily[mask.reindex(daily.index).fillna(False)].dropna()
    if len(r) < 5:
        return dict(n_exp=len(r), exp_bps=np.nan, t_exp=np.nan, win=np.nan)
    se = r.std(ddof=1) / np.sqrt(len(r))
    return dict(n_exp=int(len(r)), exp_bps=float(r.mean() * 1e4),
                t_exp=float(r.mean() / se) if se > 0 else np.nan,
                win=float((r > 0).mean()))


def halves(idx: pd.DatetimeIndex) -> tuple[pd.DatetimeIndex, pd.DatetimeIndex]:
    k = int(np.ceil(len(idx) / 2))
    return idx[:k], idx[k:]


def per_year(daily: pd.Series) -> pd.DataFrame:
    g = daily.groupby(daily.index.year)
    out = pd.DataFrame({
        "n": g.size(),
        "bps_calday": g.mean() * 1e4,
        "sharpe": g.apply(lambda s: s.mean() / s.std() * np.sqrt(ANN)
                          if s.std() > 0 else np.nan),
        "cum_pct": g.apply(lambda s: ((1 + s).prod() - 1) * 100),
    })
    return out.round(3)


def by_state(daily: pd.Series, state: pd.Series) -> pd.DataFrame:
    st = state.reindex(daily.index)
    rows = {}
    for lbl, m in (("VNI_UP(>SMA200)", st == 1), ("VNI_DOWN", st == 0)):
        s = daily[m.fillna(False)]
        if len(s) > 20:
            rows[lbl] = dict(n=len(s), bps_calday=s.mean() * 1e4,
                             sharpe=s.mean() / s.std() * np.sqrt(ANN) if s.std() > 0 else np.nan,
                             cum_pct=((1 + s).prod() - 1) * 100)
    return pd.DataFrame(rows).T.round(3)


def register(question: str, look: str, desc: str, kind: str, roll: str,
             daily_c1: pd.Series, daily_c2: pd.Series,
             mask: pd.Series | None = None, extra: dict | None = None) -> dict:
    """daily_c1 = net at PRIMARY cost, daily_c2 = net at x2 cost. Both per trading day."""
    s1 = summarise(daily_c1)
    h1, h2 = halves(daily_c1.dropna().index)
    s1a, s1b = summarise(daily_c1.loc[h1]), summarise(daily_c1.loc[h2])
    s2 = summarise(daily_c2)
    s2a, s2b = summarise(daily_c2.loc[h1]), summarise(daily_c2.loc[h2])
    exp = exposure_stats(daily_c1, mask) if mask is not None else dict(
        n_exp=s1["n"], exp_bps=s1["calday_bps"], t_exp=np.nan, win=np.nan)
    p1 = bool(s1["sharpe"] >= 1.00)
    p2 = bool(s1a["sharpe"] > 0 and s1b["sharpe"] > 0)
    p3 = bool(s2["sharpe"] >= 0.70 and s2a["sharpe"] > 0 and s2b["sharpe"] > 0)
    row = dict(question=question, look=look, description=desc, kind=kind,
               roll_treatment=roll, cost_pts_rt=COST_RT_PTS,
               n_days=s1["n"], n_exposure=exp["n_exp"],
               net_bps_exposure_day=round(exp["exp_bps"], 3) if exp["exp_bps"] == exp["exp_bps"] else np.nan,
               t_exposure=round(exp["t_exp"], 3) if exp["t_exp"] == exp["t_exp"] else np.nan,
               net_bps_calendar_day=round(s1["calday_bps"], 3),
               sharpe=round(s1["sharpe"], 3), ann_pct=round(s1["ann"] * 100, 2),
               maxdd_pct=round(s1["maxdd"] * 100, 2),
               sharpe_h1=round(s1a["sharpe"], 3), sharpe_h2=round(s1b["sharpe"], 3),
               sharpe_x2cost=round(s2["sharpe"], 3),
               sharpe_x2_h1=round(s2a["sharpe"], 3), sharpe_x2_h2=round(s2b["sharpe"], 3),
               P1_sharpe_ge_1=p1, P2_sign_consistent=p2, P3_x2cost_survives=p3)
    if extra:
        row.update(extra)
    ROWS.append(row)
    return row


def show(row: dict, daily: pd.Series, state: pd.Series | None = None) -> None:
    print(f"\n[{row['look']}] {row['description']}   (roll={row['roll_treatment']}, "
          f"{row['kind']})")
    print(f"    n_days={row['n_days']} n_exposure={row['n_exposure']}  "
          f"net/exposure-day={row['net_bps_exposure_day']}bps t={row['t_exposure']}  "
          f"net/calendar-day={row['net_bps_calendar_day']}bps")
    print(f"    SHARPE={row['sharpe']}  ann={row['ann_pct']}%  maxDD={row['maxdd_pct']}%  "
          f"| halves {row['sharpe_h1']} / {row['sharpe_h2']}")
    print(f"    x2 cost: SHARPE={row['sharpe_x2cost']} halves "
          f"{row['sharpe_x2_h1']} / {row['sharpe_x2_h2']}")
    print(f"    P1(Sh>=1.0)={row['P1_sharpe_ge_1']}  P2(sign-consistent)={row['P2_sign_consistent']}"
          f"  P3(x2 cost)={row['P3_x2cost_survives']}")
    if abs(row["sharpe"]) >= 0.7 or row["kind"] == "candidate":
        print("    -- per-year (MANDATORY for |Sharpe|>=0.7) --")
        print(per_year(daily).to_string().replace("\n", "\n       "))
        if state is not None:
            print("    -- VNINDEX trend-state breakdown --")
            print(by_state(daily, state).to_string().replace("\n", "\n       "))


# ===========================================================================
def main() -> None:
    print("=" * 78)
    print("CAMPAIGN vn30f-suite-2026-08 — TEST RUN (single execution)")
    print("PREREG sha256 3f1b04d7af2202bf26604289051f5b843b03643e014ae3ae12e23e58c7739116")
    print("=" * 78)

    f = load_daily(FUT)
    v = load_daily(VNI)

    # ------------------------------------------------ §A DATA COVERAGE REPORT
    print("\n### A. DATA COVERAGE ###")
    for tf in ("1d", "1h", "15m"):
        fs = sorted(glob.glob(f"{FUT}/{tf}/*.parquet"))
        if not fs:
            print(f"  VN30F1M {tf}: ABSENT")
            continue
        d = pd.concat([pd.read_parquet(x) for x in fs], ignore_index=True)
        dt = pd.to_datetime(d["ts"], unit="ms")
        print(f"  VN30F1M {tf:4s}: files={len(fs):3d} rows={len(d):6d} "
              f"{dt.min()} -> {dt.max()}  dup_ts={int(d.ts.duplicated().sum())} "
              f"nan={int(d.isna().sum().sum())}")
    for tf in ("1d", "1h", "15m", "5m"):
        fs = sorted(glob.glob(f"{VNI}/{tf}/*.parquet"))
        if not fs:
            continue
        d = pd.concat([pd.read_parquet(x) for x in fs], ignore_index=True)
        dt = pd.to_datetime(d["ts"], unit="ms")
        print(f"  VNINDEX {tf:4s}: files={len(fs):3d} rows={len(d):6d} "
              f"{dt.min()} -> {dt.max()}")
    print(f"  VN30 INDEX series: ABSENT in repo (only VNINDEX + 26 curated large caps).")
    print(f"  VN30F1M daily rows/yr: "
          f"{f.index.year.value_counts().sort_index().to_dict()}")
    ohlc_bad = int(((f.open > f.high) | (f.open < f.low) | (f.close > f.high)
                    | (f.close < f.low) | (f.high < f.low)).sum())
    print(f"  QC 1d: dup_ts=0 nan=0 ohlc_violations={ohlc_bad} "
          f"zero_vol_days={int((f.volume <= 0).sum())}")
    print(f"  STALENESS: futures + VNINDEX both end {f.index.max().date()} "
          f"(today 2026-08-30 -> ~2 months missing).")

    # --------------------------------------------------------- derived series
    f = f.copy()
    f["r_on"] = f["open"].shift(-1) / f["close"] - 1.0        # ATC t -> ATO t+1
    f["r_id"] = f["close"] / f["open"] - 1.0                  # ATO t -> ATC t
    f["r_cc"] = f["close"] / f["close"].shift(1) - 1.0        # ATC t-1 -> ATC t
    f["up"] = f["close"] > f["close"].shift(1)                # STRICT
    f["down"] = f["close"] < f["close"].shift(1)              # STRICT
    exp_days = expiry_days(f.index)
    f["is_expiry"] = f.index.isin(exp_days)
    print(f"\n  ROLL: {len(exp_days)} monthly expiry days detected "
          f"(last trading day <= 3rd Thursday). Contaminated overnight = "
          f"r_on(expiry_day); {int(f['is_expiry'].sum())} of {len(f)-1} obs "
          f"({100*f['is_expiry'].sum()/(len(f)-1):.1f}%).")

    # VNINDEX trend state, strictly pre-decision (uses t-1)
    v = v.copy()
    v["sma200"] = v["close"].rolling(200, min_periods=200).mean()
    state = ((v["close"] > v["sma200"]).astype(float).shift(1)).reindex(f.index)
    print(f"  VNINDEX trend-state available for {int(state.notna().sum())} of "
          f"{len(f)} futures days.")

    cost_on = COST_RT_PTS / f["close"]            # RT cost as a return, at entry px
    cost_on_x2 = COST_RT_PTS_X2 / f["close"]

    # ======================================================== V1 + V3 overnight
    for roll_tag, keep in (("EXCL-ROLL(primary)", ~f["is_expiry"]),
                           ("ALL-DAYS(sensitivity)", pd.Series(True, index=f.index))):
        print("\n" + "=" * 78)
        print(f"### V1 OVERNIGHT-AFTER-UP-DAY  [{roll_tag}] ###")
        print("=" * 78)
        valid = f["r_on"].notna() & keep & f["close"].shift(1).notna()
        idx = f.index[valid]
        r_on = f.loc[idx, "r_on"]
        up, dn = f.loc[idx, "up"], f.loc[idx, "down"]
        c1, c2 = cost_on.loc[idx], cost_on_x2.loc[idx]

        # L1 long after up
        d1 = (r_on - c1).where(up, 0.0)
        d1x = (r_on - c2).where(up, 0.0)
        row = register("V1", "L1", "overnight LONG after up-day", "candidate",
                       roll_tag, d1, d1x, mask=up)
        show(row, d1, state)

        # L2 short after down (the mirror)
        d2 = (-r_on - c1).where(dn, 0.0)
        d2x = (-r_on - c2).where(dn, 0.0)
        row = register("V1", "L2", "overnight SHORT after down-day (mirror)",
                       "candidate", roll_tag, d2, d2x, mask=dn)
        show(row, d2, state)

        # L3 unconditional overnight long (beta baseline; also V3)
        d3 = r_on - c1
        d3x = r_on - c2
        row = register("V1/V3", "L3", "overnight LONG unconditional (beta baseline)",
                       "baseline", roll_tag, d3, d3x)
        show(row, d3, state)

        # --- P5: incremental over unconditional, per CALENDAR day, both halves
        h1, h2 = halves(idx)
        print("\n  -- P5 incremental vs unconditional overnight (per calendar day, "
              "net primary cost) --")
        for lbl, hh in (("HALF1", h1), ("HALF2", h2), ("FULL", idx)):
            inc = d1.loc[hh].mean() - d3.loc[hh].mean()
            print(f"     {lbl}: cond={d1.loc[hh].mean()*1e4:+.3f}bps  "
                  f"uncond={d3.loc[hh].mean()*1e4:+.3f}bps  "
                  f"INCREMENTAL={inc*1e4:+.3f}bps")
        p5 = bool((d1.loc[h1].mean() - d3.loc[h1].mean()) > 0
                  and (d1.loc[h2].mean() - d3.loc[h2].mean()) > 0)
        print(f"     P5 (incremental > 0 in BOTH halves) = {p5}")
        ROWS[-3]["P5_beats_beta_both_halves"] = p5   # attach to L1 row

        # --- gross (no cost) reference + after-down-day raw sign split
        print("\n  -- gross reference (no cost) --")
        print(f"     after UP-day   overnight gross = {r_on[up].mean()*1e4:+.3f}bps "
              f"n={int(up.sum())}")
        print(f"     after DOWN-day overnight gross = {r_on[dn].mean()*1e4:+.3f}bps "
              f"n={int(dn.sum())}")
        print(f"     unconditional  overnight gross = {r_on.mean()*1e4:+.3f}bps "
              f"n={len(r_on)}")
        a, b = r_on[up], r_on[dn]
        tdiff = (a.mean() - b.mean()) / np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
        print(f"     up-minus-down overnight diff   = "
              f"{(a.mean()-b.mean())*1e4:+.3f}bps  Welch t={tdiff:+.3f}")
        print(f"     avg RT cost in this sample = "
              f"{c1.mean()*1e4:.3f}bps (min {c1.min()*1e4:.2f} max {c1.max()*1e4:.2f})")

        # --- legacy split for prior-art comparability (NOT a verdict input)
        print("\n  -- legacy split IS<2022 / OOS>=2022 (comparability only) --")
        for lbl, m in (("IS ", idx < LEGACY_SPLIT), ("OOS", idx >= LEGACY_SPLIT)):
            s = summarise(d1.loc[idx[m]])
            e = exposure_stats(d1.loc[idx[m]], up.loc[idx[m]])
            print(f"     L1 {lbl}: Sharpe={s['sharpe']:.3f} "
                  f"net/exposure-day={e['exp_bps']:+.3f}bps t={e['t_exp']:+.3f} "
                  f"n_exp={e['n_exp']}")

        if roll_tag.startswith("EXCL"):
            # ---------------------------------------- V3 decomposition
            print("\n" + "=" * 78)
            print(f"### V3 OVERNIGHT vs INTRADAY DECOMPOSITION  [{roll_tag}] ###")
            print("=" * 78)
            r_id = f.loc[idx, "r_id"]
            d7 = r_id - c1
            d7x = r_id - c2
            row = register("V3", "L7", "intraday-only LONG (ATO->ATC) unconditional",
                           "descriptive", roll_tag, d7, d7x)
            show(row, d7, state)
            print("\n  -- GROSS decomposition (no cost), same day set --")
            tbl = pd.DataFrame({
                "overnight(ATC->ATO)": [r_on.mean() * 1e4, r_on.std() * 1e4,
                                        r_on.mean() / (r_on.std() / np.sqrt(len(r_on))),
                                        ((1 + r_on).prod() - 1) * 100],
                "intraday(ATO->ATC)": [r_id.mean() * 1e4, r_id.std() * 1e4,
                                       r_id.mean() / (r_id.std() / np.sqrt(len(r_id))),
                                       ((1 + r_id).prod() - 1) * 100],
            }, index=["mean_bps", "std_bps", "t", "cum_pct"]).round(2)
            print(tbl.to_string().replace("\n", "\n     "))

    # =================================================== V2 TREND OVERLAY
    print("\n" + "=" * 78)
    print("### V2 SMA200 LONG/FLAT TREND OVERLAY on VN30F1M ###")
    print("=" * 78)
    f["sma200"] = f["close"].rolling(200, min_periods=200).mean()
    # BUGFIX (disclosed in FINDINGS): `close > NaN` is False, so the 200-day warm-up
    # was silently coerced to pos=0 ("flat") instead of being EXCLUDED. That made the
    # overlay artificially flat for the first ~200 days while the hold benchmark and
    # the VNINDEX reference (whose SMA200 is warm from 2009) were fully invested.
    pos = (f["close"] > f["sma200"]).astype(float).where(f["sma200"].notna())
    pos = pos.shift(1)                                           # decide t-1, earn t
    ret = f["r_cc"]
    ev = pos.notna() & ret.notna()
    ev_idx = f.index[ev]
    print(f"  evaluation window (post SMA200 warm-up): {ev_idx.min().date()} -> "
          f"{ev_idx.max().date()}  n={len(ev_idx)}")
    sw = pos.diff().abs().fillna(0.0)
    one_way = (COST_RT_PTS / 2.0) / f["close"]
    one_way_x2 = (COST_RT_PTS_X2 / 2.0) / f["close"]
    ov = (pos * ret - sw * one_way).loc[ev_idx]
    ovx = (pos * ret - sw * one_way_x2).loc[ev_idx]
    hold = ret.loc[ev_idx]
    print(f"  switches={int(sw.loc[ev_idx].sum())} "
          f"({sw.loc[ev_idx].sum()/len(ev_idx)*ANN:.1f}/yr)  "
          f"time-in-market={pos.loc[ev_idx].mean()*100:.1f}%")

    row_ov = register("V2", "L4", "SMA200 long/flat overlay on VN30F1M", "candidate",
                      "raw-continuous", ov, ovx, mask=(pos.loc[ev_idx] > 0))
    show(row_ov, ov, state)
    row_hd = register("V2", "L5", "buy & hold VN30F1M (benchmark)", "benchmark",
                      "raw-continuous", hold, hold)
    show(row_hd, hold, state)

    # L6 reference: same overlay on VNINDEX over the SAME window
    v["pos"] = (v["close"] > v["sma200"]).astype(float).shift(1)
    v["r"] = v["close"] / v["close"].shift(1) - 1.0
    v["sw"] = v["pos"].diff().abs().fillna(0.0)
    vi = v.reindex(ev_idx).dropna(subset=["pos", "r"])
    vov = vi["pos"] * vi["r"] - vi["sw"] * ((COST_RT_PTS / 2.0) / vi["close"])
    vovx = vi["pos"] * vi["r"] - vi["sw"] * ((COST_RT_PTS_X2 / 2.0) / vi["close"])
    row_v = register("V2", "L6", "SMA200 overlay on VNINDEX, same window (reference)",
                     "reference", "n/a", vov, vovx, mask=(vi["pos"] > 0))
    show(row_v, vov, state)
    vhold = summarise(vi["r"])
    print(f"\n  [ref] VNINDEX buy&hold same window: Sharpe={vhold['sharpe']:.3f} "
          f"ann={vhold['ann']*100:.2f}% maxDD={vhold['maxdd']*100:.2f}%")

    # frozen V2 sub-rule T1/T2
    h1, h2 = halves(ev_idx)
    dd_ov_h = [summarise(ov.loc[h1])["maxdd"], summarise(ov.loc[h2])["maxdd"]]
    dd_hd_h = [summarise(hold.loc[h1])["maxdd"], summarise(hold.loc[h2])["maxdd"]]
    t1 = bool(dd_ov_h[0] > dd_hd_h[0] and dd_ov_h[1] > dd_hd_h[1])   # less negative
    t2 = bool(row_ov["sharpe"] >= row_hd["sharpe"] - 0.10)
    print(f"\n  -- V2 FROZEN SUB-RULE --")
    print(f"     maxDD halves overlay {dd_ov_h[0]*100:.2f}% / {dd_ov_h[1]*100:.2f}%  vs "
          f"hold {dd_hd_h[0]*100:.2f}% / {dd_hd_h[1]*100:.2f}%   -> T1={t1}")
    print(f"     Sharpe overlay {row_ov['sharpe']} vs hold {row_hd['sharpe']} "
          f"(bar = hold-0.10) -> T2={t2}")
    print(f"     VERDICT V2 = {'TRANSFERS' if (t1 and t2) else 'DOES-NOT-TRANSFER'}")
    ROWS[-3]["T1_dd_reduced_both_halves"] = t1
    ROWS[-3]["T2_sharpe_not_degraded"] = t2

    # ============================================================ V4 DOW
    print("\n" + "=" * 78)
    print("### V4 DAY-OF-WEEK on VN30F1M (close-to-close) ###")
    print("=" * 78)
    dow_names = {0: "Mon", 1: "Tue", 2: "Wed", 3: "Thu", 4: "Fri"}
    # roll-contaminated close-to-close = the one crossing the contract switch,
    # i.e. r_cc on the first trading day AFTER an expiry day
    after_exp = pd.Series(f["is_expiry"].shift(1).fillna(False).values.astype(bool),
                          index=f.index)
    base = f[["r_cc"]].dropna().copy()
    base["dow"] = base.index.weekday
    base["roll_cc"] = after_exp.reindex(base.index).fillna(False)
    print(f"  roll-crossing close-to-close returns: n={int(base['roll_cc'].sum())}, "
          f"weekday mix={base.loc[base['roll_cc'], 'dow'].map(dow_names).value_counts().to_dict()}")
    for tag, sub in (("RAW (incl. roll-crossing bars)", base),
                     ("ROLL-CROSSING EXCLUDED (sensitivity)", base[~base["roll_cc"]])):
        g = sub.groupby("dow")["r_cc"]
        tab = pd.DataFrame({
            "n": g.size(),
            "mean_bps": g.mean() * 1e4,
            "t": g.mean() / g.sem(),
            # one observation per week -> annualise by sqrt(52), not sqrt(252)
            "sharpe_ann52": g.apply(lambda s: s.mean() / s.std() * np.sqrt(52.0)),
        })
        tab.index = [dow_names[i] for i in tab.index]
        print(f"\n  -- {tag} --")
        print(tab.round(3).to_string().replace("\n", "\n     "))
        h1i, h2i = halves(sub.index)
        gh = pd.DataFrame({
            "H1_bps": sub.loc[h1i].groupby("dow")["r_cc"].mean() * 1e4,
            "H2_bps": sub.loc[h2i].groupby("dow")["r_cc"].mean() * 1e4,
        })
        gh.index = [dow_names[i] for i in gh.index]
        print("     half-split means:")
        print(gh.round(3).to_string().replace("\n", "\n     "))

    # L8..L12 descriptive rows (RAW, primary) + L13/L14 net-of-cost candidates
    g = base.groupby("dow")["r_cc"]
    means = g.mean()
    for d in sorted(means.index):
        sub = base[base["dow"] == d]["r_cc"]
        daily = pd.Series(0.0, index=base.index)
        daily.loc[sub.index] = sub.values
        ROWS.append(dict(question="V4", look=f"L{8+d}", description=f"DOW cell {dow_names[d]} (gross r_cc)",
                         kind="descriptive", roll_treatment="raw-continuous",
                         cost_pts_rt=0.0, n_days=len(base), n_exposure=len(sub),
                         net_bps_exposure_day=round(sub.mean() * 1e4, 3),
                         t_exposure=round(sub.mean() / sub.sem(), 3),
                         net_bps_calendar_day=round(daily.mean() * 1e4, 3),
                         sharpe=round(daily.mean() / daily.std() * np.sqrt(ANN), 3),
                         ann_pct=np.nan, maxdd_pct=round(summarise(daily)["maxdd"] * 100, 2),
                         sharpe_h1=np.nan, sharpe_h2=np.nan, sharpe_x2cost=np.nan,
                         sharpe_x2_h1=np.nan, sharpe_x2_h2=np.nan,
                         P1_sharpe_ge_1=False, P2_sign_consistent=False,
                         P3_x2cost_survives=False))
    best_d, worst_d = int(means.idxmax()), int(means.idxmin())
    print(f"\n  best weekday = {dow_names[best_d]} ({means.max()*1e4:+.2f}bps), "
          f"worst = {dow_names[worst_d]} ({means.min()*1e4:+.2f}bps)")
    cc_cost = COST_RT_PTS / f["close"].shift(1)          # entry at close t-1
    cc_cost_x2 = COST_RT_PTS_X2 / f["close"].shift(1)
    for look, d, sign, lbl in (("L13", best_d, +1.0, "best-weekday LONG"),
                               ("L14", worst_d, -1.0, "worst-weekday SHORT")):
        m = pd.Series(base["dow"].values == d, index=base.index)
        rr = base["r_cc"]
        c1 = cc_cost.reindex(base.index)
        c2 = cc_cost_x2.reindex(base.index)
        dd1 = (sign * rr - c1).where(m, 0.0)
        dd2 = (sign * rr - c2).where(m, 0.0)
        row = register("V4", look, f"{lbl} ({dow_names[d]}), net of cost",
                       "candidate", "raw-continuous", dd1, dd2, mask=m)
        show(row, dd1, state)

    # ------------------------------------------------------------- results.csv
    cols = ["question", "look", "description", "kind", "roll_treatment", "cost_pts_rt",
            "n_days", "n_exposure", "net_bps_exposure_day", "t_exposure",
            "net_bps_calendar_day", "sharpe", "ann_pct", "maxdd_pct",
            "sharpe_h1", "sharpe_h2", "sharpe_x2cost", "sharpe_x2_h1", "sharpe_x2_h2",
            "P1_sharpe_ge_1", "P2_sign_consistent", "P3_x2cost_survives",
            "P5_beats_beta_both_halves", "T1_dd_reduced_both_halves",
            "T2_sharpe_not_degraded"]
    df = pd.DataFrame(ROWS)
    for c in cols:
        if c not in df.columns:
            df[c] = np.nan
    df = df[cols]
    out = os.path.join(HERE, "results.csv")
    df.to_csv(out, index=False)
    print("\n" + "=" * 78)
    print("### RESULTS TABLE (results.csv) ###")
    print("=" * 78)
    print(df.to_string(index=False))
    print(f"\nwritten: {out}")


if __name__ == "__main__":
    main()
