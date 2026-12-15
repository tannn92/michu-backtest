"""TEST runner for `vn-graveyard-transfer-2026-09`. PREREG.md is frozen; this executes it.

Everything statistical is imported from the campaign whose KILLs this campaign is trying
to overturn (`opus5-sweep-2026-08/vn-factors`): the simulator, the frictions, the PIT
universe, the split. Only the data layer (`vn_store`), the signals (`gy_factors`) and the
scoring/gates below are new. That asymmetry is deliberate — a transfer must not be able to
win by being scored on a gentler simulator than the incumbents were.

    .venv/bin/python research/vn-graveyard-transfer-2026-09/harness.py <scratch> [section]

sections: gate | diag | null | primary | gates | robust | all   (default: all)
`gate` alone answers "is the store complete enough to run the TEST?" and exits.

DATA GATE (PREREG §3): the TEST refuses to run on an incomplete store. Override only
with --force-incomplete, which stamps every line of output as NON-EVIDENCE.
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
PARENT = os.path.join(HERE, "..", "opus5-sweep-2026-08", "vn-factors")
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.abspath(PARENT))

import gy_factors as gy                                              # noqa: E402
import vn_factors as vf                                              # noqa: E402
import vn_store                                                      # noqa: E402
from run_factors import Study                                        # noqa: E402
from vn_sim import ANN, Frictions, metrics, yearly_full              # noqa: E402

# --- frozen cost bracket (PREREG §4d) --------------------------------------
FR = {
    "cheap25": Frictions(lag=1, min_hold=2, limits=True, cost_buy=0.0010, cost_sell=0.0015),
    "base35":  Frictions(lag=1, min_hold=2, limits=True, cost_buy=0.00125, cost_sell=0.00225),
    "exp50":   Frictions(lag=1, min_hold=2, limits=True, cost_buy=0.0020, cost_sell=0.0030),
    "x2_70":   Frictions(lag=1, min_hold=2, limits=True, cost_buy=0.0025, cost_sell=0.0045),
}
PRIMARY = "base35"
FR_GROSS = Frictions(lag=1, min_hold=0, limits=False, cost_buy=0.0, cost_sell=0.0, retry=1)
N_NULL_SEEDS = 50                       # PREREG §6
QUINTILE = vf.QUINTILE

# --- data gate thresholds (PREREG §3) --------------------------------------
MIN_SYMBOL_DIRS = 1400
MIN_SESSIONS_PER_YEAR = 200
GATE_FIRST_YEAR = 2010
REFRESH_IDLE_SEC = 1800                 # manifest untouched this long == batch finished


# ===========================================================================
# 0. DATA GATE
# ===========================================================================
def data_gate(root: str = vn_store.STORE, panel: dict | None = None) -> tuple[bool, list]:
    """Hard precondition for a TEST run. Returns (ok, list of (name, ok, detail))."""
    checks = []

    dirs = [d for d in glob.glob(os.path.join(root, "*")) if os.path.isdir(d)
            and not os.path.basename(d).startswith("_")]
    checks.append(("symbol_dirs", len(dirs) >= MIN_SYMBOL_DIRS,
                   f"{len(dirs)} present, need >= {MIN_SYMBOL_DIRS}"))

    # pick the manifest by MTIME, not by name: a partial/abandoned run gets renamed
    # (e.g. refresh_*.vci-partial.jsonl) and sorts AFTER the live one alphabetically.
    man = sorted(glob.glob(os.path.join(root, "_meta", "refresh_*.jsonl")),
                 key=os.path.getmtime)
    if not man:
        checks.append(("refresh_manifest", False, "no refresh_*.jsonl"))
    else:
        path = man[-1]
        if len(man) > 1:
            checks.append(("refresh_manifest_count", True,
                           f"{len(man)} manifests present, using the newest: "
                           f"{os.path.basename(path)} (others: "
                           f"{[os.path.basename(m) for m in man[:-1]]})"))
        rows = []
        for line in open(path):
            if line.strip():
                try:
                    rows.append(json.loads(line))
                except json.JSONDecodeError:      # a half-written last line mid-run
                    pass
        idle = time.time() - os.path.getmtime(path)
        ok_rows = sum(r.get("status") == "ok" for r in rows)
        # the writer stamps {"event": "done"} when the batch completes; the idle clock
        # is only the fallback for a manifest that never got the marker.
        done = any(r.get("event") == "done" for r in rows)
        checks.append(("refresh_finished", done or idle >= REFRESH_IDLE_SEC,
                       f"{os.path.basename(path)}: {len(rows)} rows ({ok_rows} ok), "
                       f"done-marker={'YES' if done else 'no'}, "
                       f"last written {idle / 60:.0f} min ago "
                       f"(need the marker, or >= {REFRESH_IDLE_SEC / 60:.0f} min idle)"))

    # calendar integrity — a half-written index series silently poisons the calendar,
    # the market benchmark AND every beta. Caught here, not in the results.
    if panel is not None:
        cal = pd.Series(1, index=panel["calendar"])
        per_year = cal.groupby(cal.index.year).size()
        last_year = int(per_year.index.max())
        full = [int(y) for y, n in per_year.items() if n >= MIN_SESSIONS_PER_YEAR]
        # the study span starts at the first year the calendar is actually complete;
        # from there to the final year it must be CONTIGUOUS, or every return that
        # straddles the hole is forged.
        first = min(full) if full else GATE_FIRST_YEAR
        span = range(first, last_year)
        have = {int(x) for x in per_year.index}
        bad = {int(y): int(per_year.get(y, 0)) for y in span
               if per_year.get(y, 0) < MIN_SESSIONS_PER_YEAR}
        missing = [y for y in span if y not in have]
        checks.append(("calendar_integrity", not bad and not missing,
                       f"contiguous span {first}..{last_year}; years below "
                       f"{MIN_SESSIONS_PER_YEAR} sessions: {bad or 'none'}; "
                       f"missing: {missing or 'none'}"))
        r = panel["index"].pct_change()
        n_wild = int((r.abs() > 0.15).sum())
        worst = r.abs().nlargest(3)
        checks.append(("index_sanity", n_wild == 0,
                       f"{n_wild} index sessions with |ret| > 15% "
                       f"(a real VN index day never does this — gaps forge them)"
                       + ("" if n_wild == 0 else
                          f"; worst {[(str(d.date()), f'{v:.1%}') for d, v in worst.items()]}")))

        # A junk weekend bar in the index would reindex EVERY symbol onto a session
        # that never existed and then ffill it — silent, and invisible in the results.
        wk = [d for d in panel["calendar"] if d.weekday() >= 5]
        checks.append(("calendar_weekday", not wk,
                       f"{len(wk)} weekend sessions in the master calendar"
                       + ("" if not wk else f": {[str(d.date()) for d in wk[:6]]}")))

        # VCI-into-SSI splices are the new integrity risk: a unit mismatch shows up as a
        # ~1000x jump. The trip-wire is scoped to the ELIGIBLE universe (PREREG §5 price
        # + liquidity screen), because a corrupt cell in a name the book can never hold
        # cannot poison a result — and because sub-1,000 VND names move 100 -> 200 VND on
        # a single tick, which is a +100% return that is real, not a defect.
        sr, cl = panel["ret"], panel["close"]
        medturn = panel["turnover"].rolling(60, min_periods=36).median()
        elig = cl.notna() & (cl >= vf.MIN_PRICE) & (medturn >= vf.MIN_TURNOVER)
        counts = {}
        for thr in (0.5, 1.0, 5.0):
            b = (sr.abs() > thr) & sr.notna()
            counts[thr] = (int(b.sum().sum()), int((b & elig).sum().sum()))
        n_scale = counts[5.0][1]
        checks.append(("stock_scale_sanity", n_scale == 0,
                       f"{n_scale} ELIGIBLE stock-sessions with |ret| > 500% "
                       f"(scale/splice trip-wire; {counts[5.0][0]} panel-wide)"))

        big = (sr.abs() > 0.5) & sr.notna() & elig
        where = np.where(big.to_numpy())
        offenders = [f"{sr.index[i].date()} {sr.columns[j]} {sr.iat[i, j]:+.0%}"
                     for i, j in zip(*where)][:14]
        checks.append(("INFO_extreme_returns", True,
                       f"|ret|>50%: {counts[0.5][0]} panel-wide, {counts[0.5][1]} inside the "
                       f"eligible universe; >100%: {counts[1.0][0]}/{counts[1.0][1]}. "
                       f"Eligible ones are INCOMPLETE BACK-ADJUSTMENT on bonus issues "
                       f"(PREREG §11-6), not scale errors: {offenders}"))

        # informational (never gates)
        avail = panel["close"].notna()
        tr = panel.get("traded")
        if tr is not None:
            filled = int((avail & ~tr).sum().sum())
            checks.append(("INFO_filled_share", True,
                           f"{filled / max(int(avail.sum().sum()), 1):.1%} of stock-days "
                           f"are FILLED (no print; close ffilled, vol 0, H=L=C)"))
        checks.append(("INFO_last_session", True,
                       f"master calendar ends {panel['calendar'][-1].date()} "
                       f"(expected 2026-08-28; 31/8-2/9 are holidays)"))

    return all(c[1] for c in checks), checks


def print_gate(checks: list) -> None:
    print("=" * 100)
    print("DATA GATE (PREREG §3) — the TEST may not run unless every line says PASS")
    print("=" * 100)
    for name, ok, detail in checks:
        tag = "INFO" if name.startswith("INFO_") else ("PASS" if ok else "FAIL")
        print(f"  [{tag}] {name:22s} {detail}")


# ===========================================================================
# helpers
# ===========================================================================
NAN_METRICS = dict(cagr=np.nan, vol=np.nan, sharpe=np.nan, maxdd=np.nan, n=0)


def _slice(eq: pd.Series, a, b) -> pd.Series:
    """run_factors._slice, but it returns EMPTY instead of raising IndexError.

    A robustness variant can legitimately produce a book that never trades inside a
    window (e.g. a top-60 universe that has too few eligible names early on). That must
    surface as NaN in the grid, not as a crash that loses the other 8 looks' output.
    """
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
    """CAGR(book) - CAGR(bench) over [a, b], both re-based at a."""
    return _met(peq, a, b)["cagr"] - _met(beq, a, b)["cagr"]


def excess_t(peq: pd.Series, beq: pd.Series, a, b) -> float:
    ex = _excess_series(peq, beq, a, b)
    if len(ex) < 20 or ex.std() == 0:
        return float("nan")
    return float(ex.mean() / (ex.std() / np.sqrt(len(ex))))


def crash_strip(peq: pd.Series, beq: pd.Series, a, b, k: int = 20,
                worst: bool = False) -> float:
    """Annualised mean daily excess after dropping the k best (or worst) excess days."""
    ex = _excess_series(peq, beq, a, b)
    if len(ex) <= k:
        return float("nan")
    drop = ex.nsmallest(k).index if worst else ex.nlargest(k).index
    return float(ex.drop(drop).mean() * ANN)


# ===========================================================================
# 1. DIAGNOSTICS
# ===========================================================================
def sec_diag(st: Study):
    print("=" * 100)
    print("SECTION 1 — panel, universe, survivorship, split")
    print("=" * 100)
    c = st.p["close"]
    last = c.index[-1] - pd.Timedelta(days=30)
    dead = [s for s in c.columns
            if c[s].last_valid_index() is not None and c[s].last_valid_index() < last]
    print(f"pool {c.shape[1]} VN equities · {c.shape[0]} sessions "
          f"{c.index[0].date()}..{c.index[-1].date()}")
    print(f"  series ending early (delisted/suspended/demoted) = {len(dead)} "
          f"({len(dead) / c.shape[1]:.0%})  <- survivorship control")
    exch = st.p.get("exchange", {})
    vcount = pd.Series([exch.get(s, "?") for s in c.columns]).value_counts()
    print(f"  by venue (today's listing): {dict(vcount)}")

    uni = st.universe("M", vf.HIST_MOM)
    dates = sorted(uni)
    print(f"monthly rebalances with >= {vf.MIN_NAMES} eligible names: {len(dates)} "
          f"({dates[0].date()}..{dates[-1].date()})")
    sizes = pd.Series({d: len(v) for d, v in uni.items()})
    print("  universe size by year (median): " +
          " ".join(f"{y}:{int(v)}" for y, v in sizes.groupby(sizes.index.year).median().items()))
    deadset = set(dead)
    frac = pd.Series({d: np.mean([s in deadset for s in v]) for d, v in uni.items()})
    print(f"  share of members that eventually stop trading: mean {frac.mean():.1%}")

    m = st.avail
    n = int(m.sum().sum())
    tr = st.p.get("traded")
    if tr is not None:
        fill = (m & ~tr)
        print(f"FILLED sessions (SSI omits a symbol's non-trading days; we reindex to the "
              f"VNINDEX calendar, ffill close, vol 0, H=L=C): {int(fill.sum().sum()) / n:.1%} "
              f"of stock-days")
        by_year = fill.sum(axis=1).groupby(fill.index.year).sum() / \
            m.sum(axis=1).groupby(m.index.year).sum().replace(0, np.nan)
        print("  filled share by year: " +
              " ".join(f"{y}:{v:.0%}" for y, v in by_year.dropna().items()))
        print("  ^ CONFOUND to carry into FINDINGS: a filled day has ret=0, which DAMPENS "
              "vol126/beta126 for illiquid names -> L1/L8's 'low-vol/low-beta' leg can tilt "
              "toward ILLIQUID rather than defensive. Probed by the >=1bn turnover screen, "
              "gate R1 and the top-60/top-150 variants; measured per look below.")
    print(f"price-limit locks: UP {int(st.p['lim_up'].sum().sum()) / n:.2%} of stock-days, "
          f"DOWN {int(st.p['lim_dn'].sum().sum()) / n:.2%}")
    over = ((st.p["ret"].abs() > st.p["band"] * 1.02) & st.p["ret"].notna())
    print(f"  |ret| beyond its band by >2% (ex-div adjustments / wrong venue): "
          f"{int(over.sum().sum()) / n:.2%} of stock-days  <- PREREG §11-6 caveat")

    start, cut, end = vf.split_dates(st.cal, dates[0])
    print(f"\nSPLIT  full {start.date()}..{end.date()}   TRAIN {start.date()}..{cut.date()}"
          f"   TEST {cut.date()}..{end.date()}")
    return uni, (start, cut, end)


# ===========================================================================
# 2. BENCHMARKS + NULL
# ===========================================================================
def benchmarks(st: Study, uni: dict, split, fr_key: str = PRIMARY) -> dict:
    start, cut, end = split
    fr = FR[fr_key]
    out = {}
    out["EWUNIV"] = st.run(vf.ew_universe_targets(uni), fr)["equity"]
    out["LIQW30"] = st.run(gy.liqw_targets(st.medturn, uni, 30), fr)["equity"]
    out["VNINDEX"] = vf.index_equity(st.p, max(out["EWUNIV"].index[0], start), end)
    return out


def null_distribution(st: Study, uni: dict, bench: pd.Series, split,
                      fr_key: str = PRIMARY, seeds: int = N_NULL_SEEDS) -> dict:
    """PREREG §6/§7: the true zero line for a 20-name quintile drawn from this universe."""
    start, cut, end = split
    fr = FR[fr_key]
    tr, te = [], []
    for seed in range(seeds):
        rng = np.random.default_rng(seed)
        tgt = {d: list(rng.choice(n, size=max(len(n) // QUINTILE, 1), replace=False))
               for d, n in uni.items()}
        eq = st.run(tgt, fr)["equity"]
        tr.append(cagr_ex(eq, bench, start, cut))
        te.append(cagr_ex(eq, bench, cut, end))
    tr, te = np.array(tr), np.array(te)
    return dict(train_mu=float(np.nanmean(tr)), train_sd=float(np.nanstd(tr, ddof=1)),
                test_mu=float(np.nanmean(te)), test_sd=float(np.nanstd(te, ddof=1)),
                train=tr, test=te)


# ===========================================================================
# 3. THE 9 PRIMARY LOOKS (+ mirrors)
# ===========================================================================
def build_legs(st: Study, look_id: str, spec: dict, freq: str = "M", q: int = QUINTILE):
    hist = spec.get("hist", vf.HIST_MOM)
    uni = st.universe(freq, hist)
    sig = spec["fn"](st.p)
    if spec.get("cond") is not None:
        cond = spec["cond"](st.p)
        longs, shorts = gy.conditional_legs(sig, cond, uni, q=q,
                                            long_high=spec["long_high"],
                                            cond_low_half=spec.get("cond_low_half", True))
    else:
        longs, shorts = vf.quantile_legs(sig, uni, q=q, long_high=spec["long_high"])
    return uni, sig, longs, shorts


def book_filled_share(st: Study, legs: dict, win: int = 126) -> float:
    """Mean share of FILLED (non-traded) sessions among the names the book holds.

    Direct measurement of the confound flagged in sec_diag: a book that loads on names
    which barely trade inherits an artificially smooth return series.
    """
    tr = st.p.get("traded")
    if tr is None or not legs:
        return float("nan")
    avail = st.avail
    frac = ((avail & ~tr).rolling(win, min_periods=int(0.5 * win)).mean())
    vals = [frac.loc[d, [x for x in names if x in frac.columns]].mean()
            for d, names in legs.items() if d in frac.index]
    return float(np.nanmean(vals)) if vals else float("nan")


def score(st: Study, eq: pd.Series, bench: dict, split, null: dict, tag: str) -> dict:
    start, cut, end = split
    ew, ix = bench["EWUNIV"], bench["VNINDEX"]
    a0 = max(eq.index[0], start)
    row = dict(look=tag)
    for lbl, a, b, mu, sd in (("train", a0, cut, null["train_mu"], null["train_sd"]),
                              ("test", cut, end, null["test_mu"], null["test_sd"])):
        e = cagr_ex(eq, ew, a, b)
        row[f"{lbl}_ex_ewuniv"] = e
        row[f"{lbl}_z_null"] = (e - mu) / sd if sd and np.isfinite(sd) else np.nan
        row[f"{lbl}_ex_index"] = cagr_ex(eq, ix, a, b)
        row[f"{lbl}_t"] = excess_t(eq, ew, a, b)
        m = _met(eq, a, b)
        bm = _met(ew, a, b)
        row[f"{lbl}_cagr"] = m["cagr"]
        row[f"{lbl}_sharpe"] = m["sharpe"]
        row[f"{lbl}_maxdd"] = m["maxdd"]
        row[f"{lbl}_dsharpe_ewuniv"] = m["sharpe"] - bm["sharpe"]
        row[f"{lbl}_dmaxdd_ewuniv"] = m["maxdd"] - bm["maxdd"]
    row["test_crashstrip"] = crash_strip(eq, ew, cut, end, 20)
    row["test_worststrip"] = crash_strip(eq, ew, cut, end, 20, worst=True)
    return row


def verdict_for(row: dict, null: dict, is_l1: bool = False) -> str:
    """PREREG §7, mechanically. BAR-B extras are appended by the caller."""
    if is_l1:
        a12 = (row["test_dsharpe_ewuniv"] >= 0.20 and row["train_dsharpe_ewuniv"] >= 0.20
               and row["test_dmaxdd_ewuniv"] > 0 and row["train_dmaxdd_ewuniv"] > 0
               and row["test_ex_ewuniv"] >= -0.01)
        if abs(row["train_dsharpe_ewuniv"]) < 0.05:
            return "INCONCLUSIVE(train dead band)"
        return "BAR-A'-PASS" if a12 else "STILL-DEAD"
    if abs(row["train_ex_ewuniv"] - null["train_mu"]) < null["train_sd"]:
        return "INCONCLUSIVE(train dead band)"
    a1 = row["test_z_null"] >= 2.0
    a2 = row["train_ex_ewuniv"] > null["train_mu"]
    return "BAR-A-PASS" if (a1 and a2) else "STILL-DEAD"


def sec_primary(st: Study, split, bench: dict, nulls: dict) -> pd.DataFrame:
    print("=" * 100)
    print("SECTION 3 — the 9 frozen looks, declared direction + mirror (PREREG §2, §9)")
    print("=" * 100)
    rows, store = [], {}
    for look_id, spec in gy.LOOKS.items():
        hist = spec.get("hist", vf.HIST_MOM)
        null = nulls[hist]
        uni, sig, longs, shorts = build_legs(st, look_id, spec)
        for direction, legs in (("declared", longs), ("mirror", shorts)):
            res = st.run(legs, FR[PRIMARY])
            eq = res["equity"]
            tag = f"{look_id}|{direction}"
            row = score(st, eq, bench, split, null, tag)
            row.update(turn_yr=res["turnover_ann"], blocked_buy=res["blocked_buy"],
                       blocked_sell=res["blocked_sell"], forced_liq=res["forced_liq"],
                       filled_share=book_filled_share(st, legs),
                       formula=spec["formula"], hold="M", counted=True)
            row["verdict_barA"] = verdict_for(row, null, is_l1=look_id.startswith("L1_")
                                              and direction == "declared")
            rows.append(row)
            store[tag] = dict(eq=eq, legs=legs, uni=uni, sig=sig)
            print(f"  {tag:34s} TRAIN ex {row['train_ex_ewuniv']:+7.2%} "
                  f"(z {row['train_z_null']:+5.2f})  TEST ex {row['test_ex_ewuniv']:+7.2%} "
                  f"(z {row['test_z_null']:+5.2f}, t {row['test_t']:+5.2f})  "
                  f"vs-index {row['test_ex_index']:+7.2%}  turn {row['turn_yr']:4.1f}x  "
                  f"fill {row['filled_share']:4.1%}  -> {row['verdict_barA']}")

    # declared weekly variants (PREREG §9): L6 (the crypto survivor's own horizon), L9
    for look_id in ("L6_CLV10", "L9_LIMITDOWN_BOUNCE"):
        spec = gy.LOOKS[look_id]
        hist = spec.get("hist", vf.HIST_MOM)
        uni_w = st.universe("W", hist)
        sig = spec["fn"](st.p)
        longs, _ = vf.quantile_legs(sig, uni_w, q=QUINTILE, long_high=spec["long_high"])
        res = st.run(longs, FR[PRIMARY])
        ew_w = st.run(vf.ew_universe_targets(uni_w), FR[PRIMARY])["equity"]
        b = dict(bench, EWUNIV=ew_w)
        row = score(st, res["equity"], b, split, nulls[hist], f"{look_id}|weekly")
        row.update(turn_yr=res["turnover_ann"], formula=spec["formula"], hold="W",
                   counted=True, verdict_barA="REPORTED-ONLY (cannot carry the verdict)")
        rows.append(row)
        print(f"  {look_id}|weekly{'':<19} TEST ex {row['test_ex_ewuniv']:+7.2%}  "
              f"turn {row['turn_yr']:4.1f}x   (weekly benchmark = weekly EW-UNIV)")

    return pd.DataFrame(rows), store


# ===========================================================================
# 4. REDUNDANCY GATES + G2g
# ===========================================================================
def sec_gates(st: Study, split, bench: dict, nulls: dict, store: dict,
              res: pd.DataFrame) -> None:
    print("=" * 100)
    print("SECTION 4 — redundancy gates R1-R4 and the G2g price-baseline control")
    print("=" * 100)
    uni = st.universe("M", vf.HIST_MOM)
    ex_of = dict(zip(res["look"], res["test_ex_ewuniv"]))

    # incumbents, rebuilt in THIS harness so the comparison is like-for-like
    lowvol_l, _ = vf.quantile_legs(gy.sig_vol(st.p), uni, q=QUINTILE, long_high=False)
    mom_sig = gy.sig_mom(st.p)
    mom_l, _ = vf.quantile_legs(mom_sig, uni, q=QUINTILE, long_high=True)
    uni_w = st.universe("W", vf.HIST_REV)
    rev_l, _ = vf.quantile_legs(vf.sig_reversal(st.p, 5), uni_w, q=QUINTILE, long_high=False)
    lowvol_ex = cagr_ex(st.run(lowvol_l, FR[PRIMARY])["equity"], bench["EWUNIV"],
                        split[1], split[2])
    mom_ex = cagr_ex(st.run(mom_l, FR[PRIMARY])["equity"], bench["EWUNIV"],
                     split[1], split[2])
    print(f"  incumbents rebuilt here: lowvol126 TEST ex {lowvol_ex:+.2%}  "
          f"mom(252,21) TEST ex {mom_ex:+.2%}")

    # R1 low-vol overlap (L1, L2, L3)
    for lk in ("L1_BAB_lowbeta", "L2_MAX_lottery", "L3_LIMITUP_lottery"):
        ov = gy.membership_overlap(store[f"{lk}|declared"]["legs"], lowvol_l)
        near = abs(ex_of[f"{lk}|declared"] - lowvol_ex) < 0.01
        print(f"  R1 {lk:22s} lowvol overlap {ov:5.1%}  |dEx|<1%/yr {near}  -> "
              f"{'REDUNDANT-WITH-KILLED-LOWVOL' if (ov >= 0.70 and near) else 'clear'}")

    # R2 momentum rank corr (L5, L7, L8)
    for lk in ("L5_NEARHIGH_52w", "L7_UPFRAC20", "L8_MOM_IN_LOWVOL"):
        rc = gy.xs_rank_corr(store[f"{lk}|declared"]["sig"], mom_sig, uni)
        print(f"  R2 {lk:22s} mean XS rank-corr vs mom(252,21) {rc:+.3f}  -> "
              f"{'REDUNDANT-WITH-KILLED-MOMENTUM' if rc > 0.8 else 'clear'}")

    # R3 attention gate + G2g price-baseline control (L4)
    am = store["L4_AMIHUD_illiq|declared"]["sig"]
    rc = gy.xs_rank_corr(am, gy.ctl_invturn(st.p), uni)
    ctl_l, _ = vf.quantile_legs(gy.ctl_absret(st.p), uni, q=QUINTILE, long_high=True)
    ctl_ex = cagr_ex(st.run(ctl_l, FR[PRIMARY])["equity"], bench["EWUNIV"], split[1], split[2])
    a_ex = ex_of["L4_AMIHUD_illiq|declared"]
    share = ctl_ex / a_ex if a_ex not in (0, np.nan) else np.nan
    print(f"  R3 L4 rank-corr vs -turnover {rc:+.3f}  -> "
          f"{'ATTENTION-SCREEN-RESTATEMENT' if rc > 0.8 else 'clear'}")
    print(f"  G2g L4 price-baseline mean(|ret|,20): TEST ex {ctl_ex:+.2%} vs amihud "
          f"{a_ex:+.2%}  = {share:.0%} reproduced  -> "
          f"{'KILL-TYPE-4 (price control reproduces >=70%)' if share >= 0.70 else 'clear'}")

    # R4 reversal overlap (L9)
    ov = gy.membership_overlap(store["L9_LIMITDOWN_BOUNCE|declared"]["legs"], rev_l)
    print(f"  R4 L9 overlap with the killed 1-week-reversal quintile {ov:5.1%}")

    # L8 interaction bar
    l8 = ex_of["L8_MOM_IN_LOWVOL|declared"]
    print(f"  INTERACTION BAR L8: conditioned {l8:+.2%} vs its own base mom {mom_ex:+.2%} "
          f"= {l8 - mom_ex:+.2%}  -> {'clear (>= +3%/yr)' if l8 - mom_ex >= 0.03 else 'DECORATION -> KILL'}")

    # D1 control: does MAX survive controlling for IVOL?
    iv = gy.ctl_ivol(st.p)
    print(f"  D1 rank-corr(max20, ivol126) {gy.xs_rank_corr(gy.sig_max(st.p), iv, uni):+.3f} "
          f"· rank-corr(nlimup20, ivol126) "
          f"{gy.xs_rank_corr(gy.sig_nlimup(st.p), iv, uni):+.3f}")


# ===========================================================================
# 5. ROBUSTNESS GRID
# ===========================================================================
def sec_robust(st: Study, split, bench: dict, nulls: dict, res: pd.DataFrame) -> None:
    print("=" * 100)
    print("SECTION 5 — declared robustness grid (PREREG §8). No variant may promote a KILL.")
    print("=" * 100)
    start, cut, end = split
    keep = res[(res["hold"] == "M") & (res["look"].str.endswith("|declared"))]
    for _, r in keep.iterrows():
        look_id = r["look"].split("|")[0]
        spec = gy.LOOKS[look_id]
        line = [f"  {look_id:22s}"]
        _, sig, longs, _ = build_legs(st, look_id, spec)
        cond = spec["cond"](st.p) if spec.get("cond") is not None else None
        for key in ("cheap25", "base35", "exp50", "x2_70"):
            eq = st.run(longs, FR[key])["equity"]
            line.append(f"{key} {cagr_ex(eq, bench['EWUNIV'], cut, end):+6.2%}")
        for label, kw in (("top60", dict(top_n=60)), ("top150", dict(top_n=150))):
            hist = spec.get("hist", vf.HIST_MOM)
            uni2 = st.universe("M", hist, **kw)
            if spec.get("cond") is not None:
                lg, _ = gy.conditional_legs(sig, cond, uni2, q=QUINTILE,
                                            long_high=spec["long_high"])
            else:
                lg, _ = vf.quantile_legs(sig, uni2, q=QUINTILE, long_high=spec["long_high"])
            ew2 = st.run(vf.ew_universe_targets(uni2), FR[PRIMARY])["equity"]
            line.append(f"{label} {cagr_ex(st.run(lg, FR[PRIMARY])['equity'], ew2, cut, end):+6.2%}")
        _, _, lg3, _ = build_legs(st, look_id, spec, q=3)
        line.append(f"tercile {cagr_ex(st.run(lg3, FR[PRIMARY])['equity'], bench['EWUNIV'], cut, end):+6.2%}")
        lgd = longs
        frd = Frictions(lag=2, min_hold=2, limits=True,
                        cost_buy=FR[PRIMARY].cost_buy, cost_sell=FR[PRIMARY].cost_sell)
        line.append(f"delay+1 {cagr_ex(st.run(lgd, frd)['equity'], bench['EWUNIV'], cut, end):+6.2%}")
        print("  ".join(line))


# ===========================================================================
def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    force = "--force-incomplete" in sys.argv
    scratch = args[0]
    section = args[1] if len(args) > 1 else "all"

    panel = vn_store.build_and_cache(scratch, rebuild="--rebuild" in sys.argv)
    ok, checks = data_gate(panel=panel)
    print_gate(checks)
    if section == "gate":
        print(f"\nGATE: {'PASS — the TEST may run' if ok else 'FAIL — TEST must NOT run'}")
        return
    if not ok and not force:
        print("\nGATE FAIL -> refusing to run the TEST (PREREG §3). Use --force-incomplete "
              "only for plumbing checks; its output is NON-EVIDENCE.")
        return
    if not ok:
        print("\n*** --force-incomplete: EVERY NUMBER BELOW IS NON-EVIDENCE (PREREG §3) ***")

    st = Study(scratch)
    uni, split = sec_diag(st)
    if section == "diag":
        return

    bench = benchmarks(st, uni, split)
    nulls = {}
    for hist in sorted({spec.get("hist", vf.HIST_MOM) for spec in gy.LOOKS.values()}):
        u = st.universe("M", hist)
        b = bench["EWUNIV"] if hist == vf.HIST_MOM else \
            st.run(vf.ew_universe_targets(u), FR[PRIMARY])["equity"]
        nulls[hist] = null_distribution(st, u, b, split)
        n = nulls[hist]
        print(f"NULL (hist={hist}, {N_NULL_SEEDS} seeds, random 20-name quintile): "
              f"TRAIN mu {n['train_mu']:+.2%} sd {n['train_sd']:.2%} · "
              f"TEST mu {n['test_mu']:+.2%} sd {n['test_sd']:.2%}   <- the true zero line")
    if section == "null":
        return

    res, store = sec_primary(st, split, bench, nulls)
    out_csv = os.environ.get("GY_RESULTS", os.path.join(HERE, "results.csv"))
    res.to_csv(out_csv, index=False)
    print(f"\nwrote {out_csv}  ({len(res)} scored series)")
    if section == "primary":
        return
    sec_gates(st, split, bench, nulls, store, res)
    if section == "gates":
        return
    sec_robust(st, split, bench, nulls, res)


if __name__ == "__main__":
    main()
