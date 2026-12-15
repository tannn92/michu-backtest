"""TEST runner for `vn-flow-fundamental-2026-09`. PREREG.md is frozen; this executes it.

Everything statistical is imported from the two campaigns this one must be comparable to:
the simulator, frictions, PIT universe and split come from
`opus5-sweep-2026-08/vn-factors`; the panel builder, the null/crash-strip machinery and the
gate helpers come from `vn-graveyard-transfer-2026-09`. Only the alt-data layer
(`vnff_data`), the signals (`vnff_signals`) and the scoring below are new — a new data axis
must not be able to win by being scored on a gentler simulator than the incumbents were.

    .venv/bin/python research/vn-flow-fundamental-2026-09/harness.py <scratch> [section]

sections: gate | diag | null | primary | gates | battery | qa | dsr | all  (default: all)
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
sys.path.insert(0, HERE)
sys.path.insert(0, PARENT)
sys.path.insert(0, GY)

import gy_factors as gy                                              # noqa: E402
import vn_factors as vf                                              # noqa: E402
import vn_store                                                      # noqa: E402
import vnff_data as vd                                               # noqa: E402
import vnff_signals as vs                                            # noqa: E402
from run_factors import Study                                        # noqa: E402
from vn_sim import ANN, Frictions, metrics, yearly_full              # noqa: E402

# --- frozen cost bracket (PREREG §6) ---------------------------------------
FR = {
    "cheap25": Frictions(lag=1, min_hold=2, limits=True, cost_buy=0.0010, cost_sell=0.0015),
    "base35":  Frictions(lag=1, min_hold=2, limits=True, cost_buy=0.00125, cost_sell=0.00225),
    "exp50":   Frictions(lag=1, min_hold=2, limits=True, cost_buy=0.0020, cost_sell=0.0030),
    "x2_70":   Frictions(lag=1, min_hold=2, limits=True, cost_buy=0.0025, cost_sell=0.0045),
}
PRIMARY = "base35"
N_NULL_SEEDS = 50                       # PREREG §8
QUINTILE = vf.QUINTILE                  # 5
MIN_POOL = 40                           # PREREG §4b
STRIP_K = 20                            # PREREG §8 crash-strip

# --- frozen split (PREREG §4d) ---------------------------------------------
SPLIT_START = pd.Timestamp("2009-06-30")
SPLIT_CUT = pd.Timestamp("2019-10-17")
SPLIT_END = pd.Timestamp("2026-08-28")

# --- data gate thresholds (PREREG §3d) -------------------------------------
MIN_SYMBOL_DIRS = 1400
MIN_PANEL_SYMBOLS = 1500
MIN_SESSIONS = 5500
MIN_FOREIGN_FILES = 1500
MIN_FIN_DIRS = 1350
REFRESH_IDLE_SEC = 900

OUT: list[str] = []


def out(msg: str = "") -> None:
    print(msg, flush=True)
    OUT.append(msg)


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
    checks.append(("panel last session", str(last.date()), "== 2026-08-28",
                   last == SPLIT_END))

    nf = len(glob.glob(os.path.join(vd.FOREIGN_ROOT, "*.parquet")))
    checks.append(("foreign parquet files", nf, f">= {MIN_FOREIGN_FILES}",
                   nf >= MIN_FOREIGN_FILES))
    nfin = len([p for p in glob.glob(os.path.join(vd.FIN_ROOT, "*")) if os.path.isdir(p)])
    checks.append(("financials dirs", nfin, f">= {MIN_FIN_DIRS}", nfin >= MIN_FIN_DIRS))

    man = "data_store/stock_vn_alt/_meta/manifest.jsonl"
    idle = time.time() - os.path.getmtime(man) if os.path.exists(man) else 1e9
    checks.append(("alt-data batch idle (s)", int(idle), f">= {REFRESH_IDLE_SEC}",
                   idle >= REFRESH_IDLE_SEC))

    avail = panel["close"].notna()
    n = int(avail.sum().sum())
    filled = int((avail & ~panel["traded"]).sum().sum()) / max(n, 1)
    checks.append(("filled share", f"{filled:.1%}", "in [15%, 25%]",
                   0.15 <= filled <= 0.25))
    lu = int(panel["lim_up"].sum().sum()) / max(n, 1)
    ld = int(panel["lim_dn"].sum().sum()) / max(n, 1)
    checks.append(("lock UP / DOWN", f"{lu:.2%} / {ld:.2%}", "both in [1%, 2%]",
                   0.01 <= lu <= 0.02 and 0.01 <= ld <= 0.02))

    return all(c[3] for c in checks), checks


def print_gate(checks) -> None:
    out("=" * 100)
    out("SECTION 0 — DATA GATE (PREREG §3d). TEST refuses to run on an incomplete store.")
    out("=" * 100)
    for name, val, want, ok in checks:
        out(f"  [{'OK ' if ok else 'FAIL'}] {name:32s} {str(val):>16s}   want {want}")


# ===========================================================================
# metric helpers (identical semantics to vn-graveyard-transfer/harness.py)
# ===========================================================================
NAN_METRICS = dict(cagr=np.nan, vol=np.nan, sharpe=np.nan, maxdd=np.nan, n=0)


def _slice(eq: pd.Series, a, b) -> pd.Series:
    s = eq[(eq.index >= a) & (eq.index <= b)]
    return s / s.iloc[0] if len(s) else s


def _met(eq: pd.Series, a, b) -> dict:
    s = _slice(eq, a, b)
    return metrics(s) if len(s) >= 20 else dict(NAN_METRICS)


def _excess_series(peq: pd.Series, beq: pd.Series, a, b) -> pd.Series:
    pr = _slice(peq, a, b).pct_change().dropna()
    br = _slice(beq, a, b).pct_change().dropna()
    j = pd.concat([pr.rename("p"), br.rename("b")], axis=1).dropna()
    return j["p"] - j["b"]


def cagr_ex(peq: pd.Series, beq: pd.Series, a, b) -> float:
    return _met(peq, a, b)["cagr"] - _met(beq, a, b)["cagr"]


def excess_t(peq: pd.Series, beq: pd.Series, a, b) -> float:
    ex = _excess_series(peq, beq, a, b)
    if len(ex) < 20 or ex.std() == 0:
        return float("nan")
    return float(ex.mean() / (ex.std() / np.sqrt(len(ex))))


def crash_strip(peq: pd.Series, beq: pd.Series, a, b, k: int = STRIP_K,
                worst: bool = False) -> float:
    ex = _excess_series(peq, beq, a, b)
    if len(ex) <= k:
        return float("nan")
    drop = ex.nsmallest(k).index if worst else ex.nlargest(k).index
    return float(ex.drop(drop).mean() * ANN)


# ===========================================================================
# 1. REBALANCE DATES + POOLS
# ===========================================================================
def rebal_dates(cal: pd.DatetimeIndex, freq: str) -> list[pd.Timestamp]:
    """'M' = last session of each calendar month, 'Q' = last session of each quarter."""
    s = pd.Series(cal, index=cal)
    if freq == "M":
        g = s.groupby([cal.year, cal.month]).last()
    elif freq == "Q":
        g = s.groupby([cal.year, cal.quarter]).last()
    else:
        raise ValueError(freq)
    return [pd.Timestamp(x) for x in g.tolist()]


def base_universe(st: Study, freq: str, top_n: int = vf.TOP_N) -> dict:
    """top-N by median turnover among the PIT-eligible set (vn_factors, unchanged)."""
    dates = rebal_dates(st.cal, freq)
    return vf.universe_at(st.elig(vf.HIST_MOM), st.medturn, dates, top_n=top_n)


def pool_from(uni: dict, masks: list[pd.DataFrame], sig: pd.DataFrame | None = None,
              min_pool: int = MIN_POOL) -> dict:
    """PREREG §4b: take top-100 FIRST, then intersect with the look's data conditions."""
    out_ = {}
    for d, names in uni.items():
        keep = list(names)
        for m in masks:
            cols = m.columns
            keep = [s for s in keep if s in cols and bool(m.at[d, s])]
        if sig is not None:
            keep = [s for s in keep if s in sig.columns and np.isfinite(sig.at[d, s])]
        if len(keep) >= min_pool:
            out_[d] = keep
    return out_


