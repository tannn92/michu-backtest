#!/usr/bin/env python
"""tsmom_monitor.py — standalone weekly forward-paper monitor for the Campaign-6 TSMOM basket.

WHAT: tracks the a-priori 7-signal ENSEMBLE long/flat TSMOM book (MA50/100/200 close>SMA,
TSMOM90/180 sign-of-return, DON55/20 + DON100/50 stateful breakout; inverse-vol weights,
0.20 cap, weekly rebal) on the 43-perp binance 1d PIT panel, forward from 2026-01-01,
monitor-standard costs (maker 1.5bps/turnover + 0.5bps/day funding proxy on gross; lighter
than f21's 10%/yr alt drag, but it hits strategy AND control alike => alert ~funding-neutral).
ALERT LOGIC (campaign-6 verdict, FINDINGS.md): raw DD-reduction / positive P&L is NOT
evidence — it was mostly LOWER AVERAGE EXPOSURE. Each week we also run an EXPOSURE-MATCHED
CONTROL: constant-gross invvol-hold scaled to the strategy's expanding (past-only) average
realized gross. Alert fires ONLY when the strategy's expanding weekly Sharpe beats the
control's by >= GAP_MIN for >= PERSIST_WEEKS consecutive weekly marks.
RE-GATE RULE: re-propose a QA honesty-gate only if the matched-exposure Sharpe gap persists
>= 2 quarters (PERSIST_WEEKS=26) incl. one trending leg. A DISPOSITION, not a deployment.
Idempotent; safe for weekly cron.
"""
import glob
import os
from datetime import datetime, timezone

import numpy as np
import pandas as pd

# ----- config (frozen; signal params mirror f21_tsmom_basket.py exactly) -----
BASE = "./data_store/binance"
SYMS = ("BTC ETH SOL BNB XRP DOGE ADA AVAX LINK DOT POL LTC BCH ATOM NEAR APT ARB OP SUI INJ "
        "TIA SEI UNI AAVE FIL ETC XLM ALGO SAND AXS RUNE IMX GRT LDO CRV SNX DYDX PEPE WIF JUP "
        "JTO WLD ZEC").split()
MA_NS = (50, 100, 200)          # f21 build_signals: close > SMA(n)
TSMOM_NS = (90, 180)            # f21 build_signals: n-day return > 0
DON_PAIRS = ((55, 20), (100, 50))  # f21 donchian(n_in, n_out), long/flat
VOL_N = 30                      # f21: 30d log-ret vol, annualized, clip >= 5%
SIGMA_FLOOR = 0.05
CAP = 0.20                      # f21 per-asset weight cap
REBAL = 7                       # weekly rebalance (campaign-6 headline)
MAKER_BPS = 1.5                 # per unit turnover (monitor-standard, = xsmom_monitor)
FUNDING_BPS_PER_DAY = 0.5       # proxy on gross exposure, per day (= xsmom_monitor)
GAP_MIN = 0.5                   # min expanding-Sharpe gap (strat - matched ctrl) to count
PERSIST_WEEKS = 26              # ~2 quarters of consecutive weekly marks => alert / re-gate
MIN_WEEKS = 8                   # min weekly obs before Sharpe gap is computed
BASELINE_DATE = pd.Timestamp("2026-01-01", tz="UTC")
LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tsmom_monitor_log.csv")


def load_panel():
    """43-sym daily close panel; PIT: fake pre-listing bars (v=0/close=0) dropped."""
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


def donchian_lf(close, n_in, n_out):
    """f21 donchian, long/flat: enter long on close > prior n_in-high, exit on close <
    prior n_out-low. Channels shift(1)'d => causal. NaN until channel warmed."""
    hi = close.rolling(n_in).max().shift(1)
    lo_x = close.rolling(n_out).min().shift(1)
    c = close.values
    out = np.full(len(c), np.nan)
    st = 0.0
    for i in range(len(c)):
        if not np.isfinite(hi.values[i]):
            continue
        prev = st
        if prev <= 0 and c[i] > hi.values[i]:
            st = 1.0
        elif prev == 1.0 and np.isfinite(lo_x.values[i]) and c[i] < lo_x.values[i]:
            st = 0.0
        out[i] = st
    return pd.Series(out, index=close.index)


def ensemble_signal(px):
    """Mean of the 7 long/flat signals (f21 build_signals, ls=False). NaN (=ineligible)
    until ALL 7 are warmed up on a coin's REAL bars — this is the PIT gate."""
    sigs = []
    for n in MA_NS:
        ma = px.rolling(n).mean()
        s = (px > ma).astype(float)
        s[ma.isna()] = np.nan
        sigs.append(s)
    for n in TSMOM_NS:
        r = px / px.shift(n) - 1
        s = (r > 0).astype(float)
        s[r.isna()] = np.nan
        sigs.append(s)
    for (a, b) in DON_PAIRS:
        sigs.append(px.apply(lambda col: donchian_lf(col, a, b)))
    return sum(sigs) / len(sigs)


def invvol_book(sig_row, sigma_row, scale=1.0):
    """f21 weighting: w = s * (1/sigma) / sum(1/sigma over eligible), cap CAP, then *scale.
    Long/flat only (s in [0,1])."""
    elig = sig_row.notna() & sigma_row.notna() & (sigma_row > 0)
    if elig.sum() == 0:
        return pd.Series(dtype=float)
    inv = 1.0 / sigma_row[elig]
    w = (sig_row[elig] * inv / inv.sum()).clip(upper=CAP) * scale
    return w[w != 0]


