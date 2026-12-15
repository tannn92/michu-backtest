"""POST-TEST CORRECTION of the zero-line, and the diagnostics that depend on it.

WHY THIS FILE EXISTS (see DISCLOSURES §3, deviation D1). PREREG §6.5 froze the matched
null as "at each rebalance the null holds the same number of names, drawn at random from
the event-active set of that same rebalance". Implemented literally, that null **redraws
its entire book every week**, so it pays ~100x/yr of turnover against the real book's
17.8x/yr. It is therefore not a zero-line at all: it measures the cost of churning, and
the real book beats it by construction. The frozen null returns -8.3%/yr (TRAIN) and
-11.5%/yr (TEST) where the equal-weight basket of the same announcers returns +3.1% and
+2.3%.

This script rebuilds the null the way rule 7g intends and the way the parent campaigns
implemented it — **matched on entries, not on rebalances**: for every ISO week, it draws
the SAME NUMBER OF NEW ENTRIES the real book took that week, at random from the events
that were announced that week, and holds them with the identical H / next-announcement
exit. Same turnover, same names-per-week, same frictions; only the selection is random.

It can only make the verdict WORSE (the corrected null is much harder to beat), which is
what "downgrade-only" means in ARCHITECTURE §E-G2. No frozen formula, signal, universe,
split or pass-bar threshold is changed.

    .venv/bin/python research/vn-pead-2026-09/null_fix.py <scratch>
"""
from __future__ import annotations

import glob
import json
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
import vn_store                                                      # noqa: E402
import vnff_data as vd                                               # noqa: E402
from run_factors import Study                                        # noqa: E402
from vn_sim import ANN, Frictions, metrics                           # noqa: E402

FR = {"base35": Frictions(lag=1, min_hold=2, limits=True, cost_buy=0.00125, cost_sell=0.00225),
      "x2_70": Frictions(lag=1, min_hold=2, limits=True, cost_buy=0.0025, cost_sell=0.0045)}
N_SEEDS = 50
STRIP_K = 20
SPLIT_CUT = pd.Timestamp("2022-06-30")
SPLIT_END = pd.Timestamp("2026-08-28")

OUT: list[str] = []


def out(m=""):
    print(m, flush=True)
    OUT.append(m)


def ann_mean(s):
    return float(s.mean() * ANN) if len(s) > 20 else float("nan")


def strip(s, k=STRIP_K):
    return float(s.drop(s.nlargest(k).index).mean() * ANN) if len(s) > k else float("nan")


