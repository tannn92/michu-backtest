"""HL-UNIVERSE-FACTORS harness — implements PREREG.txt EXACTLY (frozen 2026-08-30T14:06Z).

Question: does the HL-native UNIVERSE effect (mom7 positive there, flat on Binance)
extend to the three strongest NON-momentum graveyard signals — A1_clv10, A6_nearhigh,
A1_upfrac20 — all TEST-positive-but-killed on the Binance panel?

Frozen design (PREREG §5-§6):
  panel   = research/hl-native-panel-2026-08/scratch/hl_klines_1d/*.json (175 usable
            coins, 2023-02-26.., qvol = v*c PROXY), loader per transfer_check.py
  universe= PIT top-30 by ADV30 (shift-1, >=60d return history)  [al.build_base]
  book    = tercile L/S EW, leg +-0.5 -> gross 1.0, shift-1 earn, 6.5bps/side
            + HL FUNDING ACCRUAL (book_returns pattern copied from
              research/h08-funding-spread-2026-08/harness.py; alpha_lib untouched)
  split   = TRAIN 2023-05-01..2024-12-31 / TEST 2025-01-01.. ; full = TRAIN+TEST
  looks   = 3 signals x hold {1,5} x 2 directions = 12 (CLOSED)
  verdict = ceiling FORWARD-WATCH; primary look = argmax FULL net Sharpe over the 12;
            5 frozen conditions (a)-(e) in PREREG §7.

Run: PYTHONPATH=. .venv/bin/python research/hl-universe-factors-2026-08/harness.py
"""
from __future__ import annotations

import glob
import json
import os
import sys

sys.path.insert(0, "research/alpha-lab")

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import alpha_lib as al  # noqa: E402

FAM = "hl-universe-factors"
FAM_DIR = "research/hl-universe-factors-2026-08"
PANEL_DIR = "research/hl-native-panel-2026-08/scratch/hl_klines_1d"
HL_FUND = "data_store/funding/hyperliquid"
COST = 6.5e-4
TRAIN = ("2023-05-01", "2024-12-31")
TEST = ("2025-01-01", "2099-01-01")
FULL = ("2023-05-01", "2099-01-01")
TOP_N = 30
RESULTS_COLUMNS = al.RESULTS_COLUMNS + ["full_sharpe", "fund_pnl_share", "price_pnl_share"]


# ---------------------------------------------------------------- data
def load_hl_panel() -> dict[str, pd.DataFrame]:
    """Per PREREG §4: loader pattern of hl-native-panel/transfer_check.py."""
    fields = {f: {} for f in ("open", "high", "low", "close", "qvol")}
    col = {"open": 1, "high": 2, "low": 3, "close": 4, "qvol": 6}
    for p in sorted(glob.glob(os.path.join(PANEL_DIR, "*.json"))):
        coin = os.path.basename(p)[:-5]
        rows = json.load(open(p))
        if len(rows) < 60:
            continue
        a = np.array(rows, dtype=float)
        idx = pd.to_datetime(a[:, 0], unit="ms")
        for f, c in col.items():
            fields[f][coin] = pd.Series(a[:, c], index=idx)
    return {f: pd.DataFrame(s).sort_index().asfreq("D") for f, s in fields.items()}


