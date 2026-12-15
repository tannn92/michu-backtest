"""FUNDING-DYNAMICS family harness — implements PREREG.txt EXACTLY (frozen 2026-08-26).

Source: Binance fapi /fapi/v1/fundingRate fetched fresh 2021-01->now into scratch/
(as declared). Universe: coins in the listing-drift panel with real trading since
<=2021-06-30, top 70 by median trailing-30d dollar-vol over the full sample; PIT
top-50 by trailing-30d ADV among the covered coins at each rebalance (implemented by
subsetting the panel to the 70 covered symbols and running alpha_lib.build_base,
whose member = PIT top-50 ADV30 shift-1 + 60d history — canonical Tier-1 harness).

Run: PYTHONPATH=. .venv/bin/python research/alpha-factory-2026-08/funding-dynamics/harness.py
"""
import json
import os
import sys
import time
import urllib.request

sys.path.insert(0, "research/alpha-lab")
import numpy as np
import pandas as pd

import alpha_lib as al

FAM = "funding-dynamics"
FAM_DIR = "research/alpha-factory-2026-08/funding-dynamics"
SCRATCH = os.path.join(FAM_DIR, "scratch")
FUND_DIR = os.path.join(SCRATCH, "funding")
START_MS = 1609459200000  # 2021-01-01 UTC per PREREG
EPS = 1e-8

os.makedirs(FUND_DIR, exist_ok=True)


# ---------------------------------------------------------------- universe
def select_universe(panel):
    """PREREG: (a) in panel, (b) vol>0 since <=2021-06-30, (c) top 70 by median
    trailing-30d dollar-vol over the full sample."""
    close, qvol = panel["close"], panel["qvol"]
    listed_early = []
    for sym in close.columns:
        s = close[sym].dropna()
        if len(s) and s.index[0] <= pd.Timestamp("2021-06-30"):
            listed_early.append(sym)
    adv30 = qvol[listed_early].rolling(30, min_periods=30).mean()
    med = adv30.median()
    top70 = list(med.sort_values(ascending=False).head(70).index)
    return top70


# ---------------------------------------------------------------- funding fetch
def fetch_symbol(sym):
    """Paginated fetch of full funding history 2021-01->now; cached in scratch/."""
    path = os.path.join(FUND_DIR, sym + ".json")
    if os.path.exists(path):
        return json.load(open(path))
    rows, start = [], START_MS
    while True:
        url = ("https://fapi.binance.com/fapi/v1/fundingRate"
               f"?symbol={sym}&startTime={start}&limit=1000")
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                data = json.load(r)
        except Exception as e:  # HTTP error (bad symbol etc.) -> no data
            print(f"  {sym}: fetch error {e} (treating as no-data)")
            data = []
        if not isinstance(data, list):
            print(f"  {sym}: api message {data} (treating as no-data)")
            data = []
        rows += data
        if len(data) < 1000:
            break
        start = data[-1]["fundingTime"] + 1
        time.sleep(0.25)
    json.dump(rows, open(path, "w"))
    time.sleep(0.25)
    return rows


def build_funding_panel(syms, index):
    """Daily funding = sum of 8h settle events per UTC day (PREREG literal)."""
    cols, meta = {}, {}
    for sym in syms:
        rows = fetch_symbol(sym)
        if not rows:
            meta[sym] = None
            continue
        ts = pd.to_datetime([r["fundingTime"] for r in rows], unit="ms")
        rate = pd.Series([float(r["fundingRate"]) for r in rows], index=ts)
        daily = rate.groupby(rate.index.floor("D")).sum()
        cols[sym] = daily
        meta[sym] = (str(daily.index[0].date()), str(daily.index[-1].date()), len(rows))
    fdf = pd.DataFrame(cols).reindex(index)
    return fdf, meta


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


