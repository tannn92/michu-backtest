"""POST-TEST diagnostics for `vn-flow-fundamental-2026-09` — DOWNGRADE-ONLY.

Run AFTER `harness.py` has executed the frozen PREREG once. Nothing here can promote a
verdict: every cell exists to attack a look that already scored, or to name the mechanism
behind a result the pass-bar already recorded. Anything that looks like a new candidate
(E2's participation book, E3's non-financial B/M, E7's composite) is labelled as a NEW
LOOK and is quarantined — it may only be pursued by a NEW pre-registration.

    .venv/bin/python research/vn-flow-fundamental-2026-09/g2_extra.py <scratch>
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
# NOTE the order: `vn-graveyard-transfer-2026-09` also contains a `harness.py`, so this
# campaign's directory must sit FIRST on sys.path or `import harness` resolves to that one.
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..",
                                                "vn-graveyard-transfer-2026-09")))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "opus5-sweep-2026-08",
                                                "vn-factors")))
sys.path.insert(0, HERE)

import gy_factors as gy                                              # noqa: E402
import harness as H                                                  # noqa: E402
import vn_factors as vf                                              # noqa: E402
import vnff_data as vd                                               # noqa: E402
import vnff_signals as vs                                            # noqa: E402
from run_factors import Study                                        # noqa: E402
from vn_sim import yearly_full                                       # noqa: E402

OUT: list[str] = []


def out(m: str = "") -> None:
    print(m, flush=True)
    OUT.append(m)


def main() -> None:
    scratch = sys.argv[1]
    st = Study(scratch)
    cal = st.cal
    s0, cut, end = H.SPLIT_START, H.SPLIT_CUT, H.SPLIT_END
    fr = H.FR[H.PRIMARY]

    uni_m = H.base_universe(st, "M")
    uni_q = H.base_universe(st, "Q")
    names = sorted({s for v in uni_m.values() for s in v} |
                   {s for v in uni_q.values() for s in v})
    fo = vd.load_foreign(cal, names, verbose=False)
    fu = vd.load_fundamentals(cal, names, verbose=False)
    nv, has = fo["net_val"], fo["has_data"]
    has60 = has & H.shift_mask(has, 60)
    nonfin = fu["is_nonfin"]

    sig = {
        "A1_fnet60_adv": vs.sig_fnet_adv(st.p, nv),
        "B2_gpoa": vs.sig_gpoa(st.p, fu),
        "B3_bm": vs.sig_bm(st.p, fu),
        "B4_accrual": vs.sig_accrual(st.p, fu),
    }
    pool_A = H.pool_from(uni_m, [has60], sig=sig["A1_fnet60_adv"])
    pool_BALL = H.pool_from(uni_q, [], sig=sig["B3_bm"])
    pool_BNF = {k: v for k, v in H.pool_from(uni_q, [nonfin], sig=sig["B2_gpoa"]).items()}
    pool_B4 = H.pool_from(uni_q, [nonfin], sig=sig["B4_accrual"])

    ew = {"A1": H.ew_equity(st, pool_A), "B3": H.ew_equity(st, pool_BALL),
          "B2": H.ew_equity(st, pool_BNF), "B4": H.ew_equity(st, pool_B4)}
    ix = vf.index_equity(st.p, s0, end)

    def book(sig_, pool, long_high=True, q=5):
        lo, sh = vf.quantile_legs(sig_, pool, q=q, long_high=long_high)
        return st.run(lo, fr)["equity"], st.run(sh, fr)["equity"], lo

    eq_b3, eq_b3m, legs_b3 = book(sig["B3_bm"], pool_BALL)
    eq_b4, _, legs_b4 = book(sig["B4_accrual"], pool_B4, long_high=False)
    eq_b2, _, legs_b2 = book(sig["B2_gpoa"], pool_BNF)
    eq_a1, eq_a1m, legs_a1 = book(sig["A1_fnet60_adv"], pool_A)

    # =====================================================================
    out("=" * 100)
    out("E1 — YEAR-STRIP. Every look's TEST excess after removing its best calendar")
    out("     year(s). The frozen crash-strip removes 20 DAYS; it cannot remove a REGIME.")
    out("=" * 100)

    def ex_excluding(eq, bench, a, b, drop_years) -> float:
        pr = H._slice(eq, a, b).pct_change().dropna()
        br = H._slice(bench, a, b).pct_change().dropna()
        j = pd.concat([pr.rename("p"), br.rename("b")], axis=1).dropna()
        d = j["p"] - j["b"]
        d = d[~d.index.year.isin(drop_years)]
        return float(d.mean() * 252)

    for tag, eq, bench in (("B3_bm", eq_b3, ew["B3"]), ("B4_accrual", eq_b4, ew["B4"]),
                           ("B2_gpoa", eq_b2, ew["B2"])):
        full = ex_excluding(eq, bench, cut, end, [])
        no2021 = ex_excluding(eq, bench, cut, end, [2021])
        no2021_20 = ex_excluding(eq, bench, cut, end, [2020, 2021])
        tr_full = ex_excluding(eq, bench, s0, cut, [])
        tr_no17 = ex_excluding(eq, bench, s0, cut, [2017])
        out(f"  {tag:12s} TEST mean-daily-ann  full {full:+7.2%}  ex-2021 {no2021:+7.2%}  "
            f"ex-2020&21 {no2021_20:+7.2%}   |   TRAIN full {tr_full:+7.2%}  "
            f"ex-2017 {tr_no17:+7.2%}")
    out("  (mean-daily-annualised, so it differs slightly from the CAGR-difference the "
        "pass-bar used; the comparison across columns is what matters)")

    out("\n  per-year excess of the two survivors, TEST window only:")
    for tag, eq, bench in (("B3_bm", eq_b3, ew["B3"]), ("B4_accrual", eq_b4, ew["B4"])):
        ya, yb = yearly_full(eq), yearly_full(bench)
        d = (ya - yb).dropna()
        d = d[d.index >= 2019]
        out(f"   {tag:12s} " + " ".join(f"{y}:{v:+.0%}" for y, v in d.items()) +
            f"   positive years {int((d > 0).sum())}/{len(d)}")

    # =====================================================================
    out("\n" + "=" * 100)
    out("E2 — [NEW LOOK, QUARANTINED] both legs of A1 beat the pool in TRAIN (+7.9 / +7.3")
    out("     vs null -3.3). That shape says the MAGNITUDE of foreign participation, not")
    out("     its direction, is what separates names. Test: rank by |A1|.")
    out("=" * 100)
    absa1 = sig["A1_fnet60_adv"].abs()
    eq_abs, eq_absm, _ = book(absa1, pool_A)
    for tag, e in (("|flow| HIGH (participation)", eq_abs),
                   ("|flow| LOW  (ignored names)", eq_absm),
                   ("A1 declared (net BUY)", eq_a1), ("A1 mirror (net SELL)", eq_a1m)):
        out(f"  {tag:30s} TRAIN ex {H.cagr_ex(e, ew['A1'], max(e.index[0], s0), cut):+7.2%}"
            f"   TEST ex {H.cagr_ex(e, ew['A1'], cut, end):+7.2%}"
            f"   vs INDEX (TEST) {H.cagr_ex(e, ix, cut, end):+7.2%}")

    out("\n  E2b — before anyone calls that an alpha: is |flow| just size / liquidity /")
    out("        low-vol wearing a foreign-flow name?")
    vol_ = vs.ctl_lowvol(st.p)
    mcap_ = vs.mcap_frame(st.p, fu)
    out(f"    rank-corr(|A1|, log mcap)      {gy.xs_rank_corr(absa1, np.log(mcap_), pool_A):+.3f}")
    out(f"    rank-corr(|A1|, log medturn60) {gy.xs_rank_corr(absa1, vs.ctl_attention(st.medturn), pool_A):+.3f}")
    out(f"    rank-corr(|A1|, vol126)        {gy.xs_rank_corr(absa1, vol_, pool_A):+.3f}")
    lo_abs, _ = vf.quantile_legs(absa1, pool_A, q=5, long_high=True)
    lo_lv_a, hi_lv_a = vf.quantile_legs(vol_, pool_A, q=5, long_high=False)
    out(f"    overlap(|A1| HIGH, LOW-vol quintile)  {gy.membership_overlap(lo_abs, lo_lv_a):5.1%}")
    out(f"    overlap(|A1| HIGH, HIGH-vol quintile) {gy.membership_overlap(lo_abs, hi_lv_a):5.1%}")
    res_abs = vs.residualize(absa1, [vs.ctl_mom_mid(st.p), vs.ctl_mom_fast(st.p),
                                     np.log(mcap_), vs.ctl_attention(st.medturn)], pool_A)
    rpa = {d: [x for x in nm if np.isfinite(res_abs.at[d, x])] for d, nm in pool_A.items()}
    rpa = {d: v for d, v in rpa.items() if len(v) >= H.MIN_POOL}
    e_abs_res, _, _ = book(res_abs, rpa)
    w_abs_res = H.ew_equity(st, rpa)
    out(f"    |A1| residualised on mom126+mom21+log mcap+attention: "
        f"TRAIN ex {H.cagr_ex(e_abs_res, w_abs_res, max(e_abs_res.index[0], s0), cut):+7.2%}"
        f"   TEST ex {H.cagr_ex(e_abs_res, w_abs_res, cut, end):+7.2%}")

    # =====================================================================
    out("\n" + "=" * 100)
    out("E3 — B3 COMPOSITION. B3 is the only look whose pool keeps banks/brokers/insurers.")
    out("     Is 'VN value' a bank bet?")
    out("=" * 100)
    shares_fin = []
    for d, nm in legs_b3.items():
        v = [1.0 - float(nonfin.at[d, s]) if s in nonfin.columns else np.nan for s in nm]
        shares_fin.append(np.nanmean(v))
    poolshare = []
    for d, nm in pool_BALL.items():
        v = [1.0 - float(nonfin.at[d, s]) if s in nonfin.columns else np.nan for s in nm]
        poolshare.append(np.nanmean(v))
    out(f"  financial-sector share of the B3 long leg: {np.nanmean(shares_fin):.1%} "
        f"(the pool it is drawn from: {np.nanmean(poolshare):.1%})")

    p_nf = H.pool_from(uni_q, [nonfin], sig=sig["B3_bm"])
    eq_nf, _, _ = book(sig["B3_bm"], p_nf)
    ew_nf = H.ew_equity(st, p_nf)
    out(f"  [NEW LOOK, QUARANTINED] B/M on NON-FINANCIALS only: "
        f"TRAIN ex {H.cagr_ex(eq_nf, ew_nf, max(eq_nf.index[0], s0), cut):+7.2%}   "
        f"TEST ex {H.cagr_ex(eq_nf, ew_nf, cut, end):+7.2%}   "
        f"(pool median size {int(np.median([len(v) for v in p_nf.values()]))})")

    p_fin = {}
    for d, nm in pool_BALL.items():
        keep = [s for s in nm if s in nonfin.columns and not bool(nonfin.at[d, s])]
        if len(keep) >= 12:
            p_fin[d] = keep
    if p_fin:
        eq_fin = st.run(vf.ew_universe_targets(p_fin), fr)["equity"]
        out(f"  EW of the FINANCIAL names inside the pool (sector reference): "
            f"TRAIN {H._met(eq_fin, max(eq_fin.index[0], s0), cut)['cagr']:+7.2%}   "
            f"TEST {H._met(eq_fin, cut, end)['cagr']:+7.2%}   "
            f"(pool EW TEST {H._met(ew['B3'], cut, end)['cagr']:+7.2%}, "
            f"index TEST {H._met(ix, cut, end)['cagr']:+7.2%})")

    # =====================================================================
    out("\n" + "=" * 100)
    out("E4 — NAME CONCENTRATION. One name carrying the book is a red flag (ARCHITECTURE")
    out("     G2-d). Drop the most-held names from the pool and re-run.")
    out("=" * 100)
    for tag, legs, sig_, pool, lh, ewb in (
            ("B3_bm", legs_b3, sig["B3_bm"], pool_BALL, True, "B3"),
            ("B4_accrual", legs_b4, sig["B4_accrual"], pool_B4, False, "B4")):
        held = pd.Series(0, dtype=int)
        test_legs = {d: v for d, v in legs.items() if d >= cut}
        for d, nm in test_legs.items():
            for s in nm:
                held[s] = held.get(s, 0) + 1
        held = held.sort_values(ascending=False)
        top = list(held.index[:5])
        out(f"  {tag}: most-held names in TEST ({len(test_legs)} rebalances): " +
            " ".join(f"{s}({n})" for s, n in held.head(8).items()))
        p2 = {d: [s for s in nm if s not in top] for d, nm in pool.items()}
        p2 = {d: v for d, v in p2.items() if len(v) >= H.MIN_POOL}
        e2, _, _ = book(sig_, p2, long_high=lh)
        w2 = H.ew_equity(st, p2)
        out(f"    drop the 5 most-held names from the POOL entirely: "
            f"TRAIN ex {H.cagr_ex(e2, w2, max(e2.index[0], s0), cut):+7.2%}   "
            f"TEST ex {H.cagr_ex(e2, w2, cut, end):+7.2%}")

    # =====================================================================
    out("\n" + "=" * 100)
    out("E5 — IS VN 'VALUE' JUST THE LOTTERY/VOL AXIS INVERTED? The graveyard campaign")
    out("     found VN pays for AVOIDING high realised vol. Overlap + a vol-neutral cut.")
    out("=" * 100)
    vol = vs.ctl_lowvol(st.p)
    for tag, legs, pool in (("B3_bm", legs_b3, pool_BALL), ("B4_accrual", legs_b4, pool_B4),
                            ("B2_gpoa", legs_b2, pool_BNF)):
        lo_lv, hi_lv = vf.quantile_legs(vol, pool, q=5, long_high=False)
        out(f"  {tag:12s} overlap with LOW-vol quintile {gy.membership_overlap(legs, lo_lv):5.1%}"
            f"   with HIGH-vol quintile {gy.membership_overlap(legs, hi_lv):5.1%}")
    res = vs.residualize(sig["B3_bm"], [vol], pool_BALL)
    rp = {d: [x for x in nm if np.isfinite(res.at[d, x])] for d, nm in pool_BALL.items()}
    rp = {d: v for d, v in rp.items() if len(v) >= H.MIN_POOL}
    e3, _, _ = book(res, rp)
    w3 = H.ew_equity(st, rp)
    out(f"  B3 residualised on vol126 only: TRAIN ex "
        f"{H.cagr_ex(e3, w3, max(e3.index[0], s0), cut):+7.2%}   "
        f"TEST ex {H.cagr_ex(e3, w3, cut, end):+7.2%}")

    # =====================================================================
    out("\n" + "=" * 100)
    out("E6 — WHAT THE OWNER WOULD ACTUALLY HOLD. Money on 100 trieu VND, and the risk.")
    out("=" * 100)
    for tag, eq, bench in (("B3_bm (value)", eq_b3, ew["B3"]),
                           ("B4_accrual", eq_b4, ew["B4"]),
                           ("B2_gpoa", eq_b2, ew["B2"])):
        for lbl, a, b in (("TRAIN 2009-2019", s0, cut), ("TEST 2019-2026", cut, end),
                          ("FULL 2009-2026", s0, end)):
            m = H._met(eq, a, b)
            mi = H._met(ix, a, b)
            mult = (1 + m["cagr"]) ** ((b - a).days / 365.25)
            multi = (1 + mi["cagr"]) ** ((b - a).days / 365.25)
            out(f"  {tag:16s} {lbl:16s} CAGR {m['cagr']:+7.2%}  Sharpe {m['sharpe']:+5.2f}"
                f"  maxDD {m['maxdd']:7.1%}   100tr -> {100*mult:7.0f}tr   "
                f"(VN-Index {mi['cagr']:+6.2%}, maxDD {mi['maxdd']:6.1%}, "
                f"100tr -> {100*multi:5.0f}tr)")
        out("")
    n_names = int(np.median([len(v) for v in legs_b3.values()]))
    out(f"  B3 book size: median {n_names} names, turnover "
        f"{st.run(legs_b3, fr)['turnover_ann']:.1f}x/yr "
        f"=> a name is replaced about every {1/max(st.run(legs_b3, fr)['turnover_ann'],1e-9)*12:.0f} months")

    # =====================================================================
    out("\n" + "=" * 100)
    out("E7 — [NEW LOOK, QUARANTINED] the three fundamental survivors are nearly")
    out("     orthogonal (R4 overlap 10-20%). What does an equal-weight blend do?")
    out("=" * 100)
    common = sorted(set(pool_BNF) & set(pool_BALL) & set(pool_B4))
    blend = {}
    for d in common:
        nm = sorted(set(pool_BNF[d]) & set(pool_BALL[d]) & set(pool_B4[d]))
        if len(nm) < H.MIN_POOL:
            continue
        r = (sig["B3_bm"].loc[d, nm].rank(pct=True)
             + sig["B2_gpoa"].loc[d, nm].rank(pct=True)
             + (-sig["B4_accrual"].loc[d, nm]).rank(pct=True))
        blend[d] = r.dropna()
    bframe = pd.DataFrame(np.nan, index=cal, columns=st.p["close"].columns)
    for d, r in blend.items():
        bframe.loc[d, r.index] = r.to_numpy()
    bpool = {d: list(r.index) for d, r in blend.items() if len(r) >= H.MIN_POOL}
    eq_bl, _, legs_bl = book(bframe, bpool)
    ew_bl = H.ew_equity(st, bpool)
    out(f"  blend(B2+B3+B4 ranks): TRAIN ex {H.cagr_ex(eq_bl, ew_bl, max(eq_bl.index[0], s0), cut):+7.2%}"
        f"   TEST ex {H.cagr_ex(eq_bl, ew_bl, cut, end):+7.2%}"
        f"   TEST vs INDEX {H.cagr_ex(eq_bl, ix, cut, end):+7.2%}")
    m = H._met(eq_bl, cut, end)
    out(f"  blend TEST: CAGR {m['cagr']:+.2%}  Sharpe {m['sharpe']:+.2f}  maxDD {m['maxdd']:.1%}"
        f"   ({int(np.median([len(v) for v in legs_bl.values()]))} names, "
        f"turnover {st.run(legs_bl, fr)['turnover_ann']:.1f}x/yr)")
    out("  ^ QUARANTINED: this is a 9th look invented after seeing the 8. It is reported so")
    out("    the FINDINGS can say what a combination would have done, and it is NOT a")
    out("    candidate — promoting it would need a new PREREG and its own multiplicity.")

    # =====================================================================
    out("\n" + "=" * 100)
    out("E8 — DSR SENSITIVITY for B3 (the only look near the bar) at several honest")
    out("     trial counts (rule 7j: independent looks, both ways of counting).")
    out("=" * 100)
    from hlbot.backtest.deflated_sharpe import deflated_sharpe_ratio
    exs = {}
    for tag, eq, bench in (("A1", eq_a1, ew["A1"]), ("A1m", eq_a1m, ew["A1"]),
                           ("B2", eq_b2, ew["B2"]), ("B3", eq_b3, ew["B3"]),
                           ("B3m", eq_b3m, ew["B3"]), ("B4", eq_b4, ew["B4"])):
        exs[tag] = H._excess_series(eq, bench, cut, end)
    trials = [float(v.mean() / v.std()) for v in exs.values() if v.std() > 0]
    for n in (8, 16, 25, 50):
        d = deflated_sharpe_ratio(list(exs["B3"].dropna()), trials, n_trials=n)
        out(f"  B3 n_trials={n:3d}: SR_hat {d.sr_hat:+.4f}  sr0 {d.sr0:+.4f}  "
            f"PSR {d.psr_vs_zero:.3f}  DSR {d.dsr:.3f}  -> {'PASS' if d.dsr > 0.95 else 'FAIL'}")
    out("  n=8 is the frozen bar (8 primary looks). n=16 adds the mirrors. n=25 and n=50 are")
    out("  wider budgets shown for context only - the frozen number is the n=8 one.")

    with open(os.path.join(HERE, "out_g2_extra.txt"), "w") as fh:
        fh.write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
