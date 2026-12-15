"""H01 — adjudication of the two un-gated weekly winners (A1_clv10_wk, A6_nearhigh_wk).

Per frozen PREREG.txt pass-bar. Adds the G2 battery (ARCHITECTURE.md §E) that the
original run left blank: mom-corr/beta for weekly rows, rebalance-phase sweep
(free parameter, lesson from session-structure), resid-sharpe, cost x1.5,
+1d execution delay, per-year, crash-strip, universe top-30/80, DSR (G3).
Run: PYTHONPATH=. .venv/bin/python research/alpha-factory-2026-08/ohlc-geometry/adjudicate_h01.py
"""
import sys
import os

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ohlc_alphas as oh  # noqa: E402  (module-level run reproduces results.csv deterministically)

from hlbot.backtest.deflated_sharpe import deflated_sharpe_ratio  # noqa: E402

TRAIN, TEST = oh.TRAIN, oh.TEST


def run(sig, univ, weekly=False, offset=0, cost=oh.COST, delay=1):
    """Replicates oh.run_alpha with parameterized universe/phase/cost/delay."""
    sig = sig.where(univ)
    r = sig.rank(axis=1)
    n = r.max(axis=1)
    top = r.ge(n * 2 / 3 + 1e-9, axis=0)
    bot = r.le(n / 3, axis=0)
    tc = top.sum(axis=1).replace(0, np.nan)
    bc = bot.sum(axis=1).replace(0, np.nan)
    w = pd.DataFrame(0.0, index=sig.index, columns=sig.columns)
    w = w.mask(top, 0.5 / tc.values[:, None] * top).mask(bot, -0.5 / bc.values[:, None] * bot)
    if weekly:
        keep = pd.Series(range(len(w)), index=w.index) % 7 == offset
        w = w.where(keep, np.nan).ffill().fillna(0.0)
    pnl_gross = (w.shift(delay) * oh.RET).sum(axis=1, min_count=1).fillna(0.0)
    turn = (w - w.shift(1)).abs().sum(axis=1).fillna(0.0)
    return pnl_gross - turn.shift(delay).fillna(0.0) * cost


def sh(p, lo, hi):
    x = p.loc[lo:hi]
    return float(x.mean() / x.std() * np.sqrt(365)) if x.std() > 0 else 0.0


UNIV = oh.UNIV
mkt = oh.RET.where(UNIV).mean(axis=1)
ctrl_d = run(oh.ALPHAS["CTRL_mom7"], UNIV)
ctrl_w = run(oh.ALPHAS["CTRL_mom7"], UNIV, weekly=True)

print("\n=== H01 adjudication ===")
for name in ("A1_clv10", "A6_nearhigh"):
    sig = oh.ALPHAS[name]
    pnl = run(sig, UNIV, weekly=True)
    te = pnl.loc[TEST[0]:TEST[1]]
    mk = mkt.loc[TEST[0]:TEST[1]]
    cm_d = float(te.corr(ctrl_d.loc[TEST[0]:TEST[1]]))
    cm_w = float(te.corr(ctrl_w.loc[TEST[0]:TEST[1]]))
    beta = float(te.cov(mk) / mk.var())
    print(f"\n--- {name}_wk: TRAIN {sh(pnl, *TRAIN):+.2f} TEST {sh(pnl, *TEST):+.2f}")
    print(f"gate: corr_mom daily {cm_d:+.2f} weekly {cm_w:+.2f} beta_mkt {beta:+.2f}")

    # resid sharpe vs the larger-|corr| momentum control
    ctrl = ctrl_w if abs(cm_w) >= abs(cm_d) else ctrl_d
    x = ctrl.reindex(pnl.index).fillna(0.0)
    b = pnl.cov(x) / x.var()
    resid = pnl - b * x
    print(f"resid_sharpe (mom-neutralized): TEST {sh(resid, *TEST):+.2f}")

    # rebalance-phase sweep — the free parameter
    phases = [round(sh(run(sig, UNIV, weekly=True, offset=k), *TEST), 2) for k in range(7)]
    print(f"phase sweep TEST sharpe offsets 0..6: {phases}  "
          f"median {np.median(phases):+.2f}")

    # cost x1.5 and +1d execution delay
    print(f"cost x1.5: TEST {sh(run(sig, UNIV, weekly=True, cost=oh.COST * 1.5), *TEST):+.2f}"
          f" | delay+1d: TEST {sh(run(sig, UNIV, weekly=True, delay=2), *TEST):+.2f}")

    # per-year + crash-strip
    yrs = {y: round(sh(pnl, f"{y}-01-01", f"{y}-12-31"), 2) for y in (2021, 2022, 2023, 2024, 2025, 2026)}
    print(f"per-year sharpe: {yrs}")
    strip = te.drop(te.nlargest(20).index)
    print(f"crash-strip (TEST minus top-20 days): {float(strip.mean() / strip.std() * np.sqrt(365)):+.2f}")

    # universe robustness
    for tn in (30, 80):
        univ2 = oh.rank_adv <= tn
        print(f"top-{tn} universe: TEST {sh(run(sig, univ2, weekly=True), *TEST):+.2f}", end="  ")
    print()

    # G3 DSR — trials: 8 recorded looks; declared budget 14 (PREREG: 6x2+2wk+2ctrl)
    res = pd.read_csv(os.path.join(oh.OUT, "results.csv"))
    trials = [s / np.sqrt(365) for s in res["test_sh"]]
    d = deflated_sharpe_ratio(list(te.dropna()), trials, n_trials=14)
    print(f"DSR (n_trials=14): {d.dsr:.3f}  (SR0 ann-equiv {d.sr0 * np.sqrt(365):+.2f})  "
          f"{'PASS' if d.passes else 'FAIL'}")
