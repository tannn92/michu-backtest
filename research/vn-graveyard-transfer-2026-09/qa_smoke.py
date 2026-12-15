"""PLUMBING-ONLY smoke test of the port (PREREG §12-3).

The store is incomplete while this runs, so this file is built so that it CANNOT function
as a peek at the answer:

  * for every one of the 9 frozen looks it prints only **plumbing** — rebalance count,
    names per rebalance, annual turnover, blocked buys/sells, forced liquidations — plus
    the **sha256 of the equity series**. It never prints a return, a Sharpe, an excess or
    a drawdown for any candidate alpha. The hash proves the curve exists and is stable
    across re-runs; it reveals nothing about whether the curve went up.
  * the four numbers it DOES print in full — NULL, ORACLE, LAG-SHIFT, COST-MONOTONIC —
    are properties of the SIMULATOR (ported from vn-factors/qa_sim.py), not of any
    candidate. NULL is a random signal; the other three are driven by an oracle signal
    that is deliberately look-ahead and can never be a candidate.

Run:
  .venv/bin/python research/vn-graveyard-transfer-2026-09/qa_smoke.py <scratch> [--relax]

--relax lowers the universe thresholds so the plumbing can be exercised on a store that
does not yet have 50 liquid names with 252 sessions of history. It is a CODE PATH test.
"""
from __future__ import annotations

import hashlib
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "opus5-sweep-2026-08",
                                                "vn-factors")))

import gy_factors as gy                                        # noqa: E402
import harness as H                                            # noqa: E402
import vn_factors as vf                                        # noqa: E402
import vn_store                                                # noqa: E402
from run_factors import Study                                  # noqa: E402
from vn_sim import Frictions, metrics                          # noqa: E402

GROSS = Frictions(lag=1, min_hold=0, limits=False, cost_buy=0.0, cost_sell=0.0, retry=1)


def eq_hash(eq: pd.Series) -> str:
    v = np.round(eq.to_numpy(dtype=float), 10).tobytes()
    return hashlib.sha256(v).hexdigest()[:16]


