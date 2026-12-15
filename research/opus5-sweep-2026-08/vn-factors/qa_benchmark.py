"""Is the EW-UNIV benchmark credible, or is it an artefact?

Every verdict in this study is measured against EW-UNIV (equal-weighted, top-100 by
trailing-60d median turnover). That benchmark comes out at roughly -2 %/yr over
2009-2026 while the cap-weighted VN-Index compounds at about +7 %/yr. A 9 pp/yr gap is
extreme enough that it has to be shown to be real before any factor verdict rests on it.

Checks:
  1. EW buy-and-hold of the 26 VN30-core names in data_store (an independent, obviously
     survivorship-BIASED, large-cap sample) -- if EW large caps also lag the index badly
     the panel is suspect; if they do fine, the gap is a small-cap/liquidity-screen story.
  2. Distribution of per-name total return over the sample (is the median VN stock a
     wealth destroyer?).
  3. Is "top-100 by turnover" an attention/pump screen? -> what did entrants do in the
     12 months BEFORE they entered, and in the 12 months after.
  4. EW-UNIV under a slower liquidity screen (12-month-lagged turnover rank) and under a
     size-style screen, to see how much of the damage is the screen's reactivity.
  5. Cap-weighting the same universe -> does it reproduce the VN-Index?
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

sys.path.insert(0, __file__.rsplit("/", 1)[0])
import vn_factors as vf                                   # noqa: E402
from run_factors import FR_NET, Study                     # noqa: E402
from vn_sim import Frictions, metrics                     # noqa: E402

GROSS = Frictions(lag=1, min_hold=0, limits=False, cost_buy=0.0, cost_sell=0.0, retry=1)
VN30 = ("ACB BID BVH CTG FPT GAS GVR HDB HPG MBB MSN MWG PLX POW SAB SSI STB TCB VCB "
        "VHM VIC VJC VND VNM VPB VRE").split()


def main() -> None:
    st = Study(sys.argv[1])
    c, cal = st.p["close"], st.cal
    uni = st.universe("M", vf.HIST_MOM)
    dates = sorted(uni)
    t0, t1 = dates[0], cal[-1]
    ix = st.p["index"]
    ix = ix[(ix.index >= t0) & (ix.index <= t1)]
    yrs = len(ix) / 252
    print(f"window {t0.date()} .. {t1.date()}  ({yrs:.1f} yr)")
    print(f"VN-Index (price index)             CAGR {(ix.iloc[-1] / ix.iloc[0]) ** (1 / yrs) - 1:+7.2%}")

    # 1 --- EW buy&hold of the VN30-core survivors -------------------------
    sub = c.loc[t0:t1, [s for s in VN30 if s in c.columns]]
    r = sub.pct_change().reindex(cal[(cal >= t0) & (cal <= t1)])
    ew = r.mean(axis=1, skipna=True).fillna(0.0)
    eq = (1 + ew).cumprod()
    print(f"EW buy&hold, 26 VN30-core survivors CAGR "
          f"{(eq.iloc[-1]) ** (1 / yrs) - 1:+7.2%}   (survivorship-BIASED by construction)")

    # 2 --- per-name total return distribution -----------------------------
    tot = {}
    for s in c.columns:
        v = c[s].loc[t0:t1].dropna()
        if len(v) < 252 * 3:
            continue
        n = len(v) / 252
        tot[s] = (v.iloc[-1] / v.iloc[0]) ** (1 / n) - 1
    tot = pd.Series(tot)
    print(f"\nper-name annualised return over its own life (n={len(tot)}): "
          f"median {tot.median():+.2%}  mean {tot.mean():+.2%}  "
          f"share negative {(tot < 0).mean():.0%}")
    print(f"  quartiles: {tot.quantile(.25):+.2%} / {tot.quantile(.50):+.2%} / "
          f"{tot.quantile(.75):+.2%}")

    # 3 --- is top-100-by-turnover an attention/pump screen? ---------------
    mom12 = c / c.shift(252) - 1
    fwd12 = c.shift(-252) / c - 1
    pre, post, allpre = [], [], []
    prev = set()
    for d in dates:
        cur = set(uni[d])
        new = cur - prev
        if new and d in mom12.index:
            pre.append(mom12.loc[d, list(new)].dropna().median())
            post.append(fwd12.loc[d, list(new)].dropna().median())
            allpre.append(mom12.loc[d, list(cur)].dropna().median())
        prev = cur
    print(f"\nuniverse ENTRANTS: median trailing-12m return AT ENTRY "
          f"{np.nanmedian(pre):+.1%}   vs incumbents {np.nanmedian(allpre):+.1%}")
    print(f"universe ENTRANTS: median FORWARD-12m return after entry "
          f"{np.nanmedian(post):+.1%}   <- the screen buys what just ran, then it mean-reverts"
          if np.nanmedian(post) < 0 else
          f"universe ENTRANTS: median FORWARD-12m return after entry {np.nanmedian(post):+.1%}")

    # 4 --- slower / alternative screens ------------------------------------
    print("\nEW benchmark under alternative universe screens (gross, lag1):")
    base = metrics(st.run(vf.ew_universe_targets(uni), GROSS, date_hold=False)["equity"])
    print(f"  top-100 by 60d turnover  (PRIMARY) CAGR {base['cagr']:+7.2%}  "
          f"vol {base['vol']:.1%}  Sharpe {base['sharpe']:+.2f}")
    slow_turn = st.p["turnover"].rolling(252, min_periods=200).median()
    elig = st.elig(vf.HIST_MOM)
    uni_slow = vf.universe_at(elig, slow_turn, dates)
    m = metrics(st.run(vf.ew_universe_targets(uni_slow), GROSS, date_hold=False)["equity"])
    print(f"  top-100 by 252d turnover           CAGR {m['cagr']:+7.2%}  "
          f"vol {m['vol']:.1%}  Sharpe {m['sharpe']:+.2f}")
    for n in (20, 50, 200):
        u = vf.universe_at(elig, st.medturn, dates, top_n=n)
        m = metrics(st.run(vf.ew_universe_targets(u), GROSS, date_hold=False)["equity"])
        print(f"  top-{n:<3} by 60d turnover           CAGR {m['cagr']:+7.2%}  "
              f"vol {m['vol']:.1%}  Sharpe {m['sharpe']:+.2f}")

    # 5 --- turnover-weighted (a crude cap proxy) ---------------------------
    print("\nsanity: does a size-tilted weighting of the SAME universe recover the index?")
    ret = st.p["ret"].fillna(0.0)
    pos = {d: i for i, d in enumerate(cal)}
    w = pd.DataFrame(0.0, index=cal, columns=c.columns)
    for j, d in enumerate(dates):
        a = pos[d] + 1
        b = pos[dates[j + 1]] + 1 if j + 1 < len(dates) else len(cal) - 1
        names = uni[d]
        tw = st.medturn.loc[d, names].clip(lower=0)
        tw = tw / tw.sum()
        if a < b:
            w.iloc[a:b, w.columns.get_indexer(names)] = tw.values
    pr = (w * ret).sum(axis=1)
    pr = pr[(pr.index >= t0) & (pr.index <= t1)]
    eq = (1 + pr).cumprod()
    print(f"  turnover-weighted top-100          CAGR {eq.iloc[-1] ** (1 / yrs) - 1:+7.2%}")
    ew_all = pd.DataFrame(0.0, index=cal, columns=c.columns)
    for j, d in enumerate(dates):
        a = pos[d] + 1
        b = pos[dates[j + 1]] + 1 if j + 1 < len(dates) else len(cal) - 1
        names = uni[d]
        if a < b:
            ew_all.iloc[a:b, ew_all.columns.get_indexer(names)] = 1.0 / len(names)
    pr2 = (ew_all * ret).sum(axis=1)
    pr2 = pr2[(pr2.index >= t0) & (pr2.index <= t1)]
    print(f"  equal-weighted top-100 (replicate) CAGR "
          f"{(1 + pr2).cumprod().iloc[-1] ** (1 / yrs) - 1:+7.2%}  "
          f"[arithmetic {pr2.mean() * 252:+.2%}, vol {pr2.std() * np.sqrt(252):.1%} "
          f"-> vol drag {pr2.mean() * 252 - ((1 + pr2).cumprod().iloc[-1] ** (1 / yrs) - 1):.2%}]")


if __name__ == "__main__":
    main()