def shift_mask(m: pd.DataFrame, n: int) -> pd.DataFrame:
    return m.shift(n).fillna(False).astype(bool)


# ===========================================================================
# 2. BENCHMARKS + NULL
# ===========================================================================
def ew_equity(st: Study, pool: dict, fr_key: str = PRIMARY) -> pd.Series:
    return st.run(vf.ew_universe_targets(pool), FR[fr_key])["equity"]


def null_distribution(st: Study, pool: dict, bench: pd.Series, split,
                      fr_key: str = PRIMARY, seeds: int = N_NULL_SEEDS) -> dict:
    """PREREG §8: the true zero line for a quintile drawn from THIS pool.

    Also returns the crash-stripped moments computed on the SAME 50 equity curves, which
    is what rule 7g requires (a stripped book must be read against a stripped null).
    """
    start, cut, end = split
    fr = FR[fr_key]
    tr, te, st_tr, st_te = [], [], [], []
    for seed in range(seeds):
        rng = np.random.default_rng(seed)
        tgt = {d: list(rng.choice(n, size=max(int(round(len(n) / QUINTILE)), 1),
                                  replace=False)) for d, n in pool.items()}
        eq = st.run(tgt, fr)["equity"]
        a0 = max(eq.index[0], start)
        tr.append(cagr_ex(eq, bench, a0, cut))
        te.append(cagr_ex(eq, bench, cut, end))
        st_tr.append(crash_strip(eq, bench, a0, cut))
        st_te.append(crash_strip(eq, bench, cut, end))
    f = lambda x: (float(np.nanmean(x)), float(np.nanstd(x, ddof=1)))
    tmu, tsd = f(tr)
    emu, esd = f(te)
    smu_tr, ssd_tr = f(st_tr)
    smu_te, ssd_te = f(st_te)
    return dict(train_mu=tmu, train_sd=tsd, test_mu=emu, test_sd=esd,
                strip_train_mu=smu_tr, strip_train_sd=ssd_tr,
                strip_test_mu=smu_te, strip_test_sd=ssd_te,
                train=np.array(tr), test=np.array(te))


# ===========================================================================
# 3. THE 8 PRIMARY LOOKS
# ===========================================================================
LOOKS = {
    "A1_fnet60_adv":   dict(axis="A", freq="M", pool="A",   long_high=True),
    "A2_fpersist20":   dict(axis="A", freq="M", pool="A",   long_high=True),
    "A3_fsurprise":    dict(axis="A", freq="M", pool="A",   long_high=True),
    "B1_fscore":       dict(axis="B", freq="Q", pool="BNF", long_high=True),
    "B2_gpoa":         dict(axis="B", freq="Q", pool="BNF", long_high=True),
    "B3_bm":           dict(axis="B", freq="Q", pool="BALL", long_high=True),
    "B4_accrual":      dict(axis="B", freq="Q", pool="BNF", long_high=False),
    "C_gpoa_x_flow":   dict(axis="C", freq="M", pool="C",   long_high=True),
}
assert len(LOOKS) == 8


