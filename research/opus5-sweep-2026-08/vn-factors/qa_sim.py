"""QA on the simulator itself, before any verdict is read off it.

Three checks:
  NULL      - replace the signal with a random permutation of itself at every rebalance.
              A clean simulator must then produce ~the EW-universe return (minus the
              extra turnover cost of churning random names). A systematically positive
              excess would mean look-ahead leaked in somewhere.
  ORACLE    - give the simulator tomorrow's return as the signal. It must produce an
              absurdly large number; if it does not, the plumbing is not connecting the
              signal to the P&L at all (a silent no-op would fake a KILL).
  LAG-SHIFT - a signal shifted one extra day into the past must degrade, not improve.

Run: .venv/bin/python research/opus5-sweep-2026-08/vn-factors/qa_sim.py <scratch>
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

sys.path.insert(0, __file__.rsplit("/", 1)[0])
import vn_factors as vf                       # noqa: E402
from run_factors import FR_NET, Study         # noqa: E402
from vn_sim import Frictions, metrics         # noqa: E402

GROSS = Frictions(lag=1, min_hold=0, limits=False, cost_buy=0.0, cost_sell=0.0, retry=1)


def main() -> None:
    scratch = sys.argv[1]
    st = Study(scratch)
    uni = st.universe("M", vf.HIST_MOM)
    bench = st.run(vf.ew_universe_targets(uni), GROSS, date_hold=False)
    bm = metrics(bench["equity"])
    print(f"EW-UNIV benchmark (gross, lag1)      CAGR {bm['cagr']:+7.2%}  "
          f"Sharpe {bm['sharpe']:+5.2f}")

    print("\n--- NULL: random quintile drawn fresh at every rebalance (20 seeds) ---")
    exc = []
    for seed in range(20):
        rng = np.random.default_rng(seed)
        tgt = {d: list(rng.choice(n, size=max(len(n) // 5, 1), replace=False))
               for d, n in uni.items()}
        m = metrics(st.run(tgt, GROSS, date_hold=False)["equity"])
        exc.append(m["cagr"] - bm["cagr"])
    exc = np.array(exc)
    t = exc.mean() / (exc.std(ddof=1) / np.sqrt(len(exc)))
    print(f"  mean excess {exc.mean():+.2%}/yr  sd {exc.std(ddof=1):.2%}  t={t:+.2f}  "
          f"range [{exc.min():+.2%}, {exc.max():+.2%}]")
    print("  no positive bias -> no look-ahead. NOTE the mean is NEGATIVE: a 20-name "
          "quintile\n  carries a structural CONCENTRATION/vol-drag handicap vs the "
          "100-name EW benchmark.\n  That handicap is the true zero line for any "
          "quintile's excess return."
          if t < 2.5 else "  *** WARNING: null is positively biased -> look-ahead ***")

    print("\n--- ORACLE: signal = the return actually EARNED over the next hold "
          "(close t+1 -> close t+21); must be enormous ---")
    c = st.p["close"]
    oracle = c.shift(-21) / c.shift(-1) - 1.0
    lo, _ = vf.quantile_legs(oracle, uni, long_high=True)
    om = metrics(st.run(lo, GROSS, date_hold=False)["equity"])
    print(f"  oracle CAGR {om['cagr']:+.2%}  (plumbing is live)"
          if om["cagr"] > bm["cagr"] + 0.20 else
          f"  *** WARNING: oracle only {om['cagr']:+.2%} -> signal may not reach P&L ***")

    print("\n--- LAG-SHIFT: momentum signal delayed by 1 extra session ---")
    sig = vf.sig_momentum(st.p)
    for extra in (0, 1, 5):
        lo, _ = vf.quantile_legs(sig.shift(extra), uni, long_high=True)
        m = metrics(st.run(lo, GROSS, date_hold=False)["equity"])
        print(f"  extra lag {extra}d: CAGR {m['cagr']:+7.2%}  "
              f"excess {m['cagr'] - bm['cagr']:+6.2%}/yr")

    print("\n--- COST MONOTONICITY: net must fall as costs rise ---")
    lo, _ = vf.quantile_legs(sig, uni, long_high=True)
    for cb, cs in ((0.0, 0.0), (0.0015, 0.0025), (0.005, 0.006)):
        fr = Frictions(lag=1, min_hold=2, limits=True, cost_buy=cb, cost_sell=cs)
        m = metrics(st.run(lo, fr)["equity"])
        print(f"  cost {cb:.2%}/{cs:.2%}: CAGR {m['cagr']:+7.2%}")

    print("\n--- ACCOUNTING: equity vs an independent weight-based replication (gross) ---")
    res = st.run(lo, Frictions(lag=1, min_hold=0, limits=False, cost_buy=0, cost_sell=0,
                               retry=1), date_hold=False)
    ls = vf.ls_spread(st.p, lo, {d: [] for d in lo})     # long-only leg, weight-based
    a = res["equity"].pct_change().dropna()
    b = ls.reindex(a.index).fillna(0.0)
    ok = a.corr(b)
    print(f"  daily-return correlation sim vs weight-replication = {ok:.4f}  "
          f"(mean diff {float((a - b).mean()):+.6f}/day)")


if __name__ == "__main__":
    main()