def main():
    scratch = sys.argv[1]
    st = Study(scratch)
    cal = st.cal
    n_sess = len(cal)
    panel = st.p
    cols = panel["close"].columns
    ixs = panel["index"].astype(float)

    fin_syms = sorted(os.path.basename(p) for p in glob.glob(os.path.join(vd.FIN_ROOT, "*"))
                      if os.path.isdir(p))
    ev = pdta.build_events(fin_syms, verbose=False)
    ev = pdta.attach_sessions(ev, cal, "eff_date")
    ev = ev[(ev["lag_days"] >= pl.LAG_MIN) & (ev["lag_days"] <= pl.LAG_MAX) & (ev["i_t"] > 0)]
    ev = ev.sort_values(["t", "symbol"]).reset_index(drop=True)
    ev["i_next"] = pl.next_event_index(ev, n_sess)
    uni_m = st.universe("M", vf.HIST_MOM)
    ev["in_pool"] = pl.pool_membership(ev, cal, uni_m)

    # the two price features the corrected scoring needs
    C = panel["close"].to_numpy(dtype=float)
    IXC = ixs.reindex(cal).to_numpy(dtype=float)
    cidx = {s: j for j, s in enumerate(cols)}
    jj = np.array([cidx.get(s, -1) for s in ev["symbol"]])
    it = ev["i_t"].to_numpy()
    m20 = np.full(len(ev), np.nan)
    for n in np.nonzero(jj >= 0)[0]:
        i, j = int(it[n]), int(jj[n])
        if i >= 20 and np.isfinite(C[i, j]) and np.isfinite(C[i - 20, j]) and C[i - 20, j] > 0:
            m20[n] = (C[i, j] / C[i - 20, j] - 1.0) - (IXC[i] / IXC[i - 20] - 1.0)
    ev["mom20"] = m20
    R = panel["ret"].to_numpy(dtype=float)
    IX = ixs.reindex(cal).pct_change().to_numpy(dtype=float)
    c3 = np.full(len(ev), np.nan)
    for n in np.nonzero(jj >= 0)[0]:
        i, j = int(it[n]), int(jj[n])
        if i >= 2 and np.isfinite(R[i - 2:i + 1, j]).all() and np.isfinite(IX[i - 2:i + 1]).all():
            c3[n] = float(np.sum(R[i - 2:i + 1, j] - IX[i - 2:i + 1]))
    ev["car3"] = c3
    ev["ann_year"] = ev["t"].dt.year
    med_lag = (ev[ev["in_pool"]].groupby(["ann_year", "quarter"])["lag_days"]
               .median().rename("med_lag").reset_index())
    med_lag["ann_year"] = med_lag["ann_year"] + 1
    ev = ev.merge(med_lag, on=["ann_year", "quarter"], how="left")
    ev["early"] = -(ev["lag_days"] - ev["med_lag"])
    ev = ev.sort_values(["t", "symbol"]).reset_index(drop=True)

    W0 = ev.loc[ev["in_pool"] & ev["has_publish"], "t"].min()
    evq = ev[ev["in_pool"] & ev["has_publish"] & (ev["t"] >= W0)].sort_values(
        ["t", "symbol"]).reset_index(drop=True)
    for tag, c in (("S1_sue", "sue"), ("S4_early", "early"), ("PRICE_mom20", "mom20")):
        evq[f"rk_{tag}"] = pl.rank_in_cohort(evq, c)
    rebal = [d for d in vf._rebal_dates(cal, "W") if d >= W0]
    evq["week"] = evq["t"].dt.to_period("W").astype(str)

    def book(rank_col, side="long", hold=pl.H_PRIMARY, frk="base35", sub=None):
        e = evq if sub is None else sub
        rk = e[rank_col]
        sel = e[(rk >= pl.LONG_Q) if side == "long" else (rk <= pl.MIRROR_Q)]
        sel = sel[sel[rank_col].notna()]
        act = pl.active_sets(sel, hold, n_sess)
        res = pl.run_book(st, pl.targets_from_active(act, rebal, cal), FR[frk], rebal)
        res["sel"] = sel
        return res

    L1 = book("rk_S1_sue")
    W = cal[(cal >= L1["ret"].index[0]) & (cal <= SPLIT_END)]

    def halves(r):
        r = r.reindex(W).fillna(0.0)
        return (ann_mean(r[r.index <= SPLIT_CUT]), ann_mean(r[r.index > SPLIT_CUT]),
                strip(r[r.index > SPLIT_CUT]))

    # ---- Z1 (turnover-comparable announcer basket) ------------------------
    act_pool = pl.active_sets(evq[evq["rk_S1_sue"].notna()], pl.H_PRIMARY, n_sess)
    Z1 = pl.run_book(st, pl.targets_from_active(act_pool, rebal, cal), FR["base35"], rebal)

    out("=" * 100)
    out("POST-TEST CORRECTION — the frozen null is not turnover-matched (DISCLOSURES D1)")
    out("=" * 100)
    out(f"  real book   S1_sue H60 long : turnover {L1['turnover']:6.2f}x/yr · "
        f"{len(L1['sel'])} entries · median names {int(np.median([len(v) for v in pl.targets_from_active(pl.active_sets(L1['sel'], pl.H_PRIMARY, n_sess), rebal, cal).values()]))}")
    out(f"  announcer EW basket Z1      : turnover {Z1['turnover']:6.2f}x/yr")

    # ---- N1: the frozen null (rebalance-matched) --------------------------
    tgtL = pl.targets_from_active(pl.active_sets(L1["sel"], pl.H_PRIMARY, n_sess), rebal, cal)
    tgtP = pl.targets_from_active(act_pool, rebal, cal)
    rng = np.random.default_rng(0)
    t1 = {}
    for d, names in tgtL.items():
        p = tgtP.get(d, [])
        k = min(len(names), len(p))
        if k:
            t1[d] = list(rng.choice(p, size=k, replace=False))
    n1 = pl.run_book(st, t1, FR["base35"], rebal)
    out(f"  FROZEN null N1 (redrawn every week, seed 0): turnover {n1['turnover']:6.2f}x/yr"
        f"   <-- {n1['turnover']/max(L1['turnover'],1e-9):.1f}x the real book")

    # ---- N2: entry-matched null -------------------------------------------
    def entry_null(seed: int, ref_sel: pd.DataFrame, hold: int, frk: str) -> dict:
        r = np.random.default_rng(1000 + seed)
        per_week = ref_sel.groupby("week").size()
        picks = []
        for w, n_w in per_week.items():
            cand = evq.index[(evq["week"] == w) & evq["rk_S1_sue"].notna()].to_numpy()
            if len(cand) == 0:
                continue
            picks.append(r.choice(cand, size=int(min(n_w, len(cand))), replace=False))
        if not picks:
            return dict(ret=pd.Series(dtype=float), turnover=0.0)
        sel = evq.loc[np.concatenate(picks)]
        act = pl.active_sets(sel, hold, n_sess)
        return pl.run_book(st, pl.targets_from_active(act, rebal, cal), FR[frk], rebal)

    N2 = {"base35": [], "x2_70": []}
    for frk in ("base35", "x2_70"):
        for s in range(N_SEEDS):
            N2[frk].append(entry_null(s, L1["sel"], pl.H_PRIMARY, frk))
    tv = float(np.mean([x["turnover"] for x in N2["base35"]]))
    out(f"  CORRECTED null N2 (entry-matched, 50 seeds): turnover {tv:6.2f}x/yr"
        f"   <-- matched to the real book")

    def null_stats(lst):
        tr = [halves(x["ret"])[0] for x in lst]
        te = [halves(x["ret"])[1] for x in lst]
        sp = [halves(x["ret"])[2] for x in lst]
        return dict(train=(float(np.nanmean(tr)), float(np.nanstd(tr, ddof=1))),
                    test=(float(np.nanmean(te)), float(np.nanstd(te, ddof=1))),
                    test_strip=(float(np.nanmean(sp)), float(np.nanstd(sp, ddof=1))))

    NT2 = null_stats(N2["base35"])
    NT2x = null_stats(N2["x2_70"])
    out("")
    out(f"  N2 base35: TRAIN {NT2['train'][0]:+7.2%} (sd {NT2['train'][1]:.2%}) · "
        f"TEST {NT2['test'][0]:+7.2%} (sd {NT2['test'][1]:.2%}) · "
        f"TEST crash-stripped {NT2['test_strip'][0]:+7.2%} (sd {NT2['test_strip'][1]:.2%})")
    out(f"  N2 x2_70 : TEST {NT2x['test'][0]:+7.2%}")
    zt, ze, _ = halves(Z1["ret"])
    out(f"  Z1 announcer EW basket: TRAIN {zt:+7.2%} · TEST {ze:+7.2%}  (the second zero-line)")

    # ---- re-score BAR-A on N2 --------------------------------------------
    out("\n" + "=" * 100)
    out("BAR-A RE-SCORED against the corrected zero-line (PREREG §8 thresholds unchanged)")
    out("=" * 100)
    ltr, lte, lstrip = halves(L1["ret"])
    L1x = book("rk_S1_sue", frk="x2_70")
    _, lte_x, _ = halves(L1x["ret"])
    M1 = book("rk_S1_sue", side="mirror")
    PXl = book("rk_PRICE_mom20")
    PXm = book("rk_PRICE_mom20", side="mirror")

    def cagr(res):
        r = res["ret"].reindex(W).fillna(0.0)
        eq = (1 + r).cumprod()
        for a, b in ((W[0], SPLIT_CUT), (SPLIT_CUT, SPLIT_END)):
            pass
        return eq

    def met(res, a, b):
        r = res["ret"].reindex(W).fillna(0.0)
        eq = (1 + r).cumprod()
        s = eq[(eq.index >= a) & (eq.index <= b)]
        return metrics(s / s.iloc[0])

    a_tr = ltr - NT2["train"][0]
    a_te = lte - NT2["test"][0]
    dead = 0.5 * NT2["train"][1]
    A1 = bool(a_tr > 0 and a_te > 0 and abs(a_tr) >= dead)
    a2 = lte_x - NT2x["test"][0]
    A2 = bool(a2 > 0)
    z = (lstrip - NT2["test_strip"][0]) / NT2["test_strip"][1]
    A3 = bool(z >= 0)
    gap_sig = met(L1, SPLIT_CUT, SPLIT_END)["cagr"] - met(M1, SPLIT_CUT, SPLIT_END)["cagr"]
    gap_px = met(PXl, SPLIT_CUT, SPLIT_END)["cagr"] - met(PXm, SPLIT_CUT, SPLIT_END)["cagr"]
    if gap_sig <= 0:
        A4, repro = False, float("nan")     # there is no gap for a control to reproduce
        a4_note = "N/A — the signal's own TEST gap is NEGATIVE, so A4 cannot be scored as a pass"
    else:
        repro = gap_px / gap_sig
        A4 = bool(repro < 0.70)
        a4_note = f"price control reproduces {repro:.0%}"
    out(f"  A1 excess vs N2  TRAIN {a_tr:+.2%} · TEST {a_te:+.2%}  (dead zone +-{dead:.2%})  -> {A1}")
    out(f"     [second zero-line Z1] TRAIN {ltr-zt:+.2%} · TEST {lte-ze:+.2%}")
    out(f"  A2 at x2_70 TEST vs N2 {a2:+.2%}  -> {A2}")
    out(f"  A3 crash-strip {lstrip:+.2%} vs N2-strip {NT2['test_strip'][0]:+.2%} "
        f"(sd {NT2['test_strip'][1]:.2%}) z {z:+.2f}  -> {A3}")
    gap_sig_tr = met(L1, W[0], SPLIT_CUT)["cagr"] - met(M1, W[0], SPLIT_CUT)["cagr"]
    gap_px_tr = met(PXl, W[0], SPLIT_CUT)["cagr"] - met(PXm, W[0], SPLIT_CUT)["cagr"]
    repro_tr = gap_px_tr / gap_sig_tr if abs(gap_sig_tr) > 1e-9 else float("nan")
    out(f"  A4 signal TEST gap long-minus-mirror {gap_sig:+.2%}; {a4_note}  -> {A4}")
    out(f"     [A4 on TRAIN, the ONLY half in which a gap exists] signal gap {gap_sig_tr:+.2%} · "
        f"pure-price mom20 gap {gap_px_tr:+.2%} · reproduces {repro_tr:.0%}  "
        f"-> {'KILL-TYPE 4 fires' if repro_tr >= 0.70 else 'price control does not reproduce'}")
    BARA = dict(A1=A1, A2=A2, A3=A3, A4=A4)
    nA = sum(BARA.values())
    verdict = ("TRANSFERS-AS-SIGNAL" if nA == 4
               else "PARKED" if (nA == 3 and not (A2 and A3))
               else "KILL")
    kill_type = None
    if verdict == "KILL":
        kill_type = 4 if (np.isfinite(repro) and repro >= 0.70) else (3 if not A3 else (2 if not A2 else 1))
    out(f"\n  BAR-A {nA}/4 {BARA}   ->  CORRECTED VERDICT: {verdict}"
        + (f"  kill-type {kill_type}" if kill_type else ""))

    # ---- the declared-signal table against the corrected zero-line --------
    out("\n" + "=" * 100)
    out("ALL 16 DECLARED TRIALS against the corrected zero-line Z1 (announcer EW basket)")
    out("=" * 100)
    out(f"  {'trial':30s} {'TRAIN':>9s} {'-Z1':>8s} {'TEST':>9s} {'-Z1':>8s}  both>0?")
    tbl = []
    for tag, c in (("S1_sue", "sue"), ("S2_rsue", "rsue"), ("S3_car3", "car3"), ("S4_early", "early")):
        if f"rk_{tag}" not in evq.columns:
            evq[f"rk_{tag}"] = pl.rank_in_cohort(evq, c)
        for hold, hl in ((pl.H_PRIMARY, "H60"), (pl.H_SECONDARY, "H20")):
            actp = pl.active_sets(evq[evq[f"rk_{tag}"].notna()], hold, n_sess)
            zz = pl.run_book(st, pl.targets_from_active(actp, rebal, cal), FR["base35"], rebal)
            ztr, zte, _ = halves(zz["ret"])
            for side in ("long", "mirror"):
                b = book(f"rk_{tag}", side=side, hold=hold)
                btr, bte, _ = halves(b["ret"])
                both = (btr - ztr > 0) and (bte - zte > 0)
                out(f"  {tag+' '+hl+' '+side:30s} {btr:+9.2%} {btr-ztr:+8.2%} {bte:+9.2%} "
                    f"{bte-zte:+8.2%}  {'YES' if both else 'no'}")
                tbl.append(dict(trial=f"{tag} {hl} {side}", train=btr, train_vs_z1=btr - ztr,
                                test=bte, test_vs_z1=bte - zte, both_positive=both))

    out("\n  rank-corr of S4_early with the controls (is 'early' a size / momentum proxy?)")
    for c in ("mom20", "logmcap_proxy", "sue"):
        if c == "logmcap_proxy":
            v = pd.Series(np.log(pd.to_numeric(evq["shares"], errors="coerce")
                                 * pd.Series([C[int(i), int(cidx.get(s, 0))] if s in cidx else np.nan
                                              for i, s in zip(evq["i_t"], evq["symbol"])],
                                             index=evq.index)))
            j = pd.concat([evq["early"], v.rename("c")], axis=1).dropna()
        else:
            j = evq[["early", c]].dropna().rename(columns={c: "c"})
        rc = j["early"].rank().corr(j["c"].rank()) if len(j) > 50 else np.nan
        out(f"    rank-corr(S4_early, {c:14s}) = {rc:+.3f}  (n {len(j)})")

    pd.DataFrame(tbl).to_csv(os.path.join(HERE, "results_nullfix.csv"), index=False)
    vp = os.path.join(HERE, "verdict.json")
    v = json.load(open(vp))
    v["corrected"] = dict(reason="frozen null not turnover-matched; see DISCLOSURES D1",
                          null_n2=NT2, null_n2_x2_70=NT2x,
                          turnover=dict(book=L1["turnover"], z1=Z1["turnover"],
                                        null_frozen=n1["turnover"], null_n2=tv),
                          bar_a=BARA, n_bar_a=nA, verdict=verdict, kill_type=kill_type,
                          excess_vs_n2=dict(train=a_tr, test=a_te),
                          excess_vs_z1=dict(train=ltr - zt, test=lte - ze),
                          z_strip=float(z), gap_sig_test=float(gap_sig),
                          gap_price_test=float(gap_px), gap_sig_train=float(gap_sig_tr),
                          gap_price_train=float(gap_px_tr), price_repro_train=float(repro_tr))
    v["verdict_final"] = verdict
    v["kill_type_final"] = kill_type
    json.dump(v, open(vp, "w"), indent=2, default=float)
    with open(os.path.join(HERE, "out_nullfix.txt"), "w") as fh:
        fh.write("\n".join(OUT) + "\n")
    out("\nwrote out_nullfix.txt, results_nullfix.csv, verdict.json['corrected']")


if __name__ == "__main__":
    main()
