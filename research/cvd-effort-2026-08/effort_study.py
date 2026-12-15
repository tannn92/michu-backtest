"""cvd-effort-2026-08 — conditional-return study of Binance-spot CVD on BTC.

Implements research/cvd-effort-2026-08/PREREG.txt EXACTLY (frozen 2026-08-30).
16 registered cells on the 1d grid (= 32 one-sided directional looks).
Kill-only battery (4h confirm, price placebo, phase, cost x1.5, delay+1,
crash-strip) can only invalidate; it never promotes.

Run: PYTHONPATH=. .venv/bin/python research/cvd-effort-2026-08/effort_study.py
"""
from __future__ import annotations

import os
import sys
from glob import glob

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "..", "alpha-lab"))
from alpha_lib import halving_band, btc_state  # noqa: E402  (alpha-lab phase helpers)

HERE = os.path.dirname(os.path.abspath(__file__))
COST_RT = 6.5e-4              # taker round trip (PREREG §5)
BAR_BPS = 2 * COST_RT         # pass-bar = 2 x costs = 13.0 bps
TRAIN = ("2020-01-01", "2023-12-31")
TEST = ("2024-01-01", "2026-06-30")
KS = (5, 20)
NBOOT = 10_000
RNG = np.random.default_rng(20260830)

pd.set_option("display.width", 240)
pd.set_option("display.max_columns", 60)


# ------------------------------------------------------------------ data
def _read(root: str) -> pd.DataFrame:
    parts = sorted(glob(os.path.join(root, "*.parquet")))
    if not parts:
        raise SystemExit(f"BLOCKED-DATA: no parquet under {root}")
    d = pd.concat([pd.read_parquet(p) for p in parts], ignore_index=True)
    d = d.drop_duplicates(subset=["ts"], keep="last").sort_values("ts")
    idx = pd.to_datetime(d["ts"], unit="ms", utc=True).dt.tz_localize(None)
    return d.set_index(pd.DatetimeIndex(idx)).drop(columns=["ts"])


def load(tf: str) -> pd.DataFrame:
    px = _read(f"data_store/binance/BTC/{tf}")
    eff = _read(f"data_store/effort/BTCUSDT/{tf}")
    j = px.join(eff, how="inner").astype(float)
    return j


# ------------------------------------------------------------------ features
def features(j: pd.DataFrame, flow_col: str = "cvd_delta") -> pd.DataFrame:
    """All PREREG §4 regressors. ``flow_col`` swap = the price-placebo (§7b)."""
    f = pd.DataFrame(index=j.index)
    c = j["close"]
    f["close"] = c
    f["ret"] = c.pct_change()
    flow = j[flow_col] if flow_col in j.columns else f["ret"]
    f["flow"] = flow
    f["F20"] = flow.rolling(20).sum()
    f["Z20"] = (f["F20"] - f["F20"].rolling(250).mean()) / f["F20"].rolling(250).std()
    f["ZD60"] = (flow - flow.rolling(60).mean()) / flow.rolling(60).std()
    f["EFFIC"] = f["ret"].abs().rolling(20).corr(flow.abs())
    f["EFFR"] = f["EFFIC"].rolling(250).rank(pct=True)
    f["HI20"] = c >= c.rolling(20).max()
    f["LO20"] = c <= c.rolling(20).min()
    f["M20"] = c / c.shift(20) - 1.0
    for k in KS:
        f[f"fwd{k}"] = c.shift(-k) / c - 1.0
    return f


