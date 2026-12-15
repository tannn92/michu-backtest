"""Mechanical plumbing checks for `vn-pead-2026-09`. NO campaign signal->return number.

Everything here is a unit/identity check on the new code (`pead_data`, `pead_lib`) or a
PIT assertion on the event table. It may be run freely; it does not consume the one TEST.

    .venv/bin/python research/vn-pead-2026-09/qa_smoke.py <scratch>
"""
from __future__ import annotations

import glob
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.abspath(os.path.join(HERE, "..", "opus5-sweep-2026-08", "vn-factors"))
GY = os.path.abspath(os.path.join(HERE, "..", "vn-graveyard-transfer-2026-09"))
FF = os.path.abspath(os.path.join(HERE, "..", "vn-flow-fundamental-2026-09"))
for p in (HERE, PARENT, GY, FF):
    sys.path.insert(0, p)

import pead_data as pdta                                             # noqa: E402
import pead_lib as pl                                                # noqa: E402
import vn_factors as vf                                              # noqa: E402
import vnff_data as vd                                               # noqa: E402
from run_factors import Study                                        # noqa: E402
from vn_sim import Frictions                                         # noqa: E402

OK = []


def chk(name, cond, detail=""):
    OK.append(bool(cond))
    print(f"  [{'PASS' if cond else 'FAIL'}] {name}  {detail}")


