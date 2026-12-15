"""flush-reversal-2026-08 — does post-drop reversal exist only after FORCED flow?

Implements research/flush-reversal-2026-08/PREREG.txt EXACTLY (frozen 2026-08-30,
before any forward return was computed).

Event  : 4h bar with ret <= -2 * sigma60(shift 1)          [PIT, self-excluded]
Split  : dOI = (oi[t+1] - oi[t-1]) / oi[t-1]   `oi` = BASE units (oi_value banned)
         FLUSH  dOI <= -2%  (primary) / -3% (sensitivity)
         INTACT dOI >= -0.5%
Anchor : CLOSE OF BAR t+1 (the first moment dOI is known) — no look-ahead.
Outcome: forward 6h / 24h / 72h return off the 1h close series (exact refinement
         of the 4h grid; verified identical at shared points).
Verdict: MECHANISM-CONFIRMED iff gap >= +26.0 bps, same sign both halves,
         n >= 40 per cell (full AND per half), and the kill-only battery holds.

Run: PYTHONPATH=. .venv/bin/python research/flush-reversal-2026-08/flush_study.py
"""
from __future__ import annotations

import os
import sys
from glob import glob

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "..", "alpha-lab"))
from alpha_lib import halving_band, btc_state  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
COST_RT = 13.0e-4                 # PREREG §5: 13.0 bps round trip
BAR = 2 * COST_RT                 # PRIMARY BAR = 26.0 bps
BAR_SOFT = COST_RT                # secondary marker only (13.0 bps)
BAR_COST15 = 1.5 * BAR            # kill-only (d): 39.0 bps
SPLIT = pd.Timestamp("2024-01-01")
HORIZONS_H = (6, 24, 72)          # hours
THR_FLUSH = -0.02                 # primary
THR_FLUSH3 = -0.03                # sensitivity
THR_INTACT = -0.005
NBOOT = 10_000
RNG = np.random.default_rng(20260830)

pd.set_option("display.width", 250)
pd.set_option("display.max_columns", 60)
pd.set_option("display.max_rows", 400)


# ------------------------------------------------------------------ data
def _read(root: str) -> pd.DataFrame:
    parts = sorted(glob(os.path.join(root, "*.parquet")))
    if not parts:
        raise SystemExit(f"BLOCKED-DATA: no parquet under {root}")
    d = pd.concat([pd.read_parquet(p) for p in parts], ignore_index=True)
    d = d.drop_duplicates(subset=["ts"], keep="last").sort_values("ts")
    idx = pd.to_datetime(d["ts"], unit="ms", utc=True).dt.tz_localize(None)
    return d.set_index(pd.DatetimeIndex(idx)).drop(columns=["ts"])


def price_by_close_time() -> pd.Series:
    """1h close series RE-INDEXED BY WALL-CLOCK CLOSE TIME (index = open + 1h).

    Store convention: index = bar OPEN. So close_1h[X] is the price at X+1h.
    Re-indexing makes `px[T]` literally "the price at time T", which is what the
    anchor / horizon arithmetic needs.
    """
    p = _read("data_store/binance/BTC/1h")["close"].astype(float)
    p.index = p.index + pd.Timedelta(hours=1)
    return p[~p.index.duplicated(keep="last")].sort_index()


