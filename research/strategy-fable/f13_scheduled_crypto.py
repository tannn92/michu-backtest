"""Objective 2: schedule/time-triggered trades on crypto (honest crossing fill).
A scheduled order crosses at a clock time -> honest fill, no adverse-selection artifact.
Cost models:
  TAKER: cross the book both sides = 2*(taker 4.5 + slip 1) = 11bps RT (pessimistic).
  MKR_TO: maker-with-timeout: rest at close for `to_min`, if 1m price trades through -> maker
          fill (1.5bps); else cross taker at timeout. Measured on 1m data (honest).
Tests:
  A) US-close drift scheduled long: enter hour 21:00 UTC, exit 23:00 UTC.
  B) Full hourly-schedule grid scan: best (entry_hour, hold, dir) surviving cost IS+OOS.
"""
import numpy as np
import pandas as pd
from lib import load_candles, MAKER_FEE, TAKER_FEE, TAKER_SLIP

SPLIT = pd.Timestamp("2024-07-01", tz="UTC")
TAKER_RT = 2 * (TAKER_FEE + TAKER_SLIP)  # 11 bps


def hourly_grid(sym):
    px = load_candles(sym, "1h")
    c = px["close"]
    r = c.pct_change()
    df = pd.DataFrame({"c": c})
    df["h"] = df.index.hour
    print(f"\n===== {sym} scheduled hourly grid (gross bps, taker net@11bps) =====")
    best = []
    for eh in range(24):
        for hold in [1, 2, 3, 4, 6]:
            # enter at close of bar with hour==eh (timed), exit hold hours later
            idx = np.where(df["h"].values == eh)[0]
            idx = idx[idx + hold < len(df)]
            ret = (c.values[idx + hold] / c.values[idx] - 1)
            tsr = pd.Series(ret, index=df.index[idx])
            is_r = tsr[tsr.index < SPLIT]
            oos_r = tsr[tsr.index >= SPLIT]
            if len(is_r) < 30 or len(oos_r) < 30:
                continue
            for d in [1, -1]:
                gi, go = d * is_r.mean() * 1e4, d * oos_r.mean() * 1e4
                ni, no = gi - TAKER_RT * 1e4, go - TAKER_RT * 1e4
                if ni > 0 and no > 0:  # survives taker in BOTH
                    ti = d * is_r.mean() / (is_r.std() / np.sqrt(len(is_r)))
                    to = d * oos_r.mean() / (oos_r.std() / np.sqrt(len(oos_r)))
                    best.append((eh, hold, d, gi, go, ni, no, ti, to, len(is_r), len(oos_r)))
    if not best:
        print("  NO (entry_hour,hold,dir) survives 11bps taker RT in both IS and OOS.")
    else:
        best.sort(key=lambda x: -(x[5] + x[6]))
        print("  eh hold dir | gIS gOOS netIS netOOS | tIS tOOS | nIS nOOS")
        for b in best[:15]:
            print(f"  {b[0]:2d}  {b[1]:2d}  {b[2]:+d} | {b[3]:+.1f} {b[4]:+.1f} {b[5]:+.1f} {b[6]:+.1f} | {b[7]:+.2f} {b[8]:+.2f} | {b[9]} {b[10]}")
    return best


def us_close_maker_timeout(sym, to_min=20):
    """Scheduled long 21:00->23:00 UTC with maker-timeout entry & exit on 1m."""
    px = load_candles(sym, "1m")
    px = px[px.index.hour.isin([20, 21, 22, 23])]
    rows = []
    for day, g in px.groupby(px.index.date):
        # entry: at 21:00 rest bid at 20:59 close; timeout to_min; else taker at 21:00+to
        pre = g[g.index.hour == 20]
        e = g[g.index.hour == 21]
        x = g[g.index.hour == 22]  # exit window 22:00-22:59 (approx 23:00)
        if len(pre) < 30 or len(e) < 55 or len(x) < 55:
            continue
        p0 = pre["close"].iloc[-1]
        ewin = e.iloc[:to_min]
        # maker bid at p0; fill if low<=p0 within window
        hit = ewin[ewin["low"] <= p0]
        if len(hit):
            entry, ein_fee = p0, MAKER_FEE
        else:
            entry, ein_fee = ewin["close"].iloc[-1], TAKER_FEE + TAKER_SLIP  # cross at timeout
        # exit at ~23:00: rest ask at 22:39 close, timeout to_min, else taker
        xpre = x.iloc[:39]
        xwin = x.iloc[39:39 + to_min]
        if len(xwin) < 5:
            xwin = x.iloc[-to_min:]
        a0 = xpre["close"].iloc[-1] if len(xpre) else x["close"].iloc[0]
        xhit = xwin[xwin["high"] >= a0]
        if len(xhit):
            ex, xfee = a0, MAKER_FEE
        else:
            ex, xfee = x["close"].iloc[-1], TAKER_FEE + TAKER_SLIP
        gross = (ex - entry) / entry
        rows.append({"day": pd.Timestamp(day, tz="UTC"), "gross": gross,
                     "net": gross - ein_fee - xfee,
                     "maker_both": (len(hit) > 0) and (len(xhit) > 0)})
    d = pd.DataFrame(rows)
    print(f"\n===== {sym} US-close scheduled long 21->23 UTC, maker-timeout({to_min}m)-then-taker =====")
    for lbl, sub in [("IS", d[d.day < SPLIT]), ("OOS", d[d.day >= SPLIT])]:
        g, n = sub["gross"], sub["net"]
        t = n.mean() / (n.std() / np.sqrt(len(n)))
        print(f"  {lbl}: n={len(sub)} gross={g.mean()*1e4:+.2f}bps net={n.mean()*1e4:+.2f}bps "
              f"t={t:+.2f} maker-both%={sub['maker_both'].mean()*100:.0f} "
              f"| pure-taker-net={g.mean()*1e4-TAKER_RT*1e4:+.2f}bps")


if __name__ == "__main__":
    for sym in ["BTC", "ETH"]:
        us_close_maker_timeout(sym)
    for sym in ["BTC", "ETH"]:
        hourly_grid(sym)
