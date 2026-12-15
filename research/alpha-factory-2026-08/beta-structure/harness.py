"""Alpha-factory researcher #5 — beta/correlation-structure family.

Factory-standard harness (see PREREG.txt). Writes results.csv incrementally.
Run: PYTHONPATH=. .venv/bin/python research/alpha-factory-2026-08/beta-structure/harness.py
"""
from __future__ import annotations

import json
import os
from glob import glob

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
KLINES = os.path.join(HERE, "../../opus5-sweep-2026-08/listing-drift/scratch/klines_1d")
RESULTS = os.path.join(HERE, "results.csv")
COST = 6.5e-4
TRAIN = ("2021-01-01", "2023-12-31")
TEST = ("2024-01-01", "2099-01-01")
TOP_N = 50


def load_panel():
    closes, qvols = {}, {}
    for f in sorted(glob(os.path.join(KLINES, "*.json"))):
        sym = os.path.basename(f)[:-5]
        rows = json.load(open(f))
        if len(rows) < 60:
            continue
        a = np.array(rows, dtype=float)
        # [ts, o, h, l, c, vol, qvol, trades] — real-trading rows only
        m = (a[:, 5] > 0) & (a[:, 7] > 0)
        if m.sum() < 60:
            continue
        idx = pd.to_datetime(a[m, 0], unit="ms")
        closes[sym] = pd.Series(a[m, 4], index=idx)
        qvols[sym] = pd.Series(a[m, 6], index=idx)
    close = pd.DataFrame(closes).sort_index()
    qvol = pd.DataFrame(qvols).sort_index()
    # daily calendar (crypto trades every day)
    close = close.asfreq("D")
    qvol = qvol.asfreq("D")
    return close, qvol


def build_base():
    close, qvol = load_panel()
    ret = close.pct_change(fill_method=None)
    # PIT universe: trailing 30d mean qvol, shifted 1 day, top-50 per day
    adv = qvol.rolling(30, min_periods=30).mean().shift(1)
    rank = adv.rank(axis=1, ascending=False)
    member = (rank <= TOP_N) & ret.notna()
    # EW market over members
    mkt = ret.where(member).mean(axis=1)
    return close, ret, member, mkt


def ls_returns(alpha: pd.DataFrame, ret: pd.DataFrame, member: pd.DataFrame,
               hold: int = 1, long_scale: pd.Series | None = None,
               short_scale: pd.Series | None = None):
    """Tercile L/S EW, dollar-neutral. alpha uses data through t; weights earn t+1."""
    a = alpha.where(member)
    r = a.rank(axis=1)
    n = r.max(axis=1)
    lo_cut = n / 3.0
    hi_cut = 2.0 * n / 3.0
    long_m = r.ge(hi_cut, axis=0)
    short_m = r.le(lo_cut, axis=0) & a.notna()
    nl = long_m.sum(axis=1).replace(0, np.nan)
    ns = short_m.sum(axis=1).replace(0, np.nan)
    w = long_m.div(nl, axis=0).fillna(0.0) - short_m.div(ns, axis=0).fillna(0.0)
    if long_scale is not None:
        w = w.where(w <= 0, w.mul(long_scale, axis=0))
        w = w.where(w >= 0, w.mul(short_scale, axis=0))
    if hold > 1:  # weekly variant: refresh weights every `hold` days
        keep = np.arange(len(w)) % hold == 0
        w = w.where(pd.Series(keep, index=w.index), np.nan).ffill().fillna(0.0)
    wl = w.shift(1).fillna(0.0)
    gross = (wl * ret).sum(axis=1)
    turnover = (wl - wl.shift(1).fillna(0.0)).abs().sum(axis=1)
    return gross - turnover * COST, turnover


def stats(pnl: pd.Series, lo: str, hi: str):
    p = pnl.loc[lo:hi].dropna()
    if len(p) < 50 or p.std() == 0:
        return dict(sharpe=np.nan, ann=np.nan, dd=np.nan)
    eq = (1 + p).cumprod()
    dd = (eq / eq.cummax() - 1).min()
    return dict(sharpe=p.mean() / p.std() * np.sqrt(365),
                ann=eq.iloc[-1] ** (365 / len(p)) - 1, dd=dd)


def record(row: dict):
    df = pd.DataFrame([row])
    df.to_csv(RESULTS, mode="a", header=not os.path.exists(RESULTS), index=False)
    print(("{name:22s} {direction:>4s} hold{hold} | TRAIN {tr_sharpe:+.2f} | TEST "
           "{te_sharpe:+.2f} ann {te_ann:+.1%} dd {te_dd:.1%} to {turn:.0f}x | "
           "b_mkt {beta_mkt:+.2f} c_mom {corr_mom:+.2f} | {verdict}").format(**row))


