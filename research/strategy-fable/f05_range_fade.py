"""Idea 5: low-vol regime range-edge fade (maker grid essence, single-level version).
Regime: rv24 pctile(90d) < 0.3 (calm). Range: rolling 48h hi/lo (shifted).
Signal: close within 0.5 ATR of range LOW -> limit buy AT range low (TTL 12h);
        close within 0.5 ATR of range HIGH -> limit sell AT range high.
Exit: maker target at range mid, taker stop 1 ATR beyond edge, time 48h.
The trap: fill = edge penetrated; winners bounce, losers break out. CON measures it.
"""
import numpy as np
import pandas as pd
from lib import (load_candles, atr, realized_vol, sim_limit_trades,
                 drift_benchmark, summarize)
from f01_funding_long import decluster

SPLIT = pd.Timestamp("2024-07-01", tz="UTC")


def build_orders(px, look=48, sq_q=0.3, near_atr=0.5):
    c = px["close"]
    a = atr(px, 24)
    rv = realized_vol(c, 24, 24 * 365)
    calm = rv.rolling(90 * 24).rank(pct=True) <= sq_q
    hi = px["high"].rolling(look).max().shift(1)
    lo = px["low"].rolling(look).min().shift(1)
    near_lo = calm & (c - lo <= near_atr * a) & (c > lo)
    near_hi = calm & (hi - c <= near_atr * a) & (c < hi)
    orders = []
    for i in np.where(near_lo)[0]:
        orders.append((int(i), 1, float(lo.iloc[i])))
    for i in np.where(near_hi)[0]:
        orders.append((int(i), -1, float(hi.iloc[i])))
    return sorted(orders), hi, lo


def run(sym, ttl=12, hold=48):
    px = load_candles(sym, "1h")
    orders, hi, lo = build_orders(px)
    a = atr(px, 24)
    # target = mid-range distance in ATR units per order -> use per-order target via range width
    # sim_limit_trades takes scalar target_atr; approximate: target = half range width in ATR
    # do per-order by grouping similar widths: simpler = fixed 1.5 ATR target.
    n_up = sum(1 for o in orders if o[1] > 0)
    print(f"\n== {sym} range-fade: {len(orders)} signals ({n_up} long) ==")
    for mode, cons in [("OPT", False), ("CON", True)]:
        tr = sim_limit_trades(px, orders, hold_bars=hold, pen_frac_atr=0.25,
                              atr_n=24, ttl_bars=ttl, target_atr=1.5,
                              stop_atr=1.0, conservative=cons)
        tr = decluster(tr)
        if len(tr) == 0:
            continue
        t_is = tr[px.index[tr["i"].astype(int)] < SPLIT]
        t_oos = tr[px.index[tr["i"].astype(int)] >= SPLIT]
        for lbl, t in [("IS", t_is), ("OOS", t_oos)]:
            if len(t) < 5:
                print(f" {mode} {lbl}: n={len(t)} thin")
                continue
            pct, _ = drift_benchmark(px, t, n_draws=300)
            print(f" {mode} {lbl}", summarize(t), f"drift={pct:.0f}")


if __name__ == "__main__":
    for sym in ["BTC", "ETH"]:
        run(sym)
