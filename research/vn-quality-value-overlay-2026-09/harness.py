"""TEST runner for `vn-quality-value-overlay-2026-09`. PREREG.md is frozen; this executes it.

Everything statistical is imported from the campaigns this one must be comparable to:
simulator / frictions / PIT universe / split from `opus5-sweep-2026-08/vn-factors`; the panel
builder + null machinery from `vn-graveyard-transfer-2026-09`; the fundamental signals and
their PIT rules from `vn-flow-fundamental-2026-09`. Only the composite (§5), the overlay (§8)
and the scoring below are new.

    .venv/bin/python research/vn-quality-value-overlay-2026-09/harness.py <scratch> [section]

sections: gate | all   (gate computes NO signal->return number and may be run freely)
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
import qvo_lib as ql                                                 # noqa: E402
import vn_factors as vf                                              # noqa: E402
import vn_store                                                      # noqa: E402
import vnff_data as vd                                               # noqa: E402
import vnff_signals as vs                                            # noqa: E402
from run_factors import Study                                        # noqa: E402
from vn_sim import ANN, Frictions, metrics, yearly_full              # noqa: E402

# --- frozen cost bracket (PREREG §7) ---------------------------------------
FR = {
    "cheap25": Frictions(lag=1, min_hold=2, limits=True, cost_buy=0.0010, cost_sell=0.0015),
    "base35":  Frictions(lag=1, min_hold=2, limits=True, cost_buy=0.00125, cost_sell=0.00225),
    "exp50":   Frictions(lag=1, min_hold=2, limits=True, cost_buy=0.0020, cost_sell=0.0030),
    "x2_70":   Frictions(lag=1, min_hold=2, limits=True, cost_buy=0.0025, cost_sell=0.0045),
}
PRIMARY = "base35"
COST = {k: (v.cost_buy, v.cost_sell) for k, v in FR.items()}
N_NULL_SEEDS = 50
QUINTILE = vf.QUINTILE
MIN_POOL = 40
STRIP_K = 20
DIV_YIELD = 0.015                       # PREREG §6 BM1

SPLIT_START = pd.Timestamp("2009-06-30")
SPLIT_CUT = pd.Timestamp("2019-10-17")
SPLIT_END = pd.Timestamp("2026-08-28")

MIN_SYMBOL_DIRS, MIN_PANEL_SYMBOLS, MIN_SESSIONS, MIN_FIN_DIRS = 1400, 1500, 5500, 1350

OUT: list[str] = []
ROWS: list[dict] = []


def out(msg: str = "") -> None:
    print(msg, flush=True)
    OUT.append(msg)


def flush(scratch: str) -> None:
    with open(os.path.join(HERE, "out_run.txt"), "w") as fh:
        fh.write("\n".join(OUT) + "\n")


# ===========================================================================
# metric helpers — identical semantics to the two incumbent VN campaigns
# ===========================================================================
NAN_METRICS = dict(cagr=np.nan, vol=np.nan, sharpe=np.nan, maxdd=np.nan, n=0)


def _slice(eq: pd.Series, a, b) -> pd.Series:
    s = eq[(eq.index >= a) & (eq.index <= b)]
    return s / s.iloc[0] if len(s) else s


def _met(eq: pd.Series, a, b) -> dict:
    s = _slice(eq, a, b)
    return metrics(s) if len(s) >= 20 else dict(NAN_METRICS)


def money(eq: pd.Series, a, b, base: float = 100.0) -> float:
    """100tr -> X: the ACTUAL realised multiple over the slice the book really covers
    (not CAGR compounded over the nominal window, which would overstate a book whose
    data starts late)."""
    s = _slice(eq, a, b)
    if len(s) < 20:
        return float("nan")
    return base * float(s.iloc[-1] / s.iloc[0])


def ex_series(ra: pd.Series, rb: pd.Series, a, b) -> pd.Series:
    j = pd.concat([ra.rename("p"), rb.rename("b")], axis=1).dropna()
    j = j[(j.index >= a) & (j.index <= b)]
    return j["p"] - j["b"]


def ann_mean(ex: pd.Series) -> float:
    return float(ex.mean() * ANN) if len(ex) > 20 else float("nan")


def crash_strip(ex: pd.Series, k: int = STRIP_K, worst: bool = False) -> float:
    if len(ex) <= k:
        return float("nan")
    drop = ex.nsmallest(k).index if worst else ex.nlargest(k).index
    return float(ex.drop(drop).mean() * ANN)


def prev_session(cal: pd.DatetimeIndex, d) -> pd.Timestamp:
    i = int(cal.get_loc(d))
    return cal[max(i - 1, 0)]


def to_equity(ret: pd.Series, win: pd.DatetimeIndex, base_date) -> pd.Series:
    r = ret.reindex(win).fillna(0.0)
    eq = (1.0 + r).cumprod()
    if base_date in eq.index:                    # never duplicate an index label
        return eq
    return pd.concat([pd.Series([1.0], index=[base_date]), eq])


# ===========================================================================
# 0. DATA GATE
# ===========================================================================
def data_gate(panel: dict) -> tuple[bool, list]:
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
    nfin = len([p for p in glob.glob(os.path.join(vd.FIN_ROOT, "*")) if os.path.isdir(p)])
    checks.append(("financials dirs", nfin, f">= {MIN_FIN_DIRS}", nfin >= MIN_FIN_DIRS))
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
    return all(c[3] for c in checks), checks


# ===========================================================================
# helpers
# ===========================================================================
def rebal_dates(cal: pd.DatetimeIndex, freq: str) -> list[pd.Timestamp]:
    s = pd.Series(cal, index=cal)
    g = (s.groupby([cal.year, cal.month]).last() if freq == "M"
         else s.groupby([cal.year, cal.quarter]).last())
    return [pd.Timestamp(x) for x in g.tolist()]


def read_series(sym: str, cal: pd.DatetimeIndex) -> pd.Series | None:
    df = vn_store.read_symbol(vn_store.STORE, sym)
    if df is None or df.empty:
        return None
    if "volume" in df.columns:
        df = df[df["volume"].fillna(0.0) > 0]
    s = (df["close"].astype(float) * vn_store.SCALE_TO_VND)
    s = s[s > 0]
    return s.reindex(cal).ffill(limit=vn_store.FFILL_LIMIT)


def main() -> None:
    scratch = sys.argv[1]
    section = sys.argv[2] if len(sys.argv) > 2 else "all"
    t0 = time.time()
    out("#" * 100)
    out("# vn-quality-value-overlay-2026-09 — TEST RUN (PREREG frozen 871bb852...; this executes it)")
    out(f"# started {pd.Timestamp.utcnow().isoformat()}  section={section}")
    out("#" * 100)

    st = Study(scratch)
    ok, checks = data_gate(st.p)
    out("=" * 100)
    out("SECTION 0 — DATA GATE (PREREG §3a)")
    out("=" * 100)
    for name, val, want, okk in checks:
        out(f"  [{'OK ' if okk else 'FAIL'}] {name:26s} {str(val):>16s}   want {want}")
    if not ok:
        out("\nDATA GATE FAILED — TEST not run.")
        flush(scratch)
        return

    cal = st.cal
    cols = st.p["close"].columns
    uni_q = vf.universe_at(st.elig(vf.HIST_MOM), st.medturn, rebal_dates(cal, "Q"))
    uni_m = vf.universe_at(st.elig(vf.HIST_MOM), st.medturn, rebal_dates(cal, "M"))
    dates_m = sorted(uni_m)
    s0, cut, end = vf.split_dates(cal, dates_m[0])
    assert (s0, cut, end) == (SPLIT_START, SPLIT_CUT, SPLIT_END), f"split drift {s0} {cut} {end}"

    names = sorted({s for v in uni_q.values() for s in v})
    fu = vd.load_fundamentals(cal, names)
    nonfin = fu["is_nonfin"]
    sB2 = vs.sig_gpoa(st.p, fu)
    sB3 = vs.sig_bm(st.p, fu)
    sB4 = vs.sig_accrual(st.p, fu)
    vol126 = vs.ctl_lowvol(st.p)
    PARTS = {"B2_gpoa": (sB2, True), "B3_bm": (sB3, True), "B4_accrual": (sB4, False)}

    def make_pool(uni, require_nonfin=True, require_all=True, min_pool=MIN_POOL) -> dict:
        p = {}
        for d, nm in uni.items():
            keep = []
            for s in nm:
                if s not in sB3.columns:
                    continue
                if require_nonfin and not bool(nonfin.at[d, s]):
                    continue
                fin3 = [np.isfinite(sB2.at[d, s]), np.isfinite(sB3.at[d, s]),
                        np.isfinite(sB4.at[d, s])]
                if (all(fin3) if require_all else fin3[1]):
                    keep.append(s)
            if len(keep) >= min_pool:
                p[d] = keep
        return p

    pool = make_pool(uni_q)                       # PRIMARY pool P_d (NONFIN, all 3 finite)
    pool_all = make_pool(uni_q, require_nonfin=False, require_all=False)   # S3

    out("\n" + "=" * 100)
    out("SECTION 1 — panel, pool, split (no signal->return number in this section)")
    out("=" * 100)
    c = st.p["close"]
    dead = [s for s in c.columns if c[s].last_valid_index() is not None
            and c[s].last_valid_index() < c.index[-1] - pd.Timedelta(days=30)]
    out(f"panel {c.shape[1]} VN equities · {c.shape[0]} sessions {c.index[0].date()}.."
        f"{c.index[-1].date()} · series ending early {len(dead)} ({len(dead)/c.shape[1]:.0%})")
    out(f"quarterly top-100 rebalances {len(uni_q)}  {min(uni_q).date()}..{max(uni_q).date()}")
    out(f"SPLIT  TRAIN {s0.date()}..{cut.date()}   TEST {cut.date()}..{end.date()}")
    sz = pd.Series({d: len(v) for d, v in pool.items()})
    out(f"pool P_d (NONFIN, all 3 signals finite): {len(pool)} rebalances "
        f"{min(pool).date()}..{max(pool).date()}, median size {int(sz.median())}")
    out("  median pool size by year: " + " ".join(
        f"{y}:{int(v)}" for y, v in sz.groupby(sz.index.year).median().items()))
    out(f"  rebalances dropped for |P_d| < {MIN_POOL}: {len(uni_q) - len(pool)} of {len(uni_q)}"
        f"  ({(len(uni_q)-len(pool))/len(uni_q):.0%}  -> INCONCLUSIVE-POWER if > 25%)")
    sza = pd.Series({d: len(v) for d, v in pool_all.items()})
    out(f"pool_ALL (S3, financials kept, B/M only): {len(pool_all)} rebalances, "
        f"median size {int(sza.median())}")
    if section == "gate":
        flush(scratch)
        out(f"\nGATE-ONLY DONE in {time.time()-t0:.0f}s")
        flush(scratch)
        return

    # =====================================================================
    # BOOKS
    # =====================================================================
    qv = ql.composite_frame(PARTS, pool, cal, cols, mode="rank")
    qv_z = ql.composite_frame(PARTS, pool, cal, cols, mode="z")
    qv_all = ql.composite_frame(PARTS, pool_all, cal, cols, mode="rank", require_all=False)

    legs_L1, _ = vf.quantile_legs(qv, pool, q=QUINTILE, long_high=True)

    def run_eq(targets, fr_key=PRIMARY, lag=None):
        fr = FR[fr_key] if lag is None else Frictions(
            lag=lag, min_hold=2, limits=True,
            cost_buy=FR[fr_key].cost_buy, cost_sell=FR[fr_key].cost_sell)
        return st.run(targets, fr)

    res_L1 = run_eq(legs_L1)
    eq_L1_raw = res_L1["equity"]
    W_START = eq_L1_raw.index[1]                       # first session with a real return
    base_date = eq_L1_raw.index[0]
    W = cal[(cal >= W_START) & (cal <= end)]
    TR_LBL = f"TRAIN {W[0].date()}..{cut.date()}"
    TE_LBL = f"TEST  {cut.date()}..{end.date()}"
    out(f"\ncommon evaluation window {W[0].date()}..{W[-1].date()}  ({len(W)} sessions)")
    out(f"  !! the composite's first usable rebalance is {min(pool).date()} — the binding")
    out(f"     constraint is B4 accruals (needs 4 quarters of CASH-FLOW statements + a")
    out(f"     year-ago balance). So the effective TRAIN is "
        f"{(cut - W[0]).days/365.25:.1f} yr, not 10 yr, and the effective TEST is "
        f"{(end - cut).days/365.25:.1f} yr. Every book and benchmark below is measured on")
    out(f"     this SAME window, so the comparison is apples-to-apples — but the parent")
    out(f"     campaign's '10 years of losing to the index' can only be tested over 7.")

    def ret_of(eq: pd.Series) -> pd.Series:
        return eq.pct_change().reindex(W)

    ixs = st.p["index"].astype(float)
    r_idx_raw = (ixs.pct_change() + DIV_YIELD / ANN).reindex(W)
    state_d = ql.sma_state(ixs, ql.SMA_WIN)
    state_m = ql.monthend_state(state_d)

    cb, cs = COST[PRIMARY]

    def with_entry_at(r: pd.Series, c: float, w=None) -> pd.Series:
        w = W if w is None else w
        r2 = r.reindex(w).fillna(0.0).copy()
        r2.iloc[0] = r2.iloc[0] - c
        return r2

    def with_entry(r: pd.Series) -> pd.Series:
        return with_entry_at(r, cb)

    r_L1 = with_entry(ret_of(eq_L1_raw))
    r_BM1 = with_entry(r_idx_raw)
    eq_pool = run_eq(vf.ew_universe_targets(pool))["equity"]
    r_Z1 = with_entry(ret_of(eq_pool))

    ov_L2 = ql.apply_overlay(ret_of(eq_L1_raw).fillna(0.0), state_d, cb, cs)
    ov_L3 = ql.apply_overlay(ret_of(eq_L1_raw).fillna(0.0), state_m, cb, cs)
    ov_L4 = ql.apply_overlay(r_idx_raw.fillna(0.0), state_d, cb, cs)
    ov_Z2 = ql.apply_overlay(ret_of(eq_pool).fillna(0.0), state_d, cb, cs)

    e1 = read_series("E1VFVN30", cal)
    w2, r_BM2 = None, None
    if e1 is not None and e1.first_valid_index() is not None:
        w2 = W[W >= e1.first_valid_index()]
        if len(w2) > 260:
            r_BM2 = with_entry_at(e1.pct_change(), cb, w2)

    EQ = {
        "L1_composite": to_equity(r_L1, W, base_date),
        "L2_comp_x_overlayD": to_equity(ov_L2["net"], W, base_date),
        "L3_comp_x_overlayM": to_equity(ov_L3["net"], W, base_date),
        "L4_index_x_overlayD": to_equity(ov_L4["net"], W, base_date),
        "BM1_index_hold": to_equity(r_BM1, W, base_date),
        "Z1_pool_hold": to_equity(r_Z1, W, base_date),
        "Z2_pool_x_overlayD": to_equity(ov_Z2["net"], W, base_date),
    }
    RET = {"L1_composite": r_L1, "L2_comp_x_overlayD": ov_L2["net"].reindex(W).fillna(0.0),
           "L3_comp_x_overlayM": ov_L3["net"].reindex(W).fillna(0.0),
           "L4_index_x_overlayD": ov_L4["net"].reindex(W).fillna(0.0),
           "BM1_index_hold": r_BM1, "Z1_pool_hold": r_Z1,
           "Z2_pool_x_overlayD": ov_Z2["net"].reindex(W).fillna(0.0)}
    if r_BM2 is not None:
        EQ["BM2_E1VFVN30_hold"] = to_equity(r_BM2, w2, prev_session(cal, w2[0]))
        RET["BM2_E1VFVN30_hold"] = r_BM2.reindex(W)

    # =====================================================================
    out("\n" + "=" * 100)
    out("SECTION 2 — THE HEADLINE: money on 100 trieu VND (rule 7h), all cells")
    out("=" * 100)
    for lbl, a, b in ((TR_LBL, s0, cut), (TE_LBL, cut, end),
                      (f"FULL  {W[0].date()}..{end.date()}", s0, end)):
        out(f"\n--- {lbl} ---")
        out(f"  {'book':24s} {'CAGR':>8s} {'vol':>7s} {'Sharpe':>7s} {'maxDD':>8s} "
            f"{'100tr ->':>10s} {'vs BM1':>8s}")
        mb = _met(EQ["BM1_index_hold"], a, b)
        for k, eq in EQ.items():
            m = _met(eq, a, b)
            d = m["cagr"] - mb["cagr"] if np.isfinite(m["cagr"]) else np.nan
            out(f"  {k:24s} {m['cagr']:+8.2%} {m['vol']:7.2%} {m['sharpe']:+7.2f} "
                f"{m['maxdd']:8.1%} {money(eq, a, b):9.0f}tr {d:+8.2%}")
            ROWS.append(dict(book=k, window=lbl, cagr=m["cagr"], vol=m["vol"],
                             sharpe=m["sharpe"], maxdd=m["maxdd"],
                             money100=money(eq, a, b), vs_bm1=d,
                             n_sessions=m["n"]))

    out("\n2x2 ATTRIBUTION (Q3) — CAGR net / maxDD, TEST window:")
    a, b = cut, end
    grid = [("composite", "L1_composite", "L2_comp_x_overlayD"),
            ("index    ", "BM1_index_hold", "L4_index_x_overlayD")]
    out(f"  {'':10s} {'no overlay':>22s} {'with overlay D':>22s} {'overlay delta':>22s}")
    for tag, kn, ko in grid:
        mn, mo = _met(EQ[kn], a, b), _met(EQ[ko], a, b)
        out(f"  {tag:10s} {mn['cagr']:+8.2%}/{mn['maxdd']:7.1%}   "
            f"{mo['cagr']:+8.2%}/{mo['maxdd']:7.1%}   "
            f"{mo['cagr']-mn['cagr']:+8.2%}/{mo['maxdd']-mn['maxdd']:+7.1%}")
    mL1, mBM = _met(EQ["L1_composite"], a, b), _met(EQ["BM1_index_hold"], a, b)
    mL2, mL4 = _met(EQ["L2_comp_x_overlayD"], a, b), _met(EQ["L4_index_x_overlayD"], a, b)
    inter = (mL2["cagr"] - mL1["cagr"]) - (mL4["cagr"] - mBM["cagr"])
    out(f"  interaction (composite gain from overlay minus index gain from overlay): {inter:+.2%}/yr")

    out("\noverlay mechanics:")
    for tag, ov in (("L2 daily", ov_L2), ("L3 month-end", ov_L3), ("L4 index daily", ov_L4)):
        yrs = len(ov["net"]) / ANN
        out(f"  {tag:14s} switches {ov['switches']:3d} ({ov['switches']/yrs:4.2f}/yr) · "
            f"blocked sells {ov['n_blocked']:2d} · time-in-market {ov['time_in_market']:.1%} · "
            f"cost {ov['cost_total']/yrs:.2%}/yr")
    out(f"  L1 composite: {len(legs_L1)} rebalances, median {int(np.median([len(v) for v in legs_L1.values()]))} names, "
        f"turnover {res_L1['turnover_ann']:.2f}x/yr, forced liq {res_L1['forced_liq']}")
    flush(scratch)

    # =====================================================================
    out("\n" + "=" * 100)
    out("SECTION 3 — NULL + ZERO-LINE (PREREG §6, rule 7g)")
    out("=" * 100)
    rng_rows = {"plain": [], "overlay": [], "plain_strip": [], "overlay_strip": []}
    for seed in range(N_NULL_SEEDS):
        rng = np.random.default_rng(seed)
        k_of = {d: max(int(round(len(n) / QUINTILE)), 1) for d, n in pool.items()}
        tgt = {d: list(rng.choice(n, size=k_of[d], replace=False)) for d, n in pool.items()}
        eqn = st.run(tgt, FR[PRIMARY])["equity"]
        rn = ret_of(eqn).fillna(0.0)
        rp = with_entry(rn)
        ro = ql.apply_overlay(rn, state_d, cb, cs)["net"].reindex(W).fillna(0.0)
        for tag, r in (("plain", rp), ("overlay", ro)):
            exx = ex_series(r, r_BM1, cut, end)
            rng_rows[tag].append(ann_mean(exx))
            rng_rows[tag + "_strip"].append(crash_strip(exx))
    NULL = {k: (float(np.nanmean(v)), float(np.nanstd(v, ddof=1))) for k, v in rng_rows.items()}
    for k, (mu, sd) in NULL.items():
        out(f"  null[{k:14s}] TEST excess vs BM1: mean {mu:+7.2%}  sd {sd:5.2%}")
    out("  (a random 20-name draw from the same pool is the zero line; reading 'excess > 0'"
        " against 0 instead of against this number is the mistake rule 7g forbids)")
    flush(scratch)

    # =====================================================================
    out("\n" + "=" * 100)
    out("SECTION 4 — SENSITIVITY GRID (PREREG §10; reported in full, NOT selected from)")
    out("=" * 100)
    SENS: dict[str, dict] = {}
    CELLRET: dict[str, pd.Series] = {}

    def score_cell(tag: str, r: pd.Series, eqx: pd.Series | None = None) -> dict:
        CELLRET[tag] = r.reindex(W).fillna(0.0)
        eqx = to_equity(r, W, base_date) if eqx is None else eqx
        mt, mtr = _met(eqx, cut, end), _met(eqx, s0, cut)
        mb, mbr = _met(EQ["BM1_index_hold"], cut, end), _met(EQ["BM1_index_hold"], s0, cut)
        row = dict(cell=tag, test_cagr=mt["cagr"], train_cagr=mtr["cagr"],
                   test_dd=mt["maxdd"], train_dd=mtr["maxdd"], test_sharpe=mt["sharpe"],
                   test_vs_bm1=mt["cagr"] - mb["cagr"], train_vs_bm1=mtr["cagr"] - mbr["cagr"],
                   dd_ok=bool(mt["maxdd"] >= mb["maxdd"] and mtr["maxdd"] >= mbr["maxdd"]))
        SENS[tag] = row
        out(f"  {tag:34s} TRAIN {row['train_cagr']:+7.2%} ({row['train_vs_bm1']:+6.2%} vs BM1, "
            f"DD {row['train_dd']:6.1%}) | TEST {row['test_cagr']:+7.2%} "
            f"({row['test_vs_bm1']:+6.2%}, DD {row['test_dd']:6.1%}) | DD<=BM1 both: {row['dd_ok']}")
        return row

    out("\n-- reference cells --")
    score_cell("L1 composite (no overlay)", r_L1, EQ["L1_composite"])
    score_cell("L2 PRIMARY comp x SMA200 daily", RET["L2_comp_x_overlayD"], EQ["L2_comp_x_overlayD"])
    score_cell("L3 comp x SMA200 month-end", RET["L3_comp_x_overlayM"], EQ["L3_comp_x_overlayM"])
    score_cell("L4 index x SMA200 daily", RET["L4_index_x_overlayD"], EQ["L4_index_x_overlayD"])
    score_cell("BM1 index hold (+1.5% div)", r_BM1, EQ["BM1_index_hold"])
    score_cell("Z1 pool EW hold", r_Z1, EQ["Z1_pool_hold"])
    score_cell("Z2 pool EW x overlay", RET["Z2_pool_x_overlayD"], EQ["Z2_pool_x_overlayD"])

    out("\n-- S1 composite weighting (z-score instead of rank) --")
    legs_z, _ = vf.quantile_legs(qv_z, pool, q=QUINTILE, long_high=True)
    rz = ret_of(run_eq(legs_z)["equity"]).fillna(0.0)
    score_cell("S1 z-score composite (no overlay)", with_entry(rz))
    score_cell("S1 z-score x overlay", ql.apply_overlay(rz, state_d, cb, cs)["net"].reindex(W).fillna(0.0))

    out("\n-- S2 book size (fixed top-20) --")
    legs20 = ql.topn_legs(qv, pool, n=20)
    r20 = ret_of(run_eq(legs20)["equity"]).fillna(0.0)
    score_cell("S2 top-20 (no overlay)", with_entry(r20))
    score_cell("S2 top-20 x overlay", ql.apply_overlay(r20, state_d, cb, cs)["net"].reindex(W).fillna(0.0))

    out("\n-- S3 financials kept (scored on B/M alone) --")
    legs_all, _ = vf.quantile_legs(qv_all, pool_all, q=QUINTILE, long_high=True)
    ra = ret_of(run_eq(legs_all)["equity"]).fillna(0.0)
    score_cell("S3 with financials (no overlay)", with_entry(ra))
    score_cell("S3 with financials x overlay", ql.apply_overlay(ra, state_d, cb, cs)["net"].reindex(W).fillna(0.0))
    finshare = np.mean([np.mean([not bool(nonfin.at[d, s]) for s in v])
                        for d, v in legs_all.items()])
    poolfin = np.mean([np.mean([not bool(nonfin.at[d, s]) for s in v])
                       for d, v in pool_all.items()])
    out(f"     financial share of the S3 long leg {finshare:.1%} (its pool {poolfin:.1%})")

    out("\n-- S4 overlay length --")
    for win in (150, 250):
        stw = ql.sma_state(ixs, win)
        score_cell(f"S4 comp x SMA{win} daily",
                   ql.apply_overlay(ret_of(eq_L1_raw).fillna(0.0), stw, cb, cs)["net"].reindex(W).fillna(0.0))

    out("\n-- S5 overlay source VN30 (shorter series; state undefined before 2012-11) --")
    vn30 = read_series("VN30", cal)
    if vn30 is not None:
        st30 = ql.sma_state(vn30, ql.SMA_WIN)
        ov30 = ql.apply_overlay(ret_of(eq_L1_raw).fillna(0.0), st30, cb, cs)
        w30 = ov30["net"].index
        eq30 = to_equity(ov30["net"], w30, prev_session(cal, w30[0]))
        CELLRET["S5 comp x SMA200(VN30)"] = ov30["net"].reindex(W).fillna(0.0)
        m30, mb30 = _met(eq30, cut, end), _met(EQ["BM1_index_hold"], cut, end)
        out(f"  S5 comp x SMA200(VN30)  window {ov30['net'].index[0].date()}..{ov30['net'].index[-1].date()}"
            f"  TEST CAGR {m30['cagr']:+7.2%} ({m30['cagr']-mb30['cagr']:+6.2%} vs BM1) "
            f"DD {m30['maxdd']:6.1%}  switches {ov30['switches']}")
        SENS["S5 comp x SMA200(VN30)"] = dict(cell="S5 comp x SMA200(VN30)",
                                              test_cagr=m30["cagr"], test_dd=m30["maxdd"],
                                              test_vs_bm1=m30["cagr"] - mb30["cagr"])

    out("\n-- S6 liquidity screen ADV >= 5 ty VND --")
    uni_q5 = vf.universe_at(st.elig(vf.HIST_MOM, min_turn=5e9), st.medturn,
                            rebal_dates(cal, "Q"))
    pool5 = make_pool(uni_q5, min_pool=25)
    qv5 = ql.composite_frame(PARTS, pool5, cal, cols, mode="rank")
    legs5, _ = vf.quantile_legs(qv5, pool5, q=QUINTILE, long_high=True)
    r5 = ret_of(run_eq(legs5)["equity"]).fillna(0.0)
    out(f"     pool5 rebalances {len(pool5)} median size "
        f"{int(np.median([len(v) for v in pool5.values()]))}")
    score_cell("S6 ADV>=5ty (no overlay)", with_entry(r5))
    score_cell("S6 ADV>=5ty x overlay", ql.apply_overlay(r5, state_d, cb, cs)["net"].reindex(W).fillna(0.0))

    out("\n-- S7 cost bracket (same signal/universe: NOT counted as DSR trials) --")
    cost_cells = {}
    for fk in ("cheap25", "base35", "exp50", "x2_70"):
        cbk, csk = COST[fk]
        rk = ret_of(run_eq(legs_L1, fr_key=fk)["equity"]).fillna(0.0)
        rr = ql.apply_overlay(rk, state_d, cbk, csk)["net"].reindex(W).fillna(0.0)
        cost_cells[fk] = score_cell(f"S7 {fk} comp x overlay", rr)
        score_cell(f"S7 {fk} comp NO overlay", with_entry_at(rk, cbk))

    out("\n-- S8 execution delay +1 session --")
    r_d1 = ret_of(run_eq(legs_L1, lag=2)["equity"]).fillna(0.0)
    score_cell("S8 delay+1 (no overlay)", with_entry(r_d1))
    score_cell("S8 delay+1 x overlay(+1)",
               ql.apply_overlay(r_d1, state_d, cb, cs, extra_delay=1)["net"].reindex(W).fillna(0.0))
    flush(scratch)

    # =====================================================================
    out("\n" + "=" * 100)
    out("SECTION 5 — BATTERY / DIAGNOSTICS (downgrade-only)")
    out("=" * 100)

    out("\nB2 — per calendar-year return, every cell (BM1 in the last column)")
    ys = {k: yearly_full(v) for k, v in EQ.items()}
    yrs_idx = sorted(set().union(*[set(v.index) for v in ys.values()]))
    out(f"  {'year':6s} " + " ".join(f"{k.split('_')[0]:>8s}" for k in EQ))
    for y in yrs_idx:
        out(f"  {y:<6d} " + " ".join(
            f"{ys[k].get(y, np.nan):+8.1%}" if y in ys[k].index else "     n/a" for k in EQ))
    npos = {k: int(((ys[k] - ys["BM1_index_hold"].reindex(ys[k].index)) > 0).sum()) for k in EQ}
    out("  years beating BM1: " + " ".join(f"{k.split('_')[0]}:{v}/{len(ys[k])}"
                                           for k, v in npos.items()))

    out("\nB3 — YEAR-STRIP (parent E1): TEST excess vs BM1, mean-daily-annualised")
    strip_rows = {}
    for k in ("L1_composite", "L2_comp_x_overlayD", "L3_comp_x_overlayM", "L4_index_x_overlayD"):
        exx = ex_series(RET[k], r_BM1, cut, end)
        full = ann_mean(exx)
        ex21 = ann_mean(exx[exx.index.year != 2021])
        ex2021 = ann_mean(exx[~exx.index.year.isin([2020, 2021])])
        strip_rows[k] = (full, ex21, ex2021)
        out(f"  {k:22s} full {full:+7.2%}   ex-2021 {ex21:+7.2%}   ex-2020&21 {ex2021:+7.2%}")

    out("\nB4 — overlay-state breakdown: composite excess vs Z1 (pool) while the market filter"
        " says LONG vs FLAT")
    pos = ov_L2["pos"].reindex(W).fillna(0.0)
    exp_ = (RET["L1_composite"] - RET["Z1_pool_hold"]).reindex(W)
    for tag, mask in (("overlay LONG", pos > 0.5), ("overlay FLAT", pos <= 0.5)):
        for wl, a, b in (("TRAIN", s0, cut), ("TEST", cut, end)):
            sel = exp_[(exp_.index >= a) & (exp_.index <= b) & mask]
            out(f"  {tag:14s} {wl:5s} n={len(sel):4d}  composite-minus-pool "
                f"{ann_mean(sel):+7.2%}/yr")

    out("\nB5 — drawdown episodes of BM1 (peak -> -15% -> recovery) and what each cell did")
    eqb = EQ["BM1_index_hold"]
    peak = eqb.cummax()
    dd = eqb / peak - 1.0
    episodes, in_ep, pk_i = [], False, None
    for i, (d, v) in enumerate(dd.items()):
        if not in_ep and v <= -0.15:
            in_ep = True
            pk_i = eqb[:d].idxmax()
        elif in_ep and v >= -1e-9:
            episodes.append((pk_i, dd[pk_i:d].idxmin(), d))
            in_ep = False
    if in_ep:
        episodes.append((pk_i, dd[pk_i:].idxmin(), dd.index[-1]))
    for (p_, t_, r_) in episodes:
        line = f"  {p_.date()} -> {t_.date()} -> {r_.date()} ({(t_-p_).days/30.4:4.1f}mo)  "
        for k in ("BM1_index_hold", "L1_composite", "L2_comp_x_overlayD", "L4_index_x_overlayD"):
            e = _slice(EQ[k], p_, r_)
            line += f"{k.split('_')[0]} {float((e/e.cummax()-1).min()):7.1%}  "
        out(line)

    out("\nB7 — name concentration: most-held names, and the book with the 5 most-held dropped")
    cnt = pd.Series(0, index=cols, dtype=int)
    for d, v in legs_L1.items():
        if d >= cut:
            cnt[v] += 1
    top_held = cnt.nlargest(8)
    out("  most-held names in TEST: " + " ".join(f"{s}({n})" for s, n in top_held.items()))
    drop5 = set(top_held.index[:5])
    pool_d5 = {d: [s for s in v if s not in drop5] for d, v in pool.items()}
    pool_d5 = {d: v for d, v in pool_d5.items() if len(v) >= MIN_POOL}
    qv_d5 = ql.composite_frame(PARTS, pool_d5, cal, cols, mode="rank")
    legs_d5, _ = vf.quantile_legs(qv_d5, pool_d5, q=QUINTILE, long_high=True)
    r_d5 = ret_of(run_eq(legs_d5)["equity"]).fillna(0.0)
    score_cell("B7 drop-5-most-held (no overlay)", with_entry(r_d5))
    score_cell("B7 drop-5-most-held x overlay",
               ql.apply_overlay(r_d5, state_d, cb, cs)["net"].reindex(W).fillna(0.0))

    out("\nB9 — simulator / overlay QA")
    orc = gy.oracle_signal(st.p, 21)
    lo_o, _ = vf.quantile_legs(orc, pool, q=QUINTILE, long_high=True)
    for lag in (1, 2, 5):
        eo = run_eq(lo_o, lag=lag)["equity"]
        ro = with_entry(ret_of(eo).fillna(0.0))
        out(f"  oracle(+21d) lag={lag}: TEST CAGR {_met(to_equity(ro, W, base_date), cut, end)['cagr']:+8.1%}"
            "   (signal reaches P&L, must decay with lag)")
    ov_cheat = ql.apply_overlay(ret_of(eq_L1_raw).fillna(0.0), state_d, cb, cs, extra_delay=-1)
    mc = _met(to_equity(ov_cheat["net"], W, base_date), cut, end)
    out(f"  overlay no-look-ahead probe: same-close cheat fill TEST CAGR {mc['cagr']:+7.2%} vs "
        f"honest {_met(EQ['L2_comp_x_overlayD'], cut, end)['cagr']:+7.2%} (cheat must be better)")
    out("  cost monotonicity (S7): " + " ".join(
        f"{k}:{SENS[f'S7 {k} comp x overlay']['test_cagr']:+.2%}"
        for k in ("cheap25", "base35", "exp50", "x2_70")))

    out("\nB11 — reproduction check of the QUARANTINED parent E7 blend (PREREG §0b-1)")
    out(f"  parent E7 reported: TEST vs pool +12.65%, vs index +9.79%, Sharpe 0.75, "
        f"maxDD -62.2%, 15 names, turnover 3.4x/yr")
    exx_pool = ex_series(RET["L1_composite"], RET["Z1_pool_hold"], cut, end)
    mL1t = _met(EQ["L1_composite"], cut, end)
    out(f"  this campaign L1:   TEST vs pool {mL1t['cagr']-_met(EQ['Z1_pool_hold'],cut,end)['cagr']:+7.2%} "
        f"(mean-daily {ann_mean(exx_pool):+7.2%}), vs BM1 {mL1t['cagr']-_met(EQ['BM1_index_hold'],cut,end)['cagr']:+7.2%}, "
        f"Sharpe {mL1t['sharpe']:.2f}, maxDD {mL1t['maxdd']:.1%}, "
        f"{int(np.median([len(v) for v in legs_L1.values()]))} names, turnover {res_L1['turnover_ann']:.1f}x/yr")

    out("\nP8 — is the composite a low-vol tilt in disguise? (rank-OLS residual on vol126)")
    res_qv = vs.residualize(qv, [vol126], pool)
    rp8 = {d: [x for x in nm if np.isfinite(res_qv.at[d, x])] for d, nm in pool.items()}
    rp8 = {d: v for d, v in rp8.items() if len(v) >= MIN_POOL}
    legs_r, _ = vf.quantile_legs(res_qv, rp8, q=QUINTILE, long_high=True)
    r_res = ret_of(run_eq(legs_r)["equity"]).fillna(0.0)
    ex_raw = ann_mean(ex_series(RET["L1_composite"], RET["Z1_pool_hold"], cut, end))
    ex_res = ann_mean(ex_series(with_entry(r_res), RET["Z1_pool_hold"], cut, end))
    keep_frac = ex_res / ex_raw if abs(ex_raw) > 1e-9 else np.nan
    lv_long, _ = vf.quantile_legs(vol126, pool, q=QUINTILE, long_high=False)
    ov_lv = gy.membership_overlap(legs_L1, lv_long)
    hv_long, _ = vf.quantile_legs(vol126, pool, q=QUINTILE, long_high=True)
    ov_hv = gy.membership_overlap(legs_L1, hv_long)
    rc_vol = gy.xs_rank_corr(qv, vol126, pool)
    out(f"  raw composite TEST excess vs pool {ex_raw:+7.2%} · vol126-residualised {ex_res:+7.2%}"
        f" · retained {keep_frac:.0%}  (P8 bar: >= 70%)")
    out(f"  overlap with LOW-vol quintile {ov_lv:.1%} · HIGH-vol quintile {ov_hv:.1%} · "
        f"rank-corr(QV, vol126) {rc_vol:+.3f}")
    flush(scratch)

    # =====================================================================
    out("\n" + "=" * 100)
    out("SECTION 6 — DSR (PREREG §9-P7, §12; rule 7j)")
    out("=" * 100)
    from hlbot.backtest.deflated_sharpe import deflated_sharpe_ratio
    TRIAL_KEYS = ["L1 composite (no overlay)", "L2 PRIMARY comp x SMA200 daily",
                  "L3 comp x SMA200 month-end", "L4 index x SMA200 daily",
                  "S1 z-score x overlay", "S2 top-20 x overlay",
                  "S3 with financials x overlay", "S4 comp x SMA150 daily",
                  "S4 comp x SMA250 daily", "S5 comp x SMA200(VN30)",
                  "S6 ADV>=5ty x overlay", "S8 delay+1 x overlay(+1)"]
    trial_sh = []
    for k in TRIAL_KEYS:
        r = CELLRET.get(k)
        if r is None:
            out(f"  [warn] declared trial missing from CELLRET: {k}")
            continue
        exx = ex_series(r, r_BM1, cut, end)
        trial_sh.append(float(exx.mean() / exx.std())
                        if len(exx) > 20 and exx.std() > 0 else 0.0)
    out(f"  trial pool = {len(trial_sh)} declared independent looks; daily excess-vs-BM1 "
        f"Sharpes min {min(trial_sh):+.4f} max {max(trial_sh):+.4f}")
    ex_L2 = list(ex_series(RET["L2_comp_x_overlayD"], r_BM1, cut, end).dropna())
    dsr_rows = {}
    for n in (4, 12, 21):
        d = deflated_sharpe_ratio(ex_L2, trial_sh, n_trials=n)
        dsr_rows[n] = d
        out(f"  L2 vs BM1  n_trials={n:3d}: SR_hat {d.sr_hat:+.4f} sr0 {d.sr0:+.4f} "
            f"PSR {d.psr_vs_zero:.3f} DSR {d.dsr:.3f} -> {'PASS' if d.dsr > 0.95 else 'FAIL'}")
    ex_L2_pool = list(ex_series(RET["L2_comp_x_overlayD"], RET["Z2_pool_x_overlayD"], cut, end).dropna())
    d_ctx = deflated_sharpe_ratio(ex_L2_pool, trial_sh, n_trials=12)
    out(f"  [context, not the bar] L2 vs Z2 (pool x same overlay) n=12: DSR {d_ctx.dsr:.3f}")
    out(f"  [context] raw L2 return-series Sharpe TEST {_met(EQ['L2_comp_x_overlayD'], cut, end)['sharpe']:+.2f}")

    # =====================================================================
    out("\n" + "=" * 100)
    out("SECTION 7 — PASS-BAR (PREREG §9), scored mechanically")
    out("=" * 100)
    mL2_tr, mL2_te = _met(EQ["L2_comp_x_overlayD"], s0, cut), _met(EQ["L2_comp_x_overlayD"], cut, end)
    mB_tr, mB_te = _met(EQ["BM1_index_hold"], s0, cut), _met(EQ["BM1_index_hold"], cut, end)
    mL1_tr, mL1_te = _met(EQ["L1_composite"], s0, cut), _met(EQ["L1_composite"], cut, end)
    ex_te = ex_series(RET["L2_comp_x_overlayD"], r_BM1, cut, end)
    strip_real = crash_strip(ex_te)
    mu_s, sd_s = NULL["overlay_strip"]
    z_strip = (strip_real - mu_s) / sd_s if sd_s else np.nan
    P = {}
    P["P1_test_money"] = bool(mL2_te["cagr"] >= mB_te["cagr"] + 0.02)
    P["P2_train_money"] = bool(mL2_tr["cagr"] >= mB_tr["cagr"] - 0.01)
    P["P3_dd_both_halves"] = bool(mL2_tr["maxdd"] >= mB_tr["maxdd"] and mL2_te["maxdd"] >= mB_te["maxdd"])
    P["P4_ex_2020_21"] = bool(strip_rows["L2_comp_x_overlayD"][2] > 0)
    P["P5_cost_x2"] = bool(SENS["S7 x2_70 comp x overlay"]["test_cagr"] > mB_te["cagr"])
    P["P6_zstrip_ge_0"] = bool(np.isfinite(z_strip) and z_strip >= 0)
    P["P7_dsr_n12"] = bool(dsr_rows[12].dsr > 0.95)
    P["P8_not_lowvol"] = bool(np.isfinite(keep_frac) and keep_frac >= 0.70)
    overlay_helps = bool(mL2_tr["maxdd"] > mL1_tr["maxdd"] and mL2_te["maxdd"] > mL1_te["maxdd"])
    out(f"  P1 TEST  L2 {mL2_te['cagr']:+.2%} vs BM1 {mB_te['cagr']:+.2%} + 2.0pp   -> {P['P1_test_money']}")
    out(f"  P2 TRAIN L2 {mL2_tr['cagr']:+.2%} vs BM1 {mB_tr['cagr']:+.2%} - 1.0pp   -> {P['P2_train_money']}")
    out(f"  P3 maxDD TRAIN {mL2_tr['maxdd']:.1%} vs {mB_tr['maxdd']:.1%} · TEST {mL2_te['maxdd']:.1%} "
        f"vs {mB_te['maxdd']:.1%}   -> {P['P3_dd_both_halves']}")
    out(f"  P4 ex-2020&21 excess {strip_rows['L2_comp_x_overlayD'][2]:+.2%}   -> {P['P4_ex_2020_21']}")
    out(f"  P5 x2_70 TEST {SENS['S7 x2_70 comp x overlay']['test_cagr']:+.2%} vs BM1 {mB_te['cagr']:+.2%}"
        f"   -> {P['P5_cost_x2']}")
    out(f"  P6 crash-strip {strip_real:+.2%} vs null-strip {mu_s:+.2%} (sd {sd_s:.2%}) z {z_strip:+.2f}"
        f"   -> {P['P6_zstrip_ge_0']}")
    out(f"  P7 DSR n=12 {dsr_rows[12].dsr:.3f}   -> {P['P7_dsr_n12']}")
    out(f"  P8 vol-residual retention {keep_frac:.0%}   -> {P['P8_not_lowvol']}")
    out(f"  overlay contributes (maxDD strictly better than L1 in both halves): {overlay_helps}")
    allp = all(P.values())
    verdict = ("PROMISING" if (allp and overlay_helps)
               else "PARKED" if (P["P1_test_money"] and P["P2_train_money"] and P["P3_dd_both_halves"])
               else "KILL")
    out(f"\n  MECHANICAL VERDICT: {verdict}   (P: {P})")

    # =====================================================================
    out("\n" + "=" * 100)
    out("SECTION 8 — CURRENT STATE at the last bar (the only forward-looking artifact)")
    out("=" * 100)
    last = cal[-1]
    sma_last = float(ixs.rolling(ql.SMA_WIN).mean().iloc[-1])
    out(f"  last session {last.date()}  VNINDEX {float(ixs.iloc[-1]):,.2f}  SMA200 {sma_last:,.2f}"
        f"  dist {float(ixs.iloc[-1])/sma_last-1:+.2%}  state "
        f"{'LONG' if float(ixs.iloc[-1]) > sma_last else 'FLAT'}")
    p_ = ov_L2["pos"]
    flips = p_[p_.diff().fillna(0) != 0]
    if len(flips):
        out(f"  overlay position now {float(p_.iloc[-1]):.0f} since {flips.index[-1].date()}"
            f" ({int((p_.index > flips.index[-1]).sum())} sessions)")
    else:
        out(f"  overlay position now {float(p_.iloc[-1]):.0f} (never flipped)")
    traded_rebals = [d for d in sorted(legs_L1) if d < cal[-1]]
    d_last = traded_rebals[-1]
    held = legs_L1.get(d_last, [])
    out(f"  book held from the {d_last.date()} rebalance ({len(held)} names): {' '.join(sorted(held))}")
    # score at the LAST BAR with data known then (forward artifact, PREREG §11-12)
    pool_now = []
    for s in uni_q[max(uni_q)]:
        if s in sB3.columns and bool(nonfin.at[last, s]) and all(
                np.isfinite(x.at[last, s]) for x in (sB2, sB3, sB4)):
            pool_now.append(s)
    if len(pool_now) >= MIN_POOL:
        r2 = sB2.loc[last, pool_now].rank(pct=True)
        r3 = sB3.loc[last, pool_now].rank(pct=True)
        r4 = (-sB4.loc[last, pool_now]).rank(pct=True)
        qnow = ((r2 + r3 + r4) / 3).sort_values(ascending=False)
        out(f"  composite scored at the LAST BAR {last.date()} (pool {len(pool_now)}), top 20:")
        out("    " + " ".join(qnow.index[:20]))
        out("    QV of #1 {:.3f} .. #20 {:.3f}".format(float(qnow.iloc[0]), float(qnow.iloc[19])))
        pd.DataFrame(dict(symbol=qnow.index[:20], qv=qnow.values[:20],
                          gpoa=sB2.loc[last, qnow.index[:20]].values,
                          bm=sB3.loc[last, qnow.index[:20]].values,
                          accrual=sB4.loc[last, qnow.index[:20]].values)).to_csv(
            os.path.join(HERE, "current_state.csv"), index=False)

    # =====================================================================
    df = pd.DataFrame(ROWS)
    df["kind"] = "money"
    sens_df = pd.DataFrame(list(SENS.values()))
    sens_df["kind"] = "sensitivity"
    pd.concat([df, sens_df], ignore_index=True).to_csv(
        os.path.join(HERE, "results.csv"), index=False)
    with open(os.path.join(HERE, "verdict.json"), "w") as fh:
        json.dump(dict(P=P, overlay_helps=overlay_helps, verdict=verdict,
                       z_strip=float(z_strip), keep_frac=float(keep_frac),
                       dsr={str(k): float(v.dsr) for k, v in dsr_rows.items()}), fh, indent=2)
    out(f"\nDONE in {time.time() - t0:.0f}s")
    flush(scratch)


if __name__ == "__main__":
    main()
