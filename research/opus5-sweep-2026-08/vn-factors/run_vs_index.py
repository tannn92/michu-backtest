"""Addendum: evaluate the same three factors against the INVESTABLE benchmark.

Why this file exists. PREREG.md made EW-UNIV (equal-weighted top-100 by trailing
turnover) the primary benchmark, on the reasoning that it nets out the size tilt and the
dividend gap. ``qa_benchmark.py`` then showed that this benchmark is itself carrying a
large NEGATIVE alpha: ranking VN names by recent turnover is an attention screen
(entrants have run +25 % over the prior 12 m and then return -6.5 % over the next 12 m),
so EW-UNIV compounds at about -2 %/yr while the cap-weighted VN-Index compounds at about
+7 %/yr. Any factor that merely tilts AWAY from high-attention names therefore books a
large fake "excess" against it.

So this addendum re-scores everything against the VN-Index, which is what the owner can
actually buy (E1VFVN30 / FUEVFVND ETFs). This is a POST-HOC TIGHTENING of the bar: it can
only turn a PASS into a FAIL, never the reverse, so it cannot manufacture a result.

Caveat that runs the SAME way (against the candidate, so it is safe):
VN-Index is a PRICE index while these portfolios compound dividend-adjusted prices. The
comparison therefore flatters the factor portfolios by roughly the market dividend yield
(~1.5-2 %/yr over the sample), and more than that for LOWVOL, whose names (utilities,
staples, large banks) yield above the market.

Run: .venv/bin/python research/opus5-sweep-2026-08/vn-factors/run_vs_index.py <scratch>
"""
from __future__ import annotations

import sys
from collections import Counter

import numpy as np
import pandas as pd

sys.path.insert(0, __file__.rsplit("/", 1)[0])
import vn_factors as vf                                            # noqa: E402
from run_factors import FR_NET, Study, _slice, factor_legs         # noqa: E402
from vn_sim import ANN, metrics, yearly_full                       # noqa: E402


def main() -> None:
    st = Study(sys.argv[1])
    uni0 = st.universe("M", vf.HIST_MOM)
    start = sorted(uni0)[0]
    _, cut, end = vf.split_dates(st.cal, start)
    print(f"TRAIN {start.date()}..{cut.date()}   TEST {cut.date()}..{end.date()}\n")

    store = {}
    for name in ("MOM", "REV", "LOWVOL"):
        uni, longs, _ = factor_legs(st, name)
        peq = st.run(longs, FR_NET)["equity"]
        ieq = vf.index_equity(st.p, max(peq.index[0], start), end)
        store[name] = (peq, ieq, longs)
        print(f"=== {name} vs VN-Index (net, all frictions) ===")
        for tag, a, b in (("TRAIN", start, cut), ("TEST", cut, end), ("FULL", start, end)):
            pm = metrics(_slice(peq, a, b))
            im = metrics(_slice(ieq, a, b))
            pr = _slice(peq, a, b).pct_change().dropna()
            ir = _slice(ieq, a, b).pct_change().dropna()
            j = pd.concat([pr.rename("p"), ir.rename("i")], axis=1).dropna()
            ex = j["p"] - j["i"]
            beta = j["p"].cov(j["i"]) / j["i"].var()
            te = ex.std() * np.sqrt(ANN)
            infr = (ex.mean() * ANN) / te if te > 0 else np.nan
            print(f"  {tag:<6} factor CAGR {pm['cagr']:+7.2%} Sh {pm['sharpe']:+5.2f} "
                  f"DD {pm['maxdd']:7.2%} | index CAGR {im['cagr']:+7.2%} "
                  f"Sh {im['sharpe']:+5.2f} DD {im['maxdd']:7.2%}")
            print(f"  {'':<6} EXCESS {pm['cagr'] - im['cagr']:+7.2%}/yr  "
                  f"dSharpe {pm['sharpe'] - im['sharpe']:+5.2f}  "
                  f"dMaxDD {pm['maxdd'] - im['maxdd']:+7.2%}  beta {beta:+.2f}  "
                  f"IR {infr:+.2f}  TE {te:.1%}")
        py = yearly_full(peq[peq.index >= start])
        iy = yearly_full(ieq)
        tab = pd.DataFrame({"factor": py, "VNIndex": iy})
        tab["excess"] = tab["factor"] - tab["VNIndex"]
        tr = tab[tab.index < cut.year]["excess"].dropna()
        te_ = tab[tab.index > cut.year]["excess"].dropna()
        print(f"  years beating the index: TRAIN {(tr > 0).sum()}/{len(tr)} "
              f"({(tr > 0).mean():.0%})   TEST {(te_ > 0).sum()}/{len(te_)} "
              f"({(te_ > 0).mean():.0%})")
        print(f"  {'*** SIGN FLIP across the split -> non-stationary, not an edge ***' if (tr.mean() > 0) != (te_.mean() > 0) else 'sign agreement across the split'}\n")

    # ---- LOWVOL specific: is it a factor, or is it 'hold a few big defensives'? ----
    print("=== LOWVOL composition: a factor, or a handful of names held forever? ===")
    longs = store["LOWVOL"][2]
    cnt = Counter(s for names in longs.values() for s in names)
    n_reb = len(longs)
    top = cnt.most_common(12)
    print(f"  {n_reb} rebalances, {len(cnt)} distinct names ever held, "
          f"{sum(cnt.values()) / n_reb:.0f} names per rebalance")
    print("  most-held names (share of rebalances present): " +
          ", ".join(f"{s} {c / n_reb:.0%}" for s, c in top))
    persist = sum(c for _, c in top) / sum(cnt.values())
    print(f"  the 12 most-held names account for {persist:.0%} of all holdings-slots")
    # name-level turnover of the long leg
    ds = sorted(longs)
    keep = [len(set(longs[ds[i]]) & set(longs[ds[i - 1]])) / len(longs[ds[i]])
            for i in range(1, len(ds))]
    print(f"  month-over-month membership overlap: {np.mean(keep):.0%} "
          f"(so ~{1 - np.mean(keep):.0%} of the book turns over each month)")

    # ---- how much of LOWVOL's edge is just low beta in a rising market? ----
    peq, ieq, _ = store["LOWVOL"]
    for tag, a, b in (("TRAIN", start, cut), ("TEST", cut, end)):
        pr = _slice(peq, a, b).pct_change().dropna()
        ir = _slice(ieq, a, b).pct_change().dropna()
        j = pd.concat([pr.rename("p"), ir.rename("i")], axis=1).dropna()
        beta = j["p"].cov(j["i"]) / j["i"].var()
        alpha = (j["p"].mean() - beta * j["i"].mean()) * ANN
        se = (j["p"] - beta * j["i"]).std() / np.sqrt(len(j)) * ANN
        print(f"  LOWVOL {tag}: beta {beta:+.2f}  CAPM alpha {alpha:+.2%}/yr  "
              f"t={alpha / se:+.2f}")
    print("\n  NOTE: the index is a PRICE index; these portfolios are dividend-adjusted."
          "\n  Roughly 1.5-2 %/yr of every 'excess' above is that gap, and MORE for LOWVOL"
          "\n  (utilities/staples/banks yield above the market). Correcting it makes every"
          "\n  number above WORSE for the factor, never better.")


if __name__ == "__main__":
    main()