def build(tf: str) -> pd.DataFrame:
    """Joined frame on the `tf` grid with event flag, dOI and the placebo axes."""
    px = _read(f"data_store/binance/BTC/{tf}")
    eff = _read(f"data_store/effort/BTCUSDT/{tf}")
    j = px.join(eff, how="inner").astype(float)
    step = pd.Timedelta(hours=4) if tf == "4h" else pd.Timedelta(days=1)
    f = pd.DataFrame(index=j.index)
    c, oi, vol = j["close"], j["oi"], j["volume"]
    f["close"] = c
    f["oi"] = oi
    f["ret"] = c.pct_change()
    f["sigma"] = f["ret"].rolling(60).std().shift(1)          # PIT, self-excluded
    f["z"] = f["ret"] / f["sigma"]
    oi_safe = oi.where(oi > 0)                                # 10 exact zeros -> NaN
    f["dOI"] = (oi_safe.shift(-1) - oi_safe.shift(1)) / oi_safe.shift(1)
    # placebo axes over the SAME t..t+1 window (kill-only, PREREG §7b/§7c)
    f["p2"] = c.shift(-1) / c.shift(1) - 1.0
    vbase_m = vol.rolling(60).mean().shift(1)
    vbase_s = vol.rolling(60).std().shift(1)
    f["v2z"] = ((vol + vol.shift(-1)) / 2.0 - vbase_m) / vbase_s
    f = f.replace([np.inf, -np.inf], np.nan)
    f["anchor"] = f.index + 2 * step                          # close of bar t+1
    f["anchor_d1"] = f.index + 3 * step                       # kill-only (d): +1 bar
    f["anchor_self"] = f.index + step                         # B2: the bar's OWN close
    f["event"] = f["z"] <= -2.0
    return f


def fwd(anchors: pd.Series, px: pd.Series, hours: int) -> pd.Series:
    """Forward return over `hours` from each anchor wall-clock time."""
    a = px.reindex(anchors.values).to_numpy()
    b = px.reindex((anchors + pd.Timedelta(hours=hours)).values).to_numpy()
    return pd.Series(b / a - 1.0, index=anchors.index)


# ------------------------------------------------------------------ stats
def n_clusters(positions: np.ndarray, k: int) -> int:
    n, last = 0, -10 ** 9
    for p in positions:
        if p - last >= k:
            n += 1
            last = p
    return n


def describe(r: pd.Series, positions: np.ndarray, k_bars: int,
             years: float) -> dict:
    r = r.dropna()
    if len(r) == 0:
        return dict(n=0, n_clusters=0, mean_bps=np.nan, median_bps=np.nan,
                    hit=np.nan, std_bps=np.nan, sharpe_ev=np.nan)
    per_yr = len(r) / years if years > 0 else np.nan
    sh = (r.mean() / r.std() * np.sqrt(per_yr)) if r.std() > 0 else np.nan
    return dict(n=len(r), n_clusters=n_clusters(positions, k_bars),
                mean_bps=round(float(r.mean()) * 1e4, 2),
                median_bps=round(float(r.median()) * 1e4, 2),
                hit=round(float((r > 0).mean()), 3),
                std_bps=round(float(r.std()) * 1e4, 1),
                sharpe_ev=round(float(sh), 2) if sh == sh else np.nan)


