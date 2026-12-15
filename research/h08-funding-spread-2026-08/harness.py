"""H08 FUNDING-SPREAD harness — implements PREREG.txt EXACTLY (frozen 2026-08-29, commit 4559835).

Question: does the HL-Binance funding spread predict anything for an HL-ONLY book
(price + funding accrued/paid on HL)? NOT a two-leg cross-venue carry (banned).

Data:
  - HL funding: data_store/funding/hyperliquid/<COIN>/<YYYYMM>.parquet (per-hour rates).
    STEP 1 (mandatory): honest per-coin coverage report BEFORE any backtest.
  - Binance funding: research/alpha-factory-2026-08/funding-dynamics/scratch/funding/*.json
    (fapi cache, 8h settle rates, read-only).
  - Prices/universe: alpha_lib panel (Binance klines_1d as declared return proxy).
  - Mapping: HL bare coin C <-> panel/Binance C+"USDT" (PREREG literal "strip USDT";
    k-prefixed HL coins like kPEPE therefore stay unmatched — documented).

Book (PREREG): pnl_t = sum(w_{t-1}*ret_t) - sum(w_{t-1}*funding_HL_daily_t) - cost*turnover
  funding_HL_daily = SUM of the day's per-hour HL rates (positive = longs pay).
  Tercile L/S EW gross 1.0, cost 6.5 bps/side, shift-1, both directions.

Split (per HL coverage): TRAIN 2023-05-01..2024-12-31, TEST 2025-01-01.. (ceiling = PROMISING).

Alphas (frozen): spread_ann = (funding_HL - funding_Binance) annualized, mean 24h:
  hl_ann_t  = mean(day-t hourly HL rates)   * 24*365
  bn_ann_t  = mean(day-t 8h Binance settles) * 3*365
  S1_spread_level  = ts_mean(spread_ann, 3)          (prior: "-" = short HL-rich)
  S2_spread_delta3 = delta(ts_mean(spread_ann,1), 3) (= spread_ann.diff(3); no prior)
  S3_hl_fund_level = ts_mean(hl_ann, 3)              (control)
Weekly (hold=5) for best-2 alphas by TRAIN sharpe. Looks: 3x2 + 2x2 = 10.

Literal-reading decisions (ambiguities, documented per PREREG rules):
  - "mean 24h" annualization: per-day mean of available hourly rates * 8760 (robust to
    partial-gap days); the BOOK term stays the literal SUM of available hourly rates.
  - Universe: PIT top-50 of the FULL panel (alpha_lib canonical) intersected with the
    matched both-venue coin set; days where a coin's spread signal is NaN drop out of
    the ranks naturally (canonical harness behavior).
  - "best-2 theo TRAIN" = top-2 alphas by max TRAIN net sharpe across directions.
  - mom7 gate benchmark = canonical price-only mom7 book on the SAME restricted universe.

Run: PYTHONPATH=. .venv/bin/python research/h08-funding-spread-2026-08/harness.py
"""
import glob
import json
import os
import sys

sys.path.insert(0, "research/alpha-lab")
import numpy as np
import pandas as pd

import alpha_lib as al

FAM = "h08-funding-spread"
FAM_DIR = "research/h08-funding-spread-2026-08"
HL_ROOT = "data_store/funding/hyperliquid"
BN_DIR = "research/alpha-factory-2026-08/funding-dynamics/scratch/funding"
COST = 6.5e-4
TRAIN = ("2023-05-01", "2024-12-31")
TEST = ("2025-01-01", "2099-01-01")
RESULTS_COLUMNS = al.RESULTS_COLUMNS + ["fund_pnl_share", "price_pnl_share"]