def evaluate(name, alpha, ret, member, mkt, mom_pnl, hold=1, ls=None, ss=None):
    for direction, sign in (("+", 1), ("-", -1)):
        pnl, to = ls_returns(alpha * sign, ret, member, hold=hold,
                             long_scale=ls, short_scale=ss)
        tr = stats(pnl, *TRAIN)
        te = stats(pnl, *TEST)
        te_p = pnl.loc[TEST[0]:TEST[1]]
        beta_mkt = te_p.cov(mkt.loc[TEST[0]:TEST[1]]) / mkt.loc[TEST[0]:TEST[1]].var()
        corr_mom = te_p.corr(mom_pnl.loc[TEST[0]:TEST[1]])
        ok = (te["sharpe"] >= 1.0 and np.sign(tr["sharpe"]) == np.sign(te["sharpe"])
              and abs(corr_mom) < 0.5 and abs(beta_mkt) < 0.3)
        record(dict(name=name, direction=direction, hold=hold,
                    tr_sharpe=round(tr["sharpe"], 3), te_sharpe=round(te["sharpe"], 3),
                    te_ann=round(te["ann"], 4), te_dd=round(te["dd"], 4),
                    turn=round(to.loc[TEST[0]:TEST[1]].mean() * 365, 1),
                    beta_mkt=round(beta_mkt, 3), corr_mom=round(corr_mom, 3),
                    verdict="PASS" if ok else "KILL"))


def main():
    if os.path.exists(RESULTS):
        os.remove(RESULTS)
    close, ret, member, mkt = build_base()
    print(f"panel: {ret.shape[1]} syms, {ret.shape[0]} days, "
          f"members/day~{member.sum(axis=1).loc['2024':].mean():.0f}")

    # momentum factor (harness benchmark)
    mom_alpha = close.pct_change(7, fill_method=None)
    mom_pnl, _ = ls_returns(mom_alpha, ret, member)

    # rolling beta/corr vs market
    W, MP = 60, 40
    mkt_v = mkt.rolling(W, min_periods=MP).var()
    cov60 = ret.rolling(W, min_periods=MP).cov(mkt)
    beta60 = cov60.div(mkt_v, axis=0)
    beta20 = ret.rolling(20, min_periods=15).cov(mkt).div(
        mkt.rolling(20, min_periods=15).var(), axis=0)
    btc = ret.get("BTCUSDT")
    corr_btc = ret.rolling(W, min_periods=MP).corr(btc)
    corr_mkt20 = ret.rolling(20, min_periods=15).corr(mkt)
    corr_inst = corr_mkt20.rolling(W, min_periods=MP).std()
    corr_mkt60 = ret.rolling(W, min_periods=MP).corr(mkt)
    idio = 1.0 - corr_mkt60 ** 2
    up = mkt > 0
    ret_up = ret.where(up, np.nan)
    ret_dn = ret.where(~up, np.nan)
    mkt_up = mkt.where(up, np.nan)
    mkt_dn = mkt.where(~up, np.nan)
    beta_up = ret_up.rolling(W, min_periods=15).cov(mkt_up).div(
        mkt_up.rolling(W, min_periods=15).var(), axis=0)
    beta_dn = ret_dn.rolling(W, min_periods=15).cov(mkt_dn).div(
        mkt_dn.rolling(W, min_periods=15).var(), axis=0)
    basym = beta_up - beta_dn

    evaluate("A1_beta60_BAB", beta60, ret, member, mkt, mom_pnl)
    # A1n beta-neutralized: scale legs by 1/mean leg beta (ex-ante beta ~0)
    a = beta60.where(member)
    r = a.rank(axis=1)
    n = r.max(axis=1)
    long_m = r.ge(2 * n / 3, axis=0)      # "+" dir = long HIGH beta
    short_m = r.le(n / 3, axis=0) & a.notna()
    mb_long = beta60.where(long_m).mean(axis=1).clip(lower=0.2)
    mb_short = beta60.where(short_m).mean(axis=1).clip(lower=0.2)
    evaluate("A1n_BAB_neutral", beta60, ret, member, mkt, mom_pnl,
             ls=1.0 / mb_long, ss=1.0 / mb_short)
    evaluate("A2_beta_migration", beta20 - beta60, ret, member, mkt, mom_pnl)
    evaluate("A3_corr_btc60", corr_btc, ret, member, mkt, mom_pnl)
    evaluate("A4_corr_instability", corr_inst, ret, member, mkt, mom_pnl)
    evaluate("A5_idio_share", idio, ret, member, mkt, mom_pnl)
    evaluate("A6_beta_asymmetry", basym, ret, member, mkt, mom_pnl)

    # weekly variant for best 2 by |TEST sharpe| (mechanical, from results so far)
    df = pd.read_csv(RESULTS)
    best = (df[df.hold == 1].reindex(df[df.hold == 1].te_sharpe.abs()
            .sort_values(ascending=False).index).drop_duplicates("name").head(2))
    pool = {"A1_beta60_BAB": beta60, "A1n_BAB_neutral": beta60,
            "A2_beta_migration": beta20 - beta60, "A3_corr_btc60": corr_btc,
            "A4_corr_instability": corr_inst, "A5_idio_share": idio,
            "A6_beta_asymmetry": basym}
    for _, b in best.iterrows():
        if b["name"] in pool:
            evaluate(b["name"] + "_w", pool[b["name"]], ret, member, mkt,
                     mom_pnl, hold=5)


if __name__ == "__main__":
    main()