# cell name -> (condition fn, price-baseline fn, family)
CELLS: dict[str, tuple] = {
    "E1a_high_negflow": (lambda f: f["HI20"] & (f["F20"] < 0), lambda f: f["HI20"], "E1"),
    "E1a_low_posflow":  (lambda f: f["LO20"] & (f["F20"] > 0), lambda f: f["LO20"], "E1"),
    "E1b_high_zneg":    (lambda f: f["HI20"] & (f["Z20"] < 0), lambda f: f["HI20"], "E1"),
    "E1b_low_zpos":     (lambda f: f["LO20"] & (f["Z20"] > 0), lambda f: f["LO20"], "E1"),
    "E2_thrust_up":     (lambda f: f["ZD60"] > 2, lambda f: pd.Series(True, index=f.index), "E2"),
    "E2_thrust_dn":     (lambda f: f["ZD60"] < -2, lambda f: pd.Series(True, index=f.index), "E2"),
    "E3_loweff_afterup": (lambda f: (f["EFFR"] < 0.20) & (f["M20"] > 0),
                          lambda f: f["M20"] > 0, "E3"),
    "E3_loweff_afterdn": (lambda f: (f["EFFR"] < 0.20) & (f["M20"] < 0),
                          lambda f: f["M20"] < 0, "E3"),
}
# kill-only placebo for E3 (PREREG §7b): the HIGH-efficiency mirror
PLACEBO_E3 = {
    "E3_higheff_afterup": (lambda f: (f["EFFR"] > 0.80) & (f["M20"] > 0), lambda f: f["M20"] > 0),
    "E3_higheff_afterdn": (lambda f: (f["EFFR"] > 0.80) & (f["M20"] < 0), lambda f: f["M20"] < 0),
}


# ------------------------------------------------------------------ stats
def n_clusters(mask: pd.Series, k: int) -> int:
    """Non-overlapping events: a new event counts only if >= k bars since the last."""
    pos = np.flatnonzero(mask.to_numpy())
    n, last = 0, -10 ** 9
    for p in pos:
        if p - last >= k:
            n += 1
            last = p
    return n


def block_bootstrap_p(cond: np.ndarray, base: np.ndarray, fwd: np.ndarray,
                      k: int, nboot: int = NBOOT) -> float:
    """Two-sided p on edge_vs_base via circular block bootstrap, block = 2k bars."""
    ok = ~np.isnan(fwd)
    cond, base, fwd = cond[ok], base[ok], fwd[ok]
    n = len(fwd)
    if n < 50 or cond.sum() < 2 or base.sum() < 2:
        return float("nan")
    L = max(2 * k, 2)
    nb = int(np.ceil(n / L))
    edges = np.empty(nboot)
    edges[:] = np.nan
    chunk = max(50, int(3e6 / max(n, 1)))
    for lo in range(0, nboot, chunk):
        hi = min(lo + chunk, nboot)
        m = hi - lo
        starts = RNG.integers(0, n, size=(m, nb))
        idx = (starts[:, :, None] + np.arange(L)[None, None, :]) % n
        idx = idx.reshape(m, -1)[:, :n]
        c, b, r = cond[idx], base[idx], fwd[idx]
        nc, nbse = c.sum(1), b.sum(1)
        cm = np.where(nc > 0, (r * c).sum(1) / np.maximum(nc, 1), np.nan)
        bm = np.where(nbse > 0, (r * b).sum(1) / np.maximum(nbse, 1), np.nan)
        edges[lo:hi] = cm - bm
    e = edges[~np.isnan(edges)]
    if len(e) == 0:
        return float("nan")
    return float(2 * min((e <= 0).mean(), (e >= 0).mean()))


def ts_pnl(f: pd.DataFrame, mask: pd.Series, k: int, sign: int,
           cost_rt: float = COST_RT, delay: int = 0) -> pd.Series:
    """Diagnostic TS pnl: hold ``sign`` for k bars after each signal (no stacking),
    entry at signal close (+``delay`` bars), 6.5bps round trip on position changes."""
    m = mask.fillna(False).to_numpy()
    n = len(m)
    pos = np.zeros(n)
    on = 0
    for t in range(n):
        if on > 0:
            on -= 1
        if m[t]:
            on = k
        pos[t] = sign if on > 0 else 0.0
    p = pd.Series(pos, index=f.index).shift(1 + delay).fillna(0.0)
    turn = p.diff().abs().fillna(p.abs())
    return p * f["ret"].fillna(0.0) - turn * (cost_rt / 2.0)


def sharpe(pnl: pd.Series, ppy: float) -> float:
    p = pnl.dropna()
    if len(p) < 30 or p.std() == 0:
        return float("nan")
    return float(p.mean() / p.std() * np.sqrt(ppy))