# ---------------------------------------------------------------- step 1: HL coverage
def load_hl_funding():
    """Read every HL coin's hourly funding. Returns (hourly dict, coverage DataFrame)."""
    coins = sorted(d for d in os.listdir(HL_ROOT)
                   if os.path.isdir(os.path.join(HL_ROOT, d)))
    hourly, cov = {}, []
    for c in coins:
        parts = sorted(glob.glob(os.path.join(HL_ROOT, c, "*.parquet")))
        if not parts:
            cov.append(dict(coin=c, first=None, last=None, n_hours=0, fill=np.nan))
            continue
        df = pd.concat([pd.read_parquet(p) for p in parts], ignore_index=True)
        df = df.drop_duplicates("ts").sort_values("ts")
        ts = pd.to_datetime(df["ts"], unit="ms")
        s = pd.Series(df["rate"].to_numpy(float), index=ts)
        hourly[c] = s
        span_h = (ts.iloc[-1] - ts.iloc[0]).total_seconds() / 3600 + 1
        cov.append(dict(coin=c, first=str(ts.iloc[0])[:13], last=str(ts.iloc[-1])[:13],
                        n_hours=len(s), fill=round(len(s) / span_h, 3)))
    return hourly, pd.DataFrame(cov)


def hl_daily(hourly):
    """Daily HL matrices: book term (SUM of day's hourly rates), signal term
    (mean hourly * 8760 = 'annualized, mean 24h'), and hours-per-day count."""
    sums, means, cnts = {}, {}, {}
    for c, s in hourly.items():
        g = s.groupby(s.index.floor("D"))
        sums[c] = g.sum()
        means[c] = g.mean() * 24 * 365
        cnts[c] = g.count()
    return pd.DataFrame(sums), pd.DataFrame(means), pd.DataFrame(cnts)


def bn_daily():
    """Binance daily annualized funding (mean of day's 8h settles * 3*365), by panel sym."""
    means = {}
    for path in sorted(glob.glob(os.path.join(BN_DIR, "*.json"))):
        sym = os.path.basename(path)[:-5]
        rows = json.load(open(path))
        if not rows:
            continue
        ts = pd.to_datetime([r["fundingTime"] for r in rows], unit="ms")
        s = pd.Series([float(r["fundingRate"]) for r in rows], index=ts)
        s = s[~s.index.duplicated(keep="last")]
        means[sym] = s.groupby(s.index.floor("D")).mean() * 3 * 365
    return pd.DataFrame(means)


# ---------------------------------------------------------------- book (PREREG extension)
def book_returns(alpha, base, fund_daily, hold=1, cost=COST):
    """Copy of alpha_lib.ls_returns + HL funding-accrual term (do NOT edit alpha_lib).

    Returns (net, turnover, price_comp, fund_comp):
      net = price_comp + fund_comp - cost*turnover
      fund_comp = -sum(pos * funding_HL_daily)   (long pays when funding positive)
    Missing funding on a held day degrades to 0 (FundingStore semantics), counted
    in the coverage report.
    """
    member = base.member.reindex(columns=alpha.columns).fillna(False)
    a = alpha.where(member)
    rk = a.rank(axis=1, pct=True)
    long_m = rk >= 2 / 3
    short_m = (rk <= 1 / 3) & a.notna()
    nl = long_m.sum(axis=1).replace(0, np.nan)
    ns = short_m.sum(axis=1).replace(0, np.nan)
    w = (long_m.astype(float).div(nl, axis=0) * 0.5
         - short_m.astype(float).div(ns, axis=0) * 0.5).fillna(0.0)
    if hold > 1:
        keep = pd.Series(np.arange(len(w)) % hold == 0, index=w.index)
        w = w.where(keep, np.nan).ffill().fillna(0.0)
    pos = w.shift(1).fillna(0.0)
    ret = base.ret.reindex(columns=alpha.columns)
    price = (pos * ret).sum(axis=1)
    f = fund_daily.reindex(index=pos.index, columns=pos.columns).fillna(0.0)
    fund = -(pos * f).sum(axis=1)
    turnover = (pos - pos.shift(1).fillna(0.0)).abs().sum(axis=1)
    return price + fund - turnover * cost, turnover, price, fund