def block_bootstrap_gap(mask_a: np.ndarray, mask_b: np.ndarray,
                        fwd_arr: np.ndarray, k_bars: int) -> float:
    """Two-sided p on mean(A)-mean(B) via circular block bootstrap over BARS."""
    ok = ~np.isnan(fwd_arr)
    a, b, y = mask_a & ok, mask_b & ok, np.nan_to_num(fwd_arr)
    n = len(y)
    if a.sum() < 5 or b.sum() < 5:
        return float("nan")
    obs = y[a].mean() - y[b].mean()
    L = max(2 * k_bars, 2)
    nb = int(np.ceil(n / L))
    offs = np.arange(L)
    out = np.empty(NBOOT)
    step = max(1, int(5e6 // (nb * L)))
    for i0 in range(0, NBOOT, step):
        m = min(step, NBOOT - i0)
        s = RNG.integers(0, n, size=(m, nb))
        idx = (s[:, :, None] + offs[None, None, :]).reshape(m, -1) % n
        idx = idx[:, :n]
        ya, aa, bb = y[idx], a[idx], b[idx]
        na, nbm = aa.sum(1), bb.sum(1)
        ma = np.where(na > 0, (ya * aa).sum(1) / np.maximum(na, 1), np.nan)
        mb = np.where(nbm > 0, (ya * bb).sum(1) / np.maximum(nbm, 1), np.nan)
        out[i0:i0 + len(s)] = ma - mb
    d = out[~np.isnan(out)] - np.nanmean(out)
    if len(d) < 100:
        return float("nan")
    return float((np.abs(d) >= abs(obs)).mean())


# ------------------------------------------------------------------ study
ROWS: list[dict] = []


def add(grid, cell, h, sample, d, extra=None):
    row = dict(grid=grid, cell=cell, horizon_h=h, sample=sample)
    row.update(d)
    row.update(extra or {})
    ROWS.append(row)
    return row


def run_grid(tf: str, label: str, horizons: tuple, px: pd.Series,
             primary: bool) -> dict:
    f = build(tf)
    bars_per_h = 4 if tf == "4h" else 24
    usable = f[["ret", "sigma", "dOI"]].notna().all(axis=1)
    f = f[usable]
    pos_of = {ts: i for i, ts in enumerate(f.index)}
    years = (f.index[-1] - f.index[0]).days / 365.25
    yr_h1 = (min(f.index[-1], SPLIT) - f.index[0]).days / 365.25
    yr_h2 = max((f.index[-1] - max(f.index[0], SPLIT)).days / 365.25, 1e-9)
    ev = f[f["event"]]
    print(f"\n{'='*100}\nGRID {label}: usable bars={len(f)}  "
          f"{f.index[0]} -> {f.index[-1]}  ({years:.2f} yr)")
    print(f"DROP EVENTS (ret <= -2*sigma60): n={len(ev)} "
          f"({len(ev)/len(f)*100:.2f}% of bars)   per-year "
          f"{ev.groupby(ev.index.year).size().to_dict()}")

    cells = {
        "FLUSH": ev["dOI"] <= THR_FLUSH,
        "INTACT": ev["dOI"] >= THR_INTACT,
        "FLUSH3": ev["dOI"] <= THR_FLUSH3,
        "MIDDLE": (ev["dOI"] > THR_FLUSH) & (ev["dOI"] < THR_INTACT),
        "AFTERDROP_ALL": pd.Series(True, index=ev.index),
    }
    for nm, m in cells.items():
        h1 = int(m[ev.index < SPLIT].sum())
        print(f"  cell {nm:<14} n={int(m.sum()):>4}  HALF-1={h1:>3}  "
              f"HALF-2={int(m.sum())-h1:>3}   "
              f"mean event-bar ret={ev.loc[m,'ret'].mean()*1e4:>8.1f} bps  "
              f"mean dOI={ev.loc[m,'dOI'].mean()*100:>6.2f}%")

    out = {}
    for h in horizons:
        k_bars = max(1, int(np.ceil(h / bars_per_h)))
        r_ev = fwd(ev["anchor"], px, h)
        r_all = fwd(f["anchor_self"], px, h)       # B2 all-bars (own bar close)
        r_d1 = fwd(ev["anchor_d1"], px, h)         # kill-only (d) entry delay
        print(f"\n--- {label} horizon {h}h (k={k_bars} bars) "
              f"-------------------------------------------------")
        # B2 all-bars reference
        dall = describe(r_all, np.arange(len(f)), k_bars, years)
        add(label, "B2_ALLBARS", h, "FULL", dall)
        print(f"  B2 all-bars   n={dall['n']:>6}  mean={dall['mean_bps']:>8.2f}  "
              f"median={dall['median_bps']:>8.2f}  hit={dall['hit']}")

        stat = {}
        for nm, m in cells.items():
            idx = ev.index[m]
            p = np.array([pos_of[t] for t in idx])
            for sample, sel in (("FULL", idx),
                                ("HALF1", idx[idx < SPLIT]),
                                ("HALF2", idx[idx >= SPLIT])):
                pp = np.array([pos_of[t] for t in sel])
                yrs = {"FULL": years, "HALF1": yr_h1, "HALF2": yr_h2}[sample]
                d = describe(r_ev.reindex(sel), pp, k_bars, yrs)
                add(label, nm, h, sample, d)
                if sample == "FULL":
                    stat[nm] = d
                    print(f"  {nm:<14} n={d['n']:>4} clus={d['n_clusters']:>4}  "
                          f"mean={d['mean_bps']:>8.2f}  median={d['median_bps']:>8.2f}"
                          f"  hit={d['hit']:.3f}  std={d['std_bps']:>7.1f}  "
                          f"Sh_ev={d['sharpe_ev']}")
                else:
                    print(f"    {nm:<12} {sample}  n={d['n']:>4}  "
                          f"mean={d['mean_bps']:>8.2f}  median={d['median_bps']:>8.2f}"
                          f"  hit={d['hit']}")
            # entry-delay variant (kill-only) — FULL only
            dd = describe(r_d1.reindex(idx), p, k_bars, years)
            add(label, nm, h, "FULL_DELAY1", dd)

        # ---- the registered gaps
        fwd_bar = np.full(len(f), np.nan)
        fwd_bar[[pos_of[t] for t in ev.index]] = r_ev.to_numpy()
        for gname, a_nm, b_nm in (("GAP_FLUSH_minus_INTACT", "FLUSH", "INTACT"),
                                  ("GAP_FLUSH3_minus_INTACT", "FLUSH3", "INTACT"),
                                  ("GAP_FLUSH_minus_AFTERDROP", "FLUSH", "AFTERDROP_ALL"),
                                  ("GAP_INTACT_minus_AFTERDROP", "INTACT", "AFTERDROP_ALL")):
            ma = np.zeros(len(f), bool); mb = np.zeros(len(f), bool)
            ma[[pos_of[t] for t in ev.index[cells[a_nm]]]] = True
            mb[[pos_of[t] for t in ev.index[cells[b_nm]]]] = True
            gap = stat[a_nm]["mean_bps"] - stat[b_nm]["mean_bps"]
            gmed = stat[a_nm]["median_bps"] - stat[b_nm]["median_bps"]
            se = np.sqrt(stat[a_nm]["std_bps"] ** 2 / max(stat[a_nm]["n"], 1)
                         + stat[b_nm]["std_bps"] ** 2 / max(stat[b_nm]["n"], 1))
            t_naive = gap / se if se > 0 else np.nan
            p_b = block_bootstrap_gap(ma, mb, fwd_bar, k_bars) if primary else np.nan
            g1 = g2 = np.nan
            for sample in ("HALF1", "HALF2"):
                sa = [r for r in ROWS if r["grid"] == label and r["horizon_h"] == h
                      and r["sample"] == sample and r["cell"] == a_nm][0]
                sb = [r for r in ROWS if r["grid"] == label and r["horizon_h"] == h
                      and r["sample"] == sample and r["cell"] == b_nm][0]
                v = sa["mean_bps"] - sb["mean_bps"]
                if sample == "HALF1":
                    g1, n1a, n1b = v, sa["n"], sb["n"]
                else:
                    g2, n2a, n2b = v, sa["n"], sb["n"]
            add(label, gname, h, "FULL",
                dict(n=stat[a_nm]["n"], n_clusters=stat[a_nm]["n_clusters"],
                     mean_bps=round(gap, 2), median_bps=round(gmed, 2),
                     hit=np.nan, std_bps=np.nan, sharpe_ev=np.nan),
                dict(p_boot=round(p_b, 5) if p_b == p_b else np.nan,
                     t_naive=round(float(t_naive), 2),
                     gap_half1=round(g1, 2), gap_half2=round(g2, 2),
                     n_half1=f"{n1a}/{n1b}", n_half2=f"{n2a}/{n2b}",
                     pass_bar26=bool(gap >= BAR * 1e4),
                     sign_consistent=bool(np.sign(g1) == np.sign(g2))))
            print(f"  >> {gname:<28} FULL={gap:>8.2f} bps  (median {gmed:>7.2f})  "
                  f"HALF1={g1:>8.2f} [{n1a}/{n1b}]  HALF2={g2:>8.2f} [{n2a}/{n2b}]"
                  f"  t={t_naive:>5.2f}"
                  f"  p_boot={p_b if p_b == p_b else float('nan'):.4f}"
                  f"  BAR26={'PASS' if gap >= BAR*1e4 else 'fail'}")
        out[h] = stat
    return dict(frame=f, events=ev, cells=cells, pos_of=pos_of, years=years,
                stat=out)


def delay_and_cost_battery(label: str, horizons: tuple):
    """KILL-ONLY §7d: entry delay +1 bar and the cost x1.5 bar (39.0 bps)."""
    print(f"\n--- KILL-ONLY ENTRY-DELAY +1 BAR / COST x1.5 ({label}) ---")
    for h in horizons:
        def get(cell, sample):
            return [r for r in ROWS if r["grid"] == label and r["horizon_h"] == h
                    and r["sample"] == sample and r["cell"] == cell][0]["mean_bps"]
        g0 = get("FLUSH", "FULL") - get("INTACT", "FULL")
        gd = get("FLUSH", "FULL_DELAY1") - get("INTACT", "FULL_DELAY1")
        ROWS.append(dict(grid=label, cell="GAP_ENTRY_DELAY1", horizon_h=h,
                         sample="FULL", n=np.nan, n_clusters=np.nan,
                         mean_bps=round(gd, 2), median_bps=np.nan, hit=np.nan,
                         std_bps=np.nan, sharpe_ev=np.nan))
        print(f"  h={h:>2}h  gap as-registered = {g0:>8.2f} bps  |  entry +1 bar = "
              f"{gd:>8.2f} bps  |  bar26 {'PASS' if g0 >= BAR*1e4 else 'fail'}"
              f" / delayed {'PASS' if gd >= BAR*1e4 else 'fail'}"
              f" / cost-x1.5 bar 39.0 {'PASS' if g0 >= BAR_COST15*1e4 else 'fail'}")


def placebos(st: dict, px: pd.Series, label: str, horizons: tuple):
    """KILL-ONLY §7b/§7c: matched-count splits on pure price / pure volume."""
    ev, f, pos_of, years = st["events"], st["frame"], st["pos_of"], st["years"]
    n_a = int(st["cells"]["FLUSH"].sum())
    n_b = int(st["cells"]["INTACT"].sum())
    order_p = ev["p2"].rank(method="first")           # low p2 = the FLUSH twin
    order_v = ev["v2z"].rank(method="first")          # high v2z = the FLUSH twin
    sets = {
        "PLACEBO_PRICE_LOW": order_p <= n_a,
        "PLACEBO_PRICE_HIGH": order_p > (len(ev) - n_b),
        "PLACEBO_VOL_HIGH": order_v > (len(ev) - n_a),
        "PLACEBO_VOL_LOW": order_v <= n_b,
    }
    print(f"\n--- KILL-ONLY PLACEBOS ({label}); matched counts "
          f"FLUSH-twin n={n_a}, INTACT-twin n={n_b} ---")
    print(f"    overlap FLUSH & PRICE_LOW = "
          f"{int((st['cells']['FLUSH'] & sets['PLACEBO_PRICE_LOW']).sum())}/{n_a}; "
          f"FLUSH & VOL_HIGH = "
          f"{int((st['cells']['FLUSH'] & sets['PLACEBO_VOL_HIGH']).sum())}/{n_a}")
    for h in horizons:
        k = max(1, int(np.ceil(h / 4)))
        r = fwd(ev["anchor"], px, h)
        vals = {}
        for nm, m in sets.items():
            idx = ev.index[m]
            d = describe(r.reindex(idx), np.array([pos_of[t] for t in idx]), k, years)
            add(label, nm, h, "FULL", d)
            vals[nm] = d["mean_bps"]
        gp = vals["PLACEBO_PRICE_LOW"] - vals["PLACEBO_PRICE_HIGH"]
        gv = vals["PLACEBO_VOL_HIGH"] - vals["PLACEBO_VOL_LOW"]
        oi_gap = [r for r in ROWS if r["grid"] == label and r["horizon_h"] == h
                  and r["sample"] == "FULL"
                  and r["cell"] == "GAP_FLUSH_minus_INTACT"][0]["mean_bps"]
        rep_p = gp / oi_gap if oi_gap else np.nan
        rep_v = gv / oi_gap if oi_gap else np.nan
        add(label, "GAP_PLACEBO_PRICE", h, "FULL",
            dict(n=n_a, n_clusters=np.nan, mean_bps=round(gp, 2),
                 median_bps=np.nan, hit=np.nan, std_bps=np.nan, sharpe_ev=np.nan))
        add(label, "GAP_PLACEBO_VOL", h, "FULL",
            dict(n=n_a, n_clusters=np.nan, mean_bps=round(gv, 2),
                 median_bps=np.nan, hit=np.nan, std_bps=np.nan, sharpe_ev=np.nan))
        print(f"  h={h:>2}h  OI gap = {oi_gap:>8.2f} | price-placebo gap = {gp:>8.2f} bps "
              f"(reproduces {rep_p*100:>6.1f}% -> {'KILL type 4' if rep_p >= 0.70 else 'ok'})"
              f" | volume-placebo gap = {gv:>8.2f} bps (reproduces {rep_v*100:>6.1f}%"
              f" -> {'KILL type 4' if rep_v >= 0.70 else 'ok'})")


def crash_strip_and_clusters(st: dict, px: pd.Series, label: str, horizons: tuple):
    """KILL-ONLY §7e/§7f: drop the 20 largest |fwd| events; cluster-dedupe."""
    ev, pos_of, years = st["events"], st["pos_of"], st["years"]
    fl, it = st["cells"]["FLUSH"], st["cells"]["INTACT"]
    print(f"\n--- KILL-ONLY CRASH-STRIP + CLUSTER-DEDUPE ({label}) ---")
    for h in horizons:
        k = max(1, int(np.ceil(h / 4)))
        r = fwd(ev["anchor"], px, h)
        pool = ev.index[fl | it]
        drop = r.reindex(pool).abs().sort_values(ascending=False).head(20).index
        a = r.reindex(ev.index[fl].difference(drop)).mean()
        b = r.reindex(ev.index[it].difference(drop)).mean()
        gs = (a - b) * 1e4
        # cluster dedupe: keep the first event of each >=k-bar cluster, per cell
        def first_of_clusters(idx):
            keep, last = [], -10 ** 9
            for t in idx:
                p = pos_of[t]
                if p - last >= k:
                    keep.append(t)
                    last = p
            return pd.DatetimeIndex(keep)
        ca = r.reindex(first_of_clusters(ev.index[fl])).mean()
        cb = r.reindex(first_of_clusters(ev.index[it])).mean()
        gc = (ca - cb) * 1e4
        add(label, "GAP_CRASHSTRIP20", h, "FULL",
            dict(n=int(fl.sum()) , n_clusters=np.nan, mean_bps=round(gs, 2),
                 median_bps=np.nan, hit=np.nan, std_bps=np.nan, sharpe_ev=np.nan))
        add(label, "GAP_CLUSTER_DEDUPE", h, "FULL",
            dict(n=len(first_of_clusters(ev.index[fl])), n_clusters=np.nan,
                 mean_bps=round(gc, 2), median_bps=np.nan, hit=np.nan,
                 std_bps=np.nan, sharpe_ev=np.nan))
        print(f"  h={h:>2}h  crash-strip-20 gap = {gs:>8.2f} bps   "
              f"cluster-dedupe gap = {gc:>8.2f} bps "
              f"(n {len(first_of_clusters(ev.index[fl]))}/"
              f"{len(first_of_clusters(ev.index[it]))})")


def phase_breakdown(st: dict, px: pd.Series, label: str, horizons: tuple):
    """MANDATORY §5/§7g: halving_band x btc_state on the primary event set."""
    ev, pos_of, years = st["events"], st["pos_of"], st["years"]
    daily_close = _read("data_store/binance/BTC/1d")["close"].astype(float)
    state = btc_state(daily_close).shift(1)          # PIT: yesterday's state label
    band = halving_band(pd.DatetimeIndex(ev.index))
    st_ev = state.reindex(ev.index.normalize()).to_numpy()
    print(f"\n--- MANDATORY PHASE BREAKDOWN ({label}) ---")
    for h in horizons:
        k = max(1, int(np.ceil(h / 4)))
        r = fwd(ev["anchor"], px, h)
        for cell in ("FLUSH", "INTACT", "FLUSH3", "MIDDLE", "AFTERDROP_ALL"):
            m = st["cells"][cell].to_numpy()
            print(f"  h={h}h  {cell}:")
            lab = pd.Series([f"{b}|{s}" for b, s in zip(band, st_ev)],
                            index=ev.index)
            for key, g in pd.DataFrame({"r": r, "lab": lab, "m": m}).groupby("lab"):
                gg = g[g["m"]]["r"].dropna()
                if len(gg) < 5:
                    continue
                print(f"      {key:<22} n={len(gg):>3}  mean={gg.mean()*1e4:>8.2f}  "
                      f"median={gg.median()*1e4:>8.2f}  hit={(gg>0).mean():.2f}")
                add(label, f"PHASE_{cell}_{key}", h, "FULL",
                    dict(n=len(gg), n_clusters=np.nan,
                         mean_bps=round(float(gg.mean()) * 1e4, 2),
                         median_bps=round(float(gg.median()) * 1e4, 2),
                         hit=round(float((gg > 0).mean()), 3),
                         std_bps=round(float(gg.std()) * 1e4, 1), sharpe_ev=np.nan))
        # gap per phase (descriptive)
        for key in sorted(set(f"{b}|{s}" for b, s in zip(band, st_ev))):
            lab = pd.Series([f"{b}|{s}" for b, s in zip(band, st_ev)], index=ev.index)
            sel = lab == key
            a = r[sel & st["cells"]["FLUSH"]].dropna()
            b_ = r[sel & st["cells"]["INTACT"]].dropna()
            if len(a) >= 5 and len(b_) >= 5:
                print(f"    GAP h={h}h {key:<22} = {(a.mean()-b_.mean())*1e4:>8.2f} bps"
                      f"  [n {len(a)}/{len(b_)}]")


# ------------------------------------------------------------------ main
def main() -> None:
    px = price_by_close_time()
    print("PRICE ANCHOR SERIES: 1h closes re-indexed by wall-clock close time: "
          f"{px.index[0]} -> {px.index[-1]}, n={len(px)}")
    print(f"PRIMARY BAR = {BAR*1e4:.1f} bps (2 x {COST_RT*1e4:.1f} bps costs); "
          f"secondary marker {BAR_SOFT*1e4:.1f} bps; cost x1.5 bar {BAR_COST15*1e4:.1f} bps")

    st4 = run_grid("4h", "4h", HORIZONS_H, px, primary=True)
    delay_and_cost_battery("4h", HORIZONS_H)
    placebos(st4, px, "4h", HORIZONS_H)
    crash_strip_and_clusters(st4, px, "4h", HORIZONS_H)
    phase_breakdown(st4, px, "4h", HORIZONS_H)

    # 1d robustness — DESCRIPTIVE ONLY, declared BLOCKED-N in PREREG §5
    st1 = run_grid("1d", "1d", (24, 72), px, primary=False)
    print("\n[1d grid is DESCRIPTIVE ROBUSTNESS ONLY — PREREG §5 declared it "
          "BLOCKED-N in advance (FLUSH/INTACT below the n>=40 bar).]")

    df = pd.DataFrame(ROWS)
    cols = ["grid", "cell", "horizon_h", "sample", "n", "n_clusters", "mean_bps",
            "median_bps", "hit", "std_bps", "sharpe_ev", "p_boot", "gap_half1",
            "gap_half2", "n_half1", "n_half2", "t_naive", "pass_bar26", "sign_consistent"]
    for c in cols:
        if c not in df.columns:
            df[c] = np.nan
    df[cols].to_csv(os.path.join(HERE, "results.csv"), index=False)
    print(f"\nwrote results.csv ({len(df)} rows)")

    print("\n" + "=" * 100)
    print("VERDICT TABLE (registered gaps, both grids; FULL sample)")
    g = df[df["cell"].str.startswith("GAP_") & (df["sample"] == "FULL")]
    print(g[["grid", "cell", "horizon_h", "mean_bps", "median_bps", "gap_half1",
             "gap_half2", "n_half1", "n_half2", "p_boot", "pass_bar26",
             "sign_consistent"]].to_string(index=False))


if __name__ == "__main__":
    main()