def cell_row(name: str, family: str, f: pd.DataFrame, cfn, bfn, k: int,
             ppy: float, label: str = "", nboot: int = NBOOT) -> dict:
    cond = cfn(f).fillna(False)
    base = bfn(f).fillna(False)
    fwd = f[f"fwd{k}"]
    valid = fwd.notna()
    cond, base = cond & valid, base & valid
    cr, br = fwd[cond], fwd[base]
    nraw = int(cond.sum())
    row = dict(cell=name, family=family, k=k, grid=label, n_raw=nraw,
               n_clusters=n_clusters(cond, k), base_n=int(base.sum()))
    if nraw == 0:
        row.update({c: np.nan for c in
                    ("cond_mean_bps", "cond_med_bps", "hit", "uncond_mean_bps",
                     "base_mean_bps", "edge_uncond_bps", "edge_vs_base_bps",
                     "edge_train_bps", "edge_test_bps", "p_boot", "evt_sharpe",
                     "ts_sharpe_full", "ts_sharpe_train", "ts_sharpe_test", "ts_ann")})
        row["status"] = "BLOCKED-N"
        return row
    all_mean = float(fwd[valid].mean())
    row["cond_mean_bps"] = 1e4 * float(cr.mean())
    row["cond_med_bps"] = 1e4 * float(cr.median())
    row["hit"] = float((cr > 0).mean())
    row["uncond_mean_bps"] = 1e4 * all_mean
    row["base_mean_bps"] = 1e4 * float(br.mean())
    row["edge_uncond_bps"] = row["cond_mean_bps"] - row["uncond_mean_bps"]
    row["edge_vs_base_bps"] = row["cond_mean_bps"] - row["base_mean_bps"]
    for tag, (lo, hi) in (("train", TRAIN), ("test", TEST)):
        sl = slice(lo, hi)
        c2, b2 = cond[sl], base[sl]
        fw = fwd[sl]
        row[f"edge_{tag}_bps"] = (1e4 * (float(fw[c2].mean()) - float(fw[b2].mean()))
                                  if c2.sum() > 0 and b2.sum() > 0 else np.nan)
        row[f"n_{tag}"] = int(c2.sum())
    row["p_boot"] = (block_bootstrap_p(cond.to_numpy(), base.to_numpy(),
                                       fwd.to_numpy(), k, nboot)
                     if nboot > 0 else np.nan)
    ex = cr - float(br.mean())
    nclu_per_yr = row["n_clusters"] / ((f.index[-1] - f.index[0]).days / 365.25)
    row["evt_sharpe"] = (float(ex.mean() / ex.std() * np.sqrt(max(nclu_per_yr, 1e-9)))
                         if ex.std() > 0 else np.nan)
    s = int(np.sign(row["edge_vs_base_bps"])) or 1
    pnl = ts_pnl(f, cfn(f).fillna(False), k, s)
    row["ts_sign"] = s
    row["ts_sharpe_full"] = sharpe(pnl, ppy)
    row["ts_sharpe_train"] = sharpe(pnl.loc[TRAIN[0]:TRAIN[1]], ppy)
    row["ts_sharpe_test"] = sharpe(pnl.loc[TEST[0]:TEST[1]], ppy)
    eq = (1 + pnl.fillna(0)).cumprod()
    yrs = (f.index[-1] - f.index[0]).days / 365.25
    row["ts_ann"] = float(eq.iloc[-1] ** (1 / yrs) - 1)
    p1 = abs(row["edge_vs_base_bps"]) >= 1e4 * BAR_BPS
    p2 = (not np.isnan(row["edge_train_bps"]) and not np.isnan(row["edge_test_bps"])
          and np.sign(row["edge_train_bps"]) == np.sign(row["edge_test_bps"]))
    p3 = nraw >= 100
    row["P1_edge"], row["P2_sign"], row["P3_n"] = p1, p2, p3
    row["status"] = "CONDITIONAL-PASS(pre-P4)" if (p1 and p2 and p3) else "FAIL"
    return row


