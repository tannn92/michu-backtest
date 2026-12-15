"""TEST runner for `vn-earnings-timeliness-2026-09`.

PREREG.md is FROZEN (sha256 3122373cfd2722905c13117754a17f59ce4a4f4b5b9b31f77e5cd914437e94d3,
2026-09-04T04:16:19Z); this file executes it and is written AFTER the freeze.

Everything statistical is imported from the campaigns this one must be comparable to:
simulator / frictions / PIT universe from `opus5-sweep-2026-08/vn-factors`; panel + QA probes
from `vn-graveyard-transfer-2026-09`; statement reader / PIT effective date / controls from
`vn-flow-fundamental-2026-09`; event table / trailing-cohort ranking / event->calendar targets /
episode wrapper / CAR matrix from the parent `vn-pead-2026-09`. New here: the timeliness
features (`tim_data`), the SAME-DAY calendar null, the explicit calendar book, and the scoring.

    .venv/bin/python research/vn-earnings-timeliness-2026-09/harness.py <scratch> [gate|all]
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
PEAD = os.path.abspath(os.path.join(HERE, "..", "vn-pead-2026-09"))
for p in (HERE, PARENT, GY, FF, PEAD):
    sys.path.insert(0, p)

import gy_factors as gy                                               # noqa: E402
import pead_data as pdta                                              # noqa: E402
import pead_lib as pl                                                 # noqa: E402
import tim_data as td                                                 # noqa: E402
import vn_factors as vf                                               # noqa: E402
import vn_store                                                       # noqa: E402
import vnff_data as vd                                                # noqa: E402
from run_factors import Study                                         # noqa: E402
from vn_sim import ANN, Frictions, metrics, yearly_full               # noqa: E402

# --- frozen constants (PREREG §4d, §5, §6, §7a) ----------------------------
FR = {
    "cheap25": Frictions(lag=1, min_hold=2, limits=True, cost_buy=0.0010, cost_sell=0.0015),
    "base35":  Frictions(lag=1, min_hold=2, limits=True, cost_buy=0.00125, cost_sell=0.00225),
    "exp50":   Frictions(lag=1, min_hold=2, limits=True, cost_buy=0.0020, cost_sell=0.0030),
    "x2_70":   Frictions(lag=1, min_hold=2, limits=True, cost_buy=0.0025, cost_sell=0.0045),
}
PRIMARY = "base35"
N_NULL_SEEDS = 50
STRIP_K = 20
DIV_YIELD = 0.015
H_PRIM, H_SEC = 60, 20                       # PREREG §5: primary hold 60 (§4e power)
W0_EXPECT = pd.Timestamp("2019-04-18")
SPLIT_CUT = pd.Timestamp("2022-06-30")
SPLIT_END = pd.Timestamp("2026-08-28")
MIN_SYMBOL_DIRS, MIN_PANEL_SYMBOLS, MIN_SESSIONS, MIN_FIN_DIRS = 1400, 1500, 5500, 1350
MIN_EVENTS, MIN_MED_LONG, MIN_MED_CAND = 2500, 8, 2
DSR_N = (3, 28, 44, 48)   # 44 = frozen bar (28+16); 48 = with the 4 T2b cells (D1)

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
    rows = list(ROWS) + [dict(kind="cell", **v) for v in SENS.values()]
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
def data_gate(panel: dict, f: dict) -> tuple[bool, list]:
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
    checks.append(("publish_date cov HSX/HNX 2018+", f"{f['pub_cov']:.1%}", ">= 95%",
                   f["pub_cov"] >= 0.95))
    checks.append(("primary events, finite T1", f["n_t1"], f">= {MIN_EVENTS}",
                   f["n_t1"] >= MIN_EVENTS))
    checks.append(("median LONG-leg names H=60", f"{f['med_long']:.1f}", f">= {MIN_MED_LONG}",
                   f["med_long"] >= MIN_MED_LONG))
    checks.append(("median same-day candidates", f"{f['med_cand']:.1f}", f">= {MIN_MED_CAND}",
                   f["med_cand"] >= MIN_MED_CAND))
    checks.append(("W0", str(f["W0"].date()), "== 2019-04-18", f["W0"] == W0_EXPECT))
    checks.append(("split cut / end", f"{SPLIT_CUT.date()} / {SPLIT_END.date()}",
                   "frozen PREREG §4d", True))
    return all(c[3] for c in checks), checks


# ===========================================================================
def main() -> None:
    scratch = sys.argv[1]
    section = sys.argv[2] if len(sys.argv) > 2 else "all"
    t0 = time.time()
    out("#" * 100)
    out("# vn-earnings-timeliness-2026-09 — TEST RUN")
    out("# PREREG frozen sha256 3122373cfd2722905c13117754a17f59ce4a4f4b5b9b31f77e5cd914437e94d3")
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
    ev_all = td.build_events(fin_syms, verbose=False)
    ev_all = pdta.attach_sessions(ev_all, cal, "eff_date")
    ev_all = ev_all[(ev_all["lag_days"] >= pl.LAG_MIN) & (ev_all["lag_days"] <= pl.LAG_MAX)
                    & (ev_all["i_t"] > 0)].copy()
    ev_all = ev_all.sort_values(["t", "symbol"]).reset_index(drop=True)
    ev_all["i_next"] = pl.next_event_index(ev_all, n_sess)
    uni_m = st.universe("M", vf.HIST_MOM)
    ev_all["in_pool"] = pl.pool_membership(ev_all, cal, uni_m)

    # timeliness features (PREREG §5) — HIGH = EARLY
    ev_all = td.add_timeliness(ev_all, ev_all["in_pool"].to_numpy(), min_priors=1)
    ev_strict = td.add_timeliness(ev_all, ev_all["in_pool"].to_numpy(), min_priors=2)
    ev_all["T1_strict"] = ev_strict["T1"].to_numpy()
    ev_all = ev_all.sort_values(["t", "symbol"]).reset_index(drop=True)

    # --- price-derived control features (all known at the close of t) ------
    C = panel["close"].to_numpy(dtype=float)
    R = panel["ret"].to_numpy(dtype=float)
    IX = r_idx_price.to_numpy(dtype=float)
    IXC = ixs.reindex(cal).to_numpy(dtype=float)
    VOL126 = panel["ret"].rolling(126, min_periods=100).std().to_numpy(dtype=float)
    LIMUP = panel["lim_up"].to_numpy()
    cidx = {s: j for j, s in enumerate(cols)}
    jj = np.array([cidx.get(s, -1) for s in ev_all["symbol"]])
    it = ev_all["i_t"].to_numpy()
    okj = jj >= 0

    def _feat(fn):
        v = np.full(len(ev_all), np.nan)
        for n in np.nonzero(okj)[0]:
            v[n] = fn(int(it[n]), int(jj[n]))
        return v

    def _mktadj(i, j, w):
        if i < w or not np.isfinite(C[i, j]) or not np.isfinite(C[i - w, j]) or C[i - w, j] <= 0:
            return np.nan
        return (C[i, j] / C[i - w, j] - 1.0) - (IXC[i] / IXC[i - w] - 1.0)

    ev_all["mom20"] = _feat(lambda i, j: _mktadj(i, j, 20))
    ev_all["mom126"] = _feat(lambda i, j: _mktadj(i, j, 126))
    ev_all["vol126"] = _feat(lambda i, j: VOL126[i, j])
    ev_all["px_t"] = _feat(lambda i, j: C[i, j])
    ev_all["logmcap"] = np.log((pd.to_numeric(ev_all["shares"], errors="coerce")
                                * ev_all["px_t"]).where(lambda s: s > 0))
    ev_all["limup0"] = _feat(lambda i, j: float(LIMUP[i - 1, j]) if i >= 1 else np.nan)
    # survivorship probe: does the name's price series end within 250 sessions of the event?
    LASTI = {}
    cl = panel["close"]
    for s in cols:
        lv = cl[s].last_valid_index()
        LASTI[s] = int(cal.get_loc(lv)) if lv is not None else -1
    ev_all["dies_250"] = [1.0 if (LASTI.get(s, -1) >= 0 and 0 <= LASTI[s] - int(i) <= 250) else 0.0
                          for i, s in zip(ev_all["i_t"], ev_all["symbol"])]

    pool_syms = sorted(set(ev_all.loc[ev_all["in_pool"], "symbol"]))
    fo = vd.load_foreign(cal, pool_syms, fields=("net_val",), verbose=False)
    adv60 = panel["turnover"].rolling(60, min_periods=36).mean()
    fnet = (fo["net_val"].rolling(20, min_periods=14).sum()
            / (adv60.reindex(columns=fo["net_val"].columns) * 20.0).replace(0.0, np.nan))
    FN = fnet.reindex(columns=cols).to_numpy(dtype=float)
    ev_all["flow20"] = _feat(lambda i, j: FN[i, j])

    # ---------------- primary event set ------------------------------------
    base = ev_all[ev_all["in_pool"] & ev_all["has_publish"]].copy()
    W0 = base.loc[np.isfinite(base["T1"]), "t"].min()
    evq = base[base["t"] >= W0].sort_values(["t", "symbol"]).reset_index(drop=True)

    lst = pd.read_csv(sorted(glob.glob(os.path.join(vn_store.STORE, "_meta", "listing_*.csv")))[-1])
    lst["symbol"] = lst["symbol"].astype(str).str.upper()
    exch = dict(zip(lst["symbol"], lst["exchange"].astype(str)))
    ev_all["exch"] = ev_all["symbol"].map(exch).fillna("?")
    evq["exch"] = evq["symbol"].map(exch).fillna("?")
    big = ev_all[(ev_all["fyear"] >= 2018) & ev_all["exch"].isin(["HSX", "HNX"])]
    pub_cov = float(big["has_publish"].mean()) if len(big) else 0.0

    # ranks (PREREG §5)
    evq["rk_T1"] = pl.rank_in_cohort(evq, "T1")
    evq["rk_T2"] = pl.rank_in_quarter_cohort(evq, "T2raw", min_ref=20)
    evq["rk_T2b"] = pl.rank_in_cohort(evq, "T2raw")      # D1 repair, see DISCLOSURES
    evq["rk_S4_parent"] = pl.rank_in_cohort(evq, "S4_parent")
    evq["rk_T1_lag1"] = pl.rank_in_cohort(evq, "T1_lag1")
    evq["rk_T1_strict"] = pl.rank_in_cohort(evq, "T1_strict")
    evq["rk_PRICE_mom20"] = pl.rank_in_cohort(evq, "mom20")
    evq["rk_T3"] = evq["rk_T1"]                      # ranking is T1; the SUE>0 mask is applied
    MASK3 = (pd.to_numeric(evq["sue"], errors="coerce") > 0).to_numpy()

    n_t1 = int(np.isfinite(evq["T1"]).sum())
    sel_prim = evq[(evq["rk_T1"] >= pl.LONG_Q) & evq["rk_T1"].notna()]
    act_long = pl.active_sets(sel_prim, H_PRIM, n_sess)
    nl = np.array([len(s) for s in act_long])[cal >= W0]
    med_long = float(np.median(nl))
    ranked = evq[evq["rk_T1"].notna()]
    per_day = ranked.groupby("t").size()
    med_cand = float(np.median(per_day.reindex(sel_prim["t"]).to_numpy()))

    ok_gate, checks = data_gate(panel, dict(pub_cov=pub_cov, n_t1=n_t1, med_long=med_long,
                                            med_cand=med_cand, W0=W0))
    out("=" * 100)
    out("SECTION 0 — DATA GATE (PREREG §3d)")
    out("=" * 100)
    for name, val, want, okk in checks:
        out(f"  [{'OK ' if okk else 'FAIL'}] {name:32s} {str(val):>16s}   want {want}")
    if not ok_gate:
        out("\nDATA GATE FAILED — TEST not run.")
        flush()
        return
    assert W0 < SPLIT_CUT < SPLIT_END, "split drift"

    rebal_w = [d for d in vf._rebal_dates(cal, "W") if d >= W0]
    out("\n" + "=" * 100)
    out("SECTION 1 — events, pool, split, exposure (no signal->return number here)")
    out("=" * 100)
    out(f"panel {panel['close'].shape[1]} names x {panel['close'].shape[0]} sessions "
        f"{cal[0].date()}..{cal[-1].date()}")
    out(f"events after the §3b sanity window: {len(ev_all):,} symbol-periods "
        f"({int(ev_all['in_pool'].sum()):,} in the PIT top-100 pool)")
    out(f"PRIMARY WINDOW W0 = {W0.date()} .. {SPLIT_END.date()}   "
        f"TRAIN {W0.date()}..{SPLIT_CUT.date()}  TEST {SPLIT_CUT.date()}..{SPLIT_END.date()}")
    out(f"primary events (pool + publish_date + t >= W0): {len(evq):,}")
    for c, r in (("T1", "rk_T1"), ("T2raw", "rk_T2"), ("T2raw", "rk_T2b"),
                 ("S4_parent", "rk_S4_parent"), ("T1_lag1", "rk_T1_lag1"),
                 ("T1_strict", "rk_T1_strict")):
        rr = evq[r]
        out(f"   {c+' via '+r:24s}: finite {int(np.isfinite(pd.to_numeric(evq[c], errors='coerce')).sum()):5d}"
            f" · ranked {int(rr.notna().sum()):5d} ({rr.notna().mean():.0%})"
            f" · long-leg events {int((rr >= pl.LONG_Q).sum()):4d}"
            f" · max rank {float(rr.max()) if rr.notna().any() else float('nan'):.3f}")
    yy = evq.groupby(evq["t"].dt.year).size()
    out("   events/yr: " + " ".join(f"{y}:{v}" for y, v in yy.items()))
    out("   by fiscal quarter: " + " ".join(
        f"Q{q}:{int(v)}" for q, v in evq.groupby("quarter").size().items()))
    out(f"weekly rebalance dates in the primary window: {len(rebal_w)}")
    for hold in (H_PRIM, H_SEC):
        a_all = pl.active_sets(ranked, hold, n_sess)
        na = np.array([len(s) for s in a_all])[cal >= W0]
        a_lo = pl.active_sets(sel_prim, hold, n_sess)
        nn = np.array([len(s) for s in a_lo])[cal >= W0]
        out(f"  H={hold:2d}: all-announcer active median {np.median(na):5.1f} · LONG-leg median "
            f"{np.median(nn):5.1f} (p10 {np.percentile(nn,10):.0f} p90 {np.percentile(nn,90):.0f})"
            f" · sessions with 0 long names {float((nn==0).mean()):.0%}")
    flush()
    if section == "gate":
        out(f"\nGATE-ONLY DONE in {time.time()-t0:.0f}s")
        flush()
        return

    evq["week"] = evq["t"].dt.to_period("W").astype(str)
    fr = FR[PRIMARY]
    cb, cs = fr.cost_buy, fr.cost_sell
    r_bm1_raw = (r_idx_price + DIV_YIELD / ANN)

    # =====================================================================
    def build(rank_col: str, hold: int = H_PRIM, side: str = "long",
              ev_sub: pd.DataFrame | None = None, rebal: list | None = None,
              frk: str = PRIMARY, gap_index: bool = False, lag: int | None = None,
              extra_mask: np.ndarray | None = None, fr_over: Frictions | None = None) -> dict:
        e = evq if ev_sub is None else ev_sub
        rk = e[rank_col]
        keep = (rk >= pl.LONG_Q) if side == "long" else (rk <= pl.MIRROR_Q)
        keep = keep & rk.notna()
        if extra_mask is not None:
            keep = keep & pd.Series(extra_mask, index=e.index)
        sel = e[keep]
        act = pl.active_sets(sel, hold, n_sess)
        rb = rebal_w if rebal is None else rebal
        tgt = pl.targets_from_active(act, rb, cal)
        if fr_over is not None:
            f = fr_over
        elif lag is None:
            f = FR[frk]
        else:
            f = Frictions(lag=lag, min_hold=2, limits=True, cost_buy=FR[frk].cost_buy,
                          cost_sell=FR[frk].cost_sell)
        res = pl.run_book(st, tgt, f, rb, gap_ret=r_bm1_raw if gap_index else None)
        res["sel"] = sel
        res["targets"] = tgt
        res["n_events"] = len(sel)
        res["n_names"] = ([len(v) for v in tgt.values()] or [0])
        return res

    def basket(hold: int, ev_sub: pd.DataFrame | None = None, rank_col: str = "rk_T1",
               rebal: list | None = None, frk: str = PRIMARY) -> dict:
        e = evq if ev_sub is None else ev_sub
        rb = rebal_w if rebal is None else rebal
        act = pl.active_sets(e[e[rank_col].notna()], hold, n_sess)
        return pl.run_book(st, pl.targets_from_active(act, rb, cal), FR[frk], rb)

    out("\n" + "=" * 100)
    out("SECTION 2 — EVENT-TIME ABNORMAL RETURN PROFILE by TIMELINESS quintile (cadence-free)")
    out("=" * 100)
    ev_car = evq[evq["rk_T1"].notna()].copy()
    M, keepix = pl.car_matrix(ev_car, panel, lo=-5, hi=60)
    kept = ev_car.iloc[keepix]
    out(f"  events with a complete [-5, +60] window: {len(kept)} of {len(ev_car)} "
        f"({len(ev_car)-len(kept)} truncated, rule 7b)")
    out(f"  day-0 session was limit-UP locked for {float(kept['limup0'].mean()):.1%} of events")
    qs = pd.qcut(kept["rk_T1"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5])
    out(f"  {'window':>14s} " + " ".join(f"{('Q'+str(q)):>8s}" for q in [1, 2, 3, 4, 5])
        + "     Q5-Q1   (Q5 = EARLIEST)")
    for lbl, a, b in (("CAR[-5,-1]", -5, -1), ("CAR[0,+1]", 0, 1), ("CAR[+2,+5]", 2, 5),
                      ("CAR[+2,+20]", 2, 20), ("CAR[+2,+60]", 2, 60), ("CAR[+21,+60]", 21, 60)):
        sl = slice(int(a + 5), int(b + 5 + 1))
        vals = [float(M[np.asarray(qs == q), sl].sum(axis=1).mean()) for q in [1, 2, 3, 4, 5]]
        out(f"  {lbl:>14s} " + " ".join(f"{v:+8.2%}" for v in vals) + f"  {vals[4]-vals[0]:+8.2%}")
        ROWS.append(dict(kind="car", window=lbl, q1=vals[0], q2=vals[1], q3=vals[2], q4=vals[3],
                         q5=vals[4], q5_q1=vals[4] - vals[0], n=len(kept)))
    d5 = M[np.asarray(qs == 5), 7:66].sum(axis=1)
    d1 = M[np.asarray(qs == 1), 7:66].sum(axis=1)
    tt = (d5.mean() - d1.mean()) / np.sqrt(d5.var(ddof=1) / len(d5) + d1.var(ddof=1) / len(d1))
    out(f"  reachable CAR[+2,+60] Q5-Q1 = {d5.mean()-d1.mean():+.2%}  t = {tt:+.2f} "
        f"(n {len(d5)}/{len(d1)}, per-event, NOT adjusted for cross-event correlation)")
    ktr = (kept["t"] < SPLIT_CUT).to_numpy()
    for lbl, mask in (("TRAIN", ktr), ("TEST", ~ktr)):
        v5 = M[np.asarray(qs == 5) & mask, 7:66].sum(axis=1)
        v1 = M[np.asarray(qs == 1) & mask, 7:66].sum(axis=1)
        out(f"    {lbl}: CAR[+2,+60] Q5 {v5.mean():+.2%} (n {len(v5)}) Q1 {v1.mean():+.2%} "
            f"(n {len(v1)})  gap {v5.mean()-v1.mean():+.2%}")
        ROWS.append(dict(kind="car_split", window=lbl, q5=float(v5.mean()), q1=float(v1.mean()),
                         q5_q1=float(v5.mean() - v1.mean()), n=len(v5)))
    flush()

    # =====================================================================
    out("\n" + "=" * 100)
    out("SECTION 3 — THE BOOKS, in money on 100 trieu VND (rule 7h)")
    out("=" * 100)
    L1 = build("rk_T1")
    if len(L1["ret"]) < 200:
        out("  PRIMARY BOOK EMPTY — aborting")
        flush()
        return
    W_START = L1["ret"].index[0]
    W = cal[(cal >= W_START) & (cal <= SPLIT_END)]
    base_date = cal[max(int(cal.get_loc(W_START)) - 1, 0)]
    L1c = build("rk_T1", gap_index=True)
    M1 = build("rk_T1", side="mirror")
    Z1 = basket(H_PRIM)

    def entry_cost(r: pd.Series, c: float) -> pd.Series:
        r2 = r.reindex(W).fillna(0.0).copy()
        r2.iloc[0] = r2.iloc[0] - c
        return r2

    r_BM1 = entry_cost(r_bm1_raw, cb)
    e1 = read_series("E1VFVN30", cal)
    r_BM2 = entry_cost(e1.pct_change(), cb) if e1 is not None else None

    RET = {"L1c_early_long_idxpark": L1c["ret"].reindex(W).fillna(0.0),
           "L1_early_long_cash": L1["ret"].reindex(W).fillna(0.0),
           "M1_late_mirror_cash": M1["ret"].reindex(W).fillna(0.0),
           "Z1_announcers_EW": Z1["ret"].reindex(W).fillna(0.0),
           "BM1_index_hold": r_BM1}
    if r_BM2 is not None:
        RET["BM2_E1VFVN30_hold"] = r_BM2
    EQ = {k: to_equity(v, W, base_date) for k, v in RET.items()}

    for lbl, a, b in ((f"TRAIN {W[0].date()}..{SPLIT_CUT.date()}", W[0], SPLIT_CUT),
                      (f"TEST  {SPLIT_CUT.date()}..{SPLIT_END.date()}", SPLIT_CUT, SPLIT_END),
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
    nn = np.array(L1["n_names"])
    out("\nbook mechanics (primary L1 = T1 long, H=60, weekly, base35):")
    out(f"  entries {L1['n_events']} events · rebalances with a target {len(L1['targets'])} of "
        f"{len(rebal_w)} · episodes {L1['n_episodes']} · gap sessions {L1['gap_sessions']}")
    out(f"  names held: median {np.median(nn):.0f} p10 {np.percentile(nn,10):.0f} "
        f"p90 {np.percentile(nn,90):.0f} · rebalances with >= 5 names {float((nn>=5).mean()):.1%}")
    out(f"  turnover {L1['turnover']:.2f}x/yr · blocked buys {L1['blocked_buy']} · blocked sells "
        f"{L1['blocked_sell']} · forced liquidations {L1['forced_liq']}")
    flush()

    # =====================================================================
    out("\n" + "=" * 100)
    out("SECTION 4 — ZERO-LINES: THE SAME-DAY CALENDAR NULL (PREREG §6.5, rules 7g + 7k)")
    out("=" * 100)

    def entry_null(seed: int, sel: pd.DataFrame, group: str, hold: int, frk: str,
                   pool_df: pd.DataFrame | None = None, span: int = 0) -> dict:
        """Turnover-matched null: same number of NEW entries per `group`, drawn at random
        from the candidates of that group. group='t' -> the SAME-DAY calendar null (N1);
        group='week' -> the same-week null (N2). `span` > 0 widens the day draw to +-span
        sessions (N1b)."""
        rng = np.random.default_rng(1000 + seed)
        cand_all = evq if pool_df is None else pool_df
        cand_all = cand_all[cand_all["rk_T1"].notna()]
        picks = []
        if span > 0:
            ipool = cand_all["i_t"].to_numpy()
            idxpool = cand_all.index.to_numpy()
            for i0, n_g in sel.groupby("i_t").size().items():
                m = (ipool >= int(i0) - span) & (ipool <= int(i0) + span)
                c = idxpool[m]
                if len(c):
                    picks.append(rng.choice(c, size=int(min(n_g, len(c))), replace=False))
        else:
            gcand = {k: v.index.to_numpy() for k, v in cand_all.groupby(group)}
            for g, n_g in sel.groupby(group).size().items():
                c = gcand.get(g)
                if c is None or len(c) == 0:
                    continue
                picks.append(rng.choice(c, size=int(min(n_g, len(c))), replace=False))
        if not picks:
            return dict(ret=pd.Series(dtype=float), turnover=0.0)
        s2 = cand_all.loc[np.concatenate(picks)]
        act = pl.active_sets(s2, hold, n_sess)
        return pl.run_book(st, pl.targets_from_active(act, rebal_w, cal), FR[frk], rebal_w)

    sel_L1 = L1["sel"]

    def halves(r):
        r = r.reindex(W).fillna(0.0)
        tr = r[r.index <= SPLIT_CUT]
        te = r[r.index > SPLIT_CUT]
        return ann_mean(tr), ann_mean(te), crash_strip(te)

    def null_stats(lst):
        a = np.array([halves(x["ret"]) for x in lst], dtype=float)
        return dict(train=(float(np.nanmean(a[:, 0])), float(np.nanstd(a[:, 0], ddof=1))),
                    test=(float(np.nanmean(a[:, 1])), float(np.nanstd(a[:, 1], ddof=1))),
                    test_strip=(float(np.nanmean(a[:, 2])), float(np.nanstd(a[:, 2], ddof=1))),
                    turnover=float(np.mean([x["turnover"] for x in lst])))

    NULLS = {}
    for tag, kw in (("N1_sameday", dict(group="t", span=0)),
                    ("N1b_pm2sess", dict(group="t", span=2)),
                    ("N2_sameweek", dict(group="week", span=0))):
        lst = [entry_null(s, sel_L1, hold=H_PRIM, frk=PRIMARY, **kw) for s in range(N_NULL_SEEDS)]
        NULLS[tag] = null_stats(lst)
        NULLS[tag]["rets"] = [x["ret"] for x in lst]
    N1x = null_stats([entry_null(s, sel_L1, hold=H_PRIM, frk="x2_70", group="t", span=0)
                      for s in range(N_NULL_SEEDS)])

    # N3 — the explicit CALENDAR BOOK: everything that announced on the book's entry days
    entry_days = set(sel_L1["t"].unique())
    ev_cal = evq[evq["t"].isin(entry_days) & evq["rk_T1"].notna()]
    act3 = pl.active_sets(ev_cal, H_PRIM, n_sess)
    N3 = pl.run_book(st, pl.targets_from_active(act3, rebal_w, cal), fr, rebal_w)
    N3c = pl.run_book(st, pl.targets_from_active(act3, rebal_w, cal), fr, rebal_w,
                      gap_ret=r_bm1_raw)
    out(f"  N3 calendar book: {len(ev_cal)} events on the {len(entry_days)} signal sessions the "
        f"signal book entered (book took {len(sel_L1)} of them)")

    out(f"\n  {'series':34s} {'turnover/yr':>12s} {'TRAIN %/yr':>11s} {'TEST %/yr':>11s}")
    out(f"  {'BOOK  T1 long H60':34s} {L1['turnover']:11.2f}x "
        f"{halves(L1['ret'])[0]:+11.2%} {halves(L1['ret'])[1]:+11.2%}")
    for tag in ("N1_sameday", "N1b_pm2sess", "N2_sameweek"):
        d = NULLS[tag]
        out(f"  {'NULL  ' + tag:34s} {d['turnover']:11.2f}x {d['train'][0]:+11.2%} "
            f"{d['test'][0]:+11.2%}   (sd {d['train'][1]:.2%} / {d['test'][1]:.2%})")
    out(f"  {'N3    calendar book (all names)':34s} {N3['turnover']:11.2f}x "
        f"{halves(N3['ret'])[0]:+11.2%} {halves(N3['ret'])[1]:+11.2%}")
    out(f"  {'Z1    announcer EW basket':34s} {Z1['turnover']:11.2f}x "
        f"{halves(Z1['ret'])[0]:+11.2%} {halves(Z1['ret'])[1]:+11.2%}")
    out("  (rule 7k: the null must match the BOOK's turnover; it is drawn at the book's own")
    out("   entry sessions and held for the identical horizon — only the NAME is random)")
    cand_sizes = per_day.reindex(sel_L1["t"]).to_numpy()
    out(f"  same-day candidate sets on the book's {len(sel_L1)} entries: median "
        f"{np.median(cand_sizes):.0f} · >=2 {float((cand_sizes>=2).mean()):.0%} · "
        f">=3 {float((cand_sizes>=3).mean()):.0%} · >=5 {float((cand_sizes>=5).mean()):.0%}")
    SCORING_NULL = "N1_sameday" if med_cand >= 2 else "N1b_pm2sess"
    out(f"  -> scoring null (PREREG §6.5): {SCORING_NULL}")
    flush()

    # =====================================================================
    out("\n" + "=" * 100)
    out("SECTION 5 — SENSITIVITY GRID (PREREG §10; run in full, reported in full, NEVER selected from)")
    out("=" * 100)
    NT = NULLS[SCORING_NULL]

    def score(tag: str, r: pd.Series, trial: bool = False, note: str = "") -> dict:
        rr = r.reindex(W).fillna(0.0)
        CELLRET[tag] = rr
        eq = to_equity(rr, W, base_date)
        mtr, mte = _met(eq, W[0], SPLIT_CUT), _met(eq, SPLIT_CUT, SPLIT_END)
        ex_tr = ann_mean(rr[(rr.index >= W[0]) & (rr.index <= SPLIT_CUT)]) - NT["train"][0]
        ex_te = ann_mean(rr[rr.index > SPLIT_CUT]) - NT["test"][0]
        mb_tr = _met(EQ["BM1_index_hold"], W[0], SPLIT_CUT)
        mb_te = _met(EQ["BM1_index_hold"], SPLIT_CUT, SPLIT_END)
        row = dict(cell=tag, trial=trial, note=note, train_cagr=mtr["cagr"], test_cagr=mte["cagr"],
                   train_dd=mtr["maxdd"], test_dd=mte["maxdd"], test_sharpe=mte["sharpe"],
                   train_vs_null=ex_tr, test_vs_null=ex_te,
                   train_vs_bm1=mtr["cagr"] - mb_tr["cagr"],
                   test_vs_bm1=mte["cagr"] - mb_te["cagr"],
                   own_start=str(r.index[0].date()) if len(r) else "")
        SENS[tag] = row
        out(f"  {tag:44s} TRAIN {mtr['cagr']:+7.2%} (vs N {ex_tr:+6.2%}) | TEST {mte['cagr']:+7.2%} "
            f"(vs N {ex_te:+6.2%}, vs BM1 {row['test_vs_bm1']:+6.2%}, DD {mte['maxdd']:6.1%})"
            + (f"  [{note}]" if note else ""))
        return row

    SIG = {"T1": "rk_T1", "T2": "rk_T2", "T2b": "rk_T2b", "T3": "rk_T3",
           "S4_parent": "rk_S4_parent", "T1_lag1": "rk_T1_lag1"}
    out("\n-- the 20 declared trials (5 variants x 2 holds x 2 legs) + the 4 T2b cells (D1) --")
    out("   NOTE T2 as frozen is DEGENERATE: rank_in_quarter_cohort of a variable that is")
    out("   monotone in arrival order has a hard ceiling of ~0.5, so its long leg is EMPTY by")
    out("   construction. It is run anyway (the empty/huge books are the evidence) and T2b —")
    out("   the same -lag_days ranked in the trailing 365-day cohort — is the scored variant.")
    BASK = {h: basket(h) for h in (H_PRIM, H_SEC)}
    for tag, rc in SIG.items():
        for hold, hl in ((H_PRIM, "H60"), (H_SEC, "H20")):
            zt, ze, _ = halves(BASK[hold]["ret"])
            for side in ("long", "mirror"):
                m3 = MASK3 if tag == "T3" else None
                b = build(rc, hold, side, extra_mask=m3)
                nname = float(np.median(b["n_names"])) if b["n_names"] else 0.0
                row = score(f"T {tag} {hl} {side}", b["ret"], trial=True,
                            note=f"median {nname:.0f} names, {b['n_events']} entries")
                btr, bte, _ = halves(b["ret"])
                ROWS.append(dict(kind="trial", trial=f"{tag} {hl} {side}", train=btr, test=bte,
                                 train_vs_z=btr - zt, test_vs_z=bte - ze,
                                 both_positive=bool((btr - zt > 0) and (bte - ze > 0)),
                                 median_names=nname, n_entries=b["n_events"]))
    flush()

    out("\n-- S1 cadence: daily target sets (execution axis, not a trial) --")
    rebal_d = [d for d in cal if d >= W0]
    score("S1 daily cadence", build("rk_T1", rebal=rebal_d)["ret"])

    out("\n-- S2 pool: top-200 and ADV >= 5 ty VND (trials) --")
    for lbl, uni_alt in (("top200", st.universe("M", vf.HIST_MOM, top_n=200)),
                         ("ADV>=5ty", vf.universe_at(st.elig(vf.HIST_MOM, min_turn=5e9),
                                                     st.medturn, vf._rebal_dates(cal, "M")))):
        e2 = ev_all.copy()
        e2["in_pool2"] = pl.pool_membership(e2, cal, uni_alt)
        e2 = e2[e2["in_pool2"] & e2["has_publish"] & (e2["t"] >= W0)].sort_values(
            ["t", "symbol"]).reset_index(drop=True)
        e2["rk_T1"] = pl.rank_in_cohort(e2, "T1")
        score(f"S2 pool {lbl}", build("rk_T1", ev_sub=e2)["ret"], trial=True,
              note=f"{len(e2)} events, {int(e2['rk_T1'].notna().sum())} ranked")

    out("\n-- S3 ranking cohort: current fiscal period so far, for T1 (trial) --")
    evq["rk_T1_qcoh"] = pl.rank_in_quarter_cohort(evq, "T1", min_ref=20)
    score("S3 T1 in fiscal-period cohort", build("rk_T1_qcoh")["ret"], trial=True)

    out("\n-- S5 quarter: exclude Q2, exclude Q4 (trials) --")
    for q in (2, 4):
        score(f"S5 exclude Q{q}", build("rk_T1", ev_sub=evq[evq["quarter"] != q])["ret"],
              trial=True)

    out("\n-- S6 own-history requirement >= 2 priors (trial) --")
    score("S6 T1 with >=2 priors", build("rk_T1_strict")["ret"], trial=True,
          note="own window starts 2020-04")

    out("\n-- S7 exchange: HSX only (trial) --")
    score("S7 HSX only", build("rk_T1", ev_sub=evq[evq["exch"] == "HSX"])["ret"], trial=True)

    out("\n-- S8 universe: non-financial only (model_type 1/2/3) (trial) --")
    ev_nf = evq[evq["model_type"].isin([1, 2, 3])]
    score("S8 non-financial only", build("rk_T1", ev_sub=ev_nf)["ret"], trial=True,
          note=f"{len(ev_nf)} of {len(evq)} events")

    out("\n-- S9 cost bracket (same signal/universe: NOT counted as DSR trials) --")
    for fk in ("cheap25", "base35", "exp50", "x2_70"):
        score(f"S9 {fk}", build("rk_T1", frk=fk)["ret"])

    out("\n-- S10 execution: delay, limits off, entry-price bracket (rule 7i) --")
    score("S10 delay +1 session", build("rk_T1", lag=2)["ret"])
    score("S10 CHEAT fill at close of t (lag=0)", build("rk_T1", lag=0)["ret"])
    tgtL = L1["targets"]
    prev: set = set()
    fills = []
    posmap = {d: i for i, d in enumerate(cal)}
    for d in sorted(tgtL):
        cur = set(tgtL[d])
        i_f = posmap[d] + 1
        if i_f < n_sess:
            fills.extend([(i_f, s) for s in (cur - prev)])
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
    for nm, sh in (("LOW(best)", bps["low"]), ("OPEN", bps["open"]), ("HIGH(worst)", bps["high"])):
        f2 = Frictions(lag=1, min_hold=2, limits=True,
                       cost_buy=max(fr.cost_buy + sh, 0.0), cost_sell=fr.cost_sell)
        score(f"S10 entry-price bracket {nm}", build("rk_T1", fr_over=f2)["ret"])
    f_nl = Frictions(lag=1, min_hold=2, limits=False, cost_buy=cb, cost_sell=cs)
    score("S10 limits OFF (buy the limit-up name)", build("rk_T1", fr_over=f_nl)["ret"])

    out("\n-- S11 cash policy --")
    score("S11 L1 true cash", RET["L1_early_long_cash"])
    score("S11 L1c index-parked (PRIMARY money book)", RET["L1c_early_long_idxpark"])

    out("\n-- S12 concentration: drop the 5 most-held names --")
    cnt: dict = {}
    for d, v in tgtL.items():
        if d >= SPLIT_CUT:
            for s in v:
                cnt[s] = cnt.get(s, 0) + 1
    top_held = sorted(cnt.items(), key=lambda x: -x[1])[:8]
    out("     most-held in TEST: " + " ".join(f"{s}({n})" for s, n in top_held))
    drop5 = {s for s, _ in top_held[:5]}
    score("S12 drop-5-most-held", build("rk_T1", ev_sub=evq[~evq["symbol"].isin(drop5)])["ret"])

    out("\n-- the ZERO-LINES as scored cells --")
    score("Z1 announcer EW basket", Z1["ret"])
    score("N3 CALENDAR BOOK (cash)", N3["ret"])
    score("N3c CALENDAR BOOK (index-parked)", N3c["ret"])

    out("\n-- G2(g) PRICE-BASELINE CONTROL (standing lab rule) --")
    pcl = build("rk_PRICE_mom20")
    pcm = build("rk_PRICE_mom20", side="mirror")
    score("G2g price control mom20 long", pcl["ret"])
    score("G2g price control mom20 mirror", pcm["ret"])
    flush()

    # =====================================================================
    out("\n" + "=" * 100)
    out("SECTION 6 — BATTERY / DIAGNOSTICS (downgrade-only)")
    out("=" * 100)

    out("\nP — PERSISTENCE / MECHANISM (PREREG §11-P, Q3)")
    aut = []
    for sym, g in evq.groupby("symbol"):
        g = g.dropna(subset=["rk_T1"])
        for q in (1, 2, 3, 4):
            gg = g[g["quarter"] == q].sort_values("fyear")
            if len(gg) >= 2:
                a = gg["rk_T1"].to_numpy()
                aut.extend(list(zip(a[:-1], a[1:])))
    if len(aut) > 50:
        aa = np.array(aut)
        # Pearson on ranks == Spearman; done this way because scipy is not installed
        rho = float(pd.Series(aa[:, 0]).rank().corr(pd.Series(aa[:, 1]).rank()))
        out(f"  year-over-year rank autocorrelation of T1 within a firm+quarter: "
            f"rho = {rho:+.3f}  (n {len(aa)} pairs)")
    else:
        rho = float("nan")
    p_t1 = SENS["T T1 H60 long"]
    p_lag = SENS["T T1_lag1 H60 long"]
    out(f"  T1      (current earliness) : TRAIN vs null {p_t1['train_vs_null']:+6.2%} · "
        f"TEST vs null {p_t1['test_vs_null']:+6.2%} · TEST CAGR {p_t1['test_cagr']:+.2%}")
    out(f"  T1_lag1 (LAST YEAR only)    : TRAIN vs null {p_lag['train_vs_null']:+6.2%} · "
        f"TEST vs null {p_lag['test_vs_null']:+6.2%} · TEST CAGR {p_lag['test_cagr']:+.2%}")
    out("  reading: a > b ~ c = the ACT of announcing early is news · a ~ b > c = 'timely firm'")
    out("           is a firm characteristic, not news · a ~ b ~ c = the calendar")

    out("\nC — CONTROLS: rank-OLS residual of T1 within the trailing cohort")
    CTL = {"logmcap": ["logmcap"], "roa": ["roa"], "gpoa": ["gpoa"], "mom20": ["mom20"],
           "mom126": ["mom126"], "vol126": ["vol126"], "flow20": ["flow20"],
           "JOINT": ["logmcap", "roa", "mom20", "mom126", "vol126", "flow20"]}
    ex_raw_te = p_t1["test_vs_null"]
    retention = {}
    for name, ctls in CTL.items():
        cc = [c for c in ctls if c in evq.columns]
        evq[f"rk_res_{name}"] = pl.rank_in_cohort(
            evq.assign(_r=pl.resid_in_cohort(evq, "T1", cc)), "_r")
        row = score(f"C4 T1 residualised on {name}", build(f"rk_res_{name}")["ret"])
        keep = row["test_vs_null"] / ex_raw_te if abs(ex_raw_te) > 1e-9 else float("nan")
        retention[name] = float(keep)
        out(f"      retention of the raw TEST excess-vs-null: {keep:.0%}"
            + ("   [UNSCOREABLE: raw excess <= 0]" if ex_raw_te <= 0 else ""))
    out("  rank-correlations of T1 with the controls and with the other variants:")
    for c in ("mom20", "mom126", "vol126", "logmcap", "roa", "gpoa", "flow20", "sue",
              "T2raw", "S4_parent", "T1_lag1", "lag_days", "own_med_lag"):
        j = evq[["T1", c]].apply(pd.to_numeric, errors="coerce").dropna()
        rc = j["T1"].rank().corr(j[c].rank()) if len(j) > 50 else np.nan
        out(f"      rank-corr(T1, {c:10s}) = {rc:+.3f}   (n {len(j)})")

    out("\nB2 — per calendar-year return, primary cells vs BM1")
    ys = {k: yearly_full(v) for k, v in EQ.items()}
    yrs_idx = sorted(set().union(*[set(v.index) for v in ys.values()]))
    out(f"  {'year':6s} " + " ".join(f"{k.split('_')[0]:>9s}" for k in EQ))
    for y in yrs_idx:
        out(f"  {y:<6d} " + " ".join(f"{ys[k].get(y, np.nan):+9.1%}" if y in ys[k].index
                                     else "      n/a" for k in EQ))
    out("\nB2b — per fiscal quarter (events of one fiscal quarter only)")
    for q in (1, 2, 3, 4):
        b = build("rk_T1", ev_sub=evq[evq["quarter"] == q])
        if len(b["ret"]) > 200:
            score(f"B2b quarter Q{q} only", b["ret"])

    out("\nB3 — year-strip: FULL excess of L1c over BM1")
    exf = ex_series(RET["L1c_early_long_idxpark"], r_BM1, W[0], SPLIT_END)
    strip_rows = dict(full=ann_mean(exf), ex21=ann_mean(exf[exf.index.year != 2021]),
                      ex2021=ann_mean(exf[~exf.index.year.isin([2020, 2021])]))
    out(f"  full {strip_rows['full']:+7.2%}   ex-2021 {strip_rows['ex21']:+7.2%}   "
        f"ex-2020&21 {strip_rows['ex2021']:+7.2%}")

    out("\nB4 — exposure profile (turnover of the book beside every null, rule 7k)")
    yrs = len(W) / ANN
    inmkt = float((RET["L1_early_long_cash"] != 0).mean())
    out(f"  time in market (non-zero return sessions) {inmkt:.0%} · episodes {L1['n_episodes']} · "
        f"gap sessions {L1['gap_sessions']} · cost paid ~{L1['turnover']*(cb+cs)/2*2:.2%}/yr")
    out(f"  turnover  book {L1['turnover']:.2f} · N1 {NULLS['N1_sameday']['turnover']:.2f} · "
        f"N1b {NULLS['N1b_pm2sess']['turnover']:.2f} · N2 {NULLS['N2_sameweek']['turnover']:.2f} · "
        f"N3 {N3['turnover']:.2f} · Z1 {Z1['turnover']:.2f}  (x/yr)")

    out("\nB5 — THE CALENDAR PICTURE: when does the book buy?")
    mm = sel_L1["t"].dt.month.value_counts().sort_index()
    am = ranked["t"].dt.month.value_counts().sort_index()
    out("    month " + " ".join(f"{m:>6d}" for m in range(1, 13)))
    out("    book  " + " ".join(f"{int(mm.get(m,0)):6d}" for m in range(1, 13)))
    out("    pool  " + " ".join(f"{int(am.get(m,0)):6d}" for m in range(1, 13)))
    out("    share " + " ".join(f"{(mm.get(m,0)/am.get(m,1)):6.0%}" if am.get(m, 0) else "   n/a"
                                for m in range(1, 13)))
    first_of_period = evq.groupby("period")["i_t"].transform("min")
    dos = (evq["i_t"] - first_of_period)
    out(f"    'day of season' (sessions after the FIRST announcement of that fiscal period):")
    out(f"      book long leg: median {float(dos[sel_L1.index].median()):.0f} · "
        f"pool: median {float(dos[ranked.index].median()):.0f}")

    out("\nB6 — concentration (most-held in TEST): "
        + " ".join(f"{s}({n})" for s, n in top_held[:5]))
    out("\nB8 — simulator QA")
    orc = gy.oracle_signal(panel, 21)
    ORC = orc.to_numpy(dtype=float)
    evq["oracle"] = np.array([ORC[int(i), cidx[s]] if s in cidx else np.nan
                              for i, s in zip(evq["i_t"], evq["symbol"])], dtype=float)
    evq["rk_oracle"] = pl.rank_in_cohort(evq, "oracle")
    for lag in (1, 2, 5):
        b = build("rk_oracle", lag=lag)
        m = _met(to_equity(b["ret"], W, base_date), SPLIT_CUT, SPLIT_END)
        out(f"  oracle(+21d) lag={lag}: TEST CAGR {m['cagr']:+8.1%} (must be large, decay with lag)")
    out(f"  cheat fill (lag=0) TEST {SENS['S10 CHEAT fill at close of t (lag=0)']['test_cagr']:+.2%}"
        f" vs honest {SENS['T T1 H60 long']['test_cagr']:+.2%} (cheat must be better)")
    out("  cost monotonicity: " + " ".join(f"{k}:{SENS[f'S9 {k}']['test_cagr']:+.2%}"
                                           for k in ("cheap25", "base35", "exp50", "x2_70")))

    out("\nB9 — mirror symmetry (the owner cannot short; this is a mechanism check)")
    for tag in SIG:
        for hl in ("H60", "H20"):
            if f"T {tag} {hl} long" not in SENS or f"T {tag} {hl} mirror" not in SENS:
                continue
            lo_, mi_ = SENS[f"T {tag} {hl} long"], SENS[f"T {tag} {hl} mirror"]
            out(f"  {tag:10s} {hl}: long vs null {lo_['test_vs_null']:+6.2%} · mirror "
                f"{mi_['test_vs_null']:+6.2%} · long-minus-mirror "
                f"{lo_['test_cagr']-mi_['test_cagr']:+6.2%}/yr")

    out("\nB10 — model-type composition of the long leg vs the pool")
    FINM = [89, 90, 91, 101, 102, 103, 411, 412, 413]
    out(f"  financial (bank/broker/insurer) share: long leg "
        f"{float(sel_L1['model_type'].isin(FINM).mean()):.1%} vs pool "
        f"{float(evq['model_type'].isin(FINM).mean()):.1%}")
    out("\nB11 — survivorship probe: price series ends within 250 sessions of the event")
    out(f"  long leg {float(sel_L1['dies_250'].mean()):.2%} vs pool "
        f"{float(evq['dies_250'].mean()):.2%}")

    out("\nS13 — balanced split (reported, never the verdict)")
    mid = W[len(W) // 2]
    mA, mB = _met(EQ["L1c_early_long_idxpark"], W[0], mid), _met(EQ["L1c_early_long_idxpark"], mid, SPLIT_END)
    bA, bB = _met(EQ["BM1_index_hold"], W[0], mid), _met(EQ["BM1_index_hold"], mid, SPLIT_END)
    out(f"  midpoint {mid.date()}: L1c {mA['cagr']:+.2%} / {mB['cagr']:+.2%} vs BM1 "
        f"{bA['cagr']:+.2%} / {bB['cagr']:+.2%}")
    flush()

    # =====================================================================
    out("\n" + "=" * 100)
    out("SECTION 7 — DSR (PREREG §9-B4, §12; rule 7j)")
    out("=" * 100)
    from hlbot.backtest.deflated_sharpe import deflated_sharpe_ratio
    trial_keys = [k for k, v in SENS.items() if v.get("trial")]
    trial_sh = []
    for k in trial_keys:
        exx = ex_series(CELLRET[k], r_BM1, SPLIT_CUT, SPLIT_END)
        trial_sh.append(float(exx.mean() / exx.std()) if len(exx) > 20 and exx.std() > 0 else 0.0)
    out(f"  declared trial pool = {len(trial_sh)} looks; daily excess-vs-BM1 Sharpes "
        f"min {min(trial_sh):+.4f} max {max(trial_sh):+.4f}")
    ex_prim = list(ex_series(RET["L1c_early_long_idxpark"], r_BM1, SPLIT_CUT, SPLIT_END).dropna())
    dsr_rows = {}
    for n in DSR_N:
        d = deflated_sharpe_ratio(ex_prim, trial_sh, n_trials=n)
        dsr_rows[n] = float(d.dsr)
        out(f"  L1c vs BM1  n_trials={n:3d}: SR_hat {d.sr_hat:+.4f} sr0 {d.sr0:+.4f} "
            f"PSR {d.psr_vs_zero:.3f} DSR {d.dsr:.3f} -> {'PASS' if d.dsr > 0.95 else 'FAIL'}")
    nullmean = pd.concat(NT["rets"], axis=1).mean(axis=1).reindex(W).fillna(0.0)
    ex_null = list((CELLRET["T T1 H60 long"] - nullmean)[lambda s: s.index > SPLIT_CUT])
    d_ctx = deflated_sharpe_ratio(ex_null, trial_sh, n_trials=44)
    out(f"  [context, not the bar] book vs the MEAN same-day null, n=44: DSR {d_ctx.dsr:.3f}")

    # =====================================================================
    out("\n" + "=" * 100)
    out("SECTION 8 — BAR-A / BAR-B, scored mechanically (PREREG §8, §9)")
    out("=" * 100)
    prim = SENS["T T1 H60 long"]
    a_tr, a_te = prim["train_vs_null"], prim["test_vs_null"]
    dead = 0.5 * NT["train"][1]
    train_inconclusive = bool(abs(a_tr) < dead)
    A1 = bool(a_tr > 0 and a_te > 0 and not train_inconclusive)
    a2 = SENS["S9 x2_70"]["test_vs_null"] + NT["test"][0] - N1x["test"][0]
    A2 = bool(a2 > 0)
    strip_real = crash_strip(CELLRET["T T1 H60 long"][lambda s: s.index > SPLIT_CUT])
    mu_s, sd_s = NT["test_strip"]
    z_strip = (strip_real - mu_s) / sd_s if sd_s else np.nan
    A3 = bool(np.isfinite(z_strip) and z_strip >= 0)
    if ex_raw_te <= 0:
        A4, a4_note = False, "UNSCOREABLE (raw TEST excess over the null <= 0)"
    else:
        A4 = bool(retention.get("JOINT", float("nan")) >= 0.50)
        a4_note = f"joint-residual retention {retention.get('JOINT', float('nan')):.0%}"
    ex_book_bm1 = SENS["S11 L1c index-parked (PRIMARY money book)"]["test_vs_bm1"]
    ex_n3_bm1 = SENS["N3c CALENDAR BOOK (index-parked)"]["test_vs_bm1"]
    ex_book_cash = prim["test_vs_bm1"]
    ex_n3_cash = SENS["N3 CALENDAR BOOK (cash)"]["test_vs_bm1"]
    if ex_book_bm1 <= 0:
        A5, repro_cal, a5_note = False, float("nan"), \
            "UNSCOREABLE (the signal book's TEST excess over BM1 is <= 0 — rule 7k)"
    else:
        repro_cal = ex_n3_bm1 / ex_book_bm1
        A5 = bool(repro_cal < 0.70)
        a5_note = f"calendar book reproduces {repro_cal:.0%}"
    out(f"  A1 excess vs {SCORING_NULL}  TRAIN {a_tr:+.2%} (dead zone +-{dead:.2%}, "
        f"inconclusive={train_inconclusive}) · TEST {a_te:+.2%}  -> {A1}")
    out(f"     [other zero-lines] N2 same-week TEST {prim['test_cagr']:.2%} vs "
        f"{NULLS['N2_sameweek']['test'][0]:+.2%} · Z1 {SENS['Z1 announcer EW basket']['test_cagr']:+.2%}")
    out(f"  A2 at x2_70 vs the x2_70 null {a2:+.2%}  -> {A2}")
    out(f"  A3 crash-strip {strip_real:+.2%} vs stripped null {mu_s:+.2%} (sd {sd_s:.2%}) "
        f"z {z_strip:+.2f}  -> {A3}")
    out(f"  A4 controls: {a4_note}  -> {A4}")
    out(f"  A5 CALENDAR BOOK (index-parked pair): book vs BM1 {ex_book_bm1:+.2%} · "
        f"N3c vs BM1 {ex_n3_bm1:+.2%} · {a5_note}  -> {A5}")
    out(f"     [cash pair, reported] book {ex_book_cash:+.2%} · N3 {ex_n3_cash:+.2%} · "
        + (f"reproduces {ex_n3_cash/ex_book_cash:.0%}" if ex_book_cash > 0
           else "not scoreable (negative denominator)"))
    BARA = dict(A1=A1, A2=A2, A3=A3, A4=A4, A5=A5)

    # G2(g) price control — a frozen downgrade trigger (PREREG §11-G)
    gap_sig_te = SENS["T T1 H60 long"]["test_cagr"] - SENS["T T1 H60 mirror"]["test_cagr"]
    gap_px_te = (SENS["G2g price control mom20 long"]["test_cagr"]
                 - SENS["G2g price control mom20 mirror"]["test_cagr"])
    gap_sig_tr = SENS["T T1 H60 long"]["train_cagr"] - SENS["T T1 H60 mirror"]["train_cagr"]
    gap_px_tr = (SENS["G2g price control mom20 long"]["train_cagr"]
                 - SENS["G2g price control mom20 mirror"]["train_cagr"])
    g2g = {}
    for lbl, gs, gp in (("TEST", gap_sig_te, gap_px_te), ("TRAIN", gap_sig_tr, gap_px_tr)):
        if gs > 0:
            g2g[lbl] = gp / gs
            out(f"  G2(g) {lbl}: signal long-minus-mirror {gs:+.2%} · pure-price mom20 {gp:+.2%} "
                f"· reproduces {gp/gs:.0%}  -> {'KILL-TYPE 4 FIRES' if gp/gs >= 0.70 else 'ok'}")
        else:
            g2g[lbl] = float("nan")
            out(f"  G2(g) {lbl}: signal gap {gs:+.2%} <= 0 -> not scoreable (rule 7k)")
    g2g_fires = any(np.isfinite(v) and v >= 0.70 for v in g2g.values())

    mL_tr = _met(EQ["L1c_early_long_idxpark"], W[0], SPLIT_CUT)
    mL_te = _met(EQ["L1c_early_long_idxpark"], SPLIT_CUT, SPLIT_END)
    mB_tr = _met(EQ["BM1_index_hold"], W[0], SPLIT_CUT)
    mB_te = _met(EQ["BM1_index_hold"], SPLIT_CUT, SPLIT_END)
    B1 = bool(mL_tr["cagr"] > mB_tr["cagr"] and mL_te["cagr"] > mB_te["cagr"])
    B2 = bool(mL_tr["maxdd"] >= mB_tr["maxdd"] and mL_te["maxdd"] >= mB_te["maxdd"])
    B3 = bool(strip_rows["ex2021"] > 0)
    B4 = bool(dsr_rows[44] > 0.95)   # frozen bar; n=48 reported beside it
    out(f"  B1 money  TRAIN {mL_tr['cagr']:+.2%} vs {mB_tr['cagr']:+.2%} · TEST "
        f"{mL_te['cagr']:+.2%} vs {mB_te['cagr']:+.2%}  -> {B1}")
    out(f"  B2 maxDD  TRAIN {mL_tr['maxdd']:.1%} vs {mB_tr['maxdd']:.1%} · TEST "
        f"{mL_te['maxdd']:.1%} vs {mB_te['maxdd']:.1%}  -> {B2}")
    out(f"  B3 ex-2020&21 excess {strip_rows['ex2021']:+.2%}  -> {B3}")
    out(f"  B4 DSR n=44 (frozen bar) {dsr_rows[44]:.3f} · n=48 (with the D1 repair) "
        f"{dsr_rows[48]:.3f}  -> {B4}")
    BARB = dict(B1=B1, B2=B2, B3=B3, B4=B4)

    nA, nB = sum(BARA.values()), sum(BARB.values())
    if nA == 5:
        verdict, kill_type = "TRANSFERS-AS-SIGNAL", None
    elif nA == 4 and not (BARA["A2"] and BARA["A3"]):
        verdict, kill_type = "PARKED", None
    else:
        verdict = "KILL"
        if (not A5) or g2g_fires:
            kill_type = 4
        elif not A3:
            kill_type = 3
        elif not A2:
            kill_type = 2
        else:
            kill_type = 1
    nn_all = np.array([len(tgtL.get(d, [])) for d in rebal_w], dtype=float)
    med_names = float(np.median(nn_all))
    power_fail = bool(med_names < 5 or float((nn_all < 5).mean()) > 0.25)
    if power_fail:
        verdict = "INCONCLUSIVE-POWER"
    out(f"\n  BAR-A {nA}/5  {BARA}")
    out(f"  BAR-B {nB}/4  {BARB}")
    out(f"  power check (PRIMARY H=60, all {len(rebal_w)} rebalances incl. empty ones): "
        f"median names {med_names:.0f}, share < 5 names {float((nn_all<5).mean()):.0%} "
        f"-> {'FAIL' if power_fail else 'ok'}")
    out(f"\n  MECHANICAL VERDICT: {verdict}" + (f"  kill-type {kill_type}" if kill_type else ""))
    out("  (PREREG §0d-2: the restatement-date problem caps this campaign at")
    out("   TRANSFERS-AS-SIGNAL; PROMISING is not available whatever the bars say.)")

    # =====================================================================
    out("\n" + "=" * 100)
    out("SECTION 9 — CURRENT STATE at the last bar")
    out("=" * 100)
    i_last = n_sess - 1
    cur = evq[(evq["i_t"] > i_last - H_PRIM) & (evq["i_t"] <= i_last)
              & (evq["rk_T1"] >= pl.LONG_Q)].sort_values("rk_T1", ascending=False)
    out(f"  last session {cal[-1].date()}; early-announcer names whose {H_PRIM}-session window "
        f"is still open: {len(cur)}")
    if len(cur):
        out("    " + " ".join(cur["symbol"].tolist()[:40]))
        if nA == 5:
            cur[["symbol", "period", "publish_date", "t", "lag_days", "own_med_lag", "T1",
                 "rk_T1", "quarter"]].to_csv(os.path.join(HERE, "current_state.csv"), index=False)
            out("    -> current_state.csv written (BAR-A passed)")
        else:
            out("    -> NOT written: BAR-A did not pass, so this list is a diagnostic artifact")

    with open(os.path.join(HERE, "verdict.json"), "w") as fh:
        json.dump(dict(
            verdict=verdict, kill_type=kill_type, bar_a=BARA, bar_b=BARB, n_bar_a=nA, n_bar_b=nB,
            scoring_null=SCORING_NULL, power_fail=power_fail, median_names=med_names,
            primary=dict(train_vs_null=a_tr, test_vs_null=a_te, train_cagr=prim["train_cagr"],
                         test_cagr=prim["test_cagr"], test_dd=prim["test_dd"],
                         turnover=L1["turnover"], n_entries=int(L1["n_events"])),
            nulls={k: dict(train=v["train"], test=v["test"], test_strip=v["test_strip"],
                           turnover=v["turnover"]) for k, v in NULLS.items()},
            null_x2_70=dict(test=N1x["test"]),
            calendar_book=dict(test_vs_bm1=ex_n3_bm1, book_test_vs_bm1=ex_book_bm1,
                               reproduces=repro_cal, cash_book=ex_book_cash, cash_n3=ex_n3_cash),
            g2g=g2g, retention=retention, persistence_rho=rho,
            money=dict(L1c_train=mL_tr["cagr"], L1c_test=mL_te["cagr"],
                       L1c_dd_train=mL_tr["maxdd"], L1c_dd_test=mL_te["maxdd"],
                       bm1_train=mB_tr["cagr"], bm1_test=mB_te["cagr"],
                       bm1_dd_train=mB_tr["maxdd"], bm1_dd_test=mB_te["maxdd"]),
            z_strip=float(z_strip), dsr=dsr_rows, ex_2020_21=strip_rows["ex2021"],
            fill_bracket=bps, n_events=int(len(evq)), n_t1=int(n_t1),
            window=dict(W0=str(W[0].date()), cut=str(SPLIT_CUT.date()),
                        end=str(SPLIT_END.date()))), fh, indent=2, default=float)
    dump_results()
    out(f"\nDONE in {time.time() - t0:.0f}s")
    flush()


if __name__ == "__main__":
    main()
