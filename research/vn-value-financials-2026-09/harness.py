"""TEST runner for `vn-value-financials-2026-09`. PREREG.md is frozen; this executes it.

    .venv/bin/python research/vn-value-financials-2026-09/harness.py <scratch> [gate|all]

`gate` computes NO signal->return number and may be run freely.

Everything statistical is imported from the campaigns this one must be comparable to:
simulator / frictions / PIT universe / split from `opus5-sweep-2026-08/vn-factors`; the panel
builder, the null / crash-strip / oracle machinery from `vn-graveyard-transfer-2026-09`; the
B/M formula and its PIT clock from `vn-flow-fundamental-2026-09`. Only the financial-sector
pool, the three value signals, the sector-vs-selection decomposition and the scoring are new.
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
for p in (HERE, VNF, GY, FF):
    sys.path.insert(0, p)

import gy_factors as gy                                              # noqa: E402
import vn_factors as vf                                              # noqa: E402
import vn_store                                                      # noqa: E402
import vnff_data as vd                                               # noqa: E402
import vnff_signals as vs                                            # noqa: E402
import vvf_data as vv                                                # noqa: E402
from run_factors import Study                                        # noqa: E402
from vn_sim import ANN, Frictions, metrics, simulate, yearly_full     # noqa: E402

PREREG_SHA = "0c754c7b3a73e97c9bd32d9a3655f7d992f64c1f6a1581fa50293cafcf9623d8"

# --- frozen cost bracket (PREREG §6) ---------------------------------------
FR = {
    "cheap25": Frictions(lag=1, min_hold=2, limits=True, cost_buy=0.0010, cost_sell=0.0015),
    "base35":  Frictions(lag=1, min_hold=2, limits=True, cost_buy=0.00125, cost_sell=0.00225),
    "exp50":   Frictions(lag=1, min_hold=2, limits=True, cost_buy=0.0020, cost_sell=0.0030),
    "x2_70":   Frictions(lag=1, min_hold=2, limits=True, cost_buy=0.0025, cost_sell=0.0045),
}
PRIMARY = "base35"
COST = {k: (v.cost_buy, v.cost_sell) for k, v in FR.items()}

TOP_N = 150                 # PREREG §4a
MIN_POOL = 12               # PREREG §4b  (liquidity arm: 20)
MIN_POOL_LIQ = 20
TERCILE = 3
K_FLOOR = 4
N_NULL_SEEDS = int(os.environ.get("VVF_SEEDS", 200))
STRIP_K = 20
DIV_YIELD = 0.015
SPLIT_CUT = pd.Timestamp("2019-10-17")
SPLIT_END = pd.Timestamp("2026-08-28")
TRAIN_FLOOR = pd.Timestamp("2013-01-01")
WINDOW_MAX = pd.Timestamp("2013-07-01")     # asserted: book starts on or before this
MIN_SYMBOL_DIRS, MIN_PANEL_SYMBOLS, MIN_SESSIONS, MIN_FIN_DIRS = 1400, 1500, 5500, 1350
ADV_FLOOR = 5e9                              # capacity arm, VND
OUTDIR = os.environ.get("VVF_OUT", HERE)

OUT: list[str] = []
ROWS: list[dict] = []


def out(msg: str = "") -> None:
    print(msg, flush=True)
    OUT.append(msg)


def flush() -> None:
    with open(os.path.join(OUTDIR, "out_run.txt"), "w") as fh:
        fh.write("\n".join(OUT) + "\n")


# ===========================================================================
# metric helpers — same semantics as the lineage campaigns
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
    return base * float(s.iloc[-1] / s.iloc[0]) if len(s) >= 20 else float("nan")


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


def cagr_ex(eq: pd.Series, bench: pd.Series, a, b) -> float:
    return _met(eq, a, b)["cagr"] - _met(bench, a, b)["cagr"]


def to_equity(ret: pd.Series, win: pd.DatetimeIndex, base_date) -> pd.Series:
    r = ret.reindex(win).fillna(0.0)
    eq = (1.0 + r).cumprod()
    if base_date in eq.index:
        return eq
    return pd.concat([pd.Series([1.0], index=[base_date]), eq])


def drop_years(ex: pd.Series, years) -> pd.Series:
    return ex[~ex.index.year.isin(list(years))]


# ===========================================================================
# 0. DATA GATE (PREREG §3a-bis)
# ===========================================================================
def data_gate(panel: dict, pool_first: int) -> tuple[bool, list]:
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
    ix = panel["index"]
    checks.append(("VNINDEX bars", len(ix), ">= 5000", len(ix) >= 5000))
    checks.append(("VNINDEX first bar", str(ix.index[0].date()), "<= 2004-12-31 (2026-09-05 repair)",
                   ix.index[0] <= pd.Timestamp("2004-12-31")))
    checks.append(("VNINDEX last bar", str(ix.index[-1].date()), "== 2026-08-28",
                   ix.index[-1] == SPLIT_END))
    checks.append(("financials in pool, 1st 2013 rebal", pool_first, ">= 12", pool_first >= 12))
    avail = panel["close"].notna()
    n = int(avail.sum().sum())
    filled = int((avail & ~panel["traded"]).sum().sum()) / max(n, 1)
    checks.append(("filled share", f"{filled:.1%}", "in [15%, 25%]", 0.15 <= filled <= 0.25))
    lu = int(panel["lim_up"].sum().sum()) / max(n, 1)
    ld = int(panel["lim_dn"].sum().sum()) / max(n, 1)
    checks.append(("lock UP / DOWN", f"{lu:.2%} / {ld:.2%}", "both in [1%, 2%]",
                   0.01 <= lu <= 0.02 and 0.01 <= ld <= 0.02))
    return all(c[3] for c in checks), checks


# ===========================================================================
# pool / legs
# ===========================================================================
def q_rebal_dates(cal: pd.DatetimeIndex) -> list[pd.Timestamp]:
    s = pd.Series(cal, index=cal)
    return [pd.Timestamp(x) for x in s.groupby([cal.year, cal.quarter]).last().tolist()]


def m_rebal_dates(cal: pd.DatetimeIndex) -> list[pd.Timestamp]:
    s = pd.Series(cal, index=cal)
    return [pd.Timestamp(x) for x in s.groupby([cal.year, cal.month]).last().tolist()]


def h_rebal_dates(cal: pd.DatetimeIndex) -> list[pd.Timestamp]:
    q = q_rebal_dates(cal)
    return [d for d in q if d.quarter in (2, 4)]


def make_pool(uni: dict, isfin: pd.DataFrame, bm: pd.DataFrame, min_pool: int,
              start=TRAIN_FLOOR, exclude: set | None = None) -> dict:
    ex = exclude or set()
    p = {}
    for d, nm in uni.items():
        if d < start:
            continue
        keep = [s for s in nm if s not in ex and s in isfin.columns and bool(isfin.at[d, s])
                and s in bm.columns and np.isfinite(bm.at[d, s]) and bm.at[d, s] > 0]
        if len(keep) >= min_pool:
            p[d] = keep
    return p


def k_of_pool(pool: dict, q: int = TERCILE, floor: int = K_FLOOR) -> dict:
    return {d: max(int(round(len(v) / q)), floor) for d, v in pool.items()}


def topk_legs(sig: pd.DataFrame, pool: dict, k_of: dict, long_high: bool = True):
    """PREREG §4b/§5: top-k_d of the pool by `sig`; k_d fixed by POOL size, not by how many
    names have a finite signal (so every signal and the null hold the same count)."""
    longs, shorts, short_cnt = {}, {}, 0
    for d, names in pool.items():
        s = sig.loc[d, names].dropna()
        if len(s) < 4:
            continue
        k = min(k_of[d], len(s))
        if k < k_of[d]:
            short_cnt += 1
        o = s.sort_values(ascending=not long_high)
        longs[d] = list(o.index[:k])
        shorts[d] = list(o.index[-k:])
    return longs, shorts, short_cnt


# ===========================================================================
def main() -> None:
    scratch = sys.argv[1]
    section = sys.argv[2] if len(sys.argv) > 2 else "all"
    t0 = time.time()
    out("#" * 100)
    out("# vn-value-financials-2026-09 — TEST RUN (single execution)")
    out(f"# PREREG frozen sha256 {PREREG_SHA}")
    out(f"# started {pd.Timestamp.utcnow().isoformat()}  section={section}  seeds={N_NULL_SEEDS}")
    out("#" * 100)

    vv.build_panel(scratch)                       # ensures the clipped panel.pkl exists
    st = Study(scratch)
    cal, cols = st.cal, st.p["close"].columns
    qd = q_rebal_dates(cal)
    elig = st.elig(vf.HIST_MOM)
    uni_q = vf.universe_at(elig, st.medturn, qd, top_n=TOP_N)
    uni_q100 = vf.universe_at(elig, st.medturn, qd, top_n=100)
    uni_q200 = vf.universe_at(elig, st.medturn, qd, top_n=200)
    uni_m = vf.universe_at(elig, st.medturn, m_rebal_dates(cal), top_n=TOP_N)
    uni_h = vf.universe_at(elig, st.medturn, h_rebal_dates(cal), top_n=TOP_N)

    names = sorted({s for v in uni_q.values() for s in v}
                   | {s for v in uni_q200.values() for s in v}
                   | {s for v in uni_m.values() for s in v})
    fu = vd.load_fundamentals(cal, names)
    ex_ = vv.load_sector_and_bankitems(cal, names)
    isfin, isbank = ex_["is_fin"], ex_["is_bank"]
    bm = vs.sig_bm(st.p, fu)

    pool = make_pool(uni_q, isfin, bm, MIN_POOL)
    ok, checks = data_gate(st.p, len(pool[min(pool)]) if pool else 0)
    out("=" * 100)
    out("SECTION 0 — DATA GATE (PREREG §3a-bis)")
    out("=" * 100)
    for nm, val, want, okk in checks:
        out(f"  [{'OK ' if okk else 'FAIL'}] {nm:34s} {str(val):>18s}   want {want}")
    if not ok:
        out("\nDATA GATE FAILED — TEST not run.")
        flush()
        return

    # ---- pools -----------------------------------------------------------
    pool_liq = make_pool(uni_q, isfin, bm, MIN_POOL_LIQ)
    pool_100 = make_pool(uni_q100, isfin, bm, MIN_POOL)
    pool_200 = make_pool(uni_q200, isfin, bm, MIN_POOL)
    pool_15 = make_pool(uni_q, isfin, bm, 15)
    pool_m = make_pool(uni_m, isfin, bm, MIN_POOL)
    pool_h = make_pool(uni_h, isfin, bm, MIN_POOL)
    k_of = k_of_pool(pool)

    n_all_q = len([d for d in uni_q if d >= TRAIN_FLOOR])
    n_cand = len([d for d in qd if d >= TRAIN_FLOOR])
    sz = pd.Series({d: len(v) for d, v in pool.items()})
    tr_q = [d for d in qd if TRAIN_FLOOR <= d <= SPLIT_CUT]
    te_q = [d for d in qd if d > SPLIT_CUT]
    kept_tr = len([d for d in pool if d <= SPLIT_CUT])
    kept_te = len([d for d in pool if d > SPLIT_CUT])

    out("\n" + "=" * 100)
    out("SECTION 1 — panel, pool, split, window (no signal->return number in this section)")
    out("=" * 100)
    c = st.p["close"]
    dead = [s for s in c.columns if c[s].last_valid_index() is not None
            and c[s].last_valid_index() < c.index[-1] - pd.Timedelta(days=30)]
    out(f"panel {c.shape[1]} VN equities · {c.shape[0]} sessions {c.index[0].date()}.."
        f"{c.index[-1].date()} · series ending early {len(dead)} ({len(dead)/c.shape[1]:.0%}) "
        f"· index-only sessions dropped at CAL_END = 2")
    out(f"quarterly PIT top-{TOP_N} universes 2013+: {n_all_q} of {n_cand} quarter-ends "
        f"({n_cand-n_all_q} have < 50 eligible names market-wide)")
    out(f"POOL (financials, B/M>0, min {MIN_POOL}): {len(pool)} rebalances "
        f"{min(pool).date()}..{max(pool).date()}, median size {int(sz.median())} "
        f"[min {int(sz.min())}, max {int(sz.max())}]")
    out(f"  kept TRAIN {kept_tr}/{len(tr_q)} ({kept_tr/len(tr_q):.0%})  ·  "
        f"TEST {kept_te}/{len(te_q)} ({kept_te/len(te_q):.0%})  ·  "
        f"skipped overall {(n_cand-len(pool))/n_cand:.0%}  "
        f"(> 25% in a half => INCONCLUSIVE-POWER for that arm)")
    kk = pd.Series(k_of)
    out(f"  tercile size k_d = max(round(|P_d|/3), 4): median {int(kk.median())} "
        f"[min {int(kk.min())}, max {int(kk.max())}]  ·  TRAIN median "
        f"{int(kk[kk.index <= SPLIT_CUT].median())} · TEST median "
        f"{int(kk[kk.index > SPLIT_CUT].median())}")
    szl = pd.Series({d: len(v) for d, v in pool_liq.items()})
    out(f"  LIQUIDITY ARM (min {MIN_POOL_LIQ}): {len(pool_liq)} rebalances, TRAIN "
        f"{len([d for d in pool_liq if d <= SPLIT_CUT])}/{len(tr_q)}, TEST "
        f"{len([d for d in pool_liq if d > SPLIT_CUT])}/{len(te_q)}, median size "
        f"{int(szl.median()) if len(szl) else 0}")
    out("\n  per-quarter pool size |P_d| (financials in the PIT top-150 with B/M > 0):")
    line = "   "
    for d, v in sz.items():
        line += f" {str(d.date())[:7]}:{v:>2d}"
        if len(line) > 150:
            out(line)
            line = "   "
    if line.strip():
        out(line)
    # sub-sector mix
    out("\n  sub-sector mix of the pool by year (bank / broker / insurer):")
    for y in range(2013, 2027):
        ds = [d for d in pool if d.year == y]
        if not ds:
            continue
        b = np.mean([sum(1 for s in pool[d] if bool(ex_["is_bank"].at[d, s])) for d in ds])
        k = np.mean([sum(1 for s in pool[d] if bool(ex_["is_broker"].at[d, s])) for d in ds])
        i = np.mean([sum(1 for s in pool[d] if bool(ex_["is_insurer"].at[d, s])) for d in ds])
        out(f"    {y}: {b:4.1f} / {k:4.1f} / {i:4.1f}")

    if section == "gate":
        flush()
        out(f"\nGATE-ONLY DONE in {time.time()-t0:.0f}s")
        flush()
        return

    # =====================================================================
    # SIGNALS (PREREG §5)
    # =====================================================================
    roe = ex_["roe_ttm"].reindex(columns=cols)
    prov_toi = (ex_["prov_ttm"] / ex_["toi_ttm"].replace(0.0, np.nan)).reindex(columns=cols)
    mcap = vs.mcap_frame(st.p, fu)
    logmcap = np.log(mcap.where(mcap > 0))
    mom126 = vs.ctl_mom_mid(st.p, 126)
    mom20 = vs.ctl_mom_fast(st.p, 20)
    mom252 = vs.ctl_mom(st.p, 252, 21)
    vol126 = vs.ctl_lowvol(st.p, 126)
    soe_row = np.where(np.isin(np.array(cols), list(vv.SOE_FIN)), 1.0, 0.0)
    soe = pd.DataFrame(np.tile(soe_row, (len(cal), 1)), index=cal, columns=cols)

    V1 = bm.reindex(columns=cols)
    V2 = vs.residualize(V1, [roe], pool)
    # V3: percentile rank of bm WITHIN sub-sector (groups < 4 members merged into OTHER-FIN)
    V3 = pd.DataFrame(np.nan, index=V1.index, columns=V1.columns)
    for d, nmz in pool.items():
        grp = {}
        for s in nmz:
            g = ("BANK" if bool(ex_["is_bank"].at[d, s]) else
                 "BROKER" if bool(ex_["is_broker"].at[d, s]) else
                 "INSURER" if bool(ex_["is_insurer"].at[d, s]) else "OTHER")
            grp.setdefault(g, []).append(s)
        small = [s for g, v in grp.items() if len(v) < 4 for s in v]
        big = {g: v for g, v in grp.items() if len(v) >= 4}
        if small:
            big["OTHER-FIN"] = small
        for g, v in big.items():
            s = V1.loc[d, v].dropna()
            if len(s) < 2:
                continue
            V3.loc[d, s.index] = (s.rank() - 0.5) / len(s)

    SIG = {"V1_bm": (V1, True), "V2_bm_resid_roe": (V2, True), "V3_bm_within_subsector": (V3, True)}

    # =====================================================================
    # BOOKS + BENCHMARKS
    # =====================================================================
    def run_targets(tgt, fr_key=PRIMARY, lag=None, cost=None):
        base = FR[fr_key]
        cb, cs = cost if cost else (base.cost_buy, base.cost_sell)
        fr = Frictions(lag=base.lag if lag is None else lag, min_hold=2, limits=True,
                       cost_buy=cb, cost_sell=cs)
        return st.run(tgt, fr)

    legs = {}
    for nm, (sg, hi) in SIG.items():
        lo_, sh_, nshort = topk_legs(sg, pool, k_of, long_high=hi)
        legs[nm] = lo_
        legs[nm + "|mirror"] = sh_
        if nshort:
            out(f"[note] {nm}: {nshort} rebalances had fewer finite signal values than k_d")

    res_book = {k: run_targets(v) for k, v in legs.items()}
    res_BMF = run_targets(vf.ew_universe_targets(pool))
    eq_BMF = res_BMF["equity"]
    eq_book = {k: v["equity"] for k, v in res_book.items()}

    eqP = eq_book["V1_bm"]
    W_START = eqP.index[1]
    base_date = eqP.index[0]
    assert W_START <= WINDOW_MAX, f"window drift: book starts {W_START.date()} > 2013-07-01"
    W = cal[(cal >= W_START) & (cal <= SPLIT_END)]
    a0, cut, end = W[0], SPLIT_CUT, SPLIT_END
    TR = (a0, cut)
    TE = (cut, end)
    out(f"\ncommon evaluation window {a0.date()}..{end.date()} ({len(W)} sessions)  "
        f"TRAIN {(cut-a0).days/365.25:.1f} yr · TEST {(end-cut).days/365.25:.1f} yr  [asserted]")

    cb, cs = COST[PRIMARY]

    def ret_of(eq):
        return eq.pct_change().reindex(W).fillna(0.0)

    def with_entry(r, w=None, cst=None):
        w = W if w is None else w
        r2 = r.reindex(w).fillna(0.0).copy()
        r2.iloc[0] -= (cb if cst is None else cst)
        return r2

    RET = {k: ret_of(v) for k, v in eq_book.items()}
    RET["BM_F_pool"] = ret_of(eq_BMF)
    ixs = st.p["index"].astype(float)
    RET["BM_I_index"] = with_entry(ixs.pct_change() + DIV_YIELD / ANN)
    EQ = {k: to_equity(v, W, base_date) for k, v in RET.items()}

    # BM-L1: PIT VNFINLEAD EW basket
    snap = pd.read_csv(os.path.join(vn_store.STORE, "_meta",
                                    "index_membership_snapshots.csv"))
    snap = snap[snap["index"] == "VNFINLEAD"].copy()
    snap["eff"] = pd.to_datetime(snap["effective_date"], errors="coerce")
    n_bad = int(snap["eff"].isna().sum())
    snap = snap.dropna(subset=["eff"])
    sdates = sorted(snap["eff"].unique())
    finlead = {}
    for d in sorted(pool):
        prior = [x for x in sdates if x <= d]
        if not prior:
            continue
        mem = [s for s in snap.loc[snap["eff"] == prior[-1], "symbol"].tolist() if s in cols]
        if len(mem) >= 8:
            finlead[d] = mem
    eq_L1 = run_targets(finlead)["equity"] if finlead else pd.Series(dtype=float)
    # BM-L2: FUESSVFL hold
    fue = vn_store.read_symbol(vn_store.STORE, "FUESSVFL")
    eq_L2 = pd.Series(dtype=float)
    if fue is not None and not fue.empty:
        fue = fue[fue["volume"].fillna(0) > 0]
        px = (fue["close"].astype(float) * vn_store.SCALE_TO_VND).reindex(cal).ffill(limit=10)
        px = px.dropna()
        w2 = W[W >= px.index[0]]
        if len(w2) > 260:
            eq_L2 = to_equity(with_entry(px.pct_change(), w2), w2, w2[0])

    # =====================================================================
    out("\n" + "=" * 100)
    out("SECTION 2 — NULL N1 (rule 7g/7k): 200 random books drawn from the SAME pool on the")
    out("            SAME dates with the SAME count — turnover-matched by construction")
    out("=" * 100)
    null_ex = {"train": [], "test": []}
    null_strip = {"train": [], "test": []}
    null_cagr_te, null_turn = [], []
    r_BMF = RET["BM_F_pool"]
    for seed in range(N_NULL_SEEDS):
        rng = np.random.default_rng(seed)
        tgt = {d: list(rng.choice(v, size=k_of[d], replace=False)) for d, v in pool.items()}
        rr = run_targets(tgt)
        eqn = rr["equity"]
        rn = ret_of(eqn)
        null_turn.append(rr["turnover_ann"])
        null_cagr_te.append(_met(to_equity(rn, W, base_date), *TE)["cagr"])
        for lbl, (a, b) in (("train", TR), ("test", TE)):
            e = ex_series(rn, r_BMF, a, b)
            null_ex[lbl].append(ann_mean(e))
            null_strip[lbl].append(crash_strip(e))
    NULL = {f"{k}_mu": float(np.nanmean(v)) for k, v in null_ex.items()}
    NULL.update({f"{k}_sd": float(np.nanstd(v, ddof=1)) for k, v in null_ex.items()})
    NULL.update({f"strip_{k}_mu": float(np.nanmean(v)) for k, v in null_strip.items()})
    NULL.update({f"strip_{k}_sd": float(np.nanstd(v, ddof=1)) for k, v in null_strip.items()})
    out(f"  N1 excess vs BM-F   TRAIN {NULL['train_mu']:+7.3%} (sd {NULL['train_sd']:.3%})   "
        f"TEST {NULL['test_mu']:+7.3%} (sd {NULL['test_sd']:.3%})")
    out(f"  N1 crash-stripped   TRAIN {NULL['strip_train_mu']:+7.3%} "
        f"(sd {NULL['strip_train_sd']:.3%})   TEST {NULL['strip_test_mu']:+7.3%} "
        f"(sd {NULL['strip_test_sd']:.3%})")
    out(f"  N1 turnover {np.mean(null_turn):.2f}x/yr  vs  book V1 "
        f"{res_book['V1_bm']['turnover_ann']:.2f}x/yr  vs  BM-F "
        f"{res_BMF['turnover_ann']:.2f}x/yr   (rule 7k: matched by construction)")
    out(f"  N1 TEST CAGR distribution: mean {np.mean(null_cagr_te):+.2%}, "
        f"p05 {np.percentile(null_cagr_te,5):+.2%}, p95 {np.percentile(null_cagr_te,95):+.2%}")
    out("  (rule 7g: a stripped book is read against a STRIPPED null, never against 0)")

    # =====================================================================
    out("\n" + "=" * 100)
    out("SECTION 3 — THE MONEY TABLE (rule 7h — 100 trieu VND, net of every friction)")
    out("=" * 100)
    order = ["V1_bm", "V2_bm_resid_roe", "V3_bm_within_subsector",
             "V1_bm|mirror", "V2_bm_resid_roe|mirror", "V3_bm_within_subsector|mirror",
             "BM_F_pool", "BM_I_index"]
    hdr = (f"  {'cell':30s} {'TRAIN CAGR':>11s} {'DD':>8s} {'TEST CAGR':>11s} {'DD':>8s} "
           f"{'Sharpe TE':>9s} {'100tr TRAIN':>12s} {'100tr TEST':>12s} {'100tr FULL':>12s}")
    out(hdr)
    MET = {}
    for k in order:
        e = EQ[k]
        mt, me, mf = _met(e, *TR), _met(e, *TE), _met(e, a0, end)
        MET[k] = dict(train=mt, test=me, full=mf)
        out(f"  {k:30s} {mt['cagr']:+10.2%} {mt['maxdd']:+8.1%} {me['cagr']:+10.2%} "
            f"{me['maxdd']:+8.1%} {me['sharpe']:+9.2f} {money(e,*TR):>12,.0f} "
            f"{money(e,*TE):>12,.0f} {money(e,a0,end):>12,.0f}")
    if len(eq_L1):
        wL = W[W >= eq_L1.index[1]]
        eL1 = to_equity(ret_of(eq_L1).reindex(wL), wL, wL[0])
        EQ["BM_L1_VNFINLEAD_EW"] = eL1
        RET["BM_L1_VNFINLEAD_EW"] = ret_of(eq_L1)
        m = _met(eL1, wL[0], end)
        out(f"  {'BM_L1_VNFINLEAD_EW (PIT)':30s} {'—':>10s} {'—':>8s} {m['cagr']:+10.2%} "
            f"{m['maxdd']:+8.1%} {m['sharpe']:+9.2f} {'—':>12s} "
            f"{money(eL1, wL[0], end):>12,.0f} {'—':>12s}   [from {wL[0].date()}]")
    if len(eq_L2):
        EQ["BM_L2_FUESSVFL"] = eq_L2
        RET["BM_L2_FUESSVFL"] = eq_L2.pct_change().reindex(W)
        m = _met(eq_L2, eq_L2.index[0], end)
        out(f"  {'BM_L2_FUESSVFL (ETF)':30s} {'—':>10s} {'—':>8s} {m['cagr']:+10.2%} "
            f"{m['maxdd']:+8.1%} {m['sharpe']:+9.2f} {'—':>12s} "
            f"{money(eq_L2, eq_L2.index[0], end):>12,.0f} {'—':>12s}   "
            f"[from {eq_L2.index[0].date()}]")
    out(f"  VNFINLEAD snapshots used: {len(sdates)} ({n_bad} with an unparseable "
        f"effective_date dropped)")
    flush()

    # =====================================================================
    out("\n" + "=" * 100)
    out("SECTION 4 — SECTOR vs SELECTION (PREREG §8) — the centrepiece")
    out("=" * 100)
    out("  book - BM_I  =  (BM_F - BM_I)   +   (book - BM_F)")
    out("     total          SECTOR BET        SELECTION")
    DEC = {}
    for k in ("V1_bm", "V2_bm_resid_roe", "V3_bm_within_subsector"):
        DEC[k] = {}
        out(f"\n  {k}")
        for lbl, (a, b) in (("TRAIN", TR), ("TEST", TE)):
            tot = ann_mean(ex_series(RET[k], RET["BM_I_index"], a, b))
            sec = ann_mean(ex_series(RET["BM_F_pool"], RET["BM_I_index"], a, b))
            sel = ann_mean(ex_series(RET[k], RET["BM_F_pool"], a, b))
            ctot = cagr_ex(EQ[k], EQ["BM_I_index"], a, b)
            csec = cagr_ex(EQ["BM_F_pool"], EQ["BM_I_index"], a, b)
            csel = cagr_ex(EQ[k], EQ["BM_F_pool"], a, b)
            share = sel / tot if abs(tot) > 1e-9 else np.nan
            DEC[k][lbl] = dict(total=tot, sector=sec, selection=sel,
                               cagr_total=ctot, cagr_sector=csec, cagr_selection=csel)
            out(f"    {lbl:5s} ann-mean daily: total {tot:+7.2%} = sector {sec:+7.2%} + "
                f"selection {sel:+7.2%}   (selection share {share:+6.0%})")
            out(f"          CAGR difference: total {ctot:+7.2%} = sector {csec:+7.2%} + "
                f"selection {csel:+7.2%}")
    flush()

    # =====================================================================
    out("\n" + "=" * 100)
    out("SECTION 5 — BAR-A (information inside the sector) — PREREG §9")
    out("=" * 100)
    # --- A2 residualisation ---------------------------------------------
    CTRL = {"logmcap": logmcap, "mom126": mom126, "mom20": mom20, "vol126": vol126,
            "roe": roe, "prov_toi": prov_toi, "soe": soe}

    def median_fill(fr: pd.DataFrame, pl: dict) -> pd.DataFrame:
        o = fr.copy()
        for d, nmz in pl.items():
            row = o.loc[d, nmz]
            if row.notna().sum() >= 3:
                o.loc[d, nmz] = row.fillna(row.median())
        return o

    CTRLF = {k: (median_fill(v, pool) if k in ("prov_toi", "roe") else v)
             for k, v in CTRL.items()}

    def excess_test(rr: pd.Series) -> float:
        return ann_mean(ex_series(rr, RET["BM_F_pool"], *TE))

    raw_te = excess_test(RET["V1_bm"])
    raw_tr = ann_mean(ex_series(RET["V1_bm"], RET["BM_F_pool"], *TR))
    RESID = {}
    out("  B-3 residualisation of V1 = rank-OLS residual of rank(bm) on rank(control) in-pool")
    out(f"      raw V1 excess vs BM-F: TRAIN {raw_tr:+.2%} · TEST {raw_te:+.2%}")
    for cn, cf in CTRLF.items():
        rsig = vs.residualize(V1, [cf], pool)
        lo_, _, _ = topk_legs(rsig, pool, k_of, True)
        rr = ret_of(run_targets(lo_)["equity"])
        e = excess_test(rr)
        RESID[cn] = e
        out(f"      - {cn:10s} TEST excess {e:+7.2%}   keeps "
            f"{(e/raw_te if abs(raw_te)>1e-9 else np.nan):>6.0%}")
    rsig_j = vs.residualize(V1, list(CTRLF.values()), pool)
    lo_j, _, _ = topk_legs(rsig_j, pool, k_of, True)
    r_joint = ret_of(run_targets(lo_j)["equity"])
    e_joint = excess_test(r_joint)
    e_joint_tr = ann_mean(ex_series(r_joint, RET["BM_F_pool"], *TR))
    keep_frac = e_joint / raw_te if abs(raw_te) > 1e-9 else np.nan
    RESID["JOINT"] = e_joint
    out(f"      = JOINT (all 7) TEST excess {e_joint:+.2%} (TRAIN {e_joint_tr:+.2%})  "
        f"keeps {keep_frac:.0%}   [A2 bar: >= 50%]")

    # --- A3 G2(g) price baselines ---------------------------------------
    out("\n  B-4 / A3 G2(g) PRICE-ONLY baselines, matched count, same pool and dates")
    PRICE = {"mom20": (mom20, True), "mom126": (mom126, True),
             "mom252_21": (mom252, True), "lowvol126": (vol126, False)}
    G2 = {}
    for pn, (pf, hi) in PRICE.items():
        lo_, _, _ = topk_legs(pf, pool, k_of, long_high=hi)
        rr = ret_of(run_targets(lo_)["equity"])
        e = excess_test(rr)
        G2[pn] = dict(excess=e, ratio=(e / raw_te if abs(raw_te) > 1e-9 else np.nan))
        out(f"      - {pn:10s} TEST excess vs BM-F {e:+7.2%}   reproduces "
            f"{G2[pn]['ratio']:>7.0%} of V1")
    g2_max = max((v["ratio"] for v in G2.values() if np.isfinite(v["ratio"])), default=np.nan)
    out(f"      G2(g) = max ratio {g2_max:.0%}   [A3 bar: < 70%]")

    # --- A4 crash strip --------------------------------------------------
    ex_te = ex_series(RET["V1_bm"], RET["BM_F_pool"], *TE)
    strip_real = crash_strip(ex_te)
    z_strip = ((strip_real - NULL["strip_test_mu"]) / NULL["strip_test_sd"]
               if NULL["strip_test_sd"] else np.nan)
    z_test = ((raw_te - NULL["test_mu"]) / NULL["test_sd"]) if NULL["test_sd"] else np.nan
    z_train = ((raw_tr - NULL["train_mu"]) / NULL["train_sd"]) if NULL["train_sd"] else np.nan
    dead = abs(raw_tr - NULL["train_mu"]) < NULL["train_sd"]
    A = dict(
        A1=bool(z_test >= 2.0 and raw_tr > NULL["train_mu"] and not dead),
        A2=bool(np.isfinite(keep_frac) and raw_te > 0 and keep_frac >= 0.50),
        A3=bool(np.isfinite(g2_max) and raw_te > 0 and g2_max < 0.70),
        A4=bool(np.isfinite(z_strip) and z_strip >= 0.0),
    )
    out(f"\n  A1  TRAIN excess {raw_tr:+.2%} vs N1 {NULL['train_mu']:+.2%} -> z {z_train:+.2f}"
        f"  (dead zone |dz| < 1 sd: {'INSIDE' if dead else 'outside'})")
    out(f"      TEST  excess {raw_te:+.2%} vs N1 {NULL['test_mu']:+.2%} -> z {z_test:+.2f}"
        f"   [bar z >= 2.0 AND TRAIN outside dead zone]                    -> {A['A1']}")
    out(f"  A2  joint-residual retention {keep_frac:>6.0%}"
        f"                                             [bar >= 50%]  -> {A['A2']}")
    out(f"  A3  G2(g) best price book reproduces {g2_max:>6.0%}"
        f"                                  [bar < 70%]   -> {A['A3']}")
    out(f"  A4  crash-strip {strip_real:+.2%} vs matched null-strip {NULL['strip_test_mu']:+.2%}"
        f" (sd {NULL['strip_test_sd']:.2%}) -> z {z_strip:+.2f} [bar >= 0] -> {A['A4']}")
    out(f"  ==> BAR-A {sum(A.values())}/4")

    # --- the same criteria on every declared look (mechanism evidence; V2/V3 and the
    #     mirrors can LOWER the verdict, never raise it — PREREG §9) ---------------
    out("\n  BAR-A criteria on all six declared looks (V1 decides; the rest is mechanism):")
    out(f"    {'look':26s} {'TRAIN ex':>9s} {'z':>6s} {'dead':>5s} {'TEST ex':>9s} "
        f"{'z':>6s} {'strip z':>8s} {'A2 keep':>8s} {'A3 G2g':>7s}")
    ALOOK = {}
    for k in ("V1_bm", "V2_bm_resid_roe", "V3_bm_within_subsector",
              "V1_bm|mirror", "V2_bm_resid_roe|mirror", "V3_bm_within_subsector|mirror"):
        etr = ann_mean(ex_series(RET[k], RET["BM_F_pool"], *TR))
        ete = ann_mean(ex_series(RET[k], RET["BM_F_pool"], *TE))
        ztr = (etr - NULL["train_mu"]) / NULL["train_sd"]
        zte = (ete - NULL["test_mu"]) / NULL["test_sd"]
        sr = crash_strip(ex_series(RET[k], RET["BM_F_pool"], *TE))
        zs = (sr - NULL["strip_test_mu"]) / NULL["strip_test_sd"]
        dz = abs(etr - NULL["train_mu"]) < NULL["train_sd"]
        kf = g2m = np.nan
        if k == "V1_bm":
            kf, g2m = keep_frac, g2_max
        elif not k.endswith("|mirror") and ete > 0:
            sgn = SIG[k][0]
            rj = vs.residualize(sgn, list(CTRLF.values()), pool)
            lj, _, _ = topk_legs(rj, pool, k_of, True)
            kf = ann_mean(ex_series(ret_of(run_targets(lj)["equity"]),
                                    RET["BM_F_pool"], *TE)) / ete
            rr = []
            for pn, (pf, hi) in PRICE.items():
                lo2, _, _ = topk_legs(pf, pool, k_of, long_high=hi)
                rr.append(ann_mean(ex_series(ret_of(run_targets(lo2)["equity"]),
                                             RET["BM_F_pool"], *TE)) / ete)
            g2m = max(rr)
        ALOOK[k] = dict(train_ex=etr, z_train=ztr, dead=bool(dz), test_ex=ete,
                        z_test=zte, strip=sr, z_strip=zs, keep=kf, g2g=g2m)
        out(f"    {k:26s} {etr:+9.2%} {ztr:+6.2f} {str(dz):>5s} {ete:+9.2%} {zte:+6.2f} "
            f"{zs:+8.2f} {(f'{kf:.0%}' if np.isfinite(kf) else '  n/s'):>8s} "
            f"{(f'{g2m:.0%}' if np.isfinite(g2m) else ' n/s'):>7s}")
    if raw_te <= 0:
        out("  (A2 and A3 are NOT SCORABLE: the raw TEST excess vs BM-F is <= 0 — rule 7k "
            "addendum. They are recorded FAIL.)")
    flush()

    # =====================================================================
    out("\n" + "=" * 100)
    out("SECTION 6 — per-year, ex-2020&21, ex-2023-25 (PREREG §11 B-1/B-2)")
    out("=" * 100)
    yb = {k: yearly_full(EQ[k]) for k in ("V1_bm", "BM_F_pool", "BM_I_index")}
    out(f"  {'year':6s} {'V1 book':>10s} {'BM-F pool':>10s} {'BM-I index':>11s} "
        f"{'V1-BM_F':>9s} {'V1-BM_I':>9s} {'|P_d|':>6s} {'k_d':>4s}")
    for y in sorted(yb["V1_bm"].index):
        a, b, cix = yb["V1_bm"].get(y), yb["BM_F_pool"].get(y), yb["BM_I_index"].get(y)
        ds = [d for d in pool if d.year == y]
        pz = np.mean([len(pool[d]) for d in ds]) if ds else np.nan
        kz = np.mean([k_of[d] for d in ds]) if ds else np.nan
        out(f"  {y:<6d} {a:+10.2%} {b:+10.2%} {cix:+11.2%} {a-b:+9.2%} {a-cix:+9.2%} "
            f"{pz:>6.1f} {kz:>4.1f}")
    EXY = {}
    for lbl, yrs in (("ex-2020&21", (2020, 2021)), ("ex-2023-25", (2023, 2024, 2025)),
                     ("ex-2021", (2021,))):
        e_i = drop_years(ex_series(RET["V1_bm"], RET["BM_I_index"], *TE), yrs)
        e_f = drop_years(ex_series(RET["V1_bm"], RET["BM_F_pool"], *TE), yrs)
        EXY[lbl] = dict(vs_index=ann_mean(e_i), vs_pool=ann_mean(e_f))
        out(f"  TEST {lbl:12s} excess vs BM-I {ann_mean(e_i):+7.2%}   vs BM-F "
            f"{ann_mean(e_f):+7.2%}")
    flush()

    # =====================================================================
    out("\n" + "=" * 100)
    out("SECTION 7 — BATTERY (PREREG §11) — downgrade-only")
    out("=" * 100)
    BAT = {}

    # B-5 concentration
    cnt = {}
    for d, nmz in legs["V1_bm"].items():
        for s in nmz:
            cnt[s] = cnt.get(s, 0) + 1
    cser = pd.Series(cnt).sort_values(ascending=False)
    top3 = list(cser.index[:3])
    out(f"  B-5 concentration: {len(cser)} distinct names ever held, "
        f"{sum(cnt.values())} name-slots; top-10 = "
        + ", ".join(f"{s}:{v}" for s, v in cser.head(10).items()))
    pool_d3 = make_pool(uni_q, isfin, bm, MIN_POOL, exclude=set(top3))
    k_d3 = k_of_pool(pool_d3)
    lo3, _, _ = topk_legs(V1, pool_d3, k_d3, True)
    r_d3 = ret_of(run_targets(lo3)["equity"])
    r_bmf3 = ret_of(run_targets(vf.ew_universe_targets(pool_d3))["equity"])
    d3_te = ann_mean(ex_series(r_d3, r_bmf3, *TE))
    d3_tr = ann_mean(ex_series(r_d3, r_bmf3, *TR))
    BAT["drop_top3"] = dict(names=top3, test=d3_te, train=d3_tr)
    out(f"      drop {top3}: excess vs its own BM-F  TRAIN {d3_tr:+.2%} (was {raw_tr:+.2%}) · "
        f"TEST {d3_te:+.2%} (was {raw_te:+.2%})")

    # B-8 oracle
    orc = gy.oracle_signal(st.p, fwd=21)
    lo_o, _, _ = topk_legs(orc, pool, k_of, True)
    r_o = ret_of(run_targets(lo_o)["equity"])
    out(f"  B-8 oracle(+21d) tercile book: TEST CAGR "
        f"{_met(to_equity(r_o,W,base_date),*TE)['cagr']:+.1%} vs BM-F "
        f"{MET['BM_F_pool']['test']['cagr']:+.1%} — the simulator can express a signal")

    # B-9 lag ladder
    lagrow = {}
    for lg in (0, 1, 2, 3):
        rr = ret_of(run_targets(legs["V1_bm"], lag=lg)["equity"])
        lagrow[lg] = excess_test(rr)
    BAT["lag_ladder"] = lagrow
    out("  B-9 cheat-fill / lag ladder (TEST excess vs BM-F): "
        + "  ".join(f"lag{k}={v:+.2%}" for k, v in lagrow.items())
        + f"   monotone-decay {lagrow[0] >= lagrow[1] >= lagrow[2]}")

    # B-10 rule 7i fill bracket
    fill_pos = {}
    calpos = {d: i for i, d in enumerate(cal)}
    hi_g, lo_g, op_g = [], [], []
    for d, nmz in legs["V1_bm"].items():
        i = calpos[d] + 1
        if i >= len(cal):
            continue
        f = cal[i]
        cc = st.p["close"].loc[f, nmz]
        hh, ll, oo = (st.p["high"].loc[f, nmz], st.p["low"].loc[f, nmz],
                      st.p["open"].loc[f, nmz])
        with np.errstate(invalid="ignore"):
            hi_g.append(float(np.nanmean((hh / cc - 1.0))))
            lo_g.append(float(np.nanmean((1.0 - ll / cc))))
            op_g.append(float(np.nanmean((oo / cc - 1.0))))
    g_hi, g_lo, g_op = np.nanmean(hi_g), np.nanmean(lo_g), np.nanmean(op_g)
    BRK = {}
    for mode, (dcb, dcs) in (("CLOSE (primary)", (0.0, 0.0)),
                             ("OPEN", (max(g_op, 0.0), max(-g_op, 0.0))),
                             ("ADVERSE", (g_hi, g_lo))):
        rr = ret_of(run_targets(legs["V1_bm"], cost=(cb + dcb, cs + dcs))["equity"])
        bb = ret_of(run_targets(vf.ew_universe_targets(pool),
                                cost=(cb + dcb, cs + dcs))["equity"])
        BRK[mode] = dict(vs_pool=ann_mean(ex_series(rr, bb, *TE)),
                         cagr_test=_met(to_equity(rr, W, base_date), *TE)["cagr"])
        out(f"  B-10 7i bracket {mode:16s} extra buy {dcb:+.2%} sell {dcs:+.2%} -> "
            f"TEST CAGR {BRK[mode]['cagr_test']:+.2%}, excess vs BM-F (same bracket) "
            f"{BRK[mode]['vs_pool']:+.2%}")
    out(f"       (gaps measured on the book's own names on its own fill days: "
        f"high {g_hi:+.2%}, low {g_lo:+.2%}, open {g_op:+.2%} — a pool-median approximation)")

    # B-12/13 composition
    out("  B-12/13 long-leg composition by year (bank% / broker% / insurer% · SOE% · "
        "median size-rank in pool):")
    COMP = {}
    for y in range(2013, 2027):
        ds = [d for d in legs["V1_bm"] if d.year == y]
        if not ds:
            continue
        nb = kb = ib = so = 0
        tot = 0
        rk = []
        for d in ds:
            for s in legs["V1_bm"][d]:
                tot += 1
                nb += bool(ex_["is_bank"].at[d, s])
                kb += bool(ex_["is_broker"].at[d, s])
                ib += bool(ex_["is_insurer"].at[d, s])
                so += s in vv.SOE_FIN
            mm = mcap.loc[d, pool[d]].rank(pct=True)
            rk += [mm.get(s, np.nan) for s in legs["V1_bm"][d]]
        COMP[y] = dict(bank=nb / tot, broker=kb / tot, ins=ib / tot, soe=so / tot,
                       size_rank=float(np.nanmedian(rk)))
        out(f"      {y}: {nb/tot:5.0%} / {kb/tot:5.0%} / {ib/tot:5.0%}  ·  SOE {so/tot:5.0%}"
            f"  ·  size-rank {np.nanmedian(rk):.2f}")
    pool_soe = np.mean([np.mean([s in vv.SOE_FIN for s in v]) for v in pool.values()])
    out(f"      pool SOE share for reference: {pool_soe:.0%}; a size-rank of 0.50 = the pool "
        f"median (below 0.50 = the book is SMALLER than its pool)")

    # B-14 provisions split among banks in the cheapest tercile
    hi_p, lo_p = {}, {}
    for d, nmz in legs["V1_bm"].items():
        bk = [s for s in nmz if bool(ex_["is_bank"].at[d, s])
              and np.isfinite(prov_toi.at[d, s])]
        if len(bk) < 4:
            continue
        v = prov_toi.loc[d, bk].sort_values()
        h = max(len(bk) // 2, 1)
        lo_p[d], hi_p[d] = list(v.index[:h]), list(v.index[-h:])
    if len(hi_p) > 8:
        rh = ret_of(run_targets(hi_p)["equity"])
        rl = ret_of(run_targets(lo_p)["equity"])
        out(f"  B-14 inside the cheapest tercile, BANKS split by prov/TOI ({len(hi_p)} "
            f"rebalances): HIGH provisions TEST CAGR "
            f"{_met(to_equity(rh,W,base_date),*TE)['cagr']:+.2%} vs LOW "
            f"{_met(to_equity(rl,W,base_date),*TE)['cagr']:+.2%}")
        BAT["prov_split"] = dict(high=_met(to_equity(rh, W, base_date), *TE)["cagr"],
                                 low=_met(to_equity(rl, W, base_date), *TE)["cagr"],
                                 n=len(hi_p))

    # B-17 statutory-lag PIT arm
    fu_stat = vd.load_fundamentals(cal, names, statutory_only=True, verbose=False)
    ex_stat = vv.load_sector_and_bankitems(cal, names, statutory_only=True, verbose=False)
    bm_stat = vs.sig_bm(st.p, fu_stat)
    pool_stat = make_pool(uni_q, ex_stat["is_fin"], bm_stat, MIN_POOL)
    k_stat = k_of_pool(pool_stat)
    lo_s, _, _ = topk_legs(bm_stat.reindex(columns=cols), pool_stat, k_stat, True)
    r_s = ret_of(run_targets(lo_s)["equity"])
    b_s = ret_of(run_targets(vf.ew_universe_targets(pool_stat))["equity"])
    BAT["statutory"] = dict(train=ann_mean(ex_series(r_s, b_s, *TR)),
                            test=ann_mean(ex_series(r_s, b_s, *TE)))
    out(f"  B-17 statutory-lag-for-every-period PIT arm ({len(pool_stat)} rebalances): "
        f"excess vs its BM-F TRAIN {BAT['statutory']['train']:+.2%} · TEST "
        f"{BAT['statutory']['test']:+.2%}")

    # B-18 capacity
    adv60 = st.p["turnover"].rolling(60, min_periods=36).mean()
    pool_adv = {}
    for d, nmz in pool.items():
        keep = [s for s in nmz if np.isfinite(adv60.at[d, s]) and adv60.at[d, s] >= ADV_FLOOR]
        if len(keep) >= MIN_POOL:
            pool_adv[d] = keep
    if len(pool_adv) > 8:
        k_adv = k_of_pool(pool_adv)
        lo_a, _, _ = topk_legs(V1, pool_adv, k_adv, True)
        r_a = ret_of(run_targets(lo_a)["equity"])
        b_a = ret_of(run_targets(vf.ew_universe_targets(pool_adv))["equity"])
        BAT["capacity"] = dict(n=len(pool_adv),
                               train=ann_mean(ex_series(r_a, b_a, *TR)),
                               test=ann_mean(ex_series(r_a, b_a, *TE)))
        out(f"  B-18 capacity ADV >= 5 ty VND ({len(pool_adv)} of {len(pool)} rebalances "
            f"survive): excess vs its BM-F TRAIN {BAT['capacity']['train']:+.2%} · TEST "
            f"{BAT['capacity']['test']:+.2%}")
    else:
        BAT["capacity"] = dict(n=len(pool_adv), train=np.nan, test=np.nan)
        out(f"  B-18 capacity ADV >= 5 ty VND: only {len(pool_adv)} rebalances keep "
            f">= {MIN_POOL} names — NOT SCORABLE (the pool itself dies)")

    # B-19 rule 7l one-liner
    disp = np.mean([float(V1.loc[d, v].std() / abs(V1.loc[d, v].mean()))
                    for d, v in pool.items() if V1.loc[d, v].notna().sum() > 4])
    out(f"  B-19 rule 7l: within-date coefficient of variation of B/M in the pool = "
        f"{disp:.2f} (far from 0) -> B/M is NOT a function of the date; the calendar null "
        f"does not apply")

    # B-16 BM-L
    if "BM_L1_VNFINLEAD_EW" in RET:
        wL = EQ["BM_L1_VNFINLEAD_EW"].index
        e = ann_mean(ex_series(RET["V1_bm"], RET["BM_L1_VNFINLEAD_EW"], wL[0], end))
        BAT["vs_VNFINLEAD"] = e
        out(f"  B-16 V1 vs the PIT VNFINLEAD EW basket ({wL[0].date()}..): {e:+.2%}/yr")
    if "BM_L2_FUESSVFL" in RET:
        w2 = EQ["BM_L2_FUESSVFL"].index
        e = ann_mean(ex_series(RET["V1_bm"], RET["BM_L2_FUESSVFL"], w2[0], end))
        BAT["vs_FUESSVFL"] = e
        out(f"       V1 vs holding FUESSVFL ({w2[0].date()}..): {e:+.2%}/yr")
        ef = ann_mean(ex_series(RET["BM_F_pool"], RET["BM_L2_FUESSVFL"], w2[0], end))
        ei = ann_mean(ex_series(RET["BM_L2_FUESSVFL"], RET["BM_I_index"], w2[0], end))
        BAT["pool_vs_FUESSVFL"] = ef
        BAT["FUESSVFL_vs_index"] = ei
        out(f"       is the SECTOR BET buyable in one ticker? BM-F vs FUESSVFL {ef:+.2%}/yr; "
            f"FUESSVFL vs VN-Index {ei:+.2%}/yr ({w2[0].date()}..)")
    flush()

    # =====================================================================
    out("\n" + "=" * 100)
    out("SECTION 8 — DECLARED SENSITIVITY GRID (PREREG §10) — reported in full, "
        "selected from NEVER")
    out("=" * 100)
    GRID, GRIDRET = {}, {}

    def grid_row(label, tgt, poolx, kx=None, fr_key=PRIMARY, lag=None, cost=None):
        rr = ret_of(run_targets(tgt, fr_key=fr_key, lag=lag, cost=cost)["equity"])
        GRIDRET[label] = rr
        bb = ret_of(run_targets(vf.ew_universe_targets(poolx), fr_key=fr_key, lag=lag,
                                cost=cost)["equity"])
        eqx = to_equity(rr, W, base_date)
        row = dict(train_cagr=_met(eqx, *TR)["cagr"], test_cagr=_met(eqx, *TE)["cagr"],
                   test_dd=_met(eqx, *TE)["maxdd"],
                   train_sel=ann_mean(ex_series(rr, bb, *TR)),
                   test_sel=ann_mean(ex_series(rr, bb, *TE)),
                   test_vs_index=ann_mean(ex_series(rr, RET["BM_I_index"], *TE)),
                   n_rebal=len(tgt))
        GRID[label] = row
        out(f"  {label:34s} TRAIN {row['train_cagr']:+7.2%} TEST {row['test_cagr']:+7.2%} "
            f"DD {row['test_dd']:+7.1%} | SELECTION TRAIN {row['train_sel']:+7.2%} TEST "
            f"{row['test_sel']:+7.2%} | vs index {row['test_vs_index']:+7.2%} | n {row['n_rebal']}")

    grid_row("PRIMARY tercile Q top150 min12", legs["V1_bm"], pool)
    for q, lbl in ((5, "quintile"), (2, "half")):
        kq = {d: max(int(round(len(v) / q)), K_FLOOR) for d, v in pool.items()}
        lo_, _, _ = topk_legs(V1, pool, kq, True)
        grid_row(f"width: {lbl}", lo_, pool)
    k5 = {d: 5 for d in pool}
    lo5, _, _ = topk_legs(V1, pool, k5, True)
    grid_row("width: top-5 names", lo5, pool)
    for lbl, plx in (("pool: top-100", pool_100), ("pool: top-200", pool_200),
                     ("min_pool 15", pool_15), ("min_pool 20 (LIQ ARM)", pool_liq),
                     ("rebalance MONTHLY", pool_m), ("rebalance SEMI-ANNUAL", pool_h)):
        kx = k_of_pool(plx)
        lo_, _, _ = topk_legs(V1, plx, kx, True)
        grid_row(lbl, lo_, plx)
    for ck in ("cheap25", "exp50", "x2_70"):
        grid_row(f"cost {ck}", legs["V1_bm"], pool, fr_key=ck)
    for lg in (0, 2, 3):
        grid_row(f"fill lag {lg}", legs["V1_bm"], pool, lag=lg)
    # sub-sector sub-books
    for lbl, mask in (("banks only", ex_["is_bank"]), ("brokers only", ex_["is_broker"]),
                      ("non-bank financials", ~ex_["is_bank"])):
        px = {}
        for d, nmz in pool.items():
            keep = [s for s in nmz if s in mask.columns and bool(mask.at[d, s])]
            if len(keep) >= 6:
                px[d] = keep
        if len(px) < 8:
            out(f"  {'sub-book: '+lbl:34s} skipped ({len(px)} rebalances with >= 6 names)")
            continue
        kx = {d: max(int(round(len(v) / TERCILE)), 3) for d, v in px.items()}
        lo_, _, _ = topk_legs(V1, px, kx, True)
        grid_row(f"sub-book: {lbl}", lo_, px)
    flush()

    # =====================================================================
    out("\n" + "=" * 100)
    out("SECTION 9 — BAR-B (is it a book?) + DSR (rule 7j)")
    out("=" * 100)
    from hlbot.backtest.deflated_sharpe import deflated_sharpe_ratio
    TRIALS = ["V1_bm", "V1_bm|mirror", "V2_bm_resid_roe", "V2_bm_resid_roe|mirror",
              "V3_bm_within_subsector", "V3_bm_within_subsector|mirror"]
    trial_sh = []
    for k in TRIALS:
        e = ex_series(RET[k], RET["BM_I_index"], cut, end)
        trial_sh.append(float(e.mean() / e.std()) if len(e) > 20 and e.std() > 0 else 0.0)
    # + the two declared universe-change trials (same statistic: NON-annualised daily
    # Sharpe of the excess vs BM-I over TEST — rule 7j counts independent looks only)
    for lbl in ("min_pool 20 (LIQ ARM)", "sub-book: banks only"):
        if lbl in GRIDRET:
            e = ex_series(GRIDRET[lbl], RET["BM_I_index"], cut, end)
            trial_sh.append(float(e.mean() / e.std()) if len(e) > 20 and e.std() > 0 else 0.0)
    out("  trial daily excess-vs-BM-I Sharpes: "
        + " ".join(f"{x:+.4f}" for x in trial_sh))
    out(f"  trial pool = {len(trial_sh)} declared INDEPENDENT looks (nested parameter sweeps "
        f"are NOT counted, rule 7j)")
    ex_idx = list(ex_series(RET["V1_bm"], RET["BM_I_index"], cut, end).dropna())
    DSR = {}
    for n in (8, 16, 37):
        d = deflated_sharpe_ratio(ex_idx, trial_sh, n_trials=n)
        DSR[n] = float(d.dsr)
        if n == 16:
            out(f"  V1 daily excess vs BM-I: SR_hat {d.sr_hat:+.4f}  sr0 {d.sr0:+.4f}  "
                f"PSR vs 0 {d.psr_vs_zero:.3f}")
    out(f"  DSR  n=8 {DSR[8]:.3f} · **n=16 (primary) {DSR[16]:.3f}** · n=37 {DSR[37]:.3f}"
        f"   [B4 bar > 0.95]")

    mV, mF, mI = MET["V1_bm"], MET["BM_F_pool"], MET["BM_I_index"]
    B = dict(
        B1=bool(mV["train"]["cagr"] > mF["train"]["cagr"]
                and mV["train"]["cagr"] > mI["train"]["cagr"]
                and mV["test"]["cagr"] > mF["test"]["cagr"]
                and mV["test"]["cagr"] > mI["test"]["cagr"]),
        B2=bool(mV["train"]["maxdd"] >= mI["train"]["maxdd"]
                and mV["test"]["maxdd"] >= mI["test"]["maxdd"]),
        B3=bool(EXY["ex-2020&21"]["vs_index"] > 0),
        B4=bool(DSR[16] > 0.95),
    )
    out(f"  B1 beats BM-F AND BM-I in money in BOTH halves: TRAIN "
        f"{mV['train']['cagr']:+.2%} vs pool {mF['train']['cagr']:+.2%} / index "
        f"{mI['train']['cagr']:+.2%} ; TEST {mV['test']['cagr']:+.2%} vs "
        f"{mF['test']['cagr']:+.2%} / {mI['test']['cagr']:+.2%}   -> {B['B1']}")
    out(f"  B2 maxDD <= BM-I both halves: TRAIN {mV['train']['maxdd']:+.1%} vs "
        f"{mI['train']['maxdd']:+.1%} ; TEST {mV['test']['maxdd']:+.1%} vs "
        f"{mI['test']['maxdd']:+.1%}   -> {B['B2']}")
    out(f"  B3 TEST excess vs BM-I ex-2020&21 {EXY['ex-2020&21']['vs_index']:+.2%}"
        f"   -> {B['B3']}")
    out(f"  B4 DSR(n=16) {DSR[16]:.3f}   -> {B['B4']}")
    out(f"  ==> BAR-B {sum(B.values())}/4")

    # =====================================================================
    out("\n" + "=" * 100)
    out("SECTION 10 — VERDICT (PREREG §9 verdict rule, no discretion)")
    out("=" * 100)
    nA, nB = sum(A.values()), sum(B.values())
    power_bad = (kept_tr / len(tr_q) < 0.75) or (kept_te / len(te_q) < 0.75)
    if nA == 4 and nB == 4:
        verdict = "PROMISING"
    elif nA == 4:
        verdict = "TRANSFERS-AS-SIGNAL"
    elif nA == 3 and (not A["A2"] or not A["A3"]) and raw_te > 0 and not dead:
        verdict = "PARKED"
    else:
        verdict = "KILL"
    if verdict != "KILL" and dead and raw_te > 0:
        verdict = "FORWARD-ONLY"
    if power_bad:
        verdict = f"{verdict} / INCONCLUSIVE-POWER"
    out(f"  BAR-A {nA}/4  ·  BAR-B {nB}/4  ·  TRAIN dead zone {dead}  ·  power ok "
        f"{not power_bad}")
    out(f"  ==> VERDICT: {verdict}")

    # =====================================================================
    # ARTEFACTS
    # =====================================================================
    for k in order:
        e = EQ[k]
        ROWS.append(dict(
            cell=k, kind="book" if not k.startswith("BM") else "benchmark",
            train_cagr=_met(e, *TR)["cagr"], train_dd=_met(e, *TR)["maxdd"],
            train_sharpe=_met(e, *TR)["sharpe"], test_cagr=_met(e, *TE)["cagr"],
            test_dd=_met(e, *TE)["maxdd"], test_sharpe=_met(e, *TE)["sharpe"],
            full_cagr=_met(e, a0, end)["cagr"], money_full=money(e, a0, end),
            train_sel=ann_mean(ex_series(RET[k], RET["BM_F_pool"], *TR)),
            test_sel=ann_mean(ex_series(RET[k], RET["BM_F_pool"], *TE)),
            train_vs_index=ann_mean(ex_series(RET[k], RET["BM_I_index"], *TR)),
            test_vs_index=ann_mean(ex_series(RET[k], RET["BM_I_index"], *TE)),
            turnover=res_book[k]["turnover_ann"] if k in res_book else (
                res_BMF["turnover_ann"] if k == "BM_F_pool" else np.nan),
        ))
    for lbl, row in GRID.items():
        ROWS.append(dict(cell=lbl, kind="grid", **row))
    pd.DataFrame(ROWS).to_csv(os.path.join(OUTDIR, "results.csv"), index=False)

    vj = dict(
        verdict=verdict, prereg_sha256=PREREG_SHA,
        bar_a={k: bool(v) for k, v in A.items()}, bar_a_score=nA,
        bar_b={k: bool(v) for k, v in B.items()}, bar_b_score=nB,
        train_dead_zone=bool(dead), power_ok=bool(not power_bad),
        pool=dict(n_rebal=len(pool), kept_train=kept_tr, kept_test=kept_te,
                  n_train_q=len(tr_q), n_test_q=len(te_q),
                  median_size=int(sz.median()), median_k=int(kk.median())),
        selection=DEC, null=NULL, z_test=float(z_test), z_train=float(z_train),
        z_strip=float(z_strip), keep_frac=float(keep_frac), g2g=float(g2_max),
        g2=G2, resid=RESID, dsr={str(k): v for k, v in DSR.items()},
        ex_years=EXY, battery=BAT, bracket=BRK, composition=COMP, looks=ALOOK,
        metrics={k: {kk2: {k3: (float(v3) if np.isfinite(v3) else None)
                           for k3, v3 in vv2.items() if k3 != "n"}
                     for kk2, vv2 in v.items()} for k, v in MET.items()},
        grid=GRID,
    )
    with open(os.path.join(OUTDIR, "verdict.json"), "w") as fh:
        json.dump(vj, fh, indent=2, default=float)

    # current state at the last rebalance (diagnostic; presented only if BAR-A passes)
    dlast = max(pool)
    rowsc = []
    for s in pool[dlast]:
        rowsc.append(dict(symbol=s, bm=float(V1.at[dlast, s]),
                          pb=float(1.0 / V1.at[dlast, s]),
                          sector=vv.sector_label(float(ex_["model_type"].at[dlast, s])),
                          roe_ttm=float(roe.at[dlast, s]) if s in roe.columns else np.nan,
                          prov_toi=float(prov_toi.at[dlast, s]) if s in prov_toi.columns else np.nan,
                          mcap_ty=float(mcap.at[dlast, s]) / 1e9 if s in mcap.columns else np.nan,
                          adv60_ty=float(adv60.at[dlast, s]) / 1e9,
                          soe=s in vv.SOE_FIN,
                          in_cheapest_tercile=s in legs["V1_bm"].get(dlast, [])))
    pd.DataFrame(rowsc).sort_values("bm", ascending=False).to_csv(
        os.path.join(OUTDIR, "current_state.csv"), index=False)
    out(f"\n  current_state.csv written for the last rebalance {dlast.date()} "
        f"({len(rowsc)} pool names)")
    out(f"\nDONE in {time.time()-t0:.0f}s")
    flush()


if __name__ == "__main__":
    main()