def sharpe_wk(pnls):
    a = np.asarray(pnls, dtype=float)
    if len(a) < MIN_WEEKS or a.std() == 0:
        return np.nan
    return float(a.mean() / a.std() * np.sqrt(52))


def compute():
    px = load_panel()
    rets = px.pct_change()
    lr = np.log(px / px.shift())
    sigma = (lr.rolling(VOL_N).std() * np.sqrt(365)).clip(lower=SIGMA_FLOOR)
    ens = ensemble_signal(px)
    dates = px.index
    base_pos = dates.searchsorted(BASELINE_DATE)
    marks = list(range(base_pos, len(dates), REBAL))

    rows = []
    cum = cum_c = 0.0
    prev_w = prev_wc = pd.Series(dtype=float)
    wk_pnls, wk_pnls_c = [], []
    gross_hist = []   # strategy realized gross at each mark (past-only for ctrl scaling)
    streak = 0
    alerted = False
    for mi in marks:
        d = dates[mi]

        def wk_pnl(w_held):
            if len(w_held) == 0 or mi - REBAL < 0:
                return 0.0
            seg = rets.iloc[mi - REBAL + 1:mi + 1]
            return float((seg.reindex(columns=w_held.index).fillna(0) * w_held).sum().sum())

        def reb_cost(w_new, w_old):
            allidx = w_new.index.union(w_old.index)
            turn = float((w_new.reindex(allidx).fillna(0)
                          - w_old.reindex(allidx).fillna(0)).abs().sum())
            return (turn * MAKER_BPS * 1e-4
                    + float(w_old.abs().sum()) * FUNDING_BPS_PER_DAY * 1e-4 * REBAL)

        # strategy book at d (decision uses data <= d only; ens/sigma are causal rollings)
        w = invvol_book(ens.iloc[mi], sigma.iloc[mi])
        gross = float(w.abs().sum())
        gross_hist.append(gross)
        # exposure-matched control: constant-gross invvol-hold at the strategy's
        # expanding (past-only, incl. current mark) average realized gross
        g_target = float(np.mean(gross_hist))
        wc = invvol_book(pd.Series(1.0, index=px.columns), sigma.iloc[mi], scale=g_target)

        wk_net = wk_pnl(prev_w) - reb_cost(w, prev_w)
        wk_net_c = wk_pnl(prev_wc) - reb_cost(wc, prev_wc)
        cum += wk_net
        cum_c += wk_net_c
        wk_pnls.append(wk_net)
        wk_pnls_c.append(wk_net_c)

        sr_s, sr_c = sharpe_wk(wk_pnls), sharpe_wk(wk_pnls_c)
        gap = sr_s - sr_c if np.isfinite(sr_s) and np.isfinite(sr_c) else np.nan
        streak = streak + 1 if (np.isfinite(gap) and gap >= GAP_MIN) else 0
        alert = streak >= PERSIST_WEEKS and not alerted
        if alert:
            alerted = True
        regime = ("EDGE-CONFIRMED" if streak >= PERSIST_WEEKS
                  else "WATCH" if streak > 0 else "NO-TIMING-EDGE")
        rows.append(dict(date=d.date().isoformat(), regime=regime,
                         gross_exposure=round(gross, 3),
                         week_pnl=round(wk_net * 100, 3), cum_pnl=round(cum * 100, 3),
                         ctrl_week_pnl=round(wk_net_c * 100, 3),
                         matched_ctrl_pnl=round(cum_c * 100, 3),
                         sharpe_strat=round(sr_s, 2) if np.isfinite(sr_s) else "",
                         sharpe_ctrl=round(sr_c, 2) if np.isfinite(sr_c) else "",
                         sharpe_gap=round(gap, 2) if np.isfinite(gap) else "",
                         gap_streak_wks=streak, alert_bool=int(alert)))
        prev_w, prev_wc = w, wc
    return pd.DataFrame(rows), px.index[-1]


def main():
    df, last_data = compute()
    if df.empty:
        print("STATUS regime=NA gross_exposure=NA cum_pnl=NA matched_ctrl_pnl=NA "
              "sharpe_gap=NA alert=NO (insufficient data)")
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
    cur = df.iloc[-1]
    if int(cur["alert_bool"]) == 1:
        print(f"ALERT: matched-exposure Sharpe gap >= {GAP_MIN} has persisted "
              f"{PERSIST_WEEKS}+ weekly marks (~2 quarters) as of {cur['date']} -- "
              f"timing edge beyond de-exposure; re-propose QA honesty-gate.")
    print(f"# monitor run {datetime.now(timezone.utc).isoformat()} | data through "
          f"{last_data.date()} | {len(new)} new week-rows appended | log={LOG}")
    gap_s = f"{float(cur['sharpe_gap']):+.2f}" if str(cur["sharpe_gap"]) != "" else "NA"
    print(f"STATUS regime={cur['regime']} gross_exposure={cur['gross_exposure']:.2f} "
          f"cum_pnl={cur['cum_pnl']:+.1f}% matched_ctrl_pnl={cur['matched_ctrl_pnl']:+.1f}% "
          f"sharpe_gap={gap_s} alert={'YES' if int(cur['alert_bool']) else 'NO'}")


if __name__ == "__main__":
    main()