def load_hl_funding_daily(cols) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Daily HL funding: (SUM of the day's available hourly rates, hours-per-day count).

    Positive rate = longs pay. Missing -> absent (book fills 0, FundingStore semantics).
    """
    sums, cnts = {}, {}
    for c in cols:
        parts = sorted(glob.glob(os.path.join(HL_FUND, c, "*.parquet")))
        if not parts:
            continue
        df = pd.concat([pd.read_parquet(p) for p in parts], ignore_index=True)
        df = df.drop_duplicates("ts").sort_values("ts")
        s = pd.Series(df["rate"].to_numpy(float),
                      index=pd.to_datetime(df["ts"], unit="ms"))
        g = s.groupby(s.index.floor("D"))
        sums[c], cnts[c] = g.sum(), g.count()
    return pd.DataFrame(sums), pd.DataFrame(cnts)


def per_coin(df: pd.DataFrame, fn) -> pd.DataFrame:
    """Apply fn to each column's compacted (dropna) series; reindex to calendar.
    Verbatim from sign-patterns/harness.py (PREREG §6 G3 definition)."""
    out = {}
    for c in df.columns:
        s = df[c].dropna()
        if len(s) == 0:
            continue
        out[c] = fn(s)
    return pd.DataFrame(out).reindex(df.index)


# ---------------------------------------------------------------- book (funding-aware)
def book_returns(alpha, base, fund_daily, hold=1, cost=COST, offset=0, member=None):
    """alpha_lib.ls_returns + HL funding accrual (H08 pattern; alpha_lib NOT edited).

    Returns (net, turnover, price_comp, fund_comp):
      net = price + fund - cost*turnover ;  fund = -sum(pos * funding_daily)
    `offset` shifts the hold>1 rebalance phase (PREREG §8.9 median-over-offsets rule).
    `member` overrides base.member (universe variants / coin-age filter).
    """
    mem = base.member if member is None else member
    mem = mem.reindex(columns=alpha.columns).fillna(False)
    a = alpha.where(mem)
    rk = a.rank(axis=1, pct=True)
    long_m = rk >= 2 / 3
    short_m = (rk <= 1 / 3) & a.notna()
    nl = long_m.sum(axis=1).replace(0, np.nan)
    ns = short_m.sum(axis=1).replace(0, np.nan)
    w = (long_m.astype(float).div(nl, axis=0) * 0.5
         - short_m.astype(float).div(ns, axis=0) * 0.5).fillna(0.0)
    if hold > 1:
        keep = pd.Series((np.arange(len(w)) - offset) % hold == 0, index=w.index)
        w = w.where(keep, np.nan).ffill().fillna(0.0)
    pos = w.shift(1).fillna(0.0)
    ret = base.ret.reindex(columns=alpha.columns)
    price = (pos * ret).sum(axis=1)
    f = fund_daily.reindex(index=pos.index, columns=pos.columns).fillna(0.0)
    fund = -(pos * f).sum(axis=1)
    turnover = (pos - pos.shift(1).fillna(0.0)).abs().sum(axis=1)
    return price + fund - turnover * cost, turnover, price, fund


def evaluate(name, alpha, base, fund_daily, hold=1):
    """al.evaluate clone: campaign split + funding book + full/decomposition columns."""
    rows = []
    for direction, sign in (("+", 1), ("-", -1)):
        pnl, to, price, fund = book_returns(alpha * sign, base, fund_daily, hold=hold)
        tr, te, fu = (al.stats(pnl, *TRAIN), al.stats(pnl, *TEST), al.stats(pnl, *FULL))
        te_p = pnl.loc[TEST[0]:TEST[1]]
        mk = base.mkt.loc[TEST[0]:TEST[1]].fillna(0.0)
        beta_mkt = te_p.fillna(0.0).cov(mk) / mk.var() if mk.var() > 0 else 0.0
        corr_mom = te_p.corr(base.mom_pnl.loc[TEST[0]:TEST[1]])
        resid_sh = al.stats(al.neutralize(pnl, base.mom_pnl), *TEST)["sharpe"]
        ps, fs = price.loc[TEST[0]:].sum(), fund.loc[TEST[0]:].sum()
        tot = ps + fs
        ok = (te["sharpe"] >= 1.0
              and np.sign(tr["sharpe"]) == np.sign(te["sharpe"])
              and abs(corr_mom) < 0.5 and abs(beta_mkt) < 0.3)
        rows.append(dict(
            family=FAM, alpha=name, direction=direction, hold=hold,
            train_sharpe=round(tr["sharpe"], 3), train_ann=round(tr["ann"], 4),
            test_sharpe=round(te["sharpe"], 3), test_ann=round(te["ann"], 4),
            test_dd=round(te["dd"], 4),
            turn_yr=round(to.loc[TEST[0]:].mean() * 365, 1),
            corr_mom=round(float(corr_mom), 3), beta_mkt=round(float(beta_mkt), 3),
            resid_sharpe=round(resid_sh, 3),
            verdict="G1-PASS" if ok else "G1-FAIL",
            full_sharpe=round(fu["sharpe"], 3),
            fund_pnl_share=round(float(fs / tot), 3) if abs(tot) > 1e-9 else np.nan,
            price_pnl_share=round(float(ps / tot), 3) if abs(tot) > 1e-9 else np.nan))
    return rows


def sh(p: pd.Series, lo=TEST[0], hi=TEST[1]) -> float:
    q = p.loc[lo:hi].dropna()
    return round(float(q.mean() / q.std() * np.sqrt(365)), 3) if q.std() > 0 else np.nan


def crash_strip(pnl, n=20):
    p = pnl.loc[TEST[0]:].dropna()
    keep = p.drop(p.nlargest(n).index)
    return round(float(keep.mean() / keep.std() * np.sqrt(365)), 3) if keep.std() > 0 else np.nan


def per_year(pnl):
    p = pnl.dropna()
    return {int(y): (round(float(g.mean() / g.std() * np.sqrt(365)), 2)
                     if g.std() > 0 else np.nan) for y, g in p.groupby(p.index.year)}


def mean_xs_spearman(a: pd.DataFrame, b: pd.DataFrame, member: pd.DataFrame) -> float:
    """Mean daily cross-sectional Spearman among MEMBERS (PREREG §8.1)."""
    A, B = a.where(member), b.where(member)
    both = A.notna() & B.notna()
    Ar, Br = A.where(both).rank(axis=1), B.where(both).rank(axis=1)
    ax = Ar.sub(Ar.mean(axis=1), axis=0)
    bx = Br.sub(Br.mean(axis=1), axis=0)
    den = np.sqrt((ax ** 2).sum(axis=1) * (bx ** 2).sum(axis=1)).replace(0, np.nan)
    return float(((ax * bx).sum(axis=1) / den).mean())


def make_base(panel, top_n, min_age=None):
    b = al.build_base(panel, top_n=top_n)
    if min_age is not None:
        age = panel["close"].notna().cumsum()
        b.member = b.member & (age >= min_age)
        b.mkt = b.ret.where(b.member).mean(axis=1)
        b.mom_pnl, _ = al.ls_returns(panel["close"].pct_change(7, fill_method=None), b)
    return b


# ---------------------------------------------------------------- main
def main():
    print("=== HL-UNIVERSE-FACTORS harness (PREREG frozen 2026-08-30T14:06Z) ===")
    print(f"split: TRAIN {TRAIN[0]}..{TRAIN[1]} / TEST {TEST[0]}.. ; "
          f"universe PIT top-{TOP_N}; cost {COST*1e4:.1f}bps/side + HL funding accrual")
    print("verdict ceiling = FORWARD-WATCH (short history + universe peeked via mom7 T2 "
          "+ clv10 peeked via T4)\n")

    # ---- STEP 1: data coverage (before any alpha)
    panel = load_hl_panel()
    close, high, low, qvol = panel["close"], panel["high"], panel["low"], panel["qvol"]
    print(f"--- STEP 1: panel {close.shape[1]} coins x {close.shape[0]} days "
          f"({close.index[0].date()} -> {close.index[-1].date()})")
    f_sum, f_cnt = load_hl_funding_daily(list(close.columns))
    print(f"HL funding: {f_sum.shape[1]} coins, {f_sum.index.min().date()} -> "
          f"{f_sum.index.max().date()}")

    base = make_base(panel, TOP_N)
    idx = base.ret.index
    f_sum = f_sum.reindex(index=idx, columns=close.columns)
    f_cnt = f_cnt.reindex(index=idx, columns=close.columns)
    held = base.member & f_sum.notna()
    memdays = base.member.sum().sum()
    print(f"members/day: TRAIN ~{base.member.loc[TRAIN[0]:TRAIN[1]].sum(axis=1).mean():.1f}, "
          f"TEST ~{base.member.loc[TEST[0]:].sum(axis=1).mean():.1f}")
    print(f"member-days with HL funding present: {held.sum().sum()/max(memdays,1):.1%} "
          f"(missing -> 0 in book); full-24h among those: "
          f"{float(((f_cnt == 24) & held).sum().sum())/max(held.sum().sum(),1):.1%}")
    fm = f_sum.where(base.member)
    print(f"funding daily rate among members: mean {fm.stack().mean():+.6f}/day "
          f"(= {fm.stack().mean()*365:+.1%}/yr paid by longs), "
          f"p95 {fm.stack().quantile(0.95):+.6f}, p05 {fm.stack().quantile(0.05):+.6f}")

    # ---- alphas (FROZEN, PREREG §6)
    rng = (high - low).where((high - low) > 0)
    clv10 = ((close - low) / rng).rolling(10, min_periods=8).mean()
    nearhigh = -(high.rolling(10, min_periods=8).max() - close) / close
    upfrac20 = per_coin(base.ret, lambda s: (s > 0).astype(float)
                        .rolling(20, min_periods=20).mean())
    alphas = {"G1_clv10": clv10, "G2_nearhigh": nearhigh, "G3_upfrac20": upfrac20}
    print("\nalpha coverage (member-days with non-NaN signal): " + "  ".join(
        f"{k} {float((v.notna() & base.member).sum().sum())/max(memdays,1):.0%}"
        for k, v in alphas.items()))

    # ---- 12 looks (CLOSED)
    rows = []
    for name, a in alphas.items():
        for hold in (1, 5):
            rows += evaluate(name, a, base, f_sum, hold=hold)
    df = pd.DataFrame(rows, columns=RESULTS_COLUMNS)
    df.to_csv(os.path.join(FAM_DIR, "results.csv"), index=False)
    print("\n=== RESULTS: 12 looks (3 signals x hold{1,5} x 2 directions) ===")
    print(df.to_string(index=False))

    # gross (price-only, no cost/funding) context for kill-type 1 vs 2
    print("\n--- gross (price-only, cost=0, funding excluded) TEST / FULL Sharpe ---")
    for name, a in alphas.items():
        for hold in (1, 5):
            for d, s in (("+", 1), ("-", -1)):
                _, _, pr, _ = book_returns(a * s, base, f_sum * 0.0, hold=hold, cost=0.0)
                print(f"  {name:12s} h{hold} {d}: TEST {sh(pr):+.3f}  "
                      f"FULL {sh(pr, *FULL):+.3f}")

    # ---- redundancy: cross-signal + vs mom7 (PREREG §9)
    mom7 = close.pct_change(7, fill_method=None)
    print("\n=== REDUNDANCY: mean daily XS Spearman among MEMBERS ===")
    keys = list(alphas)
    for i, k1 in enumerate(keys):
        for k2 in keys[i + 1:]:
            print(f"  rank-corr({k1}, {k2}) = "
                  f"{mean_xs_spearman(alphas[k1], alphas[k2], base.member):+.3f}")
    for k in keys:
        print(f"  rank-corr({k}, mom7) = "
              f"{mean_xs_spearman(alphas[k], mom7, base.member):+.3f}")
    print(f"mom7 benchmark book (price-only, same universe): "
          f"TRAIN {al.stats(base.mom_pnl, *TRAIN)['sharpe']:+.2f} "
          f"TEST {al.stats(base.mom_pnl, *TEST)['sharpe']:+.2f} "
          f"FULL {al.stats(base.mom_pnl, *FULL)['sharpe']:+.2f}")

    # ---- phase-breakdown for every look with |Sharpe| >= 0.7 (G2c, mandatory)
    hb = al.halving_band(idx)
    bs = al.btc_state(close["BTC"]).reindex(idx)
    print("\n=== PHASE-BREAKDOWN (mandatory for |Sharpe| >= 0.7, full-sample pnl) ===")
    for _, r in df.iterrows():
        if max(abs(r.full_sharpe), abs(r.test_sharpe)) < 0.7:
            continue
        pnl, *_ = book_returns(alphas[r.alpha] * (1 if r.direction == "+" else -1),
                               base, f_sum, hold=int(r.hold))
        p = pnl.loc[FULL[0]:]
        print(f"\n{r.alpha} h{int(r.hold)} {r.direction}: FULL {r.full_sharpe:+.2f} "
              f"TRAIN {r.train_sharpe:+.2f} TEST {r.test_sharpe:+.2f}")
        print(f"  per-year: {per_year(p)}")
        for lab, scheme in (("halving", hb), ("btc_state", bs)):
            st = al.phase_stats(p, scheme)
            print(f"  phase[{lab}]: " + "  ".join(
                f"{x.phase}:{x.sharpe:+.2f}(n{x.n})" for x in st.itertuples()))

    # ---- PRIMARY LOOK = argmax FULL net Sharpe over the 12 (frozen rule)
    prim = df.loc[df["full_sharpe"].idxmax()]
    sign = 1 if prim.direction == "+" else -1
    hold = int(prim.hold)
    a = alphas[prim.alpha]
    print(f"\n{'='*78}\n=== PRIMARY LOOK (frozen rule: argmax FULL net Sharpe of the 12) "
          f"= {prim.alpha} h{hold} {prim.direction}\n{'='*78}")
    pnl, to, price, fund = book_returns(a * sign, base, f_sum, hold=hold)
    print(f"headline: FULL {prim.full_sharpe:+.3f} | TRAIN {prim.train_sharpe:+.3f} | "
          f"TEST(2025+) {prim.test_sharpe:+.3f} | test_ann {prim.test_ann:+.2%} | "
          f"dd {prim.test_dd:.2%} | turn {prim.turn_yr}/yr")
    print(f"per-year (full): {per_year(pnl.loc[FULL[0]:])}")
    ps, fs = price.loc[TEST[0]:].sum(), fund.loc[TEST[0]:].sum()
    cs = (to.loc[TEST[0]:] * COST).sum()
    print(f"decomp TEST sum-pnl: price {ps:+.4f}  funding {fs:+.4f}  cost -{cs:.4f}  "
          f"-> fund_share(ex-cost) {prim.fund_pnl_share}")

    # offsets (PREREG §8.9) — mandatory when hold>1
    off_sh = {}
    if hold > 1:
        for o in range(hold):
            p_o, *_ = book_returns(a * sign, base, f_sum, hold=hold, offset=o)
            off_sh[o] = dict(full=sh(p_o, *FULL), test=sh(p_o))
        med_test = float(np.median([v["test"] for v in off_sh.values()]))
        med_full = float(np.median([v["full"] for v in off_sh.values()]))
        print(f"offsets 0..{hold-1}: TEST {[off_sh[o]['test'] for o in off_sh]} "
              f"-> MEDIAN {med_test:+.3f}")
        print(f"           FULL {[off_sh[o]['full'] for o in off_sh]} "
              f"-> MEDIAN {med_full:+.3f}")
    else:
        med_test, med_full = float(prim.test_sharpe), float(prim.full_sharpe)
        print("hold=1 -> no rebalance-offset freedom; median rule not applicable")

    # ---- 5 FROZEN CONDITIONS
    print("\n--- condition battery (PREREG §7) ---")
    ca = (med_test >= 1.0) and (med_full >= 0.0)
    print(f"(a) TEST(2025+) median-offset Sharpe {med_test:+.3f} >= 1.0 AND FULL "
          f"{med_full:+.3f} >= 0  -> {'PASS' if ca else 'FAIL'}")

    cstrip = crash_strip(pnl)
    cb = cstrip > 0
    print(f"(b) crash-strip (drop top-20 TEST days) {cstrip:+.3f} > 0 -> "
          f"{'PASS' if cb else 'FAIL'}")

    p15, *_ = book_returns(a * sign, base, f_sum, hold=hold, cost=COST * 1.5)
    pdel, *_ = book_returns(a.shift(1) * sign, base, f_sum, hold=hold)
    s15, sdel = sh(p15), sh(pdel)
    cc = (s15 > 0.5) and (sdel > 0.5)
    print(f"(c) cost x1.5 TEST {s15:+.3f} > 0.5 AND delay+1d TEST {sdel:+.3f} > 0.5 -> "
          f"{'PASS' if cc else 'FAIL'}")

    uni = {}
    for tn in (20, 50):
        b2 = make_base(panel, tn)
        p2, *_ = book_returns(a * sign, b2, f_sum, hold=hold)
        uni[tn] = sh(p2)
    cd = np.sign(uni[20]) == np.sign(prim.test_sharpe) == np.sign(uni[50])
    print(f"(d) same sign top-20 {uni[20]:+.3f} / top-30 {prim.test_sharpe:+.3f} / "
          f"top-50 {uni[50]:+.3f} -> {'PASS' if cd else 'FAIL'}")

    b_old = make_base(panel, TOP_N, min_age=120)
    p_old, *_ = book_returns(a * sign, b_old, f_sum, hold=hold, member=b_old.member)
    s_old = sh(p_old)
    ce = (np.sign(s_old) == np.sign(prim.test_sharpe)) and (s_old > 0.5)
    print(f"(e) drop coins <120d old: TEST {s_old:+.3f} (same sign AND > 0.5) -> "
          f"{'PASS' if ce else 'FAIL'}   [members/day TEST "
          f"{b_old.member.loc[TEST[0]:].sum(axis=1).mean():.1f}]")

    passed = all([ca, cb, cc, cd, ce])
    print(f"\n==> 5-condition result: {'ALL PASS -> FORWARD-WATCH' if passed else 'FAIL -> KILL/NULL'}")

    # ---- DSR reference (not a promote gate; PREREG §6)
    from hlbot.backtest.deflated_sharpe import deflated_sharpe_ratio
    daily = list(pnl.loc[TEST[0]:].dropna())
    trials = [s / np.sqrt(365) for s in df["test_sharpe"].dropna()]
    for nt in (44, 312):
        d = deflated_sharpe_ratio(daily, trials, n_trials=nt)
        print(f"DSR reference (n_trials={nt}): dsr {d.dsr:.3f}  psr_vs_0 {d.psr_vs_zero:.3f}  "
              f"sr0(ann-equiv) {d.sr0*np.sqrt(365):.2f}")

    # ---- resid / mom context for the primary look
    print(f"resid_sharpe (mom7-neutralized, TEST) {prim.resid_sharpe:+.3f}; "
          f"corr_mom {prim.corr_mom:+.3f}; beta_mkt {prim.beta_mkt:+.3f}")
    print("\nDONE")


if __name__ == "__main__":
    main()
