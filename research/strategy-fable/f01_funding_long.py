"""Idea 1 trade test: LONG on extreme-negative funding (crowded shorts, panic).
Entry: when funding rate at event time <= rolling 90d 5th pctile AND flat,
place limit buy at close - off*ATR(24), TTL 8h. Hold H hours, time exit
(taker) or maker target. One position at a time (de-clustered).
Funding P&L included. IS 2020->2024-06 / OOS 2024-07->2026-06.
Reports optimistic (touch) vs conservative (0.25 ATR penetration) fills,
plus drift-matched random benchmark.
"""
import numpy as np
import pandas as pd
from lib import (load_candles, load_funding, atr, sim_limit_trades,
                 drift_benchmark, summarize, funding_pnl, MAKER_FEE)

SPLIT = pd.Timestamp("2024-07-01", tz="UTC")


def build_orders(px, fund, thr_pct, off_atr):
    """Return list of (i, +1, L) decision events, de-clustered by open position later."""
    a = atr(px, 24)
    # funding percentile: rolling 90d of the funding series itself (event times)
    rp = fund.rolling(270).rank(pct=True)  # 270 events = 90d of 8h funding
    sig_times = rp[rp <= thr_pct].index
    idx = px.index
    pos = idx.searchsorted(sig_times)  # first bar at/after funding event
    orders = []
    for p in pos:
        if p >= len(px) or p < 1:
            continue
        i = p if idx[p] <= sig_times[min(len(sig_times) - 1, 0)] else p
        orders.append(i)
    # dedupe consecutive same-bar
    orders = sorted(set(orders))
    out = []
    for i in orders:
        if not np.isfinite(a.iloc[i]) or a.iloc[i] <= 0:
            continue
        L = px["close"].iloc[i] - off_atr * a.iloc[i]
        out.append((i, 1, L))
    return out


def decluster(trades):
    """Keep only trades that start after previous exit (one position at a time)."""
    if len(trades) == 0:
        return trades
    keep = []
    last_exit = -1
    for _, r in trades.sort_values("fill_j").iterrows():
        if r["fill_j"] > last_exit:
            keep.append(r)
            last_exit = r["exit_j"]
    return pd.DataFrame(keep)


def add_funding(trades, px, fund):
    if len(trades) == 0:
        return trades
    fp = [funding_pnl(fund, px, int(r.fill_j), int(r.exit_j), int(r.dir))
          for r in trades.itertuples()]
    trades = trades.copy()
    trades["fund"] = fp
    trades["net"] = trades["net"] + trades["fund"]
    return trades


def run(sym, thr_pct, off_atr, hold_h, target_atr=None, verbose=True):
    px = load_candles(sym, "1h")
    fund = load_funding(sym, "binance")
    fund = fund[fund.index >= px.index[0]]
    orders = build_orders(px, fund, thr_pct, off_atr)
    res = {}
    for mode, cons in [("OPTIMISTIC", False), ("CONSERV", True)]:
        tr = sim_limit_trades(px, orders, hold_bars=hold_h, pen_frac_atr=0.25,
                              atr_n=24, ttl_bars=8, target_atr=target_atr,
                              conservative=cons)
        tr = decluster(tr)
        tr = add_funding(tr, px, fund)
        if len(tr) == 0:
            res[mode] = (tr, tr)
            continue
        t_is = tr[px.index[tr["i"].astype(int)] < SPLIT]
        t_oos = tr[px.index[tr["i"].astype(int)] >= SPLIT]
        res[mode] = (t_is, t_oos)
        if verbose:
            for lbl, t in [("IS", t_is), ("OOS", t_oos)]:
                print(f"  {sym} {mode} {lbl}", summarize(t, ""))
                if len(t) >= 5:
                    pct, _ = drift_benchmark(px, t, n_draws=500)
                    print(f"      drift-pctile={pct:.0f} avg_fund={t['fund'].mean()*1e4:.1f}bps")
    return res


if __name__ == "__main__":
    for sym in ["BTC", "ETH"]:
        for off in [0.0, 0.5]:
            for hold in [24, 72]:
                print(f"\n== {sym} thr=5% off={off}ATR hold={hold}h timeexit ==")
                run(sym, 0.05, off, hold)
