"""POST-HOC DESCRIPTIVE addendum to lens.py — DECLARED DEVIATION from PREREG §8.

This adds NO look, NO test, NO parameter and can change NO verdict (the LENS-NOTE
count was already fixed at 0 by out_run.txt). It only LABELS WITH DATES the episode
Sharpes already printed in [2] of out_run.txt, so a reader can see WHEN each episode
happened — the difference between "the state explains it" and "2024 explains it".

Run: PYTHONPATH=. .venv/bin/python research/altseason-lens-2026-08/episode_dates.py
"""
from __future__ import annotations

import sys

import pandas as pd

sys.path.insert(0, "research/altseason-lens-2026-08")
import lens  # noqa: E402


def main():
    hx = lens.load_module("hx_harness", "research/hl-xsmom-2026-08/harness.py")
    hu = lens.load_module("hu_harness", "research/hl-universe-factors-2026-08/harness.py")
    import alpha_lib as al  # noqa: E402

    panel_bn = al.load_panel()
    close_bn = panel_bn["close"]
    panel_hx, panel_hu = hx.load_hl_panel(), hu.load_hl_panel()

    base_hx = hx.build_base(panel_hx, 30)
    fund_hx = hx.load_fund_daily(list(panel_hx["close"].columns))
    P1 = hx.book_returns(panel_hx["close"].pct_change(14, fill_method=None),
                         base_hx, fund_hx, hold=5)[0].loc[lens.HL_START:].dropna()

    base_hu = hu.make_base(panel_hu, 30)
    f_sum, _ = hu.load_hl_funding_daily(list(panel_hu["close"].columns))
    f_sum = f_sum.reindex(index=base_hu.ret.index, columns=panel_hu["close"].columns)
    upf = hu.per_coin(base_hu.ret,
                      lambda s: (s > 0).astype(float).rolling(20, min_periods=20).mean())
    P2 = hu.book_returns(upf, base_hu, f_sum, hold=5)[0].loc[lens.HL_START:].dropna()

    base_bn = al.build_base(panel_bn, top_n=50)
    P4 = lens.trim_leading(base_bn.mom_pnl).dropna()

    ratio = close_bn["ETHUSDT"] / close_bn["BTCUSDT"]
    sma100 = ratio.rolling(100, min_periods=100).mean()
    st1 = pd.Series(pd.NA, index=ratio.index, dtype="object")
    st1[ratio > sma100] = "alt-on"
    st1[ratio <= sma100] = "alt-off"

    print("=== POST-HOC DESCRIPTIVE: dates of the >=30d ST1 episodes already reported ===")
    print("(labels only; no new look, no verdict may change)\n")
    for pname, pnl in (("P1_M7_mom14_h5_HL", P1), ("P2_M8_upfrac20_h5_HL", P2),
                       ("P4_REF_mom7_BN50", P4)):
        sa = lens.apply_state(st1, pnl.index)
        df = pd.concat({"pnl": pnl, "st": sa}, axis=1).dropna()
        grp = (df["st"] != df["st"].shift()).cumsum()
        print(f"--- {pname}")
        for _, g in df.groupby(grp):
            if len(g) < lens.MIN_EPI_DAYS:
                continue
            print(f"    {g['st'].iloc[0]:8s} {g.index[0].date()} -> {g.index[-1].date()} "
                  f"n={len(g):4d}  Sharpe {lens.sharpe(g['pnl']):+6.2f}")
        print()


if __name__ == "__main__":
    main()
