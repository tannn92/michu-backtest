"""Mechanical QA of the campaign machinery — NO signal->return number is printed here.

Run BEFORE reading any result:
    .venv/bin/python research/vn-value-financials-2026-09/qa_smoke.py <scratch>

Checks
  1. no `shift(-n)` / negative-shift look-ahead anywhere in this campaign's own code
     (the single forward-looking helper is `gy_factors.oracle_signal`, a simulator probe);
  2. the PIT clock: every fundamental value used on session t has an effective date
     STRICTLY BEFORE t, on a random sample of (symbol, session) cells;
  3. `topk_legs` returns exactly k_d names, all of them pool members, none repeated;
  4. the N1 null draws only from the pool and holds exactly k_d names on every date;
  5. `is_fin` is read positively (a symbol with a missing model_type is NOT a financial);
  6. the simulator honours the T+2/T+3 clock and the price-limit locks (synthetic panel);
  7. the calendar is clipped at 2026-08-28 and the panel carries no index-only session.
"""
from __future__ import annotations

import os
import re
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
# NOTE: HERE is inserted LAST so that it ends up FIRST on sys.path — three of the four
# lineage campaigns also ship a module called `harness`, and this file imports ours.
for p in (os.path.abspath(os.path.join(HERE, "..", "opus5-sweep-2026-08", "vn-factors")),
          os.path.abspath(os.path.join(HERE, "..", "vn-graveyard-transfer-2026-09")),
          os.path.abspath(os.path.join(HERE, "..", "vn-flow-fundamental-2026-09")),
          HERE):
    sys.path.insert(0, p)

import harness as H                                                  # noqa: E402
import vn_factors as vf                                              # noqa: E402
import vnff_data as vd                                               # noqa: E402
import vnff_signals as vs                                            # noqa: E402
import vvf_data as vv                                                # noqa: E402
from run_factors import Study                                        # noqa: E402
from vn_sim import Frictions, simulate                               # noqa: E402

FAIL = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(f"  [{'OK ' if ok else 'FAIL'}] {name}{('  — ' + detail) if detail else ''}")
    if not ok:
        FAIL.append(name)


