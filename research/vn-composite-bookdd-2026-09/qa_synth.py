"""Synthetic unit checks for the Arm-A controls. NO VN data, NO book, NO P&L.

Run BEFORE the TEST (PREREG §11-13 / §14). Every assertion is about mechanics:
timing, T+2 blocking, cost accounting, and bit-identity with the parent's overlay.

    .venv/bin/python research/vn-composite-bookdd-2026-09/qa_synth.py
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
QVO = os.path.abspath(os.path.join(HERE, "..", "vn-quality-value-overlay-2026-09"))
sys.path.insert(0, HERE)
sys.path.insert(0, QVO)

import bdd_lib as bl          # noqa: E402
import qvo_lib as ql          # noqa: E402

CB, CS = 0.00125, 0.00225


def main() -> None:
    rng = np.random.default_rng(7)
    n = 900
    idx = pd.bdate_range("2015-01-01", periods=n)
    ret = pd.Series(rng.normal(0.0004, 0.014, n), index=idx)
    nav = (1.0 + ret).cumprod()

    # 1 — apply_state reproduces the parent's apply_overlay bit-for-bit ---------
    for seed in range(5):
        r2 = np.random.default_rng(seed)
        st = pd.Series(np.where(r2.random(n) > 0.4, 1.0, 0.0), index=idx)
        st.iloc[:30] = np.nan
        a = ql.apply_overlay(ret, st, CB, CS)
        b = bl.apply_state(ret, st, CB, CS)
        assert a["net"].index.equals(b["net"].index)
        assert np.allclose(a["net"].to_numpy(), b["net"].to_numpy(), atol=0, rtol=0)
        assert (a["n_buy"], a["n_sell"], a["n_blocked"]) == (b["n_buy"], b["n_sell"], b["n_blocked"])
    print("[1] apply_state == qvo_lib.apply_overlay  (5 random states, bit-identical) OK")

    # 2 — timing: with T+2 off and a slow state, held == state.shift(2) ---------
    slow = pd.Series(np.repeat([1.0, 0.0], n // 2)[:n], index=idx)
    b0 = bl.apply_state(ret, slow, 0.0, 0.0, t2=False)
    want = slow.shift(2)
    common = b0["pos"].index.intersection(want.dropna().index)
    assert len(common) == len(b0["pos"]) - 1
    assert (b0["pos"].loc[common] == want.loc[common]).all()
    print("[2] held == state.shift(2)  (decide t, fill t+1, earn t+1 onwards) OK")

    # 3 — extra_delay shifts by exactly one more session ------------------------
    b1 = bl.apply_state(ret, slow, 0.0, 0.0, t2=False, extra_delay=1)
    want1 = slow.shift(3)
    common1 = b1["pos"].index.intersection(want1.dropna().index)
    assert (b1["pos"].loc[common1] == want1.loc[common1]).all()
    assert [t for t, _ in b1["fills"]] == [idx[idx.get_loc(t) + 1] for t, _ in b0["fills"]]
    print("[3] extra_delay=+1 -> held == state.shift(3); every fill one session later OK")

    # 4 — trailing stop: fires on a -15% drawdown, not before -------------------
    path = np.concatenate([np.linspace(1.0, 1.30, 200), np.linspace(1.30, 0.95, 60),
                           np.linspace(0.95, 1.60, 640)])
    nav2 = pd.Series(path, index=idx)
    r2 = nav2.pct_change().fillna(0.0)
    out = bl.trailing_stop(r2, nav2, 0.15, CB, CS, sma_win=100)
    sells = [t for t, d in out["fills"] if d < 0]
    buys = [t for t, d in out["fills"] if d > 0]
    assert len(sells) == 1, sells
    dd_at_sell = float(nav2.loc[:sells[0]].iloc[-2] / nav2.loc[:sells[0]].iloc[:-1].max() - 1)
    assert dd_at_sell <= -0.15, dd_at_sell
    assert len(buys) == 2 and buys[1] > sells[0]
    assert out["pos"].loc[sells[0]:buys[1]].max() <= 1.0
    print(f"[4] trailing stop: 1 exit at dd {dd_at_sell:+.1%}, re-entry above SMA100 OK")

    # 4b — a tighter stop fires earlier and more often --------------------------
    tight = bl.trailing_stop(r2, nav2, 0.05, CB, CS, sma_win=100)
    assert tight["n_sell"] >= out["n_sell"]
    print(f"[4b] theta 5% -> {tight['n_sell']} exits vs theta 15% -> {out['n_sell']} OK")

    # 5 — T+2 blocks a sell within 2 sessions of the control's own buy ----------
    st = pd.Series(0.0, index=idx)
    st.iloc[100] = 1.0            # buy signalled once
    st.iloc[101] = 0.0            # sell signalled the very next session
    blk = bl.apply_state(ret, st, CB, CS, t2=True)
    fre = bl.apply_state(ret, st, CB, CS, t2=False)
    assert blk["n_blocked"] >= 1 and fre["n_blocked"] == 0
    print(f"[5] T+2 blocked {blk['n_blocked']} sell(s); with the block off, 0 OK")

    # 6 — vol target: exposure = min(1, target/vol60) with the month-end cadence -
    vt = bl.vol_target(ret, 0.20, CB, CS)
    vol = ret.rolling(60, min_periods=40).std() * np.sqrt(252)
    e_want = np.minimum(1.0, 0.20 / vol)
    me = pd.Series(np.arange(len(idx)), index=idx).groupby([idx.year, idx.month]).last()
    t_me = idx[me.to_numpy()[6]]
    t_fill = idx[me.to_numpy()[6] + 1]
    assert abs(float(vt["e_series"].loc[t_fill]) - float(e_want.loc[t_me])) < 1e-12
    assert float(vt["e_series"].max()) <= 1.0 + 1e-12
    n_chg = len(vt["fills"])
    assert n_chg <= len(me) + 1
    print(f"[6] vol-target: e(fill day) == min(1, 0.20/vol60(month end)); {n_chg} changes, "
          f"max exposure {float(vt['e_series'].max()):.2f} OK")

    # 7 — monthend_state(offset=0) reproduces the parent's -----------------------
    stt = ql.sma_state(nav, 100)
    assert bl.monthend_state(stt, 0).fillna(-1).equals(ql.monthend_state(stt).fillna(-1))
    a = bl.apply_state(ret, bl.monthend_state(stt, 0), CB, CS)
    d = bl.apply_state(ret, stt.fillna(1.0), CB, CS)
    assert a["switches"] <= d["switches"]
    print(f"[7] monthend_state(0) == qvo_lib.monthend_state; switches {a['switches']} "
          f"<= daily {d['switches']} OK")

    # 8 — nav_sma_state is INERT (=1), not cash, while warming -------------------
    s200 = bl.nav_sma_state(nav, 200)
    assert (s200.iloc[:199] == 1.0).all()
    assert s200.iloc[200:].isin([0.0, 1.0]).all()
    print("[8] nav_sma_state inert (=1) until warm OK")

    # 9 — bracket_adjust charges |d| x gap on the fill day only ------------------
    gap_hi = pd.Series(0.02, index=idx)
    gap_lo = pd.Series(0.03, index=idx)
    gap_op = pd.Series(-0.01, index=idx)
    adv = bl.bracket_adjust(out["net"], out["fills"], gap_hi, gap_lo, gap_op, "adverse")
    dif = (out["net"] - adv)
    assert abs(float(dif.sum()) - (out["n_buy"] * 0.02 + out["n_sell"] * 0.03)) < 1e-12
    assert int((dif.abs() > 1e-12).sum()) == out["n_buy"] + out["n_sell"]
    opn = bl.bracket_adjust(out["net"], out["fills"], gap_hi, gap_lo, gap_op, "open")
    assert abs(float((out["net"] - opn).sum()) - (out["n_buy"] * -0.01 + out["n_sell"] * 0.01)) < 1e-12
    print("[9] bracket_adjust: |d| x gap on fill days only, both modes OK")

    # 10 — an oracle state must dominate an honest one ---------------------------
    # the position governing ret[j] is state[j-2], so a perfect state is 1[ret_{t+2} > 0]
    fwd2 = pd.Series(np.where(ret.shift(-2) > 0, 1.0, 0.0), index=idx)  # QA probe only
    orc = bl.apply_state(ret, fwd2, 0.0, 0.0, t2=False)
    hon = bl.apply_state(ret, slow, 0.0, 0.0, t2=False)
    interior = orc["net"].index[1:-2]          # boundary: shift(-2) is NaN at the tail
    assert np.allclose(orc["net"].loc[interior].to_numpy(),
                       ret.loc[interior].clip(lower=0.0).to_numpy(), atol=1e-12)
    assert orc["net"].sum() > hon["net"].sum()
    print("[10] oracle state (1[ret_t+2>0]) captures exactly the sum of positive returns "
          "-> the state->P&L wiring is state[j-2] as documented OK")

    print("\nALL SYNTHETIC CONTROL CHECKS PASSED — no VN data touched.")


if __name__ == "__main__":
    main()
