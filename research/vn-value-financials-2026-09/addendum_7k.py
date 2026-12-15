"""POST-TEST ADDENDUM (disclosed) — three downgrade-only checks the frozen run implied.

    .venv/bin/python research/vn-value-financials-2026-09/addendum_7k.py <scratch>

1. **Rule 7k, properly.** The frozen null N1 redraws k_d names every quarter and therefore
   turns over 5.45x/yr against the book's 2.43x/yr. Under 35bps that hands the null roughly
   1pp/yr of imaginary friction — the exact error that let `vn-pead` print BAR-A 4/4 on a dead
   book. N1b is a STICKY null with the same draw rule but a retention rate calibrated so its
   realised turnover matches the book's. Raising the null mean can only LOWER the verdict.
2. **Minimum detectable effect.** With the null's own dispersion, how large would a selection
   edge have had to be for TRAIN to see it at z = 2? This is what "TRAIN says nothing" means.
3. **Is the TEST half itself one episode?** TEST split at its own midpoint.

Nothing here can raise a verdict; it is recorded in DISCLOSURES §5 and FINDINGS §9.
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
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
from vn_sim import ANN, Frictions                                    # noqa: E402

RHO_GRID = (0.0, 0.4, 0.5, 0.6, 0.7, 0.8)
SEEDS = 200
LINES: list[str] = []


def out(m=""):
    print(m, flush=True)
    LINES.append(m)


def sticky_targets(pool, k_of, rho, seed):
    """Keep round(rho * k_d) of the previous holding that is still in the pool; fill the
    rest at random. rho = 0 reproduces the frozen N1 exactly."""
    rng = np.random.default_rng(seed)
    prev, tgt = [], {}
    for d in sorted(pool):
        names, k = pool[d], k_of[d]
        keep = [s for s in prev if s in names]
        n_keep = min(int(round(rho * k)), len(keep), k)
        held = list(rng.choice(keep, size=n_keep, replace=False)) if n_keep else []
        rest = [s for s in names if s not in held]
        add = list(rng.choice(rest, size=min(k - len(held), len(rest)), replace=False))
        tgt[d] = held + add
        prev = tgt[d]
    return tgt


def main():
    scratch = sys.argv[1]
    vv.build_panel(scratch)
    st = Study(scratch)
    cal, cols = st.cal, st.p["close"].columns
    qd = H.q_rebal_dates(cal)
    uni = vf.universe_at(st.elig(vf.HIST_MOM), st.medturn, qd, top_n=H.TOP_N)
    names = sorted({s for v in uni.values() for s in v})
    fu = vd.load_fundamentals(cal, names, verbose=False)
    ex_ = vv.load_sector_and_bankitems(cal, names, verbose=False)
    bm = vs.sig_bm(st.p, fu)
    pool = H.make_pool(uni, ex_["is_fin"], bm, H.MIN_POOL)
    k_of = H.k_of_pool(pool)
    fr = H.FR[H.PRIMARY]

    lo, _, _ = H.topk_legs(bm.reindex(columns=cols), pool, k_of, True)
    rb = st.run(lo, fr)
    eqb = rb["equity"]
    W = cal[(cal >= eqb.index[1]) & (cal <= H.SPLIT_END)]
    a0, cut, end = W[0], H.SPLIT_CUT, H.SPLIT_END
    rbook = eqb.pct_change().reindex(W).fillna(0.0)
    rpool = st.run(vf.ew_universe_targets(pool), fr)["equity"].pct_change().reindex(W).fillna(0.0)
    book_turn = rb["turnover_ann"]

    out("=" * 100)
    out("POST-TEST ADDENDUM — rule 7k turnover-matched null, power, TEST-half split")
    out("=" * 100)
    out(f"book turnover {book_turn:.2f}x/yr   (BM-F pool {st.run(vf.ew_universe_targets(pool), fr)['turnover_ann']:.2f}x/yr)")

    # --- 1. calibrate rho -------------------------------------------------
    out("\n1. STICKY NULL N1b — retention rho calibrated to the BOOK's realised turnover")
    cal_rows = []
    for rho in RHO_GRID:
        t = np.mean([st.run(sticky_targets(pool, k_of, rho, s), fr)["turnover_ann"]
                     for s in range(8)])
        cal_rows.append((rho, t))
        out(f"   rho {rho:.1f} -> null turnover {t:.2f}x/yr  (book {book_turn:.2f})")
    rho_star = min(cal_rows, key=lambda r: abs(r[1] - book_turn))[0]
    out(f"   => rho* = {rho_star:.1f} (closest realised turnover to the book)")

    res = {}
    for lbl, rho in (("N1 (frozen, rho=0)", 0.0), (f"N1b sticky rho={rho_star:.1f}", rho_star)):
        tr, te, str_tr, str_te, turns = [], [], [], [], []
        for s in range(SEEDS):
            rr = st.run(sticky_targets(pool, k_of, rho, s), fr)
            turns.append(rr["turnover_ann"])
            rn = rr["equity"].pct_change().reindex(W).fillna(0.0)
            for acc, sacc, (a, b) in ((tr, str_tr, (a0, cut)), (te, str_te, (cut, end))):
                e = H.ex_series(rn, rpool, a, b)
                acc.append(H.ann_mean(e))
                sacc.append(H.crash_strip(e))
        res[lbl] = dict(train=(np.nanmean(tr), np.nanstd(tr, ddof=1)),
                        test=(np.nanmean(te), np.nanstd(te, ddof=1)),
                        s_train=(np.nanmean(str_tr), np.nanstd(str_tr, ddof=1)),
                        s_test=(np.nanmean(str_te), np.nanstd(str_te, ddof=1)),
                        turn=np.mean(turns))
    b_tr = H.ann_mean(H.ex_series(rbook, rpool, a0, cut))
    b_te = H.ann_mean(H.ex_series(rbook, rpool, cut, end))
    b_str = H.crash_strip(H.ex_series(rbook, rpool, cut, end))
    out(f"\n   book selection: TRAIN {b_tr:+.2%} · TEST {b_te:+.2%} · TEST crash-strip {b_str:+.2%}")
    out(f"   {'null':22s} {'turn':>6s} {'TRAIN mu':>9s} {'sd':>6s} {'z_book':>7s} "
        f"{'TEST mu':>9s} {'sd':>6s} {'z_book':>7s} {'stripTE mu':>11s} {'z_strip':>8s}")
    for lbl, v in res.items():
        zt = (b_tr - v["train"][0]) / v["train"][1]
        ze = (b_te - v["test"][0]) / v["test"][1]
        zs = (b_str - v["s_test"][0]) / v["s_test"][1]
        out(f"   {lbl:22s} {v['turn']:6.2f} {v['train'][0]:+9.2%} {v['train'][1]:6.2%} "
            f"{zt:+7.2f} {v['test'][0]:+9.2%} {v['test'][1]:6.2%} {ze:+7.2f} "
            f"{v['s_test'][0]:+11.2%} {zs:+8.2f}")
    dead = {lbl: abs(b_tr - v["train"][0]) < v["train"][1] for lbl, v in res.items()}
    out(f"   TRAIN dead zone under each null: " + ", ".join(f"{k}: {v}" for k, v in dead.items()))

    # --- 2. minimum detectable effect ------------------------------------
    out("\n2. MINIMUM DETECTABLE EFFECT (what TRAIN could ever have seen)")
    for lbl, v in res.items():
        out(f"   {lbl:22s} TRAIN MDE at z=2: {v['train'][0] + 2*v['train'][1]:+.2%}/yr  "
            f"· TEST MDE: {v['test'][0] + 2*v['test'][1]:+.2%}/yr")
    out(f"   observed selection TRAIN {b_tr:+.2%} · TEST {b_te:+.2%}")

    # --- 3. is the TEST half itself one episode? -------------------------
    out("\n3. IS THE TEST HALF ITSELF ONE EPISODE? (TEST split at its own midpoint)")
    mid = W[(W > cut)][len(W[W > cut]) // 2]
    for lbl, (a, b) in (("TEST-1st", (cut, mid)), ("TEST-2nd", (mid, end))):
        e = H.ann_mean(H.ex_series(rbook, rpool, a, b))
        ei = H.ann_mean(H.ex_series(rbook,
                                    (st.p["index"].pct_change() + 0.015 / ANN).reindex(W).fillna(0.0),
                                    a, b))
        out(f"   {lbl} {a.date()}..{b.date()}: selection {e:+.2%}/yr · vs VN-Index {ei:+.2%}/yr")
    for y0, y1 in ((2020, 2021), (2022, 2023), (2024, 2026)):
        e = H.ex_series(rbook, rpool, cut, end)
        e = e[(e.index.year >= y0) & (e.index.year <= y1)]
        out(f"   sub-window {y0}-{y1}: selection {H.ann_mean(e):+.2%}/yr")

    with open(os.path.join(HERE, "out_addendum_7k.txt"), "w") as fh:
        fh.write("\n".join(LINES) + "\n")


if __name__ == "__main__":
    main()