def phase_table(f: pd.DataFrame, cond: pd.Series, base: pd.Series, k: int) -> pd.DataFrame:
    """Event-level phase breakdown (PREREG §7c): edge_vs_base per halving band and
    per SMA200 state, computed on the SAME event sample (no TS backtest needed)."""
    fwd = f[f"fwd{k}"]
    v = fwd.notna()
    cond, base = cond.fillna(False) & v, base.fillna(False) & v
    band = halving_band(f.index)
    state = btc_state(f["close"])
    rows = []
    for tag, lab in (("halving", band), ("btc_state", state)):
        for val in sorted(set(lab.dropna().unique())):
            m = (lab == val)
            c, b = cond & m, base & m
            if c.sum() < 5:
                continue
            rows.append(dict(axis=tag, phase=str(val), n=int(c.sum()),
                             cond_bps=1e4 * float(fwd[c].mean()),
                             base_bps=1e4 * float(fwd[b].mean()) if b.sum() else np.nan,
                             edge_bps=1e4 * (float(fwd[c].mean()) - float(fwd[b].mean()))
                             if b.sum() else np.nan))
    return pd.DataFrame(rows)


def crash_strip(f: pd.DataFrame, cond: pd.Series, base: pd.Series, k: int,
                drop: int = 20) -> float:
    fwd = f[f"fwd{k}"]
    v = fwd.notna()
    c, b = cond.fillna(False) & v, base.fillna(False) & v
    cr = fwd[c]
    if len(cr) <= drop:
        return float("nan")
    keep = cr.reindex(cr.abs().sort_values(ascending=False).index[drop:])
    return 1e4 * (float(keep.mean()) - float(fwd[b].mean()))


