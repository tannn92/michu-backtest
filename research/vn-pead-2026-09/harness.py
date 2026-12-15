"""TEST runner for `vn-pead-2026-09`. PREREG.md is frozen (sha256 dc003a68...); this executes it.

Everything statistical is imported from the campaigns this one must be comparable to:
simulator / frictions / PIT universe / eligibility from `opus5-sweep-2026-08/vn-factors`;
the panel builder + QA probes from `vn-graveyard-transfer-2026-09`; the financial-statement
reader, the PIT effective-date rule and the controls from `vn-flow-fundamental-2026-09`.
Only the event table (`pead_data`), the event->book machinery (`pead_lib`) and the scoring
below are new.

    .venv/bin/python research/vn-pead-2026-09/harness.py <scratch> [section]

sections: gate (data facts only, no signal->return number) | all
"""
from __future__ import annotations

import glob
import json
import os
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.abspath(os.path.join(HERE, "..", "opus5-sweep-2026-08", "vn-factors"))
GY = os.path.abspath(os.path.join(HERE, "..", "vn-graveyard-transfer-2026-09"))
FF = os.path.abspath(os.path.join(HERE, "..", "vn-flow-fundamental-2026-09"))
for p in (HERE, PARENT, GY, FF):
    sys.path.insert(0, p)

import gy_factors as gy                                              # noqa: E402
import pead_data as pdta                                             # noqa: E402
import pead_lib as pl                                                # noqa: E402
import vn_factors as vf                                              # noqa: E402
import vn_store                                                      # noqa: E402
import vnff_data as vd                                               # noqa: E402
from run_factors import Study                                        # noqa: E402
from vn_sim import ANN, Frictions, metrics, yearly_full              # noqa: E402

# --- frozen cost bracket (PREREG §7a) --------------------------------------
FR = {
    "cheap25": Frictions(lag=1, min_hold=2, limits=True, cost_buy=0.0010, cost_sell=0.0015),
    "base35":  Frictions(lag=1, min_hold=2, limits=True, cost_buy=0.00125, cost_sell=0.00225),
    "exp50":   Frictions(lag=1, min_hold=2, limits=True, cost_buy=0.0020, cost_sell=0.0030),
    "x2_70":   Frictions(lag=1, min_hold=2, limits=True, cost_buy=0.0025, cost_sell=0.0045),
}
PRIMARY = "base35"
COST = {k: (v.cost_buy, v.cost_sell) for k, v in FR.items()}
N_NULL_SEEDS = 50
STRIP_K = 20
DIV_YIELD = 0.015
SPLIT_CUT = pd.Timestamp("2022-06-30")
SPLIT_END = pd.Timestamp("2026-08-28")
SEC_START, SEC_END = pd.Timestamp("2009-01-01"), pd.Timestamp("2018-01-01")
MIN_SYMBOL_DIRS, MIN_PANEL_SYMBOLS, MIN_SESSIONS, MIN_FIN_DIRS = 1400, 1500, 5500, 1350
MIN_EVENTS, MIN_MED_ACTIVE = 2500, 8

OUT: list[str] = []
ROWS: list[dict] = []
SENS: dict[str, dict] = {}
CELLRET: dict[str, pd.Series] = {}


def out(msg: str = "") -> None:
    print(msg, flush=True)
    OUT.append(msg)


def flush() -> None:
    with open(os.path.join(HERE, "out_run.txt"), "w") as fh:
        fh.write("\n".join(OUT) + "\n")


def dump_results() -> None:
    rows = list(ROWS) + [dict(kind="sensitivity", **v) for v in SENS.values()]
    if rows:
        pd.DataFrame(rows).to_csv(os.path.join(HERE, "results.csv"), index=False)


NAN_METRICS = dict(cagr=np.nan, vol=np.nan, sharpe=np.nan, maxdd=np.nan, n=0)


def _slice(eq: pd.Series, a, b) -> pd.Series:
    s = eq[(eq.index >= a) & (eq.index <= b)]
    return s / s.iloc[0] if len(s) else s


def _met(eq: pd.Series, a, b) -> dict:
    s = _slice(eq, a, b)
    return metrics(s) if len(s) >= 20 else dict(NAN_METRICS)


def money(eq: pd.Series, a, b, base: float = 100.0) -> float:
    s = _slice(eq, a, b)
    return float("nan") if len(s) < 20 else base * float(s.iloc[-1] / s.iloc[0])


def ex_series(ra: pd.Series, rb: pd.Series, a, b) -> pd.Series:
    j = pd.concat([ra.rename("p"), rb.rename("b")], axis=1).dropna()
    j = j[(j.index >= a) & (j.index <= b)]
    return j["p"] - j["b"]


def ann_mean(ex: pd.Series) -> float:
    return float(ex.mean() * ANN) if len(ex) > 20 else float("nan")


def crash_strip(ex: pd.Series, k: int = STRIP_K) -> float:
    if len(ex) <= k:
        return float("nan")
    return float(ex.drop(ex.nlargest(k).index).mean() * ANN)


def to_equity(ret: pd.Series, win: pd.DatetimeIndex, base_date) -> pd.Series:
    r = ret.reindex(win).fillna(0.0)
    eq = (1.0 + r).cumprod()
    if base_date in eq.index:
        return eq
    return pd.concat([pd.Series([1.0], index=[base_date]), eq])


def read_series(sym: str, cal: pd.DatetimeIndex) -> pd.Series | None:
    df = vn_store.read_symbol(vn_store.STORE, sym)
    if df is None or df.empty:
        return None
    if "volume" in df.columns:
        df = df[df["volume"].fillna(0.0) > 0]
    s = (df["close"].astype(float) * vn_store.SCALE_TO_VND)
    s = s[s > 0]
    return s.reindex(cal).ffill(limit=vn_store.FFILL_LIMIT)


# ===========================================================================
def data_gate(panel: dict, ev_facts: dict) -> tuple[bool, list]:
    checks = []
    n_dirs = len([p for p in glob.glob(os.path.join(vn_store.STORE, "*"))
                  if os.path.isdir(p) and not os.path.basename(p).startswith("_")])
    checks.append(("price store symbol dirs", n_dirs, f">= {MIN_SYMBOL_DIRS}",
                   n_dirs >= MIN_SYMBOL_DIRS))
    ns, nd = panel["close"].shape[1], panel["close"].shape[0]
    checks.append(("panel symbols", ns, f">= {MIN_PANEL_SYMBOLS}", ns >= MIN_PANEL_SYMBOLS))
    checks.append(("panel sessions", nd, f">= {MIN_SESSIONS}", nd >= MIN_SESSIONS))
    last = panel["close"].index[-1]
    checks.append(("panel last session", str(last.date()), "== 2026-08-28", last == SPLIT_END))
    avail = panel["close"].notna()
    n = int(avail.sum().sum())
    filled = int((avail & ~panel["traded"]).sum().sum()) / max(n, 1)
    checks.append(("filled share", f"{filled:.1%}", "in [15%, 25%]", 0.15 <= filled <= 0.25))
    lu = int(panel["lim_up"].sum().sum()) / max(n, 1)
    ld = int(panel["lim_dn"].sum().sum()) / max(n, 1)
    checks.append(("lock UP / DOWN", f"{lu:.2%} / {ld:.2%}", "both in [1%, 2%]",
                   0.01 <= lu <= 0.02 and 0.01 <= ld <= 0.02))
    ix = panel["index"]
    checks.append(("VNINDEX bars", len(ix), ">= 5000", len(ix) >= 5000))
    checks.append(("VNINDEX last session", str(ix.index[-1].date()), "== 2026-08-28",
                   ix.index[-1] == SPLIT_END))
    nfin = len([p for p in glob.glob(os.path.join(vd.FIN_ROOT, "*")) if os.path.isdir(p)])
    checks.append(("financials dirs", nfin, f">= {MIN_FIN_DIRS}", nfin >= MIN_FIN_DIRS))
    pc = ev_facts["publish_cov_hsx_hnx"]
    checks.append(("publish_date cov HSX/HNX 2018+", f"{pc:.1%}", ">= 95%", pc >= 0.95))
    ne = ev_facts["n_primary_events"]
    checks.append(("primary-window pool events (S1)", ne, f">= {MIN_EVENTS}", ne >= MIN_EVENTS))
    ma = ev_facts["median_active"]
    checks.append(("median top-quintile active names", f"{ma:.1f}", f">= {MIN_MED_ACTIVE}",
                   ma >= MIN_MED_ACTIVE))
    return all(c[3] for c in checks), checks


