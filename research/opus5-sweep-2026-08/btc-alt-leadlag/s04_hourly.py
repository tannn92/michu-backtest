"""Secondary: hourly / 12h-horizon check. Classic lead-lag, if it survives anywhere,
survives at intraday frequency. Same own-momentum control.

Usage: PYTHONPATH=. .venv/bin/python .../s04_hourly.py --block train|test|full
"""
from __future__ import annotations

import argparse
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, "./research/opus5-sweep-2026-08/btc-alt-leadlag")
import lib_leadlag as L  # noqa: E402
from s01_stat_facts import BLOCKS  # noqa: E402
from s02_strategy import make_pos, nw_t  # noqa: E402

MIN_BARS_1H = 720  # 30 days


def build_h():
    close, open_, vol = L.wide_panel("1h")
    close = close[close.index >= pd.Timestamp("2020-01-01", tz="UTC")]
    # hourly grid, forward-fill gaps at most 2 bars so a missing print is not a fake move
    full = pd.date_range(close.index.min(), close.index.max(), freq="1h", tz="UTC")
    close = close.reindex(full).ffill(limit=2)
    elig = (close.notna().astype(int).cumsum() >= MIN_BARS_1H)
    alts = [c for c in close.columns if c not in ("BTC", "ETH")]
    ret = close[alts].pct_change().where(elig[alts])
    w = L.equal_weights(ret)
    basket = (w * ret.fillna(0.0)).sum(axis=1)
    basket[w.sum(axis=1) == 0] = np.nan
    return dict(close=close, ret=ret, w=w, basket=basket,
                btc=close["BTC"].pct_change(), alts=alts,
                n_eff=w.gt(0).sum(axis=1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--block", default="full")
    args = ap.parse_args()
    lo, hi = BLOCKS[args.block]
    D = build_h()
    basket, btc = D["basket"], D["btc"]
    ANN_H = 24 * 365
    print(f"HOURLY  BLOCK={args.block} {lo}..{hi}  alts={len(D['alts'])}")
    sub_n = L.slice_dates(D["n_eff"], lo, hi)
    print(f"eligible names/hour: min={int(sub_n.min())} med={int(sub_n.median())} "
          f"max={int(sub_n.max())}   bars={len(sub_n)}")

    b_s = L.slice_dates(basket, lo, hi)
    t_s = L.slice_dates(btc, lo, hi).reindex(b_s.index)
    n = int(min(b_s.notna().sum(), t_s.notna().sum()))
    print("\nCCF (hourly)   lag h   corr(BTC_{t-l},ALT_t)   corr(ALT_{t-l},BTC_t) placebo")
    for l in list(range(0, 7)) + [8, 12, 24]:
        print(f"                {l:>4d}        {t_s.shift(l).corr(b_s):+8.4f}"
              f"              {b_s.shift(l).corr(t_s):+8.4f}")
    print(f"  (n={n}, 2-sigma band ~ +-{2/np.sqrt(n):.4f})")

    print("\nPREDICTIVE REGRESSIONS (own-momentum control), HAC lags=k+h")
    print(f"  {'k(h)':>5} {'h(h)':>5}  {'b_uni':>9} {'t':>6}  {'b_biv':>9} {'t':>6}"
          f"  {'c_own':>9} {'t':>6}  {'corr(B,M)':>9}")
    for k, h in [(1, 1), (3, 3), (6, 6), (12, 12), (24, 12), (24, 24)]:
        B = np.log(D["close"]["BTC"] / D["close"]["BTC"].shift(k))
        M = np.log1p(basket.fillna(0.0)).rolling(k).sum()
        fwd = (1.0 + basket.fillna(0.0)).rolling(h).apply(np.prod, raw=True).shift(-h) - 1.0
        fwd = fwd.where(basket.notna())
        df = L.slice_dates(pd.DataFrame({"y": fwd, "B": B, "M": M}).dropna(), lo, hi)
        if len(df) < 500:
            continue
        u = L.ols_hac(df["y"].values,
                      np.column_stack([np.ones(len(df)), df["B"].values]), lags=k + h)
        v = L.ols_hac(df["y"].values,
                      np.column_stack([np.ones(len(df)), df["B"].values, df["M"].values]),
                      lags=k + h)
        print(f"  {k:>5} {h:>5}  {u['beta'][1]:+9.4f} {u['t'][1]:+6.2f}  "
              f"{v['beta'][1]:+9.4f} {v['t'][1]:+6.2f}  {v['beta'][2]:+9.4f} "
              f"{v['t'][2]:+6.2f}  {df['B'].corr(df['M']):+9.4f}")

    print("\nSTRATEGY (long/flat EW alt basket, hourly bars) — gross vs net")
    ew = L.equal_weights(D["ret"])
    print(f"  {'k(h)':>5} {'h(h)':>5}  {'gross_Sh':>9} {'net_Sh':>8} {'gross_ann':>10}"
          f" {'net_ann':>9} {'turn/yr':>9} {'cost/yr':>8}")
    for k, h in [(1, 1), (6, 6), (12, 12), (24, 12)]:
        B = np.log(D["close"]["BTC"] / D["close"]["BTC"].shift(k))
        pos = make_pos(B, h, "LF", "sign")
        w = ew.mul(pos.reindex(ew.index), axis=0)
        g, nt, tu = L.apply_costs(w, D["ret"])
        gs, ns, ts = (L.slice_dates(x, lo, hi) for x in (g, nt, tu))
        shg = float(gs.mean() / gs.std() * np.sqrt(ANN_H)) if gs.std() > 0 else np.nan
        shn = float(ns.mean() / ns.std() * np.sqrt(ANN_H)) if ns.std() > 0 else np.nan
        print(f"  {k:>5} {h:>5}  {shg:+9.3f} {shn:+8.3f} {gs.mean()*ANN_H*100:+9.2f}%"
              f" {ns.mean()*ANN_H*100:+8.2f}% {ts.mean()*ANN_H:8.0f}x "
              f"{ts.mean()*L.COST_PER_SIDE*ANN_H*100:7.1f}%")
    bh_g, bh_n, bh_t = L.apply_costs(ew, D["ret"])
    bg = L.slice_dates(bh_g, lo, hi)
    print(f"  benchmark alt basket B&H: gross_Sh="
          f"{float(bg.mean()/bg.std()*np.sqrt(ANN_H)):+.3f} "
          f"ann={bg.mean()*ANN_H*100:+.2f}%")


if __name__ == "__main__":
    main()
