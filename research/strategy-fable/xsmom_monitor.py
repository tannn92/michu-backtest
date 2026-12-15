#!/usr/bin/env python
"""xsmom_monitor.py — standalone weekly monitor for the MN cross-sectional momentum edge.

PURPOSE (Campaign 5 follow-up): keep the crypto XS-momentum strategy alive on PAPER and
auto-ALERT when the cross-sectional DISPERSION regime recovers from LOW -> HIGH. Per the
regime diagnosis (REGIME-DIAGNOSIS.md), the edge pays ~SR 1.9 in HIGH-dispersion regimes and
crashes in LOW-dispersion (2026 is LOW, pctile ~34). We rebuild/deploy only when dispersion
recovers above its trailing median (the ALERT). Run it any day; it is idempotent (won't
double-append the same UTC date).

STRATEGY (frozen, matches the validated survivor):
  - Universe: ~43 Binance perps, daily, PIT-eligible (first real bar = first v>0 & close>0;
    a coin is eligible at time t only after >= MIN_HIST + LB + SKIP real bars up to t).
  - Signal: weekly MN winners-minus-losers. rank eligible coins by past return over the window
    [t-SKIP-LB, t-SKIP] (LB=7, SKIP=7). LONG top tercile, SHORT bottom tercile, dollar-neutral,
    equal weight within each leg (0.5 gross per side).
  - Dispersion regime: DISP = trailing-30d mean of the daily cross-sectional stdev of coin returns;
    DISP_PCTILE = percentile of DISP vs its own trailing DISP_MED_WIN(=365d) window.
    HYSTERESIS BUFFER (added to kill boundary whipsaw): the regime is STATEFUL, not a raw
    median crossing. Enter HIGH only when DISP_PCTILE >= HIGH_ENTER_PCT(=70) for >= CONFIRM_WEEKS(=2)
    consecutive weekly marks; drop to LOW only when DISP_PCTILE <= LOW_EXIT_PCT(=30) for >= CONFIRM_WEEKS
    consecutive marks; inside the 30-70 dead-band the regime HOLDS its prior value. This suppresses
    transient pops (e.g. the Jan-2026 3-4wk pop to ~pctile 60-73 that collapsed) while still firing on
    a sustained turn (the decisive May-2026 recovery to pctile 80+). Cost: the real turn is confirmed
    ~CONFIRM_WEEKS later than a raw crossing — an intentional, honest lag.
  - Sizing (validated dispersion gate, now hysteretic): full size when regime HIGH, HALF when LOW.
  - Costs: maker MAKER_BPS per side on turnover + a funding proxy FUNDING_BPS_PER_DAY on gross
    exposure (alt funding data unavailable; MN nets most funding, this is a conservative haircut).

BASELINE: paper P&L marked forward from BASELINE_DATE (2026-01-01) — a recent, in-the-crash
baseline so the log shows how the edge behaves through the low-dispersion regime and its recovery.
No look-ahead: signal + regime at each weekly mark use only data up to that date.

OUTPUT: appends one row per run-week to xsmom_monitor_log.csv and prints a machine-readable
STATUS line. Dependency-light (numpy/pandas + local data glob only; no engine import needed).
"""
import glob
import os
import sys
from datetime import datetime, timezone

import numpy as np
import pandas as pd

# ----- config (frozen) -----
BASE = "./data_store/binance"
SYMS = ("BTC ETH SOL BNB XRP DOGE ADA AVAX LINK DOT POL LTC BCH ATOM NEAR APT ARB OP SUI INJ "
        "TIA SEI UNI AAVE FIL ETC XLM ALGO SAND AXS RUNE IMX GRT LDO CRV SNX DYDX PEPE WIF JUP "
        "JTO WLD ZEC").split()
LB, SKIP, REBAL = 7, 7, 7
MIN_HIST = 90
LEG_FRAC = 0.33
DISP_WIN = 30            # dispersion smoothing window (days)
DISP_MED_WIN = 365      # trailing window for the regime percentile
HIGH_ENTER_PCT = 70     # hysteresis: enter HIGH when pctile >= this for CONFIRM_WEEKS
LOW_EXIT_PCT = 30       # hysteresis: drop to LOW when pctile <= this for CONFIRM_WEEKS
CONFIRM_WEEKS = 2       # consecutive weekly marks required to switch regime
MAKER_BPS = 1.5         # per side, bps
FUNDING_BPS_PER_DAY = 0.5  # conservative proxy haircut on gross exposure, per day
BASELINE_DATE = pd.Timestamp("2026-01-01", tz="UTC")
LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "xsmom_monitor_log.csv")


def load_panel():
    cols = {}
    for s in SYMS:
        fs = sorted(glob.glob(f"{BASE}/{s}/1d/*.parquet"))
        if not fs:
            continue
        d = pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True)
        d = d[(d.volume > 0) & (d.close > 0)].drop_duplicates("ts").sort_values("ts")
        d["dt"] = pd.to_datetime(d["ts"], unit="ms", utc=True).dt.normalize()
        cols[s] = d.set_index("dt")["close"]
    px = pd.DataFrame(cols).sort_index()
    return px[~px.index.duplicated()]


def eligible(px, upto_idx):
    """Coins with >= MIN_HIST+LB+SKIP real bars up to and including upto_idx."""
    need = MIN_HIST + LB + SKIP
    return [s for s in px.columns if px[s].iloc[:upto_idx + 1].notna().sum() >= need]


