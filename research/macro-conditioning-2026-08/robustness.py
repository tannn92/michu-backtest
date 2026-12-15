"""DECLARED CONTINGENT LOOKS (PREREG.txt section 6) — run only on conditions that passed
(a)+(b)+(c) in harness.py, and counted in the multiplicity budget.

Budget declared: "up to 3 extra looks per passing condition" x 6 passing conditions = 18.
Actually run here = 12:
  - M3_ENERGY_trend with SMA window 150 and 250 (the assigned +-50 sweep), 2 sides x 2 coins
    x 2 windows = 8 looks
  - 50/50 BTC+ETH blend of M3_ENERGY_trend  (2 sides)  = 2 looks
  - 50/50 BTC+ETH blend of M4_EQVOL_regime  (2 sides)  = 2 looks
M4 gets NO window sweep: its parameter is a 504-session vol MEDIAN window, not an SMA, so
"SMA window +-50" does not map onto it. Substituting some other perturbation would be an
UNDECLARED look, so it is simply not run.
Blend "franchise-LONG day" is defined as (pos_BTC + pos_ETH)/2 > 0, i.e. at least one leg long.

Run:  PYTHONPATH=. .venv/bin/python research/macro-conditioning-2026-08/robustness.py \
        > research/macro-conditioning-2026-08/out_robustness.txt 2>&1
"""
from __future__ import annotations

import os

import numpy as np
import pandas as pd

from harness import (COINS, HALF1_END, HALF2_START, MIN_N, SIDES, ann, build_states,
                     franchise, load_daily, sharpe, to_crypto_calendar)

HERE = os.path.dirname(os.path.abspath(__file__))


def energy_state(window: int, calendar: pd.DatetimeIndex) -> pd.Series:
    px = load_daily("stock", "XOM")
    sma = px.rolling(window, min_periods=window).mean()
    st = pd.Series(np.where(px > sma, "energy-up", "energy-dn"), index=px.index).where(sma.notna())
    return to_crypto_calendar(st, calendar)


def score(p: pd.Series, pos: pd.Series, s: pd.Series, sa: str, sb: str,
          idx: pd.DatetimeIndex, tag: dict) -> list[dict]:
    rows = []
    for side in (sa, sb):
        m_in, m_out = s == side, s == (sb if side == sa else sa)
        d_full = sharpe(p[m_in]) - sharpe(p[m_out])
        hv = {}
        for hname, hmask in (("h1", idx <= HALF1_END), ("h2", idx >= HALF2_START)):
            hm = pd.Series(hmask, index=idx)
            a, b = p[m_in & hm], p[m_out & hm]
            hv[hname] = (np.nan if min(len(a.dropna()), len(b.dropna())) < MIN_N
                         else sharpe(a) - sharpe(b))
        lm = pos > 0
        d_long = sharpe(p[m_in & lm]) - sharpe(p[m_out & lm])
        a_ok = bool(np.isfinite(d_full) and abs(d_full) >= 0.5)
        b_ok = bool(np.isfinite(hv["h1"]) and np.isfinite(hv["h2"])
                    and np.sign(hv["h1"]) == np.sign(hv["h2"]))
        c_ok = bool(np.isfinite(d_long) and np.sign(d_long) == np.sign(d_full)
                    and abs(d_long) >= 0.5)
        rows.append(dict(**tag, side=side, n_in=int(m_in.sum()),
                         sharpe_in=round(sharpe(p[m_in]), 3),
                         sharpe_out=round(sharpe(p[m_out]), 3),
                         ann_in=round(ann(p[m_in]), 4), ann_out=round(ann(p[m_out]), 4),
                         d_full=round(d_full, 3),
                         d_half1=round(hv["h1"], 3) if np.isfinite(hv["h1"]) else np.nan,
                         d_half2=round(hv["h2"], 3) if np.isfinite(hv["h2"]) else np.nan,
                         d_long=round(d_long, 3), a_pass=a_ok, b_pass=b_ok, c_pass=c_ok,
                         verdict=("PROMISING-CONDITIONING" if (a_ok and b_ok and c_ok)
                                  else "FAILS-DECLARED-ROBUSTNESS")))
    return rows


def main() -> None:
    fr = {c: franchise(load_daily("binance", c)) for c in COINS}
    cal_start = max(fr[c].index.min() for c in COINS)
    cal = pd.date_range(cal_start, max(fr[c].index.max() for c in COINS), freq="D")
    states = build_states(cal)
    ok = pd.Series(True, index=cal)
    for s in states.values():
        ok &= s.notna()
    for c in COINS:
        ok &= fr[c]["pnl"].reindex(cal).notna()
    ok &= pd.Series(cal <= load_daily("stock", "SPY").index.max(), index=cal)
    idx = cal[ok]

    rows: list[dict] = []
    print("=" * 78)
    print("DECLARED CONTINGENT LOOKS (12) — PREREG section 6")
    print("=" * 78)

    print("\n[R1] M3_ENERGY_trend — SMA window +-50 (assigned sweep), per coin")
    for w in (150, 250):
        s = energy_state(w, cal).reindex(idx)
        # sample is NOT re-cut: same idx as the TEST, only the state definition moves.
        for coin in COINS:
            rows += score(fr[coin]["pnl"].reindex(idx), fr[coin]["pos"].reindex(idx),
                          s, "energy-up", "energy-dn", idx,
                          dict(look="M3_window", param=f"SMA{w}", coin=coin))

    print("\n[R2] 50/50 BTC+ETH blend for the passing states")
    bpnl = (fr["BTC"]["pnl"].reindex(idx) + fr["ETH"]["pnl"].reindex(idx)) / 2
    bpos = (fr["BTC"]["pos"].reindex(idx) + fr["ETH"]["pos"].reindex(idx)) / 2
    for st in ("M3_ENERGY_trend", "M4_EQVOL_regime"):
        rows += score(bpnl, bpos, states[st].reindex(idx), *SIDES[st], idx,
                      dict(look="blend", param=st, coin="BLEND5050"))

    out = pd.DataFrame(rows)
    print(f"\n  {'look':10s} {'param':16s} {'coin':10s} {'side':10s} {'Sh_in':>7s} "
          f"{'Sh_out':>7s} {'D_full':>7s} {'D_h1':>7s} {'D_h2':>7s} {'D_long':>7s} "
          f"{'a':>1s} {'b':>1s} {'c':>1s}  verdict")
    for r in rows:
        print(f"  {r['look']:10s} {r['param']:16s} {r['coin']:10s} {r['side']:10s} "
              f"{r['sharpe_in']:+7.3f} {r['sharpe_out']:+7.3f} {r['d_full']:+7.3f} "
              f"{r['d_half1']:+7.3f} {r['d_half2']:+7.3f} {r['d_long']:+7.3f} "
              f"{int(r['a_pass']):1d} {int(r['b_pass']):1d} {int(r['c_pass']):1d}  {r['verdict']}")
    out.to_csv(os.path.join(HERE, "results_contingent.csv"), index=False)
    print(f"\n  results_contingent.csv written: {len(out)} declared contingent looks")
    print("  verdict counts:", out["verdict"].value_counts().to_dict())


if __name__ == "__main__":
    main()