# ------------------------------------------------------------------ main
def main() -> int:
    print("=" * 100)
    print("CAMPAIGN cvd-effort-2026-08 — conditional-return study, PREREG frozen 2026-08-30")
    print("=" * 100)

    j1 = load("1d")
    j4 = load("4h")
    print(f"\nDATA 1d: {len(j1)} bars {j1.index[0].date()} -> {j1.index[-1].date()}"
          f" | cvd_delta non-null {int(j1['cvd_delta'].notna().sum())}")
    print(f"DATA 4h: {len(j4)} bars {j4.index[0]} -> {j4.index[-1]}"
          f" | cvd_delta non-null {int(j4['cvd_delta'].notna().sum())}")
    print(f"TRAIN {TRAIN[0]}..{TRAIN[1]}  TEST {TEST[0]}..{TEST[1]}"
          f"  cost bar = {1e4*BAR_BPS:.1f} bps")

    f1 = features(j1)
    f4 = features(j4)
    f1p = features(j1, flow_col="__price_placebo__")   # flow := bar return (§7b)
    f4p = features(j4, flow_col="__price_placebo__")

    rows = []
    for name, (cfn, bfn, fam) in CELLS.items():
        for k in KS:
            rows.append(cell_row(name, fam, f1, cfn, bfn, k, 365.0, "1d"))
    res = pd.DataFrame(rows)

    show = ["cell", "k", "n_raw", "n_clusters", "cond_mean_bps", "base_mean_bps",
            "edge_uncond_bps", "edge_vs_base_bps", "edge_train_bps", "edge_test_bps",
            "n_train", "n_test", "hit", "p_boot", "ts_sharpe_full", "status"]
    print("\n" + "=" * 100)
    print("TABLE 1 — 16 REGISTERED CELLS (1d grid). edge_vs_base is the decisive column.")
    print("=" * 100)
    print(res[show].round(2).to_string(index=False))

    print("\nPASS-BAR detail (P1 |edge_vs_base|>=13bps, P2 sign(TRAIN)==sign(TEST), P3 n>=100):")
    print(res[["cell", "k", "P1_edge", "P2_sign", "P3_n", "status"]].to_string(index=False))

    # ---- kill-only: price placebo, run on ALL cells (can only kill, never promote)
    print("\n" + "=" * 100)
    print("TABLE 2 — PRICE PLACEBO (kill-only, §7b): identical cells with cvd_delta")
    print("replaced by the bar return. Ratio = placebo_edge / real_edge.")
    print("=" * 100)
    print("NOTE: E3 cells are SKIPPED here — with flow:=ret, EFFIC=corr(|ret|,|ret|)==1")
    print("      identically, so the E3 price placebo is DEGENERATE by construction.")
    print("      The E3 placebo is the HIGH-efficiency mirror printed below (PREREG §7b).")
    prows = []
    for name, (cfn, bfn, fam) in CELLS.items():
        if fam == "E3":
            continue
        for k in KS:
            r = cell_row(name + "@PLACEBO", fam, f1p, cfn, bfn, k, 365.0, "1d")
            real = res[(res.cell == name) & (res.k == k)]["edge_vs_base_bps"].iloc[0]
            r["real_edge_bps"] = real
            r["ratio"] = (r["edge_vs_base_bps"] / real
                          if real not in (0, np.nan) and not np.isnan(real) else np.nan)
            prows.append(r)
    plac = pd.DataFrame(prows)
    print(plac[["cell", "k", "n_raw", "edge_vs_base_bps", "real_edge_bps",
                "ratio"]].round(2).to_string(index=False))

    print("\nE3 HIGH-efficiency mirror (the E3-specific placebo, §7b):")
    hrows = []
    for name, (cfn, bfn) in PLACEBO_E3.items():
        for k in KS:
            hrows.append(cell_row(name, "E3-placebo", f1, cfn, bfn, k, 365.0, "1d"))
    hi = pd.DataFrame(hrows)
    print(hi[["cell", "k", "n_raw", "cond_mean_bps", "base_mean_bps",
              "edge_vs_base_bps", "edge_train_bps", "edge_test_bps"]].round(2).to_string(index=False))

    # ---- 4h confirmation, run on ALL cells (kill-only)
    print("\n" + "=" * 100)
    print("TABLE 3 — 4h GRID (kill-only confirmation, §7a; same k in BARS)")
    print("=" * 100)
    rows4 = []
    for name, (cfn, bfn, fam) in CELLS.items():
        for k in KS:
            rows4.append(cell_row(name, fam, f4, cfn, bfn, k, 365.0 * 6, "4h", nboot=0))
    res4 = pd.DataFrame(rows4)
    print(res4[["cell", "k", "n_raw", "n_clusters", "edge_vs_base_bps",
                "edge_train_bps", "edge_test_bps", "p_boot", "status"]].round(2).to_string(index=False))

    # ---- mandatory phase-breakdown for every look with |ts_sharpe| >= 0.7
    print("\n" + "=" * 100)
    print("TABLE 4 — PHASE BREAKDOWN (mandatory for |Sharpe| >= 0.7, ARCHITECTURE G2c)")
    print("=" * 100)
    trig = res[(res["ts_sharpe_full"].abs() >= 0.7)
               | (res["ts_sharpe_test"].abs() >= 0.7)
               | (res["ts_sharpe_train"].abs() >= 0.7)]
    if trig.empty:
        print("no cell reached |Sharpe| >= 0.7 on any of full/TRAIN/TEST.")
    for _, r in trig.iterrows():
        cfn, bfn, _ = CELLS[r["cell"]]
        k = int(r["k"])
        print(f"\n--- {r['cell']} k={k}  ts_sharpe full/train/test = "
              f"{r['ts_sharpe_full']:.2f}/{r['ts_sharpe_train']:.2f}/{r['ts_sharpe_test']:.2f}"
              f"  (sign={int(r['ts_sign'])}, in-sample-selected sign => biased UP)")
        pt = phase_table(f1, cfn(f1), bfn(f1), k)
        print(pt.round(2).to_string(index=False))
        print(f"    crash-strip (drop 20 largest |fwd|): edge {crash_strip(f1, cfn(f1), bfn(f1), k):.2f} bps"
              f" vs full {r['edge_vs_base_bps']:.2f} bps")
        d1 = ts_pnl(f1, cfn(f1).fillna(False), k, int(r["ts_sign"]), delay=1)
        c15 = ts_pnl(f1, cfn(f1).fillna(False), k, int(r["ts_sign"]), cost_rt=1.5 * COST_RT)
        print(f"    delay+1bar Sharpe {sharpe(d1, 365.0):.2f} | cost x1.5 Sharpe {sharpe(c15, 365.0):.2f}")

    # ---- TS backtests for CONDITIONAL-PASS cells only (PREREG §5)
    print("\n" + "=" * 100)
    print("TABLE 5 — TS BACKTEST (only for CONDITIONAL-PASS cells)")
    print("=" * 100)
    passing = res[res["status"].str.startswith("CONDITIONAL-PASS")]
    if passing.empty:
        print("NO cell reached CONDITIONAL-PASS => no TS backtest run (look not spent).")
    else:
        print(passing[["cell", "k", "ts_sign", "ts_sharpe_full", "ts_sharpe_train",
                       "ts_sharpe_test", "ts_ann"]].round(3).to_string(index=False))

    out = os.path.join(HERE, "results.csv")
    keep = ["cell", "family", "k", "grid", "n_raw", "n_clusters", "n_train", "n_test",
            "cond_mean_bps", "cond_med_bps", "hit", "uncond_mean_bps", "base_mean_bps",
            "edge_uncond_bps", "edge_vs_base_bps", "edge_train_bps", "edge_test_bps",
            "p_boot", "evt_sharpe", "ts_sign", "ts_sharpe_full", "ts_sharpe_train",
            "ts_sharpe_test", "ts_ann", "P1_edge", "P2_sign", "P3_n", "status"]
    allres = pd.concat([res.assign(table="registered_1d"),
                        res4.assign(table="killonly_4h"),
                        plac.assign(table="killonly_price_placebo"),
                        hi.assign(table="killonly_e3_higheff")], ignore_index=True)
    for c in keep:
        if c not in allres.columns:
            allres[c] = np.nan
    allres[["table"] + keep].to_csv(out, index=False)
    print(f"\nwrote {out}  ({len(allres)} rows)")
    return 0


