"""Power / positive control.

A KILL is only honest if the design COULD have seen a tradeable edge. We plant a
synthetic predictor with a known correlation rho to tomorrow's alt-basket return and
map, in THIS sample with THESE costs:

    rho  ->  regression t-stat we would have observed  ->  net Sharpe of the strategy

Reading off the t-stat that corresponds to net Sharpe 0.5 (the PREREG TEST bar) tells
us the minimum detectable effect. It also proves the pipeline reacts to real
predictability (positive control), so the null results are not a broken harness.

Usage: PYTHONPATH=. .venv/bin/python .../s05_power.py --block train
"""
from __future__ import annotations

import argparse
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, "./research/opus5-sweep-2026-08/btc-alt-leadlag")
import lib_leadlag as L  # noqa: E402
from s01_stat_facts import BLOCKS, build, logret_k  # noqa: E402
from s02_strategy import make_pos, run_cell  # noqa: E402

RNG = np.random.default_rng(11235)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--block", default="train")
    ap.add_argument("--reps", type=int, default=40)
    args = ap.parse_args()
    lo, hi = BLOCKS[args.block]
    D = build()
    ew = L.equal_weights(D["ret"])
    basket = D["basket"]
    idx = D["ret"].index

    fwd = basket.shift(-1)
    M = np.log1p(basket.fillna(0.0))  # own 1d momentum
    valid = fwd.notna() & basket.notna()
    z = ((fwd - fwd[valid].mean()) / fwd[valid].std()).where(valid)

    print(f"POWER / POSITIVE CONTROL   block={args.block}  {lo}..{hi}   reps={args.reps}")
    p_bench, _, _ = run_cell(D, ew, pd.Series(1.0, index=idx), lo, hi)
    print(f"  alt basket always-long: net_Sh={p_bench['sharpe']:+.3f} "
          f"ann_vol={p_bench['vol']*100:.1f}% MaxDD={p_bench['maxdd']*100:.1f}%")
    print(f"\n  {'rho':>6} {'t_uni':>8} {'t_biv':>8} {'R2%':>7} {'gross_Sh':>9}"
          f" {'net_Sh':>8} {'net_CAGR':>9} {'hitrate':>8}")

    for rho in (0.0, 0.02, 0.04, 0.06, 0.08, 0.12, 0.20, 0.30):
        ts_u, ts_b, r2s, shg, shn, cg, hr = [], [], [], [], [], [], []
        for _ in range(args.reps):
            noise = pd.Series(RNG.standard_normal(len(idx)), index=idx)
            P = (rho * z + np.sqrt(max(1 - rho**2, 0.0)) * noise).where(valid)
            df = L.slice_dates(pd.DataFrame({"y": fwd, "P": P, "M": M}).dropna(), lo, hi)
            u = L.ols_hac(df["y"].values,
                          np.column_stack([np.ones(len(df)), df["P"].values]), lags=2)
            b = L.ols_hac(df["y"].values,
                          np.column_stack([np.ones(len(df)), df["P"].values,
                                           df["M"].values]), lags=2)
            ts_u.append(u["t"][1]); ts_b.append(b["t"][1]); r2s.append(u["r2"] * 100)
            # strategy: same machinery as the real signal (k=1,h=1,sign,LF,EW)
            pos = make_pos(P, 1, "LF", "sign")
            p, g, n = run_cell(D, ew, pos, lo, hi)
            shg.append(p["gross_sharpe"]); shn.append(p["sharpe"]); cg.append(p["cagr"])
            sig = np.sign(P.shift(1))
            hit = L.slice_dates(((sig > 0) == (basket > 0)).where(sig.notna() & basket.notna()).dropna(), lo, hi)
            hr.append(float(hit.mean()))
        print(f"  {rho:6.2f} {np.mean(ts_u):+8.2f} {np.mean(ts_b):+8.2f} "
              f"{np.mean(r2s):7.3f} {np.mean(shg):+9.3f} {np.mean(shn):+8.3f} "
              f"{np.mean(cg)*100:+8.2f}% {np.mean(hr)*100:7.2f}%")

    # ---- where the real BTC signal sits
    print("\n  REAL BTC-lag signal for comparison (k=1,h=1,sign,LF,EW):")
    B = logret_k(D["close"]["BTC"], 1)
    df = L.slice_dates(pd.DataFrame({"y": fwd, "P": B, "M": M}).dropna(), lo, hi)
    u = L.ols_hac(df["y"].values, np.column_stack([np.ones(len(df)), df["P"].values]), lags=2)
    b = L.ols_hac(df["y"].values,
                  np.column_stack([np.ones(len(df)), df["P"].values, df["M"].values]), lags=2)
    pos = make_pos(B, 1, "LF", "sign")
    p, g, n = run_cell(D, ew, pos, lo, hi)
    corr = df["y"].corr(df["P"])
    sig = np.sign(B.shift(1))
    hit = L.slice_dates(((sig > 0) == (basket > 0)).where(sig.notna() & basket.notna()).dropna(), lo, hi)
    print(f"  {corr:6.3f} {u['t'][1]:+8.2f} {b['t'][1]:+8.2f} {u['r2']*100:7.3f} "
          f"{p['gross_sharpe']:+9.3f} {p['sharpe']:+8.3f} {p['cagr']*100:+8.2f}% "
          f"{float(hit.mean())*100:7.2f}%   <-- observed (rho column = actual corr)")


if __name__ == "__main__":
    main()
