"""Path/drawdown-shape XS alphas — factory-standard harness (see PREREG.txt)."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]  # research/
KL = ROOT / "opus5-sweep-2026-08/listing-drift/scratch/klines_1d"
OUT = Path(__file__).parent
COST = 6.5e-4
TRAIN = ("2021-01-01", "2023-12-31")
TEST = ("2024-01-01", "2026-08-25")


def load_panel():
    closes, qvols = {}, {}
    for f in sorted(KL.glob("*.json")):
        rows = json.loads(f.read_text())
        if len(rows) < 100:
            continue
        a = np.array(rows, dtype=float)
        m = a[:, 6] > 0  # quote_vol > 0 (real trading)
        if m.sum() < 100:
            continue
        idx = pd.to_datetime(a[m, 0], unit="ms")
        sym = f.stem
        closes[sym] = pd.Series(a[m, 4], index=idx)
        qvols[sym] = pd.Series(a[m, 6], index=idx)
    c = pd.DataFrame(closes).sort_index()
    v = pd.DataFrame(qvols).reindex(c.index)
    # dedup possible duplicate timestamps
    c = c[~c.index.duplicated()]
    v = v[~v.index.duplicated()]
    return c, v


def build_universe(c: pd.DataFrame, v: pd.DataFrame) -> pd.DataFrame:
    adv = v.rolling(30, min_periods=20).mean()
    hist = c.notna().rolling(100, min_periods=1).sum()  # days of history
    elig = (hist >= 100) & v.notna() & (v > 0) & adv.notna()
    rank = adv.where(elig).rank(axis=1, ascending=False)
    return rank <= 50  # bool universe mask per day


def alphas(c: pd.DataFrame) -> dict[str, pd.DataFrame]:
    ret1 = c.pct_change()
    hi90 = c.rolling(90, min_periods=90).max()
    a1 = c / hi90
    # days since 90d-high close
    is_high = c >= hi90 - 1e-12
    def days_since(col: pd.Series) -> pd.Series:
        idx = np.arange(len(col))
        last = np.where(col.values, idx, np.nan)
        last = pd.Series(last, index=col.index).ffill()
        return pd.Series(idx, index=col.index) - last
    a2 = -is_high.apply(days_since)
    ret10 = c.pct_change(10)
    depth = (c / hi90 - 1).abs().clip(lower=0.01)
    a3 = ret10 / depth
    ret30 = c.pct_change(30)
    absret_sum = ret1.abs().rolling(30, min_periods=30).sum()
    a4 = np.sign(ret30) * ret30.abs() / absret_sum.replace(0, np.nan)
    under = (c < hi90 - 1e-12).astype(float)
    a5 = -under.rolling(90, min_periods=90).mean()
    hi30 = c.rolling(30, min_periods=30).max()
    fresh30 = (c >= hi30 - 1e-12).astype(float)
    a6 = fresh30.rolling(30, min_periods=30).sum()
    return {"A1_prox_high90": a1, "A2_freshness": a2, "A3_recovery": a3,
            "A4_smooth_trend": a4, "A5_neg_tuw": a5, "A6_newhigh_freq": a6}


def weights_from_signal(sig: pd.DataFrame, uni: pd.DataFrame,
                        rebal_weekly: bool = False) -> pd.DataFrame:
    s = sig.where(uni)
    r = s.rank(axis=1, pct=True)
    long = (r >= 2 / 3).astype(float)
    short = (r <= 1 / 3).astype(float)
    w = long.div(long.sum(axis=1), axis=0).fillna(0) - short.div(
        short.sum(axis=1), axis=0).fillna(0)
    if rebal_weekly:
        keep = pd.Series(False, index=w.index)
        keep[::5] = True
        w = w.where(keep).ffill().fillna(0)
    return w


def run(w: pd.DataFrame, ret1: pd.DataFrame, mkt: pd.Series):
    pnl_gross = (w.shift(1) * ret1).sum(axis=1)
    turn = (w - w.shift(1)).abs().sum(axis=1)
    pnl = pnl_gross - turn.shift(0) * COST
    out = {}
    for name, (a, b) in (("TRAIN", TRAIN), ("TEST", TEST)):
        p = pnl.loc[a:b].dropna()
        sd = p.std()
        eq = (1 + p).cumprod()
        dd = (eq / eq.cummax() - 1).min() if len(eq) else np.nan
        beta = np.polyfit(mkt.loc[a:b].reindex(p.index).fillna(0), p, 1)[0] if len(p) > 50 else np.nan
        out[name] = dict(
            sharpe=float(p.mean() / sd * np.sqrt(365)) if sd > 0 else 0.0,
            ann=float(p.mean() * 365), maxdd=float(dd),
            turn_yr=float(turn.loc[a:b].mean() * 365), beta=float(beta))
    return out


def main():
    print("loading panel…", flush=True)
    c, v = load_panel()
    print(f"panel: {c.shape[1]} syms x {c.shape[0]} days", flush=True)
    uni = build_universe(c, v)
    ret1 = c.pct_change()
    mkt = ret1.where(uni).mean(axis=1)  # EW market of the PIT universe
    mom7 = c.pct_change(7)
    mom30 = c.pct_change(30)
    sigs = alphas(c)
    rows = []
    weights_cache = {}
    for name, sig in sigs.items():
        w = weights_from_signal(sig, uni)
        weights_cache[name] = (sig, w)
        res = run(w, ret1, mkt)
        # TEST-period mean daily XS rank-corr with mom7
        a, b = TEST
        rc = []
        for d in sig.loc[a:b].index[::5]:
            s1 = sig.loc[d].where(uni.loc[d]).rank()
            s2 = mom7.loc[d].where(uni.loc[d]).rank()
            ok = s1.notna() & s2.notna()
            if ok.sum() > 20:
                rc.append(np.corrcoef(s1[ok], s2[ok])[0, 1])
        cmom = float(np.nanmean(rc)) if rc else np.nan
        rows.append(dict(alpha=name, corr_mom7=cmom,
                         **{f"train_{k}": v for k, v in res["TRAIN"].items()},
                         **{f"test_{k}": v for k, v in res["TEST"].items()}))
        r = rows[-1]
        print(f"{name:16s} TRAIN Sh {r['train_sharpe']:+.2f}  TEST Sh {r['test_sharpe']:+.2f} "
              f"ann {r['test_ann']:+.1%} dd {r['test_maxdd']:.1%} turn {r['test_turn_yr']:.0f}x "
              f"corr_mom7 {cmom:+.2f} beta {r['test_beta']:+.2f}", flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "results.csv", index=False)

    # best 2 by TEST sharpe → weekly variant + momentum-neutral double-sort
    best = df.sort_values("test_sharpe", ascending=False).head(2)["alpha"].tolist()
    print("\nbest-2 controls:", best, flush=True)
    for name in best:
        sig, _ = weights_cache[name]
        wk = run(weights_from_signal(sig, uni, rebal_weekly=True), ret1, mkt)
        print(f"{name} WEEKLY: TRAIN Sh {wk['TRAIN']['sharpe']:+.2f}  "
              f"TEST Sh {wk['TEST']['sharpe']:+.2f} ann {wk['TEST']['ann']:+.1%} "
              f"turn {wk['TEST']['turn_yr']:.0f}x", flush=True)
        # momentum-neutral: 3 mom7 buckets, alpha tercile L/S within each
        mr = mom7.where(uni).rank(axis=1, pct=True)
        wn = pd.DataFrame(0.0, index=sig.index, columns=sig.columns)
        for lo, hi in ((0, 1 / 3), (1 / 3, 2 / 3), (2 / 3, 1.01)):
            bucket = (mr > lo) & (mr <= hi)
            wn = wn + weights_from_signal(sig.where(bucket), uni & bucket) / 3
        neu = run(wn, ret1, mkt)
        print(f"{name} MOM-NEUTRAL: TRAIN Sh {neu['TRAIN']['sharpe']:+.2f}  "
              f"TEST Sh {neu['TEST']['sharpe']:+.2f} ann {neu['TEST']['ann']:+.1%}",
              flush=True)


if __name__ == "__main__":
    main()
