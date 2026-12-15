"""Robustness: is the null an artifact of equal-weighting 41 mostly-illiquid alts?

Re-runs the decisive T2/T3 regressions on a liquidity-screened basket (top-N alts by
trailing 30d dollar volume, PIT, reconstituted daily), plus the 2020 warmup block.

Usage: PYTHONPATH=. .venv/bin/python .../s06_liquidity.py
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

sys.path.insert(0, "./research/opus5-sweep-2026-08/btc-alt-leadlag")
import lib_leadlag as L  # noqa: E402
from s01_stat_facts import BLOCKS, build, logret_k  # noqa: E402
from s02_strategy import make_pos, run_cell  # noqa: E402


def liquid_weights(close, vol, ret, topn: int):
    dv = (close * vol).rolling(30).mean().shift(1)  # PIT: known at close t-1
    dv = dv.where(ret.notna().shift(1, fill_value=False))
    rk = dv.rank(axis=1, ascending=False)
    m = (rk <= topn).astype(float)
    return m.div(m.sum(axis=1).replace(0, np.nan), axis=0).fillna(0.0)


def table(basket, btc_close, lo, hi, label):
    rows = []
    for k in (1, 2, 3):
        B = logret_k(btc_close, k)
        M = np.log1p(basket.fillna(0.0)).rolling(k).sum()
        fwd = basket.shift(-1)
        df = L.slice_dates(pd.DataFrame({"y": fwd, "B": B, "M": M}).dropna(), lo, hi)
        if len(df) < 100:
            continue
        u = L.ols_hac(df["y"].values,
                      np.column_stack([np.ones(len(df)), df["B"].values]), lags=k + 1)
        v = L.ols_hac(df["y"].values,
                      np.column_stack([np.ones(len(df)), df["B"].values, df["M"].values]),
                      lags=k + 1)
        rows.append((k, u["beta"][1], u["t"][1], v["beta"][1], v["t"][1],
                     v["beta"][2], v["t"][2], len(df)))
    print(f"\n  {label}")
    print(f"    {'k':>2}  {'b_uni':>9} {'t':>6}  {'b_biv':>9} {'t':>6}  "
          f"{'c_own':>9} {'t':>6}  {'n':>5}")
    for r in rows:
        print(f"    {r[0]:>2}  {r[1]:+9.4f} {r[2]:+6.2f}  {r[3]:+9.4f} {r[4]:+6.2f}  "
              f"{r[5]:+9.4f} {r[6]:+6.2f}  {r[7]:>5}")


def main():
    close, open_, vol = L.wide_panel("1d")
    close = close[close.index >= pd.Timestamp("2020-01-01", tz="UTC")]
    vol = vol.reindex(close.index)
    D = build()
    ret = D["ret"]
    alts = D["alts"]
    btc_close = D["close"]["BTC"]

    print("ROBUSTNESS — liquidity-screened alt basket (h=1 forward, own-mom control)")
    for block in ("warmup", "train", "test"):
        lo, hi = BLOCKS[block]
        table(D["basket"], btc_close, lo, hi, f"[{block}] EW all-{len(alts)} alts")
        for topn in (10, 20):
            lw = liquid_weights(close[alts], vol[alts], ret, topn)
            bk = (lw * ret.fillna(0.0)).sum(axis=1)
            bk[lw.sum(axis=1) == 0] = np.nan
            table(bk, btc_close, lo, hi, f"[{block}] top-{topn} by 30d $volume")

    # strategy check on the liquid basket, primary cell
    print("\n\nPRIMARY CELL on the top-10 liquid basket (k=1,h=1,sign,LF)")
    lw = liquid_weights(close[alts], vol[alts], ret, 10)
    for block in ("train", "test"):
        lo, hi = BLOCKS[block]
        pos = make_pos(logret_k(btc_close, 1), 1, "LF", "sign")
        p, g, n = run_cell(D, lw, pos, lo, hi)
        pb, _, _ = run_cell(D, lw, pd.Series(1.0, index=ret.index), lo, hi)
        print(f"  [{block}] signal gross_Sh={p['gross_sharpe']:+.3f} "
              f"net_Sh={p['sharpe']:+.3f} net_CAGR={p['cagr']*100:+.2f}% "
              f"turn={p['turn_ann']:.0f}x  ||  always-long net_Sh={pb['sharpe']:+.3f} "
              f"CAGR={pb['cagr']*100:+.2f}%")


if __name__ == "__main__":
    main()
