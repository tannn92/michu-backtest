"""Idea 10: liquidation-cascade deep-bid harvesting (BTC/ETH 1h).
Passive bid re-quoted EVERY hour at close - k*ATR24, TTL 1 bar. Fills only on
violent dislocations. Hold: maker target +tgt*ATR, optional taker stop, time exit 24h.
Also symmetric short side (fade spikes). OPT vs CON (0.25 ATR penetration).
Funding ignored (holds <=24h cross <=3 events, ~1bp noise) — flagged.
"""
import numpy as np
import pandas as pd
from lib import (load_candles, atr, sim_limit_trades, drift_benchmark, summarize)
from f01_funding_long import decluster

SPLIT = pd.Timestamp("2024-07-01", tz="UTC")


def run(sym, k=2.5, side=1, hold=24, tgt=1.0, stp=None):
    px = load_candles(sym, "1h")
    a = atr(px, 24)
    c = px["close"]
    orders = []
    for i in range(30, len(px) - 2):
        if np.isfinite(a.iloc[i]) and a.iloc[i] > 0:
            L = c.iloc[i] - side * k * a.iloc[i]
            orders.append((i, side, float(L)))
    print(f"\n== {sym} side={'LONG' if side>0 else 'SHORT'} k={k} tgt={tgt} stop={stp} hold={hold}h ==")
    for mode, cons in [("OPT", False), ("CON", True)]:
        tr = sim_limit_trades(px, orders, hold_bars=hold, pen_frac_atr=0.25,
                              atr_n=24, ttl_bars=1, target_atr=tgt,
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


if __name__ == "__main__":
    for sym in ["BTC", "ETH"]:
        for k in [2.0, 3.0]:
            run(sym, k=k, side=1)
    # short side, one config
    for sym in ["BTC", "ETH"]:
        run(sym, k=2.5, side=-1)