# ---------------------------------------------------------------- main
def main():
    print("=== FUNDING-DYNAMICS harness (PREREG frozen 2026-08-26) ===")
    panel = al.load_panel()
    top70 = select_universe(panel)
    print(f"universe: top-70 by median ADV30, listed<=2021-06-30: {len(top70)} syms")
    print("  ", " ".join(top70))

    # delisted disclosure: last real trading day well before panel end
    last = {s: panel["close"][s].dropna().index[-1] for s in top70}
    delisted = [s for s, d in last.items() if d < pd.Timestamp("2026-08-01")]
    print(f"delisted-in-sample among 70: {len(delisted)} -> {delisted}")

    # covered subset panel + canonical base (PIT top-50 among covered)
    panel_cov = {k: v[top70] for k, v in panel.items()}
    base = al.build_base(panel_cov)
    print(f"members/day: TRAIN ~{base.member.loc['2021':'2023'].sum(axis=1).mean():.0f}, "
          f"TEST ~{base.member.loc['2024':].sum(axis=1).mean():.0f}")

    print("fetching funding from fapi (cached in scratch/funding/) ...")
    f, meta = build_funding_panel(top70, base.ret.index)
    got = [s for s in top70 if meta[s]]
    print(f"funding coverage: {len(got)}/70 symbols with fapi history")
    rng_lo = min(meta[s][0] for s in got)
    rng_hi = max(meta[s][1] for s in got)
    print(f"funding date range across covered syms: {rng_lo} .. {rng_hi}")
    for s in top70:
        if not meta[s]:
            print(f"  NO-FUNDING: {s}")
    n_by_year = f.notna().sum(axis=1)
    print("funding syms available per year-end:",
          {int(y): int(v) for y, v in n_by_year.groupby(n_by_year.index.year).last().items()})

    # ------------------------------------------------------------ alphas (frozen list)
    m3, m7, m14 = al.ts_mean(f, 3), al.ts_mean(f, 7), al.ts_mean(f, 14)
    s14 = al.ts_std(f, 14)
    ret3 = panel_cov["close"].pct_change(3, fill_method=None)
    alphas = {
        "A1_fund_mom_3_14": m3 - m14,
        "A2_fund_vol_14": s14,
        "A3_fund_ret_disagree": np.sign(m3) * -np.sign(ret3.reindex(m3.index)),
        "A4_fund_selfpct_90": al.ts_rank(m3, 90),
        "A5_fund_reversal_speed": (m3 - m14).abs() / (s14 + EPS),
        "A6_fund_accel": (m3 - m7) - (m7 - m14),
    }

    rows = []
    for name, a in alphas.items():
        rows += al.evaluate(FAM, name, a, base)

    # weekly variant of best 2 — chosen on TRAIN net Sharpe (best direction per alpha)
    df = pd.DataFrame(rows, columns=al.RESULTS_COLUMNS)
    best_train = df.groupby("alpha")["train_sharpe"].max().sort_values(ascending=False)
    best2 = list(best_train.head(2).index)
    print(f"weekly variants (best 2 by TRAIN sharpe): {best2}")
    for name in best2:
        rows += al.evaluate(FAM, name + "_w", alphas[name], base, hold=7)

    df = pd.DataFrame(rows, columns=al.RESULTS_COLUMNS)
    al.write_results(rows, os.path.join(FAM_DIR, "results.csv"))
    print("\n=== RESULTS (all looks) ===")
    print(df.to_string(index=False))
    print(f"\nmultiplicity: {len(df)} looks "
          f"({len(alphas)} alphas x 2 dirs + {len(best2)} weekly x 2 dirs)")

    # diagnostics for TEST sharpe >= 0.8
    print("\n=== DIAGNOSTICS (TEST sharpe >= 0.8) ===")
    hot = df[df.test_sharpe >= 0.8]
    if hot.empty:
        print("none")
    for _, r in hot.iterrows():
        name = r["alpha"].removesuffix("_w")
        sign = 1 if r["direction"] == "+" else -1
        hold = int(r["hold"])
        pnl, _ = al.ls_returns(alphas[name] * sign, base, hold=hold)
        print(f"{r['alpha']} dir={r['direction']} hold={hold}: "
              f"per-year {per_year(pnl)}  crash-strip(top20) {crash_strip(pnl)}  "
              f"resid_sharpe {r['resid_sharpe']}")

    # mom7 benchmark context
    tr, te = al.stats(base.mom_pnl, *al.TRAIN), al.stats(base.mom_pnl, *al.TEST)
    print(f"\nmom7 benchmark on covered universe: TRAIN {tr['sharpe']:+.2f} "
          f"TEST {te['sharpe']:+.2f}")


if __name__ == "__main__":
    main()