def evaluate(name, alpha, base, fund_daily, hold=1, cost=COST):
    """al.evaluate clone: campaign split + funding book + decomposition columns."""
    rows = []
    for direction, sign in (("+", 1), ("-", -1)):
        pnl, to, price, fund = book_returns(alpha * sign, base, fund_daily,
                                            hold=hold, cost=cost)
        tr = al.stats(pnl, *TRAIN)
        te = al.stats(pnl, *TEST)
        te_p = pnl.loc[TEST[0]:TEST[1]]
        mk = base.mkt.loc[TEST[0]:TEST[1]].fillna(0.0)
        beta_mkt = te_p.fillna(0.0).cov(mk) / mk.var() if mk.var() > 0 else 0.0
        corr_mom = te_p.corr(base.mom_pnl.loc[TEST[0]:TEST[1]])
        resid = al.neutralize(pnl, base.mom_pnl)
        resid_sh = al.stats(resid, *TEST)["sharpe"]
        # decomposition over TEST, ex-cost: shares of price vs funding pnl
        ps = price.loc[TEST[0]:TEST[1]].sum()
        fs = fund.loc[TEST[0]:TEST[1]].sum()
        tot = ps + fs
        fshare = round(float(fs / tot), 3) if abs(tot) > 1e-9 else np.nan
        pshare = round(float(ps / tot), 3) if abs(tot) > 1e-9 else np.nan
        ok = (te["sharpe"] >= 1.0
              and np.sign(tr["sharpe"]) == np.sign(te["sharpe"])
              and abs(corr_mom) < 0.5 and abs(beta_mkt) < 0.3)
        rows.append(dict(
            family=FAM, alpha=name, direction=direction, hold=hold,
            train_sharpe=round(tr["sharpe"], 3), train_ann=round(tr["ann"], 4),
            test_sharpe=round(te["sharpe"], 3), test_ann=round(te["ann"], 4),
            test_dd=round(te["dd"], 4),
            turn_yr=round(to.loc[TEST[0]:TEST[1]].mean() * 365, 1),
            corr_mom=round(float(corr_mom), 3), beta_mkt=round(float(beta_mkt), 3),
            resid_sharpe=round(resid_sh, 3),
            verdict="PASS" if ok else "KILL",
            fund_pnl_share=fshare, price_pnl_share=pshare))
    return rows


def crash_strip(pnl, n=20):
    """TEST Sharpe after dropping the top-n TEST pnl days (tail-dependence check)."""
    p = pnl.loc[TEST[0]:].dropna()
    keep = p.drop(p.nlargest(n).index)
    return round(keep.mean() / keep.std() * np.sqrt(365), 3) if keep.std() > 0 else np.nan


def per_year(pnl):
    p = pnl.loc[TEST[0]:].dropna()
    return {int(y): (round(g.mean() / g.std() * np.sqrt(365), 2) if g.std() > 0 else np.nan)
            for y, g in p.groupby(p.index.year)}