def legs_for(look: str, sig: pd.DataFrame, pool: dict, cond: pd.DataFrame | None = None,
             q: int = QUINTILE):
    spec = LOOKS[look]
    if cond is not None:
        return gy.conditional_legs(sig, cond, pool, q=q, long_high=spec["long_high"],
                                   cond_low_half=False)
    return vf.quantile_legs(sig, pool, q=q, long_high=spec["long_high"])


def book_filled_share(st: Study, legs: dict, win: int = 126) -> float:
    tr = st.p.get("traded")
    if tr is None or not legs:
        return float("nan")
    frac = ((st.avail & ~tr).rolling(win, min_periods=int(0.5 * win)).mean())
    vals = [frac.loc[d, [x for x in names if x in frac.columns]].mean()
            for d, names in legs.items() if d in frac.index]
    return float(np.nanmean(vals)) if vals else float("nan")


def score(eq: pd.Series, ewpool: pd.Series, ix: pd.Series, split, null: dict,
          tag: str) -> dict:
    start, cut, end = split
    a0 = max(eq.index[0], start)
    row = dict(look=tag, train_start=str(a0.date()))
    for lbl, a, b, mu, sd in (("train", a0, cut, null["train_mu"], null["train_sd"]),
                              ("test", cut, end, null["test_mu"], null["test_sd"])):
        e = cagr_ex(eq, ewpool, a, b)
        row[f"{lbl}_ex_pool"] = e
        row[f"{lbl}_z_null"] = (e - mu) / sd if sd and np.isfinite(sd) else np.nan
        row[f"{lbl}_ex_index"] = cagr_ex(eq, ix, a, b)
        row[f"{lbl}_t"] = excess_t(eq, ewpool, a, b)
        m = _met(eq, a, b)
        bm = _met(ewpool, a, b)
        row[f"{lbl}_cagr"] = m["cagr"]
        row[f"{lbl}_sharpe"] = m["sharpe"]
        row[f"{lbl}_maxdd"] = m["maxdd"]
        row[f"{lbl}_dsharpe_pool"] = m["sharpe"] - bm["sharpe"]
    st_real = crash_strip(eq, ewpool, cut, end)
    row["test_crashstrip"] = st_real
    row["test_worststrip"] = crash_strip(eq, ewpool, cut, end, worst=True)
    ssd = null["strip_test_sd"]
    row["test_z_strip"] = ((st_real - null["strip_test_mu"]) / ssd
                           if ssd and np.isfinite(ssd) else np.nan)
    row["null_strip_test_mu"] = null["strip_test_mu"]
    return row


def bar_a(row: dict, null: dict, ex_exp50: float) -> tuple[bool, dict]:
    dead = abs(row["train_ex_pool"] - null["train_mu"]) < null["train_sd"]
    c = dict(
        A1_z_test_ge_2=bool(row["test_z_null"] >= 2.0),
        A2_train_sign_outside_deadband=bool(row["train_ex_pool"] > null["train_mu"]
                                            and not dead),
        A3_positive_at_exp50=bool(np.isfinite(ex_exp50) and ex_exp50 > 0),
        A4_zstrip_ge_0=bool(row["test_z_strip"] >= 0.0),
    )
    return all(c.values()), dict(c, train_dead_band=bool(dead))


def bar_b(row: dict, ex_x2: float, ex_delay: float, dsr: float) -> tuple[bool, dict]:
    c = dict(
        B1_vs_index=bool(row["test_ex_index"] > 0.01 and row["train_ex_index"] > 0),
        B2_positive_at_70bps=bool(np.isfinite(ex_x2) and ex_x2 > 0),
        B3_positive_delay1=bool(np.isfinite(ex_delay) and ex_delay > 0),
        B4_dsr_gt_095=bool(np.isfinite(dsr) and dsr > 0.95),
    )
    return all(c.values()), c


