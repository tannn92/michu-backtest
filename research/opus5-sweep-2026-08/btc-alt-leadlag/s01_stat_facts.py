"""T1-T5: the statistical facts, per PREREG.md §7.

Usage:  PYTHONPATH=. .venv/bin/python research/.../s01_stat_facts.py --block train
Blocks: warmup | train | test | full
"""
from __future__ import annotations

import argparse
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, "./research/opus5-sweep-2026-08/btc-alt-leadlag")
import lib_leadlag as L  # noqa: E402

BLOCKS = {
    "warmup": ("2020-01-01", "2020-12-31"),
    "train": L.TRAIN,
    "test": L.TEST,
    "full": ("2020-01-01", "2026-08-25"),
}


def build(include_eth: bool = False):
    close, open_, vol = L.wide_panel("1d")
    close = close[close.index >= pd.Timestamp("2020-01-01", tz="UTC")]
    open_ = open_.reindex(close.index)
    elig = L.eligibility(close)
    drop = ["BTC"] if include_eth else ["BTC", "ETH"]
    alts = [c for c in close.columns if c not in drop]
    ret = L.basket_returns(close[alts], elig[alts])
    w = L.equal_weights(ret)
    basket = (w * ret.fillna(0.0)).sum(axis=1)
    basket[w.sum(axis=1) == 0] = np.nan
    btc = close["BTC"].pct_change()
    n_eff = w.gt(0).sum(axis=1)
    return dict(
        close=close, open=open_, elig=elig, alts=alts, ret=ret, w=w,
        basket=basket, btc=btc, n_eff=n_eff,
    )


def logret_k(px: pd.Series, k: int) -> pd.Series:
    return np.log(px / px.shift(k))


def cum_k(r: pd.Series, k: int) -> pd.Series:
    """Trailing k-day cumulative log return of a return series."""
    return np.log1p(r.fillna(0.0)).rolling(k).sum()


def hdr(s):
    print("\n" + "=" * 78)
    print(s)
    print("=" * 78)