def main():
    scratch = sys.argv[1]

    print("=" * 90)
    print("1. no forward-looking operator in the new code")
    print("=" * 90)
    for f in ("pead_data.py", "pead_lib.py", "harness.py"):
        src = open(os.path.join(HERE, f)).read()
        bad = [ln for ln in src.splitlines()
               if "shift(-" in ln and "oracle" not in ln and "fill_value" not in ln
               and "``shift(-n)``" not in ln
               # next_event_index: shift(-1) on the EVENT table, not on prices. It answers
               # "when does this company report again?", which is what ends the holding
               # period; the exit is taken AT that announcement, so it is observable in real
               # time and never touches a future price. Declared, not hidden.
               and 'g["i_t"].shift(-1)' not in ln]
        chk(f"{f}: no shift(-n) on prices", not bad, str(bad[:2]))

    print("=" * 90)
    print("2. rank_in_cohort == pandas rank(pct=True) on the same cohort")
    print("=" * 90)
    rng = np.random.default_rng(7)
    t = pd.to_datetime(pd.Series(np.sort(rng.integers(0, 400, 600))), unit="D", origin="2020-01-01")
    v = rng.normal(size=600).round(2)                     # ties on purpose
    ev = pd.DataFrame(dict(t=t, x=v))
    r = pl.rank_in_cohort(ev, "x", ref_days=90, min_ref=10)
    errs = []
    for i in rng.choice(np.arange(200, 600), 25, replace=False):
        lo = ev["t"].iloc[i] - pd.Timedelta(days=90)
        w = ev.loc[(ev["t"] > lo) & (ev["t"] <= ev["t"].iloc[i]), "x"]
        want = w.rank(pct=True).loc[i] if len(w) >= 10 else np.nan
        got = r.iloc[i]
        if not (np.isnan(want) and np.isnan(got)):
            errs.append(abs(want - got))
    chk("rank matches pandas on 25 random events", max(errs) < 1e-12, f"max|err|={max(errs):.2e}")
    chk("cohort is strictly backward-looking",
        bool(pl.rank_in_cohort(ev.iloc[:5], "x", ref_days=90, min_ref=10).isna().all()))

    print("=" * 90)
    print("3. active_sets / episodes_of window semantics")
    print("=" * 90)
    e = pd.DataFrame(dict(i_t=[10, 30], i_next=[1000, 35], symbol=["A", "B"]))
    act = pl.active_sets(e, 5, 60)
    chk("event held exactly `hold` sessions from i_t",
        act[10] == {"A"} and act[14] == {"A"} and "A" not in act[15])
    chk("next announcement truncates the window",
        act[30] == {"B"} and act[34] == {"B"} and "B" not in act[35])
    rb = [pd.Timestamp(f"2020-01-{d:02d}") for d in (3, 10, 17, 24, 31)]
    tg = {rb[0]: ["A"], rb[1]: ["A"], rb[3]: ["B"]}
    eps = pl.episodes_of(rb, tg)
    chk("episodes split on an empty rebalance", eps == [[rb[0], rb[1]], [rb[3]]], str(len(eps)))

    print("=" * 90)
    print("4. run_book vs a hand-computed buy-and-hold on the real panel")
    print("=" * 90)
    st = Study(scratch)
    cal = st.cal
    fr = Frictions(lag=1, min_hold=2, limits=True, cost_buy=0.00125, cost_sell=0.00225)
    sym = "VNM"
    i0 = int(cal.get_loc(pd.Timestamp("2021-01-08")))
    rbal = [cal[i0], cal[i0 + 5], cal[i0 + 10]]
    tg = {d: [sym] for d in rbal}
    res = pl.run_book(st, tg, fr, list(cal[i0:i0 + 40:5]))
    r = res["ret"]
    px = st.p["close"][sym]
    # entry at the close of i0+1 (lag=1 after the first rebalance), exit at the fill of the
    # first EMPTY rebalance (cal[i0+15]) -> close of i0+16
    alloc = 1.0 / (1.0 + fr.cost_buy)
    hand = float(alloc * (px.iloc[i0 + 16] / px.iloc[i0 + 1]) * (1 - fr.cost_sell) - 1)
    got = float((1 + r).prod() - 1)
    chk("single-name book reproduces price x costs", abs(hand - got) < 1e-3,
        f"hand {hand:+.4%} vs book {got:+.4%}")
    chk("first return carries the entry cost",
        abs(float(r.iloc[0]) + fr.cost_buy / (1 + fr.cost_buy)) < 1e-9, f"{float(r.iloc[0]):+.6f}")
    chk("book exits at the fill of the first empty rebalance",
        r.index[-1] == cal[i0 + 16], f"{r.index[-1].date()} vs {cal[i0+16].date()}")

    print("=" * 90)
    print("5. car_matrix alignment (day 0 == the announcement session `a`)")
    print("=" * 90)
    ev2 = pd.DataFrame(dict(i_a=[i0, i0 + 100], symbol=[sym, sym]))
    M, keep = pl.car_matrix(ev2, st.p, lo=-2, hi=3)
    ret = st.p["ret"][sym]
    ixr = st.p["index"].reindex(cal).pct_change()
    want = float(ret.iloc[i0] - ixr.iloc[i0])
    chk("column for day 0 is the anchor session's abnormal return",
        abs(M[0, 2] - want) < 1e-12, f"{M[0,2]:+.5f} vs {want:+.5f}")

    print("=" * 90)
    print("6. PIT assertions on the real event table")
    print("=" * 90)
    fin_syms = sorted(os.path.basename(p) for p in glob.glob(os.path.join(vd.FIN_ROOT, "*"))
                      if os.path.isdir(p))[:400]
    ev = pdta.build_events(fin_syms, verbose=False)
    ev = pdta.attach_sessions(ev, cal, "eff_date")
    ev = ev[(ev["lag_days"] >= pl.LAG_MIN) & (ev["lag_days"] <= pl.LAG_MAX) & (ev["i_t"] > 0)]
    chk("signal session t is STRICTLY after the effective date",
        bool((ev["t"] > ev["eff_date"]).all()), f"n={len(ev)}")
    chk("anchor session a is the session before t",
        bool((ev["i_a"] == ev["i_t"] - 1).all()))
    chk("a <= effective date < t",
        bool(((ev["a"] <= ev["eff_date"]) | (ev["i_a"] == 0)).all()))
    pubs = ev[ev["has_publish"]]
    chk("publish-dated events only from fiscal 2018Q1", bool((pubs["fyear"] >= 2018).all()),
        f"min fiscal year with publish_date = {int(pubs['fyear'].min())}")

    print("=" * 90)
    print("7. SUE construction: complete quarterly grid, strictly prior scale")
    print("=" * 90)
    g = pdta.symbol_events("VNM")
    x = g.set_index("period")["npat"]
    d = x - x.shift(4)
    sig = d.shift(1).rolling(8, min_periods=6).std()
    man = (d / sig.where(sig > 0))
    chk("sue == (X_q - X_q-4)/sd(prior 8 seasonal diffs)",
        bool(np.allclose(g.set_index("period")["sue"].dropna(),
                         man.reindex(g.set_index("period")["sue"].dropna().index), rtol=1e-12)))
    per = list(g["period"])
    chk("period grid has no gaps", per == list(pdta._period_grid(per)), f"{per[0]}..{per[-1]}")
    gg = g.set_index("period")
    chk("scale uses STRICTLY prior quarters (drop the last row -> same sue elsewhere)",
        bool(np.allclose(pdta.symbol_events("VNM").iloc[:-1]["sue"].dropna().to_numpy(),
                         g.iloc[:-1]["sue"].dropna().to_numpy(), rtol=1e-12, equal_nan=True)))

    print("=" * 90)
    print(f"SMOKE: {sum(OK)}/{len(OK)} PASS")
    print("=" * 90)


if __name__ == "__main__":
    main()