# ===========================================================================
# MAIN
# ===========================================================================
def main() -> None:
    scratch = sys.argv[1]
    section = sys.argv[2] if len(sys.argv) > 2 else "all"
    t0 = time.time()

    out("#" * 100)
    out("# vn-flow-fundamental-2026-09 — TEST RUN (PREREG frozen; this executes it)")
    out(f"# started {pd.Timestamp.utcnow().isoformat()}  section={section}")
    out("#" * 100)

    st = Study(scratch)
    ok, checks = data_gate(st.p)
    print_gate(checks)
    if not ok:
        out("\nDATA GATE FAILED — TEST not run.")
        return
    if section == "gate":
        return

    cal = st.cal
    split = (SPLIT_START, SPLIT_CUT, SPLIT_END)
    uni_m_full = base_universe(st, "M")
    uni_q_full = base_universe(st, "Q")
    dates_m = sorted(uni_m_full)
    s0, cut, end = vf.split_dates(st.cal, dates_m[0])
    assert (s0, cut, end) == split, f"split drift: {s0} {cut} {end}"

    names = sorted({s for v in uni_m_full.values() for s in v} |
                   {s for v in uni_q_full.values() for s in v})
    out(f"\ndistinct names ever in a top-100 basket: {len(names)}")
    fo = vd.load_foreign(cal, names)
    fu = vd.load_fundamentals(cal, names)
    fu_stat = vd.load_fundamentals(cal, names, statutory_only=True, verbose=False)

    # ---------------- signals ------------------------------------------------
    nv = fo["net_val"]
    has = fo["has_data"]
    has60 = has & shift_mask(has, 60)                # PREREG §4b: full 60-session window
    sig = {
        "A1_fnet60_adv": vs.sig_fnet_adv(st.p, nv),
        "A2_fpersist20": vs.sig_fpersist(st.p, nv, has),
        "A3_fsurprise": vs.sig_fsurprise(st.p, nv),
        "B1_fscore": vs.sig_fscore(st.p, fu),
        "B2_gpoa": vs.sig_gpoa(st.p, fu),
        "B3_bm": vs.sig_bm(st.p, fu),
        "B4_accrual": vs.sig_accrual(st.p, fu),
    }
    sig["C_gpoa_x_flow"] = sig["A1_fnet60_adv"]      # ranked inside the high-gpoa half
    mcap = vs.mcap_frame(st.p, fu)
    ctl = {
        "mom252_21": vs.ctl_mom(st.p),
        "mom126": vs.ctl_mom_mid(st.p),
        "mom21": vs.ctl_mom_fast(st.p),
        "attention": vs.ctl_attention(st.medturn),
        "logmcap": np.log(mcap),
        "vol126": vs.ctl_lowvol(st.p),
    }
    nonfin = fu["is_nonfin"]

    # ---------------- pools --------------------------------------------------
    pools = {
        "A": pool_from(uni_m_full, [has60]),
        "BNF": pool_from(uni_q_full, [nonfin]),
        "BALL": pool_from(uni_q_full, []),
        "C": pool_from(uni_m_full, [has60, nonfin], sig=sig["B2_gpoa"]),
    }
    # a look's pool also requires its own signal to be present
    look_pool = {}
    for lk, spec in LOOKS.items():
        base = pools[spec["pool"]]
        s = sig[lk]
        p = {}
        for d, nm in base.items():
            keep = [x for x in nm if x in s.columns and np.isfinite(s.at[d, x])]
            if spec["pool"] == "C":                 # C also needs the conditioner
                g = sig["B2_gpoa"]
                keep = [x for x in keep if np.isfinite(g.at[d, x])]
            if len(keep) >= MIN_POOL:
                p[d] = keep
        look_pool[lk] = p

    # =====================================================================
    out("\n" + "=" * 100)
    out("SECTION 1 — panel, pools, coverage, split")
    out("=" * 100)
    c = st.p["close"]
    dead = [s for s in c.columns if c[s].last_valid_index() is not None
            and c[s].last_valid_index() < c.index[-1] - pd.Timedelta(days=30)]
    out(f"panel {c.shape[1]} VN equities · {c.shape[0]} sessions "
        f"{c.index[0].date()}..{c.index[-1].date()} · series ending early {len(dead)} "
        f"({len(dead)/c.shape[1]:.0%})")
    out(f"monthly rebalances (top-100) {len(uni_m_full)} "
        f"{dates_m[0].date()}..{dates_m[-1].date()} · quarterly {len(uni_q_full)}")
    out(f"SPLIT  TRAIN {s0.date()}..{cut.date()}   TEST {cut.date()}..{end.date()}")
    out("")
    for name, p in look_pool.items():
        sz = pd.Series({d: len(v) for d, v in p.items()})
        by = sz.groupby(sz.index.year).median()
        out(f"  pool[{name:16s}] rebalances {len(p):3d} "
            f"{min(p).date()}..{max(p).date()}  median size by year: "
            + " ".join(f"{y}:{int(v)}" for y, v in by.items()))
    dropped = {k: len(pools[LOOKS[k]['pool']]) - len(v) for k, v in look_pool.items()}
    out(f"  rebalances dropped for pool < {MIN_POOL}: {dropped}")

    # ---- foreign / fundamental coverage of the FULL top-100 (D1 input) ------
    cov = pd.Series({d: np.mean([1.0 if (s in has60.columns and has60.at[d, s]) else 0.0
                                 for s in v]) for d, v in uni_m_full.items()})
    out("\nforeign coverage of the monthly top-100, by year:")
    out("  " + " ".join(f"{y}:{v:.0%}" for y, v in cov.groupby(cov.index.year).mean().items()))
    covq = pd.Series({d: np.mean([1.0 if (s in nonfin.columns and
                                          np.isfinite(sig['B2_gpoa'].at[d, s])) else 0.0
                                  for s in v]) for d, v in uni_q_full.items()})
    out("gpoa coverage of the quarterly top-100, by year:")
    out("  " + " ".join(f"{y}:{v:.0%}" for y, v in covq.groupby(covq.index.year).mean().items()))

    # =====================================================================
    out("\n" + "=" * 100)
    out("SECTION 2 — benchmarks + null / zero-line per pool (PREREG §7, §8)")
    out("=" * 100)
    ewpool, nulls = {}, {}
    for lk, p in look_pool.items():
        ewpool[lk] = ew_equity(st, p)
    ix_m = vf.index_equity(st.p, max(min(ewpool["A1_fnet60_adv"].index), s0), end)
    ew_top100_m = ew_equity(st, uni_m_full)
    ew_top100_q = ew_equity(st, uni_q_full)

    for lk, p in look_pool.items():
        nulls[lk] = null_distribution(st, p, ewpool[lk], split)
        n = nulls[lk]
        out(f"  null[{lk:16s}] TRAIN mu {n['train_mu']:+7.2%} sd {n['train_sd']:5.2%} | "
            f"TEST mu {n['test_mu']:+7.2%} sd {n['test_sd']:5.2%} | "
            f"TEST-strip mu {n['strip_test_mu']:+7.2%} sd {n['strip_test_sd']:5.2%}")

    out("\nD1 SELECTION GIFT — EW(pool) minus EW(full top-100), same cadence/frictions:")
    for lk, p in look_pool.items():
        ref = ew_top100_m if LOOKS[lk]["freq"] == "M" else ew_top100_q
        a0 = max(ewpool[lk].index[0], s0)
        out(f"  {lk:16s} TRAIN {cagr_ex(ewpool[lk], ref, a0, cut):+7.2%}  "
            f"TEST {cagr_ex(ewpool[lk], ref, cut, end):+7.2%}")
    out(f"\n  reference: EW top-100 monthly  TRAIN {_met(ew_top100_m, s0, cut)['cagr']:+7.2%}"
        f"  TEST {_met(ew_top100_m, cut, end)['cagr']:+7.2%}")
    out(f"             VN-Index               TRAIN {_met(ix_m, s0, cut)['cagr']:+7.2%}"
        f"  TEST {_met(ix_m, cut, end)['cagr']:+7.2%}")

    # =====================================================================
    out("\n" + "=" * 100)
    out("SECTION 3 — the 8 primary looks + mirrors (PREREG §5, §11)")
    out("=" * 100)
    rows, eqs, legs_long, excess_test = [], {}, {}, {}
    for lk in LOOKS:
        p = look_pool[lk]
        cond = sig["B2_gpoa"] if lk == "C_gpoa_x_flow" else None
        lo, sh = legs_for(lk, sig[lk], p, cond=cond)
        res_lo = st.run(lo, FR[PRIMARY])
        res_sh = st.run(sh, FR[PRIMARY])
        eq, eqm = res_lo["equity"], res_sh["equity"]
        eqs[lk] = eq
        eqs[lk + "|mirror"] = eqm
        legs_long[lk] = lo
        r = score(eq, ewpool[lk], ix_m, split, nulls[lk], lk)
        rm = score(eqm, ewpool[lk], ix_m, split, nulls[lk], lk + "|mirror")
        r["filled_share"] = book_filled_share(st, lo)
        rm["filled_share"] = book_filled_share(st, sh)
        r["turn_yr"] = res_lo["turnover_ann"]
        rm["turn_yr"] = res_sh["turnover_ann"]
        r["n_rebal"] = len(lo)
        rm["n_rebal"] = len(sh)
        rows += [r, rm]
        excess_test[lk] = _excess_series(eq, ewpool[lk], cut, end)
        out(f"\n{lk}  (pool {LOOKS[lk]['pool']}, {LOOKS[lk]['freq']}, "
            f"long={'HIGH' if LOOKS[lk]['long_high'] else 'LOW'}, "
            f"{len(lo)} rebalances from {r['train_start']})")
        for tag, rr in (("declared", r), ("mirror  ", rm)):
            out(f"   {tag}  TRAIN ex {rr['train_ex_pool']:+7.2%} (z {rr['train_z_null']:+5.2f})"
                f"   TEST ex {rr['test_ex_pool']:+7.2%} (z {rr['test_z_null']:+5.2f}, "
                f"t {rr['test_t']:+5.2f})   vs INDEX {rr['test_ex_index']:+7.2%}   "
                f"CAGR {rr['test_cagr']:+7.2%}  turn {rr['turn_yr']:.1f}x  "
                f"filled {rr['filled_share']:.1%}")

    if section in ("primary",):
        _dump(rows, scratch)
        return

    # =====================================================================
    out("\n" + "=" * 100)
    out("SECTION 4 — anti-artifact gates R1-R4, G2g, NEUT, per look (PREREG §9)")
    out("=" * 100)
    gate_rows = {}
    for lk in LOOKS:
        p = look_pool[lk]
        s = sig[lk]
        lv_long, _ = vf.quantile_legs(ctl["vol126"], p, q=QUINTILE, long_high=False)
        r1 = gy.membership_overlap(legs_long[lk], lv_long)
        r2a = gy.xs_rank_corr(s, ctl["mom252_21"], p)
        r2b = gy.xs_rank_corr(s, ctl["mom21"], p)
        r3a = gy.xs_rank_corr(s, ctl["attention"], p)
        r3b = gy.xs_rank_corr(s, ctl["logmcap"], p)
        r3c = gy.xs_rank_corr(s, ctl["vol126"], p)
        gate_rows[lk] = dict(R1_lowvol_overlap=r1, R2_mom252=r2a, R2_mom21=r2b,
                             R3_attention=r3a, R3_logmcap=r3b, R3_vol126=r3c)
        out(f"  {lk:16s} R1 lowvol-overlap {r1:5.1%} | R2 mom252 {r2a:+.3f} mom21 {r2b:+.3f}"
            f" | R3 attn {r3a:+.3f} logmcap {r3b:+.3f} vol126 {r3c:+.3f}")

    out("\nG2g PRICE-BASELINE CONTROL — same pool, same cadence, pure-price / attention "
        "quintile books (kill-type 4 if a control reproduces >= 70% of the look's TEST excess)")
    for lk in LOOKS:
        p = look_pool[lk]
        base = rows[[i for i, r in enumerate(rows) if r["look"] == lk][0]]["test_ex_pool"]
        line = [f"  {lk:16s} look TEST ex {base:+7.2%} |"]
        for cname in ("mom126", "mom21", "attention"):
            clo, _ = vf.quantile_legs(ctl[cname], p, q=QUINTILE, long_high=True)
            ce = cagr_ex(st.run(clo, FR[PRIMARY])["equity"], ewpool[lk], cut, end)
            ratio = ce / base if (np.isfinite(base) and abs(base) > 1e-6) else np.nan
            line.append(f" {cname} {ce:+7.2%} ({ratio:+5.0%})")
            gate_rows[lk][f"G2g_{cname}"] = ce
            gate_rows[lk][f"G2g_{cname}_ratio"] = ratio
        out("".join(line))

    out("\nNEUT — rank-OLS residual of the signal on {mom126, mom21, log mcap}, "
        "DOWNGRADE-ONLY (a residual book that lives while the raw book dies is NOT a pass)")
    for lk in LOOKS:
        p = look_pool[lk]
        res = vs.residualize(sig[lk], [ctl["mom126"], ctl["mom21"], ctl["logmcap"]], p)
        rp = {d: [x for x in nm if np.isfinite(res.at[d, x])] for d, nm in p.items()}
        rp = {d: v for d, v in rp.items() if len(v) >= MIN_POOL}
        lo, _ = vf.quantile_legs(res, rp, q=QUINTILE, long_high=LOOKS[lk]["long_high"])
        e = st.run(lo, FR[PRIMARY])["equity"]
        a0 = max(e.index[0], s0)
        etr, ete = cagr_ex(e, ewpool[lk], a0, cut), cagr_ex(e, ewpool[lk], cut, end)
        gate_rows[lk]["NEUT_train_ex"] = etr
        gate_rows[lk]["NEUT_test_ex"] = ete
        out(f"  {lk:16s} residual book  TRAIN ex {etr:+7.2%}   TEST ex {ete:+7.2%}   "
            f"({len(rp)}/{len(p)} rebalances kept)")

    out("\nR4 — long-leg overlap matrix between looks (>80% => merge for DSR)")
    ks = list(LOOKS)
    out("      " + " ".join(f"{k.split('_')[0]:>7s}" for k in ks))
    for a in ks:
        cells = []
        for b in ks:
            v = gy.membership_overlap(legs_long[a], legs_long[b])
            cells.append(f"{v:7.0%}" if np.isfinite(v) else "     --")
        out(f"  {a.split('_')[0]:>4s}" + " ".join(cells))

    # =====================================================================
    out("\n" + "=" * 100)
    out("SECTION 5 — declared battery V1-V14 (PREREG §10) — DOWNGRADE-ONLY")
    out("=" * 100)
    ev = pd.read_csv("data_store/stock_vn/_meta/index_membership.csv")
    ev_dates = pd.to_datetime(ev["effective_date"], errors="coerce")
    near = pd.DataFrame(False, index=cal, columns=st.p["close"].columns)
    pos = {d: i for i, d in enumerate(cal)}
    for symb, d in zip(ev["symbol"], ev_dates):
        if symb not in near.columns or pd.isna(d):
            continue
        i = int(np.searchsorted(cal.to_numpy(), np.datetime64(d)))
        near.iloc[max(i - 10, 0):min(i + 11, len(cal)),
                  near.columns.get_loc(symb)] = True

    net_match = nv - (fo["buy_val_deal"].fillna(0.0) - fo["sell_val_deal"].fillna(0.0))
    sig_v4 = {
        "A1_fnet60_adv": vs.sig_fnet_adv(st.p, net_match),
        "A2_fpersist20": vs.sig_fpersist(st.p, net_match, has),
        "A3_fsurprise": vs.sig_fsurprise(st.p, net_match),
    }
    sig_v4["C_gpoa_x_flow"] = sig_v4["A1_fnet60_adv"]
    sig_v10 = vs.sig_fnet_adv(st.p, nv, win=vs.FNET_ALT, minp=vs.FNET_ALT_MIN)
    sig_v11 = {
        "B1_fscore": vs.sig_fscore(st.p, fu_stat), "B2_gpoa": vs.sig_gpoa(st.p, fu_stat),
        "B3_bm": vs.sig_bm(st.p, fu_stat), "B4_accrual": vs.sig_accrual(st.p, fu_stat),
    }

    bat: dict[str, dict] = {lk: {} for lk in LOOKS}

    def run_variant(lk, pool_, sig_, fr_key=PRIMARY, q=QUINTILE, cond=None):
        lo, _ = legs_for(lk, sig_, pool_, cond=cond, q=q)
        if not lo:
            return float("nan"), None
        eq = st.run(lo, FR[fr_key])["equity"]
        ew = ew_equity(st, pool_, fr_key)
        return cagr_ex(eq, ew, cut, end), eq

    hdr = ("look", "cheap25", "base35", "exp50", "x2_70", "delay+1", "no-idx-evt",
           "top60", "top150", "tercile", "match-only", "lag-stat", "horiz20")
    out("  " + " | ".join(f"{h:>10s}" for h in hdr))
    for lk in LOOKS:
        p = look_pool[lk]
        cond = sig["B2_gpoa"] if lk == "C_gpoa_x_flow" else None
        cells = {}
        for fk in ("cheap25", "base35", "exp50", "x2_70"):
            cells[fk] = run_variant(lk, p, sig[lk], fr_key=fk, cond=cond)[0]
        # V5 delay+1: shift the signal one session later (decide on stale data)
        cells["delay+1"] = run_variant(lk, p, sig[lk].shift(1), cond=(cond.shift(1)
                                       if cond is not None else None))[0]
        # V6 drop names inside +/-10 sessions of an index membership event
        p6 = {d: [s for s in nm if not near.at[d, s]] for d, nm in p.items()}
        p6 = {d: v for d, v in p6.items() if len(v) >= MIN_POOL}
        cells["no-idx-evt"] = run_variant(lk, p6, sig[lk], cond=cond)[0]
        # V7/V8 universe size
        for tag, top in (("top60", 60), ("top150", 150)):
            u = base_universe(st, LOOKS[lk]["freq"], top_n=top)
            masks = {"A": [has60], "BNF": [nonfin], "BALL": [], "C": [has60, nonfin]}
            pp = pool_from(u, masks[LOOKS[lk]["pool"]], sig=sig[lk],
                           min_pool=max(int(MIN_POOL * top / 100), 20))
            if LOOKS[lk]["pool"] == "C":
                pp = {d: [x for x in v if np.isfinite(sig["B2_gpoa"].at[d, x])]
                      for d, v in pp.items()}
                pp = {d: v for d, v in pp.items()
                      if len(v) >= max(int(MIN_POOL * top / 100), 20)}
            cells[tag] = run_variant(lk, pp, sig[lk], cond=cond)[0]
        cells["tercile"] = run_variant(lk, p, sig[lk], q=3, cond=cond)[0]
        cells["match-only"] = (run_variant(lk, p, sig_v4[lk], cond=cond)[0]
                               if lk in sig_v4 else float("nan"))
        if lk in sig_v11:
            p11 = {d: [x for x in nm if np.isfinite(sig_v11[lk].at[d, x])]
                   for d, nm in p.items()}
            p11 = {d: v for d, v in p11.items() if len(v) >= MIN_POOL}
            cells["lag-stat"] = run_variant(lk, p11, sig_v11[lk])[0]
        else:
            cells["lag-stat"] = float("nan")
        cells["horiz20"] = (run_variant(lk, p, sig_v10, cond=cond)[0]
                            if lk in ("A1_fnet60_adv", "C_gpoa_x_flow") else float("nan"))
        bat[lk] = cells
        out(f"  {lk.split('_')[0]:>10s} | " + " | ".join(
            f"{cells[k]:+9.2%}" if np.isfinite(cells[k]) else "      n/a"
            for k in hdr[1:]))

    out("\nV12 — coverage-era breakdown (A/C looks): TEST-window excess is unavailable "
        "pre-2018 by construction, so this is the TRAIN window split in two.")
    for lk in ("A1_fnet60_adv", "A2_fpersist20", "A3_fsurprise", "C_gpoa_x_flow"):
        eq = eqs[lk]
        e1 = cagr_ex(eq, ewpool[lk], max(eq.index[0], s0), pd.Timestamp("2018-01-01"))
        e2 = cagr_ex(eq, ewpool[lk], pd.Timestamp("2018-01-01"), end)
        out(f"  {lk:16s} 2009-2017 (coverage ~70%) {e1:+7.2%}   "
            f"2018-2026 (coverage >=88%) {e2:+7.2%}")

    out("\nV13 — per calendar-year excess vs EW(pool)")
    for lk in LOOKS:
        ya = yearly_full(eqs[lk])
        yb = yearly_full(ewpool[lk])
        d = (ya - yb).dropna()
        out(f"  {lk:16s} " + " ".join(f"{y}:{v:+.0%}" for y, v in d.items()))

    out("\nA4 MODERATOR — room tightness terciles on A1 (PREREG §5b). Mechanism test: if "
        "the 'information' channel is real, A1 should be WEAKEST where the room is full.")
    rt = vs.room_tight(fo["room"], st.p["close"].columns)
    p = look_pool["A1_fnet60_adv"]
    prt = {d: [x for x in nm if np.isfinite(rt.at[d, x])] for d, nm in p.items()}
    prt = {d: v for d, v in prt.items() if len(v) >= MIN_POOL}
    for tag, lo_q, hi_q in (("tight (room nearly full)", 0.0, 1 / 3),
                            ("middle", 1 / 3, 2 / 3), ("wide", 2 / 3, 1.0)):
        sub = {}
        for d, nm in prt.items():
            v = rt.loc[d, nm].dropna().rank(pct=True)
            keep = list(v[(v > lo_q) & (v <= hi_q)].index)
            if len(keep) >= 20:
                sub[d] = keep
        lo, _ = vf.quantile_legs(sig["A1_fnet60_adv"], sub, q=3, long_high=True)
        if not lo:
            out(f"  {tag:26s} n/a")
            continue
        eq = st.run(lo, FR[PRIMARY])["equity"]
        ew = ew_equity(st, sub)
        out(f"  {tag:26s} rebalances {len(lo):3d}  TRAIN ex {cagr_ex(eq, ew, max(eq.index[0], s0), cut):+7.2%}"
            f"   TEST ex {cagr_ex(eq, ew, cut, end):+7.2%}")

    out("\nC CONTROL (PREREG §11 bar riêng cho C) — C must beat BOTH its unconditioned "
        "base AND its conditioner alone")
    pc = look_pool["C_gpoa_x_flow"]
    lo_base, _ = vf.quantile_legs(sig["A1_fnet60_adv"], pc, q=QUINTILE, long_high=True)
    eq_base = st.run(lo_base, FR[PRIMARY])["equity"]
    half = {}
    for d, nm in pc.items():
        g = sig["B2_gpoa"].loc[d, nm].dropna()
        med = g.median()
        keep = list(g[g >= med].index)
        if len(keep) >= 20:
            half[d] = keep
    eq_half = st.run(half, FR[PRIMARY])["equity"]
    ewc = ewpool["C_gpoa_x_flow"]
    for tag, e in (("C (double sort)", eqs["C_gpoa_x_flow"]),
                   ("base: A1 flow alone on POOL_C", eq_base),
                   ("conditioner alone: high-gpoa HALF", eq_half)):
        out(f"  {tag:34s} TRAIN ex {cagr_ex(e, ewc, max(e.index[0], s0), cut):+7.2%}   "
            f"TEST ex {cagr_ex(e, ewc, cut, end):+7.2%}")

    # =====================================================================
    out("\n" + "=" * 100)
    out("SECTION 6 — simulator QA (must reproduce the incumbent campaigns' behaviour)")
    out("=" * 100)
    pA = look_pool["A1_fnet60_adv"]
    orc = gy.oracle_signal(st.p, 21)
    lo, _ = vf.quantile_legs(orc, pA, q=QUINTILE, long_high=True)
    eq = st.run(lo, FR[PRIMARY])["equity"]
    out(f"  oracle(+21d) on POOL_A: TEST ex vs EW(pool) {cagr_ex(eq, ewpool['A1_fnet60_adv'], cut, end):+8.1%}"
        "   (signal reaches P&L)")
    for lag in (1, 2, 5):
        fr = Frictions(lag=lag, min_hold=2, limits=True, cost_buy=0.00125, cost_sell=0.00225)
        lo2, _ = vf.quantile_legs(orc, pA, q=QUINTILE, long_high=True)
        e2 = st.run(lo2, fr)["equity"]
        out(f"  oracle lag={lag}: TEST ex {cagr_ex(e2, ewpool['A1_fnet60_adv'], cut, end):+8.1%}"
            "   (must decay monotonically)")
    out("  cost monotonicity is visible in SECTION 5 (cheap25 >= base35 >= exp50 >= x2_70 "
        "for every look).")

    # =====================================================================
    out("\n" + "=" * 100)
    out("SECTION 7 — DSR (PREREG §11-B4, §12) on the daily TEST excess series")
    out("=" * 100)
    from hlbot.backtest.deflated_sharpe import deflated_sharpe_ratio
    # trial Sharpes must be measured on the SAME quantity as SR_hat: the daily EXCESS
    trials8, trials16 = [], []
    for lk in LOOKS:
        ex = excess_test[lk]
        s = float(ex.mean() / ex.std()) if len(ex) > 20 and ex.std() > 0 else 0.0
        trials8.append(s)
        exm = _excess_series(eqs[lk + "|mirror"], ewpool[lk], cut, end)
        sm = float(exm.mean() / exm.std()) if len(exm) > 20 and exm.std() > 0 else 0.0
        trials16 += [s, sm]
    dsr = {}
    for lk in LOOKS:
        ex = list(excess_test[lk].dropna())
        d8 = deflated_sharpe_ratio(ex, trials8, n_trials=8)
        d16 = deflated_sharpe_ratio(ex, trials16, n_trials=16)
        dsr[lk] = (d8, d16)
        out(f"  {lk:16s} SR_hat {d8.sr_hat:+.4f} | n=8  sr0 {d8.sr0:+.4f} PSR {d8.psr_vs_zero:.3f}"
            f" DSR {d8.dsr:.3f} | n=16 sr0 {d16.sr0:+.4f} DSR {d16.dsr:.3f}")

    # =====================================================================
    out("\n" + "=" * 100)
    out("SECTION 8 — PASS-BAR, scored mechanically (PREREG §11)")
    out("=" * 100)
    verdicts = {}
    for lk in LOOKS:
        r = [x for x in rows if x["look"] == lk][0]
        okA, cA = bar_a(r, nulls[lk], bat[lk]["exp50"])
        okB, cB = bar_b(r, bat[lk]["x2_70"], bat[lk]["delay+1"], dsr[lk][0].dsr)
        if cA["train_dead_band"]:
            v = "INCONCLUSIVE (dai chet TRAIN)"
        elif okA and okB:
            v = "PROMISING"
        elif okA:
            v = "TRANSFERS-AS-SIGNAL"
        else:
            v = "KILL"
        verdicts[lk] = v
        r["verdict"] = v
        r["bar_a"] = json.dumps(cA)
        r["bar_b"] = json.dumps(cB)
        # money units (rule 7h): excess per rebalance, in bps, over the TEST window
        per_yr = 12 if LOOKS[lk]["freq"] == "M" else 4
        r["rebal_per_yr"] = per_yr
        r["bps_per_rebal"] = 1e4 * r["test_ex_pool"] / per_yr
        out(f"\n{lk}  ->  {v}")
        out(f"   BAR-A {cA}")
        out(f"   BAR-B {cB}")
        out(f"   money: TEST CAGR {r['test_cagr']:+.2%}/yr · vs pool {r['test_ex_pool']:+.2%}/yr"
            f" · vs VN-Index {r['test_ex_index']:+.2%}/yr · "
            f"{12 if LOOKS[lk]['freq']=='M' else 4} rebalances/yr")

    _dump(rows, scratch, gate_rows, bat, verdicts)
    out(f"\nDONE in {time.time() - t0:.0f}s")


def _dump(rows, scratch, gate_rows=None, bat=None, verdicts=None) -> None:
    df = pd.DataFrame(rows)
    if gate_rows:
        for k, v in gate_rows.items():
            for c, val in v.items():
                df.loc[df["look"] == k, c] = val
    if bat:
        for k, v in bat.items():
            for c, val in v.items():
                df.loc[df["look"] == k, f"V_{c}"] = val
    df.to_csv(os.path.join(HERE, "results.csv"), index=False)
    with open(os.path.join(HERE, "out_run.txt"), "w") as fh:
        fh.write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
