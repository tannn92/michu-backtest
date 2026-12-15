"""Idea 3 honest sim: US-close drift long. Window = 21:00->23:00 UTC daily (primary,
fixed, as validated on 1h scan 6/7 yrs both syms). 1m fill simulation.

Entry (maker): at 21:00, place bid at P0 = last 1m close - off_bps. Active until
21:00+ttl_min. Fill rules:
  OPT: some 1m bar low <= bid          (touch)
  CON: some 1m bar low <= bid - pen_bps (penetration)
If never filled -> day skipped (no chase; separately report taker-fallback variant).
Exit: taker at 23:00 1m close (fee 4.5bps + 1bp slip). Variant: maker exit ask ladder
placed at 22:45 at close+off, fill OPT/CON by high, fallback taker 23:00.
Funding at 16:00 UTC only -> holding 21-23h crosses NO funding event on binance
(00/08/16). Verified: no funding P&L needed.
Benchmark: unconditional 21->23 close-to-close drift (what a taker-at-mid gets gross),
plus random 2h windows same days (drift-match).
Costs: maker 1.5bps, taker 4.5+1 slip. n>=30 per year cell.
"""
import numpy as np
import pandas as pd
from lib import load_candles, MAKER_FEE, TAKER_FEE, TAKER_SLIP

SPLIT = pd.Timestamp("2024-07-01", tz="UTC")


def day_sim(g, off_bps, pen_bps, ttl_min, exit_maker_off_bps=None):
    """g: 1m bars for one day 20:55-23:05 UTC window. Returns dict or None."""
    # entry reference: last close strictly before 21:00
    pre = g[g.index.hour < 21]
    ent = g[(g.index.hour == 21)]
    if len(pre) == 0 or len(ent) < 55:
        return None
    p0 = pre["close"].iloc[-1]
    bid = p0 * (1 - off_bps * 1e-4)
    win = ent.iloc[:ttl_min]
    res = {}
    for mode, pen in [("OPT", 0.0), ("CON", pen_bps)]:
        lim = bid * (1 - pen * 1e-4)
        hit = win[win["low"] <= lim]
        res[mode] = hit.index[0] if len(hit) else None
    # exit price: taker at last 1m close <= 22:59
    tail = g[(g.index.hour == 22)]
    if len(tail) < 55:
        return None
    x_taker = tail["close"].iloc[-1]
    out = {"p0": p0, "bid": bid, "x_taker": x_taker}
    for mode in ["OPT", "CON"]:
        t = res[mode]
        if t is None:
            out[mode] = None
            continue
        gross = (x_taker - bid) / bid
        net = gross - MAKER_FEE - TAKER_FEE - TAKER_SLIP
        out[mode] = (gross, net, t)
    # unconditional taker-taker for reference
    out["uncond_gross"] = (x_taker - p0) / p0
    return out


def run(sym, off_bps=0.0, pen_bps=2.0, ttl_min=30):
    px = load_candles(sym, "1m")
    m = px.index.hour.isin([20, 21, 22]) & (
        (px.index.hour != 20) | (px.index.minute >= 55)
    )
    px = px[m]
    rows = []
    for day, g in px.groupby(px.index.date):
        r = day_sim(g, off_bps, pen_bps, ttl_min)
        if r is None:
            continue
        row = {"day": pd.Timestamp(day, tz="UTC"), "uncond": r["uncond_gross"]}
        for mode in ["OPT", "CON"]:
            if r[mode] is not None:
                row[f"{mode}_gross"], row[f"{mode}_net"], _ = r[mode]
            else:
                row[f"{mode}_gross"] = np.nan
                row[f"{mode}_net"] = np.nan
        rows.append(row)
    d = pd.DataFrame(rows).set_index("day")
    print(f"\n===== {sym} off={off_bps}bps pen={pen_bps}bps ttl={ttl_min}m =====")
    for lbl, dd in [("IS", d[d.index < SPLIT]), ("OOS", d[d.index >= SPLIT])]:
        u = dd["uncond"]
        print(f" {lbl}: days={len(dd)} uncond_gross={u.mean()*1e4:.2f}bps "
              f"(t={u.mean()/u.sem():.2f}) uncond_net_taker={-(TAKER_FEE+TAKER_SLIP)*2*1e4+u.mean()*1e4:.2f}bps")
        for mode in ["OPT", "CON"]:
            g_, n_ = dd[f"{mode}_gross"].dropna(), dd[f"{mode}_net"].dropna()
            fr = len(g_) / len(dd) if len(dd) else 0
            if len(g_) == 0:
                continue
            # missed-day drift: what happened on days we did NOT fill
            missed = dd[dd[f"{mode}_gross"].isna()]["uncond"]
            ms = f"missed_days_drift={missed.mean()*1e4:.2f}bps(n={len(missed)})" if len(missed) else ""
            print(f"   {mode}: fillrate={fr*100:.0f}% gross={g_.mean()*1e4:.2f} "
                  f"net={n_.mean()*1e4:.2f}bps (t={n_.mean()/n_.sem():.2f}) "
                  f"ann_net={(n_.mean()*len(n_)/ (len(dd)/365))*100:.1f}%/yr {ms}")
    return d


if __name__ == "__main__":
    for sym in ["BTC", "ETH"]:
        for off in [0.0, 2.0]:
            run(sym, off_bps=off)