# ===========================================================================
def main() -> None:
    scratch = sys.argv[1]
    section = sys.argv[2] if len(sys.argv) > 2 else "all"
    t0 = time.time()
    out("#" * 100)
    out("# vn-pead-2026-09 — TEST RUN. PREREG frozen sha256 dc003a6811e5c634...; this executes it.")
    out(f"# started {pd.Timestamp.utcnow().isoformat()}  section={section}")
    out("#" * 100)

    st = Study(scratch)
    cal = st.cal
    n_sess = len(cal)
    panel = st.p
    cols = panel["close"].columns
    ixs = panel["index"].astype(float)
    r_idx_price = ixs.reindex(cal).pct_change()

    # ---------------- events ------------------------------------------------
    fin_syms = sorted(os.path.basename(p) for p in glob.glob(os.path.join(vd.FIN_ROOT, "*"))
                      if os.path.isdir(p))
    ev_all = pdta.build_events(fin_syms, verbose=False)
    ev_all = pdta.attach_sessions(ev_all, cal, "eff_date")
    ev_all = ev_all[(ev_all["lag_days"] >= pl.LAG_MIN) & (ev_all["lag_days"] <= pl.LAG_MAX)
                    & (ev_all["i_t"] > 0)].copy()
    ev_all = ev_all.sort_values(["t", "symbol"]).reset_index(drop=True)
    ev_all["i_next"] = pl.next_event_index(ev_all, n_sess)

    uni_m = st.universe("M", vf.HIST_MOM)
    ev_all["in_pool"] = pl.pool_membership(ev_all, cal, uni_m)

    # S4 timeliness: lag relative to the SAME fiscal quarter number, PREVIOUS calendar year
    # (done BEFORE the numpy feature block so the row order is fixed once and for all)
    ev_all["ann_year"] = ev_all["t"].dt.year
    med_lag = (ev_all[ev_all["in_pool"]].groupby(["ann_year", "quarter"])["lag_days"]
               .median().rename("med_lag").reset_index())
    med_lag["ann_year"] = med_lag["ann_year"] + 1
    ev_all = ev_all.merge(med_lag, on=["ann_year", "quarter"], how="left")
    ev_all["early"] = -(ev_all["lag_days"] - ev_all["med_lag"])
    ev_all = ev_all.sort_values(["t", "symbol"]).reset_index(drop=True)

    # --- price-derived event features (all known at the close of t) ---------
    C = panel["close"].to_numpy(dtype=float)
    R = panel["ret"].to_numpy(dtype=float)
    IX = r_idx_price.to_numpy(dtype=float)
    IXC = ixs.reindex(cal).to_numpy(dtype=float)
    VOL126 = panel["ret"].rolling(126, min_periods=100).std().to_numpy(dtype=float)
    LIMUP = panel["lim_up"].to_numpy()
    cidx = {s: j for j, s in enumerate(cols)}
    jj = np.array([cidx.get(s, -1) for s in ev_all["symbol"]])
    it = ev_all["i_t"].to_numpy()
    ok = jj >= 0

    def _feat(fn):
        v = np.full(len(ev_all), np.nan)
        for n in np.nonzero(ok)[0]:
            v[n] = fn(int(it[n]), int(jj[n]))
        return v

    def _mktadj_mom(i, j, w):
        if i < w or not np.isfinite(C[i, j]) or not np.isfinite(C[i - w, j]) or C[i - w, j] <= 0:
            return np.nan
        return (C[i, j] / C[i - w, j] - 1.0) - (IXC[i] / IXC[i - w] - 1.0)

    ev_all["car3"] = _feat(lambda i, j: float(np.sum(R[i - 2:i + 1, j] - IX[i - 2:i + 1]))
                           if i >= 2 and np.isfinite(R[i - 2:i + 1, j]).all()
                           and np.isfinite(IX[i - 2:i + 1]).all() else np.nan)
    ev_all["mom20"] = _feat(lambda i, j: _mktadj_mom(i, j, 20))
    ev_all["mom126"] = _feat(lambda i, j: _mktadj_mom(i, j, 126))
    ev_all["vol126"] = _feat(lambda i, j: VOL126[i, j])
    ev_all["px_t"] = _feat(lambda i, j: C[i, j])
    ev_all["logmcap"] = np.log((pd.to_numeric(ev_all["shares"], errors="coerce")
                                * ev_all["px_t"]).where(lambda s: s > 0))
    ev_all["limup0"] = _feat(lambda i, j: float(LIMUP[i - 1, j]) if i >= 1 else np.nan)

    # --- foreign flow control ----------------------------------------------
    pool_syms = sorted(set(ev_all.loc[ev_all["in_pool"], "symbol"]))
    fo = vd.load_foreign(cal, pool_syms, fields=("net_val",), verbose=False)
    adv60 = panel["turnover"].rolling(60, min_periods=36).mean()
    fnet = (fo["net_val"].rolling(20, min_periods=14).sum()
            / (adv60.reindex(columns=fo["net_val"].columns) * 20.0).replace(0.0, np.nan))
    FN = fnet.reindex(columns=cols).to_numpy(dtype=float)
    ev_all["flow20"] = _feat(lambda i, j: FN[i, j])

    # ---------------- primary event set ------------------------------------
    W0 = ev_all.loc[ev_all["in_pool"] & ev_all["has_publish"], "t"].min()
    evq = ev_all[ev_all["in_pool"] & ev_all["has_publish"] & (ev_all["t"] >= W0)].copy()
    evq = evq.sort_values(["t", "symbol"]).reset_index(drop=True)

    # data-gate facts
    lst = pd.read_csv(sorted(glob.glob(os.path.join(vn_store.STORE, "_meta", "listing_*.csv")))[-1])
    lst["symbol"] = lst["symbol"].astype(str).str.upper()
    exch = dict(zip(lst["symbol"], lst["exchange"].astype(str)))
    ev_all["exch"] = ev_all["symbol"].map(exch).fillna("?")
    big = ev_all[(ev_all["fyear"] >= 2018) & ev_all["exch"].isin(["HSX", "HNX"])]
    publish_cov = float(big["has_publish"].mean()) if len(big) else 0.0
    n_primary = int(np.isfinite(evq["sue"]).sum())
    act_all = pl.active_sets(evq[np.isfinite(evq["sue"])], pl.H_PRIMARY, n_sess)
    na = np.array([len(s) for s in act_all])[cal >= W0]
    median_active = float(np.median(na) / 5.0)

    ok_gate, checks = data_gate(panel, dict(publish_cov_hsx_hnx=publish_cov,
                                            n_primary_events=n_primary,
                                            median_active=median_active))
    out("=" * 100)
    out("SECTION 0 — DATA GATE (PREREG §3d)")
    out("=" * 100)
    for name, val, want, okk in checks:
        out(f"  [{'OK ' if okk else 'FAIL'}] {name:34s} {str(val):>16s}   want {want}")
    if not ok_gate:
        out("\nDATA GATE FAILED — TEST not run.")
        flush()
        return

    rebal_w = vf._rebal_dates(cal, "W")
    rebal_w = [d for d in rebal_w if d >= W0]
    out("\n" + "=" * 100)
    out("SECTION 1 — events, pool, split, exposure (no signal->return number here)")
    out("=" * 100)
    out(f"panel {panel['close'].shape[1]} names x {panel['close'].shape[0]} sessions "
        f"{cal[0].date()}..{cal[-1].date()}")
    out(f"events after the §3b sanity window: {len(ev_all):,} symbol-periods "
        f"({int(ev_all['in_pool'].sum()):,} in the PIT top-100 pool)")
    out(f"PRIMARY WINDOW W0 = {W0.date()} .. {SPLIT_END.date()}   "
        f"SPLIT  TRAIN {W0.date()}..{SPLIT_CUT.date()}  TEST {SPLIT_CUT.date()}..{SPLIT_END.date()}")
    assert W0 < SPLIT_CUT < SPLIT_END, "split drift"
    out(f"primary events (pool + publish_date + finite S1): {n_primary:,}")
    for c in ("sue", "rsue", "car3", "early"):
        n_ok = int(np.isfinite(pd.to_numeric(evq[c], errors="coerce")).sum())
        out(f"   finite {c:6s}: {n_ok:5d}  ({n_ok/len(evq):.0%} of {len(evq)} primary events)")
    yy = evq[np.isfinite(evq["sue"])].groupby(evq["t"].dt.year).size()
    out("   events/yr: " + " ".join(f"{y}:{v}" for y, v in yy.items()))
    out(f"   by quarter: " + " ".join(
        f"Q{q}:{int(v)}" for q, v in evq[np.isfinite(evq['sue'])].groupby('quarter').size().items()))
    out(f"weekly rebalance dates in the primary window: {len(rebal_w)}")
    out(f"ALL-announcer active names (H=60): median {np.median(na):.0f} p10 {np.percentile(na,10):.0f} "
        f"p90 {np.percentile(na,90):.0f} · sessions with none {int((na==0).sum())}")
    flush()
    if section == "gate":
        out(f"\nGATE-ONLY DONE in {time.time()-t0:.0f}s")
        flush()
        return

    # =====================================================================
    # ranks
    # =====================================================================
    SIGCOLS = {"S1_sue": "sue", "S2_rsue": "rsue", "S3_car3": "car3", "S4_early": "early"}
    RANK = {}
    for tag, c in SIGCOLS.items():
        RANK[tag] = pl.rank_in_cohort(evq, c)
        evq[f"rk_{tag}"] = RANK[tag]
    evq["rk_PRICE_mom20"] = pl.rank_in_cohort(evq, "mom20")
    for tag in list(SIGCOLS) + ["PRICE_mom20"]:
        r = evq[f"rk_{tag}"]
        out(f"  rank coverage {tag:14s}: {int(r.notna().sum()):5d} events ranked "
            f"({r.notna().mean():.0%}), long-leg events {int((r >= pl.LONG_Q).sum())}")

    fr = FR[PRIMARY]
    cb, cs = COST[PRIMARY]
    r_bm1_raw = (r_idx_price + DIV_YIELD / ANN)

    def build(rank_col: str, hold: int, side: str, ev_sub: pd.DataFrame | None = None,
              rebal: list | None = None, frk: str = PRIMARY, gap_index: bool = False,
              lag: int | None = None) -> dict:
        e = evq if ev_sub is None else ev_sub
        rk = e[rank_col]
        sel = e[rk >= pl.LONG_Q] if side == "long" else e[rk <= pl.MIRROR_Q]
        sel = sel[sel[rank_col].notna()]
        act = pl.active_sets(sel, hold, n_sess)
        rb = rebal_w if rebal is None else rebal
        tgt = pl.targets_from_active(act, rb, cal)
        f = FR[frk] if lag is None else Frictions(lag=lag, min_hold=2, limits=True,
                                                  cost_buy=FR[frk].cost_buy,
                                                  cost_sell=FR[frk].cost_sell)
        res = pl.run_book(st, tgt, f, rb,
                          gap_ret=r_bm1_raw if gap_index else None)
        res["n_events"] = len(sel)
        res["targets"] = tgt
        res["n_names"] = ([len(v) for v in tgt.values()] or [0])
        return res

    out("\n" + "=" * 100)
    out("SECTION 2 — Q3: EVENT-TIME ABNORMAL RETURN PROFILE (cadence-free core evidence)")
    out("=" * 100)
    ev_car = evq[np.isfinite(evq["sue"]) & evq["rk_S1_sue"].notna()].copy()
    M, keep = pl.car_matrix(ev_car, panel, lo=-5, hi=90)
    kept = ev_car.iloc[keep]
    out(f"  events with a complete [-5, +90] window: {len(kept)} of {len(ev_car)} "
        f"({len(ev_car)-len(kept)} truncated / incomplete, rule 7b)")
    out(f"  day-0 session was limit-UP locked for {float(kept['limup0'].mean()):.1%} of events")
    qs = pd.qcut(kept["rk_S1_sue"], 5, labels=[1, 2, 3, 4, 5])
    days = np.arange(-5, 91)
    out(f"  {'window':>14s} " + " ".join(f"{('Q'+str(q)):>8s}" for q in [1, 2, 3, 4, 5]) + "     Q5-Q1")
    for lbl, a, b in (("CAR[-5,-1]", -5, -1), ("CAR[0,+1]", 0, 1), ("CAR[+2,+5]", 2, 5),
                      ("CAR[+2,+21]", 2, 21), ("CAR[+2,+60]", 2, 60), ("CAR[+22,+60]", 22, 60),
                      ("CAR[+61,+90]", 61, 90)):
        sl = slice(int(a + 5), int(b + 5 + 1))
        vals = [float(M[np.asarray(qs == q), sl].sum(axis=1).mean()) for q in [1, 2, 3, 4, 5]]
        out(f"  {lbl:>14s} " + " ".join(f"{v:+8.2%}" for v in vals) + f"  {vals[4]-vals[0]:+8.2%}")
        ROWS.append(dict(kind="car", window=lbl, q1=vals[0], q2=vals[1], q3=vals[2],
                         q4=vals[3], q5=vals[4], q5_q1=vals[4] - vals[0], n=len(kept)))
    # t-stat on the reachable drift, Q5 vs Q1, per-event
    d5 = M[np.asarray(qs == 5), 7:66].sum(axis=1)
    d1 = M[np.asarray(qs == 1), 7:66].sum(axis=1)
    tt = (d5.mean() - d1.mean()) / np.sqrt(d5.var(ddof=1) / len(d5) + d1.var(ddof=1) / len(d1))
    out(f"  reachable drift CAR[+2,+60] Q5-Q1 = {d5.mean()-d1.mean():+.2%}  t = {tt:+.2f} "
        f"(n {len(d5)}/{len(d1)}, per-event, NOT adjusted for cross-event correlation)")
    ktr = kept["t"] < SPLIT_CUT
    for lbl, mask in (("TRAIN", ktr.to_numpy()), ("TEST", (~ktr).to_numpy())):
        v5 = M[np.asarray(qs == 5) & mask, 7:66].sum(axis=1)
        v1 = M[np.asarray(qs == 1) & mask, 7:66].sum(axis=1)
        out(f"    {lbl}: CAR[+2,+60] Q5 {v5.mean():+.2%} (n {len(v5)})  Q1 {v1.mean():+.2%} "
            f"(n {len(v1)})  gap {v5.mean()-v1.mean():+.2%}")
        ROWS.append(dict(kind="car_split", window=lbl, q5=float(v5.mean()),
                         q1=float(v1.mean()), q5_q1=float(v5.mean() - v1.mean()), n=len(v5)))
    flush()

    # =====================================================================
    out("\n" + "=" * 100)
    out("SECTION 3 — THE BOOKS, in money on 100 trieu VND (rule 7h)")
    out("=" * 100)
    L1 = build("rk_S1_sue", pl.H_PRIMARY, "long")
    if len(L1["ret"]) < 200:
        out("  PRIMARY BOOK EMPTY — aborting")
        flush()
        return
    W_START = L1["ret"].index[0]
    W = cal[(cal >= W_START) & (cal <= SPLIT_END)]
    base_date = cal[max(int(cal.get_loc(W_START)) - 1, 0)]
    L1c = build("rk_S1_sue", pl.H_PRIMARY, "long", gap_index=True)
    M1 = build("rk_S1_sue", pl.H_PRIMARY, "mirror")

    act_pool = pl.active_sets(evq[evq["rk_S1_sue"].notna()], pl.H_PRIMARY, n_sess)
    tgt_pool = pl.targets_from_active(act_pool, rebal_w, cal)
    Z1 = pl.run_book(st, tgt_pool, fr, rebal_w)

    def entry_cost(r: pd.Series, c: float) -> pd.Series:
        r2 = r.reindex(W).fillna(0.0).copy()
        r2.iloc[0] = r2.iloc[0] - c
        return r2

    r_BM1 = entry_cost(r_bm1_raw, cb)
    e1 = read_series("E1VFVN30", cal)
    r_BM2 = entry_cost(e1.pct_change(), cb) if e1 is not None else None

    RET = {"L1c_pead_long_idxpark": L1c["ret"].reindex(W).fillna(0.0),
           "L1_pead_long_cash": L1["ret"].reindex(W).fillna(0.0),
           "M1_pead_mirror_cash": M1["ret"].reindex(W).fillna(0.0),
           "Z1_announcers_EW": Z1["ret"].reindex(W).fillna(0.0),
           "BM1_index_hold": r_BM1}
    if r_BM2 is not None:
        RET["BM2_E1VFVN30_hold"] = r_BM2
    EQ = {k: to_equity(v, W, base_date) for k, v in RET.items()}

    TR_LBL = f"TRAIN {W[0].date()}..{SPLIT_CUT.date()}"
    TE_LBL = f"TEST  {SPLIT_CUT.date()}..{SPLIT_END.date()}"
    for lbl, a, b in ((TR_LBL, W[0], SPLIT_CUT), (TE_LBL, SPLIT_CUT, SPLIT_END),
                      (f"FULL  {W[0].date()}..{SPLIT_END.date()}", W[0], SPLIT_END)):
        out(f"\n--- {lbl} ---")
        out(f"  {'book':26s} {'CAGR':>8s} {'vol':>7s} {'Sharpe':>7s} {'maxDD':>8s} "
            f"{'100tr ->':>10s} {'vs BM1':>8s}")
        mb = _met(EQ["BM1_index_hold"], a, b)
        for k, eq in EQ.items():
            m = _met(eq, a, b)
            d = m["cagr"] - mb["cagr"] if np.isfinite(m["cagr"]) else np.nan
            out(f"  {k:26s} {m['cagr']:+8.2%} {m['vol']:7.2%} {m['sharpe']:+7.2f} "
                f"{m['maxdd']:8.1%} {money(eq, a, b):9.0f}tr {d:+8.2%}")
            ROWS.append(dict(kind="money", book=k, window=lbl, cagr=m["cagr"], vol=m["vol"],
                             sharpe=m["sharpe"], maxdd=m["maxdd"], money100=money(eq, a, b),
                             vs_bm1=d, n_sessions=m["n"]))
    out("\nbook mechanics (primary L1 long, H=60, weekly, base35):")
    nn = np.array(L1["n_names"])
    yrs = len(W) / ANN
    out(f"  entries {L1['n_events']} events · rebalances with a target {len(L1['targets'])} of "
        f"{len(rebal_w)} · episodes {L1['n_episodes']} · gap sessions {L1['gap_sessions']}")
    out(f"  names held: median {np.median(nn):.0f} p10 {np.percentile(nn,10):.0f} "
        f"p90 {np.percentile(nn,90):.0f} · share of rebalances with >= 5 names "
        f"{float((nn>=5).mean()):.1%}")
    out(f"  turnover {L1['turnover']:.2f}x/yr · blocked buys {L1['blocked_buy']} · blocked sells "
        f"{L1['blocked_sell']} · forced liquidations {L1['forced_liq']}")
    flush()

    # =====================================================================
    out("\n" + "=" * 100)
    out("SECTION 4 — MATCHED NULL + ZERO-LINE (PREREG §6.5, rule 7g)")
    out("=" * 100)
    tg_L1 = L1["targets"]
    null_tr, null_te, null_te_strip, null_full = [], [], [], []
    null_rets = []
    for seed in range(N_NULL_SEEDS):
        rng = np.random.default_rng(seed)
        tgt = {}
        for d, names in tg_L1.items():
            pool_d = tgt_pool.get(d, [])
            k = min(len(names), len(pool_d))
            if k > 0:
                tgt[d] = list(rng.choice(pool_d, size=k, replace=False))
        rn = pl.run_book(st, tgt, fr, rebal_w)["ret"].reindex(W).fillna(0.0)
        null_rets.append(rn)
        null_tr.append(ann_mean(rn[(rn.index >= W[0]) & (rn.index <= SPLIT_CUT)]))
        te = rn[(rn.index > SPLIT_CUT)]
        null_te.append(ann_mean(te))
        null_te_strip.append(crash_strip(te))
        null_full.append(ann_mean(rn))
    NT = dict(train=(float(np.nanmean(null_tr)), float(np.nanstd(null_tr, ddof=1))),
              test=(float(np.nanmean(null_te)), float(np.nanstd(null_te, ddof=1))),
              test_strip=(float(np.nanmean(null_te_strip)), float(np.nanstd(null_te_strip, ddof=1))),
              full=(float(np.nanmean(null_full)), float(np.nanstd(null_full, ddof=1))))
    for k, (mu, sd) in NT.items():
        out(f"  null[{k:10s}] {N_NULL_SEEDS} seeds, same names-per-week drawn from the SAME "
            f"week's announcers: mean {mu:+7.2%}/yr  sd {sd:5.2%}")
    out("  (this, not 0 and not the index, is the zero line for BAR-A — rule 7g)")
    mz_tr, mz_te = _met(EQ["Z1_announcers_EW"], W[0], SPLIT_CUT), _met(EQ["Z1_announcers_EW"], SPLIT_CUT, SPLIT_END)
    out(f"  Z1 announcer basket (EW of every active announcer): TRAIN {mz_tr['cagr']:+.2%} "
        f"TEST {mz_te['cagr']:+.2%}")
    flush()

    # =====================================================================
    out("\n" + "=" * 100)
    out("SECTION 5 — SENSITIVITY GRID (PREREG §10; run in full, reported in full, NEVER selected from)")
    out("=" * 100)

    def score(tag: str, r: pd.Series, trial: bool = False) -> dict:
        rr = r.reindex(W).fillna(0.0)
        CELLRET[tag] = rr
        eq = to_equity(rr, W, base_date)
        mtr, mte = _met(eq, W[0], SPLIT_CUT), _met(eq, SPLIT_CUT, SPLIT_END)
        ex_tr = ann_mean(rr[(rr.index >= W[0]) & (rr.index <= SPLIT_CUT)]) - NT["train"][0]
        ex_te = ann_mean(rr[rr.index > SPLIT_CUT]) - NT["test"][0]
        mb_tr, mb_te = _met(EQ["BM1_index_hold"], W[0], SPLIT_CUT), _met(EQ["BM1_index_hold"], SPLIT_CUT, SPLIT_END)
        row = dict(cell=tag, trial=trial, train_cagr=mtr["cagr"], test_cagr=mte["cagr"],
                   train_dd=mtr["maxdd"], test_dd=mte["maxdd"], test_sharpe=mte["sharpe"],
                   train_vs_null=ex_tr, test_vs_null=ex_te,
                   train_vs_bm1=mtr["cagr"] - mb_tr["cagr"], test_vs_bm1=mte["cagr"] - mb_te["cagr"])
        SENS[tag] = row
        out(f"  {tag:42s} TRAIN {mtr['cagr']:+7.2%} (vs null {ex_tr:+6.2%}) | "
            f"TEST {mte['cagr']:+7.2%} (vs null {ex_te:+6.2%}, vs BM1 {row['test_vs_bm1']:+6.2%}, "
            f"DD {mte['maxdd']:6.1%})")
        return row

    out("\n-- the 16 declared trials: 4 signals x 2 holds x 2 legs (long + mirror) --")
    for tag in SIGCOLS:
        for hold, hl in ((pl.H_PRIMARY, "H60"), (pl.H_SECONDARY, "H20")):
            for side in ("long", "mirror"):
                b = build(f"rk_{tag}", hold, side)
                score(f"T {tag} {hl} {side}", b["ret"], trial=True)
    flush()

    out("\n-- S1 cadence (daily target sets; execution axis, not a trial) --")
    rebal_d = [d for d in cal if d >= W0]
    score("S1 daily cadence (S1_sue H60 long)",
          build("rk_S1_sue", pl.H_PRIMARY, "long", rebal=rebal_d)["ret"])

    out("\n-- S2 pool: top-200 and ADV >= 5 ty VND (trials) --")
    for lbl, uni_alt in (("top200", st.universe("M", vf.HIST_MOM, top_n=200)),
                         ("ADV>=5ty", vf.universe_at(st.elig(vf.HIST_MOM, min_turn=5e9),
                                                     st.medturn, vf._rebal_dates(cal, "M")))):
        e2 = ev_all.copy()
        e2["in_pool2"] = pl.pool_membership(e2, cal, uni_alt)
        e2 = e2[e2["in_pool2"] & e2["has_publish"] & (e2["t"] >= W0)].sort_values(["t", "symbol"]).reset_index(drop=True)
        e2["rk_S1_sue"] = pl.rank_in_cohort(e2, "sue")
        score(f"S2 pool {lbl} (S1_sue H60 long)",
              build("rk_S1_sue", pl.H_PRIMARY, "long", ev_sub=e2)["ret"], trial=True)
        out(f"      pool events {len(e2)}, ranked {int(e2['rk_S1_sue'].notna().sum())}")

    out("\n-- S3 ranking cohort: current fiscal period so far (trial) --")
    evq["rk_qcohort"] = pl.rank_in_quarter_cohort(evq, "sue")
    score("S3 current-quarter cohort (S1_sue H60 long)",
          build("rk_qcohort", pl.H_PRIMARY, "long")["ret"], trial=True)

    out("\n-- S4 surprise scaling: delta profit / avg total assets (trial) --")
    evq["rk_sue_ta"] = pl.rank_in_cohort(evq, "sue_ta")
    score("S4 sue_ta scaling (H60 long)", build("rk_sue_ta", pl.H_PRIMARY, "long")["ret"], trial=True)

    out("\n-- S5 quarter: exclude Q2 (the late-anchor quarter), and per-quarter books (trial) --")
    ev_nq2 = evq[evq["quarter"] != 2].copy()
    score("S5 exclude Q2 (S1_sue H60 long)",
          build("rk_S1_sue", pl.H_PRIMARY, "long", ev_sub=ev_nq2)["ret"], trial=True)

    out("\n-- S6 PIT rule: statutory lag applied to EVERY period, same window (trial) --")
    ev_st = pdta.build_events(fin_syms, verbose=False)
    ev_st = pdta.attach_sessions(ev_st, cal, "eff_date_stat")
    ev_st["lag_days"] = (ev_st["eff_date_stat"] - ev_st["period_end"]).dt.days
    ev_st = ev_st[(ev_st["lag_days"] >= pl.LAG_MIN) & (ev_st["lag_days"] <= pl.LAG_MAX)
                  & (ev_st["i_t"] > 0)].sort_values(["t", "symbol"]).reset_index(drop=True)
    ev_st["i_next"] = pl.next_event_index(ev_st, n_sess)
    ev_st["in_pool"] = pl.pool_membership(ev_st, cal, uni_m)
    ev_stp = ev_st[ev_st["in_pool"] & (ev_st["t"] >= W0)].sort_values(["t", "symbol"]).reset_index(drop=True)
    ev_stp["rk_S1_sue"] = pl.rank_in_cohort(ev_stp, "sue")
    score("S6 statutory lag for every period", build("rk_S1_sue", pl.H_PRIMARY, "long", ev_sub=ev_stp)["ret"], trial=True)

    out("\n-- S8 universe: non-financial only (model_type 1/2/3) (trial) --")
    ev_nf = evq[evq["model_type"].isin([1, 2, 3])].copy()
    score("S8 non-financial only (S1_sue H60 long)",
          build("rk_S1_sue", pl.H_PRIMARY, "long", ev_sub=ev_nf)["ret"], trial=True)
    out(f"      {len(ev_nf)} of {len(evq)} primary events are non-financial")

    out("\n-- S10 cost bracket (same signal/universe: NOT counted as DSR trials) --")
    for fk in ("cheap25", "base35", "exp50", "x2_70"):
        score(f"S10 {fk}", build("rk_S1_sue", pl.H_PRIMARY, "long", frk=fk)["ret"])

    out("\n-- S11 execution: delay, limits off, entry-price bracket (rule 7i) --")
    score("S11 delay +1 session", build("rk_S1_sue", pl.H_PRIMARY, "long", lag=2)["ret"])
    score("S11 CHEAT fill at close of t (lag=0)", build("rk_S1_sue", pl.H_PRIMARY, "long", lag=0)["ret"])
    tgtL = L1["targets"]
    rb_dates = sorted(tgtL)
    prev: set = set()
    fills = []
    posmap = {d: i for i, d in enumerate(cal)}
    for d in rb_dates:
        cur = set(tgtL[d])
        newn = cur - prev
        i_f = posmap[d] + 1
        if i_f < n_sess:
            for s in newn:
                fills.append((i_f, s))
        prev = cur
    O, H_, L_ = (panel["open"].to_numpy(dtype=float), panel["high"].to_numpy(dtype=float),
                 panel["low"].to_numpy(dtype=float))
    off = {"open": [], "high": [], "low": []}
    for i_f, s in fills:
        j = cidx.get(s)
        if j is None or not np.isfinite(C[i_f, j]) or C[i_f, j] <= 0:
            continue
        off["open"].append(O[i_f, j] / C[i_f, j] - 1.0)
        off["high"].append(H_[i_f, j] / C[i_f, j] - 1.0)
        off["low"].append(L_[i_f, j] / C[i_f, j] - 1.0)
    bps = {k: float(np.nanmean(v)) for k, v in off.items()}
    out(f"     entry fills measured: {len(fills)} · mean open/close-1 {bps['open']:+.2%} · "
        f"high {bps['high']:+.2%} · low {bps['low']:+.2%}")
    for nm, sh in (("OPEN", bps["open"]), ("HIGH(worst)", bps["high"]), ("LOW(best)", bps["low"])):
        f2 = Frictions(lag=1, min_hold=2, limits=True,
                       cost_buy=max(FR[PRIMARY].cost_buy + sh, 0.0), cost_sell=FR[PRIMARY].cost_sell)
        act = pl.active_sets(evq[(evq["rk_S1_sue"] >= pl.LONG_Q) & evq["rk_S1_sue"].notna()],
                             pl.H_PRIMARY, n_sess)
        rr = pl.run_book(st, pl.targets_from_active(act, rebal_w, cal), f2, rebal_w)["ret"]
        score(f"S11 entry-price bracket {nm}", rr)
    fnl = Frictions(lag=1, min_hold=2, limits=False, cost_buy=cb, cost_sell=cs)
    act = pl.active_sets(evq[(evq["rk_S1_sue"] >= pl.LONG_Q) & evq["rk_S1_sue"].notna()],
                         pl.H_PRIMARY, n_sess)
    score("S11 limits OFF (buy the limit-up name)",
          pl.run_book(st, pl.targets_from_active(act, rebal_w, cal), fnl, rebal_w)["ret"])

    out("\n-- S12 cash policy --")
    score("S12 L1 true cash", RET["L1_pead_long_cash"])
    score("S12 L1c index-parked (PRIMARY money book)", RET["L1c_pead_long_idxpark"])

    out("\n-- S13 concentration: drop the 5 most-held names --")
    cnt: dict = {}
    for d, v in tgtL.items():
        if d >= SPLIT_CUT:
            for s in v:
                cnt[s] = cnt.get(s, 0) + 1
    top_held = sorted(cnt.items(), key=lambda x: -x[1])[:8]
    out("     most-held in TEST: " + " ".join(f"{s}({n})" for s, n in top_held))
    drop5 = {s for s, _ in top_held[:5]}
    score("S13 drop-5-most-held", build("rk_S1_sue", pl.H_PRIMARY, "long",
                                        ev_sub=evq[~evq["symbol"].isin(drop5)])["ret"])

    out("\n-- G2(g) PRICE-BASELINE CONTROL (PREREG §8-A4) --")
    pc_long = build("rk_PRICE_mom20", pl.H_PRIMARY, "long")
    pc_mir = build("rk_PRICE_mom20", pl.H_PRIMARY, "mirror")
    score("G2g price control mom20 long", pc_long["ret"])
    score("G2g price control mom20 mirror", pc_mir["ret"])
    flush()

    # =====================================================================
    out("\n" + "=" * 100)
    out("SECTION 6 — BATTERY / DIAGNOSTICS (downgrade-only)")
    out("=" * 100)

    out("\nB2 — per calendar-year return, primary cells vs BM1")
    ys = {k: yearly_full(v) for k, v in EQ.items()}
    yrs_idx = sorted(set().union(*[set(v.index) for v in ys.values()]))
    out(f"  {'year':6s} " + " ".join(f"{k.split('_')[0]:>9s}" for k in EQ))
    for y in yrs_idx:
        out(f"  {y:<6d} " + " ".join(f"{ys[k].get(y, np.nan):+9.1%}" if y in ys[k].index
                                     else "      n/a" for k in EQ))

    out("\nB2b — per-quarter books (S1_sue H60 long, events of one fiscal quarter only)")
    for q in (1, 2, 3, 4):
        eq_ = evq[evq["quarter"] == q]
        b = build("rk_S1_sue", pl.H_PRIMARY, "long", ev_sub=eq_)
        if len(b["ret"]) > 200:
            score(f"B2b quarter Q{q} only", b["ret"])

    out("\nB3 — year-strip: FULL excess of L1c over BM1")
    exf = ex_series(RET["L1c_pead_long_idxpark"], r_BM1, W[0], SPLIT_END)
    strip_rows = dict(full=ann_mean(exf), ex21=ann_mean(exf[exf.index.year != 2021]),
                      ex2021=ann_mean(exf[~exf.index.year.isin([2020, 2021])]))
    out(f"  full {strip_rows['full']:+7.2%}   ex-2021 {strip_rows['ex21']:+7.2%}   "
        f"ex-2020&21 {strip_rows['ex2021']:+7.2%}")

    out("\nC4 — controls: rank-OLS residual of S1 within the trailing cohort")
    CTL = {"mom20": ["mom20"], "mom126": ["mom126"], "logmcap": ["logmcap"],
           "vol126": ["vol126"], "flow20": ["flow20"],
           "ALL": ["mom126", "mom20", "logmcap", "vol126", "flow20"]}
    ex_raw_te = SENS["T S1_sue H60 long"]["test_vs_null"]
    for name, ctls in CTL.items():
        cc = [c for c in ctls if c in evq.columns]
        evq[f"rk_res_{name}"] = pl.rank_in_cohort(
            evq.assign(_r=pl.resid_in_cohort(evq, "sue", cc)), "_r")
        b = build(f"rk_res_{name}", pl.H_PRIMARY, "long")
        row = score(f"C4 S1 residualised on {name}", b["ret"])
        keep = row["test_vs_null"] / ex_raw_te if abs(ex_raw_te) > 1e-9 else np.nan
        out(f"      retention of the raw TEST excess-vs-null: {keep:.0%}")
    for c in ("mom20", "mom126", "car3", "vol126", "logmcap", "flow20"):
        j = evq[["sue", c]].dropna()
        rc = j["sue"].rank().corr(j[c].rank()) if len(j) > 50 else np.nan
        out(f"      rank-corr(S1_sue, {c:8s}) = {rc:+.3f}   (n {len(j)})")

    out("\nB9 — simulator QA")
    orc = gy.oracle_signal(panel, 21)
    ORC = orc.to_numpy(dtype=float)
    evq["oracle"] = _feat_ev = np.array([ORC[int(i), int(j)] if j >= 0 and i >= 0 else np.nan
                                         for i, j in zip(evq["i_t"], [cidx.get(s, -1) for s in evq["symbol"]])])
    evq["rk_oracle"] = pl.rank_in_cohort(evq, "oracle")
    for lag in (1, 2, 5):
        b = build("rk_oracle", pl.H_PRIMARY, "long", lag=lag)
        m = _met(to_equity(b["ret"], W, base_date), SPLIT_CUT, SPLIT_END)
        out(f"  oracle(+21d) lag={lag}: TEST CAGR {m['cagr']:+8.1%}  (must be large and decay with lag)")
    out(f"  same-close cheat fill (lag=0) TEST {SENS['S11 CHEAT fill at close of t (lag=0)']['test_cagr']:+.2%}"
        f" vs honest {SENS['T S1_sue H60 long']['test_cagr']:+.2%} (cheat must be better)")
    out("  cost monotonicity: " + " ".join(f"{k}:{SENS[f'S10 {k}']['test_cagr']:+.2%}"
                                           for k in ("cheap25", "base35", "exp50", "x2_70")))

    out("\nB10 — mirror symmetry (the mechanism check; the owner cannot short)")
    for hl, hold in (("H60", pl.H_PRIMARY), ("H20", pl.H_SECONDARY)):
        lo_ = SENS[f"T S1_sue {hl} long"]
        mi_ = SENS[f"T S1_sue {hl} mirror"]
        out(f"  {hl}: long TEST vs null {lo_['test_vs_null']:+6.2%} · mirror {mi_['test_vs_null']:+6.2%} "
            f"· long-minus-mirror {lo_['test_cagr']-mi_['test_cagr']:+6.2%}/yr")

    out("\nB11 — model-type composition of the long leg vs the pool")
    lng = evq[(evq["rk_S1_sue"] >= pl.LONG_Q)]
    fin_share_leg = float(lng["model_type"].isin([89, 90, 101, 102, 103, 411, 412, 413]).mean())
    fin_share_pool = float(evq["model_type"].isin([89, 90, 101, 102, 103, 411, 412, 413]).mean())
    out(f"  financial (bank/broker/insurer) share of long-leg events {fin_share_leg:.1%} "
        f"vs pool {fin_share_pool:.1%}")
    flush()

    # =====================================================================
    out("\n" + "=" * 100)
    out("SECTION 7 — SECONDARY ERA 2009-2018 (statutory lag, PREREG §4f; replication, never primary)")
    out("=" * 100)
    ev_s2 = ev_st[ev_st["in_pool"] & (ev_st["t"] >= SEC_START) & (ev_st["t"] < SEC_END)].copy()
    ev_s2 = ev_s2.sort_values(["t", "symbol"]).reset_index(drop=True)
    ev_s2["rk_S1_sue"] = pl.rank_in_cohort(ev_s2, "sue")
    rb2 = [d for d in vf._rebal_dates(cal, "W") if SEC_START <= d < SEC_END]
    b2 = build("rk_S1_sue", pl.H_PRIMARY, "long", ev_sub=ev_s2, rebal=rb2)
    if len(b2["ret"]) > 200:
        W2 = b2["ret"].index
        act2 = pl.active_sets(ev_s2[ev_s2["rk_S1_sue"].notna()], pl.H_PRIMARY, n_sess)
        z2 = pl.run_book(st, pl.targets_from_active(act2, rb2, cal), fr, rb2)["ret"].reindex(W2).fillna(0.0)
        eq2 = to_equity(b2["ret"], W2, cal[max(int(cal.get_loc(W2[0])) - 1, 0)])
        eqz = to_equity(z2, W2, cal[max(int(cal.get_loc(W2[0])) - 1, 0)])
        eqi = to_equity(r_bm1_raw.reindex(W2).fillna(0.0), W2, cal[max(int(cal.get_loc(W2[0])) - 1, 0)])
        m2, mz, mi = (_met(eq2, W2[0], W2[-1]), _met(eqz, W2[0], W2[-1]), _met(eqi, W2[0], W2[-1]))
        out(f"  window {W2[0].date()}..{W2[-1].date()}  events {b2['n_events']}")
        out(f"  SUE long  CAGR {m2['cagr']:+7.2%}  Sharpe {m2['sharpe']:+5.2f}  DD {m2['maxdd']:7.1%}")
        out(f"  announcer EW  {mz['cagr']:+7.2%}   VN-Index+div {mi['cagr']:+7.2%}")
        out(f"  excess vs announcer basket {m2['cagr']-mz['cagr']:+7.2%}/yr  "
            f"(prior: 'delayed and weak' — every firm shares one effective date per quarter)")
        ROWS.append(dict(kind="secondary_era", book="S1_sue H60 long 2009-2018",
                         cagr=m2["cagr"], sharpe=m2["sharpe"], maxdd=m2["maxdd"],
                         vs_pool=m2["cagr"] - mz["cagr"], vs_bm1=m2["cagr"] - mi["cagr"]))
    else:
        out("  too few sessions to evaluate")
    flush()

    # =====================================================================
    out("\n" + "=" * 100)
    out("SECTION 8 — DSR (PREREG §9-B4, §12; rule 7j)")
    out("=" * 100)
    from hlbot.backtest.deflated_sharpe import deflated_sharpe_ratio
    trial_keys = [k for k, v in SENS.items() if v.get("trial")]
    trial_sh = []
    for k in trial_keys:
        exx = ex_series(CELLRET[k], r_BM1, SPLIT_CUT, SPLIT_END)
        trial_sh.append(float(exx.mean() / exx.std()) if len(exx) > 20 and exx.std() > 0 else 0.0)
    out(f"  declared trial pool = {len(trial_sh)} looks; daily excess-vs-BM1 Sharpes "
        f"min {min(trial_sh):+.4f} max {max(trial_sh):+.4f}")
    ex_prim = list(ex_series(RET["L1c_pead_long_idxpark"], r_BM1, SPLIT_CUT, SPLIT_END).dropna())
    dsr_rows = {}
    for n in (4, 16, 23):
        d = deflated_sharpe_ratio(ex_prim, trial_sh, n_trials=n)
        dsr_rows[n] = float(d.dsr)
        out(f"  L1c vs BM1  n_trials={n:3d}: SR_hat {d.sr_hat:+.4f} sr0 {d.sr0:+.4f} "
            f"PSR {d.psr_vs_zero:.3f} DSR {d.dsr:.3f} -> {'PASS' if d.dsr > 0.95 else 'FAIL'}")
    ex_null = list((CELLRET["T S1_sue H60 long"] - pd.concat(null_rets, axis=1).mean(axis=1))
                   .reindex(W).fillna(0.0)[lambda s: s.index > SPLIT_CUT])
    d_ctx = deflated_sharpe_ratio(ex_null, trial_sh, n_trials=16)
    out(f"  [context, not the bar] long book vs the MEAN matched null, n=16: DSR {d_ctx.dsr:.3f}")

    # =====================================================================
    out("\n" + "=" * 100)
    out("SECTION 9 — BAR-A / BAR-B, scored mechanically (PREREG §8, §9)")
    out("=" * 100)
    prim = SENS["T S1_sue H60 long"]
    a_tr, a_te = prim["train_vs_null"], prim["test_vs_null"]
    dead = 0.5 * NT["train"][1]
    train_inconclusive = abs(a_tr) < dead
    A1 = bool(a_tr > 0 and a_te > 0 and not train_inconclusive)
    A2 = bool(SENS["S10 x2_70"]["test_vs_null"] > 0)
    ex_te_book = ex_series(CELLRET["T S1_sue H60 long"], pd.Series(0.0, index=W), SPLIT_CUT, SPLIT_END)
    strip_real = crash_strip(ex_te_book)
    mu_s, sd_s = NT["test_strip"]
    z_strip = (strip_real - mu_s) / sd_s if sd_s else np.nan
    A3 = bool(np.isfinite(z_strip) and z_strip >= 0)
    gap_sig = SENS["T S1_sue H60 long"]["test_cagr"] - SENS["T S1_sue H60 mirror"]["test_cagr"]
    gap_px = SENS["G2g price control mom20 long"]["test_cagr"] - SENS["G2g price control mom20 mirror"]["test_cagr"]
    repro = gap_px / gap_sig if abs(gap_sig) > 1e-9 else np.nan
    A4 = bool(np.isfinite(repro) and repro < 0.70)
    out(f"  A1 excess vs matched null  TRAIN {a_tr:+.2%} (dead zone +-{dead:.2%}, "
        f"inconclusive={train_inconclusive}) · TEST {a_te:+.2%}  -> {A1}")
    out(f"  A2 at x2_70 TEST vs null {SENS['S10 x2_70']['test_vs_null']:+.2%}  -> {A2}")
    out(f"  A3 crash-strip {strip_real:+.2%} vs stripped null {mu_s:+.2%} (sd {sd_s:.2%}) "
        f"z {z_strip:+.2f}  -> {A3}")
    out(f"  A4 price-control mom20 reproduces {repro:.0%} of the long-minus-mirror gap "
        f"({gap_px:+.2%} of {gap_sig:+.2%})  -> {A4}")
    BARA = dict(A1=A1, A2=A2, A3=A3, A4=A4)

    mL_tr, mL_te = _met(EQ["L1c_pead_long_idxpark"], W[0], SPLIT_CUT), _met(EQ["L1c_pead_long_idxpark"], SPLIT_CUT, SPLIT_END)
    mB_tr, mB_te = _met(EQ["BM1_index_hold"], W[0], SPLIT_CUT), _met(EQ["BM1_index_hold"], SPLIT_CUT, SPLIT_END)
    B1 = bool(mL_tr["cagr"] > mB_tr["cagr"] and mL_te["cagr"] > mB_te["cagr"])
    B2 = bool(mL_tr["maxdd"] >= mB_tr["maxdd"] and mL_te["maxdd"] >= mB_te["maxdd"])
    B3 = bool(strip_rows["ex2021"] > 0)
    B4 = bool(dsr_rows[16] > 0.95)
    out(f"  B1 money  TRAIN {mL_tr['cagr']:+.2%} vs {mB_tr['cagr']:+.2%} · TEST {mL_te['cagr']:+.2%} "
        f"vs {mB_te['cagr']:+.2%}  -> {B1}")
    out(f"  B2 maxDD  TRAIN {mL_tr['maxdd']:.1%} vs {mB_tr['maxdd']:.1%} · TEST {mL_te['maxdd']:.1%} "
        f"vs {mB_te['maxdd']:.1%}  -> {B2}")
    out(f"  B3 ex-2020&21 excess {strip_rows['ex2021']:+.2%}  -> {B3}")
    out(f"  B4 DSR n=16 {dsr_rows[16]:.3f}  -> {B4}")
    BARB = dict(B1=B1, B2=B2, B3=B3, B4=B4)

    nA, nB = sum(BARA.values()), sum(BARB.values())
    if nA == 4:
        verdict, kill_type = "TRANSFERS-AS-SIGNAL", None
    elif nA == 3 and not (BARA["A2"] and BARA["A3"]):
        verdict, kill_type = "PARKED", None
    else:
        verdict = "KILL"
        if not A4:
            kill_type = 4
        elif not A3:
            kill_type = 3
        elif not A2:
            kill_type = 2
        else:
            kill_type = 1
    med_names = float(np.median(np.array(L1["n_names"])))
    if med_names < 5 or float((np.array(L1["n_names"]) < 5).mean()) > 0.25:
        verdict = "INCONCLUSIVE-POWER"
    out(f"\n  BAR-A {nA}/4  {BARA}")
    out(f"  BAR-B {nB}/4  {BARB}")
    out(f"\n  MECHANICAL VERDICT: {verdict}" + (f"  kill-type {kill_type}" if kill_type else ""))
    out("  (PREREG §0c-1: restatement survivorship caps this campaign at TRANSFERS-AS-SIGNAL;")
    out("   PROMISING is not available whatever the bars say.)")

    # =====================================================================
    out("\n" + "=" * 100)
    out("SECTION 10 — CURRENT STATE at the last bar (the only forward-looking artifact)")
    out("=" * 100)
    last = cal[-1]
    i_last = n_sess - 1
    cur = evq[(evq["i_t"] > i_last - pl.H_PRIMARY) & (evq["i_t"] <= i_last)
              & (evq["rk_S1_sue"] >= pl.LONG_Q)].copy()
    cur = cur.sort_values("rk_S1_sue", ascending=False)
    out(f"  last session {last.date()}; positive-surprise names whose {pl.H_PRIMARY}-session "
        f"window is still open: {len(cur)}")
    if len(cur):
        out("    " + " ".join(cur["symbol"].tolist()[:40]))
        cur[["symbol", "period", "publish_date", "t", "sue", "rk_S1_sue", "car3", "mom20",
             "quarter"]].to_csv(os.path.join(HERE, "current_state.csv"), index=False)

    with open(os.path.join(HERE, "verdict.json"), "w") as fh:
        json.dump(dict(verdict=verdict, kill_type=kill_type, bar_a=BARA, bar_b=BARB,
                       n_bar_a=nA, n_bar_b=nB,
                       primary=dict(train_vs_null=a_tr, test_vs_null=a_te,
                                    train_cagr=prim["train_cagr"], test_cagr=prim["test_cagr"],
                                    test_dd=prim["test_dd"]),
                       money=dict(L1c_train=mL_tr["cagr"], L1c_test=mL_te["cagr"],
                                  L1c_dd_train=mL_tr["maxdd"], L1c_dd_test=mL_te["maxdd"],
                                  bm1_train=mB_tr["cagr"], bm1_test=mB_te["cagr"],
                                  bm1_dd_train=mB_tr["maxdd"], bm1_dd_test=mB_te["maxdd"]),
                       null=NT, z_strip=float(z_strip), price_repro=float(repro),
                       dsr=dsr_rows, ex_2020_21=strip_rows["ex2021"],
                       n_events=int(prim.get("n_events", n_primary)),
                       window=dict(W0=str(W[0].date()), cut=str(SPLIT_CUT.date()),
                                   end=str(SPLIT_END.date()))), fh, indent=2, default=float)
    dump_results()
    out(f"\nDONE in {time.time() - t0:.0f}s")
    flush()


if __name__ == "__main__":
    main()