def main() -> None:
    scratch = sys.argv[1]
    relax = "--relax" in sys.argv

    print("=" * 100)
    print("SMOKE TEST — PLUMBING ONLY. No candidate-alpha performance number is printed.")
    print("PREREG §12-3: nothing here may inform a spec change; any change after this run")
    print("is a DISCLOSED DEVIATION in FINDINGS.")
    print("=" * 100)

    panel = vn_store.build_and_cache(scratch, rebuild="--rebuild" in sys.argv)
    ok, checks = H.data_gate(panel=panel)
    H.print_gate(checks)
    print(f"  => store is {'COMPLETE' if ok else 'INCOMPLETE'} — "
          f"{'TEST may run' if ok else 'TEST is refused; this is a code check only'}\n")

    if relax:
        vf.MIN_NAMES, vf.TOP_N = 10, 40
        vf.MIN_TURNOVER = 1e8
        print(f"*** --relax: MIN_NAMES={vf.MIN_NAMES} TOP_N={vf.TOP_N} "
              f"MIN_TURNOVER={vf.MIN_TURNOVER:.0e} (code-path test only) ***\n")

    st = Study(scratch)
    c = st.p["close"]
    print(f"panel: {c.shape[1]} symbols x {c.shape[0]} sessions "
          f"{c.index[0].date()}..{c.index[-1].date()}")
    uni = st.universe("M", vf.HIST_MOM)
    if len(uni) < 3:
        print(f"!! only {len(uni)} monthly rebalances have enough eligible names — "
              f"re-run with --relax to exercise the code path")
        return
    dates = sorted(uni)
    print(f"monthly rebalances: {len(uni)} ({dates[0].date()}..{dates[-1].date()}), "
          f"median universe {int(np.median([len(v) for v in uni.values()]))} names\n")

    # ---- 1. every frozen look executes end-to-end -------------------------
    print("-" * 100)
    print("1. THE 9 FROZEN LOOKS EXECUTE (plumbing + equity hash; NO performance shown)")
    print("-" * 100)
    print(f"{'look':24s} {'dir':9s} {'rebals':>7s} {'names':>6s} {'turn/yr':>8s} "
          f"{'blkBuy':>7s} {'blkSell':>8s} {'liq':>5s}  equity_sha256")
    for look_id, spec in gy.LOOKS.items():
        try:
            uni_l, sig, longs, shorts = H.build_legs(st, look_id, spec)
        except Exception as exc:                                   # noqa: BLE001
            print(f"{look_id:24s} !! signal build FAILED: {type(exc).__name__}: {exc}")
            continue
        for direction, legs in (("declared", longs), ("mirror", shorts)):
            if not legs:
                print(f"{look_id:24s} {direction:9s} !! no legs formed")
                continue
            res = st.run(legs, H.FR[H.PRIMARY])
            eq = res["equity"]
            names = float(np.mean([len(v) for v in legs.values()]))
            print(f"{look_id:24s} {direction:9s} {len(legs):7d} {names:6.1f} "
                  f"{res['turnover_ann']:8.2f} {res['blocked_buy']:7d} "
                  f"{res['blocked_sell']:8d} {res['forced_liq']:5d}  {eq_hash(eq)}")
        nn = int(sig.notna().sum().sum())
        print(f"{'':24s} {'signal':9s} non-NaN cells {nn:,} · "
              f"coverage {nn / max(int(st.avail.sum().sum()), 1):.1%} of stock-days · "
              f"{spec['formula']}")

    # ---- 2. simulator QA (ported from vn-factors/qa_sim.py) --------------
    print()
    print("-" * 100)
    print("2. SIMULATOR QA — properties of the SIMULATOR, not of any candidate")
    print("-" * 100)
    bench = st.run(vf.ew_universe_targets(uni), GROSS)["equity"]
    bm = metrics(bench)
    print(f"EW-UNIV (gross, lag1): CAGR {bm['cagr']:+7.2%}  Sharpe {bm['sharpe']:+5.2f}")

    exc = []
    for seed in range(20):
        rng = np.random.default_rng(seed)
        tgt = {d: list(rng.choice(n, size=max(len(n) // vf.QUINTILE, 1), replace=False))
               for d, n in uni.items()}
        exc.append(metrics(st.run(tgt, GROSS)["equity"])["cagr"] - bm["cagr"])
    exc = np.array(exc)
    t = exc.mean() / (exc.std(ddof=1) / np.sqrt(len(exc)))
    print(f"NULL random quintile (20 seeds): mean excess {exc.mean():+.2%}/yr  "
          f"sd {exc.std(ddof=1):.2%}  t={t:+.2f}  "
          f"-> {'no look-ahead' if t < 2.5 else '*** POSITIVELY BIASED — LOOK-AHEAD ***'}")

    oracle = gy.oracle_signal(st.p, 21)
    olegs, _ = vf.quantile_legs(oracle, uni, long_high=True)
    om = metrics(st.run(olegs, GROSS)["equity"])
    print(f"ORACLE (next-hold return as the signal): CAGR {om['cagr']:+.2%}  "
          f"-> {'plumbing is live' if om['cagr'] > bm['cagr'] + 0.20 else '*** SIGNAL DOES NOT REACH P&L ***'}")

    print("LAG-SHIFT on the oracle (extra delay must DEGRADE):")
    prev = None
    for extra in (0, 1, 5, 21):
        lg, _ = vf.quantile_legs(oracle.shift(extra), uni, long_high=True)
        m = metrics(st.run(lg, GROSS)["equity"])
        flag = "" if prev is None or m["cagr"] <= prev + 1e-9 else "  <-- NOT monotone"
        print(f"   +{extra:2d}d: CAGR {m['cagr']:+8.2%}{flag}")
        prev = m["cagr"]

    print("COST MONOTONICITY on the oracle (net must fall as costs rise):")
    prev = None
    for key in ("cheap25", "base35", "exp50", "x2_70"):
        m = metrics(st.run(olegs, H.FR[key])["equity"])
        flag = "" if prev is None or m["cagr"] <= prev + 1e-9 else "  <-- NOT monotone"
        print(f"   {key:8s}: CAGR {m['cagr']:+8.2%}{flag}")
        prev = m["cagr"]

    a = st.run(olegs, GROSS)["equity"].pct_change().dropna()
    b = vf.ls_spread(st.p, olegs, {d: [] for d in olegs}).reindex(a.index).fillna(0.0)
    print(f"ACCOUNTING: sim vs independent weight-replication daily corr = {a.corr(b):.4f}  "
          f"(mean diff {float((a - b).mean()):+.6f}/day)")

    # ---- 3. gate machinery executes --------------------------------------
    print()
    print("-" * 100)
    print("3. GATE MACHINERY EXECUTES (structural values only, no candidate excess)")
    print("-" * 100)
    lowvol_l, _ = vf.quantile_legs(gy.sig_vol(st.p), uni, q=vf.QUINTILE, long_high=False)
    mom_sig = gy.sig_mom(st.p)
    _, _, bab_l, _ = H.build_legs(st, "L1_BAB_lowbeta", gy.LOOKS["L1_BAB_lowbeta"])
    print(f"R1 overlap(BAB long, lowvol long)          = {gy.membership_overlap(bab_l, lowvol_l):.1%}")
    print(f"R2 rank-corr(nearhigh252, mom252-21)       = "
          f"{gy.xs_rank_corr(gy.sig_nearhigh(st.p), mom_sig, uni):+.3f}")
    print(f"R2 rank-corr(upfrac20,   mom252-21)        = "
          f"{gy.xs_rank_corr(gy.sig_upfrac(st.p), mom_sig, uni):+.3f}")
    print(f"R3 rank-corr(amihud20, -turnover60)        = "
          f"{gy.xs_rank_corr(gy.sig_amihud(st.p), gy.ctl_invturn(st.p), uni):+.3f}")
    print(f"D1 rank-corr(max20,    ivol126)            = "
          f"{gy.xs_rank_corr(gy.sig_max(st.p), gy.ctl_ivol(st.p), uni):+.3f}")

    print()
    print("=" * 100)
    print("SMOKE COMPLETE. Nothing above is evidence about any hypothesis in PREREG §2.")
    print("=" * 100)


if __name__ == "__main__":
    main()
