"""Volume/liquidity alpha family — standard XS harness (see PREREG.txt, frozen first)."""
from __future__ import annotations

import glob
import json
import os

import numpy as np
import pandas as pd

SCRATCH = "research/opus5-sweep-2026-08/listing-drift/scratch/klines_1d"
OUT = "research/alpha-factory-2026-08/volume-liquidity"
COST = 6.5e-4
TRAIN = ("2021-01-01", "2023-12-31")
TEST = ("2024-01-01", "2026-08-25")


def load_panel():
    closes, qvols = {}, {}
    for f in sorted(glob.glob(f"{SCRATCH}/*.json")):
        sym = os.path.basename(f)[:-5]
        try:
            rows = json.load(open(f))
        except Exception:
            continue
        if not rows or len(rows) < 60:
            continue
        a = np.array(rows, dtype=object)
        ts = pd.to_datetime(a[:, 0].astype(np.int64), unit="ms")
        c = a[:, 4].astype(float)
        v = a[:, 5].astype(float)
        qv = a[:, 6].astype(float)
        m = v > 0  # real trading days only
        if m.sum() < 60:
            continue
        closes[sym] = pd.Series(c[m], index=ts[m])
        qvols[sym] = pd.Series(qv[m], index=ts[m])
    close = pd.DataFrame(closes).sort_index()
    qvol = pd.DataFrame(qvols).sort_index()
    # daily calendar; a coin absent that day stays NaN (no ffill across gaps > none needed)
    return close, qvol


def build(close, qvol):
    ret = close.pct_change()
    adv30 = qvol.rolling(30, min_periods=20).mean()
    elig = close.notna().rolling(60, min_periods=60).count() >= 60
    # PIT top-50 by ADV among eligible
    rank_adv = adv30.where(elig).rank(axis=1, ascending=False)
    univ = rank_adv <= 50

    v5 = qvol.rolling(5).mean()
    v60 = qvol.rolling(60).mean()
    vstd60 = qvol.rolling(60).std()
    vol_z = (v5 - v60) / vstd60
    ret5 = close.pct_change(5)

    alphas = {}
    alphas["A1a_volz"] = vol_z
    alphas["A1b_volz_neg"] = -vol_z
    alphas["A2_amihud"] = (ret.abs() / qvol.replace(0, np.nan)).rolling(20).mean()
    alphas["A3_turnover_trend"] = v5 / v60
    alphas["A4_divergence"] = np.sign(ret5) * vol_z
    r20 = adv30.rank(axis=1)
    alphas["A5_advrank_delta"] = r20 - r20.shift(20)
    hi = qvol.ge(qvol.rolling(20).quantile(0.9))
    alphas["A6_hivol_reversal"] = -(ret.where(hi).rolling(20, min_periods=2).mean())
    return ret, univ, alphas


def run_ls(sig, ret, univ, rebalance="D"):
    s = sig.where(univ)
    rk = s.rank(axis=1, pct=True)
    long = rk >= 2 / 3
    short = rk <= 1 / 3
    nl = long.sum(axis=1).replace(0, np.nan)
    ns = short.sum(axis=1).replace(0, np.nan)
    # long leg sums to +0.5, short leg to -0.5 => gross 1.0, net 0 (dollar-neutral)
    wl = long.astype(float).div(nl, axis=0) * 0.5
    ws = short.astype(float).div(ns, axis=0) * -0.5
    w = wl.add(ws, fill_value=0.0).fillna(0.0)
    if rebalance == "W":
        keep = pd.Series(w.index.dayofweek == 0, index=w.index)  # Monday rebalance
        w = w.where(keep, np.nan).ffill().fillna(0.0)
    pos = w.shift(1).fillna(0.0)  # earn next day
    gross = (pos * ret).sum(axis=1)
    turn = (w - w.shift(1)).abs().sum(axis=1).fillna(0.0)
    net = gross - turn * COST
    return net, turn


def metrics(net, turn, lo, hi):
    x = net.loc[lo:hi]
    t = turn.loc[lo:hi]
    sd = x.std()
    sh = float(x.mean() / sd * np.sqrt(365)) if sd > 0 else 0.0
    eq = (1 + x).cumprod()
    dd = float((eq / eq.cummax() - 1).min())
    ann = float(eq.iloc[-1] ** (365 / max(len(x), 1)) - 1)
    return sh, ann, dd, float(t.sum() / max(len(x), 1) * 365)


def main():
    close, qvol = load_panel()
    print(f"panel: {close.shape[1]} symbols, {close.shape[0]} days", flush=True)
    ret, univ, alphas = build(close, qvol)

    # aux factors
    mkt = ret.where(univ).mean(axis=1)
    mom7, _ = run_ls(close.pct_change(7), ret, univ)

    rows = []
    for name, sig in alphas.items():
        net, turn = run_ls(sig, ret, univ)
        tr = metrics(net, turn, *TRAIN)
        te = metrics(net, turn, *TEST)
        nt = net.loc[TEST[0]:TEST[1]]
        c_mom = float(np.corrcoef(nt.fillna(0), mom7.loc[TEST[0]:TEST[1]].fillna(0))[0, 1])
        mk = mkt.loc[TEST[0]:TEST[1]].fillna(0)
        beta = float(np.cov(nt.fillna(0), mk)[0, 1] / np.var(mk)) if np.var(mk) > 0 else 0.0
        ok = (te[0] >= 1.0 and np.sign(tr[0]) == np.sign(te[0])
              and abs(c_mom) < 0.5 and abs(beta) < 0.3)
        rows.append(dict(alpha=name, reb="D",
                         train_sharpe=round(tr[0], 2), train_ann=round(tr[1], 3),
                         test_sharpe=round(te[0], 2), test_ann=round(te[1], 3),
                         test_dd=round(te[2], 3), turn_yr=round(te[3], 1),
                         corr_mom=round(c_mom, 2), beta_mkt=round(beta, 2),
                         verdict="PASS" if ok else "KILL"))
        pd.DataFrame(rows).to_csv(f"{OUT}/results.csv", index=False)
        print(rows[-1], flush=True)

    # weekly variants for best-2 by TRAIN sharpe
    best2 = sorted(rows, key=lambda r: -r["train_sharpe"])[:2]
    for r0 in best2:
        sig = alphas[r0["alpha"]]
        net, turn = run_ls(sig, ret, univ, rebalance="W")
        tr = metrics(net, turn, *TRAIN)
        te = metrics(net, turn, *TEST)
        rows.append(dict(alpha=r0["alpha"], reb="W",
                         train_sharpe=round(tr[0], 2), train_ann=round(tr[1], 3),
                         test_sharpe=round(te[0], 2), test_ann=round(te[1], 3),
                         test_dd=round(te[2], 3), turn_yr=round(te[3], 1),
                         corr_mom=np.nan, beta_mkt=np.nan,
                         verdict="PASS" if te[0] >= 1.0 and np.sign(tr[0]) == np.sign(te[0]) else "KILL"))
        pd.DataFrame(rows).to_csv(f"{OUT}/results.csv", index=False)
        print(rows[-1], flush=True)


if __name__ == "__main__":
    main()
