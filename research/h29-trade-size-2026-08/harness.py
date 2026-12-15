"""H29 AVG-TRADE-SIZE harness — implements PREREG.txt (frozen 2026-08-29, commit 4559835).

ats = qvol/trades (avg trade size, USD/day). Anti-outlier per PREREG: winsorize_xs k=3
applied to the DAILY ats cross-section BEFORE any ranking/aggregation (the only reading
under which "chống outlier" has effect — winsorizing a final signal just before a
pct-rank is a near-no-op since rank is monotone-invariant; a single tiny-trades day
would otherwise poison ts_mean for 20 days). All alpha expressions then use ats_w
(= clipped xs z-score of ats) exactly as written in PREREG.

Alphas (frozen): A1_ats_level, A2_ats_z60, A3_ats_delta20, A4_ats_ratio.
Control (not a candidate look): C1_size = xs_rank(ADV30, PIT-shifted, same as
build_base). Frozen rule: |mean daily xs-rank-corr(A1, C1)| > 0.8 on TEST
=> KILL-REDUNDANT-SIZE regardless of Sharpe.

Looks: 4 alphas x 2 dirs (hold=1) + best-2-by-TRAIN weekly (hold=5) x 2 dirs = 12.
DSR reference: n_trials = 12 + 182 (sweep-wide extra_trials).

Run: PYTHONPATH=. .venv/bin/python research/h29-trade-size-2026-08/harness.py
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "alpha-lab"))
import alpha_lib as al  # noqa: E402

FAM = "h29-trade-size"
FAM_DIR = os.path.dirname(os.path.abspath(__file__))


# ---------------------------------------------------------------- diagnostics
def per_year(pnl):
    p = pnl.loc[al.TEST[0]:].dropna()
    out = {}
    for y, g in p.groupby(p.index.year):
        out[int(y)] = round(g.mean() / g.std() * np.sqrt(365), 2) if g.std() > 0 else np.nan
    return out


def crash_strip(pnl, n=20):
    """TEST Sharpe after dropping the top-n pnl days (tail-dependence check)."""
    p = pnl.loc[al.TEST[0]:].dropna()
    keep = p.drop(p.nlargest(n).index)
    return round(keep.mean() / keep.std() * np.sqrt(365), 3) if keep.std() > 0 else np.nan


def xs_rank_corr(a: pd.DataFrame, b: pd.DataFrame, member: pd.DataFrame,
                 lo: str, hi: str) -> float:
    """Mean daily cross-sectional Spearman rank-corr between two signals on members."""
    am = a.where(member).loc[lo:hi]
    bm = b.where(member).loc[lo:hi]
    ra, rb = am.rank(axis=1), bm.rank(axis=1)
    both = ra.notna() & rb.notna()
    ra, rb = ra.where(both), rb.where(both)
    n = both.sum(axis=1)
    ca = ra.sub(ra.mean(axis=1), axis=0)
    cb = rb.sub(rb.mean(axis=1), axis=0)
    num = (ca * cb).sum(axis=1)
    den = np.sqrt((ca**2).sum(axis=1) * (cb**2).sum(axis=1))
    daily = (num / den)[n >= 10]
    return float(daily.mean())


# ---------------------------------------------------------------- main
def main():
    print("=== H29 AVG-TRADE-SIZE harness (PREREG frozen 2026-08-29) ===")
    panel = al.load_panel(fields=("close", "qvol", "trades"))
    close, qvol, trades = panel["close"], panel["qvol"], panel["trades"]
    print(f"panel loaded: {close.shape[1]} syms x {close.shape[0]} days")

    # ---------------- data-quality: trades column ----------------
    # load_panel already drops days with vol==0 or trades==0. Remaining "obviously
    # broken" = constant trade counts (nunique <= 2 over the coin's history).
    broken = []
    for sym in trades.columns:
        s = trades[sym].dropna()
        nu = s.nunique()
        if nu <= 2:
            broken.append((sym, len(s), nu))
    print(f"\n-- data-quality (trades) --")
    print(f"coins with constant/near-constant trades (nunique<=2): {len(broken)}")
    for sym, n, nu in broken:
        print(f"  BROKEN-TRADES excluded: {sym} n_days={n} nunique={nu}")
    if broken:
        drop = [s for s, _, _ in broken]
        for f in panel:
            panel[f] = panel[f].drop(columns=drop)
        close, qvol, trades = panel["close"], panel["qvol"], panel["trades"]

    base = al.build_base(panel)
    print(f"members/day: TRAIN ~{base.member.loc['2021':'2023'].sum(axis=1).mean():.0f}, "
          f"TEST ~{base.member.loc['2024':].sum(axis=1).mean():.0f}")

    ats = qvol / trades  # USD per trade, daily
    pooled = ats.where(base.member).stack().dropna()
    pooled_test = ats.where(base.member).loc[al.TEST[0]:].stack().dropna()
    print(f"ats distribution on member-days (USD/trade):")
    print(f"  full   : median {pooled.median():,.0f}  p10 {pooled.quantile(0.1):,.0f}  "
          f"p90 {pooled.quantile(0.9):,.0f}  (n={len(pooled):,})")
    print(f"  TEST   : median {pooled_test.median():,.0f}  p10 {pooled_test.quantile(0.1):,.0f}  "
          f"p90 {pooled_test.quantile(0.9):,.0f}  (n={len(pooled_test):,})")
    ex = pooled.nlargest(3)
    print(f"  largest member-day ats: "
          + "; ".join(f"{i[1]} {i[0].date()} {v:,.0f}" for i, v in ex.items()))

    # ---------------- alphas (frozen) ----------------
    ats_w = al.winsorize_xs(ats, 3.0)  # daily xs z clipped +-3, per PREREG
    alphas = {
        "A1_ats_level": al.ts_mean(ats_w, 20),
        "A2_ats_z60": al.ts_zscore(ats_w, 60),
        "A3_ats_delta20": al.delta(al.xs_rank(al.ts_mean(ats_w, 20)), 20),
        "A4_ats_ratio": al.ts_mean(ats_w, 5) / al.ts_mean(ats_w, 60),
    }

    rows = []
    for name, a in alphas.items():
        rows += al.evaluate(FAM, name, a, base)

    # weekly hold=5 for best-2 by TRAIN net Sharpe (best direction per alpha)
    df = pd.DataFrame(rows, columns=al.RESULTS_COLUMNS)
    best_train = df.groupby("alpha")["train_sharpe"].max().sort_values(ascending=False)
    best2 = list(best_train.head(2).index)
    print(f"\nweekly hold=5 variants (best 2 by TRAIN sharpe): {best2}")
    for name in best2:
        rows += al.evaluate(FAM, name + "_w5", alphas[name], base, hold=5)

    cand = pd.DataFrame(rows, columns=al.RESULTS_COLUMNS)  # 12 candidate looks

    # ---------------- C1_size control (not a candidate look) ----------------
    adv30 = qvol.rolling(30, min_periods=30).mean().shift(1)  # PIT, same as build_base
    c1 = al.xs_rank(adv30)
    ctrl_rows = al.evaluate(FAM, "C1_size_control", c1, base)
    rc = xs_rank_corr(alphas["A1_ats_level"], c1, base.member, *al.TEST)
    print(f"\n-- C1 size-redundancy control --")
    print(f"mean daily xs-rank-corr(A1_ats_level, C1_size) on TEST: {rc:+.3f}")
    redundant = abs(rc) > 0.8
    print(f"frozen rule |corr|>0.8 -> KILL-REDUNDANT-SIZE: "
          f"{'TRIGGERED' if redundant else 'not triggered'}")
    if redundant:
        cand.loc[cand.alpha.str.startswith("A1_ats_level"), "verdict"] = "KILL-REDUNDANT-SIZE"

    all_rows = pd.concat([cand, pd.DataFrame(ctrl_rows, columns=al.RESULTS_COLUMNS)],
                         ignore_index=True)
    al.write_results(all_rows.to_dict("records"), os.path.join(FAM_DIR, "results.csv"))
    print("\n=== RESULTS (12 candidate looks + 2 control rows) ===")
    print(all_rows.to_string(index=False))
    print(f"\nmultiplicity: {len(cand)} candidate looks "
          f"(4 alphas x 2 dirs + 2 weekly x 2 dirs); control not counted")

    # ---------------- deep-dive: TEST sharpe >= 0.8 ----------------
    print("\n=== DIAGNOSTICS (candidate TEST sharpe >= 0.8) ===")
    hot = cand[cand.test_sharpe >= 0.8]
    if hot.empty:
        print("none")
    btc_st = al.btc_state(close["BTCUSDT"]) if "BTCUSDT" in close else None
    for _, r in hot.iterrows():
        name = r["alpha"].removesuffix("_w5")
        sign = 1 if r["direction"] == "+" else -1
        hold = int(r["hold"])
        pnl, _ = al.ls_returns(alphas[name] * sign, base, hold=hold)
        pnl15, _ = al.ls_returns(alphas[name] * sign, base, hold=hold, cost=al.COST * 1.5)
        te15 = al.stats(pnl15, *al.TEST)["sharpe"]
        print(f"\n{r['alpha']} dir={r['direction']} hold={hold}: "
              f"TEST {r['test_sharpe']:+.2f}  resid {r['resid_sharpe']:+.2f}")
        print(f"  per-year {per_year(pnl)}")
        print(f"  crash-strip(top20) {crash_strip(pnl)}  cost x1.5 TEST {te15:+.3f}")
        print("  phase halving_band (full pnl):")
        print(al.phase_stats(pnl, al.halving_band(pnl.index)).to_string(index=False))
        if btc_st is not None:
            print("  phase btc_state (full pnl):")
            print(al.phase_stats(pnl, btc_st).to_string(index=False))

    # ---------------- DSR reference (n_trials = 12 + 182) ----------------
    top = cand.sort_values("test_sharpe", ascending=False).iloc[0]
    name = top["alpha"].removesuffix("_w5")
    sign = 1 if top["direction"] == "+" else -1
    pnl, _ = al.ls_returns(alphas[name] * sign, base, hold=int(top["hold"]))
    dsr = al.family_dsr(pnl, cand, extra_trials=182)
    print(f"\nDSR reference (best TEST look {top['alpha']} dir={top['direction']}, "
          f"n_trials={len(cand)}+182): {dsr}")

    tr, te = al.stats(base.mom_pnl, *al.TRAIN), al.stats(base.mom_pnl, *al.TEST)
    print(f"mom7 benchmark: TRAIN {tr['sharpe']:+.2f} TEST {te['sharpe']:+.2f}")


if __name__ == "__main__":
    main()