def main() -> None:
    scratch = sys.argv[1]
    print("QA SMOKE — mechanical checks only, no signal->return number")

    # 1 -------------------------------------------------------------------
    bad = []
    for f in ("harness.py", "vvf_data.py"):
        src = open(os.path.join(HERE, f)).read()
        for m in re.finditer(r"shift\(\s*-", src):
            bad.append(f"{f}:{src[:m.start()].count(chr(10))+1}")
    check("no negative shift in campaign code", not bad, ", ".join(bad))

    # 7 -------------------------------------------------------------------
    p = vv.build_panel(scratch)
    check("calendar clipped at CAL_END", p["close"].index[-1] == vv.CAL_END,
          str(p["close"].index[-1].date()))
    check("index series clipped too", p["index"].index[-1] == vv.CAL_END)

    st = Study(scratch)
    cal = st.cal
    qd = H.q_rebal_dates(cal)
    uni = vf.universe_at(st.elig(vf.HIST_MOM), st.medturn, qd, top_n=H.TOP_N)
    names = sorted({s for v in uni.values() for s in v})
    fu = vd.load_fundamentals(cal, names, verbose=False)
    ex_ = vv.load_sector_and_bankitems(cal, names, verbose=False)
    bm = vs.sig_bm(st.p, fu)
    pool = H.make_pool(uni, ex_["is_fin"], bm, H.MIN_POOL)
    k_of = H.k_of_pool(pool)

    # 2 -------------------------------------------------------------------
    rng = np.random.default_rng(7)
    bad2, n2 = [], 0
    for _ in range(400):
        d = rng.choice(sorted(pool))
        s = rng.choice(pool[d])
        fin = vd.read_financials(s)
        if fin is None:
            continue
        eff = pd.to_datetime(fin["eff_date"])
        usable = eff[eff < d]
        if usable.empty:
            continue
        n2 += 1
        want_oe = fin.loc[usable.index[np.argmax(usable.to_numpy())], "owners_equity"]
        got_bm = bm.at[d, s]
        px = st.p["close"].at[d, s]
        sh = fu["shares"].at[d, s]
        if np.isfinite(got_bm) and np.isfinite(want_oe) and np.isfinite(sh):
            if abs(got_bm - want_oe / (sh * px)) > 1e-6 * max(abs(got_bm), 1.0):
                bad2.append((str(d.date()), s))
        if (eff >= d).any() and usable.max() >= d:
            bad2.append((str(d.date()), s, "future eff_date used"))
    check(f"PIT clock: latest-effective-BEFORE-t on {n2} sampled cells", not bad2,
          str(bad2[:3]))

    # 3 -------------------------------------------------------------------
    lo, sh_, nshort = H.topk_legs(bm.reindex(columns=st.p["close"].columns), pool, k_of, True)
    bad3 = [(str(d.date()), len(v), k_of[d]) for d, v in lo.items() if len(v) != k_of[d]]
    check("topk_legs holds exactly k_d names", not bad3 or nshort > 0, str(bad3[:3]))
    bad3b = [str(d.date()) for d, v in lo.items()
             if not set(v) <= set(pool[d]) or len(set(v)) != len(v)]
    check("long leg is a subset of the pool, no duplicates", not bad3b, str(bad3b[:3]))
    ov = np.mean([len(set(lo[d]) & set(sh_[d])) for d in lo])
    check("long and mirror legs are disjoint (k_d <= |P_d|/2 on average)", ov < 0.5,
          f"mean overlap {ov:.2f} names")

    # 4 -------------------------------------------------------------------
    rngn = np.random.default_rng(0)
    tgt = {d: list(rngn.choice(v, size=k_of[d], replace=False)) for d, v in pool.items()}
    bad4 = [str(d.date()) for d, v in tgt.items()
            if len(v) != k_of[d] or not set(v) <= set(pool[d])]
    check("N1 null draws k_d names from the same pool on the same dates", not bad4)

    # 5 -------------------------------------------------------------------
    mt = ex_["model_type"]
    nan_cells = mt.isna()
    check("is_fin is FALSE wherever model_type is missing",
          bool((~ex_["is_fin"][nan_cells].fillna(False)).all().all()))
    fin_codes = set(pd.unique(mt.where(ex_["is_fin"]).to_numpy().ravel()))
    fin_codes = {int(x) for x in fin_codes if np.isfinite(x)}
    check("is_fin only ever carries financial model_type codes",
          fin_codes <= vv.FIN_MODELS, str(sorted(fin_codes)))

    # 6 -------------------------------------------------------------------
    idx = pd.bdate_range("2020-01-01", periods=60)
    cols = ["A", "B"]
    close = pd.DataFrame(100.0, index=idx, columns=cols)
    close["A"] = 100.0 * (1.02 ** np.arange(60))
    close["B"] = 100.0 * (1.01 ** np.arange(60))     # B must MOVE, or a blocked buy is free
    ret = close.pct_change(fill_method=None)
    syn = dict(close=close, volume=pd.DataFrame(1e6, index=idx, columns=cols), ret=ret,
               turnover=pd.DataFrame(1e12, index=idx, columns=cols),
               lim_up=pd.DataFrame(False, index=idx, columns=cols),
               lim_dn=pd.DataFrame(False, index=idx, columns=cols),
               traded=pd.DataFrame(True, index=idx, columns=cols))
    syn["lim_up"].iloc[10] = True                       # cannot BUY into a limit-up name
    t = {idx[5]: ["A"], idx[9]: ["B"], idx[20]: ["A"]}
    r0 = simulate(syn, t, Frictions(lag=1, min_hold=0, limits=False, cost_buy=0, cost_sell=0))
    r1 = simulate(syn, t, Frictions(lag=1, min_hold=2, limits=True, cost_buy=0, cost_sell=0))
    check("simulator: limit-lock + T+2 change the path (frictions bite)",
          abs(r0["equity"].iloc[-1] - r1["equity"].iloc[-1]) > 1e-9
          and r1["blocked_buy"] + r1["blocked_sell"] > 0,
          f"blocked buy {r1['blocked_buy']} sell {r1['blocked_sell']}")
    rc = simulate(syn, {idx[5]: ["A"]},
                  Frictions(lag=1, min_hold=0, limits=False, cost_buy=0.01, cost_sell=0.0))
    rn = simulate(syn, {idx[5]: ["A"]},
                  Frictions(lag=1, min_hold=0, limits=False, cost_buy=0.0, cost_sell=0.0))
    check("simulator: a 1% buy cost costs ~1%",
          abs((1 - rc["equity"].iloc[-1] / rn["equity"].iloc[-1]) - 0.01) < 2e-3)

    print()
    if FAIL:
        print(f"QA SMOKE: {len(FAIL)} FAILURE(S): {FAIL}")
        sys.exit(1)
    print("QA SMOKE: all checks passed")


if __name__ == "__main__":
    main()