# ---------------------------------------------------------------- main
def main():
    print("=== H08 FUNDING-SPREAD harness (PREREG frozen 2026-08-29) ===")
    print(f"split: TRAIN {TRAIN[0]}..{TRAIN[1]} / TEST {TEST[0]}.. "
          "(short + ~half a halving cycle each -> ceiling PROMISING, declared)")

    # ---- STEP 1: HL coverage report (mandatory, before any backtest)
    print("\n--- STEP 1: HL funding coverage (data_store/funding/hyperliquid) ---")
    hourly, cov = load_hl_funding()
    print(f"coins in store: {len(cov)}  (with data: {len(hourly)})")
    cov_ok = cov.dropna(subset=["fill"])
    firsts = pd.to_datetime(cov_ok["first"])
    print(f"first-date distribution: min {firsts.min().date()}, "
          f"median {firsts.median().date()}, max {firsts.max().date()}")
    print(f"coins with data from <= {TRAIN[0]} +30d: "
          f"{(firsts <= pd.Timestamp(TRAIN[0]) + pd.Timedelta(days=30)).sum()}")
    print(f"coins with data covering full TRAIN (first<= {TRAIN[0]}+30d): see FINDINGS")
    print(f"coins starting only in TEST (>= {TEST[0]}): "
          f"{(firsts >= pd.Timestamp(TEST[0])).sum()}")
    lasts = pd.to_datetime(cov_ok["last"])
    print(f"last-date: min {lasts.min().date()}, max {lasts.max().date()} "
          f"(panel/backfill end)")
    print(f"fill (n_hours/span): min {cov_ok['fill'].min():.3f}, "
          f"median {cov_ok['fill'].median():.3f} -> gaps are small where a coin exists;"
          " the incompleteness is mostly SHORT HISTORY (late listing/backfill start).")
    cov.to_csv(os.path.join(FAM_DIR, "coverage_hl.csv"), index=False)
    print("full per-coin table -> coverage_hl.csv")

    f_sum, f_ann, f_cnt = hl_daily(hourly)

    # ---- Binance funding + mapping
    bn = bn_daily()
    print(f"\nBinance fapi cache: {bn.shape[1]} symbols, "
          f"{bn.index.min().date()} .. {bn.index.max().date()}")
    panel = al.load_panel()
    hl2p = {c: c + "USDT" for c in f_ann.columns}          # PREREG literal: strip USDT
    matched = sorted(c for c, p in hl2p.items()
                     if p in bn.columns and p in panel["close"].columns)
    print(f"matched (HL bare -> +USDT in Binance-funding AND panel): {len(matched)} coins")
    print("  ", " ".join(matched))
    unmatched_k = [c for c in f_ann.columns if c.startswith("k")]
    print(f"unmatched note: k-prefixed HL coins {unmatched_k} have no literal +USDT "
          "match (Binance uses 1000-prefix) -> excluded per literal mapping rule")

    cols = [hl2p[c] for c in matched]
    hl_ann = f_ann[matched].copy();  hl_ann.columns = cols
    hl_sum = f_sum[matched].copy();  hl_sum.columns = cols
    hl_hrs = f_cnt[matched].copy();  hl_hrs.columns = cols
    bn_ann = bn[cols]

    # ---- base on the intersected universe
    base_full = al.build_base(panel)
    idx = base_full.ret.index
    hl_ann, hl_sum, hl_hrs = (d.reindex(idx) for d in (hl_ann, hl_sum, hl_hrs))
    bn_ann = bn_ann.reindex(idx)
    ret_c = base_full.ret[cols]
    member_c = base_full.member[cols]
    mkt_c = ret_c.where(member_c).mean(axis=1)
    base = al.Base(ret=ret_c, member=member_c, mkt=mkt_c,
                   mom_pnl=pd.Series(dtype=float))
    base.mom_pnl, _ = al.ls_returns(
        panel["close"][cols].pct_change(7, fill_method=None), base)
    print(f"members/day (PIT top-50 ∩ matched): TRAIN "
          f"~{member_c.loc[TRAIN[0]:TRAIN[1]].sum(axis=1).mean():.0f}, "
          f"TEST ~{member_c.loc[TEST[0]:].sum(axis=1).mean():.0f}")
    both = hl_ann.notna() & bn_ann.notna()
    print(f"member-days with BOTH funding series: TRAIN "
          f"{(member_c & both).loc[TRAIN[0]:TRAIN[1]].sum(axis=1).mean():.0f}/day, "
          f"TEST {(member_c & both).loc[TEST[0]:].sum(axis=1).mean():.0f}/day")
    full24 = (hl_hrs == 24)
    held_days = (member_c & hl_ann.notna())
    frac24 = float((full24 & held_days).sum().sum()) / max(held_days.sum().sum(), 1)
    print(f"HL member-days with full 24 hourly samples: {frac24:.1%} "
          "(partial days: book uses SUM of available hours, PREREG-literal)")

    # ---- alphas (frozen)
    spread_ann = hl_ann - bn_ann
    alphas = {
        "S1_spread_level":  al.ts_mean(spread_ann, 3),
        "S2_spread_delta3": al.delta(al.ts_mean(spread_ann, 1), 3),
        "S3_hl_fund_level": al.ts_mean(hl_ann, 3),
    }

    rows = []
    for name, a in alphas.items():
        rows += evaluate(name, a, base, hl_sum)

    df = pd.DataFrame(rows, columns=RESULTS_COLUMNS)
    best_train = df.groupby("alpha")["train_sharpe"].max().sort_values(ascending=False)
    best2 = list(best_train.head(2).index)
    print(f"\nweekly variants (best-2 alphas by TRAIN sharpe): {best2}")
    for name in best2:
        rows += evaluate(name + "_w5", alphas[name], base, hl_sum, hold=5)

    df = pd.DataFrame(rows, columns=RESULTS_COLUMNS)
    df.to_csv(os.path.join(FAM_DIR, "results.csv"), index=False)
    print("\n=== RESULTS (all looks) ===")
    print(df.to_string(index=False))
    print(f"\nmultiplicity: {len(df)} looks (3 alphas x 2 dirs + 2 weekly x 2 dirs = 10)")

    # ---- S1 vs S3 redundancy adjudication (mandatory regardless of gates)
    print("\n=== S1 vs S3 REDUNDANCY (does SPREAD add info beyond HL funding LEVEL?) ===")
    a1 = alphas["S1_spread_level"].where(member_c)
    a3 = alphas["S3_hl_fund_level"].where(member_c)
    rc = a1.rank(axis=1, pct=True).corrwith(a3.rank(axis=1, pct=True), axis=1)
    print(f"daily xs rank-corr(S1,S3): full {rc.mean():.3f}, "
          f"TRAIN {rc.loc[TRAIN[0]:TRAIN[1]].mean():.3f}, "
          f"TEST {rc.loc[TEST[0]:].mean():.3f}")
    for d, s in (("+", 1), ("-", -1)):
        p1, *_ = book_returns(alphas["S1_spread_level"] * s, base, hl_sum)
        p3, *_ = book_returns(alphas["S3_hl_fund_level"] * s, base, hl_sum)
        print(f"pnl corr S1({d}) vs S3({d}): full "
              f"{p1.corr(p3):.3f}, TEST {p1.loc[TEST[0]:].corr(p3.loc[TEST[0]:]):.3f}")

    # ---- diagnostics for TEST sharpe >= 0.8 (G2)
    print("\n=== DIAGNOSTICS (TEST sharpe >= 0.8): crash-strip, cost x1.5, phases, decomp ===")
    hot = df[df.test_sharpe >= 0.8]
    if hot.empty:
        print("none")
    btc = panel["close"]["BTCUSDT"]
    hb = al.halving_band(idx)
    bs = al.btc_state(btc)
    for _, r in hot.iterrows():
        name = r["alpha"].removesuffix("_w5")
        sign = 1 if r["direction"] == "+" else -1
        hold = int(r["hold"])
        pnl, to, price, fund = book_returns(alphas[name] * sign, base, hl_sum, hold=hold)
        pnl15, *_ = book_returns(alphas[name] * sign, base, hl_sum, hold=hold,
                                 cost=COST * 1.5)
        te15 = al.stats(pnl15, *TEST)
        print(f"\n{r['alpha']} dir={r['direction']} hold={hold}: "
              f"TEST {r['test_sharpe']:+.2f}")
        print(f"  per-year TEST: {per_year(pnl)}")
        print(f"  crash-strip(top20): {crash_strip(pnl)}   "
              f"cost x1.5: TEST {te15['sharpe']:+.3f}")
        ps, fs = price.loc[TEST[0]:].sum(), fund.loc[TEST[0]:].sum()
        cs = (to.loc[TEST[0]:] * COST).sum()
        print(f"  decomp TEST (sum pnl): price {ps:+.4f}  funding {fs:+.4f}  "
              f"cost -{cs:.4f}  -> fund_share(ex-cost) {r['fund_pnl_share']}")
        print("  phase halving_band:")
        print(al.phase_stats(pnl.loc[TEST[0]:], hb).to_string(index=False))
        print("  phase btc_state:")
        print(al.phase_stats(pnl.loc[TEST[0]:], bs).to_string(index=False))

    # ---- DSR reference for the best TEST look (n_trials = 10 + 158 sweep-wide)
    from hlbot.backtest.deflated_sharpe import deflated_sharpe_ratio
    ib = df["test_sharpe"].idxmax()
    rb = df.loc[ib]
    name = rb["alpha"].removesuffix("_w5")
    pnl, *_ = book_returns(alphas[name] * (1 if rb["direction"] == "+" else -1),
                           base, hl_sum, hold=int(rb["hold"]))
    daily = list(pnl.loc[TEST[0]:].dropna())
    trial = [s / np.sqrt(365) for s in df["test_sharpe"].dropna()]
    dsr = deflated_sharpe_ratio(daily, trial, n_trials=10 + 158)
    print(f"\nDSR (reference, best look {rb['alpha']} {rb['direction']}, "
          f"n_trials=168): {dsr}")

    # mom7 benchmark context
    tr, te = al.stats(base.mom_pnl, *TRAIN), al.stats(base.mom_pnl, *TEST)
    print(f"mom7 benchmark (restricted universe, price-only): "
          f"TRAIN {tr['sharpe']:+.2f} TEST {te['sharpe']:+.2f}")


if __name__ == "__main__":
    main()
