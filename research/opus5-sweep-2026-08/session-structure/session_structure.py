"""Intraday session / time-of-day structure in BTC/ETH, pre- vs post-ETF.

Pre-registration: research/opus5-sweep-2026-08/session-structure/PREREG.md (frozen first).

Tests whether the unconditional drift of BTC/ETH decomposes unevenly across a-priori
market-structure sessions (ASIA / EU / US / LATE, fixed UTC), whether that changed after the
US spot ETFs launched (2024-01-11), and whether a session filter is tradeable after costs.

Run: PYTHONPATH=. .venv/bin/python research/opus5-sweep-2026-08/session-structure/session_structure.py
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from hlbot.data.store import ParquetStore

# ---------------------------------------------------------------- frozen constants
FEE = 0.00065          # 4.5bps taker + 2bps slippage, per crossing (pre-registered)
ETF_START = "2024-01-11"
PRE = ("2020-01-01", "2023-12-31")
POST = (ETF_START, "2026-12-31")

# Partition A — exhaustive, disjoint, bar-OPEN hour in UTC (see PREREG.md)
BLOCKS = {
    "ASIA": list(range(0, 8)),    # 00:00-08:00 UTC  Tokyo/HK/SG cash
    "EU":   list(range(8, 13)),   # 08:00-13:00 UTC  London morning, pre-US
    "US":   list(range(13, 21)),  # 13:00-21:00 UTC  contains NYSE cash in BOTH DST regimes
    "LATE": list(range(21, 24)),  # 21:00-24:00 UTC  post US close
}
HOUR2BLOCK = {h: b for b, hs in BLOCKS.items() for h in hs}
BOOT_N = 20000
BOOT_MEANBLK = 10
RNG = np.random.default_rng(20260826)


# ---------------------------------------------------------------- data
def load_hourly(sym: str) -> pd.DataFrame:
    """Hourly close-to-close returns with UTC index. Bars whose predecessor is not exactly
    1h earlier (Binance outages) are DROPPED, not stretched across the gap."""
    df = ParquetStore("data_store").read("binance", sym, "1h")
    df = df.drop_duplicates("ts").sort_values("ts").reset_index(drop=True)
    idx = pd.to_datetime(df["ts"], unit="ms", utc=True)
    out = pd.DataFrame({"close": df["close"].to_numpy()}, index=pd.DatetimeIndex(idx))
    out["r"] = out["close"].pct_change()
    gap_ok = out.index.to_series().diff() == pd.Timedelta("1h")
    dropped = int((~gap_ok).sum()) - 1  # first bar always NaN
    out = out[gap_ok].dropna(subset=["r"])
    out["hour"] = out.index.hour
    out["block"] = out["hour"].map(HOUR2BLOCK)
    out["date"] = out.index.normalize()
    out["dow"] = out.index.dayofweek           # 0=Mon
    out["logr"] = np.log1p(out["r"])
    return out, dropped


def slice_period(d: pd.DataFrame, per: tuple[str, str]) -> pd.DataFrame:
    lo, hi = pd.Timestamp(per[0], tz="UTC"), pd.Timestamp(per[1], tz="UTC") + pd.Timedelta("1D")
    return d[(d.index >= lo) & (d.index < hi)]


# ---------------------------------------------------------------- stats
def nw_tstat(x: np.ndarray, lag: int = 5) -> float:
    """Newey-West HAC t-stat for the mean."""
    n = len(x)
    if n < 10:
        return np.nan
    e = x - x.mean()
    g0 = float(e @ e) / n
    s = g0
    for l in range(1, min(lag, n - 1) + 1):
        gl = float(e[l:] @ e[:-l]) / n
        s += 2.0 * (1.0 - l / (lag + 1.0)) * gl
    if s <= 0:
        return np.nan
    return float(x.mean() / np.sqrt(s / n))


def stationary_bootstrap_p(x: np.ndarray, n_boot: int = BOOT_N,
                           mean_blk: int = BOOT_MEANBLK) -> float:
    """Two-sided p-value for H0: mean = 0, via stationary bootstrap on the DEMEANED series
    (resample the null, compare |mean| of resamples to |observed mean|)."""
    n = len(x)
    if n < 30:
        return np.nan
    obs = abs(float(x.mean()))
    z = x - x.mean()                       # impose the null
    p_new = 1.0 / mean_blk
    means = np.empty(n_boot)
    chunk = 2000
    for s in range(0, n_boot, chunk):
        m = min(chunk, n_boot - s)
        start = RNG.integers(0, n, size=(m, 1))
        newblk = RNG.random((m, n)) < p_new
        newblk[:, 0] = True
        jump = RNG.integers(0, n, size=(m, n))
        step = np.where(newblk, 0, 1)
        # build indices: restart at a fresh uniform draw when newblk, else prev+1 (mod n)
        idx = np.empty((m, n), dtype=np.int64)
        cur = start[:, 0].copy()
        for t in range(n):
            nb = newblk[:, t]
            cur = np.where(nb, jump[:, t], (cur + step[:, t]) % n)
            idx[:, t] = cur
        means[s:s + m] = z[idx].mean(axis=1)
    return float((np.abs(means) >= obs).mean())


def holm(pvals: dict[str, float], alpha: float = 0.05) -> dict[str, bool]:
    """Holm-Bonferroni. Returns key -> reject?"""
    items = sorted(((k, v) for k, v in pvals.items() if not np.isnan(v)), key=lambda kv: kv[1])
    m = len(items)
    out, still = {}, True
    for i, (k, p) in enumerate(items):
        thr = alpha / (m - i)
        if still and p <= thr:
            out[k] = True
        else:
            still = False
            out[k] = False
    for k, v in pvals.items():
        out.setdefault(k, False)
    return out


# ---------------------------------------------------------------- decomposition
def block_daily(d: pd.DataFrame) -> pd.DataFrame:
    """Per-UTC-day compounded return of each block. Days where a block is missing any of its
    bars are dropped for that block (keeps every observation the same length)."""
    need = {b: len(h) for b, h in BLOCKS.items()}
    g = d.groupby(["date", "block"])
    comp = g["r"].apply(lambda s: float(np.prod(1.0 + s.to_numpy()) - 1.0))
    cnt = g["r"].size()
    wide = comp.unstack("block")
    cntw = cnt.unstack("block")
    for b, k in need.items():
        if b in wide.columns:
            wide.loc[cntw[b] != k, b] = np.nan
    return wide


def summarize_blocks(d: pd.DataFrame, label: str) -> pd.DataFrame:
    bd = block_daily(d)
    rows = []
    tot_log = d["logr"].sum()
    for b in BLOCKS:
        x = bd[b].dropna().to_numpy()
        blk_log = d.loc[d["block"] == b, "logr"]
        rows.append({
            "period": label, "block": b, "n_days": len(x), "hours": len(BLOCKS[b]),
            "mean_bp": x.mean() * 1e4,
            "ann_%": ((1 + x.mean()) ** 365 - 1) * 100,
            "std_bp": x.std(ddof=1) * 1e4,
            "t": x.mean() / (x.std(ddof=1) / np.sqrt(len(x))),
            "t_NW": nw_tstat(x),
            "share_drift_%": 100 * blk_log.sum() / tot_log if tot_log != 0 else np.nan,
            "share_var_%": 100 * (d.loc[d["block"] == b, "r"].var() * len(BLOCKS[b])) /
                           sum(d.loc[d["block"] == bb, "r"].var() * len(BLOCKS[bb]) for bb in BLOCKS),
            "share_hours_%": 100 * len(BLOCKS[b]) / 24,
            "_x": x,
        })
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- strategies
def metrics_hourly(ret: pd.Series) -> dict:
    eq = (1 + ret).cumprod()
    total = float(eq.iloc[-1] - 1)
    dd = float((eq / eq.cummax() - 1).min())
    sd = ret.std(ddof=1)
    sh = float(ret.mean() / sd * np.sqrt(24 * 365)) if sd > 0 else 0.0
    yrs = len(ret) / (24 * 365)
    cagr = float(eq.iloc[-1] ** (1 / yrs) - 1) if yrs > 0 and eq.iloc[-1] > 0 else np.nan
    return {"ret": total, "maxDD": dd, "Sharpe": sh, "CAGR": cagr}


def run_pos(d: pd.DataFrame, pos: pd.Series, fee: float) -> tuple[pd.Series, int]:
    pos = pos.astype(float)
    dpos = pos.diff().fillna(pos.iloc[0]).abs()
    ret = pos * d["r"] - dpos * fee
    return ret, int((dpos > 0).sum())


def strat_table(d: pd.DataFrame, label: str) -> pd.DataFrame:
    us = (d["block"] == "US") & (d["dow"] < 5)          # S1: US block, weekdays only
    rows = []
    for name, pos in [("S1 LONG_US_ONLY", us.astype(float)),
                      ("S2 LONG_NON_US", (~us).astype(float)),
                      ("S3 HOLD", pd.Series(1.0, index=d.index))]:
        for tag, fee in [("gross", 0.0), ("net", FEE)]:
            r, sw = run_pos(d, pos, fee)
            m = metrics_hourly(r)
            rows.append({"period": label, "strat": name, "cost": tag,
                         "switches": sw, "sw_per_yr": sw / (len(d) / (24 * 365)),
                         "inMkt": float(pos.mean()), **m})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- execution overlay (S4)
def overlay_by_hour(d: pd.DataFrame, hour: int, n: int = 200, fee: float = FEE) -> dict:
    """SMA-n daily long/flat overlay where the 'day' boundary is rolled to `hour`:00 UTC.
    Same switch count as any other hour -> the timing change is FREE."""
    c = d["close"]
    daily = c[c.index.hour == hour]
    if len(daily) < n + 30:
        return {}
    r = daily.pct_change().fillna(0.0)
    sma = daily.rolling(n).mean()
    pos = (daily > sma).shift(1).fillna(False).astype(float)     # no look-ahead
    dpos = pos.diff().abs().fillna(0.0)
    ret = pos * r - dpos * fee
    eq = (1 + ret).cumprod()
    sd = ret.std(ddof=1)
    return {"hour": hour, "n_days": len(daily),
            "ret": float(eq.iloc[-1] - 1),
            "maxDD": float((eq / eq.cummax() - 1).min()),
            "Sharpe": float(ret.mean() / sd * np.sqrt(365)) if sd > 0 else 0.0,
            "switches": int((dpos > 0).sum()), "inMkt": float(pos.mean())}


def hold_by_hour(d: pd.DataFrame, hour: int) -> dict:
    c = d["close"]
    daily = c[c.index.hour == hour]
    r = daily.pct_change().fillna(0.0)
    eq = (1 + r).cumprod()
    sd = r.std(ddof=1)
    return {"ret": float(eq.iloc[-1] - 1), "maxDD": float((eq / eq.cummax() - 1).min()),
            "Sharpe": float(r.mean() / sd * np.sqrt(365)) if sd > 0 else 0.0}


# ---------------------------------------------------------------- report
def fmt(df: pd.DataFrame, cols: list[str], floats: dict[str, str]) -> str:
    x = df[cols].copy()
    for c, f in floats.items():
        if c in x.columns:
            x[c] = x[c].map(lambda v: format(v, f) if pd.notna(v) else "—")
    return x.to_string(index=False)


def main() -> None:
    data, boot_p = {}, {}
    print("=" * 100)
    print("INTRADAY SESSION STRUCTURE — BTC/ETH, pre- vs post-ETF   (prereg: PREREG.md)")
    print("=" * 100)
    for sym in ("BTC", "ETH"):
        d, dropped = load_hourly(sym)
        data[sym] = d
        print(f"{sym}: {len(d):,} hourly returns  {d.index[0]} -> {d.index[-1]}  "
              f"(dropped {dropped} gap-spanning bars)")

    # ---------------- 1. block decomposition, pre vs post
    print("\n" + "=" * 100)
    print("1. SESSION DECOMPOSITION  (unit = per-UTC-day compounded block return)")
    print("=" * 100)
    summaries = {}
    for sym in ("BTC", "ETH"):
        for lbl, per in (("PRE-ETF 2020-2023", PRE), ("POST-ETF 2024-01-11+", POST)):
            s = summarize_blocks(slice_period(data[sym], per), lbl)
            summaries[(sym, lbl)] = s
            print(f"\n--- {sym}  {lbl} ---")
            print(fmt(s, ["block", "hours", "n_days", "mean_bp", "ann_%", "std_bp", "t", "t_NW",
                          "share_drift_%", "share_var_%", "share_hours_%"],
                      {"mean_bp": "+.2f", "ann_%": "+.1f", "std_bp": ".0f", "t": "+.2f",
                       "t_NW": "+.2f", "share_drift_%": "+.1f", "share_var_%": ".1f",
                       "share_hours_%": ".1f"}))

    # ---------------- 2. primary family: bootstrap + Holm (POST-ETF)
    print("\n" + "=" * 100)
    print("2. PRIMARY PRE-REGISTERED FAMILY — POST-ETF, 4 blocks x 2 symbols = 8 tests")
    print("   stationary bootstrap p (20k resamples, mean block 10d) + Holm-Bonferroni FWER 0.05")
    print("=" * 100)
    pv = {}
    for sym in ("BTC", "ETH"):
        s = summaries[(sym, "POST-ETF 2024-01-11+")]
        for _, row in s.iterrows():
            pv[f"{sym}:{row['block']}"] = stationary_bootstrap_p(row["_x"])
    rej = holm(pv)
    print(f"{'test':<12} {'p_boot':>8}  {'Holm reject @0.05':>18}")
    for k in sorted(pv, key=lambda k: pv[k]):
        print(f"{k:<12} {pv[k]:>8.4f}  {str(rej[k]):>18}")
    boot_p["post"] = pv

    # same family PRE-ETF (persistence check, reported not corrected as a discovery family)
    print("\n--- same 8 tests, PRE-ETF (persistence check) ---")
    pv_pre = {}
    for sym in ("BTC", "ETH"):
        s = summaries[(sym, "PRE-ETF 2020-2023")]
        for _, row in s.iterrows():
            pv_pre[f"{sym}:{row['block']}"] = stationary_bootstrap_p(row["_x"])
    for k in sorted(pv_pre, key=lambda k: pv_pre[k]):
        print(f"{k:<12} {pv_pre[k]:>8.4f}")
    boot_p["pre"] = pv_pre

    # ---------------- 3. per-year table
    print("\n" + "=" * 100)
    print("3. PER-YEAR STABILITY — annualised block mean (%), by year")
    print("=" * 100)
    for sym in ("BTC", "ETH"):
        d = data[sym]
        rows = []
        for yr in range(2020, 2027):
            dy = slice_period(d, (f"{yr}-01-01", f"{yr}-12-31"))
            if len(dy) < 24 * 30:
                continue
            bd = block_daily(dy)
            row = {"year": yr, "n_d": int(bd.notna().all(axis=1).sum())}
            for b in BLOCKS:
                x = bd[b].dropna().to_numpy()
                row[b] = ((1 + x.mean()) ** 365 - 1) * 100
                row[f"t_{b}"] = x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))
            rows.append(row)
        t = pd.DataFrame(rows)
        print(f"\n--- {sym} ---")
        print(fmt(t, ["year", "n_d"] + list(BLOCKS) + [f"t_{b}" for b in BLOCKS],
                  {**{b: "+.1f" for b in BLOCKS}, **{f"t_{b}": "+.2f" for b in BLOCKS}}))

    # ---------------- 4. weekend + funding (secondary family)
    print("\n" + "=" * 100)
    print("4. SECONDARY FAMILY — weekend / TradFi-closed, funding hours")
    print("=" * 100)
    pv2 = {}
    for sym in ("BTC", "ETH"):
        d = data[sym]
        for lbl, per in (("PRE", PRE), ("POST", POST)):
            dd = slice_period(d, per)
            ix = dd.index
            # CME closed: Fri 21:00 UTC -> Sun 22:00 UTC
            cme_closed = (((ix.dayofweek == 4) & (ix.hour >= 21)) | (ix.dayofweek == 5) |
                          ((ix.dayofweek == 6) & (ix.hour < 22)))
            cal_wknd = ix.dayofweek >= 5
            fund = np.isin(ix.hour, [0, 8, 16])
            for name, mask in (("WKND_CME", cme_closed), ("WKND_CAL", cal_wknd),
                               ("FUNDING_HR", fund)):
                a, b = dd["r"][mask].to_numpy(), dd["r"][~mask].to_numpy()
                ann_a = ((1 + a.mean()) ** (24 * 365) - 1) * 100
                ann_b = ((1 + b.mean()) ** (24 * 365) - 1) * 100
                se = np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
                tdiff = (a.mean() - b.mean()) / se
                print(f"{sym} {lbl:<5} {name:<11} in: n={len(a):>6} mean={a.mean()*1e4:+6.2f}bp "
                      f"ann={ann_a:+8.1f}%   out: n={len(b):>6} mean={b.mean()*1e4:+6.2f}bp "
                      f"ann={ann_b:+8.1f}%   t(diff)={tdiff:+.2f}")
                if lbl == "POST":
                    pv2[f"{sym}:{name}"] = 2 * (1 - _norm_cdf(abs(tdiff)))
    rej2 = holm(pv2)
    print("\n  Holm on secondary family (POST-ETF, 6 tests):")
    for k in sorted(pv2, key=lambda k: pv2[k]):
        print(f"    {k:<18} p={pv2[k]:.4f}  reject={rej2[k]}")

    # ---------------- 5. strategies gross vs net
    print("\n" + "=" * 100)
    print(f"5. SESSION-FILTER STRATEGIES — gross (information?) vs net (tradeable?)  "
          f"fee={FEE*1e4:.1f}bp/crossing")
    print("=" * 100)
    for sym in ("BTC", "ETH"):
        for lbl, per in (("PRE-ETF", PRE), ("POST-ETF", POST)):
            t = strat_table(slice_period(data[sym], per), lbl)
            print(f"\n--- {sym} {lbl} ---")
            print(fmt(t, ["strat", "cost", "inMkt", "sw_per_yr", "ret", "maxDD", "Sharpe", "CAGR"],
                      {"inMkt": ".0%", "sw_per_yr": ".0f", "ret": "+.1%", "maxDD": ".1%",
                       "Sharpe": "+.2f", "CAGR": "+.1%"}))

    # ---------------- 6. exploratory 24h scan
    print("\n" + "=" * 100)
    print("6. EXPLORATORY 24-HOUR SCAN (full grid, NOT cherry-picked)")
    print("   POST-ETF mean return by bar-open hour UTC; Bonferroni |t| threshold for 24 tests")
    print("=" * 100)
    thr = _norm_ppf(1 - 0.05 / (2 * 24))
    for sym in ("BTC", "ETH"):
        dd = slice_period(data[sym], POST)
        rows = []
        for h in range(24):
            x = dd.loc[dd["hour"] == h, "r"].to_numpy()
            t = x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))
            rows.append({"h": h, "blk": HOUR2BLOCK[h], "n": len(x), "mean_bp": x.mean() * 1e4,
                         "ann_%": ((1 + x.mean()) ** (24 * 365) - 1) * 100,
                         "vol_bp": x.std(ddof=1) * 1e4, "t": t,
                         "sig_bonf": "*" if abs(t) > thr else ""})
        print(f"\n--- {sym} POST-ETF (Bonferroni |t|>{thr:.2f}) ---")
        print(fmt(pd.DataFrame(rows), ["h", "blk", "n", "mean_bp", "ann_%", "vol_bp", "t", "sig_bonf"],
                  {"mean_bp": "+.2f", "ann_%": "+.1f", "vol_bp": ".0f", "t": "+.2f"}))

    # ---------------- 7. execution overlay S4
    print("\n" + "=" * 100)
    print("7. EXECUTION-OVERLAY LANE (S4) — SMA200 daily overlay, day boundary rolled to hour h")
    print("   SAME switch count at every h => timing is FREE. Read the DISPERSION, not the argmax.")
    print("=" * 100)
    for sym in ("BTC", "ETH"):
        for lbl, per in (("FULL 2020-2026", ("2020-01-01", "2026-12-31")),
                         ("POST-ETF", POST)):
            dd = slice_period(data[sym], per)
            rows = [overlay_by_hour(dd, h) for h in range(24)]
            rows = [r for r in rows if r]
            t = pd.DataFrame(rows)
            hh = hold_by_hour(dd, 0)
            print(f"\n--- {sym} {lbl}  (hold@00utc: ret={hh['ret']:+.1%} "
                  f"DD={hh['maxDD']:.1%} Sh={hh['Sharpe']:+.2f}) ---")
            print(fmt(t, ["hour", "n_days", "ret", "maxDD", "Sharpe", "switches", "inMkt"],
                      {"ret": "+.1%", "maxDD": ".1%", "Sharpe": "+.2f", "inMkt": ".0%"}))
            print(f"    Sharpe across 24 hours: mean={t['Sharpe'].mean():+.3f} "
                  f"sd={t['Sharpe'].std(ddof=1):.3f} min={t['Sharpe'].min():+.3f} "
                  f"max={t['Sharpe'].max():+.3f} spread={t['Sharpe'].max()-t['Sharpe'].min():.3f}")


def _norm_cdf(z: float) -> float:
    from math import erf, sqrt
    return 0.5 * (1 + erf(z / sqrt(2)))


def _norm_ppf(p: float) -> float:
    lo, hi = -10.0, 10.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if _norm_cdf(mid) < p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


if __name__ == "__main__":
    pd.set_option("display.width", 220)
    main()