def reg_line(name, res, idx=1, extra=""):
    b, se, t, p = res["beta"][idx], res["se"][idx], res["t"][idx], res["p"][idx]
    print(
        f"  {name:<34s} b={b:+9.5f}  se={se:8.5f}  t={t:+6.2f}  p={p:6.4f}"
        f"  R2={res['r2']*100:6.3f}%  n={res['n']:5d} {extra}"
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--block", default="train")
    ap.add_argument("--eth", action="store_true", help="include ETH in the basket")
    args = ap.parse_args()
    lo, hi = BLOCKS[args.block]
    D = build(include_eth=args.eth)

    basket, btc = D["basket"], D["btc"]
    print(f"BLOCK={args.block}  {lo} .. {hi}   alts={len(D['alts'])}"
          f"  eth_in_basket={args.eth}")
    sub_n = L.slice_dates(D["n_eff"], lo, hi)
    print(f"eligible names per day: min={int(sub_n.min())} med={int(sub_n.median())} "
          f"max={int(sub_n.max())}")

    # ---------------------------------------------------------------- T1 CCF
    hdr("T1 — cross-correlation function (daily simple returns)")
    b_s = L.slice_dates(basket, lo, hi)
    t_s = L.slice_dates(btc, lo, hi).reindex(b_s.index)
    print("  lag l   corr(BTC_{t-l}, ALT_t)    corr(ALT_{t-l}, BTC_t)  [placebo]")
    for l in range(0, 6):
        c1 = t_s.shift(l).corr(b_s)
        c2 = b_s.shift(l).corr(t_s)
        print(f"   {l:>2d}          {c1:+7.4f}                  {c2:+7.4f}")
    n = int(min(b_s.notna().sum(), t_s.notna().sum()))
    print(f"  (n={n}, 2-sigma band on a corr ~ +-{2/np.sqrt(n):.4f})")

    # ---------------------------------------------------------------- T2/T3
    for k in (1, 2, 3):
        for h in (1, 2, 3):
            B = logret_k(D["close"]["BTC"], k)
            M = cum_k(basket, k)
            # forward h-day basket return (simple, compounded)
            fwd = (1.0 + basket.fillna(0.0)).rolling(h).apply(np.prod, raw=True).shift(-h) - 1.0
            fwd = fwd.where(basket.notna())
            df = pd.DataFrame({"y": fwd, "B": B, "M": M}).dropna()
            df = L.slice_dates(df, lo, hi)
            if len(df) < 100:
                continue
            hdr(f"T2/T3 — k={k}d BTC lag, h={h}d forward ALT basket return")
            print(f"  corr(B_k, M_k) = {df['B'].corr(df['M']):+.4f}   "
                  f"(collinearity of BTC lag vs basket own momentum)")
            X1 = np.column_stack([np.ones(len(df)), df["B"].values])
            r1 = L.ols_hac(df["y"].values, X1, lags=k + h)
            reg_line("T2 univariate  y ~ B_btc", r1, 1)

            X0 = np.column_stack([np.ones(len(df)), df["M"].values])
            r0 = L.ols_hac(df["y"].values, X0, lags=k + h)
            reg_line("     univariate  y ~ M_own", r0, 1)

            X2 = np.column_stack([np.ones(len(df)), df["B"].values, df["M"].values])
            r2 = L.ols_hac(df["y"].values, X2, lags=k + h)
            reg_line("T3 bivariate   y ~ B_btc (+M)", r2, 1)
            reg_line("T3 bivariate   y ~ M_own (+B)", r2, 2)

            # T3b: does BTC's lag predict the ALT-minus-BTC spread? (pure lead-lag)
            btc_fwd = (1.0 + btc.fillna(0.0)).rolling(h).apply(np.prod, raw=True).shift(-h) - 1.0
            sp = pd.DataFrame({"y": fwd - btc_fwd, "B": B}).dropna()
            sp = L.slice_dates(sp, lo, hi)
            Xs = np.column_stack([np.ones(len(sp)), sp["B"].values])
            rs = L.ols_hac(sp["y"].values, Xs, lags=k + h)
            reg_line("T3b spread (ALT-BTC) ~ B_btc", rs, 1)

    # ---------------------------------------------------------------- T4
    hdr("T4 — factor vs idiosyncratic decomposition (k=1, h=1)")
    k = h = 1
    B = logret_k(D["close"]["BTC"], k)
    fwd = basket.shift(-1)
    btc_fwd = btc.shift(-1)
    # (a) is BTC merely autocorrelated?
    dfa = L.slice_dates(pd.DataFrame({"y": btc_fwd, "B": B}).dropna(), lo, hi)
    ra = L.ols_hac(dfa["y"].values,
                   np.column_stack([np.ones(len(dfa)), dfa["B"].values]), lags=2)
    reg_line("T4a  BTC_{t+1} ~ B_btc  (plain BTC TSMOM)", ra, 1)

    # (b1) full-block beta orthogonalization
    dfb = L.slice_dates(pd.DataFrame({"a": basket, "b": btc}).dropna(), lo, hi)
    beta_fs = float(np.polyfit(dfb["b"].values, dfb["a"].values, 1)[0])
    eps = basket - beta_fs * btc
    dfc = L.slice_dates(pd.DataFrame({"y": eps.shift(-1), "B": B}).dropna(), lo, hi)
    rb = L.ols_hac(dfc["y"].values,
                   np.column_stack([np.ones(len(dfc)), dfc["B"].values]), lags=2)
    reg_line(f"T4b1 eps_{{t+1}} ~ B_btc (beta_fs={beta_fs:.3f})", rb, 1)

    # (b2) PIT rolling 90d beta
    cov = basket.rolling(90).cov(btc)
    var = btc.rolling(90).var()
    beta_r = (cov / var).shift(1)
    eps_r = basket - beta_r * btc
    dfd = L.slice_dates(pd.DataFrame({"y": eps_r.shift(-1), "B": B}).dropna(), lo, hi)
    rc = L.ols_hac(dfd["y"].values,
                   np.column_stack([np.ones(len(dfd)), dfd["B"].values]), lags=2)
    reg_line("T4b2 eps_{t+1} ~ B_btc (rolling 90d beta, PIT)", rc, 1)
    print(f"       rolling beta: mean={L.slice_dates(beta_r, lo, hi).mean():.3f} "
          f"med={L.slice_dates(beta_r, lo, hi).median():.3f}")

    # ---------------------------------------------------------------- panel
    hdr("PANEL — r_{i,t+1} ~ B_btc (+ own mom), Driscoll-Kraay SEs (k=1,h=1)")
    ret = D["ret"]
    own = np.log1p(ret.fillna(0.0)).rolling(1).sum().where(ret.notna())
    y = ret.shift(-1)
    idx = ret.index
    mask_dates = (idx >= pd.Timestamp(lo, tz="UTC")) & (idx <= pd.Timestamp(hi, tz="UTC"))
    ys, os_, Bs, gs = [], [], [], []
    Bv = B.reindex(idx)
    for j, dt in enumerate(idx):
        if not mask_dates[j]:
            continue
        yy = y.iloc[j].values
        oo = own.iloc[j].values
        ok = np.isfinite(yy) & np.isfinite(oo) & np.isfinite([Bv.iloc[j]] * len(yy))
        if ok.sum() == 0:
            continue
        ys.append(yy[ok]); os_.append(oo[ok])
        Bs.append(np.full(ok.sum(), Bv.iloc[j])); gs.append(np.full(ok.sum(), j))
    yv = np.concatenate(ys); ov = np.concatenate(os_)
    bv = np.concatenate(Bs); gv = np.concatenate(gs)
    Xp1 = np.column_stack([np.ones(len(yv)), bv])
    rp1 = L.ols_driscoll_kraay(yv, Xp1, gv, lags=2)
    reg_line("panel univariate  r_i ~ B_btc", rp1, 1, extra=f"T={rp1['T']}")
    Xp2 = np.column_stack([np.ones(len(yv)), bv, ov])
    rp2 = L.ols_driscoll_kraay(yv, Xp2, gv, lags=2)
    reg_line("panel bivariate   r_i ~ B_btc (+own)", rp2, 1, extra=f"T={rp2['T']}")
    reg_line("panel bivariate   r_i ~ own (+B)", rp2, 2)

    # ---------------------------------------------------------------- T5
    hdr("T5 — per-year stability of the bivariate BTC coefficient (k=1,h=1)")
    B = logret_k(D["close"]["BTC"], 1)
    M = cum_k(basket, 1)
    dfy = pd.DataFrame({"y": basket.shift(-1), "B": B, "M": M}).dropna()
    print(f"  {'year':<6} {'n':>4}  {'b_uni':>9} {'t':>6}   {'b_biv':>9} {'t':>6}"
          f"   {'c_own':>9} {'t':>6}")
    for yr, g in dfy.groupby(dfy.index.year):
        if len(g) < 60:
            continue
        u = L.ols_hac(g["y"].values, np.column_stack([np.ones(len(g)), g["B"].values]), lags=2)
        v = L.ols_hac(g["y"].values,
                      np.column_stack([np.ones(len(g)), g["B"].values, g["M"].values]), lags=2)
        print(f"  {yr:<6} {len(g):>4}  {u['beta'][1]:+9.4f} {u['t'][1]:+6.2f}   "
              f"{v['beta'][1]:+9.4f} {v['t'][1]:+6.2f}   "
              f"{v['beta'][2]:+9.4f} {v['t'][2]:+6.2f}")


if __name__ == "__main__":
    main()
