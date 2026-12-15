"""POST-TEST ADDENDUM (DISCLOSURES D2): the CALENDAR CONTROLS applied to THE LEAD ITSELF.

Why this file exists. The campaign's PRIMARY look is `T1 · H=60 · long` and its bars are
scored in `harness.py` — that verdict is untouched by anything here. But the campaign was
commissioned to adjudicate a REGISTRY LEAD (`vn-earnings-timeliness` = the parent's `S4 early`
at H=20), and `harness.py` compares every non-primary cell against ONE zero-line: the same-day
null matched to the PRIMARY book's entries. That null is not matched to the lead's entries —
the lead buys on the FIRST days of each reporting season, the primary book does not — so it
cannot answer "does the lead beat a calendar-matched control?".

This script builds the lead's OWN turnover-matched zero-lines (rule 7k):
  N1  same-CALENDAR-DAY null, 50 seeds, drawn at the lead's own entry sessions, hold H=20;
  N2  same-week null, 50 seeds, same construction;
  N3  the explicit CALENDAR BOOK: every ranked announcer of the lead's entry days, hold H=20;
  Z1  the EW announcer basket at H=20;
and re-runs the frozen BAR-A criteria (PREREG §8, thresholds unchanged) on the lead.

It can only add information about a cell that is NOT the campaign's verdict. No frozen formula,
universe, split or threshold is changed.

    .venv/bin/python research/vn-earnings-timeliness-2026-09/lead_null.py <scratch>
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
PEAD = os.path.abspath(os.path.join(HERE, "..", "vn-pead-2026-09"))
for p in (HERE, PARENT, GY, FF, PEAD):
    sys.path.insert(0, p)

import pead_data as pdta                                              # noqa: E402
import pead_lib as pl                                                 # noqa: E402
import tim_data as td                                                 # noqa: E402
import vn_factors as vf                                               # noqa: E402
import vn_store                                                       # noqa: E402
import vnff_data as vd                                                # noqa: E402
from run_factors import Study                                         # noqa: E402
from vn_sim import ANN, Frictions, metrics                            # noqa: E402

FR = {"cheap25": Frictions(lag=1, min_hold=2, limits=True, cost_buy=0.0010, cost_sell=0.0015),
      "base35": Frictions(lag=1, min_hold=2, limits=True, cost_buy=0.00125, cost_sell=0.00225),
      "exp50": Frictions(lag=1, min_hold=2, limits=True, cost_buy=0.0020, cost_sell=0.0030),
      "x2_70": Frictions(lag=1, min_hold=2, limits=True, cost_buy=0.0025, cost_sell=0.0045)}
N_SEEDS, STRIP_K, DIV = 50, 20, 0.015
H = 20
CUT, END = pd.Timestamp("2022-06-30"), pd.Timestamp("2026-08-28")
OUT: list[str] = []


def out(m=""):
    print(m, flush=True)
    OUT.append(m)


def main():
    scratch = sys.argv[1]
    st = Study(scratch)
    cal, panel = st.cal, st.p
    n_sess = len(cal)
    ixs = panel["index"].astype(float)
    r_idx = ixs.reindex(cal).pct_change()
    r_bm1_raw = r_idx + DIV / ANN

    fin_syms = sorted(os.path.basename(p) for p in glob.glob(os.path.join(vd.FIN_ROOT, "*"))
                      if os.path.isdir(p))
    ev = td.build_events(fin_syms, verbose=False)
    ev = pdta.attach_sessions(ev, cal, "eff_date")
    ev = ev[(ev["lag_days"] >= pl.LAG_MIN) & (ev["lag_days"] <= pl.LAG_MAX) & (ev["i_t"] > 0)]
    ev = ev.sort_values(["t", "symbol"]).reset_index(drop=True)
    ev["i_next"] = pl.next_event_index(ev, n_sess)
    uni_m = st.universe("M", vf.HIST_MOM)
    ev["in_pool"] = pl.pool_membership(ev, cal, uni_m)
    ev = td.add_timeliness(ev, ev["in_pool"].to_numpy(), min_priors=1)
    ev = ev.sort_values(["t", "symbol"]).reset_index(drop=True)

    base = ev[ev["in_pool"] & ev["has_publish"]].copy()
    W0 = base.loc[np.isfinite(base["T1"]), "t"].min()      # SAME window as the harness
    evq = base[base["t"] >= W0].sort_values(["t", "symbol"]).reset_index(drop=True)
    evq["rk_S4_parent"] = pl.rank_in_cohort(evq, "S4_parent")
    evq["rk_T2b"] = pl.rank_in_cohort(evq, "T2raw")
    evq["rk_T1"] = pl.rank_in_cohort(evq, "T1")
    evq["week"] = evq["t"].dt.to_period("W").astype(str)
    rebal = [d for d in vf._rebal_dates(cal, "W") if d >= W0]
    out("=" * 100)
    out("POST-TEST ADDENDUM — the calendar controls applied to THE LEAD (S4_parent, H=20 long)")
    out("=" * 100)
    out(f"  window {W0.date()}..{END.date()} · pool events {len(evq)} · "
        f"ranked S4_parent {int(evq['rk_S4_parent'].notna().sum())}")

    def book(rank_col, side="long", hold=H, frk="base35", fr_over=None, gap_index=False,
             sub=None):
        e = evq if sub is None else sub
        rk = e[rank_col]
        keep = (rk >= pl.LONG_Q) if side == "long" else (rk <= pl.MIRROR_Q)
        sel = e[keep & rk.notna()]
        act = pl.active_sets(sel, hold, n_sess)
        f = fr_over if fr_over is not None else FR[frk]
        r = pl.run_book(st, pl.targets_from_active(act, rebal, cal), f, rebal,
                        gap_ret=r_bm1_raw if gap_index else None)
        r["sel"] = sel
        return r

    LEAD = book("rk_S4_parent")
    LEADc = book("rk_S4_parent", gap_index=True)
    sel = LEAD["sel"]
    W = cal[(cal >= LEAD["ret"].index[0]) & (cal <= END)]
    base_date = cal[max(int(cal.get_loc(W[0])) - 1, 0)]

    def ann(s):
        return float(s.mean() * ANN) if len(s) > 20 else float("nan")

    def halves(r):
        r = r.reindex(W).fillna(0.0)
        te = r[r.index > CUT]
        return (ann(r[r.index <= CUT]), ann(te),
                float(te.drop(te.nlargest(STRIP_K).index).mean() * ANN))

    def eqof(r):
        rr = r.reindex(W).fillna(0.0)
        eq = (1 + rr).cumprod()
        return pd.concat([pd.Series([1.0], index=[base_date]), eq])

    def met(r, a, b):
        eq = eqof(r)
        s = eq[(eq.index >= a) & (eq.index <= b)]
        return metrics(s / s.iloc[0]) if len(s) >= 20 else dict(cagr=np.nan, maxdd=np.nan)

    def null(seed, group, frk="base35", ref=None):
        rng = np.random.default_rng(1000 + seed)
        cand = evq[evq["rk_S4_parent"].notna()]
        g = {k: v.index.to_numpy() for k, v in cand.groupby(group)}
        picks = []
        for key, n_g in (ref if ref is not None else sel).groupby(group).size().items():
            c = g.get(key)
            if c is not None and len(c):
                picks.append(rng.choice(c, size=int(min(n_g, len(c))), replace=False))
        s2 = cand.loc[np.concatenate(picks)]
        act = pl.active_sets(s2, H, n_sess)
        return pl.run_book(st, pl.targets_from_active(act, rebal, cal), FR[frk], rebal)

    def nstats(lst):
        a = np.array([halves(x["ret"]) for x in lst], dtype=float)
        return dict(train=(float(np.nanmean(a[:, 0])), float(np.nanstd(a[:, 0], ddof=1))),
                    test=(float(np.nanmean(a[:, 1])), float(np.nanstd(a[:, 1], ddof=1))),
                    strip=(float(np.nanmean(a[:, 2])), float(np.nanstd(a[:, 2], ddof=1))),
                    turnover=float(np.mean([x["turnover"] for x in lst])))

    N1 = nstats([null(s, "t") for s in range(N_SEEDS)])
    N1x = nstats([null(s, "t", frk="x2_70") for s in range(N_SEEDS)])
    N2 = nstats([null(s, "week") for s in range(N_SEEDS)])
    days = set(sel["t"].unique())
    evc = evq[evq["t"].isin(days) & evq["rk_S4_parent"].notna()]
    N3 = pl.run_book(st, pl.targets_from_active(pl.active_sets(evc, H, n_sess), rebal, cal),
                     FR["base35"], rebal)
    N3c = pl.run_book(st, pl.targets_from_active(pl.active_sets(evc, H, n_sess), rebal, cal),
                      FR["base35"], rebal, gap_ret=r_bm1_raw)
    Z1 = pl.run_book(st, pl.targets_from_active(
        pl.active_sets(evq[evq["rk_S4_parent"].notna()], H, n_sess), rebal, cal),
        FR["base35"], rebal)

    ltr, lte, lstrip = halves(LEAD["ret"])
    out(f"\n  {'series':38s} {'turnover/yr':>11s} {'TRAIN %/yr':>11s} {'TEST %/yr':>11s}")
    out(f"  {'LEAD  S4_parent H20 long':38s} {LEAD['turnover']:10.2f}x {ltr:+11.2%} {lte:+11.2%}")
    for nm, d in (("N1 same-CALENDAR-DAY null (50 seeds)", N1),
                  ("N2 same-week null (50 seeds)", N2)):
        out(f"  {nm:38s} {d['turnover']:10.2f}x {d['train'][0]:+11.2%} {d['test'][0]:+11.2%}"
            f"   (sd {d['train'][1]:.2%} / {d['test'][1]:.2%})")
    for nm, b in (("N3 CALENDAR BOOK (all same-day names)", N3), ("Z1 announcer EW basket", Z1)):
        h = halves(b["ret"])
        out(f"  {nm:38s} {b['turnover']:10.2f}x {h[0]:+11.2%} {h[1]:+11.2%}")
    out(f"  entries {len(sel)} · N3 holds {len(evc)} events on the same {len(days)} sessions")

    # ---- money -----------------------------------------------------------
    rB = r_bm1_raw.reindex(W).fillna(0.0).copy()
    rB.iloc[0] -= FR["base35"].cost_buy
    out(f"\n  {'book (money, 100tr VND)':34s} {'TRAIN CAGR':>11s} {'TRAIN DD':>9s} "
        f"{'TEST CAGR':>10s} {'TEST DD':>9s} {'FULL 100tr':>11s}")
    for nm, r in (("LEAD cash", LEAD["ret"]), ("LEAD index-parked", LEADc["ret"]),
                  ("N3 calendar book cash", N3["ret"]), ("N3c calendar idx-parked", N3c["ret"]),
                  ("Z1 announcer basket", Z1["ret"]), ("BM1 VN-Index +1.5%/yr", rB)):
        a, b = met(r, W[0], CUT), met(r, CUT, END)
        f = met(r, W[0], END)
        eq = eqof(r)
        out(f"  {nm:34s} {a['cagr']:+11.2%} {a['maxdd']:9.1%} {b['cagr']:+10.2%} "
            f"{b['maxdd']:9.1%} {100*float(eq.iloc[-1]/eq.iloc[0]):10.0f}tr")

    mb_tr, mb_te = met(rB, W[0], CUT), met(rB, CUT, END)
    ml_tr, ml_te = met(LEADc["ret"], W[0], CUT), met(LEADc["ret"], CUT, END)
    m3_tr, m3_te = met(N3c["ret"], W[0], CUT), met(N3c["ret"], CUT, END)

    # ---- BAR-A on the lead, frozen thresholds ----------------------------
    out("\n" + "=" * 100)
    out("BAR-A (PREREG §8 thresholds unchanged) APPLIED TO THE LEAD")
    out("=" * 100)
    a_tr, a_te = ltr - N1["train"][0], lte - N1["test"][0]
    dead = 0.5 * N1["train"][1]
    A1 = bool(a_tr > 0 and a_te > 0 and abs(a_tr) >= dead)
    LEADx = book("rk_S4_parent", frk="x2_70")
    a2 = halves(LEADx["ret"])[1] - N1x["test"][0]
    A2 = bool(a2 > 0)
    z = (lstrip - N1["strip"][0]) / N1["strip"][1] if N1["strip"][1] else np.nan
    A3 = bool(np.isfinite(z) and z >= 0)
    ex_lead = ml_te["cagr"] - mb_te["cagr"]
    ex_n3 = m3_te["cagr"] - mb_te["cagr"]
    if ex_lead <= 0:
        A5, repro = False, float("nan")
        note = "UNSCOREABLE (lead's TEST excess over BM1 <= 0)"
    else:
        repro = ex_n3 / ex_lead
        A5 = bool(repro < 0.70)
        note = f"the calendar book alone reproduces {repro:.0%} of it"
    out(f"  A1 vs the SAME-DAY null: TRAIN {a_tr:+.2%} (dead zone +-{dead:.2%}) · "
        f"TEST {a_te:+.2%}  -> {A1}")
    out(f"     [vs the same-week null] TRAIN {ltr-N2['train'][0]:+.2%} · TEST {lte-N2['test'][0]:+.2%}")
    out(f"     [vs the EW announcer basket Z1] TRAIN {ltr-halves(Z1['ret'])[0]:+.2%} · "
        f"TEST {lte-halves(Z1['ret'])[1]:+.2%}   <- the parent's zero-line")
    out(f"  A2 at x2_70 vs the x2_70 same-day null {a2:+.2%}  -> {A2}")
    out(f"  A3 crash-strip {lstrip:+.2%} vs stripped null {N1['strip'][0]:+.2%} "
        f"(sd {N1['strip'][1]:.2%}) z {z:+.2f}  -> {A3}")
    out(f"  A5 lead vs BM1 {ex_lead:+.2%} · calendar book N3c vs BM1 {ex_n3:+.2%} · {note} -> {A5}")

    # ---- rule 7i fill bracket on the lead --------------------------------
    out("\n  RULE 7i — entry-price bracket on the lead (H=20 turnover is the risk)")
    C = panel["close"].to_numpy(dtype=float)
    O = panel["open"].to_numpy(dtype=float)
    Hi = panel["high"].to_numpy(dtype=float)
    Lo = panel["low"].to_numpy(dtype=float)
    cidx = {s: j for j, s in enumerate(panel["close"].columns)}
    posmap = {d: i for i, d in enumerate(cal)}
    tgt = pl.targets_from_active(pl.active_sets(sel, H, n_sess), rebal, cal)
    prev, fills = set(), []
    for d in sorted(tgt):
        cur = set(tgt[d])
        i_f = posmap[d] + 1
        if i_f < n_sess:
            fills.extend([(i_f, s) for s in (cur - prev)])
        prev = cur
    off = {k: [] for k in ("open", "high", "low")}
    for i_f, s in fills:
        j = cidx.get(s)
        if j is None or not np.isfinite(C[i_f, j]) or C[i_f, j] <= 0:
            continue
        off["open"].append(O[i_f, j] / C[i_f, j] - 1.0)
        off["high"].append(Hi[i_f, j] / C[i_f, j] - 1.0)
        off["low"].append(Lo[i_f, j] / C[i_f, j] - 1.0)
    bps = {k: float(np.nanmean(v)) for k, v in off.items()}
    out(f"    {len(fills)} entry fills · mean open/close-1 {bps['open']:+.2%} · "
        f"high {bps['high']:+.2%} · low {bps['low']:+.2%}")
    brack = {}
    for nm, sh in (("LOW(best)", bps["low"]), ("CLOSE(model)", 0.0), ("OPEN", bps["open"]),
                   ("HIGH(worst)", bps["high"])):
        f2 = Frictions(lag=1, min_hold=2, limits=True,
                       cost_buy=max(FR["base35"].cost_buy + sh, 0.0),
                       cost_sell=FR["base35"].cost_sell)
        b = book("rk_S4_parent", fr_over=f2, gap_index=True)
        m = met(b["ret"], CUT, END)
        brack[nm] = float(m["cagr"])
        out(f"    {nm:13s} TEST CAGR {m['cagr']:+7.2%}  (vs BM1 {m['cagr']-mb_te['cagr']:+6.2%})")
    out("    -> a bracket, not a bound: the LOW end is the best case, the OPEN end is where a "
        "retail\n       click lands, and rule 7i says the LOWER end must stay positive to certify.")

    out("\n  COST LADDER on the lead (TEST CAGR, index-parked)")
    for fk in ("cheap25", "base35", "exp50", "x2_70"):
        m = met(book("rk_S4_parent", frk=fk, gap_index=True)["ret"], CUT, END)
        out(f"    {fk:9s} {m['cagr']:+7.2%}  (vs BM1 {m['cagr']-mb_te['cagr']:+6.2%})")

    out("\n  T2b (RAW LAG, no de-seasoning) vs S4_parent — is the 'own-history' term doing "
        "anything?")
    j = evq[["T2raw", "S4_parent"]].dropna()
    out(f"    rank-corr(-lag_days, S4_parent) = "
        f"{j['T2raw'].rank().corr(j['S4_parent'].rank()):+.4f}  (n {len(j)})")
    ov = len(set(sel["symbol"] + sel["period"]) & set(
        (lambda s: s["symbol"] + s["period"])(book("rk_T2b")["sel"])))
    out(f"    long-leg overlap S4_parent vs T2b: {ov} of {len(sel)} events "
        f"({ov/max(len(sel),1):.0%})")
    m = met(book("rk_T2b", gap_index=True)["ret"], CUT, END)
    out(f"    T2b H20 long TEST CAGR {m['cagr']:+.2%} (vs BM1 {m['cagr']-mb_te['cagr']:+.2%})")

    # ---- descriptive: is earliness a firm trait at all? (dates only) -----
    out("\n  IS EARLINESS A FIRM TRAIT? year-over-year persistence of the RAW publish lag")
    pairs = []
    for _, g in evq.groupby("symbol"):
        for q in (1, 2, 3, 4):
            gg = g[g["quarter"] == q].sort_values("fyear")
            if len(gg) >= 2:
                a = pd.to_numeric(gg["lag_days"], errors="coerce").to_numpy()
                y = gg["fyear"].to_numpy()
                for i in range(len(a) - 1):
                    if y[i + 1] == y[i] + 1 and np.isfinite(a[i]) and np.isfinite(a[i + 1]):
                        pairs.append((a[i], a[i + 1]))
    pa = np.array(pairs)
    out(f"    rank-corr(lag_days this year, lag_days SAME QUARTER next year) = "
        f"{pd.Series(pa[:,0]).rank().corr(pd.Series(pa[:,1]).rank()):+.3f}  (n {len(pa)} pairs)")
    dev = []
    for _, g in evq.groupby(["fyear", "quarter"]):
        m = pd.to_numeric(g["lag_days"], errors="coerce").median()
        for sym, l in zip(g["symbol"], pd.to_numeric(g["lag_days"], errors="coerce")):
            dev.append((sym, g["fyear"].iloc[0], g["quarter"].iloc[0], l - m))
    dv = pd.DataFrame(dev, columns=["symbol", "fyear", "quarter", "dev"])
    j = dv.merge(dv.assign(fyear=dv["fyear"] + 1), on=["symbol", "fyear", "quarter"],
                 suffixes=("", "_prev")).dropna()
    out(f"    rank-corr(deviation from THIS season's pool median, same firm+quarter one year "
        f"earlier) = {j['dev'].rank().corr(j['dev_prev'].rank()):+.3f}  (n {len(j)} pairs)")

    # ---- where in the season does the lead buy? --------------------------
    first_of_period = evq.groupby("period")["i_t"].transform("min")
    dos = evq["i_t"] - first_of_period
    ranked_all = evq[evq["rk_S4_parent"].notna()]
    out("\n  WHERE IN THE SEASON: 'day of season' = sessions after the FIRST announcement of "
        "that fiscal period")
    out(f"    LEAD long leg: median {float(dos[sel.index].median()):.0f} · p90 "
        f"{float(dos[sel.index].quantile(.9)):.0f}   |   pool: median "
        f"{float(dos[ranked_all.index].median()):.0f} · p90 "
        f"{float(dos[ranked_all.index].quantile(.9)):.0f}")
    mm = sel["t"].dt.month.value_counts().sort_index()
    am = ranked_all["t"].dt.month.value_counts().sort_index()
    out("    month " + " ".join(f"{m:>6d}" for m in range(1, 13)))
    out("    lead  " + " ".join(f"{int(mm.get(m,0)):6d}" for m in range(1, 13)))
    out("    pool  " + " ".join(f"{int(am.get(m,0)):6d}" for m in range(1, 13)))
    out("    share " + " ".join(f"{(mm.get(m,0)/am.get(m,1)):6.0%}" if am.get(m, 0) else "   n/a"
                                for m in range(1, 13)))

    from hlbot.backtest.deflated_sharpe import deflated_sharpe_ratio
    exl = list((LEADc["ret"].reindex(W).fillna(0.0) - rB)[lambda s: s.index > CUT])
    out("\n  DSR of the LEAD vs BM1 over TEST (rule 7j; the trial budget charges the parent's 16)")
    dsr = {}
    for n in (3, 28, 44, 48):
        d = deflated_sharpe_ratio(exl, [0.0, 0.02, -0.02], n_trials=n)
        dsr[n] = float(d.dsr)
    out(f"    [note] the cross-trial variance here is a placeholder; the harness's own DSR on "
        f"the\n    primary book uses the real 32-cell trial pool. Reported for scale only: "
        + " ".join(f"n={k}:{v:.3f}" for k, v in dsr.items()))

    json.dump(dict(lead="S4_parent H20 long", turnover=LEAD["turnover"],
                   nulls=dict(N1_sameday=N1, N2_sameweek=N2,
                              N3_calendar=dict(train=halves(N3["ret"])[0],
                                               test=halves(N3["ret"])[1],
                                               turnover=N3["turnover"]),
                              Z1=dict(train=halves(Z1["ret"])[0], test=halves(Z1["ret"])[1],
                                      turnover=Z1["turnover"])),
                   bar_a=dict(A1=A1, A2=A2, A3=A3, A5=A5),
                   excess=dict(train_vs_N1=a_tr, test_vs_N1=a_te,
                               train_vs_Z1=ltr - halves(Z1["ret"])[0],
                               test_vs_Z1=lte - halves(Z1["ret"])[1]),
                   money=dict(lead_train=ml_tr["cagr"], lead_test=ml_te["cagr"],
                              lead_dd_train=ml_tr["maxdd"], lead_dd_test=ml_te["maxdd"],
                              bm1_train=mb_tr["cagr"], bm1_test=mb_te["cagr"],
                              bm1_dd_test=mb_te["maxdd"],
                              n3_train=m3_tr["cagr"], n3_test=m3_te["cagr"]),
                   calendar_reproduces=repro, z_strip=float(z), fill_bracket=brack,
                   fill_offsets=bps),
              open(os.path.join(HERE, "lead_null.json"), "w"), indent=2, default=float)
    with open(os.path.join(HERE, "out_lead_null.txt"), "w") as fh:
        fh.write("\n".join(OUT) + "\n")
    out("\nwrote out_lead_null.txt, lead_null.json")


if __name__ == "__main__":
    main()
