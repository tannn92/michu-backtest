"""TEST runner for `vn-composite-bookdd-2026-09`. PREREG.md is frozen; this executes it.

Everything statistical is imported from the campaigns this one must be comparable to:
simulator / frictions / PIT universe / split from `opus5-sweep-2026-08/vn-factors`; the panel
builder + null/oracle machinery from `vn-graveyard-transfer-2026-09`; the fundamental signals
and their PIT rules from `vn-flow-fundamental-2026-09`; the composite, the overlay and the
scoring conventions from the direct parent `vn-quality-value-overlay-2026-09`. Only the
BOOK-LEVEL CONTROLS (`bdd_lib.py`, PREREG §6) and the scoring below are new.

    .venv/bin/python research/vn-composite-bookdd-2026-09/harness.py <scratch> [section]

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
VNF = os.path.abspath(os.path.join(HERE, "..", "opus5-sweep-2026-08", "vn-factors"))
GY = os.path.abspath(os.path.join(HERE, "..", "vn-graveyard-transfer-2026-09"))
FF = os.path.abspath(os.path.join(HERE, "..", "vn-flow-fundamental-2026-09"))
QVO = os.path.abspath(os.path.join(HERE, "..", "vn-quality-value-overlay-2026-09"))
for p in (HERE, VNF, GY, FF, QVO):
    sys.path.insert(0, p)

import bdd_lib as bl                                                 # noqa: E402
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
N_NULL_SEEDS = int(os.environ.get("BDD_SEEDS", 50))   # 50 = the frozen TEST; overridden
OUTDIR = os.environ.get("BDD_OUT", HERE)              # only for the pre-TEST smoke run
QUINTILE = vf.QUINTILE
MIN_POOL = 40
STRIP_K = 20
DIV_YIELD = 0.015                       # PREREG §9 BM1

# --- frozen control parameters (PREREG §6) ---------------------------------
A1_THETA = 0.15
A2_TARGET = 0.20
A3_WIN = 200
A1_LADDER = (0.10, 0.15, 0.20, 0.25)
A2_LADDER = (0.15, 0.20, 0.25)
A3_LADDER = (100, 150, 200)
C_OFFSETS = (-3, -2, -1, 0, 1, 2, 3)

SPLIT_START = pd.Timestamp("2009-06-30")
SPLIT_CUT = pd.Timestamp("2019-10-17")
SPLIT_END = pd.Timestamp("2026-08-28")
WINDOW_START = pd.Timestamp("2012-07-03")        # PREREG §4f, asserted

MIN_SYMBOL_DIRS, MIN_PANEL_SYMBOLS, MIN_SESSIONS, MIN_FIN_DIRS = 1400, 1500, 5500, 1350

BANK, BROKER, INSURER = {101, 102, 103}, {89, 90, 91}, {411, 412, 413}

OUT: list[str] = []
ROWS: list[dict] = []


def out(msg: str = "") -> None:
    print(msg, flush=True)
    OUT.append(msg)


def flush() -> None:
    with open(os.path.join(OUTDIR, "out_run.txt"), "w") as fh:
        fh.write("\n".join(OUT) + "\n")


# ===========================================================================
# metric helpers — identical semantics to the parent campaign
# ===========================================================================
NAN_METRICS = dict(cagr=np.nan, vol=np.nan, sharpe=np.nan, maxdd=np.nan, n=0)


def _slice(eq: pd.Series, a, b) -> pd.Series:
    s = eq[(eq.index >= a) & (eq.index <= b)]
    return s / s.iloc[0] if len(s) else s


def _met(eq: pd.Series, a, b) -> dict:
    s = _slice(eq, a, b)
    return metrics(s) if len(s) >= 20 else dict(NAN_METRICS)


def money(eq: pd.Series, a, b, base: float = 100.0) -> float:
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


def crash_strip(ex: pd.Series, k: int = STRIP_K) -> float:
    if len(ex) <= k:
        return float("nan")
    return float(ex.drop(ex.nlargest(k).index).mean() * ANN)


def prev_session(cal: pd.DatetimeIndex, d) -> pd.Timestamp:
    i = int(cal.get_loc(d))
    return cal[max(i - 1, 0)]


def to_equity(ret: pd.Series, win: pd.DatetimeIndex, base_date) -> pd.Series:
    r = ret.reindex(win).fillna(0.0)
    eq = (1.0 + r).cumprod()
    if base_date in eq.index:
        return eq
    return pd.concat([pd.Series([1.0], index=[base_date]), eq])


# ===========================================================================
# 0. DATA GATE (PREREG §3a)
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


def model_type_frame(cal: pd.DatetimeIndex, symbols) -> pd.DataFrame:
    """PIT `model_type` as-of each session (DATA.md §2c), same searchsorted rule as
    `vnff_data.load_fundamentals`. Used ONLY for the Arm-B bank-leg attribution."""
    frames = {}
    for s in symbols:
        fin = vd.read_financials(s)
        if fin is None or fin.empty or "model_type" not in fin.columns:
            continue
        eff = pd.to_datetime(fin["eff_date"])
        order = np.argsort(eff.to_numpy())
        eff_s = eff.to_numpy()[order]
        pos = np.searchsorted(eff_s, cal.to_numpy(), side="left") - 1
        valid = pos >= 0
        if not valid.any():
            continue
        mt = pd.to_numeric(fin["model_type"], errors="coerce").to_numpy()[order]
        take = np.where(valid, pos, 0)
        frames[s] = pd.Series(np.where(valid, mt[take], np.nan), index=cal)
    return pd.DataFrame(frames)


def main() -> None:
    scratch = sys.argv[1]
    section = sys.argv[2] if len(sys.argv) > 2 else "all"
    t0 = time.time()
    out("#" * 100)
    out("# vn-composite-bookdd-2026-09 — TEST RUN")
    out("# PREREG frozen sha256 04872d17740380135bac467116eedd045a32b8223128060c117e13e7b5e7f19b")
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
        flush()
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

    pool = make_pool(uni_q)                                            # PRIMARY, NONFIN
    pool_all = make_pool(uni_q, require_nonfin=False, require_all=False)  # Arm B

    out("\n" + "=" * 100)
    out("SECTION 1 — panel, pools, split (no signal->return number in this section)")
    out("=" * 100)
    c = st.p["close"]
    dead = [s for s in c.columns if c[s].last_valid_index() is not None
            and c[s].last_valid_index() < c.index[-1] - pd.Timedelta(days=30)]
    out(f"panel {c.shape[1]} VN equities · {c.shape[0]} sessions {c.index[0].date()}.."
        f"{c.index[-1].date()} · series ending early {len(dead)} ({len(dead)/c.shape[1]:.0%})")
    out(f"quarterly top-100 rebalances {len(uni_q)}  {min(uni_q).date()}..{max(uni_q).date()}")
    out(f"SPLIT  TRAIN {s0.date()}..{cut.date()}   TEST {cut.date()}..{end.date()}  [asserted]")
    sz = pd.Series({d: len(v) for d, v in pool.items()})
    out(f"pool P_d (NONFIN, all 3 signals finite): {len(pool)} rebalances "
        f"{min(pool).date()}..{max(pool).date()}, median size {int(sz.median())}")
    out(f"  rebalances dropped for |P_d| < {MIN_POOL}: {len(uni_q) - len(pool)} of {len(uni_q)}"
        f"  ({(len(uni_q)-len(pool))/len(uni_q):.0%}  -> INCONCLUSIVE-POWER if > 25%)")
    sza = pd.Series({d: len(v) for d, v in pool_all.items()})
    out(f"pool_ALL (Arm B, financials kept & B/M-scored): {len(pool_all)} rebalances, "
        f"median size {int(sza.median())}")
    if section == "gate":
        flush()
        out(f"\nGATE-ONLY DONE in {time.time()-t0:.0f}s")
        flush()
        return

    # =====================================================================
    # BOOKS
    # =====================================================================
    qv = ql.composite_frame(PARTS, pool, cal, cols, mode="rank")
    qv_all = ql.composite_frame(PARTS, pool_all, cal, cols, mode="rank", require_all=False)
    legs_L1, _ = vf.quantile_legs(qv, pool, q=QUINTILE, long_high=True)
    legs_B, _ = vf.quantile_legs(qv_all, pool_all, q=QUINTILE, long_high=True)

    def run_eq(targets, fr_key=PRIMARY, lag=None):
        fr = FR[fr_key] if lag is None else Frictions(
            lag=lag, min_hold=2, limits=True,
            cost_buy=FR[fr_key].cost_buy, cost_sell=FR[fr_key].cost_sell)
        return st.run(targets, fr)

    res_L1 = run_eq(legs_L1)
    eq_L1_raw = res_L1["equity"]
    W_START = eq_L1_raw.index[1]
    base_date = eq_L1_raw.index[0]
    W = cal[(cal >= W_START) & (cal <= end)]
    assert W[0] == WINDOW_START, f"common-window drift: {W[0].date()} != 2012-07-03"
    TR_LBL = f"TRAIN {W[0].date()}..{cut.date()}"
    TE_LBL = f"TEST  {cut.date()}..{end.date()}"
    out(f"\ncommon evaluation window {W[0].date()}..{W[-1].date()} ({len(W)} sessions) [asserted]"
        f"   TRAIN {(cut - W[0]).days/365.25:.1f} yr · TEST {(end - cut).days/365.25:.1f} yr")

    def ret_of(eq: pd.Series) -> pd.Series:
        return eq.pct_change().reindex(W)

    cb, cs = COST[PRIMARY]

    def with_entry_at(r: pd.Series, cst: float, w=None) -> pd.Series:
        w = W if w is None else w
        r2 = r.reindex(w).fillna(0.0).copy()
        r2.iloc[0] = r2.iloc[0] - cst
        return r2

    def with_entry(r: pd.Series) -> pd.Series:
        return with_entry_at(r, cb)

    r_nav = ret_of(eq_L1_raw).fillna(0.0)                  # the SHADOW book (PREREG §5)
    nav = (1.0 + r_nav).cumprod()
    r_L1 = with_entry(r_nav)

    ixs = st.p["index"].astype(float)
    r_idx_raw = (ixs.pct_change() + DIV_YIELD / ANN).reindex(W)
    r_BM1 = with_entry(r_idx_raw)
    state_idx_d = ql.sma_state(ixs, ql.SMA_WIN)
    state_idx_m = bl.monthend_state(state_idx_d, 0)

    eq_pool = run_eq(vf.ew_universe_targets(pool))["equity"]
    r_pool = ret_of(eq_pool).fillna(0.0)
    r_Z1 = with_entry(r_pool)
    nav_pool = (1.0 + r_pool).cumprod()

    res_B = run_eq(legs_B)
    r_navB = ret_of(res_B["equity"]).fillna(0.0)
    navB = (1.0 + r_navB).cumprod()
    r_B = with_entry(r_navB)

    # --- the three Arm-A controls (PREREG §6) ----------------------------
    def ctl_A1(rr, nn, theta=A1_THETA, cbx=cb, csx=cs, **kw):
        return bl.trailing_stop(rr, nn, theta, cbx, csx, **kw)

    def ctl_A2(rr, nn=None, target=A2_TARGET, cbx=cb, csx=cs, **kw):
        return bl.vol_target(rr, target, cbx, csx, **kw)

    def ctl_A3(rr, nn, win=A3_WIN, cbx=cb, csx=cs, **kw):
        return bl.apply_state(rr, bl.nav_sma_state(nn, win), cbx, csx, **kw)

    A1 = ctl_A1(r_nav, nav)
    A2 = ctl_A2(r_nav)
    A3 = ctl_A3(r_nav, nav)
    ARMC = bl.apply_state(r_nav, state_idx_m, cb, cs)
    IDXD = bl.apply_state(r_nav, state_idx_d.fillna(1.0), cb, cs)          # parent L2 shape
    IDX_ON_INDEX = bl.apply_state(r_idx_raw.fillna(0.0), state_idx_d, cb, cs)   # parent L4

    ARM = {"A1_trailstop15": A1, "A2_voltarget20": A2, "A3_navSMA200": A3}

    EQ = {
        "L1_composite": to_equity(r_L1, W, base_date),
        "A1_trailstop15": to_equity(A1["net"], W, base_date),
        "A2_voltarget20": to_equity(A2["net"], W, base_date),
        "A3_navSMA200": to_equity(A3["net"], W, base_date),
        "B_fin_kept": to_equity(r_B, W, base_date),
        "C_index_monthend": to_equity(ARMC["net"], W, base_date),
        "REF_index_overlay_on_book": to_equity(IDXD["net"], W, base_date),
        "REF_index_overlay_on_index": to_equity(IDX_ON_INDEX["net"], W, base_date),
        "BM1_index_hold": to_equity(r_BM1, W, base_date),
        "Z1_pool_hold": to_equity(r_Z1, W, base_date),
    }
    RET = {
        "L1_composite": r_L1,
        "A1_trailstop15": A1["net"].reindex(W).fillna(0.0),
        "A2_voltarget20": A2["net"].reindex(W).fillna(0.0),
        "A3_navSMA200": A3["net"].reindex(W).fillna(0.0),
        "B_fin_kept": r_B,
        "C_index_monthend": ARMC["net"].reindex(W).fillna(0.0),
        "REF_index_overlay_on_book": IDXD["net"].reindex(W).fillna(0.0),
        "REF_index_overlay_on_index": IDX_ON_INDEX["net"].reindex(W).fillna(0.0),
        "BM1_index_hold": r_BM1,
        "Z1_pool_hold": r_Z1,
    }

    e1 = read_series("E1VFVN30", cal)
    if e1 is not None and e1.first_valid_index() is not None:
        w2 = W[W >= e1.first_valid_index()]
        if len(w2) > 260:
            r_BM2 = with_entry_at(e1.pct_change(), cb, w2)
            EQ["BM2_E1VFVN30_hold"] = to_equity(r_BM2, w2, prev_session(cal, w2[0]))
            RET["BM2_E1VFVN30_hold"] = r_BM2.reindex(W)

    # ---- best Arm-A by TRAIN Sharpe (frozen mechanical rule, PREREG §8) --
    tr_sharpe = {k: _met(EQ[k], s0, cut)["sharpe"] for k in ARM}
    BEST = max(tr_sharpe, key=lambda k: (tr_sharpe[k] if np.isfinite(tr_sharpe[k]) else -9))
    ctl_of = {"A1_trailstop15": ctl_A1, "A2_voltarget20": ctl_A2, "A3_navSMA200": ctl_A3}
    X1 = ctl_of[BEST](r_navB, navB)                                    # best-A on Arm B book
    X2 = bl.apply_state(ARM[BEST]["net"], state_idx_d.fillna(1.0), cb, cs)  # stacked
    Z1C = ctl_of[BEST](r_pool, nav_pool)                               # zero-line w/ control
    EQ["X1_bestA_x_ArmB"] = to_equity(X1["net"], W, base_date)
    EQ["X2_bestA_x_indexOverlay"] = to_equity(X2["net"], W, base_date)
    EQ["Z1c_pool_x_bestA"] = to_equity(Z1C["net"], W, base_date)
    RET["X1_bestA_x_ArmB"] = X1["net"].reindex(W).fillna(0.0)
    RET["X2_bestA_x_indexOverlay"] = X2["net"].reindex(W).fillna(0.0)
    RET["Z1c_pool_x_bestA"] = Z1C["net"].reindex(W).fillna(0.0)

    # =====================================================================
    out("\n" + "=" * 100)
    out("SECTION 2 — THE MONEY TABLE (rule 7h — 100 trieu VND), every cell")
    out("=" * 100)
    order = ["L1_composite", "A1_trailstop15", "A2_voltarget20", "A3_navSMA200",
             "X1_bestA_x_ArmB", "X2_bestA_x_indexOverlay", "B_fin_kept",
             "C_index_monthend", "REF_index_overlay_on_book",
             "REF_index_overlay_on_index", "BM1_index_hold", "BM2_E1VFVN30_hold",
             "Z1_pool_hold", "Z1c_pool_x_bestA"]
    order = [k for k in order if k in EQ]
    for lbl, a, b in ((TR_LBL, s0, cut), (TE_LBL, cut, end),
                      (f"FULL  {W[0].date()}..{end.date()}", s0, end)):
        out(f"\n--- {lbl} ---")
        out(f"  {'book':28s} {'CAGR':>8s} {'vol':>7s} {'Sharpe':>7s} {'maxDD':>8s} "
            f"{'100tr ->':>10s} {'vs BM1':>8s}")
        mb = _met(EQ["BM1_index_hold"], a, b)
        for k in order:
            m = _met(EQ[k], a, b)
            d = m["cagr"] - mb["cagr"] if np.isfinite(m["cagr"]) else np.nan
            out(f"  {k:28s} {m['cagr']:+8.2%} {m['vol']:7.2%} {m['sharpe']:+7.2f} "
                f"{m['maxdd']:8.1%} {money(EQ[k], a, b):9.0f}tr {d:+8.2%}")
            ROWS.append(dict(book=k, window=lbl, cagr=m["cagr"], vol=m["vol"],
                             sharpe=m["sharpe"], maxdd=m["maxdd"],
                             money100=money(EQ[k], a, b), vs_bm1=d, n_sessions=m["n"]))
    out("\n  (BM2 = the actual E1VFVN30 ETF; its VCI history starts 2016-01, so ONLY its TEST")
    out("   row is comparable to BM1 — the TRAIN/FULL rows span a different window.)")

    out(f"\nbest Arm-A control by TRAIN Sharpe (frozen selection rule): **{BEST}**  "
        + " ".join(f"{k}:{v:+.2f}" for k, v in tr_sharpe.items()))

    out("\ncontrol mechanics (PREREG §11-6):")
    out(f"  {'control':26s} {'switches':>9s} {'/yr':>6s} {'blocked':>8s} {'in-mkt':>7s} "
        f"{'cost/yr':>8s}")
    for tag, ov in (("A1 trailing stop -15%", A1), ("A2 vol-target 20%", A2),
                    ("A3 NAV SMA200", A3), ("C index SMA200 month-end", ARMC),
                    ("REF index SMA200 daily", IDXD), (f"X1 {BEST} on ArmB", X1),
                    (f"X2 {BEST} x index daily", X2)):
        yrs = len(ov["net"]) / ANN
        out(f"  {tag:26s} {ov['switches']:9d} {ov['switches']/yrs:6.2f} "
            f"{ov['n_blocked']:8d} {ov['time_in_market']:7.1%} {ov['cost_yr']:8.2%}")
    out(f"  A1 stop-condition hits {A1['n_stop_hits']} (of which {A1['n_blocked']} blocked by T+2)")
    out(f"  L1 composite: {len(legs_L1)} rebalances, median "
        f"{int(np.median([len(v) for v in legs_L1.values()]))} names, turnover "
        f"{res_L1['turnover_ann']:.2f}x/yr, forced liq {res_L1['forced_liq']}")
    out(f"  ArmB book:    {len(legs_B)} rebalances, median "
        f"{int(np.median([len(v) for v in legs_B.values()]))} names, turnover "
        f"{res_B['turnover_ann']:.2f}x/yr, forced liq {res_B['forced_liq']}")
    warm200 = nav.rolling(A3_WIN, min_periods=A3_WIN).mean().first_valid_index()
    warm60 = r_nav.rolling(60, min_periods=40).std().first_valid_index()
    out(f"  warm-up (PREREG §4g: controls INERT, not in cash, until warm): "
        f"A3 SMA200 {warm200.date()} · A2 vol60 {warm60.date()} · A1 SMA100 re-entry "
        f"{nav.rolling(100, min_periods=100).mean().first_valid_index().date()}")
    flush()

    # =====================================================================
    out("\n" + "=" * 100)
    out("SECTION 3 — NULL + ZERO-LINE (PREREG §9, rule 7g): 50 random books, each run")
    out("               through the IDENTICAL control on its OWN NAV")
    out("=" * 100)
    null_keys = ["plain", "A1_trailstop15", "A2_voltarget20", "A3_navSMA200",
                 "C_index_monthend", "B_fin_kept", "X1_bestA_x_ArmB"]
    rng_rows = {k: [] for k in null_keys}
    rng_strip = {k: [] for k in null_keys}
    k_of = {d: max(int(round(len(n) / QUINTILE)), 1) for d, n in pool.items()}
    k_of_all = {d: max(int(round(len(n) / QUINTILE)), 1) for d, n in pool_all.items()}
    for seed in range(N_NULL_SEEDS):
        rng = np.random.default_rng(seed)
        tgt = {d: list(rng.choice(n, size=k_of[d], replace=False)) for d, n in pool.items()}
        rn = ret_of(st.run(tgt, FR[PRIMARY])["equity"]).fillna(0.0)
        nn = (1.0 + rn).cumprod()
        cells = {"plain": with_entry(rn),
                 "A1_trailstop15": ctl_A1(rn, nn)["net"],
                 "A2_voltarget20": ctl_A2(rn)["net"],
                 "A3_navSMA200": ctl_A3(rn, nn)["net"],
                 "C_index_monthend": bl.apply_state(rn, state_idx_m, cb, cs)["net"]}
        rng2 = np.random.default_rng(1000 + seed)
        tgt_b = {d: list(rng2.choice(n, size=k_of_all[d], replace=False))
                 for d, n in pool_all.items()}
        rnb = ret_of(st.run(tgt_b, FR[PRIMARY])["equity"]).fillna(0.0)
        nnb = (1.0 + rnb).cumprod()
        cells["B_fin_kept"] = with_entry(rnb)
        cells["X1_bestA_x_ArmB"] = ctl_of[BEST](rnb, nnb)["net"]
        for kk, rr in cells.items():
            exx = ex_series(rr.reindex(W).fillna(0.0), r_BM1, cut, end)
            rng_rows[kk].append(ann_mean(exx))
            rng_strip[kk].append(crash_strip(exx))
    NULL = {k: (float(np.nanmean(v)), float(np.nanstd(v, ddof=1))) for k, v in rng_rows.items()}
    NULLS = {k: (float(np.nanmean(v)), float(np.nanstd(v, ddof=1))) for k, v in rng_strip.items()}
    out(f"  {'null cell':24s} {'TEST excess vs BM1':>22s} {'crash-stripped':>22s}")
    for k in null_keys:
        out(f"  {k:24s} {NULL[k][0]:+11.2%} +- {NULL[k][1]:5.2%}   "
            f"{NULLS[k][0]:+11.2%} +- {NULLS[k][1]:5.2%}")
    out("  (rule 7g: a stripped book is read against a STRIPPED null, never against 0)")
    flush()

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
        row = dict(cell=tag, train_cagr=mtr["cagr"], train_dd=mtr["maxdd"],
                   test_cagr=mt["cagr"], test_dd=mt["maxdd"], test_sharpe=mt["sharpe"],
                   train_sharpe=mtr["sharpe"],
                   train_vs_bm1=mtr["cagr"] - mbr["cagr"], test_vs_bm1=mt["cagr"] - mb["cagr"],
                   dd_ok=bool(mt["maxdd"] >= mb["maxdd"] and mtr["maxdd"] >= mbr["maxdd"]))
        SENS[tag] = row
        out(f"  {tag:34s} TRAIN {row['train_cagr']:+7.2%} ({row['train_vs_bm1']:+6.2%}, "
            f"DD {row['train_dd']:6.1%}) | TEST {row['test_cagr']:+7.2%} "
            f"({row['test_vs_bm1']:+6.2%}, DD {row['test_dd']:6.1%}) | DD<=BM1 both: {row['dd_ok']}")
        return row

    out("\n-- reference / primary cells --")
    score_cell("L1 composite (no control)", r_L1, EQ["L1_composite"])
    for k in ("A1_trailstop15", "A2_voltarget20", "A3_navSMA200", "X1_bestA_x_ArmB",
              "X2_bestA_x_indexOverlay", "B_fin_kept", "C_index_monthend",
              "REF_index_overlay_on_book", "REF_index_overlay_on_index",
              "BM1_index_hold", "Z1_pool_hold", "Z1c_pool_x_bestA"):
        score_cell(k, RET[k], EQ[k])

    out("\n-- S1 A1 stop threshold ladder (nested parameter, NOT a DSR trial) --")
    for th in A1_LADDER:
        score_cell(f"S1 A1 theta {int(th*100)}%", ctl_A1(r_nav, nav, theta=th)["net"])

    out("\n-- S2 A1 re-entry rule --")
    fill_day = {}
    posi = {d: i for i, d in enumerate(cal)}
    for d in sorted(legs_L1):
        j = posi[d] + 1
        if j < len(cal):
            fill_day[d] = j
    rd_positions = set()
    for d, j in fill_day.items():
        t = cal[j]
        if t in W:
            rd_positions.add(int(W.get_loc(t)))
    score_cell("S2 A1 re-entry at next rebalance",
               ctl_A1(r_nav, nav, reentry="rebal", reentry_days=rd_positions)["net"])

    out("\n-- S3 A2 volatility target ladder --")
    for tg in A2_LADDER:
        score_cell(f"S3 A2 target {int(tg*100)}%", ctl_A2(r_nav, target=tg)["net"])

    out("\n-- S4 A3 NAV average length --")
    for wn in A3_LADDER:
        score_cell(f"S4 A3 NAV SMA{wn}", ctl_A3(r_nav, nav, win=wn)["net"])

    out("\n-- S5 cost bracket (same signal/universe: NOT counted as DSR trials) --")
    for fk in ("cheap25", "base35", "exp50", "x2_70"):
        cbk, csk = COST[fk]
        rk = ret_of(run_eq(legs_L1, fr_key=fk)["equity"]).fillna(0.0)
        nk = (1.0 + rk).cumprod()
        score_cell(f"S5 {fk} A1", ctl_A1(rk, nk, cbx=cbk, csx=csk)["net"])
        score_cell(f"S5 {fk} A2", ctl_A2(rk, cbx=cbk, csx=csk)["net"])
        score_cell(f"S5 {fk} A3", ctl_A3(rk, nk, cbx=cbk, csx=csk)["net"])
        rkb = ret_of(run_eq(legs_B, fr_key=fk)["equity"]).fillna(0.0)
        score_cell(f"S5 {fk} ArmB", with_entry_at(rkb, cbk))
        score_cell(f"S5 {fk} L1", with_entry_at(rk, cbk))

    out("\n-- S6 execution delay +1 extra session (best Arm-A) --")
    r_d1 = ret_of(run_eq(legs_L1, lag=2)["equity"]).fillna(0.0)
    n_d1 = (1.0 + r_d1).cumprod()
    score_cell("S6 L1 delay+1 (no control)", with_entry(r_d1))
    score_cell(f"S6 {BEST} delay+1", ctl_of[BEST](r_d1, n_d1, extra_delay=1)["net"])

    out("\n-- S7 capacity: liquidity screen ADV >= 5 ty VND --")
    uni_q5 = vf.universe_at(st.elig(vf.HIST_MOM, min_turn=5e9), st.medturn,
                            rebal_dates(cal, "Q"))
    pool5 = make_pool(uni_q5, min_pool=25)
    pool5_all = make_pool(uni_q5, require_nonfin=False, require_all=False, min_pool=25)
    qv5 = ql.composite_frame(PARTS, pool5, cal, cols, mode="rank")
    legs5, _ = vf.quantile_legs(qv5, pool5, q=QUINTILE, long_high=True)
    r5 = ret_of(run_eq(legs5)["equity"]).fillna(0.0)
    n5 = (1.0 + r5).cumprod()
    out(f"     pool5 rebalances {len(pool5)} median size "
        f"{int(np.median([len(v) for v in pool5.values()]))}")
    score_cell("S7 ADV>=5ty L1 (no control)", with_entry(r5))
    score_cell(f"S7 ADV>=5ty {BEST}", ctl_of[BEST](r5, n5)["net"])
    qv5a = ql.composite_frame(PARTS, pool5_all, cal, cols, mode="rank", require_all=False)
    legs5a, _ = vf.quantile_legs(qv5a, pool5_all, q=QUINTILE, long_high=True)
    r5a = ret_of(run_eq(legs5a)["equity"]).fillna(0.0)
    score_cell("S7 ADV>=5ty ArmB", with_entry(r5a))

    out("\n-- S8 Arm C check-day offset around month end (the noise band, Q5) --")
    c_rows = {}
    for k in C_OFFSETS:
        stt = bl.monthend_state(state_idx_d, k)
        row = score_cell(f"S8 ArmC offset {k:+d}", bl.apply_state(r_nav, stt, cb, cs)["net"])
        c_rows[k] = row
    band = [v["test_sharpe"] for k, v in c_rows.items() if k != 0]
    out(f"     Arm C at offset 0: TEST Sharpe {c_rows[0]['test_sharpe']:+.3f}; the other six "
        f"anchors span [{min(band):+.3f}, {max(band):+.3f}]  -> "
        f"{'INSIDE the noise band' if min(band) <= c_rows[0]['test_sharpe'] <= max(band) else 'OUTSIDE the band'}")
    dband = [v["test_dd"] for k, v in c_rows.items() if k != 0]
    out(f"     ... TEST maxDD at offset 0 {c_rows[0]['test_dd']:.1%}; others span "
        f"[{min(dband):.1%}, {max(dband):.1%}]")
    flush()

    # =====================================================================
    out("\n" + "=" * 100)
    out("SECTION 5 — BATTERY / DIAGNOSTICS (downgrade-only)")
    out("=" * 100)

    out("\nB2 — per calendar-year return, key cells (BM1 last)")
    ykeys = ["L1_composite", "A1_trailstop15", "A2_voltarget20", "A3_navSMA200",
             "B_fin_kept", "C_index_monthend", "BM1_index_hold"]
    ys = {k: yearly_full(EQ[k]) for k in ykeys}
    yrs_idx = sorted(set().union(*[set(v.index) for v in ys.values()]))
    out(f"  {'year':6s} " + " ".join(f"{k[:12]:>12s}" for k in ykeys))
    for y in yrs_idx:
        out(f"  {y:<6d} " + " ".join(
            f"{ys[k].get(y, np.nan):+12.1%}" if y in ys[k].index else "         n/a"
            for k in ykeys))
    out("  years beating BM1: " + " ".join(
        f"{k[:12]}:{int(((ys[k] - ys['BM1_index_hold'].reindex(ys[k].index)) > 0).sum())}/{len(ys[k])}"
        for k in ykeys))

    out("\nB3 — YEAR-STRIP: TEST excess vs BM1, mean-daily-annualised (P4's input)")
    strip_rows = {}
    for k in ["L1_composite", "A1_trailstop15", "A2_voltarget20", "A3_navSMA200",
              "X1_bestA_x_ArmB", "X2_bestA_x_indexOverlay", "B_fin_kept",
              "C_index_monthend", "REF_index_overlay_on_book"]:
        exx = ex_series(RET[k], r_BM1, cut, end)
        strip_rows[k] = (ann_mean(exx), ann_mean(exx[exx.index.year != 2021]),
                         ann_mean(exx[~exx.index.year.isin([2020, 2021])]))
        out(f"  {k:28s} full {strip_rows[k][0]:+7.2%}   ex-2021 {strip_rows[k][1]:+7.2%}   "
            f"ex-2020&21 {strip_rows[k][2]:+7.2%}")

    out("\nB4 — control-state breakdown: composite excess over the POOL while each control")
    out("     is IN vs OUT (this is the test that killed the index overlay)")
    exp_ = (RET["L1_composite"] - RET["Z1_pool_hold"]).reindex(W)
    for tag, ov in (("A1", A1), ("A2", A2), ("A3", A3), ("C ", ARMC), ("IDXd", IDXD)):
        pos = ov["pos"].reindex(W).fillna(0.0)
        for wl, a, b in (("TRAIN", s0, cut), ("TEST", cut, end)):
            m_in = (pos > 0.5) & (exp_.index >= a) & (exp_.index <= b)
            m_out = (pos <= 0.5) & (exp_.index >= a) & (exp_.index <= b)
            out(f"  {tag:4s} {wl:5s}  IN  n={int(m_in.sum()):4d} {ann_mean(exp_[m_in]):+7.2%}/yr"
                f"   OUT n={int(m_out.sum()):4d} {ann_mean(exp_[m_out]):+7.2%}/yr")

    out("\nB5 — drawdown episodes of BM1 (peak -> -15% -> recovery) and what each cell did")
    eqb = EQ["BM1_index_hold"]
    dd = eqb / eqb.cummax() - 1.0
    episodes, in_ep, pk = [], False, None
    for d_, v in dd.items():
        if not in_ep and v <= -0.15:
            in_ep, pk = True, eqb[:d_].idxmax()
        elif in_ep and v >= -1e-9:
            episodes.append((pk, dd[pk:d_].idxmin(), d_))
            in_ep = False
    if in_ep:
        episodes.append((pk, dd[pk:].idxmin(), dd.index[-1]))
    ekeys = ["BM1_index_hold", "L1_composite", "A1_trailstop15", "A2_voltarget20",
             "A3_navSMA200", "REF_index_overlay_on_book"]
    out("  " + " " * 44 + " ".join(f"{k[:9]:>9s}" for k in ekeys))
    for (p_, t_, r_) in episodes:
        line = f"  {p_.date()} -> {t_.date()} -> {r_.date()} ({(t_-p_).days/30.4:4.1f}mo) "
        for k in ekeys:
            e = _slice(EQ[k], p_, r_)
            line += f"{float((e/e.cummax()-1).min()):9.1%}"
        out(line)
    out("\n  the BOOK's own worst episodes (peak->trough of L1, not of BM1):")
    for a, b in ((s0, cut), (cut, end)):
        e = _slice(EQ["L1_composite"], a, b)
        ddl = e / e.cummax() - 1.0
        tr_ = ddl.idxmin()
        pk_ = e[:tr_].idxmax()
        rec = ddl[tr_:][ddl[tr_:] >= -1e-9]
        rec_d = rec.index[0] if len(rec) else e.index[-1]
        line = (f"  {'TRAIN' if a == s0 else 'TEST ':5s} {pk_.date()} -> {tr_.date()} "
                f"({(tr_-pk_).days/30.4:4.1f}mo, recovered {rec_d.date()}) ")
        for k in ekeys:
            e2 = _slice(EQ[k], pk_, rec_d)
            line += f"{float((e2/e2.cummax()-1).min()):9.1%}"
        out(line)

    out("\nB7 — name concentration (TEST): most-held names; drop the 5 most-held and re-run")
    conc = {}
    for tag, legs, pl, req_all in (("NONFIN", legs_L1, pool, True),
                                   ("ArmB", legs_B, pool_all, False)):
        cnt = pd.Series(0, index=cols, dtype=int)
        for d, v in legs.items():
            if d >= cut:
                cnt[v] += 1
        top = cnt.nlargest(8)
        out(f"  {tag:7s} " + " ".join(f"{s}({n})" for s, n in top.items()))
        drop5 = set(top.index[:5])
        pd5 = {d: [s for s in v if s not in drop5] for d, v in pl.items()}
        pd5 = {d: v for d, v in pd5.items() if len(v) >= MIN_POOL}
        qvd = ql.composite_frame(PARTS, pd5, cal, cols, mode="rank", require_all=req_all)
        lg, _ = vf.quantile_legs(qvd, pd5, q=QUINTILE, long_high=True)
        rr = ret_of(run_eq(lg)["equity"]).fillna(0.0)
        nn = (1.0 + rr).cumprod()
        conc[tag] = score_cell(f"B7 {tag} drop-5-most-held", with_entry(rr))
        if tag == "NONFIN":
            score_cell(f"B7 NONFIN drop-5 x {BEST}", ctl_of[BEST](rr, nn)["net"])

    out("\nB9 — 7i FILL BRACKET (friction here HELPS: T+2 and the +1-session fill delay a stop)")
    used = sorted({s for v in legs_L1.values() for s in v})
    ui = {s: i for i, s in enumerate(used)}
    npc = st.p["close"][used].to_numpy(dtype=float)
    nph = st.p["high"][used].to_numpy(dtype=float)
    npl = st.p["low"][used].to_numpy(dtype=float)
    npo = st.p["open"][used].to_numpy(dtype=float)
    fdates = sorted(fill_day)
    fpos = np.array([fill_day[d] for d in fdates])
    prox = {k: np.full(len(cal), np.nan) for k in ("c", "h", "l", "o")}
    for j in range(1, len(cal)):
        kk = int(np.searchsorted(fpos, j, side="right")) - 1
        if kk < 0:
            continue
        idxs = [ui[s] for s in legs_L1[fdates[kk]] if s in ui]
        if not idxs:
            continue
        base_px = npc[j - 1, idxs]
        good = np.isfinite(base_px) & (base_px > 0)
        if good.sum() == 0:
            continue
        bp = base_px[good]
        for key, arr in (("c", npc), ("h", nph), ("l", npl), ("o", npo)):
            v = arr[j, idxs][good]
            m = np.isfinite(v)
            if m.sum():
                prox[key][j] = float(np.mean(v[m] / bp[m] - 1.0))
    PX = {k: pd.Series(prox[k], index=cal) for k in prox}
    gap_hi = (PX["h"] - PX["c"]).clip(lower=0.0)
    gap_lo = (PX["c"] - PX["l"]).clip(lower=0.0)
    gap_op = (PX["o"] - PX["c"])
    out(f"  book intraday proxy (EW over the held target set): mean |high-close| "
        f"{gap_hi.mean():.3%}, |close-low| {gap_lo.mean():.3%}, open-close {gap_op.mean():+.3%}")
    BR = {}
    for k, ov in ARM.items():
        row = {"CLOSE": (_met(EQ[k], s0, cut), _met(EQ[k], cut, end))}
        for mode in ("open", "adverse"):
            nn = bl.bracket_adjust(ov["net"], ov["fills"], gap_hi, gap_lo, gap_op, mode)
            e = to_equity(nn, W, base_date)
            row[mode.upper()] = (_met(e, s0, cut), _met(e, cut, end))
            CELLRET[f"B9 {k} fill={mode}"] = nn.reindex(W).fillna(0.0)
        BR[k] = row
        mL1tr = _met(EQ["L1_composite"], s0, cut)
        mL1te = _met(EQ["L1_composite"], cut, end)
        out(f"  {k}:")
        for mode in ("CLOSE", "OPEN", "ADVERSE"):
            mtr, mte = row[mode]
            out(f"    fill={mode:8s} TRAIN {mtr['cagr']:+7.2%} DD {mtr['maxdd']:6.1%} "
                f"(saves {100*(mtr['maxdd']-mL1tr['maxdd']):+5.1f}pp) | TEST {mte['cagr']:+7.2%} "
                f"DD {mte['maxdd']:6.1%} (saves {100*(mte['maxdd']-mL1te['maxdd']):+5.1f}pp)")

    out("\nB10 — T+2 probe (the wyckoff-vn-panel lesson: is the money 'being forbidden to sell'?)")
    for k, fn in ctl_of.items():
        no2 = fn(r_nav, nav, t2=False)
        e = to_equity(no2["net"], W, base_date)
        m_tr, m_te = _met(e, s0, cut), _met(e, cut, end)
        b_tr, b_te = _met(EQ[k], s0, cut), _met(EQ[k], cut, end)
        out(f"  {k:18s} T+2 ON  TRAIN {b_tr['cagr']:+7.2%}/DD {b_tr['maxdd']:6.1%}  "
            f"TEST {b_te['cagr']:+7.2%}/DD {b_te['maxdd']:6.1%}")
        out(f"  {'':18s} T+2 OFF TRAIN {m_tr['cagr']:+7.2%}/DD {m_tr['maxdd']:6.1%}  "
            f"TEST {m_te['cagr']:+7.2%}/DD {m_te['maxdd']:6.1%}   "
            f"(blocked sells with T+2 on: {ARM[k]['n_blocked']})")

    out("\nB11 — crash-strip vs MATCHED null-strip, non-Arm-A cells (PREREG §11-11,")
    out("      downgrade-only; the three Arm-A primaries are scored in SECTION 7)")
    ZOTHER = {}
    for kk, nk in (("L1_composite", "plain"), ("B_fin_kept", "B_fin_kept"),
                   ("C_index_monthend", "C_index_monthend"),
                   ("X1_bestA_x_ArmB", "X1_bestA_x_ArmB")):
        exx = ex_series(RET[kk], r_BM1, cut, end)
        sr = crash_strip(exx)
        mu, sd = NULLS[nk]
        zz = (sr - mu) / sd if sd else np.nan
        ZOTHER[kk] = float(zz)
        out(f"  {kk:22s} full {ann_mean(exx):+7.2%} · stripped {sr:+7.2%} vs matched "
            f"null-strip {mu:+7.2%} (sd {sd:.2%})  -> z {zz:+.2f}")

    out("\nB12 — Arm B bank-leg attribution (Q4: is the TEST lift just 'long banks 2020-21'?)")
    mt = model_type_frame(cal, sorted({s for v in pool_all.values() for s in v}))

    def klass(d, s):
        v = mt.at[d, s] if s in mt.columns else np.nan
        if not np.isfinite(v):
            return "unknown"
        v = int(v)
        return ("bank" if v in BANK else "broker" if v in BROKER
                else "insurer" if v in INSURER else "nonfin" if v in {1, 2, 3} else "other")

    share_yr = {}
    for d, v in legs_B.items():
        ks = [klass(d, s) for s in v]
        share_yr.setdefault(d.year, []).append(np.mean([k != "nonfin" for k in ks]))
    out("  financial share of the Arm-B long leg by year: " + " ".join(
        f"{y}:{np.mean(v):.0%}" for y, v in sorted(share_yr.items())))
    cls_cnt: dict[str, int] = {}
    for d, v in legs_B.items():
        if d >= cut:
            for s in v:
                cls_cnt[klass(d, s)] = cls_cnt.get(klass(d, s), 0) + 1
    out(f"  TEST leg composition by model_type: {cls_cnt}")
    legs_fin = {d: [s for s in v if klass(d, s) != "nonfin"] for d, v in legs_B.items()}
    legs_nf = {d: [s for s in v if klass(d, s) == "nonfin"] for d, v in legs_B.items()}
    legs_fin = {d: v for d, v in legs_fin.items() if len(v) >= 2}
    legs_nf = {d: v for d, v in legs_nf.items() if len(v) >= 2}
    out(f"  sub-books: financial-only {len(legs_fin)} rebalances, non-financial-only "
        f"{len(legs_nf)}")
    r_fin = with_entry(ret_of(run_eq(legs_fin)["equity"]).fillna(0.0))
    r_nf = with_entry(ret_of(run_eq(legs_nf)["equity"]).fillna(0.0))
    score_cell("B12 ArmB financial-only sub-book", r_fin)
    score_cell("B12 ArmB non-financial-only sub-book", r_nf)
    bank_legs = {}
    for d, v in pool_all.items():
        fins = [s for s in v if klass(d, s) != "nonfin"]
        if len(fins) < 5:
            continue
        s_ = sB3.loc[d, fins].dropna()
        if len(s_) < 5:
            continue
        kk = max(int(round(len(s_) / QUINTILE)), 3)
        bank_legs[d] = list(s_.sort_values(ascending=False).index[:kk])
    out(f"  bank-only control book: {len(bank_legs)} rebalances, median "
        f"{int(np.median([len(v) for v in bank_legs.values()]))} names "
        f"(top-quintile by B/M of the financial subset, floor 3 names)")
    r_bank = with_entry(ret_of(run_eq(bank_legs)["equity"]).fillna(0.0))
    score_cell("B12 bank-only control book", r_bank)
    for tag, rr in (("ArmB financial-only", r_fin), ("ArmB non-fin-only", r_nf),
                    ("bank-only", r_bank)):
        exx = ex_series(rr, r_BM1, cut, end)
        out(f"    {tag:22s} TEST excess vs BM1 {ann_mean(exx):+7.2%}   "
            f"ex-2020&21 {ann_mean(exx[~exx.index.year.isin([2020, 2021])]):+7.2%}")

    out("\nB13 — simulator / control QA (inside the same run)")
    orc = gy.oracle_signal(st.p, 21)
    lo_o, _ = vf.quantile_legs(orc, pool, q=QUINTILE, long_high=True)
    for lag in (1, 2, 5):
        eo = run_eq(lo_o, lag=lag)["equity"]
        ro = with_entry(ret_of(eo).fillna(0.0))
        out(f"  oracle(+21d) lag={lag}: TEST CAGR "
            f"{_met(to_equity(ro, W, base_date), cut, end)['cagr']:+8.1%}  (must decay with lag)")
    for k, fn in ctl_of.items():
        ch = fn(r_nav, nav, extra_delay=-1)
        mc = _met(to_equity(ch["net"], W, base_date), cut, end)
        mh = _met(EQ[k], cut, end)
        out(f"  {k:18s} same-close CHEAT fill TEST {mc['cagr']:+7.2%} vs honest "
            f"{mh['cagr']:+7.2%}  -> {'OK (no leak)' if mc['cagr'] > mh['cagr'] else 'LEAK?'}")
    out("  cost monotonicity: " + "  ".join(
        f"{a}[" + " ".join(f"{fk[:5]}:{SENS[f'S5 {fk} {a}']['test_cagr']:+.2%}"
                           for fk in ("cheap25", "base35", "exp50", "x2_70")) + "]"
        for a in ("A1", "A2", "A3")))

    out("\nB14 — REPRODUCTION checks (PREREG §0b: these are not evidence)")
    mL1tr, mL1te = _met(EQ["L1_composite"], s0, cut), _met(EQ["L1_composite"], cut, end)
    out(f"  parent L1 composite    TRAIN +17.01% / TEST +19.31% / DD -34.6%,-62.2%")
    out(f"  this run  L1 composite TRAIN {mL1tr['cagr']:+.2%} / TEST {mL1te['cagr']:+.2%} / "
        f"DD {mL1tr['maxdd']:.1%},{mL1te['maxdd']:.1%}")
    mBtr, mBte = _met(EQ["B_fin_kept"], s0, cut), _met(EQ["B_fin_kept"], cut, end)
    out(f"  parent S3 (Arm B)      TRAIN +11.53% / TEST +27.45% / TEST DD -57.7%")
    out(f"  this run  Arm B        TRAIN {mBtr['cagr']:+.2%} / TEST {mBte['cagr']:+.2%} / "
        f"TEST DD {mBte['maxdd']:.1%}")
    mCtr, mCte = _met(EQ["C_index_monthend"], s0, cut), _met(EQ["C_index_monthend"], cut, end)
    out(f"  parent L3 (Arm C)      TRAIN +12.12% / TEST +15.30% / DD -34.6%,-38.0%")
    out(f"  this run  Arm C        TRAIN {mCtr['cagr']:+.2%} / TEST {mCte['cagr']:+.2%} / "
        f"DD {mCtr['maxdd']:.1%},{mCte['maxdd']:.1%}")

    out("\nP8 — is the composite a low-vol tilt in disguise? (rank-OLS residual on vol126)")
    keep = {}
    for tag, sig, pl, req_all in (("NONFIN", qv, pool, True), ("ArmB", qv_all, pool_all, False)):
        res_qv = vs.residualize(sig, [vol126], pl)
        rp8 = {d: [x for x in nm if np.isfinite(res_qv.at[d, x])] for d, nm in pl.items()}
        rp8 = {d: v for d, v in rp8.items() if len(v) >= MIN_POOL}
        legs_r, _ = vf.quantile_legs(res_qv, rp8, q=QUINTILE, long_high=True)
        r_res = ret_of(run_eq(legs_r)["equity"]).fillna(0.0)
        base_ret = RET["L1_composite"] if tag == "NONFIN" else RET["B_fin_kept"]
        ex_raw = ann_mean(ex_series(base_ret, RET["Z1_pool_hold"], cut, end))
        ex_res = ann_mean(ex_series(with_entry(r_res), RET["Z1_pool_hold"], cut, end))
        keep[tag] = ex_res / ex_raw if abs(ex_raw) > 1e-9 else np.nan
        rc = gy.xs_rank_corr(sig, vol126, pl)
        out(f"  {tag:7s} raw TEST excess vs pool {ex_raw:+7.2%} · residualised {ex_res:+7.2%} "
            f"· retained {keep[tag]:.0%} (bar 70%) · rank-corr(QV, vol126) {rc:+.3f}")
    flush()

    # =====================================================================
    out("\n" + "=" * 100)
    out("SECTION 6 — DSR (PREREG §9-P7, §12; rule 7j)")
    out("=" * 100)
    from hlbot.backtest.deflated_sharpe import deflated_sharpe_ratio
    TRIAL_KEYS = ["A1_trailstop15", "A2_voltarget20", "A3_navSMA200", "B_fin_kept",
                  "C_index_monthend", "X1_bestA_x_ArmB", "X2_bestA_x_indexOverlay",
                  "B12 bank-only control book"]
    trial_sh = []
    for k in TRIAL_KEYS:
        r = CELLRET.get(k)
        if r is None:
            out(f"  [warn] declared trial missing from CELLRET: {k}")
            continue
        exx = ex_series(r, r_BM1, cut, end)
        trial_sh.append(float(exx.mean() / exx.std()) if len(exx) > 20 and exx.std() > 0 else 0.0)
    out(f"  trial pool = {len(trial_sh)} declared independent looks (nested parameter sweeps")
    out(f"  are NOT counted, rule 7j); daily excess-vs-BM1 Sharpes min {min(trial_sh):+.4f} "
        f"max {max(trial_sh):+.4f}")
    DSR = {}
    for k in ["A1_trailstop15", "A2_voltarget20", "A3_navSMA200", "B_fin_kept",
              "C_index_monthend"]:
        ex_k = list(ex_series(RET[k], r_BM1, cut, end).dropna())
        DSR[k] = {}
        for n in (8, 20, 29):
            d = deflated_sharpe_ratio(ex_k, trial_sh, n_trials=n)
            DSR[k][n] = d
        d20 = DSR[k][20]
        out(f"  {k:20s} SR_hat {d20.sr_hat:+.4f} sr0(n=20) {d20.sr0:+.4f} PSR {d20.psr_vs_zero:.3f}"
            f"  DSR n=8 {DSR[k][8].dsr:.3f} · **n=20 {d20.dsr:.3f}** · n=29 {DSR[k][29].dsr:.3f}")
    ctx = deflated_sharpe_ratio(
        list(ex_series(RET["A3_navSMA200"], RET["Z1c_pool_x_bestA"], cut, end).dropna()),
        trial_sh, n_trials=20)
    out(f"  [context, not the bar] best-A book vs the POOL under the same control, n=20: "
        f"DSR {ctx.dsr:.3f}")

    # =====================================================================
    out("\n" + "=" * 100)
    out("SECTION 7 — PASS-BAR (PREREG §9), scored mechanically on each Arm-A primary")
    out("=" * 100)
    mB_tr, mB_te = _met(EQ["BM1_index_hold"], s0, cut), _met(EQ["BM1_index_hold"], cut, end)
    mL1_full = _met(EQ["L1_composite"], s0, end)
    mL1_tr, mL1_te = _met(EQ["L1_composite"], s0, cut), _met(EQ["L1_composite"], cut, end)
    BAR = {}
    for k in ARM:
        m_tr, m_te = _met(EQ[k], s0, cut), _met(EQ[k], cut, end)
        m_full = _met(EQ[k], s0, end)
        ex_te = ex_series(RET[k], r_BM1, cut, end)
        strip_real = crash_strip(ex_te)
        mu_s, sd_s = NULLS[k]
        z = (strip_real - mu_s) / sd_s if sd_s else np.nan
        p = {}
        p["P1_test_money"] = bool(m_te["cagr"] >= mB_te["cagr"] + 0.02)
        p["P2_train_money"] = bool(m_tr["cagr"] >= mB_tr["cagr"] - 0.01)
        p["P3_dd_both_halves"] = bool(m_tr["maxdd"] >= mB_tr["maxdd"]
                                      and m_te["maxdd"] >= mB_te["maxdd"])
        p["P4_ex_2020_21"] = bool(strip_rows[k][2] > 0)
        p["P5_cost_x2"] = bool(SENS[f"S5 x2_70 {k[:2]}"]["test_cagr"] > mB_te["cagr"])
        p["P6_zstrip_ge_0"] = bool(np.isfinite(z) and z >= 0)
        p["P7_dsr_n20"] = bool(DSR[k][20].dsr > 0.95)
        p["P8_not_lowvol"] = bool(np.isfinite(keep["NONFIN"]) and keep["NONFIN"] >= 0.70)
        p["P9a_dd_saved_train"] = bool(m_tr["maxdd"] - mL1_tr["maxdd"] >= 0.10)
        p["P9b_cost_full"] = bool(m_full["cagr"] >= mL1_full["cagr"] - 0.02)
        p["P9"] = bool(p["P9a_dd_saved_train"] and p["P9b_cost_full"])
        BAR[k] = dict(P=p, z_strip=float(z),
                      train_cagr=m_tr["cagr"], test_cagr=m_te["cagr"], full_cagr=m_full["cagr"],
                      train_dd=m_tr["maxdd"], test_dd=m_te["maxdd"],
                      dd_saved_train=m_tr["maxdd"] - mL1_tr["maxdd"],
                      dd_saved_test=m_te["maxdd"] - mL1_te["maxdd"],
                      cost_full=m_full["cagr"] - mL1_full["cagr"],
                      ex2021=strip_rows[k][2], dsr20=DSR[k][20].dsr)
        out(f"\n  --- {k} ---")
        out(f"  P1 TEST  {m_te['cagr']:+.2%} vs BM1 {mB_te['cagr']:+.2%} +2.0pp        -> {p['P1_test_money']}")
        out(f"  P2 TRAIN {m_tr['cagr']:+.2%} vs BM1 {mB_tr['cagr']:+.2%} -1.0pp        -> {p['P2_train_money']}")
        out(f"  P3 maxDD TRAIN {m_tr['maxdd']:.1%} vs {mB_tr['maxdd']:.1%} · TEST {m_te['maxdd']:.1%} "
            f"vs {mB_te['maxdd']:.1%}  -> {p['P3_dd_both_halves']}")
        out(f"  P4 ex-2020&21 excess {strip_rows[k][2]:+.2%}                    -> {p['P4_ex_2020_21']}")
        out(f"  P5 x2_70 TEST {SENS[f'S5 x2_70 {k[:2]}']['test_cagr']:+.2%} vs BM1 {mB_te['cagr']:+.2%}"
            f"          -> {p['P5_cost_x2']}")
        out(f"  P6 crash-strip {strip_real:+.2%} vs matched null-strip {mu_s:+.2%} (sd {sd_s:.2%}) "
            f"z {z:+.2f}  -> {p['P6_zstrip_ge_0']}")
        out(f"  P7 DSR n=20 {DSR[k][20].dsr:.3f}                              -> {p['P7_dsr_n20']}")
        out(f"  P8 vol-residual retention {keep['NONFIN']:.0%}                  -> {p['P8_not_lowvol']}")
        out(f"  P9a TRAIN maxDD saved {100*BAR[k]['dd_saved_train']:+.1f}pp (bar +10.0pp)    -> {p['P9a_dd_saved_train']}")
        out(f"  P9b FULL cost {BAR[k]['cost_full']:+.2%}/yr vs L1 (bar -2.0pp)      -> {p['P9b_cost_full']}")
        out(f"      [context] TEST maxDD saved {100*BAR[k]['dd_saved_test']:+.1f}pp")

    passed_full = [k for k in ARM if all(BAR[k]["P"][x] for x in
                                         ("P1_test_money", "P2_train_money", "P3_dd_both_halves",
                                          "P4_ex_2020_21", "P5_cost_x2", "P6_zstrip_ge_0",
                                          "P7_dsr_n20", "P8_not_lowvol", "P9"))]
    p123 = {}
    for k in ("A1_trailstop15", "A2_voltarget20", "A3_navSMA200", "B_fin_kept",
              "C_index_monthend", "X1_bestA_x_ArmB", "X2_bestA_x_indexOverlay"):
        m_tr, m_te = _met(EQ[k], s0, cut), _met(EQ[k], cut, end)
        p123[k] = bool(m_te["cagr"] >= mB_te["cagr"] + 0.02
                       and m_tr["cagr"] >= mB_tr["cagr"] - 0.01
                       and m_tr["maxdd"] >= mB_tr["maxdd"] and m_te["maxdd"] >= mB_te["maxdd"])
    verdict = ("PROMISING" if passed_full
               else "PARKED" if any(p123.values()) else "KILL")
    out(f"\n  cells passing P1+P2+P3: {[k for k, v in p123.items() if v] or 'NONE'}")
    out(f"  Arm-A primaries passing the FULL bar P1..P9: {passed_full or 'NONE'}")
    out(f"\n  MECHANICAL VERDICT: {verdict}")

    # =====================================================================
    out("\n" + "=" * 100)
    out("SECTION 8 — CURRENT STATE at the last bar (the only forward-looking artifact)")
    out("=" * 100)
    last = cal[-1]
    out(f"  last session {last.date()}   VNINDEX {float(ixs.iloc[-1]):,.2f}  "
        f"SMA200 {float(ixs.rolling(200).mean().iloc[-1]):,.2f}")
    navl = float(nav.iloc[-1])
    for tag, ov in (("A1 trailing stop -15%", A1), ("A2 vol-target 20%", A2),
                    ("A3 NAV SMA200", A3), ("C index SMA200 month-end", ARMC)):
        pos = ov["pos"]
        fl = pos[pos.diff().fillna(0) != 0]
        since = fl.index[-1].date() if len(fl) else "never"
        out(f"  {tag:26s} exposure now {float(pos.iloc[-1]):.2f} since {since}")
    sma100 = nav.rolling(100, min_periods=100).mean()
    sma200n = nav.rolling(A3_WIN, min_periods=A3_WIN).mean()
    a1_buys = [t for t, d in A1["fills"] if d > 0]
    peak_now = float(nav.loc[a1_buys[-1]:].max()) if a1_buys else float(nav.cummax().iloc[-1])
    out(f"  shadow book NAV {navl:.3f} · running peak {peak_now:.3f} · drawdown "
        f"{navl/peak_now-1:+.2%} (A1 fires at -15% from the peak SINCE THE LAST BUY)")
    out(f"  NAV vs its own SMA100 {navl/float(sma100.iloc[-1])-1:+.2%} · vs SMA200 "
        f"{navl/float(sma200n.iloc[-1])-1:+.2%}")
    vol_now = float((r_nav.rolling(60, min_periods=40).std() * np.sqrt(ANN)).iloc[-1])
    out(f"  realised vol60 of the book {vol_now:.1%}/yr -> A2 exposure "
        f"{min(1.0, A2_TARGET/vol_now):.2f}")
    traded_rebals = [d for d in sorted(legs_L1) if d < cal[-1]]
    d_last = traded_rebals[-1]
    out(f"  book held from the {d_last.date()} rebalance ({len(legs_L1[d_last])} names): "
        + " ".join(sorted(legs_L1[d_last])))
    pool_now = [s for s in uni_q[max(uni_q)]
                if s in sB3.columns and bool(nonfin.at[last, s])
                and all(np.isfinite(x.at[last, s]) for x in (sB2, sB3, sB4))]
    if len(pool_now) >= MIN_POOL:
        r2 = sB2.loc[last, pool_now].rank(pct=True)
        r3 = sB3.loc[last, pool_now].rank(pct=True)
        r4 = (-sB4.loc[last, pool_now]).rank(pct=True)
        qnow = ((r2 + r3 + r4) / 3).sort_values(ascending=False)
        out(f"  composite re-scored at the LAST BAR (pool {len(pool_now)}), top 20:")
        out("    " + " ".join(qnow.index[:20]))
        pd.DataFrame(dict(symbol=qnow.index[:20], qv=qnow.values[:20],
                          gpoa=sB2.loc[last, qnow.index[:20]].values,
                          bm=sB3.loc[last, qnow.index[:20]].values,
                          accrual=sB4.loc[last, qnow.index[:20]].values)).to_csv(
            os.path.join(OUTDIR, "current_state.csv"), index=False)

    # =====================================================================
    df = pd.DataFrame(ROWS)
    df["kind"] = "money"
    sens_df = pd.DataFrame(list(SENS.values()))
    sens_df["kind"] = "sensitivity"
    bar_df = pd.DataFrame([dict(cell=k, kind="bar", **{x: v for x, v in BAR[k]["P"].items()},
                                z_strip=BAR[k]["z_strip"], dsr20=BAR[k]["dsr20"],
                                train_cagr=BAR[k]["train_cagr"], test_cagr=BAR[k]["test_cagr"],
                                train_dd=BAR[k]["train_dd"], test_dd=BAR[k]["test_dd"],
                                dd_saved_train=BAR[k]["dd_saved_train"],
                                dd_saved_test=BAR[k]["dd_saved_test"],
                                cost_full=BAR[k]["cost_full"], ex2021=BAR[k]["ex2021"])
                           for k in ARM])
    pd.concat([df, sens_df, bar_df], ignore_index=True).to_csv(
        os.path.join(OUTDIR, "results.csv"), index=False)
    with open(os.path.join(OUTDIR, "verdict.json"), "w") as fh:
        json.dump(dict(
            verdict=verdict, best_arm_A=BEST, passed_full_bar=passed_full,
            passed_P1P2P3={k: bool(v) for k, v in p123.items()},
            bar={k: dict(P=BAR[k]["P"], z_strip=BAR[k]["z_strip"],
                         dsr={str(n): float(DSR[k][n].dsr) for n in (8, 20, 29)},
                         train_cagr=BAR[k]["train_cagr"], test_cagr=BAR[k]["test_cagr"],
                         full_cagr=BAR[k]["full_cagr"],
                         train_dd=BAR[k]["train_dd"], test_dd=BAR[k]["test_dd"],
                         dd_saved_train=BAR[k]["dd_saved_train"],
                         dd_saved_test=BAR[k]["dd_saved_test"],
                         cost_full=BAR[k]["cost_full"], ex_2020_21=BAR[k]["ex2021"])
                 for k in ARM},
            keep_frac={k: float(v) for k, v in keep.items()},
            crash_strip_z_other=ZOTHER,
            armC_offset_band=dict(
                primary=float(c_rows[0]["test_sharpe"]),
                band=[float(min(band)), float(max(band))],
                inside=bool(min(band) <= c_rows[0]["test_sharpe"] <= max(band))),
        ), fh, indent=2)
    out(f"\nDONE in {time.time() - t0:.0f}s")
    flush()


if __name__ == "__main__":
    main()
