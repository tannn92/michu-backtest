"""F11 funding-stamp study — xem PREREG.txt (frozen truoc khi chay)."""
import glob

import numpy as np
import pandas as pd

PIN = 1.25e-5
COINS = ["BTC", "ETH", "SOL"]
START, SPLIT, END = "2024-01-01", "2025-01-01", "2026-08-29"


def load_15m(sym):
    f = sorted(glob.glob(f"data_store/binance/{sym}/15m/*.parquet"))
    df = pd.concat([pd.read_parquet(x) for x in f]).drop_duplicates("ts")
    df.index = pd.to_datetime(df["ts"], unit="ms")
    return df.sort_index()["close"].loc[START:]


def load_funding(sym):
    f = sorted(glob.glob(f"data_store/funding/hyperliquid/{sym}/*.parquet"))
    df = pd.concat([pd.read_parquet(x) for x in f]).drop_duplicates("ts")
    # stamp 57ms sau gio tron -> floor ve gio tron
    df.index = pd.DatetimeIndex(pd.to_datetime(df["ts"], unit="ms")).floor("h")
    return df.sort_index()["rate"].loc[START:END]


def cells(sym):
    rate = load_funding(sym)
    px = load_15m(sym)
    ret = px.pct_change()
    p95 = rate.abs().rolling(24 * 90, min_periods=24 * 30).quantile(0.95)
    not_pin = (rate - PIN).abs() > 1e-9
    is_event = (rate.abs() >= p95) & not_pin & p95.notna()
    # de-cluster: bo event trong 4h sau event giu lai
    ev_times, last = [], None
    for t in rate.index[is_event]:
        if last is None or (t - last) > pd.Timedelta("4h"):
            ev_times.append(t)
            last = t
    base_times = rate.index[(~is_event) & not_pin & p95.notna()]

    def window(times, rates):
        pre, post = [], []
        for t in times:
            r = rates.loc[t]
            s = -np.sign(r)
            w_pre = ret.loc[t - pd.Timedelta("60min"): t - pd.Timedelta("1min")]
            w_post = ret.loc[t + pd.Timedelta("14min"): t + pd.Timedelta("74min")]
            if len(w_pre) == 4:
                pre.append((t, s * w_pre.mean()))
            if len(w_post) == 4:
                post.append((t, s * w_post.mean()))
        return pd.Series(dict(pre)), pd.Series(dict(post))

    ev_pre, ev_post = window(ev_times, rate)
    ba_pre, ba_post = window(base_times, rate)
    rows = []
    for name, ev, ba in (("PRE", ev_pre, ba_pre), ("POST", ev_post, ba_post)):
        for lo, hi, lab in ((START, SPLIT, "H1"), (SPLIT, END, "H2"), (START, END, "FULL")):
            e = ev.loc[lo:hi] * 1e4
            b = ba.loc[lo:hi] * 1e4
            rows.append(dict(coin=sym, win=name, half=lab, n=len(e),
                             ev_bps=round(e.mean(), 3), base_bps=round(b.mean(), 3),
                             excess=round(e.mean() - b.mean(), 3),
                             t=round(e.mean() / (e.std() / np.sqrt(max(len(e), 1))), 2)
                             if e.std() > 0 else 0.0))
    return rows, len(ev_times)


all_rows = []
for c in COINS:
    rows, nev = cells(c)
    print(f"{c}: {nev} events de-clustered")
    all_rows += rows
df = pd.DataFrame(all_rows)
df.to_csv("research/funding-stamp-2026-08/results.csv", index=False)
print(df.to_string(index=False))