def battery() -> int:
    """PREREG §5-P4 completion + §7 kill-only battery for the CONDITIONAL-PASS cells.

    Everything here can only INVALIDATE a survivor; nothing here can promote a cell
    that failed Table 1, so no search look is spent (PREREG §4 look-count note).
    """
    j1 = load("1d")
    f1 = features(j1)
    print("=" * 100)
    print("BATTERY — P4 phase check + kill-only diagnostics for the CONDITIONAL-PASS cells")
    print("=" * 100)

    # ---- P4 phase breakdown for BOTH conditional-pass cells (Table 4 only printed
    #      the |Sharpe|>=0.7 subset; P4 is required for every CONDITIONAL-PASS cell)
    for k in KS:
        cfn, bfn, _ = CELLS["E3_loweff_afterup"]
        print(f"\n--- P4 PHASE BREAKDOWN  E3_loweff_afterup  k={k} ---")
        print(phase_table(f1, cfn(f1), bfn(f1), k).round(2).to_string(index=False))
        print(f"    crash-strip: {crash_strip(f1, cfn(f1), bfn(f1), k):.2f} bps")

    # ---- bucket monotonicity: is the efficiency AXIS directional at all?
    print("\n" + "=" * 100)
    print("KILL-ONLY 1 — EFFR quintile buckets within the SAME base (M20>0). If the")
    print("axis is informative the forward return should be MONOTONE in EFFR.")
    print("=" * 100)
    for k in KS:
        fwd = f1[f"fwd{k}"]
        m = (f1["M20"] > 0) & fwd.notna() & f1["EFFR"].notna()
        q = pd.qcut(f1["EFFR"][m], 5, labels=[f"Q{i+1}" for i in range(5)])
        g = fwd[m].groupby(q, observed=True).agg(["count", "mean"])
        g["mean_bps"] = 1e4 * g["mean"]
        g["edge_vs_base_bps"] = g["mean_bps"] - 1e4 * float(fwd[m].mean())
        print(f"\nk={k}  base(M20>0) mean = {1e4*float(fwd[m].mean()):.1f} bps, n={int(m.sum())}")
        print(g[["count", "mean_bps", "edge_vs_base_bps"]].round(1).to_string())

    # ---- what does EFFR actually proxy? (mechanism, kill-only)
    print("\n" + "=" * 100)
    print("KILL-ONLY 2 — what is the 'efficiency' series a proxy FOR?")
    print("=" * 100)
    rv20 = f1["ret"].rolling(20).std()
    absm = f1["M20"].abs()
    dvol = (j1["volume"] * j1["close"]).rolling(20).mean()
    flowact = f1["flow"].abs().rolling(20).mean()
    probes = {"realized_vol20": rv20, "abs_M20": absm, "log_dollarvol20": np.log(dvol),
              "mean_abs_cvd_delta20": flowact,
              "rv20_rank250": rv20.rolling(250).rank(pct=True)}
    for nm, s in probes.items():
        rho = f1["EFFR"].rank().corr(s.rank())     # rank-corr without scipy
        print(f"  corr(EFFR, {nm:22s}) = {f1['EFFR'].corr(s):+.3f}   (rank {rho:+.3f})")

    # ---- volatility placebo: swap the CVD-efficiency filter for a pure-price vol filter
    print("\n" + "=" * 100)
    print("KILL-ONLY 3 — VOL PLACEBO. Same cell with (EFFR<0.20) replaced by a")
    print("PURE-PRICE filter (rv20 rank>0.80 / <0.20). If the price filter reproduces")
    print("the edge, the CVD-efficiency axis carries no incremental information.")
    print("=" * 100)
    rvr = rv20.rolling(250).rank(pct=True)
    plac = {
        "VOLPLACEBO_hivol_afterup": (lambda f: (rvr > 0.80) & (f["M20"] > 0)),
        "VOLPLACEBO_lovol_afterup": (lambda f: (rvr < 0.20) & (f["M20"] > 0)),
    }
    rows = []
    for nm, cf in plac.items():
        for k in KS:
            rows.append(cell_row(nm, "placebo", f1, cf, lambda f: f["M20"] > 0, k,
                                 365.0, "1d", nboot=0))
    print(pd.DataFrame(rows)[["cell", "k", "n_raw", "cond_mean_bps", "base_mean_bps",
                              "edge_vs_base_bps", "edge_train_bps",
                              "edge_test_bps"]].round(2).to_string(index=False))

    # ---- economics: is it usable as a LONG-AVOIDANCE overlay, and is that just the franchise?
    print("\n" + "=" * 100)
    print("KILL-ONLY 4 — ECONOMICS of E3_loweff_afterup as a long-only FILTER, and")
    print("redundancy vs the live franchise (SMA200 trend-overlay).")
    print("=" * 100)
    cfn, bfn, _ = CELLS["E3_loweff_afterup"]
    cond = cfn(f1).fillna(False)
    sma200 = f1["close"].rolling(200).mean()
    fran = (f1["close"] > sma200)
    for k in KS:
        fwd = f1[f"fwd{k}"]
        m = (f1["M20"] > 0) & fwd.notna()
        c = cond & m
        comp = m & ~cond
        print(f"\nk={k}: base(M20>0) n={int(m.sum())} mean={1e4*float(fwd[m].mean()):.1f}bps"
              f" | LOW-EFF n={int(c.sum())} mean={1e4*float(fwd[c].mean()):.1f}bps"
              f" | COMPLEMENT n={int(comp.sum())} mean={1e4*float(fwd[comp].mean()):.1f}bps")
    ret = f1["ret"].fillna(0.0)
    def eq_stats(pos, nm):
        p = pos.shift(1).fillna(0.0)
        pnl = p * ret - p.diff().abs().fillna(p.abs()) * (COST_RT / 2)
        yrs = (f1.index[-1] - f1.index[0]).days / 365.25
        eq = (1 + pnl).cumprod()
        dd = float((eq / eq.cummax() - 1).min())
        print(f"  {nm:34s} Sharpe {sharpe(pnl, 365.0):+.2f}  ann "
              f"{float(eq.iloc[-1] ** (1/yrs) - 1):+.2%}  maxDD {dd:+.1%}  "
              f"exposure {float(p.abs().mean()):.2f}")
        return pnl
    print("\n  long-only overlays over the whole 2020-2026 sample (6.5bps RT charged):")
    eq_stats(pd.Series(1.0, index=f1.index), "buy-and-hold")
    eq_stats(fran.astype(float), "franchise: close>SMA200")
    eq_stats((fran & ~cond).astype(float), "franchise MINUS low-eff days")
    eq_stats((~cond).astype(float), "always-long MINUS low-eff days")
    ov = float((cond & fran).sum()) / max(float(cond.sum()), 1)
    print(f"\n  overlap: P(close>SMA200 | low-eff & M20>0) = {ov:.2f}"
          f" ; P(close>SMA200) = {float(fran.mean()):.2f}")
    print(f"  corr(low-eff indicator, franchise indicator) = "
          f"{cond.astype(float).corr(fran.astype(float)):+.3f}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "battery":
        raise SystemExit(battery())
    raise SystemExit(main())