def target_book(px, t):
    """MN winners-minus-losers weights at bar index t (decision uses data <= t)."""
    elig = eligible(px, t)
    if len(elig) < 6:
        return pd.Series(dtype=float)
    sig = (px[elig].iloc[t - SKIP] / px[elig].iloc[t - SKIP - LB] - 1).dropna()
    if len(sig) < 6:
        return pd.Series(dtype=float)
    k = max(1, int(len(sig) * LEG_FRAC))
    w = pd.Series(0.0, index=sig.index)
    w[sig.nlargest(k).index] = 0.5 / k
    w[sig.nsmallest(k).index] = -0.5 / k
    return w[w != 0]


def dispersion_series(px):
    """Trailing-30d mean of daily cross-sectional stdev of returns (only eligible-ish coins)."""
    rets = px.pct_change()
    return rets.std(axis=1).rolling(DISP_WIN).mean()


def compute():
    px = load_panel()
    disp = dispersion_series(px)
    dates = px.index
    # weekly marks from BASELINE to last available date, on the REBAL grid
    base_pos = dates.searchsorted(BASELINE_DATE)
    marks = list(range(max(base_pos, MIN_HIST + LB + SKIP), len(dates), REBAL))
    rets = px.pct_change()

    rows = []
    cum = 0.0
    prev_w = pd.Series(dtype=float)
    # hysteresis state (stateful across weekly marks; starts LOW = conservative)
    regime = "LOW"
    hi_count = 0
    lo_count = 0
    for mi in marks:
        d = dates[mi]
        # dispersion value & percentile vs trailing DISP_MED_WIN (past-only)
        dwin = disp.iloc[max(0, mi - DISP_MED_WIN):mi + 1].dropna()
        disp_now = disp.iloc[mi]
        if not np.isfinite(disp_now) or len(dwin) < 30:
            continue
        pctile = float((disp_now > dwin).mean() * 100)
        # --- hysteresis regime update ---
        hi_count = hi_count + 1 if pctile >= HIGH_ENTER_PCT else 0
        lo_count = lo_count + 1 if pctile <= LOW_EXIT_PCT else 0
        prev_regime = regime
        if regime != "HIGH" and hi_count >= CONFIRM_WEEKS:
            regime = "HIGH"
        elif regime != "LOW" and lo_count >= CONFIRM_WEEKS:
            regime = "LOW"
        size = 1.0 if regime == "HIGH" else 0.5
        # target book decided at d (sizing applied)
        w = target_book(px, mi) * size
        # realize P&L over the NEXT REBAL days on the book we HELD coming into d (prev_w),
        # then rebalance to w. (No look-ahead: prev_w was set at the previous mark.)
        # week P&L = sum of daily returns of prev_w over (prev_mark, d].
        if len(prev_w) and mi - REBAL >= 0:
            seg = rets.iloc[mi - REBAL + 1:mi + 1]
            wk_gross = float((seg.reindex(columns=prev_w.index).fillna(0) * prev_w).sum().sum())
        else:
            wk_gross = 0.0
        # costs on rebalance to new book w: turnover * maker, + funding proxy on gross over the week
        allidx = w.index.union(prev_w.index)
        turnover = float((w.reindex(allidx).fillna(0) - prev_w.reindex(allidx).fillna(0)).abs().sum())
        cost = turnover * MAKER_BPS * 1e-4 + prev_w.abs().sum() * FUNDING_BPS_PER_DAY * 1e-4 * REBAL
        wk_net = wk_gross - cost
        cum += wk_net
        alert = (prev_regime == "LOW" and regime == "HIGH")
        rows.append(dict(date=d.date().isoformat(), dispersion_bps=round(disp_now * 1e4, 2),
                         dispersion_pctile=round(pctile, 1), regime=regime,
                         week_pnl=round(wk_net * 100, 3), cum_pnl=round(cum * 100, 3),
                         alert_bool=int(alert)))
        prev_w = w
    return pd.DataFrame(rows), px.index[-1]


def main():
    df, last_data = compute()
    if df.empty:
        print("STATUS regime=NA disp_pctile=NA cum_pnl=NA alert=NO (insufficient data)")
        return
    # idempotent append: only add rows whose date is not already logged
    if os.path.exists(LOG):
        old = pd.read_csv(LOG)
        existing = set(old["date"].astype(str))
    else:
        old = pd.DataFrame()
        existing = set()
    new = df[~df["date"].astype(str).isin(existing)]
    if len(new):
        out = pd.concat([old, new], ignore_index=True) if len(old) else new
        out.to_csv(LOG, index=False)
    # latest state
    cur = df.iloc[-1]
    # alert if the most recent mark is a LOW->HIGH turn
    if int(cur["alert_bool"]) == 1:
        print(f"ALERT: dispersion recovered above trailing median (regime turn) on {cur['date']} "
              f"-- edge likely reviving; reconsider the build.")
    print(f"# monitor run {datetime.now(timezone.utc).isoformat()} | data through {last_data.date()} "
          f"| {len(new)} new week-rows appended | log={LOG}")
    print(f"STATUS regime={cur['regime']} disp_pctile={cur['dispersion_pctile']:.0f} "
          f"cum_pnl={cur['cum_pnl']:+.1f}% alert={'YES' if int(cur['alert_bool']) else 'NO'}")


if __name__ == "__main__":
    main()
