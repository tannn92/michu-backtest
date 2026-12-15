"""Idea 4: vol-compression breakout + maker RETEST entry (both directions).
Setup: 24h realized vol in bottom quintile of rolling 90d (squeeze), then close
breaks 48-bar high (long) / low (short). Order: limit AT broken level, TTL 12h.
Exit: maker target +2 ATR / taker stop -1 ATR / time exit 48h.
Known trap measured: best breakouts never retest (missed), failed ones fill you.
"""
import numpy as np
import pandas as pd
from lib import (load_candles, atr, realized_vol, sim_limit_trades,
                 drift_benchmark, summarize)
from f01_funding_long import decluster

SPLIT = pd.Timestamp("2024-07-01", tz="UTC")


def build_orders(px, look=48, sq_win=90 * 24, sq_q=0.2):
    c, h, l = px["close"], px["high"], px["low"]
    rv = realized_vol(c, 24, 24 * 365)
    sq = rv.rolling(sq_win).rank(pct=True) <= sq_q
    hi = h.rolling(look).max().shift(1)
    lo = l.rolling(look).min().shift(1)
    brk_up = (c > hi) & sq.shift(1)
    brk_dn = (c < lo) & sq.shift(1)
    orders = []
    for i in np.where(brk_up)[0]:
        orders.append((int(i), 1, float(hi.iloc[i])))
    for i in np.where(brk_dn)[0]:
        orders.append((int(i), -1, float(lo.iloc[i])))
    return sorted(orders)


def run(sym, ttl=12, hold=48, tgt=2.0, stp=1.0):
    px = load_candles(sym, "1h")
    orders = build_orders(px)
    n_up = sum(1 for o in orders if o[1] > 0)
    print(f"\n== {sym} breakout-retest: {len(orders)} signals ({n_up} up) ==")
    for mode, cons in [("OPT", False), ("CON", True)]:
        tr = sim_limit_trades(px, orders, hold_bars=hold, pen_frac_atr=0.25,
                              atr_n=24, ttl_bars=ttl, target_atr=tgt,
                              stop_atr=stp, conservative=cons)
        tr = decluster(tr)
        if len(tr) == 0:
            print(f" {mode}: no trades")
            continue
        t_is = tr[px.index[tr["i"].astype(int)] < SPLIT]
        t_oos = tr[px.index[tr["i"].astype(int)] >= SPLIT]
        for lbl, t in [("IS", t_is), ("OOS", t_oos)]:
            if len(t) < 5:
                print(f" {mode} {lbl}: n={len(t)} thin")
                continue
            pct, _ = drift_benchmark(px, t, n_draws=300)
            print(f" {mode} {lbl}", summarize(t), f"drift={pct:.0f}")
    # also: signal-info check WITHOUT retest requirement (close-to-close taker)
    from lib import close_to_close_trades
    ent = [o[0] for o in orders]
    dirs = [o[1] for o in orders]
    for hz in [24, 48]:
        t = close_to_close_trades(px, ent, hz, dirs, fee_rt=0.0)
        t_is = t[px.index[t["i"].astype(int)] < SPLIT]
        t_oos = t[px.index[t["i"].astype(int)] >= SPLIT]
        print(f" info(no-retest,gross,hold{hz}h): IS {t_is['gross'].mean()*1e4:.1f}bps(n={len(t_is)})"
              f" OOS {t_oos['gross'].mean()*1e4:.1f}bps(n={len(t_oos)})")


if __name__ == "__main__":
    for sym in ["BTC", "ETH"]:
        run(sym)
